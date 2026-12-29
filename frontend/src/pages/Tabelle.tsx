import { useEffect, useRef, useState } from 'react'
import { api, colorFor, type Account, type PosValue, type Position, type Snapshot, type TableData } from '../api'
import { formatDate, formatEUR, formatNum, formatPct, parseDE, today } from '../format'
import { accountTotal, monthLabel, posValue, rowTotal, visibleAccounts } from '../tabelle'
import { useLoad } from '../useLoad'

type Field = 'quantity' | 'price' | 'value'
const EMPTY: PosValue = { quantity: null, price: null, value: null, price_stale: false }
const OPEN_KEY = 'vt-offen'

/** Excel-artige Zelle: tippen, beim Verlassen speichern. Enter = eine Zeile runter, Esc = verwerfen. */
function Zelle({ value, digits, onSave, col, row, label, hint, computed }: {
  value: number | null; digits: 2 | 4 | 8; onSave: (v: number | null) => Promise<void>
  col: string; row: number; label: string; hint?: string; computed?: number
}) {
  const shown = formatNum(value, digits)
  const [text, setText] = useState(shown)
  const [bad, setBad] = useState(false)
  const el = useRef<HTMLInputElement>(null)
  const skip = useRef(false)
  // Neu geladene Werte übernehmen, aber nicht in eine Zelle, in der gerade getippt wird
  useEffect(() => { if (document.activeElement !== el.current) { setText(shown); setBad(false) } }, [shown])

  const commit = async () => {
    if (skip.current) { skip.current = false; return }
    if (text === shown) return
    const v = parseDE(text)
    if ((text.trim() && v === null) || (v !== null && v < 0)) { setBad(true); return }
    setBad(false)
    try { await onSave(v) } catch { setBad(true) }
  }
  return (
    <input ref={el} className={`zelle${bad ? ' falsch' : ''}`} inputMode="decimal" value={text} aria-label={label} title={hint}
      data-col={col} data-row={row} aria-invalid={bad || undefined}
      placeholder={computed != null ? formatNum(computed, 2) : ''}
      onChange={(e) => setText(e.target.value)} onBlur={commit}
      onKeyDown={(e) => {
        if (e.key === 'Escape') { skip.current = true; setText(shown); setBad(false); e.currentTarget.blur() }
        if (e.key === 'Enter') {
          e.preventDefault()
          const next = document.querySelector<HTMLInputElement>(`input[data-col="${col}"][data-row="${row + 1}"]`)
          if (next) next.focus(); else e.currentTarget.blur()
        }
      }} />
  )
}

function Datum({ date, onMove }: { date: string; onMove: (to: string) => void }) {
  const [edit, setEdit] = useState(false)
  const skip = useRef(false)
  if (!edit) {
    return (
      <button className="datum" onClick={() => setEdit(true)} title="Datum ändern">
        <strong>{monthLabel(date)}</strong><span className="leise klein">{formatDate(date)}</span>
      </button>
    )
  }
  return (
    <input type="date" defaultValue={date} max={today()} autoFocus aria-label="Datum des Stands"
      onBlur={(e) => { setEdit(false); if (skip.current) { skip.current = false; return } if (e.target.value && e.target.value !== date) onMove(e.target.value) }}
      onKeyDown={(e) => { if (e.key === 'Enter') e.currentTarget.blur(); if (e.key === 'Escape') { skip.current = true; setEdit(false) } }} />
  )
}

export default function Tabelle() {
  const table = useLoad(() => api.get<TableData>('/api/table'))
  const [data, setData] = useState<TableData | null>(null)
  const [open, setOpen] = useState<Set<number>>(() => new Set(JSON.parse(localStorage.getItem(OPEN_KEY) ?? '[]')))
  const [busy, setBusy] = useState<Set<string>>(new Set())
  const [note, setNote] = useState<{ text: string; kind: 'ok' | 'warn' | 'fehler' } | null>(null)
  const [menu, setMenu] = useState<string | null>(null)
  const [newDate, setNewDate] = useState(today())
  const scroller = useRef<HTMLDivElement>(null)
  const scrolled = useRef(false)

  useEffect(() => { if (table.data) setData(table.data) }, [table.data])
  useEffect(() => {
    if (data && !scrolled.current && scroller.current) { scroller.current.scrollTop = scroller.current.scrollHeight; scrolled.current = true }
  }, [data])

  if (table.error) return <p className="fehler">{table.error}</p>
  if (!data) return null
  const accounts = visibleAccounts(data)
  const { positions, rows } = data

  if (accounts.length === 0) {
    return (
      <section className="panel leer">
        <h2>Erst Konten anlegen</h2>
        <p className="leise">Für die Tabelle braucht die App mindestens ein Konto oder Depot.</p>
        <a className="knopf" href="#/konten">Konten anlegen</a>
      </section>
    )
  }

  const toggle = (id: number) => {
    const s = new Set(open)
    if (s.has(id)) s.delete(id); else s.add(id)
    setOpen(s)
    localStorage.setItem(OPEN_KEY, JSON.stringify([...s]))
  }
  const replaceRow = (snap: Snapshot) => {
    // Antwort enthält alle aktiven Schlüssel mit null; nur gespeicherte Einträge übernehmen wir in die Zeile
    setData((d) => d && { ...d, rows: d.rows.map((r) => (r.date === snap.date ? { ...r, cash: { ...r.cash, ...snap.cash }, positions: { ...r.positions, ...snap.positions } } : r)) })
  }
  const saveCash = async (date: string, acc: number, v: number | null) =>
    replaceRow(await api.put<Snapshot>(`/api/snapshots/${date}`, { cash: { [acc]: v } }))
  const savePos = async (row: Snapshot, pid: number, field: Field, v: number | null) => {
    const cur = row.positions[pid] ?? EMPTY
    const next = { ...cur, [field]: v, ...(field === 'price' ? { price_stale: false } : {}) }
    replaceRow(await api.put<Snapshot>(`/api/snapshots/${row.date}`, { positions: { [pid]: next } }))
  }
  const fail = (e: unknown) => setNote({ text: (e as Error).message, kind: 'fehler' })

  const refresh = async (d: string) => {
    setBusy((b) => new Set(b).add(d)); setMenu(null)
    try {
      const r = await api.post<{ updated: number; stale: number[] }>(`/api/snapshots/${d}/prices`)
      setData(await api.get<TableData>('/api/table'))
      setNote(r.stale.length
        ? { text: `${formatDate(d)}: ${r.updated} Kurse aktualisiert, ${r.stale.length} nicht abrufbar (markiert).`, kind: 'warn' }
        : { text: `${formatDate(d)}: ${r.updated} Kurse aktualisiert.`, kind: 'ok' })
    } catch (e) { fail(e) }
    setBusy((b) => { const s = new Set(b); s.delete(d); return s })
  }
  const jumpTo = (d: string) => requestAnimationFrame(() => document.querySelector(`[data-date="${d}"]`)?.scrollIntoView({ block: 'center' }))
  const addRow = async () => {
    const d = newDate || today()
    if (rows.some((r) => r.date === d)) {
      jumpTo(d)
      setNote({ text: `Für den ${formatDate(d)} gibt es schon eine Zeile.`, kind: 'warn' })
      return
    }
    try {
      await api.post(`/api/snapshots/${d}`)
      setData(await api.get<TableData>('/api/table'))
      jumpTo(d)
      setNote({ text: `Neue Zeile ${formatDate(d)} angelegt, Werte aus der Zeile davor übernommen.`, kind: 'ok' })
      if (positions.length) await refresh(d)
    } catch (e) { fail(e) }
  }
  const move = async (from: string, to: string) => {
    try { await api.post(`/api/snapshots/${from}/move`, { to }); setData(await api.get<TableData>('/api/table')); setNote(null) }
    catch (e) { fail(e); return }
    if (positions.length) await refresh(to) // Kurse passend zum neuen Datum
  }
  const remove = async (d: string) => {
    setMenu(null)
    if (!confirm(`Zeile vom ${formatDate(d)} löschen? Das lässt sich nicht rückgängig machen.`)) return
    try { await api.del(`/api/snapshots/${d}`); setData(await api.get<TableData>('/api/table')) } catch (e) { fail(e) }
  }

  const posOf = (a: Account) => positions.filter((p) => p.account_id === a.id)
  const isOpen = (a: Account) => a.type !== 'bank' && open.has(a.id)
  const width = (a: Account) => (isOpen(a) ? 2 + posOf(a).length * 3 : 1) // Cash + Positionen×3 + Summe

  return (
    <div className="stack">
      <div className="row tabellenkopf">
        <h1 className="seitentitel">Tabelle</h1>
        <span className="leise klein nur-pc">Zelle anklicken und tippen, gespeichert wird beim Verlassen. Enter springt eine Zeile runter.</span>
        <span className="row rechts">
          <input type="date" value={newDate} max={today()} onChange={(e) => setNewDate(e.target.value)} aria-label="Datum der neuen Zeile"
            title="Heute ist vorausgewählt. Für einen älteren Monat ein früheres Datum wählen." />
          <button className="knopf" onClick={addRow}>+ Neue Zeile</button>
        </span>
      </div>
      {note && <p className={note.kind === 'fehler' ? 'fehler' : `hinweis ${note.kind === 'warn' ? 'warn' : ''}`} role="status">{note.text}</p>}

      <div className="raster-rahmen" ref={scroller}>
        <table className="raster">
          <thead>
            <tr>
              <th rowSpan={3} className="fest">Stand</th>
              {accounts.map((a) => (
                <th key={a.id} colSpan={width(a)} rowSpan={isOpen(a) ? 1 : 2} className="konto" style={{ borderTopColor: colorFor(a.id) }}>
                  {a.type === 'bank' ? a.name : (
                    <button className="klapp" onClick={() => toggle(a.id)} aria-expanded={isOpen(a)}>
                      {isOpen(a) ? '▾' : '▸'} {a.name}
                    </button>
                  )}
                  {!a.active && <span className="leise klein" title="Konto ist deaktiviert, erscheint wegen alter Werte"> (deaktiviert)</span>}
                </th>
              ))}
              <th rowSpan={3} className="num">Gesamt</th>
              <th rowSpan={3} className="num">Veränderung</th>
              <th rowSpan={3} aria-label="Aktionen"></th>
            </tr>
            <tr>
              {accounts.map((a) => isOpen(a) ? [
                <th key={`c${a.id}`} rowSpan={2} className="num">Cash</th>,
                ...posOf(a).map((p) => <th key={p.id} colSpan={3} className="pos" title={p.isin ?? undefined}>{p.name}</th>),
                <th key={`s${a.id}`} rowSpan={2} className="num">Summe</th>,
              ] : null)}
            </tr>
            <tr>
              {accounts.map((a) => isOpen(a)
                ? posOf(a).flatMap((p) => [
                  <th key={`q${p.id}`} className="num">Stück</th>, <th key={`p${p.id}`} className="num">Kurs</th>, <th key={`v${p.id}`} className="num">Wert</th>])
                : [<th key={`u${a.id}`} className="num">{a.type === 'bank' ? 'Guthaben' : 'Summe'}</th>])}
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => {
              const total = rowTotal(r, accounts, positions)
              const prev = i > 0 ? rowTotal(rows[i - 1], accounts, positions) : null
              const delta = prev == null ? null : total - prev
              return (
                <tr key={r.date} data-date={r.date} className={busy.has(r.date) ? 'laedt' : undefined}>
                  <th className="fest" scope="row"><Datum date={r.date} onMove={(to) => move(r.date, to)} /></th>
                  {accounts.map((a) => {
                    const cashCell = (
                      <td key={`c${a.id}`} className="num">
                        <Zelle value={r.cash[a.id] ?? null} digits={2} col={`c${a.id}`} row={i} label={`${a.name} ${a.type === 'bank' ? 'Guthaben' : 'Cash'} ${formatDate(r.date)}`}
                          onSave={(v) => saveCash(r.date, a.id, v).catch((e) => { fail(e); throw e })} />
                      </td>
                    )
                    if (a.type === 'bank') return cashCell
                    const sum = <td key={`s${a.id}`} className="num summe">{formatEUR(accountTotal(r, a, positions))}</td>
                    if (!isOpen(a)) return sum
                    return [cashCell, ...posOf(a).flatMap((p: Position) => {
                      const v = r.positions[p.id]
                      const cell = (f: Field, digits: 2 | 4 | 8, hint?: string) => (
                        <td key={`${f}${p.id}`} className={`num${f === 'price' && v?.price_stale ? ' veraltet' : ''}`}>
                          <Zelle value={v?.[f] ?? null} digits={digits} col={`${f}${p.id}`} row={i} hint={hint}
                            label={`${p.name} ${f === 'quantity' ? 'Stück' : f === 'price' ? 'Kurs' : 'Wert'} ${formatDate(r.date)}`}
                            computed={f === 'value' && v?.value == null ? posValue(v) || undefined : undefined}
                            onSave={(x) => savePos(r, p.id, f, x).catch((e) => { fail(e); throw e })} />
                        </td>
                      )
                      return [cell('quantity', 8), cell('price', 4, v?.price_stale ? 'Kurs konnte nicht abgerufen werden, alter Kurs' : undefined),
                        cell('value', 2, 'Leer lassen = Stück × Kurs. Ein Wert hier überschreibt die Rechnung.')]
                    }), sum]
                  })}
                  <td className="num gesamt">{formatEUR(total)}</td>
                  <td className={`num ${delta == null ? '' : delta >= 0 ? 'plus' : 'minus'}`}>
                    {delta == null ? '–' : <>{delta >= 0 ? '+' : ''}{formatEUR(delta)}<span className="klein"> {formatPct(prev ? delta / prev : null)}</span></>}
                  </td>
                  <td className="aktion">
                    {busy.has(r.date) ? <span className="leise klein">Kurse …</span> : (
                      <div className="menue">
                        <button className="knopf still klein" aria-label={`Aktionen ${formatDate(r.date)}`} aria-expanded={menu === r.date}
                          onClick={() => setMenu(menu === r.date ? null : r.date)}>⋯</button>
                        {menu === r.date && (
                          <div className="menue-liste">
                            {positions.length > 0 && <button onClick={() => refresh(r.date)}>Kurse aktualisieren</button>}
                            <button className="minus" onClick={() => remove(r.date)}>Zeile löschen</button>
                          </div>
                        )}
                      </div>
                    )}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
        {rows.length === 0 && <p className="leise" style={{ padding: 24 }}>Noch keine Zeile. Mit „+ Neue Zeile“ legst du den heutigen Stand an.</p>}
      </div>
    </div>
  )
}
