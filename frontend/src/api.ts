export type AccountType = 'bank' | 'broker' | 'crypto'
export type PositionType = 'etf' | 'stock' | 'crypto'

export interface Account { id: number; name: string; type: AccountType; active: boolean; sort: number }
export interface Position {
  id: number; account_id: number; name: string; type: PositionType
  isin: string | null; ticker: string | null; coin_id: string | null
  country: string | null; sector: string | null; currency: string | null
}
export interface PosValue { quantity: number | null; price: number | null; value: number | null; price_stale: boolean }
export interface Snapshot { date: string; cash: Record<string, number | null>; positions: Record<string, PosValue> }

export interface Overview {
  latest: null | {
    date: string; total: number; free_cash: number; invested: number
    cash_quote: number | null; invested_quote: number | null
    delta_abs: number | null; delta_pct: number | null; avg_monthly_growth: number | null
  }
  by_account: { account_id: number; name: string; type: AccountType; value: number }[]
  history: { date: string; total: number; by_account: Record<string, number> }[]
  trend: { date: string; value: number }[]
}

export interface Allocation {
  date: string | null; total_invested: number; coverage: number | null
  by_type: Record<PositionType, number>
  by_region: Record<string, number>; by_sector: Record<string, number>; by_country: Record<string, number>
  countries_without_exposure: string[]
  weights_as_of: Record<string, string>; missing_weights: string[]
}

export interface TableData { accounts: Account[]; positions: Position[]; rows: Snapshot[] }

export interface Development {
  periods: { from: string; to: string; price_effect: number; flows: number; cash_change: number; other: number }[]
  movers: { position_id: number; name: string; type: PositionType; first_date: string; last_date: string; change_pct: number }[]
  mix: { date: string; etf: number; stock: number; crypto: number; cash: number; cash_quote: number | null }[]
  years: { year: number; date: string; total: number; delta_abs: number; delta_pct: number | null; basis: 'vorjahr' | 'erster_stand'; running: boolean }[]
  concentration: {
    top: { position_id: number; name: string; type: PositionType; value: number; share: number }[]
    warnings: { name: string; share: number }[]
  }
}

export interface EtfInfo { isin: string; name: string; source: string | null; as_of: string | null; url: string | null }

/** Online-Demo ohne Server: liest gespeicherte Antworten mit erfundenen Daten, ändert nichts. */
export const DEMO = import.meta.env.VITE_DEMO === '1'

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  if (import.meta.env.VITE_DEMO === '1') {
    const saved = (await import('./demo.json')).default as unknown as Record<string, T>
    if (method === 'GET' && path in saved) return structuredClone(saved[path])
    throw new Error('Das ist nur eine Demo. Hier wird nichts gespeichert oder abgerufen.')
  }
  const init: RequestInit = { method }
  if (body instanceof FormData) init.body = body
  else if (body !== undefined) {
    init.body = JSON.stringify(body)
    init.headers = { 'Content-Type': 'application/json' }
  }
  const r = await fetch(path, init)
  if (!r.ok) {
    if (r.status === 401 && path !== '/api/login') dispatchEvent(new Event('vt-gesperrt'))
    const detail = await r.json().then((j) => j.detail, () => null)
    throw new Error(typeof detail === 'string' ? detail : `Fehler ${r.status}`)
  }
  return r.status === 204 ? (undefined as T) : r.json()
}

export const api = {
  get: <T>(p: string) => request<T>('GET', p),
  post: <T>(p: string, b?: unknown) => request<T>('POST', p, b),
  put: <T>(p: string, b?: unknown) => request<T>('PUT', p, b),
  patch: <T>(p: string, b?: unknown) => request<T>('PATCH', p, b),
  del: (p: string) => request<void>('DELETE', p),
}

/** Feste Farbe je Konto, gleich in allen Diagrammen. */
export const SERIES = ['#29A383', '#F76B15', '#0090FF', '#D6409F', '#D28E05', '#6E56CF', '#00A2C7', '#E5484D', '#9887EF', '#0AAC23']
export const colorFor = (id: number) => SERIES[(id - 1) % SERIES.length]

export const TYPE_LABEL: Record<AccountType, string> = { bank: 'Bankkonto', broker: 'Depot', crypto: 'Krypto' }
