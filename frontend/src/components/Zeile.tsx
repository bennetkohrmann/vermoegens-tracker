import type { ReactNode } from 'react'

/** Antippbare Zeile: Titel links, Kurzinfo rechts, führt auf eine eigene Seite. */
export default function Zeile({ href, title, sub, value, color, current }: {
  href: string; title: string; sub?: string; value?: ReactNode; color?: string; current?: boolean
}) {
  return (
    <a className="zeile" href={href} aria-current={current ? 'page' : undefined}>
      {color && <span className="punkt" style={{ background: color }} />}
      <span className="zeile-titel">{title}{sub && <span className="leise klein">{sub}</span>}</span>
      {value != null && <span className="zeile-wert">{value}</span>}
      <svg viewBox="0 0 8 14" width="7" height="12" aria-hidden><path d="M1 1l6 6-6 6" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" /></svg>
    </a>
  )
}
