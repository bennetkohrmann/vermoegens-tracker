import { geoNaturalEarth1, geoPath } from 'd3-geo'
import { useMemo, useState } from 'react'
import { feature } from 'topojson-client'
import type { GeometryCollection, Topology } from 'topojson-specification'
import world from 'world-atlas/countries-110m.json'
import { formatEUR, formatPct } from '../format'

// world-atlas nutzt numerische ISO-3166-Codes
const NUM_TO_A2: Record<string, string> = {
  '840': 'US', '124': 'CA', '040': 'AT', '056': 'BE', '208': 'DK', '246': 'FI', '250': 'FR', '276': 'DE', '372': 'IE',
  '376': 'IL', '380': 'IT', '528': 'NL', '578': 'NO', '620': 'PT', '724': 'ES', '752': 'SE', '756': 'CH', '826': 'GB',
  '036': 'AU', '344': 'HK', '392': 'JP', '554': 'NZ', '702': 'SG', '076': 'BR', '152': 'CL', '170': 'CO', '484': 'MX',
  '604': 'PE', '203': 'CZ', '818': 'EG', '300': 'GR', '348': 'HU', '414': 'KW', '616': 'PL', '634': 'QA', '682': 'SA',
  '710': 'ZA', '792': 'TR', '784': 'AE', '156': 'CN', '356': 'IN', '360': 'ID', '410': 'KR', '458': 'MY', '608': 'PH',
  '158': 'TW', '764': 'TH', '032': 'AR', '704': 'VN', '566': 'NG', '404': 'KE', '504': 'MA', '586': 'PK', '642': 'RO',
  '398': 'KZ', '442': 'LU', '060': 'BM', '136': 'KY', '832': 'JE', '446': 'MO', '858': 'UY', '352': 'IS', '048': 'BH', '643': 'RU',
}

export const countryName = (() => {
  const dn = new Intl.DisplayNames('de', { type: 'region' })
  return (iso: string) => { try { return dn.of(iso) ?? iso } catch { return iso } }
})()

const W = 960, H = 470

export default function Weltkarte({ byCountry, total }: { byCountry: Record<string, number>; total: number }) {
  const [hover, setHover] = useState<string | null>(null)
  const shapes = useMemo(() => {
    const topo = world as unknown as Topology<{ countries: GeometryCollection }>
    const all = feature(topo, topo.objects.countries)
    const fc = { ...all, features: all.features.filter((f) => String(f.id) !== '010') } // ohne Antarktis
    const path = geoPath(geoNaturalEarth1().fitSize([W, H], fc))
    return fc.features.map((f) => ({ id: NUM_TO_A2[String(f.id)] ?? null, num: String(f.id), name: String((f.properties as { name?: string } | null)?.name ?? ''), d: path(f) ?? '' }))
  }, [])
  const max = Math.max(0, ...Object.entries(byCountry).filter(([k]) => k.length === 2).map(([, v]) => v))
  const fill = (iso: string | null) => {
    const v = iso ? byCountry[iso] ?? 0 : 0
    if (v <= 0) return '#313131'
    const t = Math.sqrt(v / max) // Wurzel, damit kleine Anteile sichtbar bleiben
    return `color-mix(in oklab, var(--akzent) ${Math.round(20 + 80 * t)}%, #114837)`
  }
  const hv = hover ? byCountry[hover] ?? 0 : 0
  return (
    <figure style={{ margin: 0 }}>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Weltkarte: Anteil je Land" style={{ width: '100%', height: 'auto', display: 'block' }}>
        {shapes.map((s) => (
          <path key={s.num} d={s.d} fill={fill(s.id)} stroke="var(--flaeche)" strokeWidth={0.5}
            onMouseEnter={() => setHover(s.id ?? `name:${s.name}`)} onMouseLeave={() => setHover(null)}
            onClick={() => setHover(s.id ?? `name:${s.name}`)}>
            <title>{s.id ? `${countryName(s.id)}: ${formatPct(total ? (byCountry[s.id] ?? 0) / total : 0)}` : s.name}</title>
          </path>
        ))}
      </svg>
      <figcaption className="leise klein" style={{ minHeight: '1.5em' }} aria-live="polite">
        {hover && !hover.startsWith('name:') ? `${countryName(hover)}: ${hv > 0 ? `${formatPct(hv / total)} · ${formatEUR(hv)}` : 'kein Anteil'}`
          : hover ? `${hover.slice(5)}: kein Anteil` : 'Tippe ein Land an, um seinen Anteil zu sehen.'}
      </figcaption>
    </figure>
  )
}
