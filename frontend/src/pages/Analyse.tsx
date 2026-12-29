import type { ReactNode } from 'react'
import { api, colorFor, type Allocation, type Development, type EtfInfo, type Overview } from '../api'
import Donut from '../components/Donut'
import { Gewinner, Jahre, Mischung, Positionen, Zuwachs } from '../components/Entwicklung'
import EtfDaten from '../components/EtfDaten'
import Verlauf from '../components/Verlauf'
import Weltkarte, { countryName } from '../components/Weltkarte'
import Zeile from '../components/Zeile'
import { formatEUR, formatPct } from '../format'
import { useLoad } from '../useLoad'

const TYPE = [['etf', 'ETFs', '#29A383'], ['stock', 'Aktien', '#0090FF'], ['crypto', 'Krypto', '#D6409F']] as const
const REGION_COLOR: Record<string, string> = {
  'Industrieländer': '#29A383', 'Schwellenländer': '#D28E05', 'Sonstige': '#0090FF', 'Krypto': '#D6409F', 'Unbekannt': '#7B7B7B',
}
const label = (k: string) => (k.length === 2 ? countryName(k) : k)
const NO_NAME = ['Krypto', 'Unbekannt', 'Cash/Sonstiges', 'XX']

interface Data { ov: Overview; a: Allocation; dev: Development; etfs: EtfInfo[] }
interface Topic {
  id: string; group: string; title: string; info?: string
  need: 'invested' | 'two' | 'etfs' | null
  short: (d: Data) => string | null
  el: (d: Data, reload: () => void) => ReactNode
}

/** Größter Eintrag als Kurzinfo, z. B. "IT 23,4 %". `name` nur für Länder: "IT" ist sonst der Sektor, nicht Italien. */
const biggest = (o: Record<string, number>, total: number, name = (k: string) => k) => {
  const [k, v] = Object.entries(o).filter(([x]) => !NO_NAME.includes(x)).sort((x, y) => y[1] - x[1])[0] ?? []
  return k && v ? `${name(k)} ${formatPct(v / total)}` : null
}

const TOPICS: Topic[] = [
  { id: 'konten', group: 'Heute', title: 'Wo dein Geld liegt', need: null,
    short: ({ ov }) => `${ov.by_account.filter((a) => a.value > 0).length} Konten`,
    el: ({ ov }) => <>
      <Donut title="Verteilung nach Konto" slices={ov.by_account.map((a) => ({ key: String(a.account_id), label: a.name, value: a.value, color: colorFor(a.account_id) }))} />
      <h3 style={{ margin: '28px 0 8px' }}>Verlauf je Konto</h3><Verlauf ov={ov} split />
    </> },
  { id: 'art', group: 'Heute', title: 'ETFs, Aktien, Krypto', need: 'invested',
    short: ({ a }) => biggest({ ETFs: a.by_type.etf, Aktien: a.by_type.stock, 'Krypto ': a.by_type.crypto }, a.total_invested),
    el: ({ a }) => <Donut title="Aufteilung nach Art" slices={TYPE.map(([k, l, c]) => ({ key: k, label: l, value: a.by_type[k], color: c }))} /> },
  { id: 'regionen', group: 'Heute', title: 'Regionen', need: 'invested',
    short: ({ a }) => a.by_region['Schwellenländer'] ? `Schwellenländer ${formatPct(a.by_region['Schwellenländer'] / a.total_invested)}` : null,
    el: ({ a }) => <><Donut title="Aufteilung nach Region" slices={Object.entries(a.by_region).map(([k, v]) => ({ key: k, label: k, value: v, color: REGION_COLOR[k] ?? '#7B7B7B' }))} /><Abdeckung a={a} /></> },
  { id: 'sektoren', group: 'Heute', title: 'Sektoren', need: 'invested',
    short: ({ a }) => biggest(a.by_sector, a.total_invested), el: ({ a }) => <Sektoren a={a} /> },
  { id: 'laender', group: 'Heute', title: 'Länder', need: 'invested',
    short: ({ a }) => biggest(a.by_country, a.total_invested, label), el: ({ a }) => <Laender a={a} /> },
  { id: 'positionen', group: 'Heute', title: 'Größte Positionen', need: 'invested', info: 'Anteil am Gesamtvermögen im neuesten Stand.',
    short: ({ dev }) => dev.concentration.warnings.length ? 'Klumpenrisiko' : 'gut verteilt', el: ({ dev }) => <Positionen data={dev} /> },
  { id: 'zuwachs', group: 'Verlauf', title: 'Woher der Zuwachs kommt', need: 'two', info: 'Je Zeitraum zwischen zwei Ständen: Kurse, Zukäufe und dein Cash.',
    short: ({ dev }) => { const s = dev.periods.reduce((x, p) => x + p.price_effect, 0); return `Kurse ${s >= 0 ? '+' : ''}${formatEUR(s)}` }, el: ({ dev }) => <Zuwachs data={dev} /> },
  { id: 'gewinner', group: 'Verlauf', title: 'Gewinner und Verlierer', need: 'two', info: 'Kursänderung seit dem ersten Stand mit Kurs.',
    short: ({ dev }) => dev.movers[0] ? `${dev.movers[0].change_pct >= 0 ? '+' : ''}${formatPct(dev.movers[0].change_pct)}` : null, el: ({ dev }) => <Gewinner data={dev} /> },
  { id: 'mischung', group: 'Verlauf', title: 'Mischung und Cashquote', need: 'two', info: 'Anteile am Gesamtvermögen je Stand; die Linie ist die Cashquote.',
    short: ({ ov }) => `${formatPct(ov.latest?.cash_quote)} Cash`, el: ({ dev }) => <Mischung data={dev} /> },
  { id: 'jahre', group: 'Verlauf', title: 'Jahresvergleich', need: 'two', info: 'Zuwachs seit Ende des Vorjahres, im ersten Jahr seit dem ersten Stand.',
    short: ({ dev }) => { const y = dev.years.at(-1); return y ? `${y.year}: ${y.delta_abs >= 0 ? '+' : ''}${formatPct(y.delta_pct)}` : null }, el: ({ dev }) => <Jahre data={dev} /> },
  { id: 'etf', group: 'Daten', title: 'ETF-Anteile pflegen', need: 'etfs',
    short: ({ a }) => a.missing_weights.length ? `${a.missing_weights.length} fehlen` : 'vollständig',
    el: ({ etfs, a }, reload) => <EtfDaten etfs={etfs} missing={a.missing_weights} onChange={reload} /> },
]

const has = (t: Topic, { a, dev, etfs }: Data) =>
  t.need === 'invested' ? a.total_invested > 0 : t.need === 'two' ? dev.mix.length >= 2 : t.need === 'etfs' ? etfs.length > 0 : true
const MISSING = {
  invested: 'Dafür braucht es einen Stand mit ETFs, Aktien oder Krypto.',
  two: 'Dafür braucht es mindestens zwei Stände. Trag ältere Monate in der Tabelle nach.',
  etfs: 'Du hast noch keinen ETF mit ISIN angelegt.',
}

export default function Analyse({ topic }: { topic: string }) {
  const { data, error, reload } = useLoad<Data>(async () => {
    const [ov, a, dev, etfs] = await Promise.all([
      api.get<Overview>('/api/analysis/overview'), api.get<Allocation>('/api/analysis/allocation'),
      api.get<Development>('/api/analysis/development'), api.get<EtfInfo[]>('/api/etf')])
    return { ov, a, dev, etfs }
  })
  if (error) return <p className="fehler">{error}</p>
  if (!data) return null
  if (!data.ov.latest) {
    return (
      <section className="panel leer">
        <h2>Noch nichts zu analysieren</h2>
        <p className="leise">Sobald dein erster Stand in der Tabelle steht, siehst du hier, wie dein Geld verteilt ist.</p>
        <a className="knopf" href="#/tabelle">Zur Tabelle</a>
      </section>
    )
  }
  const i = Math.max(0, TOPICS.findIndex((t) => t.id === topic)) // am PC steht neben der Liste immer ein Thema
  const t = TOPICS[i]
  const next = TOPICS[(i + 1) % TOPICS.length]
  return (
    <div className={`themen${topic ? ' offen' : ''}`}>
      <div className="themen-liste">
        <h1 className="seitentitel">Analyse</h1>
        {['Heute', 'Verlauf', 'Daten'].map((g) => (
          <section key={g}>
            <h2 className="gruppe">{g}</h2>
            <div className="panel zeilen">
              {TOPICS.filter((x) => x.group === g).map((x) => (
                <Zeile key={x.id} href={`#/analyse/${x.id}`} title={x.title} value={has(x, data) ? x.short(data) : null} current={x === t} />
              ))}
            </div>
          </section>
        ))}
      </div>
      <div className="thema">
        <a className="zurueck" href="#/analyse">Analyse</a>
        <h1 className="seitentitel">{t.title}</h1>
        {t.info && <p className="leise" style={{ marginTop: 4 }}>{t.info}</p>}
        <section className="panel" style={{ margin: '16px 0' }}>
          {has(t, data) ? t.el(data, reload) : <p className="leise">{t.need && MISSING[t.need]}</p>}
        </section>
        <div className="panel zeilen weiter"><Zeile href={`#/analyse/${next.id}`} title={next.title} sub="Weiter" /></div>
      </div>
    </div>
  )
}

function Abdeckung({ a }: { a: Allocation }) {
  if ((a.coverage ?? 0) >= 0.995 && !a.missing_weights.length) return null
  return (
    <p className={`hinweis ${(a.coverage ?? 0) < 0.9 ? 'warn' : ''}`} style={{ marginTop: 20 }}>
      Die Anteile sind für {formatPct(a.coverage)} deiner {formatEUR(a.total_invested)} bekannt.
      {a.missing_weights.length > 0 && <> <a href="#/analyse/etf">Fehlende ETF-Anteile ergänzen</a></>}
    </p>
  )
}

function Sektoren({ a }: { a: Allocation }) {
  const T = a.total_invested
  const rows = Object.entries(a.by_sector).sort((x, y) => y[1] - x[1])
  const max = rows[0]?.[1] || 1
  return (
    <>
      <ul className="liste balken">
        {rows.map(([k, v]) => (
          <li key={k}>
            <span>{k}</span><span className="rechts">{formatPct(v / T)} <span className="leise klein">{formatEUR(v)}</span></span>
            <span className="balken-spur" aria-hidden><span style={{ width: `${(v / max) * 100}%`, background: k === 'Unbekannt' ? '#7B7B7B' : 'var(--akzent)' }} /></span>
          </li>
        ))}
      </ul>
      <Abdeckung a={a} />
    </>
  )
}

function Laender({ a }: { a: Allocation }) {
  const T = a.total_invested
  const countries = Object.entries(a.by_country).filter(([, v]) => v > 0).sort((x, y) => y[1] - x[1])
  return (
    <>
      <Weltkarte byCountry={a.by_country} total={T} />
      <ul className="liste" style={{ marginTop: 12 }}>
        {countries.map(([k, v]) => (
          <li key={k}>{label(k)}<span className="rechts">{formatPct(v / T)} <span className="leise klein">{formatEUR(v)}</span></span></li>
        ))}
      </ul>
      <details style={{ marginTop: 16 }}>
        <summary>Ohne Anteil: {a.countries_without_exposure.length} Länder</summary>
        <p className="leise klein" style={{ marginTop: 8 }}>
          {a.countries_without_exposure.map(countryName).sort((x, y) => x.localeCompare(y, 'de')).join(', ')}
        </p>
      </details>
      <Abdeckung a={a} />
    </>
  )
}
