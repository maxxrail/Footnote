// Run history: every question asked and every workflow run, with cost and latency.

import { useEffect, useState } from 'react'
import { get } from './api'
import { Panel, duration, money, when } from './ui'
import { StatusBadge, WorkflowTable, type WorkflowRun } from './Workflows'

type AskRow = { id: number; question: string; status: string; cost_usd: number | null; ms: number; citations: number; created_at: string }

export function History({ openRun }: { openRun: (id: number) => void }) {
  const [asks, setAsks] = useState<AskRow[]>([])
  const [flows, setFlows] = useState<WorkflowRun[]>([])
  useEffect(() => {
    get<AskRow[]>('/runs?limit=100').then(setAsks, () => {})
    get<WorkflowRun[]>('/workflows?limit=50').then(setFlows, () => {})
  }, [])
  return (
    <div className="mx-auto max-w-6xl space-y-5 px-6 py-6">
      <Panel title="Questions" right={<span className="text-[12px] text-slate-500">{asks.length} most recent</span>}>
        <table className="w-full text-[13px]">
          <thead>
            <tr className="border-b border-slate-100 text-left text-[11px] uppercase tracking-wide text-slate-500">
              <th className="px-4 py-2 font-medium">When</th>
              <th className="py-2 font-medium">Question</th>
              <th className="py-2 font-medium">Status</th>
              <th className="py-2 text-right font-medium">Sources</th>
              <th className="py-2 text-right font-medium">Cost</th>
              <th className="px-4 py-2 text-right font-medium">Latency</th>
            </tr>
          </thead>
          <tbody>
            {asks.length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-4 text-slate-400">
                  No questions yet.
                </td>
              </tr>
            )}
            {asks.map((r) => (
              <tr key={r.id} onClick={() => openRun(r.id)} className="cursor-pointer border-b border-slate-50 hover:bg-slate-50">
                <td className="px-4 py-2 whitespace-nowrap text-slate-500">{when(r.created_at)}</td>
                <td className="max-w-[480px] truncate py-2">{r.question}</td>
                <td className="py-2">
                  <StatusBadge status={r.status} />
                </td>
                <td className="py-2 text-right">{r.citations}</td>
                <td className="py-2 text-right">{money(r.cost_usd)}</td>
                <td className="px-4 py-2 text-right">{duration(r.ms)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Panel>
      <WorkflowTable runs={flows} title="Workflow runs" />
    </div>
  )
}
