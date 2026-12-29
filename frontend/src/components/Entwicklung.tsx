import { Area, Bar, BarChart, CartesianGrid, ComposedChart, Legend, Line, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { Development } from '../api'
import { formatDate, formatEUR, formatPct } from '../format'
import { monthLabel } from '../tabelle'

const compact = new Intl.NumberFormat('de-DE', { notation: 'compact', maximumFractionDigits: 1 })
const axis = { stroke: 'var(--tinte-leise)', tickLine: false, axisLine: false, fontSize: 13 }
const PART = [
  ['price_effect', 'Kursänderung', '#29A383'], ['flows', 'Zukäufe / Verkäufe', '#0090FF'],
  ['cash_change', 'Cash-Veränderung', '#D28E05'], ['other', 'Sonstiges', '#7B7B7B'],
] as const
const MIX = [['etf', 'ETFs', '#29A383'], ['stock', 'Aktien', '#0090FF'], ['crypto', 'Krypto', '#D6409F'], ['cash', 'Cash', '#D28E05']] as const
const signed = (v: number) => `${v >= 0 ? '+' : ''}${formatEUR(v)}`

type P = { data: Development }

export function Zuwachs({ data }: P) {
  const periods = data.periods.map((p) => ({ ...p, label: monthLabel(p.to) }))
  const sum = (k: (typeof PART)[number][0]) => data.periods.reduce((s, p) => s + p[k], 0)
  return (
      <>
        <div className="kennzahlen" style={{ marginBottom: 20 }}>
          {PART.filter(([k]) => k !== 'other' || sum(k) !== 0).map(([k, l]) => (
            <div key={k} className="kennzahl"><span className="leise klein">{l}</span>
              <strong className={sum(k) >= 0 ? 'plus' : 'minus'}>{signed(sum(k))}</strong></div>
          ))}
        </div>
        <div style={{ width: '100%', height: 300 }}>
          <ResponsiveContainer>
            <BarChart data={periods} stackOffset="sign" margin={{ top: 10, right: 0, bottom: 0, left: 0 }}>
              <CartesianGrid vertical={false} stroke="var(--linie)" />
              <XAxis dataKey="label" {...axis} minTickGap={20} />
              <YAxis {...axis} tickFormatter={(v) => compact.format(v) + '\u00a0€'} width={72} orientation="right" />
              <ReferenceLine y={0} stroke="var(--tinte-leise)" />
              <Tooltip formatter={(v, k) => [signed(Number(v)), PART.find((p) => p[0] === k)?.[1] ?? k]} />
              <Legend formatter={(k) => PART.find((p) => p[0] === k)?.[1] ?? k} />
              {PART.map(([k, , c]) => <Bar key={k} dataKey={k} stackId="a" fill={c} isAnimationActive={false} />)}
            </BarChart>
          </ResponsiveContainer>
        </div>
      </>
  )
}

export function Gewinner({ data }: P) {
  const maxMove = Math.max(...data.movers.map((m) => Math.abs(m.change_pct)), 0.0001)
  return (
        <>
          {data.movers.length === 0 ? <p className="leise">Noch keine Position mit Kursen an zwei Ständen.</p> : (
            <ul className="liste">
              {data.movers.map((m) => (
                <li key={m.position_id} style={{ display: 'grid', gridTemplateColumns: 'minmax(120px, 1fr) 1fr 72px', gap: 12 }}>
                  <span title={`${formatDate(m.first_date)} bis ${formatDate(m.last_date)}`}>{m.name}</span>
                  <span className="balken-mitte" aria-hidden>
                    <span style={{ width: `${(Math.abs(m.change_pct) / maxMove) * 50}%`, [m.change_pct >= 0 ? 'left' : 'right']: '50%',
                      background: m.change_pct >= 0 ? 'var(--akzent)' : 'var(--minus)' }} />
                  </span>
                  <span className={`rechts ${m.change_pct >= 0 ? 'plus' : 'minus'}`}>{m.change_pct >= 0 ? '+' : ''}{formatPct(m.change_pct)}</span>
                </li>
              ))}
            </ul>
          )}
        </>
  )
}

export function Positionen({ data }: P) {
  return (
        <>
          {data.concentration.warnings.map((w) => (
            <p key={w.name} className="hinweis warn" style={{ marginBottom: 12 }}>
              {w.name} macht {formatPct(w.share)} deines Vermögens aus. Einzelwerte über 10 % sind ein Klumpenrisiko.
            </p>
          ))}
          <ul className="liste">
            {data.concentration.top.map((t) => (
              <li key={t.position_id}><span>{t.name}</span>
                <span className="rechts">{formatPct(t.share)} <span className="leise klein">{formatEUR(t.value)}</span></span></li>
            ))}
          </ul>
        </>
  )
}

export function Mischung({ data }: P) {
  const mix = data.mix.map((m) => ({ ...m, label: monthLabel(m.date) }))
  return (
        <div className="geschichtet" style={{ width: '100%', height: 300 }}>
          <ResponsiveContainer>
            <ComposedChart data={mix} margin={{ top: 10, right: 0, bottom: 0, left: 0 }}>
              <CartesianGrid vertical={false} stroke="var(--linie)" />
              <XAxis dataKey="label" {...axis} minTickGap={20} />
              <YAxis {...axis} domain={[0, 1]} tickFormatter={(v) => formatPct(v)} width={72} orientation="right" />
              <Tooltip formatter={(v, k) => [formatPct(Number(v)), k === 'cash_quote' ? 'Cashquote' : MIX.find((m) => m[0] === k)?.[1] ?? k]} />
              <Legend formatter={(k) => (k === 'cash_quote' ? 'Cashquote' : MIX.find((m) => m[0] === k)?.[1] ?? k)} />
              {MIX.map(([k, , c]) => <Area key={k} dataKey={k} stackId="1" type="linear" fill={c} fillOpacity={1} stroke={c} strokeWidth={2} legendType="rect" isAnimationActive={false} />)}
              <Line dataKey="cash_quote" stroke="var(--tinte)" strokeWidth={2} dot={false} isAnimationActive={false} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
  )
}

export function Jahre({ data }: P) {
  return (
    <ul className="liste">
      {[...data.years].reverse().map((y) => (
        <li key={y.year}>
          <span><strong>{y.year}</strong>{y.running && <span className="leise"> bisher</span>}<br /><span className="leise klein">{formatDate(y.date)}</span></span>
          <span className="rechts">{formatEUR(y.total)}<br />
            {y.basis === 'erster_stand' && y.delta_abs === 0 ? <span className="leise klein">erster Stand</span> : (
              <span className={`klein ${y.delta_abs >= 0 ? 'plus' : 'minus'}`}>{signed(y.delta_abs)} ({formatPct(y.delta_pct)})</span>)}
          </span>
        </li>
      ))}
    </ul>
  )
}
