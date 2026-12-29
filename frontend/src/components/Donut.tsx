import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import { formatEUR, formatPct } from '../format'

export interface Slice { key: string; label: string; value: number; color: string }

/** Ring-Diagramm mit Legende (Name, Betrag, Anteil). */
export default function Donut({ slices, title }: { slices: Slice[]; title: string }) {
  const shown = slices.filter((s) => s.value > 0)
  const total = shown.reduce((a, s) => a + s.value, 0)
  return (
    <div className="ring">
      <div style={{ width: 180, height: 180, flex: 'none' }}>
        <ResponsiveContainer>
          <PieChart title={title}>
            <Pie data={shown} dataKey="value" nameKey="label" innerRadius="62%" outerRadius="100%" stroke="var(--flaeche)" strokeWidth={2} isAnimationActive={false}>
              {shown.map((s) => <Cell key={s.key} fill={s.color} />)}
            </Pie>
            <Tooltip formatter={(v) => formatEUR(Number(v))} />
          </PieChart>
        </ResponsiveContainer>
      </div>
      <ul className="liste">
        {shown.map((s) => (
          <li key={s.key}>
            <span className="punkt" style={{ background: s.color }} />
            {s.label}
            <span className="rechts">
              {formatEUR(s.value)} <span className="leise klein">{formatPct(total ? s.value / total : null)}</span>
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}
