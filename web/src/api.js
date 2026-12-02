// Accès aux données : l'API Python quand elle répond, sinon les fichiers publics embarqués (data/*.json).

const STORE_KEY = 'ledger.api'
export const DEFAULT_API = 'http://127.0.0.1:8000'

function stored() {
  try { return localStorage.getItem(STORE_KEY) || '' } catch { return '' }
}

export function rememberApi(url) {
  try {
    if (url) localStorage.setItem(STORE_KEY, url)
    else localStorage.removeItem(STORE_KEY)
  } catch { /* stockage indisponible : on garde l'adresse pour la session */ }
}

async function fetchJson(url, options = {}, timeout = 0) {
  const ctrl = new AbortController()
  const timer = timeout ? setTimeout(() => ctrl.abort(), timeout) : null
  try {
    const res = await fetch(url, { ...options, signal: ctrl.signal })
    const type = res.headers.get('content-type') || ''
    const body = type.includes('application/json') ? await res.json() : await res.text()
    if (!res.ok) {
      const detail = typeof body === 'object' && body ? body.detail : body
      throw new ApiError(res.status, typeof detail === 'string' ? detail : `Erreur ${res.status}`)
    }
    return body
  } finally {
    if (timer) clearTimeout(timer)
  }
}

export class ApiError extends Error {
  constructor(status, message) {
    super(message)
    this.status = status
  }
}

// Cherche une API qui répond : l'adresse mémorisée, la même origine (site servi par l'API), l'adresse locale.
export async function discover(preferred) {
  const candidates = [preferred, stored()]
  if (location.protocol.startsWith('http') && !location.hostname.endsWith('github.io')) candidates.push(location.origin)
  candidates.push(DEFAULT_API)
  for (const base of [...new Set(candidates.filter(Boolean))]) {
    try {
      const health = await fetchJson(`${base}/api/health`, {}, 1500)
      if (health && health.status === 'ok') return { base, health }
    } catch { /* suivante */ }
  }
  return null
}

export function client(base) {
  const get = (path) => fetchJson(`${base}${path}`)
  const send = (path, method, body) => fetchJson(`${base}${path}`, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  })
  return {
    base,
    rows: () => get('/api/rows?full=true&limit=5000').then((r) => r.rows),
    stats: () => get('/api/stats'),
    tasks: () => get('/api/tasks'),
    models: () => get('/api/models'),
    predictions: (id) => get(`/api/models/${id}/predictions`),
    train: (body) => send('/api/models', 'POST', body),
    promote: (id) => send(`/api/models/${id}/promote`, 'POST'),
    remove: (id) => send(`/api/models/${id}`, 'DELETE'),
    predict: (task, body) => send(`/api/tasks/${task}/predict`, 'POST', body),
    submissionUrl: (id) => `${base}/api/models/${id}/submission`,
  }
}

export const staticData = {
  rows: () => fetchJson('./data/rows.json'),
  stats: () => fetchJson('./data/stats.json'),
}

// Mêmes règles que api/data.py : quelles lignes appartiennent à quelle tâche, et leur étiquette.
export const TASKS = {
  phase1: { key: 'phase1', n: 1, title: 'Relation causale', metricLabel: 'macro-F1', labels: ['CAUSES', 'IS_CAUSED_BY'] },
  phase2: { key: 'phase2', n: 2, title: 'Stance sur le profit', metricLabel: 'macro-F1', labels: ['LEGITIMATE', 'NA'] },
  phase3: { key: 'phase3', n: 3, title: "Spans d'acteurs", metricLabel: 'F1 de span (IoU ≥ 0,5)', labels: [] },
}

export function labelOf(taskKey, row) {
  if (taskKey === 'phase1') return row.p1 && TASKS.phase1.labels.includes(row.rel) ? row.rel : null
  if (taskKey === 'phase2') return row.p2 && TASKS.phase2.labels.includes(row.stance) ? row.stance : null
  return null
}

export function inTask(taskKey, row) {
  return taskKey === 'phase3' ? Boolean(row.p3) : labelOf(taskKey, row) !== null
}
