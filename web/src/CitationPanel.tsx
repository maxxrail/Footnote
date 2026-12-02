// The side panel a footnote opens: the exact cited passage (highlighted in its context),
// or the XBRL fact / computation behind a number, with links to the filing on sec.gov.

import { useEffect, useRef, useState } from 'react'
import { ApiError, get, type AnyCitation, type FactCitation, type FilingCitation } from './api'
import { Badge, ErrorNote, Spinner, display } from './ui'

type Resolved = {
  text: string
  before: string
  after: string
  verified: boolean | null
  section: string | null
  sec_url: string | null
  filing_index_url: string | null
}

type ResolvedFact = { value: string; concept: string; sec_url: string | null; filing_index_url: string }

function indexUrl(cik: number, accession: string) {
  return `https://www.sec.gov/Archives/edgar/data/${cik}/${accession.replaceAll('-', '')}/`
}

function Links({ url, index }: { url?: string | null; index?: string | null }) {
  return (
    <div className="flex flex-wrap gap-2 text-[13px]">
      {url && (
        <a href={url} target="_blank" rel="noreferrer" className="rounded-md bg-slate-900 px-2.5 py-1.5 font-medium text-white hover:bg-slate-700">
          Open the filing on sec.gov ↗
        </a>
      )}
      {index && (
        <a href={index} target="_blank" rel="noreferrer" className="rounded-md px-2.5 py-1.5 font-medium text-slate-700 ring-1 ring-slate-300 hover:bg-slate-50">
          Filing index ↗
        </a>
      )}
    </div>
  )
}

function Meta({ rows }: { rows: [string, React.ReactNode][] }) {
  return (
    <dl className="grid grid-cols-[110px_1fr] gap-x-3 gap-y-1.5 text-[13px]">
      {rows.map(([k, v]) => (
        <div key={k} className="contents">
          <dt className="text-slate-500">{k}</dt>
          <dd className="min-w-0 break-words text-slate-900">{v}</dd>
        </div>
      ))}
    </dl>
  )
}

function FilingView({ c }: { c: FilingCitation }) {
  const [res, setRes] = useState<Resolved | null>(null)
  const [error, setError] = useState<ApiError | null>(null)
  const markRef = useRef<HTMLElement>(null)

  useEffect(() => {
    setRes(null)
    setError(null)
    const q = new URLSearchParams({
      accession: c.accession,
      char_start: String(c.char_start),
      char_end: String(c.char_end),
      text_sha256: c.text_sha256,
    })
    get<Resolved>(`/citations/resolve?${q}`).then(setRes, setError)
  }, [c])

  useEffect(() => {
    markRef.current?.scrollIntoView({ block: 'center' })
  }, [res])

  return (
    <div className="space-y-4">
      <Meta
        rows={[
          ['Company', `${c.company} (${c.ticker})`],
          ['Filing', `${c.form}, filed ${c.filed_at}`],
          ['Section', `${c.section}${c.section_title ? ` · ${c.section_title}` : ''}`],
          ['Accession', <span className="font-mono text-[12px]">{c.accession}</span>],
          ['Characters', <span className="font-mono text-[12px]">{c.char_start.toLocaleString()}–{c.char_end.toLocaleString()}</span>],
        ]}
      />
      <Links url={c.url} index={indexUrl(c.cik, c.accession)} />
      <ErrorNote error={error} />
      {!res && !error && (
        <p className="flex items-center gap-2 text-sm text-slate-500">
          <Spinner /> Loading the passage…
        </p>
      )}
      {res && (
        <>
          <div className="flex items-center gap-2">
            {res.verified === true && <Badge tone="green">✓ Exact text verified (sha256 matches)</Badge>}
            {res.verified === false && <Badge tone="red">✗ Text does not match the citation</Badge>}
            {res.verified === null && <Badge>Not hash-checked</Badge>}
          </div>
          <div data-testid="cited-passage" className="max-h-[55vh] overflow-y-auto rounded-md border border-slate-200 bg-slate-50 p-3 font-serif text-[14px] leading-relaxed whitespace-pre-wrap text-slate-600">
            {res.before && <span>…{res.before}</span>}
            <mark ref={markRef} className="cite">
              {res.text}
            </mark>
            {res.after && <span>{res.after}…</span>}
          </div>
        </>
      )}
    </div>
  )
}

function FactView({ c }: { c: FactCitation }) {
  const [res, setRes] = useState<ResolvedFact | null>(null)
  const [error, setError] = useState<ApiError | null>(null)
  useEffect(() => {
    setRes(null)
    setError(null)
    get<ResolvedFact>(`/citations/resolve?fact_id=${c.fact_id}`).then(setRes, setError)
  }, [c])
  return (
    <div className="space-y-4">
      <div className="rounded-md border border-slate-200 bg-slate-50 p-3">
        <div className="text-2xl font-semibold tracking-tight">{display(c.value, c.unit)}</div>
        <div className="mt-0.5 font-mono text-[12px] text-slate-500">
          exact: {c.value} {c.unit}
        </div>
      </div>
      <Meta
        rows={[
          ['Company', `${c.company} (${c.ticker})`],
          ['Line item', c.canonical.replaceAll('_', ' ')],
          ['XBRL concept', <span className="font-mono text-[12px]">{c.concept}</span>],
          ['Period', `${c.label}: ${c.period_start ? `${c.period_start} to ` : ''}${c.period_end}`],
          ['Reported in', `${c.form}, filed ${c.filed_at}`],
          ['Accession', <span className="font-mono text-[12px]">{c.accession}</span>],
          ['Fact id', <span className="font-mono text-[12px]">{c.fact_id}</span>],
        ]}
      />
      {res && (
        <Badge tone={res.value === c.value && res.concept === c.concept ? 'green' : 'red'}>
          {res.value === c.value && res.concept === c.concept ? '✓ Matches the stored XBRL fact' : '✗ Differs from the stored fact'}
        </Badge>
      )}
      <ErrorNote error={error} />
      <Links url={c.url} index={res?.filing_index_url} />
    </div>
  )
}

function ComputedView({ c, open }: { c: Extract<AnyCitation, { kind: 'computed' }>; open: (c: AnyCitation) => void }) {
  return (
    <div className="space-y-4">
      <div className="rounded-md border border-slate-200 bg-slate-50 p-3">
        <div className="text-[12px] text-slate-500">{c.label}</div>
        <div className="text-2xl font-semibold tracking-tight">{display(c.value, c.unit)}</div>
        <div className="mt-1 font-mono text-[12px] text-slate-600">{c.formula}</div>
      </div>
      <p className="text-[12px] text-slate-500">Computed by a tested Python function in analyst/metrics, never by the model.</p>
      {c.note && <p className="rounded bg-amber-50 px-2 py-1.5 text-[12px] text-amber-900">{c.note}</p>}
      <table className="w-full text-[13px]">
        <thead>
          <tr className="border-b border-slate-200 text-left text-[11px] uppercase tracking-wide text-slate-500">
            <th className="py-1 font-medium">Input</th>
            <th className="py-1 text-right font-medium">Value</th>
            <th className="py-1 pl-3 font-medium">Source</th>
          </tr>
        </thead>
        <tbody>
          {c.inputs.map((i) => (
            <tr key={i.label} className="border-b border-slate-100 align-top">
              <td className="py-1.5 pr-2">{i.label}</td>
              <td className="py-1.5 text-right font-mono text-[12px]">{i.value}</td>
              <td className="py-1.5 pl-3 text-slate-500">
                {i.source}
                {i.detail && <div className="text-[11px]">{i.detail}</div>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {c.facts.length > 0 && (
        <div>
          <h3 className="mb-1.5 text-[12px] font-semibold text-slate-700">Reported facts behind it</h3>
          <ul className="space-y-1">
            {c.facts.map((f) => (
              <li key={f.fact_id}>
                <button onClick={() => open(f)} className="w-full rounded px-2 py-1.5 text-left text-[13px] ring-1 ring-slate-200 hover:bg-slate-50">
                  <span className="font-medium">{f.ticker} {f.label}</span> · {f.canonical.replaceAll('_', ' ')} ={' '}
                  <span className="font-mono text-[12px]">{display(f.value, f.unit)}</span>
                  <span className="ml-1 text-slate-400">({f.form} {f.accession})</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}

export function citationTitle(c: AnyCitation): string {
  if (c.kind === 'fact') return `${c.ticker} ${c.label} ${c.canonical.replaceAll('_', ' ')}`
  if (c.kind === 'computed') return c.label
  return `${c.ticker} ${c.form} · ${c.section}${c.section_title ? ` ${c.section_title}` : ''}`
}

export function CitationPanel({ n, citation, onClose }: { n: number; citation: AnyCitation; onClose: () => void }) {
  const [stack, setStack] = useState<AnyCitation[]>([citation])
  useEffect(() => setStack([citation]), [citation])
  const c = stack[stack.length - 1]
  const kind = c.kind === 'fact' ? 'XBRL fact' : c.kind === 'computed' ? 'Computed value' : 'Filing passage'

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  return (
    <aside
      role="dialog"
      aria-label={`Source ${n}`}
      className="fixed inset-y-0 right-0 z-30 flex w-full max-w-[560px] flex-col border-l border-slate-200 bg-white shadow-2xl"
    >
      <header className="flex items-start justify-between gap-3 border-b border-slate-200 px-5 py-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2 text-[11px] font-medium uppercase tracking-wide text-slate-500">
            <span className="rounded bg-slate-900 px-1.5 py-0.5 text-white">[{n}]</span> {kind}
          </div>
          <h2 className="mt-1 truncate text-[15px] font-semibold">{citationTitle(c)}</h2>
        </div>
        <button onClick={onClose} aria-label="Close source" className="rounded p-1 text-slate-500 hover:bg-slate-100">
          ✕
        </button>
      </header>
      <div className="flex-1 overflow-y-auto px-5 py-4">
        {stack.length > 1 && (
          <button onClick={() => setStack(stack.slice(0, -1))} className="mb-3 text-[13px] text-blue-700 hover:underline">
            ← Back to the computation
          </button>
        )}
        {c.kind === 'fact' ? (
          <FactView c={c} />
        ) : c.kind === 'computed' ? (
          <ComputedView c={c} open={(f) => setStack([...stack, f])} />
        ) : (
          <FilingView c={c} />
        )}
      </div>
    </aside>
  )
}
