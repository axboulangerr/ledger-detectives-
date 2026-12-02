import { useEffect, useMemo, useState } from 'react'
import { TASKS, labelOf } from '../api.js'
import { href, useApp } from '../App.jsx'
import { NeedsApi } from '../components.jsx'
import { fmtInt, fmtScore, fmtWhen } from '../format.js'
import { nameOf } from '../format.js'

const SCORE_NAMES = {
  rel_macro_f1: 'macro-F1', rel_accuracy: 'Exactitude', stance_macro_f1: 'macro-F1', stance_accuracy: 'Exactitude',
  span_f1: 'F1 de span (IoU ≥ 0,5)', span_precision: 'Précision', span_recall: 'Rappel', span_exact_f1: 'F1 exact',
}
const PARAM_NAMES = {
  ngram_max: 'n-grammes (max)', C: 'Régularisation C', context: 'Contexte avant/après', balanced: 'Classes pondérées',
  with_capitalized: 'Mots capitalisés ajoutés', min_length: "Longueur minimale d'un acteur",
}

const iou = ([a, b], [c, d]) => {
  const inter = Math.max(0, Math.min(b, d) - Math.max(a, c))
  return inter / (b - a + (d - c) - inter)
}
function matched(pred, gold) {
  const used = new Set()
  let n = 0
  for (const p of pred) {
    const best = gold.map((g, i) => [iou(p, g), i]).filter(([s, i]) => s >= 0.5 && !used.has(i)).sort((x, y) => y[0] - x[0])[0]
    if (best) { used.add(best[1]); n++ }
  }
  return n
}

function Confusion({ task, preds, rows }) {
  const labels = task.labels
  const byId = Object.fromEntries(rows.map((r) => [r.id, r]))
  const cells = {}
  const errors = []
  for (const [id, p] of Object.entries(preds)) {
    const gold = byId[id] ? labelOf(task.key, byId[id]) : null
    if (!gold) continue
    cells[`${gold}|${p}`] = (cells[`${gold}|${p}`] || 0) + 1
    if (gold !== p) errors.push({ id, gold, p, doc: byId[id].doc })
  }
  return (
    <div className="stat-grid">
      <div>
        <h3 className="field-title" style={{ marginBottom: 8 }}>Matrice de confusion</h3>
        <div className="table-wrap">
          <table className="ledger matrix">
            <thead>
              <tr><th scope="col">Étiquette ↓ · prédiction →</th>{labels.map((l) => <th key={l} scope="col" className="r">{l}</th>)}</tr>
            </thead>
            <tbody>
              {labels.map((g) => (
                <tr key={g}>
                  <th scope="row" className="side">{g}</th>
                  {labels.map((p) => <td key={p} className={`cell num${g === p ? ' diag' : ''}`}>{fmtInt(cells[`${g}|${p}`] || 0)}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <h3 className="field-title" style={{ margin: '24px 0 8px' }}>Par étiquette</h3>
        <table className="ledger">
          <thead><tr><th scope="col">Étiquette</th><th scope="col" className="r">Précision</th><th scope="col" className="r">Rappel</th><th scope="col" className="r">F1</th><th scope="col" className="r">Lignes</th></tr></thead>
          <tbody>
            {labels.map((l) => {
              const tp = cells[`${l}|${l}`] || 0
              const predN = labels.reduce((a, g) => a + (cells[`${g}|${l}`] || 0), 0)
              const goldN = labels.reduce((a, p) => a + (cells[`${l}|${p}`] || 0), 0)
              const p = predN ? tp / predN : 0
              const r = goldN ? tp / goldN : 0
              return (
                <tr key={l}>
                  <td className="tag">{l}</td>
                  <td className="r num">{fmtScore(p)}</td><td className="r num">{fmtScore(r)}</td>
                  <td className="r num">{fmtScore(p + r ? (2 * p * r) / (p + r) : 0)}</td><td className="r num">{fmtInt(goldN)}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
      <div>
        <h3 className="field-title" style={{ marginBottom: 8 }}>Erreurs à relire ({fmtInt(errors.length)})</h3>
        {errors.length === 0 ? <p className="muted">Aucune erreur sur les lignes évaluées.</p> : (
          <div className="table-wrap" style={{ maxHeight: 360, overflow: 'auto' }}>
            <table className="ledger">
              <thead><tr><th scope="col">Ligne</th><th scope="col">Étiquette</th><th scope="col">Prédiction</th><th scope="col" className="hide-sm">Document</th></tr></thead>
              <tbody>
                {errors.map((e) => (
                  <tr key={e.id}>
                    <td><a href={href('donnees', e.id)}>{e.id}</a></td>
                    <td className="tag">{e.gold}</td>
                    <td className="tag loss">{e.p}</td>
                    <td className="params hide-sm">{e.doc}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}

function SpanRows({ preds, rows }) {
  const byId = Object.fromEntries(rows.map((r) => [r.id, r]))
  const list = Object.entries(preds).filter(([id]) => byId[id]).map(([id, p]) => {
    const gold = byId[id].spans
    return { id, doc: byId[id].doc, gold: gold.length, pred: p.length, ok: matched(p, gold) }
  }).sort((a, b) => (a.ok / (a.gold || 1)) - (b.ok / (b.gold || 1)))
  return (
    <div className="table-wrap" style={{ maxHeight: 420, overflow: 'auto' }}>
      <table className="ledger">
        <thead>
          <tr><th scope="col">Ligne</th><th scope="col" className="hide-sm">Document</th><th scope="col" className="r">Spans annotés</th><th scope="col" className="r">Prédits</th><th scope="col" className="r">Retrouvés</th></tr>
        </thead>
        <tbody>
          {list.map((r) => (
            <tr key={r.id}>
              <td><a href={href('donnees', r.id)}>{r.id}</a></td>
              <td className="params hide-sm">{r.doc}</td>
              <td className="r num">{fmtInt(r.gold)}</td>
              <td className="r num">{fmtInt(r.pred)}</td>
              <td className={`r num${r.ok < r.gold ? ' loss' : ''}`}>{fmtInt(r.ok)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default function Modele({ id }) {
  const { mode, api, models, rows, health, refreshModels, notify } = useApp()
  const model = models.find((m) => m.id === id)
  const [preds, setPreds] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!api || !model) return
    setPreds(null)
    api.predictions(id).then((r) => setPreds(r.predictions)).catch((e) => setError(e.message))
  }, [api, id, model?.id]) // eslint-disable-line react-hooks/exhaustive-deps

  const task = model ? TASKS[model.task] : null
  const scores = useMemo(() => Object.entries(model?.evaluation.scores || {}), [model])

  if (mode === 'checking') return <section className="section"><div className="skeleton-line" style={{ width: '40%' }} /></section>
  if (mode !== 'online') return <section className="section"><NeedsApi what="La fiche d'un modèle" /></section>
  if (!model) {
    return (
      <section className="section empty-state">
        <h3>Ce modèle n'est pas (ou plus) au registre.</h3>
        <p><a href={href()}>Revenir au bilan des modèles</a></p>
      </section>
    )
  }

  async function promote() {
    setBusy(true)
    try {
      await api.promote(model.id)
      await refreshModels()
      notify(`« ${nameOf(model.name)} » est maintenant le modèle actif de la phase ${task.n}.`)
    } catch (e) {
      notify(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <section className="section">
        <div className="model-head">
          <p className="crumbs"><a href={href()}>Bilan des modèles</a> › Phase {task.n} · {task.title}</p>
          <h1 style={{ fontSize: '2rem', fontWeight: 650, letterSpacing: '-0.015em', lineHeight: 1.1 }}>{nameOf(model.name)}</h1>
          <p className="lede">{model.kind_title} · entraîné le {fmtWhen(model.created_at)} sur {fmtInt(model.train_rows)} lignes ({model.data_source === 'local' ? 'données locales' : 'données publiques'}) en {String(model.duration_s).replace('.', ',')} s.</p>
          <div className="model-status">
            {model.active ? <span className="actif-mark">Modèle actif de la phase {task.n}</span>
              : <button className="btn" onClick={promote} disabled={busy}>{busy ? 'Promotion…' : 'Promouvoir comme modèle actif'}</button>}
            {health?.has_test_inputs
              ? <a className="btn secondary" href={api.submissionUrl(model.id)}>Télécharger predictions_{model.task}.csv</a>
              : <span className="muted">Fichier de soumission indisponible : les entrées de test ne sont pas publiées.</span>}
          </div>
        </div>
      </section>

      <section className="section">
        <div className="stat-grid">
          <div>
            <div className="section-head"><h2>Évaluation</h2></div>
            <p className="muted" style={{ marginBottom: 12 }}>Programme de score officiel · {model.evaluation.label}</p>
            <table className="ledger">
              <tbody>
                {scores.map(([k, v]) => (
                  <tr key={k} className={k === Object.keys(model.evaluation.scores)[0] ? 'is-active' : ''}>
                    <td>{SCORE_NAMES[k] || k}</td>
                    <td className={`r num score-cell${k === Object.keys(model.evaluation.scores)[0] ? ' main-score' : ''}`}>{k === Object.keys(model.evaluation.scores)[0] ? <span>{fmtScore(v)}</span> : fmtScore(v)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div>
            <div className="section-head"><h2>Paramètres</h2></div>
            <p className="muted" style={{ marginBottom: 12 }}>Identifiant <code>{model.id}</code></p>
            <table className="ledger">
              <tbody>
                {Object.entries(model.params).length === 0 && <tr><td className="muted">Cette famille n'a pas de paramètre.</td></tr>}
                {Object.entries(model.params).map(([k, v]) => (
                  <tr key={k}>
                    <td>{PARAM_NAMES[k] || k}</td>
                    <td className="r num">{typeof v === 'boolean' ? (v ? 'oui' : 'non') : String(v).replace('.', ',')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <div>
            <h2>Prédictions évaluées</h2>
            <p className="lede">Chaque ligne évaluée, prédite par un modèle qui ne l'avait pas vue. Ouvrez-en une pour lire le passage.</p>
          </div>
        </div>
        {error && <p className="alert" role="alert">{error}</p>}
        {!preds && !error && <div className="skeleton-line" style={{ width: '50%' }} />}
        {preds && rows && (task.key === 'phase3' ? <SpanRows preds={preds} rows={rows} /> : <Confusion task={task} preds={preds} rows={rows} />)}
      </section>
    </>
  )
}
