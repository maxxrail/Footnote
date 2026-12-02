// Admin: queries per day, latency, spend against the daily cap, eval baseline scores and
// the request traces stored in Postgres.

import { Fragment, useEffect, useState } from 'react'
import { get } from './api'
import { Panel, duration, money, when } from './ui'

type Day = { day: string; queries: number; ask_cost_usd: number; workflow_cost_usd: number; p95_ms: number | null }
type Stats = {
  window_days: number
  llm_mode: string
  queries: number
  by_status: Record<string, number>
  p50_ms: number | null
  p95_ms: number | null
  spend_usd: number
  spend_today_usd: number
  daily_spend_cap_usd: number
  days: Day[]
  eval_baseline: Record<string, unknown> | null
}
type Span = { name: string; start_ms: number; duration_ms: number; attributes: Record<string, unknown> }
type Trace = { request_id: string; method: string; route: string; status_code: number; ms: number; spans: Span[]; created_at: string }

function Tile({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white px-4 py-3">
      <div className="text-[11px] font-medium uppercase tracking-wide text-slate-500">{label}</div>
      <div className="mt-1 text-2xl font-semibold tracking-tight">{value}</div>
      {sub && <div className="text-[12px] text-slate-500">{sub}</div>}
    </div>
  )
}

/** Every day in the window, zero-filled, so gaps read as zero rather than vanishing. */
function fillDays(days: Day[], n: number): Day[] {
  const byDay = new Map(days.map((d) => [d.day, d]))
  const out: Day[] = []
  const today = new Date()
  for (let i = n - 1; i >= 0; i--) {
    const d = new Date(Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), today.getUTCDate() - i))
    const key = d.toISOString().slice(0, 10)
    out.push(byDay.get(key) ?? { day: key, queries: 0, ask_cost_usd: 0, workflow_cost_usd: 0, p95_ms: null })
  }
  return out
}

/** A single-series column chart with a hover tooltip (one hue, no legend: the title names it). */
function Columns({ data, value, format, label }: { data: Day[]; value: (d: Day) => number; format: (v: number) => string; label: string }) {
  const [hover, setHover] = useState<number | null>(null)
  const W = 560
  const H = 140
  const pad = { l: 8, r: 8, t: 18, b: 22 }
  const max = Math.max(...data.map(value), 0)
  const slot = (W - pad.l - pad.r) / data.length
  const bw = Math.min(24, slot * 0.6)
  const y = (v: number) => (max === 0 ? 0 : ((H - pad.t - pad.b) * v) / max)
  return (
    <figure className="relative">
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label={label}>
        <line x1={pad.l} x2={W - pad.r} y1={H - pad.b} y2={H - pad.b} stroke="#e2e8f0" />
        {data.map((d, i) => {
          const h = y(value(d))
          const x = pad.l + i * slot + (slot - bw) / 2
          const top = H - pad.b - h
          const r = Math.min(4, h)
          return (
            <g key={d.day} onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)}>
              <rect x={pad.l + i * slot} y={pad.t} width={slot} height={H - pad.t - pad.b} fill="transparent" />
              {h > 0 && (
                <path
                  d={`M${x},${H - pad.b} V${top + r} Q${x},${top} ${x + r},${top} H${x + bw - r} Q${x + bw},${top} ${x + bw},${top + r} V${H - pad.b} Z`}
                  fill="var(--color-series)"
                  opacity={hover === null || hover === i ? 1 : 0.55}
                />
              )}
              {(i === 0 || i === data.length - 1 || i % 7 === 0) && (
                <text x={pad.l + i * slot + slot / 2} y={H - 6} textAnchor="middle" fontSize="10" fill="#64748b">
                  {d.day.slice(5)}
                </text>
              )}
            </g>
          )
        })}
        {max > 0 && (
          <text x={W - pad.r} y={11} textAnchor="end" fontSize="10" fill="#64748b">
            max {format(max)}
          </text>
        )}
      </svg>
      {hover !== null && (
        <div
          className="pointer-events-none absolute top-0 rounded-md bg-slate-900 px-2 py-1 text-[11px] text-white shadow"
          style={{ left: `${((pad.l + hover * slot + slot / 2) / W) * 100}%`, transform: 'translateX(-50%)' }}
        >
          {data[hover].day}: {format(value(data[hover]))}
        </div>
      )}
    </figure>
  )
}

function Waterfall({ trace }: { trace: Trace }) {
  const total = Math.max(trace.ms, 1)
  return (
    <div className="space-y-1 px-4 pb-3">
      {trace.spans.map((s, i) => (
        <div key={i} className="grid grid-cols-[180px_1fr_70px] items-center gap-2 text-[11px]">
          <span className="truncate text-slate-600" title={s.name}>
            {s.name}
          </span>
          <div className="relative h-3 rounded bg-slate-100">
            <div
              className={`absolute h-3 rounded ${s.attributes.error ? 'bg-red-400' : i === 0 ? 'bg-slate-400' : s.name === 'llm' ? 'bg-[var(--color-series)]' : 'bg-emerald-500'}`}
              style={{ left: `${(s.start_ms / total) * 100}%`, width: `${Math.max((s.duration_ms / total) * 100, 0.5)}%` }}
            />
          </div>
          <span className="text-right text-slate-500">{duration(Math.round(s.duration_ms))}</span>
        </div>
      ))}
    </div>
  )
}

const EVAL_TILES: [string, string][] = [
  ['accuracy', 'Overall (strict)'],
  ['numeric_accuracy', 'Numeric'],
  ['refusal_accuracy', 'Refusals'],
  ['citation_valid', 'Citations valid'],
  ['qualitative_pass', 'Qualitative (strict)'],
]

export function Admin() {
  const [stats, setStats] = useState<Stats | null>(null)
  const [traces, setTraces] = useState<Trace[]>([])
  const [openTrace, setOpenTrace] = useState<string | null>(null)
  const [table, setTable] = useState(false)
  useEffect(() => {
    get<Stats>('/admin/stats?days=14').then(setStats, () => {})
    get<Trace[]>('/admin/traces?limit=30').then(setTraces, () => {})
  }, [])
  if (!stats) return <p className="px-6 py-6 text-sm text-slate-500">Loading…</p>
  const days = fillDays(stats.days, stats.window_days)
  const ev = stats.eval_baseline as Record<string, number | string> | null
  const pct = (v: unknown) => (typeof v === 'number' ? `${(v * 100).toFixed(1)}%` : '—')
  return (
    <div className="mx-auto max-w-6xl space-y-5 px-6 py-6">
      <div className="grid gap-3 sm:grid-cols-4">
        <Tile label={`Queries, ${stats.window_days} days`} value={stats.queries.toLocaleString()} sub={Object.entries(stats.by_status).map(([k, v]) => `${v} ${k}`).join(' · ') || 'none yet'} />
        <Tile label="Latency p95" value={duration(stats.p95_ms)} sub={`p50 ${duration(stats.p50_ms)}`} />
        <Tile label={`Spend, ${stats.window_days} days`} value={money(stats.spend_usd)} sub={stats.llm_mode === 'replay' ? 'replayed: recorded costs, not billed' : 'asks + workflows'} />
        <Tile label="Spend today (UTC)" value={money(stats.spend_today_usd)} sub={`cap ${money(stats.daily_spend_cap_usd)}`} />
      </div>
      <Panel
        title="Usage per day"
        right={
          <button onClick={() => setTable(!table)} className="text-[12px] text-blue-700 hover:underline">
            {table ? 'Show charts' : 'Show table'}
          </button>
        }
      >
        {table ? (
          <table className="w-full text-[13px]">
            <thead>
              <tr className="border-b border-slate-100 text-left text-[11px] uppercase tracking-wide text-slate-500">
                <th className="px-4 py-2 font-medium">Day (UTC)</th>
                <th className="py-2 text-right font-medium">Queries</th>
                <th className="py-2 text-right font-medium">p95</th>
                <th className="py-2 text-right font-medium">Ask spend</th>
                <th className="px-4 py-2 text-right font-medium">Workflow spend</th>
              </tr>
            </thead>
            <tbody>
              {days.map((d) => (
                <tr key={d.day} className="border-b border-slate-50">
                  <td className="px-4 py-1.5">{d.day}</td>
                  <td className="py-1.5 text-right">{d.queries}</td>
                  <td className="py-1.5 text-right">{duration(d.p95_ms)}</td>
                  <td className="py-1.5 text-right">{money(d.ask_cost_usd)}</td>
                  <td className="px-4 py-1.5 text-right">{money(d.workflow_cost_usd)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div className="grid gap-4 p-4 md:grid-cols-2">
            <div>
              <h3 className="text-[12px] font-medium text-slate-600">Queries per day</h3>
              <Columns data={days} value={(d) => d.queries} format={(v) => `${v} queries`} label="Queries per day" />
            </div>
            <div>
              <h3 className="text-[12px] font-medium text-slate-600">Model spend per day (asks + workflows)</h3>
              <Columns data={days} value={(d) => d.ask_cost_usd + d.workflow_cost_usd} format={(v) => money(v)} label="Model spend per day" />
            </div>
          </div>
        )}
      </Panel>
      <Panel title="Eval baseline (committed)" right={ev ? <span className="text-[12px] text-slate-500">{String(ev.items)} items · {String(ev.model)} · dataset {String(ev.dataset_version)}</span> : null}>
        {ev ? (
          <div className="grid gap-3 p-4 sm:grid-cols-5">
            {EVAL_TILES.map(([k, label]) => (
              <div key={k}>
                <div className="text-[11px] text-slate-500">{label}</div>
                <div className="text-xl font-semibold">{pct(ev[k])}</div>
              </div>
            ))}
          </div>
        ) : (
          <p className="p-4 text-[13px] text-slate-500">No baseline summary found.</p>
        )}
      </Panel>
      <Panel title="Recent request traces">
        <table className="w-full text-[13px]">
          <thead>
            <tr className="border-b border-slate-100 text-left text-[11px] uppercase tracking-wide text-slate-500">
              <th className="px-4 py-2 font-medium">When</th>
              <th className="py-2 font-medium">Route</th>
              <th className="py-2 font-medium">Status</th>
              <th className="py-2 text-right font-medium">Spans</th>
              <th className="py-2 text-right font-medium">Duration</th>
              <th className="px-4 py-2 font-medium">Request id</th>
            </tr>
          </thead>
          <tbody>
            {traces.map((t) => (
              <Fragment key={t.request_id}>
                <tr onClick={() => setOpenTrace(openTrace === t.request_id ? null : t.request_id)} className="cursor-pointer border-b border-slate-50 hover:bg-slate-50">
                  <td className="px-4 py-1.5 whitespace-nowrap text-slate-500">{when(t.created_at)}</td>
                  <td className="py-1.5 font-mono text-[12px]">
                    {t.method} {t.route}
                  </td>
                  <td className={`py-1.5 ${t.status_code >= 400 ? 'text-red-700' : ''}`}>{t.status_code}</td>
                  <td className="py-1.5 text-right">{t.spans.length}</td>
                  <td className="py-1.5 text-right">{duration(t.ms)}</td>
                  <td className="px-4 py-1.5 font-mono text-[11px] text-slate-500">{t.request_id.slice(0, 12)}</td>
                </tr>
                {openTrace === t.request_id && (
                  <tr>
                    <td colSpan={6} className="pt-2">
                      <Waterfall trace={t} />
                    </td>
                  </tr>
                )}
              </Fragment>
            ))}
          </tbody>
        </table>
      </Panel>
    </div>
  )
}
