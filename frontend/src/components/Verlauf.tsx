import { Area, CartesianGrid, ComposedChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { colorFor, type Overview } from '../api'
import { formatDate, formatEUR } from '../format'

const ts = (iso: string) => new Date(iso + 'T00:00:00').getTime()
const monthFmt = new Intl.DateTimeFormat('de-DE', { month: 'short', year: '2-digit' })
const compact = new Intl.NumberFormat('de-DE', { notation: 'compact', maximumFractionDigits: 1 })

/** Vermögensverlauf auf echter Zeitachse: Gesamtsumme oder nach Konten gestapelt, optional mit Trendlinie. */
export default function Verlauf({ ov, showTrend = false, split = false }: { ov: Overview; showTrend?: boolean; split?: boolean }) {
  const ids = ov.by_account.map((a) => String(a.account_id))
  for (const h of ov.history) for (const id of Object.keys(h.by_account)) if (!ids.includes(id)) ids.push(id)
  const names = Object.fromEntries(ov.by_account.map((a) => [String(a.account_id), a.name]))
  const trend = Object.fromEntries(ov.trend.map((t) => [t.date, t.value]))
  const data = ov.history.map((h) => ({
    t: ts(h.date), date: h.date, total: h.total, trend: trend[h.date],
    ...Object.fromEntries(ids.map((id) => [`a${id}`, h.by_account[id] ?? 0])),
  }))
  if (data.length === 0) return null
  return (
    <div style={{ width: '100%', height: 260 }}>
      <ResponsiveContainer>
        <ComposedChart data={data} margin={{ top: 10, right: 0, bottom: 0, left: 0 }} title="Vermögensverlauf">
          <CartesianGrid vertical={false} stroke="var(--linie)" />
          <XAxis dataKey="t" type="number" scale="time" domain={['dataMin', 'dataMax']} tickFormatter={(t) => monthFmt.format(t)}
            stroke="var(--tinte-leise)" tickLine={false} axisLine={false} fontSize={13} minTickGap={40} />
          <YAxis tickFormatter={(v) => compact.format(v) + '\u00a0€'} stroke="var(--tinte-leise)" tickLine={false} axisLine={false}
            fontSize={13} width={72} orientation="right" />
          <Tooltip labelFormatter={(t) => formatDate(new Date(Number(t)).toLocaleDateString('sv-SE'))}
            formatter={(v, key) => [formatEUR(Number(v)), key === 'trend' ? 'Trend' : key === 'total' ? 'Gesamt' : names[String(key).slice(1)] ?? 'Konto']} />
          {!split && <Area dataKey="total" type="linear" stroke="var(--akzent)" strokeWidth={2.5} fill="var(--akzent)" fillOpacity={0.14} isAnimationActive={false} dot={data.length === 1} />}
          {split && ids.map((id) => (
            <Area key={id} dataKey={`a${id}`} stackId="1" type="linear" stroke="var(--flaeche)" fill={colorFor(Number(id))}
              fillOpacity={1} strokeWidth={2} isAnimationActive={false} dot={data.length === 1} />
          ))}
          {showTrend && <Line dataKey="trend" stroke="var(--gold)" strokeWidth={2} strokeDasharray="6 4" dot={false} isAnimationActive={false} />}
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  )
}
