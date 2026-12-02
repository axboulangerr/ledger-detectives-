import { useMemo, useState } from 'react'
import { TASKS } from '../api.js'
import { href, useApp } from '../App.jsx'
import { NeedsApi } from '../components.jsx'
import { fmtScore } from '../format.js'
import { nameOf } from '../format.js'

export default function Essai() {
  const { mode, api, models, rows } = useApp()
  const [task, setTask] = useState('phase1')
  const [text, setText] = useState('')
  const [e1, setE1] = useState('')
  const [e2, setE2] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)

  const active = models.find((m) => m.task === task && m.active)
  const events = useMemo(() => [...new Set((rows || []).flatMap((r) => [r.e1, r.e2]).filter(Boolean))].sort(), [rows])

  function example() {
    const pool = (rows || []).filter((r) => (task === 'phase3' ? r.p3 : task === 'phase2' ? r.p2 : r.p1))
    const r = pool[Math.floor(Math.random() * pool.length)]
    if (!r) return
    setText(task === 'phase3' ? r.text : r.span)
    setE1(r.e1 || '')
    setE2(r.e2 || '')
    setResult(null)
  }

  async function run(e) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      setResult({ ...(await api.predict(task, { text, e1, e2 })), source: text })
    } catch (err) {
      setError(err.message)
      setResult(null)
    } finally {
      setBusy(false)
    }
  }

  if (mode === 'checking') return <section className="section"><div className="skeleton-line" style={{ width: '40%' }} /></section>
  if (mode !== 'online') return <section className="section"><NeedsApi what="L'essai d'un modèle" /></section>

  return (
    <section className="section">
      <div className="section-head">
        <div>
          <h1>Essai</h1>
          <p className="lede">Soumettez un passage au modèle actif d'une phase et lisez sa réponse.</p>
        </div>
      </div>
      <div className="essai-grid">
        <form onSubmit={run} style={{ display: 'grid', gap: 16 }}>
          <label className="field">
            <span>Phase</span>
            <select value={task} onChange={(e) => { setTask(e.target.value); setResult(null) }}>
              {Object.values(TASKS).map((t) => <option key={t.key} value={t.key}>Phase {t.n} · {t.title}</option>)}
            </select>
          </label>
          <label className="field">
            <span>{task === 'phase3' ? 'Texte' : 'Passage'}</span>
            <textarea rows={9} value={text} onChange={(e) => setText(e.target.value)} required
              placeholder={task === 'phase3' ? 'Le texte complet dans lequel chercher les acteurs' : 'Le passage annoté, par exemple un extrait de rapport du conseil'} />
          </label>
          {task === 'phase1' && (
            <div className="train-grid">
              {[['Événement 1', e1, setE1], ['Événement 2', e2, setE2]].map(([label, v, set]) => (
                <label key={label} className="field">
                  <span>{label}</span>
                  <select value={v} onChange={(e) => set(e.target.value)}>
                    <option value="">—</option>
                    {events.map((x) => <option key={x} value={x}>{x}</option>)}
                  </select>
                </label>
              ))}
            </div>
          )}
          <div className="btn-row">
            <button className="btn" type="submit" disabled={busy || !active || !text.trim()}>{busy ? 'Prédiction…' : 'Prédire'}</button>
            <button className="btn quiet" type="button" onClick={example}>Prendre une ligne au hasard</button>
          </div>
          {!active && <p className="muted">Aucun modèle actif pour cette phase : <a href={href('modeles', 'nouveau')}>entraînez-en un</a>.</p>}
        </form>

        <div>
          {active && (
            <p className="muted" style={{ marginBottom: 12 }}>
              Modèle actif : <a href={href('modeles', active.id)}>{nameOf(active.name)}</a> · {fmtScore(active.evaluation.main)} ({TASKS[task].metricLabel})
            </p>
          )}
          {error && <p className="alert" role="alert">{error}</p>}
          {result && (
            <div className="receipt" aria-live="polite">
              {result.label && (
                <>
                  <p className="verdict">{result.label}</p>
                  {result.probabilities && (
                    <table className="ledger">
                      <tbody>
                        {Object.entries(result.probabilities).sort((a, b) => b[1] - a[1]).map(([l, p]) => (
                          <tr key={l}><td className="tag">{l}</td><td className="r num">{fmtScore(p)}</td><td className="bar-cell" aria-hidden="true"><div className="bar" style={{ width: `${p * 100}%` }} /></td></tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                  {!result.probabilities && <p className="muted">Cette famille ne donne pas de probabilités.</p>}
                </>
              )}
              {result.spans && (
                <>
                  <p className="verdict">{result.spans.length} span{result.spans.length > 1 ? 's' : ''}</p>
                  {result.spans.length === 0 ? <p className="muted">Aucun acteur trouvé.</p> : (
                    <table className="ledger">
                      <tbody>
                        {result.spans.map((s) => <tr key={`${s.start}-${s.end}`}><td className="num muted">{s.start}–{s.end}</td><td>{s.text}</td></tr>)}
                      </tbody>
                    </table>
                  )}
                </>
              )}
            </div>
          )}
          {!result && !error && <p className="muted">La réponse du modèle s'affichera ici.</p>}
        </div>
      </div>
    </section>
  )
}
