import { useState } from 'react'
import { api } from '../api'

export default function Login({ onOk }: { onOk: () => void }) {
  const [code, setCode] = useState('')
  const [error, setError] = useState<string | null>(null)
  return (
    <form className="anmeldung" onSubmit={(e) => { e.preventDefault(); api.post('/api/login', { code }).then(onOk, (x: Error) => setError(x.message)) }}>
      <img src={`${import.meta.env.BASE_URL}icon-192.png`} alt="" width={72} height={72} />
      <h1 className="seitentitel">Dein Vermögen</h1>
      <p className="leise">Gib einmal den Zugangscode ein. Er steht am PC im Fenster von handy.bat.</p>
      <input aria-label="Zugangscode" inputMode="numeric" autoComplete="one-time-code" autoFocus placeholder="1234 5678" value={code} onChange={(e) => setCode(e.target.value)} />
      {error && <p className="fehler" role="alert">{error}</p>}
      <button className="knopf" disabled={!code.trim()}>Öffnen</button>
    </form>
  )
}
