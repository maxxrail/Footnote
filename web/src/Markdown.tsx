// A small markdown renderer for answers: paragraphs, headings, bullet and numbered lists,
// pipe tables, **bold**, *italic*, `code`, and `[^n]` footnote markers as buttons.
// Text is rendered as React text nodes (never as HTML), so model output can't inject markup.

import { Fragment, type ReactNode } from 'react'

const INLINE = /(\*\*[^*\n]+\*\*|\[\^\d+\]|`[^`\n]+`|(?<![\w*])\*[^*\n]+\*(?![\w*]))/g
const LIST = /^\s*([-*•]|\d+[.)])\s+/
const TABLE_SEP = /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/

type Cite = (n: number) => void

function inline(text: string, cite: Cite, key = ''): ReactNode[] {
  const out: ReactNode[] = []
  let last = 0
  for (const m of text.matchAll(INLINE)) {
    const i = m.index ?? 0
    if (i > last) out.push(text.slice(last, i))
    const tok = m[0]
    const k = `${key}-${i}`
    if (tok.startsWith('[^')) {
      const n = Number(tok.slice(2, -1))
      out.push(
        <button
          key={k}
          onClick={() => cite(n)}
          aria-label={`Source ${n}`}
          data-testid="footnote"
          className="relative -top-1.5 mx-0.5 rounded bg-blue-50 px-1 font-sans text-[10px] leading-4 font-semibold text-blue-700 ring-1 ring-blue-200 hover:bg-blue-100"
        >
          {n}
        </button>,
      )
    } else if (tok.startsWith('**')) {
      out.push(<strong key={k}>{inline(tok.slice(2, -2), cite, k)}</strong>)
    } else if (tok.startsWith('`')) {
      out.push(
        <code key={k} className="rounded bg-slate-100 px-1 font-mono text-[0.85em]">
          {tok.slice(1, -1)}
        </code>,
      )
    } else {
      out.push(<em key={k}>{inline(tok.slice(1, -1), cite, k)}</em>)
    }
    last = i + tok.length
  }
  if (last < text.length) out.push(text.slice(last))
  return out
}

function cells(line: string): string[] {
  return line.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((c) => c.trim())
}

export function Markdown({ text, onCite }: { text: string; onCite: Cite }) {
  const lines = text.replace(/\r\n/g, '\n').split('\n')
  const blocks: ReactNode[] = []
  let i = 0
  while (i < lines.length) {
    const line = lines[i]
    if (!line.trim()) {
      i++
      continue
    }
    const key = `b${i}`
    const h = /^(#{1,4})\s+(.*)$/.exec(line)
    if (h) {
      blocks.push(
        <h3 key={key} className="font-sans text-[14px] font-semibold tracking-tight text-slate-900">
          {inline(h[2], onCite, key)}
        </h3>,
      )
      i++
    } else if (line.trim().startsWith('|')) {
      const rows: string[] = []
      while (i < lines.length && lines[i].trim().startsWith('|')) rows.push(lines[i++])
      const body = rows.filter((r) => !TABLE_SEP.test(r))
      const hasHeader = rows.length > 1 && TABLE_SEP.test(rows[1])
      const head = hasHeader ? cells(body[0]) : null
      const data = (hasHeader ? body.slice(1) : body).map(cells)
      blocks.push(
        <div key={key} className="overflow-x-auto">
          <table className="w-full font-sans text-[13px]">
            {head && (
              <thead>
                <tr className="border-b border-slate-300">
                  {head.map((c, j) => (
                    <th key={j} className={`px-2 py-1.5 font-semibold text-slate-600 ${j ? 'text-right' : 'text-left'}`}>
                      {inline(c, onCite, `${key}h${j}`)}
                    </th>
                  ))}
                </tr>
              </thead>
            )}
            <tbody>
              {data.map((r, ri) => (
                <tr key={ri} className="border-b border-slate-100">
                  {r.map((c, j) => (
                    <td key={j} className={`px-2 py-1.5 whitespace-nowrap ${j ? 'text-right tabular-nums' : 'text-left'}`}>
                      {inline(c, onCite, `${key}r${ri}c${j}`)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>,
      )
    } else if (LIST.test(line)) {
      const items: string[] = []
      const ordered = /^\s*\d/.test(line)
      while (i < lines.length && LIST.test(lines[i])) {
        let item = lines[i++].replace(LIST, '')
        while (i < lines.length && lines[i].trim() && !LIST.test(lines[i]) && /^\s{2,}/.test(lines[i])) item += ' ' + lines[i++].trim()
        items.push(item)
      }
      const Tag = ordered ? 'ol' : 'ul'
      blocks.push(
        <Tag key={key} className={`space-y-1.5 pl-5 ${ordered ? 'list-decimal' : 'list-disc'} marker:text-slate-400`}>
          {items.map((it, j) => (
            <li key={j}>{inline(it, onCite, `${key}l${j}`)}</li>
          ))}
        </Tag>,
      )
    } else {
      const para: string[] = []
      while (i < lines.length && lines[i].trim() && !lines[i].trim().startsWith('|') && !LIST.test(lines[i]) && !/^#{1,4}\s/.test(lines[i])) para.push(lines[i++])
      blocks.push(
        <p key={key}>
          {para.map((l, j) => (
            <Fragment key={j}>
              {j > 0 && <br />}
              {inline(l, onCite, `${key}p${j}`)}
            </Fragment>
          ))}
        </p>,
      )
    }
  }
  return <>{blocks}</>
}
