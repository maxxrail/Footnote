// The API client: the key header, JSON calls, and the /ask Server-Sent Events stream.

export type FilingCitation = {
  kind?: undefined
  accession: string
  form: string
  filed_at: string
  company: string
  ticker: string
  cik: number
  section: string
  section_title: string
  char_start: number
  char_end: number
  snippet: string
  text_sha256: string
  url: string
}

export type FactCitation = {
  kind: 'fact'
  ticker: string
  company: string
  canonical: string
  concept: string
  label: string
  period_start: string | null
  period_end: string
  unit: string
  value: string
  fact_id: number
  accession: string
  form: string
  filed_at: string
  url: string
}

export type ComputedCitation = {
  kind: 'computed'
  ticker: string | null
  metric: string
  label: string
  value: string | null
  unit: string
  formula: string
  note: string
  inputs: { label: string; value: string; source: string; detail: string }[]
  facts: FactCitation[]
}

export type AnyCitation = FilingCitation | FactCitation | ComputedCitation

export type Step = {
  tool: string
  input: Record<string, unknown>
  output_summary: string
  ms: number
  error: boolean
}
export type LLMCall = {
  model: string
  stop_reason: string | null
  input_tokens: number
  output_tokens: number
  ms: number
}

export type Answer = {
  run_id?: number | null
  question: string
  text: string
  citations: AnyCitation[]
  confidence: 'high' | 'medium' | 'low'
  refused: boolean
  unverified_numbers: string[]
  uncited_numbers: string[]
  miscited_numbers: string[]
  uncited_claims?: string[] // sentences no citation covers, left after the repair (ADR 0011)
  trace: {
    steps: Step[]
    llm_calls: LLMCall[]
    usage: {
      input_tokens: number
      output_tokens: number
      cache_read_tokens: number
      cost_usd: string | null
      llm_calls: number
    }
    ms: number
    repaired: boolean
    stop: string
  }
}

export type Config = {
  auth_required: boolean
  llm_mode: string
  examples: string[]
  version: string
  daily_spend_cap_usd: number
}

const KEY = 'footnote.apiKey'

export function getKey(): string {
  return localStorage.getItem(KEY) ?? ''
}

export function setKey(k: string) {
  if (k) localStorage.setItem(KEY, k)
  else localStorage.removeItem(KEY)
}

/** A key passed as ?key=... (a shared demo link) is stored, then removed from the URL. */
export function adoptKeyFromUrl() {
  const url = new URL(window.location.href)
  // A key pasted unencoded into a link turns "+" into a space; keys never contain spaces.
  const k = url.searchParams.get('key')?.trim().replaceAll(' ', '+')
  if (k) {
    setKey(k)
    url.searchParams.delete('key')
    window.history.replaceState(null, '', url.toString())
  }
}

export class ApiError extends Error {
  status: number
  requestId: string | null
  constructor(status: number, message: string, requestId: string | null) {
    super(message)
    this.status = status
    this.requestId = requestId
  }
}

type Listener = () => void
const unauthorized = new Set<Listener>()
export function onUnauthorized(fn: Listener): () => void {
  unauthorized.add(fn)
  return () => {
    unauthorized.delete(fn)
  }
}

function headers(extra: Record<string, string> = {}): Record<string, string> {
  const k = getKey()
  return { ...(k ? { 'X-API-Key': k } : {}), ...extra }
}

async function fail(r: Response): Promise<never> {
  let detail = r.statusText
  try {
    const body = await r.json()
    detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)
  } catch {
    /* not JSON */
  }
  if (r.status === 401) unauthorized.forEach((fn) => fn())
  throw new ApiError(r.status, detail, r.headers.get('x-request-id'))
}

export async function get<T>(path: string): Promise<T> {
  const r = await fetch(path, { headers: headers() })
  if (!r.ok) return fail(r)
  return (await r.json()) as T
}

export async function post<T>(path: string, body: unknown): Promise<T> {
  const r = await fetch(path, {
    method: 'POST',
    headers: headers({ 'Content-Type': 'application/json' }),
    body: JSON.stringify(body),
  })
  if (!r.ok) return fail(r)
  return (await r.json()) as T
}

/** Fetch a file with the key header and hand it to the browser as a download. */
export async function download(path: string, name: string) {
  const r = await fetch(path, { headers: headers() })
  if (!r.ok) return fail(r)
  const url = URL.createObjectURL(await r.blob())
  const a = document.createElement('a')
  a.href = url
  a.download = name
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export type AskEvent =
  | { event: 'start'; data: { request_id: string; question: string } }
  | { event: 'llm'; data: LLMCall }
  | { event: 'step'; data: Step }
  | { event: 'answer'; data: Answer }
  | { event: 'error'; data: { detail: string; run_id: number | null } }

/** POST /ask and yield its Server-Sent Events as they arrive. */
export async function* ask(question: string, signal?: AbortSignal): AsyncGenerator<AskEvent> {
  const r = await fetch('/ask', {
    method: 'POST',
    headers: headers({ 'Content-Type': 'application/json', Accept: 'text/event-stream' }),
    body: JSON.stringify({ question }),
    signal,
  })
  if (!r.ok || !r.body) return fail(r)
  const reader = r.body.pipeThrough(new TextDecoderStream()).getReader()
  let buf = ''
  for (;;) {
    const { value, done } = await reader.read()
    if (done) break
    buf += value
    let i: number
    while ((i = buf.indexOf('\n\n')) >= 0) {
      const block = buf.slice(0, i)
      buf = buf.slice(i + 2)
      let event = ''
      let data = ''
      for (const line of block.split('\n')) {
        if (line.startsWith('event: ')) event = line.slice(7)
        else if (line.startsWith('data: ')) data += line.slice(6)
      }
      if (event && data) yield { event, data: JSON.parse(data) } as AskEvent
    }
  }
}
