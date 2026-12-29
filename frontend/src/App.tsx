import { useEffect, useState, type ReactNode } from 'react'
import Analyse from './pages/Analyse'
import Konten from './pages/Konten'
import { DEMO } from './api'
import Login from './pages/Login'
import Tabelle from './pages/Tabelle'
import Uebersicht from './pages/Uebersicht'

/** Seiten; `sub` ist der Teil nach der Seite, z. B. #/analyse/sektoren → "sektoren". */
const PAGES: { hash: string; label: string; icon: string; el: (sub: string) => ReactNode }[] = [
  { hash: '#/', label: 'Übersicht', icon: 'M4 11l8-7 8 7v9h-5v-6H9v6H4z', el: () => <Uebersicht /> },
  { hash: '#/tabelle', label: 'Tabelle', icon: 'M4 5h16v14H4zM4 10h16M4 14.5h16M10 5v14', el: () => <Tabelle /> },
  { hash: '#/analyse', label: 'Analyse', icon: 'M12 3v9h9a9 9 0 1 1-9-9zM16 3.9A9 9 0 0 1 20.1 8H16z', el: (sub) => <Analyse topic={sub} /> },
  { hash: '#/konten', label: 'Konten', icon: 'M4 7h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2zm0 0a2 2 0 0 1 2-2h11M16 13.5h.01', el: (sub) => <Konten accountId={sub} /> },
]

export default function App() {
  const [hash, setHash] = useState(location.hash || '#/')
  const [locked, setLocked] = useState(false)
  useEffect(() => {
    const on = () => {
      if (location.hash.startsWith('#/stand')) location.replace('#/tabelle') // alte Lesezeichen
      setHash(location.hash || '#/')
      scrollTo(0, 0)
    }
    const lock = () => setLocked(true)
    on()
    addEventListener('hashchange', on)
    addEventListener('vt-gesperrt', lock)
    return () => { removeEventListener('hashchange', on); removeEventListener('vt-gesperrt', lock) }
  }, [])
  if (locked) return <Login onOk={() => setLocked(false)} />
  const page = PAGES.find((p) => hash.startsWith(p.hash) && p.hash !== '#/') ?? PAGES[0]
  return (
    <div className={`shell${page.hash === '#/tabelle' ? ' breit' : ''}`}>
      <nav className="nav" aria-label="Hauptnavigation">
        <div className="marke"><img src={`${import.meta.env.BASE_URL}favicon.svg`} alt="" width={24} height={24} />Vermögen</div>
        {PAGES.map((p) => (
          <a key={p.hash} href={p.hash} aria-current={p === page ? 'page' : undefined}>
            <svg viewBox="0 0 24 24" aria-hidden><path d={p.icon} /></svg>{p.label}
          </a>
        ))}
      </nav>
      <main key={page.hash}>{DEMO && <p className="leise klein demo">Demo mit erfundenen Zahlen</p>}{page.el(hash.slice(page.hash.length + 1))}</main>
    </div>
  )
}
