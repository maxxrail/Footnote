// Ask a question: a live list of what the agent is doing, then the answer with clickable
// footnotes that open the exact cited source.

import { useEffect, useRef, useState } from 'react'
import { ApiError, ask, get, type AnyCitation, type Answer, type Config, type Step } from './api'
import { CitationPanel, citationTitle } from './CitationPanel'
import { Markdown } from './Markdown'
import { Badge, ErrorNote, Panel, Spinner, TOOL_LABELS, duration, money } from './ui'

type Live = { kind: 'llm'; ms: number; tokens: number } | { kind: 'step'; step: Step }

function inputSummary(s: Step): string {
  const i = s.input
  if (s.tool === 'submit_answer') return ''
  const parts = Object.entries(i)
    .filter(([, v]) => v !== null && v !== undefined && v !== '')
    .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : String(v)}`)
  return parts.join(' · ')
}

function Steps({ items, running }: { items: Live[]; running: boolean }) {
  return (
    <ol className="space-y-1.5" data-testid="agent-steps">
      {items.map((it, i) =>
        it.kind === 'llm' ? (
          <li key={i} className="flex items-center gap-2 text-[12px] text-slate-500">
            <span className="h-1.5 w-1.5 rounded-full bg-slate-300" />
            Model reasoned · {duration(it.ms)} · {it.tokens.toLocaleString()} tokens
          </li>
        ) : (
          <li key={i} className="flex items-start gap-2 text-[13px]">
            <span className={`mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full ${it.step.error ? 'bg-red-500' : 'bg-emerald-500'}`} />
            <div className="min-w-0">
              <span className="font-medium text-slate-800">{TOOL_LABELS[it.step.tool] ?? it.step.tool}</span>
              <span className="ml-2 text-[12px] whitespace-nowrap text-slate-400">{duration(it.step.ms)}</span>
              {inputSummary(it.step) && <div className="truncate text-[12px] text-slate-500">{inputSummary(it.step)}</div>}
              {it.step.error && <div className="line-clamp-3 text-[12px] text-red-700" title={it.step.output_summary}>{it.step.tool === 'submit_answer' ? 'Post-check sent the answer back: ' : ''}{it.step.output_summary}</div>}
            </div>
          </li>
        ),
      )}
      {running && (
        <li className="flex items-center gap-2 text-[13px] text-slate-600">
          <Spinner /> Agent is working…
        </li>
      )}
    </ol>
  )
}

function AnswerText({ text, onCite }: { text: string; onCite: (n: number) => void }) {
  return (
    <div className="space-y-3 font-serif text-[16px] leading-7 text-slate-900" data-testid="answer-text">
      <Markdown text={text} onCite={onCite} />
    </div>
  )
}

export function AnswerView({ answer, open }: { answer: Answer; open: (n: number) => void }) {
  const flags = [...answer.unverified_numbers, ...answer.uncited_numbers, ...answer.miscited_numbers]
  const claims = answer.uncited_claims ?? []
  const u = answer.trace.usage
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-1.5">
        {answer.refused ? <Badge tone="amber">Refused: not in the corpus</Badge> : <Badge tone="green">Answered</Badge>}
        <Badge tone={answer.confidence === 'high' ? 'blue' : answer.confidence === 'medium' ? 'slate' : 'amber'}>
          {answer.confidence} confidence
        </Badge>
        {flags.length === 0 && answer.citations.length > 0 && <Badge tone="green">Every number checked against its source</Badge>}
        {flags.length > 0 && <Badge tone="red">Unverified: {flags.join(', ')}</Badge>}
        {claims.length > 0 && (
          <span title={claims.join('\n')}>
            <Badge tone="amber">
              {claims.length} sentence{claims.length === 1 ? '' : 's'} without a citation
            </Badge>
          </span>
        )}
        {answer.trace.repaired && <Badge>Repaired once by the post-check</Badge>}
      </div>
      <AnswerText text={answer.text} onCite={open} />
      {answer.citations.length > 0 && (
        <div>
          <h3 className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-slate-500">Sources</h3>
          <ol className="space-y-1">
            {answer.citations.map((c, i) => (
              <li key={i}>
                <button onClick={() => open(i + 1)} className="flex w-full items-baseline gap-2 rounded px-2 py-1 text-left text-[13px] hover:bg-slate-50" data-testid="source-row">
                  <span className="w-6 shrink-0 font-semibold text-blue-700">[{i + 1}]</span>
                  <span className="min-w-0 truncate">
                    {citationTitle(c)}
                    <span className="ml-2 text-slate-400">{c.kind === 'fact' ? 'XBRL' : c.kind === 'computed' ? 'computed' : `“${c.snippet.slice(0, 90)}…”`}</span>
                  </span>
                </button>
              </li>
            ))}
          </ol>
        </div>
      )}
      <div className="flex flex-wrap gap-x-5 gap-y-1 border-t border-slate-100 pt-3 text-[12px] text-slate-500" data-testid="answer-meta">
        <span>Cost {money(u.cost_usd)}</span>
        <span>Latency {duration(answer.trace.ms)}</span>
        <span>
          {u.llm_calls} model calls · {answer.trace.steps.length} tool calls
        </span>
        <span>
          {u.input_tokens.toLocaleString()} in (+{u.cache_read_tokens.toLocaleString()} cached) · {u.output_tokens.toLocaleString()} out
        </span>
      </div>
    </div>
  )
}

export function Ask({ config, initial }: { config: Config | null; initial?: Answer | null }) {
  const [question, setQuestion] = useState(initial?.question ?? '')
  const [live, setLive] = useState<Live[]>([])
  const [answer, setAnswer] = useState<Answer | null>(initial ?? null)
  const [running, setRunning] = useState(false)
  const [error, setError] = useState<{ message: string; requestId?: string | null } | null>(null)
  const [open, setOpen] = useState<number | null>(null)
  const abort = useRef<AbortController | null>(null)

  useEffect(() => {
    if (initial) {
      setAnswer(initial)
      setQuestion(initial.question)
      setLive(initial.trace.steps.map((step) => ({ kind: 'step', step })))
    }
  }, [initial])

  async function submit(q: string) {
    if (!q.trim() || running) return
    abort.current?.abort()
    const ctl = new AbortController()
    abort.current = ctl
    setQuestion(q)
    setLive([])
    setAnswer(null)
    setError(null)
    setOpen(null)
    setRunning(true)
    let requestId: string | null = null
    try {
      for await (const e of ask(q, ctl.signal)) {
        if (e.event === 'start') requestId = e.data.request_id
        else if (e.event === 'llm') setLive((l) => [...l, { kind: 'llm', ms: e.data.ms, tokens: e.data.input_tokens + e.data.output_tokens }])
        else if (e.event === 'step') setLive((l) => [...l, { kind: 'step', step: e.data }])
        else if (e.event === 'answer') setAnswer(e.data)
        else if (e.event === 'error') setError({ message: e.data.detail, requestId })
      }
    } catch (err) {
      if (!ctl.signal.aborted) {
        setError(err instanceof ApiError ? { message: err.message, requestId: err.requestId } : { message: String(err) })
      }
    } finally {
      setRunning(false)
    }
  }

  const cited = open !== null && answer ? (answer.citations[open - 1] as AnyCitation | undefined) : undefined

  return (
    <div className="mx-auto grid max-w-6xl gap-5 px-6 py-6 lg:grid-cols-[minmax(0,1fr)_300px]">
      <div className="space-y-5">
        <form
          onSubmit={(e) => {
            e.preventDefault()
            submit(question)
          }}
          className="rounded-lg border border-slate-200 bg-white p-3 shadow-sm focus-within:ring-2 focus-within:ring-blue-200"
        >
          <label htmlFor="question" className="sr-only">
            Question
          </label>
          <textarea
            id="question"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault()
                submit(question)
              }
            }}
            rows={2}
            placeholder="Ask about a covered company, e.g. how did NVIDIA's operating margin trend, and why?"
            className="w-full resize-none border-0 bg-transparent text-[15px] outline-none placeholder:text-slate-400"
          />
          <div className="flex items-center justify-between gap-3">
            <p className="text-[11px] text-slate-400">
              Answers come only from SEC filings and XBRL. Every number is computed in Python and cited.
            </p>
            <button
              type="submit"
              disabled={running || question.trim().length < 3}
              className="rounded-md bg-slate-900 px-3.5 py-1.5 text-[13px] font-medium text-white hover:bg-slate-700 disabled:opacity-40"
            >
              {running ? 'Working…' : 'Ask'}
            </button>
          </div>
        </form>

        {config && config.examples.length > 0 && !answer && !running && (
          <div>
            <h3 className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
              {config.llm_mode === 'replay' ? 'Recorded questions (this demo replays real answers)' : 'Try one'}
            </h3>
            <div className="flex flex-wrap gap-2">
              {config.examples.slice(0, 8).map((q) => (
                <button key={q} onClick={() => submit(q)} className="max-w-full truncate rounded-full bg-white px-3 py-1 text-left text-[12px] text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50" data-testid="example">
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        <ErrorNote error={error} />

        {answer && (
          <Panel>
            <div className="p-5">
              <AnswerView answer={answer} open={setOpen} />
            </div>
          </Panel>
        )}
      </div>

      <aside className="space-y-3">
        <Panel title="Agent steps" right={running ? <Spinner /> : null}>
          <div className="px-4 py-3">
            {live.length === 0 && !running ? (
              <p className="text-[12px] text-slate-400">Tool calls appear here as the agent makes them.</p>
            ) : (
              <Steps items={live} running={running} />
            )}
          </div>
        </Panel>
        <p className="px-1 text-[11px] leading-relaxed text-slate-400">
          The model plans and writes; tools fetch reported figures, search filing text and do every calculation. A post-check
          rejects any number that doesn't match its cited source.
        </p>
      </aside>

      {cited && open !== null && <CitationPanel n={open} citation={cited} onClose={() => setOpen(null)} />}
    </div>
  )
}

export async function loadRun(id: number): Promise<Answer | null> {
  const r = await get<{ answer: Answer | null }>(`/runs/${id}`)
  return r.answer
}
