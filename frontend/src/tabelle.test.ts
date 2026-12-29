import { describe, expect, it } from 'vitest'
import type { Account, Position, TableData } from './api'
import { accountTotal, monthLabel, posValue, rowTotal, visibleAccounts } from './tabelle'

const acc = (id: number, type: Account['type'], active = true, sort = 0): Account => ({ id, name: `K${id}`, type, active, sort })
const pos = (id: number, account_id: number): Position => ({
  id, account_id, name: `P${id}`, type: 'etf', isin: null, ticker: null, coin_id: null, country: null, sector: null, currency: null,
})
const pv = (quantity: number | null, price: number | null, value: number | null = null) => ({ quantity, price, value, price_stale: false })

describe('tabelle', () => {
  it('visibleAccounts: inaktive nur mit Wert, Reihenfolge bank → broker → crypto', () => {
    const data: TableData = {
      accounts: [acc(1, 'crypto'), acc(2, 'broker'), acc(3, 'bank'), acc(4, 'bank', false), acc(5, 'bank', false)],
      positions: [],
      rows: [{ date: '2026-11-30', cash: { '5': 10, '4': null }, positions: {} }],
    }
    expect(visibleAccounts(data).map((a) => a.id)).toEqual([3, 5, 2, 1])
  })

  it('rowTotal und accountTotal: Cash + Stück×Kurs + Nur-Wert', () => {
    const accounts = [acc(1, 'bank'), acc(2, 'broker')]
    const positions = [pos(10, 2), pos(11, 2)]
    const row = { date: '2026-11-30', cash: { '1': 500, '2': 20 }, positions: { '10': pv(10, 100), '11': pv(null, null, 50) } }
    expect(accountTotal(row, accounts[1], positions)).toBe(1070)
    expect(rowTotal(row, accounts, positions)).toBe(1570)
  })

  it('posValue', () => {
    expect(posValue(undefined)).toBe(0)
    expect(posValue(pv(2, null))).toBe(0)
    expect(posValue(pv(2, 3, 9))).toBe(9)
  })

  it('monthLabel', () => {
    expect(monthLabel('2026-03-31')).toBe('Mär 26')
    expect(monthLabel('2025-12-16')).toBe('Dez 25')
  })
})
