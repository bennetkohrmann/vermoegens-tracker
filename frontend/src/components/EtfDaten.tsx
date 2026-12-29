import { useState } from 'react'
import { api, type EtfInfo } from '../api'
import { formatDate } from '../format'

const TEMPLATE = 'dimension;key;weight\ncountry;USA;70\ncountry;Japan;6\nsector;IT;25\nsector;Finanzen;15\n'

export default function EtfDaten({ etfs, missing, onChange }: { etfs: EtfInfo[]; missing: string[]; onChange: () => void }) {
  const [msg, setMsg] = useState<{ isin: string; text: string; ok: boolean } | null>(null)
  const run = (isin: string, p: Promise<unknown>, ok: string) =>
    p.then(() => { setMsg({ isin, text: ok, ok: true }); onChange() }, (e: Error) => setMsg({ isin, text: e.message, ok: false }))
  return (
    <>
      <p className="leise klein" style={{ marginBottom: 20, maxWidth: '72ch' }}>
        Für iShares-ETFs reicht der Link zur Produktseite auf ishares.com – die App holt die Anteile dann selbst.
        Bei anderen Anbietern lädst du die Positionsliste (CSV) von deren Website hoch oder trägst die Anteile ein.
      </p>
      <div className="stack" style={{ gap: 20 }}>
        {etfs.map((e) => <EtfZeile key={e.isin} e={e} isMissing={missing.includes(e.isin)} run={run} msg={msg?.isin === e.isin ? msg : null} />)}
      </div>
    </>
  )
}

function EtfZeile({ e, isMissing, run, msg }: {
  e: EtfInfo; isMissing: boolean; msg: { text: string; ok: boolean } | null
  run: (isin: string, p: Promise<unknown>, ok: string) => void
}) {
  const [url, setUrl] = useState(e.url ?? '')
  const [manual, setManual] = useState<string | null>(null)
  const upload = (text: string | Blob, name = 'gewichte.csv') => {
    const fd = new FormData()
    fd.append('file', typeof text === 'string' ? new Blob([text], { type: 'text/csv' }) : text, name)
    return api.post(`/api/etf/${e.isin}/upload`, fd)
  }
  return (
    <div style={{ borderLeft: `3px solid ${isMissing ? 'var(--gold)' : 'var(--akzent)'}`, paddingLeft: 16 }}>
      <div className="row">
        <strong>{e.name}</strong><span className="leise klein">{e.isin}</span>
        <span className="rechts klein">{e.as_of ? `Anteile vom ${formatDate(e.as_of)} (${e.source})` : <span style={{ color: 'var(--gold)' }}>Anteile fehlen</span>}</span>
      </div>
      <div className="row" style={{ marginTop: 8 }}>
        <input aria-label={`iShares-Link für ${e.name}`} placeholder="https://www.ishares.com/de/…" value={url} onChange={(ev) => setUrl(ev.target.value)} style={{ flex: '1 1 260px' }} />
        <button className="knopf zweit" disabled={!url.trim()} onClick={() => run(e.isin,
          (url !== e.url ? api.put(`/api/etf/${e.isin}/source`, { url: url.trim() }) : Promise.resolve()).then(() => api.post(`/api/etf/${e.isin}/refresh`)),
          'Anteile von iShares geholt.')}>{e.url ? 'Aktualisieren' : 'Von iShares holen'}</button>
        <label className="knopf still klein" style={{ cursor: 'pointer' }}>Datei hochladen
          <input type="file" accept=".csv,text/csv" hidden onChange={(ev) => {
            const f = ev.target.files?.[0]; if (f) run(e.isin, upload(f, f.name), 'Datei eingelesen.')
          }} /></label>
        <button className="knopf still klein" onClick={() => setManual(manual === null ? TEMPLATE : null)}>Anteile eintragen</button>
      </div>
      {manual !== null && (
        <div className="stack" style={{ gap: 8, marginTop: 8 }}>
          <label className="feld">Eine Zeile je Anteil: country oder sector; Name; Prozent
            <textarea value={manual} onChange={(ev) => setManual(ev.target.value)} rows={7}
              style={{ font: 'inherit', fontSize: '0.875rem', padding: 8, borderRadius: 'var(--radius-klein)', border: '1px solid var(--linie)' }} /></label>
          <div><button className="knopf" onClick={() => run(e.isin, upload(manual), 'Anteile gespeichert.')}>Anteile speichern</button></div>
        </div>
      )}
      {msg && <p className={msg.ok ? 'hinweis' : 'fehler'} style={{ marginTop: 8 }} role="status">{msg.text}</p>}
    </div>
  )
}
