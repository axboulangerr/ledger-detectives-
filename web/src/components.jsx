import { useEffect, useMemo, useState } from 'react'
import { TASKS } from './api.js'
import { useApp } from './App.jsx'
import { fmtInt, fmtPct } from './format.js'

// ---------------------------------------------------------------- le passage d'archive, composé en galée

// text = [pre \n\n] span [\n\n post] ; les spans d'acteurs sont des offsets dans text.
export function Galley({ row, predicted = [] }) {
  const parts = useMemo(() => {
    const t = row.text || ''
    const s0 = row.pre && t.startsWith(row.pre) ? row.pre.length + 2 : t.indexOf(row.span)
    const start = s0 < 0 ? 0 : s0
    const end = s0 < 0 ? t.length : start + row.span.length
    const gold = new Uint8Array(t.length)
    const pred = new Uint8Array(t.length)
    row.spans.forEach(([a, b]) => gold.fill(1, a, Math.min(b, t.length)))
    predicted.forEach(([a, b]) => pred.fill(1, a, Math.min(b, t.length)))
    const zone = (i) => (i >= start && i < end ? 'spn' : 'ctx')
    const out = []
    let i = 0
    while (i < t.length) {
      let j = i + 1
      while (j < t.length && zone(j) === zone(i) && gold[j] === gold[i] && pred[j] === pred[i]) j++
      out.push({ key: i, zone: zone(i), gold: gold[i], pred: pred[i], text: t.slice(i, j) })
      i = j
    }
    return out
  }, [row, predicted])

  return (
    <p className="galley" lang="fr">
      {parts.map((p) => {
        let node = p.text
        if (p.gold) node = <mark>{node}</mark>
        if (p.pred) node = <span className="pred">{node}</span>
        return <span key={p.key} className={p.zone}>{node}</span>
      })}
    </p>
  )
}

export function GalleyLegend({ withPredictions }) {
  return (
    <div className="legend" aria-label="Légende du texte">
      <span><i className="k-ctx" />contexte</span>
      <span><i className="k-span" />passage annoté</span>
      <span><i className="k-actor" />span d'acteur (phase 3)</span>
      {withPredictions && <span><i className="k-pred" />span prédit par le modèle actif</span>}
    </div>
  )
}

// ---------------------------------------------------------------- barres d'une distribution (une seule série, valeurs écrites)

export function DistTable({ caption, rows, valueLabel = 'Effectif', labelHead = 'Valeur', light = false }) {
  const max = Math.max(1, ...rows.map((r) => r.count))
  const total = rows.reduce((s, r) => s + r.count, 0)
  return (
    <div className="table-wrap">
      <table className="ledger">
        {caption && <caption className="visually-hidden">{caption}</caption>}
        <thead>
          <tr><th scope="col">{labelHead}</th><th scope="col" className="r">{valueLabel}</th><th scope="col" className="r hide-sm">Part</th><th scope="col"><span className="visually-hidden">Barre</span></th></tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.label} title={`${r.label} : ${fmtInt(r.count)} (${fmtPct(r.count / (total || 1))})`}>
              <td>{r.label}</td>
              <td className="r num">{fmtInt(r.count)}</td>
              <td className="r num muted hide-sm">{fmtPct(r.count / (total || 1))}</td>
              <td className="bar-cell" aria-hidden="true"><div className={`bar${light ? ' light' : ''}`} style={{ width: `${(r.count / max) * 100}%` }} /></td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr><td>Total</td><td className="r num">{fmtInt(total)}</td><td className="hide-sm" /><td /></tr>
        </tfoot>
      </table>
    </div>
  )
}

// ---------------------------------------------------------------- formulaire d'entraînement

function defaultsOf(kind) {
  return Object.fromEntries((kind?.params || []).map((p) => [p.name, p.default]))
}

export function TrainPanel({ initialTask = 'phase1', onDone, onCancel }) {
  const { api, tasks, notify, refreshModels } = useApp()
  const [task, setTask] = useState(initialTask)
  const kinds = tasks?.find((t) => t.key === task)?.kinds || []
  const [kindKey, setKindKey] = useState(kinds[0]?.kind)
  const kind = kinds.find((k) => k.kind === kindKey) || kinds[0]
  const [params, setParams] = useState(defaultsOf(kind))
  const [name, setName] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => { setKindKey(kinds[0]?.kind) }, [task]) // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { setParams(defaultsOf(kind)) }, [kind?.kind]) // eslint-disable-line react-hooks/exhaustive-deps

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      const m = await api.train({ task, kind: kind.kind, name: name.trim() || undefined, params })
      await refreshModels()
      notify(`« ${m.name} » entraîné et évalué${m.active ? ', actif pour la phase' : ''}.`)
      onDone?.(m)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="train-panel" onSubmit={submit} aria-label="Entraîner un modèle">
      <div className="train-grid">
        <label className="field">
          <span>Phase</span>
          <select value={task} onChange={(e) => setTask(e.target.value)}>
            {Object.values(TASKS).map((t) => <option key={t.key} value={t.key}>Phase {t.n} · {t.title}</option>)}
          </select>
        </label>
        <label className="field">
          <span>Famille</span>
          <select value={kind?.kind || ''} onChange={(e) => setKindKey(e.target.value)}>
            {kinds.map((k) => <option key={k.kind} value={k.kind}>{k.title}</option>)}
          </select>
        </label>
        <label className="field">
          <span>Nom (facultatif)</span>
          <input type="text" value={name} maxLength={80} onChange={(e) => setName(e.target.value)} placeholder={kind ? `${kind.title} n° …` : ''} />
        </label>
      </div>
      {kind && <p className="family-note">{kind.note}</p>}
      {kind?.params.length > 0 && (
        <div className="train-grid">
          {kind.params.map((p) => (p.type === 'bool' ? (
            <label key={p.name} className="check">
              <input type="checkbox" checked={Boolean(params[p.name])} onChange={(e) => setParams({ ...params, [p.name]: e.target.checked })} />
              {p.label}
            </label>
          ) : (
            <label key={p.name} className="field">
              <span>{p.label}</span>
              <input type="number" min={p.min} max={p.max} step={p.type === 'int' ? 1 : 'any'} required
                value={params[p.name] ?? ''} onChange={(e) => setParams({ ...params, [p.name]: e.target.value === '' ? '' : Number(e.target.value) })} />
              <small>entre {String(p.min).replace('.', ',')} et {String(p.max).replace('.', ',')}</small>
            </label>
          )))}
        </div>
      )}
      {error && <p className="alert" role="alert">{error}</p>}
      <div className="btn-row">
        <button className="btn" type="submit" disabled={busy || !kind}>{busy ? 'Entraînement et évaluation…' : 'Entraîner et évaluer'}</button>
        <button className="btn quiet" type="button" onClick={onCancel} disabled={busy}>Annuler</button>
      </div>
    </form>
  )
}

// ---------------------------------------------------------------- bloc « API nécessaire »

export function NeedsApi({ what }) {
  return (
    <section className="notice">
      <h3>{what} demande l'API Python.</h3>
      <p>Le site public ne contient que les 95 lignes d'entraînement. Lancez l'API sur votre machine, puis connectez-vous depuis l'indicateur de la barre latérale :</p>
      <pre>{`make install   # une fois : .venv, paquet Python, front
make api       # API + site sur http://127.0.0.1:8000`}</pre>
      <p>Elle répond sur <code>http://127.0.0.1:8000</code> ; sa documentation interactive est sur <code>/docs</code>.</p>
    </section>
  )
}
