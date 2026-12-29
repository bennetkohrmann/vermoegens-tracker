import { useState } from 'react'
import { api, type Overview } from '../api'
import Verlauf from '../components/Verlauf'
import Zeile from '../components/Zeile'
import { formatDate, formatEUR, formatPct } from '../format'
import { useLoad } from '../useLoad'

const RANGES = [['12m', '1 Jahr'], ['3y', '3 Jahre'], ['all', 'Alles']] as const

export default function Uebersicht() {
  const [range, setRange] = useState<(typeof RANGES)[number][0]>('all')
  const [showTrend, setShowTrend] = useState(true)
  const { data: ov, error } = useLoad(() => api.get<Overview>(`/api/analysis/overview?range=${range}`), [range])

  if (error) return <p className="fehler">{error}</p>
  if (!ov) return null
  const l = ov.latest
  if (!l) {
    return (
      <section className="panel leer">
        <h2>Noch kein Stand erfasst</h2>
        <p className="leise">Leg zuerst deine Konten und Depots an und erfasse dann deinen heutigen Stand. Ältere Stände kannst du jederzeit nachtragen.</p>
        <div className="row">
          <a className="knopf" href="#/konten">Konten anlegen</a>
          <a className="knopf zweit" href="#/tabelle" style={{ background: 'var(--akzent-flaeche)', color: 'var(--akzent)' }}>Ersten Stand eintragen</a>
        </div>
      </section>
    )
  }

  const up = (l.delta_abs ?? 0) >= 0
  return (
    <div className="stack">
      <header>
        <p className="leise">Gesamtvermögen am {formatDate(l.date)}</p>
        <h1 className="held-zahl">{formatEUR(l.total)}</h1>
        {l.delta_abs != null && (
          <p className={`held-delta ${up ? 'plus' : 'minus'}`}>
            {up ? '▲' : '▼'} {formatEUR(Math.abs(l.delta_abs))} ({formatPct(l.delta_pct)}) <span className="leise">seit dem letzten Stand</span>
          </p>
        )}
      </header>
      <section className="panel">
        <Verlauf ov={ov} showTrend={showTrend} />
        <div className="row" style={{ justifyContent: 'space-between', marginTop: 16 }}>
          <div className="segment" role="group" aria-label="Zeitraum">
            {RANGES.map(([k, label]) => (
              <button key={k} aria-pressed={range === k} onClick={() => setRange(k)}>{label}</button>
            ))}
          </div>
          <label className="row klein leise" style={{ gap: 6 }}>
            <input type="checkbox" checked={showTrend} onChange={(e) => setShowTrend(e.target.checked)} /> Trend
          </label>
        </div>
      </section>
      <section className="panel zeilen">
        <Zeile href="#/analyse/mischung" title="Freie Mittel" sub={`${formatPct(l.cash_quote)} Cashquote`} value={formatEUR(l.free_cash)} />
        <Zeile href="#/analyse/art" title="Investiert" sub={`${formatPct(l.invested_quote)} deines Vermögens`} value={formatEUR(l.invested)} />
        <Zeile href="#/analyse/zuwachs" title="Zuwachs pro Monat" sub="im Durchschnitt" value={l.avg_monthly_growth == null ? '–' : formatEUR(l.avg_monthly_growth)} />
        <Zeile href="#/analyse/konten" title="Wo dein Geld liegt" value={`${ov.by_account.filter((a) => a.value > 0).length} Konten`} />
      </section>
      <a className="knopf breit" href="#/tabelle">Neuen Monat eintragen</a>
    </div>
  )
}
