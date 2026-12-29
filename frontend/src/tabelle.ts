import type { Account, PosValue, Position, Snapshot, TableData } from './api'

const TYPE_ORDER = { bank: 0, broker: 1, crypto: 2 } as const

/** Aktive Konten plus inaktive, die in irgendeiner Zeile einen Wert haben. Banken, dann Depots, dann Krypto. */
export function visibleAccounts(data: TableData): Account[] {
  const used = new Set<number>()
  const posAcc = new Map(data.positions.map((p) => [String(p.id), p.account_id]))
  for (const r of data.rows) {
    for (const [a, v] of Object.entries(r.cash)) if (v != null) used.add(Number(a))
    for (const [p, v] of Object.entries(r.positions))
      if (v.quantity != null || v.price != null || v.value != null) used.add(posAcc.get(p) ?? -1)
  }
  return data.accounts
    .filter((a) => a.active || used.has(a.id))
    .sort((a, b) => TYPE_ORDER[a.type] - TYPE_ORDER[b.type] || a.sort - b.sort || a.id - b.id)
}

export const posValue = (v?: PosValue) =>
  v == null ? 0 : v.value ?? (v.quantity != null && v.price != null ? v.quantity * v.price : 0)

export function accountTotal(row: Snapshot, account: Account, positions: Position[]): number {
  let s = row.cash[String(account.id)] ?? 0
  for (const p of positions) if (p.account_id === account.id) s += posValue(row.positions[String(p.id)])
  return s
}

export const rowTotal = (row: Snapshot, accounts: Account[], positions: Position[]) =>
  accounts.reduce((s, a) => s + accountTotal(row, a, positions), 0)

const MONTHS = ['Jan', 'Feb', 'Mär', 'Apr', 'Mai', 'Jun', 'Jul', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez']
export const monthLabel = (date: string) => `${MONTHS[Number(date.slice(5, 7)) - 1]} ${date.slice(2, 4)}`
