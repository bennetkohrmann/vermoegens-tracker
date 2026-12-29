import { describe, expect, it } from 'vitest'
import { formatDate, formatEUR, formatNum, formatPct, parseDE } from './format'

const n = (s: string) => s.replace(/ | /g, ' ')

describe('format', () => {
  it('formatEUR', () => {
    expect(n(formatEUR(48230))).toBe('48.230 €')
    expect(n(formatEUR(12.5))).toBe('12,50 €')
    expect(n(formatEUR(-1500))).toBe('-1.500 €')
  })
  it('formatPct', () => {
    expect(n(formatPct(0.024))).toBe('2,4 %')
    expect(formatPct(null)).toBe('–')
  })
  it('parseDE', () => {
    expect(parseDE('1.234,56')).toBe(1234.56)
    expect(parseDE('12,5')).toBe(12.5)
    expect(parseDE('1234.5')).toBe(1234.5)
    expect(parseDE('')).toBeNull()
    expect(parseDE('abc')).toBeNull()
  })
  it('formatNum', () => {
    expect(formatNum(2161.817773, 2)).toBe('2.161,82')
    expect(formatNum(162.179993, 4)).toBe('162,18')
    expect(formatNum(0.12345678)).toBe('0,12345678')
    expect(formatNum(null)).toBe('')
  })
  it('parseDE liest Tausenderpunkte ohne Komma', () => {
    expect(parseDE('5.000')).toBe(5000)
    expect(parseDE('1.000.000')).toBe(1000000)
    expect(parseDE('1.5')).toBe(1.5)
  })
  it('formatNum und parseDE sind umkehrbar', () => {
    for (const x of [1500, 1e6, 0.5, 2161.82, 0.12345678]) expect(parseDE(formatNum(x, 8))).toBe(x)
    expect(parseDE(formatNum(5000, 2))).toBe(5000)
  })
  it('formatDate', () => {
    expect(formatDate('2026-12-16')).toBe('16.12.2026')
  })
  it('parseDE: Dezimalpunkt mit führender Null ist kein Tausenderpunkt', () => {
    expect(parseDE('0.123')).toBe(0.123)
    expect(parseDE('0,5')).toBe(0.5)
  })
})
