// Small shared pieces: formatting, badges, panels.

import type { ReactNode } from 'react'

export function money(v: number | string | null | undefined, digits = 4): string {
  if (v === null || v === undefined) return '—'
  const n = typeof v === 'string' ? Number(v) : v
  if (!Number.isFinite(n)) return '—'
  return '$' + n.toFixed(n !== 0 && Math.abs(n) < 0.01 ? digits : 2)
}

export function duration(ms: number | null | undefined): string {
  if (ms === null || ms === undefined) return '—'
  return ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(1)} s`
}

export function when(iso: string): string {
  const d = new Date(iso)
  return d.toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })
}

/** How a cited value reads in the answer (same rules as the server's `display`). The
 * exact value is always shown next to it. Formatting only: no arithmetic on the claim. */
export function display(value: string | null, unit: string): string {
  if (value === null) return 'not computable'
  const v = Number(value)
  if (!Number.isFinite(v)) return value
  if (unit === 'ratio') return `${(v * 100).toFixed(1)}%`
  if (unit === 'x') return `${v.toFixed(1)}x`
  if (unit === 'USD/shares') return `$${v.toFixed(2)}`
  if (unit === 'shares') return `${(v / 1e6).toLocaleString(undefined, { maximumFractionDigits: 1 })}M shares`
  if (unit === 'USD') {
    const a = Math.abs(v)
    const s = v < 0 ? '-' : ''
    if (a >= 1e9) return `${s}$${(a / 1e9).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}B`
    if (a >= 1e6) return `${s}$${(a / 1e6).toLocaleString(undefined, { minimumFractionDigits: 1, maximumFractionDigits: 1 })}M`
    return `${s}$${a.toLocaleString()}`
  }
  return value
}

export const TOOL_LABELS: Record<string, string> = {
  resolve_company: 'Identify the company',
  list_peers: 'Find the peer group',
  get_financials: 'Pull reported XBRL figures',
  compute: 'Compute in Python (no LLM math)',
  search_filings: 'Search 10-K / 10-Q text',
  submit_answer: 'Check every number against its source',
}

export function Badge({ tone = 'slate', children }: { tone?: 'slate' | 'green' | 'amber' | 'red' | 'blue'; children: ReactNode }) {
  const tones = {
    slate: 'bg-slate-100 text-slate-700 ring-slate-200',
    green: 'bg-emerald-50 text-emerald-800 ring-emerald-200',
    amber: 'bg-amber-50 text-amber-800 ring-amber-200',
    red: 'bg-red-50 text-red-800 ring-red-200',
    blue: 'bg-blue-50 text-blue-800 ring-blue-200',
  }
  return (
    <span className={`inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[11px] font-medium ring-1 ring-inset ${tones[tone]}`}>
      {children}
    </span>
  )
}

export function Panel({ title, right, children, className = '' }: { title?: ReactNode; right?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-lg border border-slate-200 bg-white ${className}`}>
      {title !== undefined && (
        <header className="flex items-center justify-between border-b border-slate-100 px-4 py-2.5">
          <h2 className="text-[13px] font-semibold tracking-tight text-slate-800">{title}</h2>
          {right}
        </header>
      )}
      {children}
    </section>
  )
}

export function ErrorNote({ error }: { error: { message: string; requestId?: string | null } | null }) {
  if (!error) return null
  return (
    <div role="alert" className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
      {error.message}
      {error.requestId && <span className="ml-2 font-mono text-[11px] text-red-600">request {error.requestId}</span>}
    </div>
  )
}

export function Spinner() {
  return <span className="inline-block h-3 w-3 animate-spin rounded-full border-2 border-slate-300 border-t-slate-700" aria-hidden />
}
