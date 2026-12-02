// Run a banker workflow (comps, tearsheet, earnings brief) and download its outputs.

import { useEffect, useState } from 'react'
import { ApiError, download, get, post } from './api'
import { Badge, ErrorNote, Panel, Spinner, duration, money, when } from './ui'

export type Company = { ticker: string; name: string; sector: string | null; indexed_filings: number }

export type WorkflowRun = {
  id: number
  type: string
  inputs: { ticker: string; peers?: string[] | null }
  status: 'queued' | 'running' | 'succeeded' | 'failed'
  summary: string | null
  cost_usd: number | null
  ms: number
  files: { name: string; url: string }[]
  created_at: string
}

const TYPES = [
  { id: 'comps', name: 'Public comps', out: 'Excel workbook with live formulas', model: false },
  { id: 'tearsheet', name: 'Tearsheet', out: 'One-page PDF profile', model: true },
  { id: 'earnings', name: 'Earnings brief', out: 'Latest 10-Q vs prior: changes and new risks', model: true },
]

export function StatusBadge({ status }: { status: WorkflowRun['status'] | string }) {
  const tone = status === 'succeeded' || status === 'answered' ? 'green' : status === 'failed' || status === 'error' ? 'red' : status === 'refused' ? 'amber' : 'slate'
  return <Badge tone={tone}>{status}</Badge>
}

export function Files({ run }: { run: WorkflowRun }) {
  const [error, setError] = useState<string | null>(null)
  return (
    <div className="flex flex-wrap gap-1.5">
      {run.files.map((f) => (
        <button
          key={f.name}
          onClick={() => download(f.url, f.name).catch((e) => setError(String(e.message ?? e)))}
          className="rounded px-2 py-0.5 font-mono text-[11px] text-blue-700 ring-1 ring-blue-200 hover:bg-blue-50"
          data-testid="download"
        >
          ↓ {f.name}
        </button>
      ))}
      {error && <span className="text-[11px] text-red-700">{error}</span>}
    </div>
  )
}

export function Workflows({ llmMode }: { llmMode: string | undefined }) {
  const [companies, setCompanies] = useState<Company[]>([])
  const [type, setType] = useState('comps')
  const [ticker, setTicker] = useState('')
  const [peers, setPeers] = useState('')
  const [current, setCurrent] = useState<WorkflowRun | null>(null)
  const [recent, setRecent] = useState<WorkflowRun[]>([])
  const [error, setError] = useState<{ message: string; requestId?: string | null } | null>(null)

  useEffect(() => {
    get<Company[]>('/companies').then((cs) => {
      setCompanies(cs)
      setTicker((t) => t || cs[0]?.ticker || '')
    }, () => {})
    get<WorkflowRun[]>('/workflows?limit=10').then(setRecent, () => {})
  }, [])

  // Poll every 3 s (a long tearsheet must not use up the shared per-key request limit).
  // A failed poll (429, a network blip) waits for Retry-After, or 10 s, and tries again,
  // rather than leaving the run shown as "running" for good.
  const [pollError, setPollError] = useState<string | null>(null)
  const [tick, setTick] = useState(0)
  useEffect(() => {
    if (!current || current.status === 'succeeded' || current.status === 'failed') return
    let cancelled = false
    const delay = pollError ? 10_000 : 3_000
    const t = setTimeout(() => {
      get<WorkflowRun>(`/workflows/${current.id}`).then(
        (r) => {
          if (cancelled) return
          setPollError(null)
          setCurrent(r)
          if (r.status === 'succeeded' || r.status === 'failed') get<WorkflowRun[]>('/workflows?limit=10').then(setRecent, () => {})
        },
        (e) => {
          if (cancelled) return
          setPollError(e instanceof ApiError ? e.message : String(e))
          setTick((n) => n + 1) // schedule the next try
        },
      )
    }, delay)
    return () => {
      cancelled = true
      clearTimeout(t)
    }
  }, [current, pollError, tick])

  async function start() {
    setError(null)
    try {
      const body: Record<string, unknown> = { ticker }
      if (type === 'comps' && peers.trim()) body.peers = peers.split(',').map((p) => p.trim().toUpperCase()).filter(Boolean)
      const r = await post<{ id: number }>(`/workflows/${type}`, body)
      setCurrent(await get<WorkflowRun>(`/workflows/${r.id}`))
    } catch (e) {
      setError(e instanceof ApiError ? { message: e.message, requestId: e.requestId } : { message: String(e) })
    }
  }

  const busy = current !== null && (current.status === 'queued' || current.status === 'running')

  return (
    <div className="mx-auto max-w-6xl space-y-5 px-6 py-6">
      <Panel title="Run a workflow">
        <div className="space-y-4 p-4">
          <div className="grid gap-2 sm:grid-cols-3" role="radiogroup" aria-label="Workflow">
            {TYPES.map((t) => {
              const disabled = t.model && llmMode === 'replay'
              return (
                <button
                  key={t.id}
                  role="radio"
                  aria-checked={type === t.id}
                  disabled={disabled}
                  onClick={() => setType(t.id)}
                  className={`rounded-md p-3 text-left ring-1 transition ${type === t.id ? 'bg-slate-900 text-white ring-slate-900' : 'bg-white ring-slate-200 hover:bg-slate-50'} disabled:opacity-40`}
                >
                  <div className="text-[13px] font-semibold">{t.name}</div>
                  <div className={`text-[12px] ${type === t.id ? 'text-slate-300' : 'text-slate-500'}`}>{t.out}</div>
                  <div className={`mt-1 text-[11px] ${type === t.id ? 'text-slate-400' : 'text-slate-400'}`}>
                    {t.model ? (disabled ? 'Needs the live model' : 'Calls the model (a few cents)') : 'Deterministic, no model'}
                  </div>
                </button>
              )
            })}
          </div>
          <div className="flex flex-wrap items-end gap-3">
            <label className="text-[12px] text-slate-600">
              Company
              <select value={ticker} onChange={(e) => setTicker(e.target.value)} className="mt-1 block w-64 rounded-md border border-slate-300 bg-white px-2 py-1.5 text-[13px]" data-testid="ticker">
                {companies.map((c) => (
                  <option key={c.ticker} value={c.ticker}>
                    {c.ticker} · {c.name}
                  </option>
                ))}
              </select>
            </label>
            {type === 'comps' && (
              <label className="text-[12px] text-slate-600">
                Peers (optional, comma-separated)
                <input value={peers} onChange={(e) => setPeers(e.target.value)} placeholder="default: the universe peer group" className="mt-1 block w-64 rounded-md border border-slate-300 px-2 py-1.5 text-[13px]" />
              </label>
            )}
            <button onClick={start} disabled={!ticker || busy} className="rounded-md bg-slate-900 px-3.5 py-1.5 text-[13px] font-medium text-white hover:bg-slate-700 disabled:opacity-40">
              Run
            </button>
          </div>
          <ErrorNote error={error} />
          {current && (
            <div className="rounded-md border border-slate-200 p-3" data-testid="workflow-current">
              <div className="flex items-center gap-2 text-[13px]">
                {busy && <Spinner />}
                <span className="font-medium">
                  {current.type} {current.inputs.ticker}
                </span>
                <StatusBadge status={current.status} />
                <span className="text-slate-500">
                  run {current.id} · {money(current.cost_usd)} · {duration(current.ms)}
                </span>
              </div>
              {pollError && busy && <p className="mt-2 text-[12px] text-amber-800">Status check failed ({pollError}); retrying…</p>}
              {current.summary && <p className="mt-2 text-[13px] text-slate-700">{current.summary}</p>}
              {current.files.length > 0 && (
                <div className="mt-2">
                  <Files run={current} />
                </div>
              )}
            </div>
          )}
        </div>
      </Panel>
      <WorkflowTable runs={recent} title="Recent workflow runs" />
    </div>
  )
}

export function WorkflowTable({ runs, title }: { runs: WorkflowRun[]; title: string }) {
  return (
    <Panel title={title}>
      <table className="w-full text-[13px]">
        <thead>
          <tr className="border-b border-slate-100 text-left text-[11px] uppercase tracking-wide text-slate-500">
            <th className="px-4 py-2 font-medium">When</th>
            <th className="py-2 font-medium">Workflow</th>
            <th className="py-2 font-medium">Status</th>
            <th className="px-3 py-2 text-right font-medium">Cost</th>
            <th className="px-3 py-2 text-right font-medium">Latency</th>
            <th className="px-4 py-2 font-medium">Outputs</th>
          </tr>
        </thead>
        <tbody>
          {runs.length === 0 && (
            <tr>
              <td colSpan={6} className="px-4 py-4 text-slate-400">
                No runs yet.
              </td>
            </tr>
          )}
          {runs.map((r) => (
            <tr key={r.id} className="border-b border-slate-50 align-top">
              <td className="px-4 py-2 whitespace-nowrap text-slate-500">{when(r.created_at)}</td>
              <td className="py-2">
                {r.type} <span className="font-medium">{r.inputs.ticker}</span>
              </td>
              <td className="py-2">
                <StatusBadge status={r.status} />
              </td>
              <td className="px-3 py-2 text-right">{money(r.cost_usd)}</td>
              <td className="px-3 py-2 text-right whitespace-nowrap">{duration(r.ms)}</td>
              <td className="px-4 py-2">{r.status === 'failed' ? <span className="text-[12px] text-red-700">{r.summary}</span> : <Files run={r} />}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Panel>
  )
}
