const eur0 = new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR', maximumFractionDigits: 0 })
const eur2 = new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR', minimumFractionDigits: 2 })
const pct = new Intl.NumberFormat('de-DE', { style: 'percent', minimumFractionDigits: 1, maximumFractionDigits: 1 })
const nf = (d: number) => new Intl.NumberFormat('de-DE', { maximumFractionDigits: d })
const NUM = { 2: new Intl.NumberFormat('de-DE', { minimumFractionDigits: 2, maximumFractionDigits: 2 }), 4: nf(4), 6: nf(6), 8: nf(8) }

export const formatEUR = (n: number) => (Math.abs(n) >= 1000 ? eur0 : eur2).format(n)
export const formatPct = (n: number | null | undefined) => (n == null ? '–' : pct.format(n))
/** Für Eingabefelder: Beträge 2, Kurse 4, Stückzahlen 8 Nachkommastellen (Krypto). */
export const formatNum = (n: number | null | undefined, digits: 2 | 4 | 6 | 8 = 8) => (n == null ? '' : NUM[digits].format(n))
export const formatDate = (iso: string) => iso.split('-').reverse().join('.')

/** Akzeptiert deutsches (1.234,56) und einfaches (1234.5) Zahlenformat. */
export function parseDE(s: string): number | null {
  let t = s.trim().replace(/\s|€|%/g, '')
  if (!t) return null
  // Punkte sind Tausendertrennzeichen, wenn ein Komma folgt oder sie in Dreiergruppen stehen (5.000)
  if (t.includes(',') || /^-?[1-9]\d{0,2}(\.\d{3})+$/.test(t)) t = t.replace(/\./g, '').replace(',', '.')
  const v = Number(t)
  return Number.isFinite(v) ? v : null
}

export const today = () => new Date().toLocaleDateString('sv-SE') // YYYY-MM-DD in Ortszeit
