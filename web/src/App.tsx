// The shell: top bar, hash routes (#/ask, #/workflows, #/history, #/admin, #/run/<id>) and
// the API-key prompt.

import { useCallback, useEffect, useState } from 'react'
import { adoptKeyFromUrl, get, getKey, onUnauthorized, setKey, type Answer, type Config } from './api'
import { Admin } from './Admin'
import { Ask, loadRun } from './Ask'
import { History } from './History'
import { Workflows } from './Workflows'

adoptKeyFromUrl()

const NAV = [
  ['ask', 'Ask'],
  ['workflows', 'Workflows'],
  ['history', 'History'],
  ['admin', 'Admin'],
] as const

function useHash(): [string, (h: string) => void] {
  const read = () => window.location.hash.replace(/^#\/?/, '') || 'ask'
  const [hash, setHash] = useState(read)
  useEffect(() => {
    const on = () => setHash(read())
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
  }, [])
  return [hash, (h: string) => (window.location.hash = `/${h}`)]
}

function KeyPrompt({ onDone }: { onDone: () => void }) {
  const [value, setValue] = useState(getKey())
  return (
    <div className="fixed inset-0 z-40 flex items-center justify-center bg-slate-900/40 p-4">
      <form
        onSubmit={(e) => {
          e.preventDefault()
          setKey(value.trim())
          onDone()
        }}
        className="w-full max-w-sm space-y-3 rounded-lg bg-white p-5 shadow-xl"
      >
        <h2 className="text-[15px] font-semibold">Access key</h2>
        <p className="text-[13px] text-slate-600">
          This demo calls a paid model, so it needs an access key. If you followed a link with a key, it is already set; otherwise
          ask the owner for one.
        </p>
        <input autoFocus value={value} onChange={(e) => setValue(e.target.value)} placeholder="API key" className="w-full rounded-md border border-slate-300 px-2 py-1.5 font-mono text-[13px]" />
        <div className="flex justify-end">
          <button className="rounded-md bg-slate-900 px-3.5 py-1.5 text-[13px] font-medium text-white">Save</button>
        </div>
      </form>
    </div>
  )
}

export default function App() {
  const [hash, go] = useHash()
  const [config, setConfig] = useState<Config | null>(null)
  const [needKey, setNeedKey] = useState(false)
  const [run, setRun] = useState<Answer | null>(null)
  const [epoch, setEpoch] = useState(0) // remounts views after a key change

  useEffect(() => {
    get<Config>('/config').then((c) => {
      setConfig(c)
      if (c.auth_required && !getKey()) setNeedKey(true)
    }, () => {})
    return onUnauthorized(() => setNeedKey(true))
  }, [])

  const runMatch = /^run\/(\d+)$/.exec(hash)
  useEffect(() => {
    if (runMatch) loadRun(Number(runMatch[1])).then(setRun, () => setRun(null))
  }, [hash]) // eslint-disable-line react-hooks/exhaustive-deps

  const openRun = useCallback((id: number) => go(`run/${id}`), [go])
  const page = runMatch ? 'ask' : hash

  return (
    <div className="min-h-full">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex h-12 max-w-6xl items-center gap-6 px-6">
          <a href="#/ask" className="flex items-baseline gap-1.5">
            <span className="font-serif text-[18px] font-semibold tracking-tight">
              Footnote<sup className="ml-0.5 text-[10px] text-amber-600">1</sup>
            </span>
            <span className="hidden text-[12px] text-slate-500 sm:inline">cited answers from SEC filings</span>
          </a>
          <nav className="flex gap-1" aria-label="Main">
            {NAV.map(([id, label]) => (
              <a
                key={id}
                href={`#/${id}`}
                aria-current={page === id ? 'page' : undefined}
                className={`rounded-md px-2.5 py-1 text-[13px] font-medium ${page === id ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100'}`}
              >
                {label}
              </a>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-3 text-[11px] text-slate-500">
            {config?.llm_mode === 'replay' && <span className="rounded bg-amber-50 px-1.5 py-0.5 text-amber-800 ring-1 ring-amber-200">replay mode</span>}
            {config?.auth_required && (
              <button onClick={() => setNeedKey(true)} className="hover:text-slate-800">
                {getKey() ? 'Key set' : 'Set key'}
              </button>
            )}
            {config && <span>v{config.version}</span>}
          </div>
        </div>
      </header>
      <main key={epoch}>
        {page === 'ask' && <Ask config={config} initial={runMatch ? run : null} />}
        {page === 'workflows' && <Workflows llmMode={config?.llm_mode} />}
        {page === 'history' && <History openRun={openRun} />}
        {page === 'admin' && <Admin />}
      </main>
      {needKey && (
        <KeyPrompt
          onDone={() => {
            setNeedKey(false)
            setEpoch((e) => e + 1)
          }}
        />
      )}
    </div>
  )
}
