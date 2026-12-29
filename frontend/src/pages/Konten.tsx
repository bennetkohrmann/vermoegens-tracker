import { useState } from 'react'
import { api, colorFor, TYPE_LABEL, type Account, type AccountType, type Position, type PositionType } from '../api'
import Zeile from '../components/Zeile'
import { useLoad } from '../useLoad'

const GROUPS: { type: AccountType; title: string; example: string }[] = [
  { type: 'bank', title: 'Bankkonten', example: 'z. B. DKB Girokonto' },
  { type: 'broker', title: 'Depots', example: 'z. B. Trade Republic' },
  { type: 'crypto', title: 'Krypto', example: 'z. B. Bitvavo' },
]

const COINS = ['bitcoin', 'ethereum', 'solana', 'ripple', 'cardano', 'polkadot', 'dogecoin', 'chainlink']

export default function Konten({ accountId }: { accountId: string }) {
  const { data, error, reload } = useLoad(async () => {
    const accounts = await api.get<Account[]>('/api/accounts')
    const positions = Object.fromEntries(await Promise.all(accounts.map(async (a) =>
      [a.id, await api.get<Position[]>(`/api/accounts/${a.id}/positions`)] as const)))
    return { accounts, positions }
  })
  const [msg, setMsg] = useState<string | null>(null)
  const act = (p: Promise<unknown>) => p.then(() => { setMsg(null); reload() }, (e: Error) => setMsg(e.message))

  if (error) return <p className="fehler">{error}</p>
  if (!data) return null
  const account = data.accounts.find((a) => String(a.id) === accountId)
  if (account) {
    return (
      <div className="schmal">
        <a className="zurueck immer" href="#/konten">Konten</a>
        {msg && <p className="fehler" role="alert" style={{ marginBottom: 16 }}>{msg}</p>}
        <AccountBlock key={account.id} account={account} positions={data.positions[account.id] ?? []} act={act} />
      </div>
    )
  }
  return (
    <div className="schmal">
      <h1 className="seitentitel">Konten</h1>
      {msg && <p className="fehler" role="alert">{msg}</p>}
      {GROUPS.map((g) => {
        const accounts = data.accounts.filter((a) => a.type === g.type)
        return accounts.length > 0 && (
          <section key={g.type}>
            <h2 className="gruppe">{g.title}</h2>
            <div className="panel zeilen">
              {accounts.map((a) => {
                const n = data.positions[a.id]?.length ?? 0
                return <Zeile key={a.id} href={`#/konten/${a.id}`} title={a.name} color={colorFor(a.id)}
                  value={!a.active ? 'deaktiviert' : a.type === 'bank' ? null : n === 1 ? '1 Position' : `${n} Positionen`} />
              })}
            </div>
          </section>
        )
      })}
      <h2 className="gruppe">Neues Konto</h2>
      <section className="panel"><AddAccount act={act} /></section>
    </div>
  )
}

type Act = (p: Promise<unknown>) => void

function AddAccount({ act }: { act: Act }) {
  const [name, setName] = useState('')
  const [type, setType] = useState<AccountType>('bank')
  return (
    <form className="row" onSubmit={(e) => { e.preventDefault(); if (name.trim()) { act(api.post('/api/accounts', { name: name.trim(), type })); setName('') } }}>
      <select aria-label="Art des Kontos" value={type} onChange={(e) => setType(e.target.value as AccountType)}>
        {GROUPS.map((g) => <option key={g.type} value={g.type}>{TYPE_LABEL[g.type]}</option>)}
      </select>
      <input aria-label="Name des neuen Kontos" placeholder={GROUPS.find((g) => g.type === type)?.example} value={name} onChange={(e) => setName(e.target.value)} style={{ flex: '1 1 180px' }} />
      <button className="knopf" disabled={!name.trim()}>Hinzufügen</button>
    </form>
  )
}

function AccountBlock({ account: a, positions, act }: { account: Account; positions: Position[]; act: Act }) {
  const [name, setName] = useState(a.name)
  return (
    <>
      <h1 className="seitentitel">{a.name}</h1>
      <p className="leise">{TYPE_LABEL[a.type]}{!a.active && ', deaktiviert'}</p>
      {a.type !== 'bank' && (
        <>
          <h2 className="gruppe">Positionen</h2>
          <section className="panel">
            {positions.length > 0 && <ul className="liste positionen">{positions.map((p) => <PositionRow key={p.id} p={p} act={act} />)}</ul>}
            <AddPosition account={a} act={act} />
          </section>
        </>
      )}
      <h2 className="gruppe">Einstellungen</h2>
      <section className="panel stack">
        <label className="feld">Name
          <input value={name} onChange={(e) => setName(e.target.value)}
            onBlur={() => name.trim() && name !== a.name && act(api.patch(`/api/accounts/${a.id}`, { name: name.trim() }))} /></label>
        <div className="row">
          <button className="knopf zweit" onClick={() => act(api.patch(`/api/accounts/${a.id}`, { active: !a.active }))}>{a.active ? 'Deaktivieren' : 'Aktivieren'}</button>
          <button className="knopf still minus" onClick={() => confirm(`„${a.name}“ löschen?`) && act(api.del(`/api/accounts/${a.id}`).then(() => { location.hash = '#/konten' }))}>Löschen</button>
        </div>
      </section>
    </>
  )
}

function Cell({ value, label, onSave }: { value: string | null; label: string; onSave: (v: string | null) => void }) {
  const [v, setV] = useState(value ?? '')
  return <label className="feld">{label}<input value={v} onChange={(e) => setV(e.target.value)} placeholder="–"
    onBlur={() => v !== (value ?? '') && onSave(v.trim() || null)} /></label>
}

const TYPE: Record<PositionType, string> = { etf: 'ETF', stock: 'Aktie', crypto: 'Krypto' }

function PositionRow({ p, act }: { p: Position; act: Act }) {
  const save = (field: string) => (v: string | null) => act(api.patch(`/api/positions/${p.id}`, { [field]: v }))
  return (
    <li>
      <strong>{p.name}</strong>
      <span className="leise klein">{TYPE[p.type]}{p.isin && `, ${p.isin}`}</span>
      <div className="felder">
        {p.type === 'crypto' ? <Cell value={p.coin_id} label="Coin-ID" onSave={save('coin_id')} /> : <Cell value={p.ticker} label="Ticker" onSave={save('ticker')} />}
        {p.type === 'stock' && <><Cell value={p.country} label="Land" onSave={save('country')} /><Cell value={p.sector} label="Sektor" onSave={save('sector')} /></>}
      </div>
    </li>
  )
}

interface Hit { ticker: string; name: string; exchange: string }

function AddPosition({ account, act }: { account: Account; act: Act }) {
  const [open, setOpen] = useState(false)
  const [f, setF] = useState({ isin: '', ticker: '', name: '', type: 'etf' as PositionType, country: '', sector: '', coin_id: '' })
  const [hits, setHits] = useState<Hit[] | null>(null)
  const [busy, setBusy] = useState<string | null>(null)
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value })

  if (!open) return <button className="knopf zweit" onClick={() => setOpen(true)}>+ Position hinzufügen</button>

  const search = async () => {
    setBusy('Suche …')
    try { setHits(await api.get<Hit[]>(`/api/prices/search?isin=${encodeURIComponent(f.isin.trim())}`)) } catch (e) { setBusy((e as Error).message); return }
    setBusy(null)
  }
  const pick = async (h: Hit) => {
    const next = { ...f, ticker: h.ticker, name: f.name || h.name }
    setF(next); setHits(null)
    if (next.type === 'stock') {
      try {
        const info = await api.get<{ country: string | null; sector: string | null }>(`/api/prices/info?ticker=${encodeURIComponent(h.ticker)}`)
        setF({ ...next, country: info.country ?? '', sector: info.sector ?? '' })
      } catch { /* Land/Sektor dann von Hand */ }
    }
  }
  const crypto = account.type === 'crypto'
  const body = crypto
    ? { name: f.name || f.coin_id, type: 'crypto', coin_id: f.coin_id.trim().toLowerCase() }
    : { name: f.name, type: f.type, isin: f.isin.trim() || null, ticker: f.ticker.trim() || null, country: f.country || null, sector: f.sector || null }
  const valid = crypto ? !!f.coin_id.trim() : !!f.name.trim()

  return (
    <form className="stack" style={{ gap: 12, background: 'var(--grund)', padding: 16, borderRadius: 'var(--radius-klein)', marginTop: 8 }}
      onSubmit={(e) => { e.preventDefault(); act(api.post(`/api/accounts/${account.id}/positions`, body)); setOpen(false) }}>
      {crypto ? (
        <div className="row">
          <label className="feld">Coin (CoinGecko-ID)
            <input list="coins" value={f.coin_id} onChange={set('coin_id')} placeholder="bitcoin" /></label>
          <datalist id="coins">{COINS.map((c) => <option key={c} value={c} />)}</datalist>
          <label className="feld">Anzeigename<input value={f.name} onChange={set('name')} placeholder="Bitcoin" /></label>
        </div>
      ) : (
        <>
          <div className="row" style={{ alignItems: 'flex-end' }}>
            <label className="feld">Art
              <select value={f.type} onChange={set('type')}><option value="etf">ETF</option><option value="stock">Aktie</option></select></label>
            <label className="feld">ISIN<input value={f.isin} onChange={set('isin')} placeholder="IE00B4L5Y983" /></label>
            <button type="button" className="knopf zweit" disabled={f.isin.trim().length < 6} onClick={search}>Ticker suchen</button>
            {busy && <span className="leise klein">{busy}</span>}
          </div>
          {hits && (hits.length === 0
            ? <p className="leise klein">Nichts gefunden. Trag den Ticker selbst ein (z. B. EUNL.DE).</p>
            : <ul className="liste klein">{hits.map((h) => (
              <li key={h.ticker}><button type="button" className="knopf still" onClick={() => pick(h)}>{h.ticker}</button>
                {h.name}<span className="rechts leise">{h.exchange}</span></li>))}</ul>)}
          <div className="row">
            <label className="feld">Ticker<input value={f.ticker} onChange={set('ticker')} placeholder="EUNL.DE" /></label>
            <label className="feld" style={{ flex: 1 }}>Name<input value={f.name} onChange={set('name')} /></label>
          </div>
          {f.type === 'stock' && (
            <div className="row">
              <label className="feld">Land<input value={f.country} onChange={set('country')} placeholder="Deutschland" /></label>
              <label className="feld">Sektor<input value={f.sector} onChange={set('sector')} placeholder="Industrie" /></label>
            </div>
          )}
        </>
      )}
      <div className="row">
        <button className="knopf" disabled={!valid}>Position speichern</button>
        <button type="button" className="knopf still" onClick={() => setOpen(false)}>Abbrechen</button>
      </div>
    </form>
  )
}
