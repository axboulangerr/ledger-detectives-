import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import { DEFAULT_API, client, discover, rememberApi, staticData } from './api.js'
import Bilan from './pages/Bilan.jsx'
import Donnees from './pages/Donnees.jsx'
import Essai from './pages/Essai.jsx'
import Modele from './pages/Modele.jsx'
import Statistiques from './pages/Statistiques.jsx'

const Ctx = createContext(null)
export const useApp = () => useContext(Ctx)

// ---------------------------------------------------------------- routage par ancre (compatible GitHub Pages)

function parseHash() {
  const parts = location.hash.replace(/^#\/?/, '').split('/').filter(Boolean).map(decodeURIComponent)
  return { page: parts[0] || '', id: parts[1] || null }
}

function useRoute() {
  const [route, setRoute] = useState(parseHash)
  useEffect(() => {
    const on = () => {
      const next = parseHash()
      setRoute((prev) => {
        if (prev.page !== next.page) window.scrollTo({ top: 0 })
        return next
      })
    }
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
  }, [])
  return route
}

export const href = (...parts) => `#/${parts.filter(Boolean).map(encodeURIComponent).join('/')}`

// ---------------------------------------------------------------- données partagées

function useStore() {
  const [mode, setMode] = useState('checking')
  const [api, setApi] = useState(null)
  const [health, setHealth] = useState(null)
  const [rows, setRows] = useState(null)
  const [stats, setStats] = useState(null)
  const [tasks, setTasks] = useState(null)
  const [models, setModels] = useState([])
  const [error, setError] = useState(null)
  const [toast, setToast] = useState(null)
  const toastTimer = useRef(null)

  const notify = useCallback((text) => {
    setToast(text)
    clearTimeout(toastTimer.current)
    toastTimer.current = setTimeout(() => setToast(null), 3200)
  }, [])

  const connect = useCallback(async (preferred) => {
    setMode('checking')
    setError(null)
    const found = await discover(preferred)
    try {
      if (found) {
        const c = client(found.base)
        const [r, s, t, m] = await Promise.all([c.rows(), c.stats(), c.tasks(), c.models()])
        rememberApi(found.base === DEFAULT_API ? '' : found.base)
        setApi(c); setHealth(found.health); setRows(r); setStats(s); setTasks(t); setModels(m); setMode('online')
        return true
      }
      const [r, s] = await Promise.all([staticData.rows(), staticData.stats()])
      setApi(null); setHealth(null); setRows(r); setStats(s); setTasks(null); setModels([]); setMode('offline')
      return false
    } catch (e) {
      setError(e.message || String(e))
      setMode(found ? 'offline' : 'error')
      return false
    }
  }, [])

  const refreshModels = useCallback(async () => {
    if (!api) return
    const [t, m] = await Promise.all([api.tasks(), api.models()])
    setTasks(t); setModels(m)
  }, [api])

  useEffect(() => { connect() }, [connect])

  return { mode, api, health, rows, stats, tasks, models, error, toast, notify, connect, refreshModels }
}

// ---------------------------------------------------------------- en-tête

const NAV = [
  ['', 'Bilan des modèles'],
  ['donnees', 'Données'],
  ['statistiques', 'Statistiques'],
  ['essai', 'Essai'],
]

function ApiStatus() {
  const { mode, api, health, connect } = useApp()
  const [open, setOpen] = useState(false)
  const [url, setUrl] = useState(api?.base || DEFAULT_API)
  const box = useRef(null)

  useEffect(() => { if (api) setUrl(api.base) }, [api])
  useEffect(() => {
    if (!open) return
    const close = (e) => { if (e.key === 'Escape' || (e.type === 'pointerdown' && !box.current?.contains(e.target))) setOpen(false) }
    document.addEventListener('keydown', close)
    document.addEventListener('pointerdown', close)
    return () => { document.removeEventListener('keydown', close); document.removeEventListener('pointerdown', close) }
  }, [open])

  const label = mode === 'online'
    ? `API connectée · données ${health?.data_source === 'local' ? 'locales' : 'publiques'}`
    : mode === 'checking' ? "Recherche de l'API…" : 'API hors ligne · données publiques'

  return (
    <div className="status" data-state={mode} ref={box}>
      <span className="status-dot" aria-hidden="true" />
      <button className="btn quiet" onClick={() => setOpen((o) => !o)} aria-expanded={open} aria-controls="api-panel">
        {label}
      </button>
      {open && (
        <form id="api-panel" className="status-panel" onSubmit={async (e) => { e.preventDefault(); if (await connect(url.trim())) setOpen(false) }}>
          <label className="field">
            <span>Adresse de l'API</span>
            <input type="url" value={url} onChange={(e) => setUrl(e.target.value)} placeholder={DEFAULT_API} required />
            <small>Lancez-la depuis la racine du dépôt : <code>uvicorn api.main:app</code></small>
          </label>
          {mode === 'online' && health && (
            <p className="muted">{health.rows} lignes · {health.models} modèle(s) au registre{health.has_dev ? ' · jeu dev disponible' : ''}</p>
          )}
          <div className="btn-row">
            <button className="btn" type="submit" disabled={mode === 'checking'}>{mode === 'checking' ? 'Connexion…' : 'Se connecter'}</button>
            <button className="btn quiet" type="button" onClick={() => setOpen(false)}>Fermer</button>
          </div>
        </form>
      )}
    </div>
  )
}

function Masthead({ page }) {
  return (
    <header className="masthead">
      <div className="masthead-top">
        <a className="wordmark" href={href()}>
          <strong>Les Détectives du Grand Livre</strong>
          <span>Rapport des modèles · exercice de décembre 2026</span>
        </a>
        <ApiStatus />
      </div>
      <hr className="masthead-rule" />
      <nav className="sommaire" aria-label="Sommaire">
        {NAV.map(([key, label]) => (
          <a key={key} href={href(key)} aria-current={(page === key || (key === '' && page === 'modeles')) ? 'page' : undefined}>{label}</a>
        ))}
      </nav>
    </header>
  )
}

// ---------------------------------------------------------------- application

export default function App() {
  const store = useStore()
  const route = useRoute()

  let content
  if (store.mode === 'error') {
    content = (
      <section className="section notice" role="alert">
        <h3>Les données n'ont pas pu être chargées.</h3>
        <p>{store.error}</p>
        <div className="btn-row"><button className="btn" onClick={() => store.connect()}>Réessayer</button></div>
      </section>
    )
  } else if (route.page === 'modeles' && route.id) content = <Modele id={route.id} />
  else if (route.page === 'donnees') content = <Donnees id={route.id} />
  else if (route.page === 'statistiques') content = <Statistiques />
  else if (route.page === 'essai') content = <Essai />
  else content = <Bilan />

  useEffect(() => {
    const titles = { donnees: 'Données', statistiques: 'Statistiques', essai: 'Essai', modeles: 'Modèle' }
    document.title = `${titles[route.page] || 'Bilan des modèles'} · Les Détectives du Grand Livre`
  }, [route.page])

  return (
    <Ctx.Provider value={store}>
      <div className="page">
        <Masthead page={route.page} />
        <main>{content}</main>
      </div>
      {store.toast && <div className="toast" role="status">{store.toast}</div>}
    </Ctx.Provider>
  )
}
