import { useLayoutEffect, useRef, useState } from 'react'
import { TASKS } from '../api.js'
import { href, useApp } from '../App.jsx'
import { NeedsApi, TrainPanel } from '../components.jsx'
import { fmtDelta, fmtScore, fmtWhen, nameOf, plural } from '../format.js'

export function paramsText(m) {
  const p = m.params || {}
  const bits = []
  if ('ngram_max' in p) bits.push(`n-grammes 1–${p.ngram_max}`)
  if ('C' in p) bits.push(`C = ${String(p.C).replace('.', ',')}`)
  if (p.context) bits.push('avec contexte')
  if ('balanced' in p && !p.balanced) bits.push('classes non pondérées')
  if ('min_length' in p) bits.push(`acteurs ≥ ${p.min_length} car.`)
  if (p.with_capitalized) bits.push('+ mots capitalisés')
  return bits.join(' · ') || 'sans paramètre'
}

function Poste({ task, model, best, count, online, checking }) {
  const { api, refreshModels, notify } = useApp()
  const [busy, setBusy] = useState(false)
  async function promote() {
    setBusy(true)
    try {
      await api.promote(best.id)
      await refreshModels()
      notify(`« ${nameOf(best.name)} » est maintenant le modèle actif de la phase ${task.n}.`)
    } catch (e) {
      notify(e.message)
    } finally {
      setBusy(false)
    }
  }
  const gain = model && best ? best.evaluation.main - model.evaluation.main : 0
  return (
    <div className="poste">
      <h2 className="poste-title">Phase {task.n} · {task.title}</h2>
      <p className="poste-model">
        {model ? <a href={href('modeles', model.id)}>{nameOf(model.name)}</a> : <span className="muted">{online ? 'Aucun modèle actif' : checking ? 'Chargement du registre…' : 'Registre non chargé'}</span>}
      </p>
      <p className={`poste-score num${model ? '' : ' empty'}`} aria-label={model ? `Score ${fmtScore(model.evaluation.main)}` : 'Pas de score'}>
        {model ? fmtScore(model.evaluation.main) : '—'}
      </p>
      <p className="poste-foot">
        {task.metricLabel} · {model ? `${model.evaluation.label} · ` : ''}
        {online ? plural(count, 'modèle au registre', 'modèles au registre') : checking ? '' : "Disponible quand l'API est connectée"}
      </p>
      {gain > 0.0005 && (
        <p className="poste-hint">
          <span>Mieux au registre : <a href={href('modeles', best.id)}>{nameOf(best.name)}</a> <span className="num">{fmtDelta(gain).text}</span></span>
          <button className="btn link" onClick={promote} disabled={busy}>{busy ? 'Promotion…' : 'Promouvoir'}</button>
        </p>
      )}
    </div>
  )
}

function DeleteButton({ onConfirm, disabled }) {
  const [armed, setArmed] = useState(false)
  useLayoutEffect(() => {
    if (!armed) return
    const t = setTimeout(() => setArmed(false), 4000)
    return () => clearTimeout(t)
  }, [armed])
  return (
    <button className="btn quiet danger" disabled={disabled} onClick={() => (armed ? onConfirm() : setArmed(true))}>
      {armed ? 'Confirmer la suppression' : 'Supprimer'}
    </button>
  )
}

export function RegistreGroup({ task, models }) {
  const { api, refreshModels, notify } = useApp()
  const wrap = useRef(null)
  const activeRow = useRef(null)
  const [solde, setSolde] = useState(null)
  const [busy, setBusy] = useState(null)
  const active = models.find((m) => m.active)

  // Le double filet se pose sous la ligne active ; à la promotion, il glisse vers la nouvelle.
  useLayoutEffect(() => {
    const place = () => {
      if (!wrap.current || !activeRow.current) return setSolde(null)
      const w = wrap.current.getBoundingClientRect()
      const r = activeRow.current.getBoundingClientRect()
      setSolde(r.bottom - w.top - 3)
    }
    place()
    const ro = new ResizeObserver(place)
    if (wrap.current) ro.observe(wrap.current)
    return () => ro.disconnect()
  }, [models, active?.id])

  async function act(id, fn, message) {
    setBusy(id)
    try {
      await fn(id)
      await refreshModels()
      notify(message)
    } catch (e) {
      notify(e.message)
    } finally {
      setBusy(null)
    }
  }

  return (
    <section className="registre-group" aria-labelledby={`reg-${task.key}`}>
      <h3 id={`reg-${task.key}`}>Phase {task.n} · {task.title} <span>{plural(models.length, 'modèle', 'modèles')}</span></h3>
      {models.length === 0 ? (
        <p className="muted" style={{ padding: '12px 0' }}>Aucun modèle pour cette phase.</p>
      ) : (
        <div className="table-wrap registre-wrap" ref={wrap}>
          <table className="ledger registre-table">
            <colgroup>
              <col className="c-model" /><col className="c-params hide-sm" /><col className="c-date hide-sm" />
              <col className="c-score" /><col className="c-delta" /><col className="c-actions" />
            </colgroup>
            <thead>
              <tr>
                <th scope="col">Modèle</th>
                <th scope="col" className="hide-sm">Paramètres</th>
                <th scope="col" className="hide-sm">Entraîné</th>
                <th scope="col" className="r">{task.metricLabel.split(' (').map((part, i) => <span key={i}>{i ? ' ' : ''}<span className="nowrap">{i ? `(${part}` : part}</span></span>)}</th>
                <th scope="col" className="r">Écart à l'actif</th>
                <th scope="col" className="col-actions"><span className="visually-hidden">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              {models.map((m) => {
                const delta = fmtDelta(active && !m.active ? m.evaluation.main - active.evaluation.main : null)
                return (
                  <tr key={m.id} ref={m.active ? activeRow : undefined} className={m.active ? 'is-active' : ''}>
                    <td className="model-name">
                      <a href={href('modeles', m.id)}>{nameOf(m.name)}</a>
                      <small>{m.kind_title}</small>
                      {!m.active && (
                        <span className="row-actions-sm">
                          <button className="btn quiet" disabled={busy === m.id} onClick={() => act(m.id, api.promote, `« ${nameOf(m.name)} » est maintenant le modèle actif de la phase ${task.n}.`)}>Promouvoir</button>
                          <DeleteButton disabled={busy === m.id} onConfirm={() => act(m.id, api.remove, `« ${nameOf(m.name)} » supprimé.`)} />
                        </span>
                      )}
                    </td>
                    <td className="params hide-sm">{paramsText(m)}</td>
                    <td className="params hide-sm num">{fmtWhen(m.created_at)}</td>
                    <td className="r num score-cell">{fmtScore(m.evaluation.main)}</td>
                    <td className={`r num${delta.negative ? ' loss' : ''}`}>{m.active ? <span className="actif-mark">Actif</span> : delta.text}</td>
                    <td className="r col-actions">
                      {!m.active && (
                        <span className="btn-row" style={{ justifyContent: 'flex-end', flexWrap: 'nowrap' }}>
                          <button className="btn quiet" disabled={busy === m.id} onClick={() => act(m.id, api.promote, `« ${nameOf(m.name)} » est maintenant le modèle actif de la phase ${task.n}.`)}>Promouvoir</button>
                          <DeleteButton disabled={busy === m.id} onConfirm={() => act(m.id, api.remove, `« ${nameOf(m.name)} » supprimé.`)} />
                        </span>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
          {solde != null && <div className="solde" style={{ top: solde }} aria-hidden="true" />}
        </div>
      )}
    </section>
  )
}

export function FirstRun() {
  const { api, refreshModels, notify } = useApp()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  async function baselines() {
    setBusy(true)
    setError(null)
    try {
      for (const [task, kind] of [['phase1', 'tfidf_logreg'], ['phase2', 'tfidf_logreg'], ['phase3', 'capitalized']]) {
        await api.train({ task, kind, name: 'Baseline officielle' })
      }
      await refreshModels()
      notify('Les trois baselines officielles sont entraînées, évaluées et actives.')
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <div className="empty-state">
      <h3>Le registre est vide.</h3>
      <p>
        Commencez par les baselines du kit de démarrage : TF-IDF et régression logistique pour les phases 1 et 2,
        mots capitalisés pour la phase 3. Chacune devient le modèle actif de sa phase, et sert d'étalon aux suivantes.
      </p>
      {error && <p className="alert" role="alert">{error}</p>}
      <div className="btn-row"><button className="btn" onClick={baselines} disabled={busy}>{busy ? 'Entraînement des trois baselines…' : 'Entraîner les trois baselines'}</button></div>
    </div>
  )
}

export function BilanPostes() {
  const { mode, models } = useApp()
  const online = mode === 'online'
  const byTask = (key) => models.filter((m) => m.task === key)
  const bestOf = (key) => byTask(key).reduce((b, m) => (!b || m.evaluation.main > b.evaluation.main ? m : b), null)
  return (
    <div className="bilan">
      {Object.values(TASKS).map((t) => (
        <Poste key={t.key} task={t} online={online} checking={mode === 'checking'}
          model={byTask(t.key).find((m) => m.active)} best={bestOf(t.key)} count={byTask(t.key).length} />
      ))}
    </div>
  )
}

export default function Modeles({ train = false }) {
  const { mode, models, health } = useApp()
  const [training, setTraining] = useState(train)
  const online = mode === 'online'
  const byTask = (key) => models.filter((m) => m.task === key)
  const evalWord = health?.has_dev ? 'sur le jeu dev' : "en validation croisée à 5 plis sur les lignes d'entraînement"

  return (
    <>
      <header className="page-head">
        <div>
          <h1>Modèles</h1>
          <p className="lede">
            Le registre complet, phase par phase. Chaque score vient du programme de score officiel de la compétition{online ? `, ${evalWord}` : ''}.
          </p>
        </div>
        {online && models.length > 0 && !training && <button className="btn" onClick={() => setTraining(true)}>Entraîner un modèle</button>}
      </header>
      <section className="section" aria-label="Registre des modèles">
        {mode === 'checking' && <div className="skeleton-line" style={{ width: '60%' }} />}
        {mode === 'offline' && <NeedsApi what="La gestion des modèles" />}
        {online && training && <TrainPanel onDone={() => setTraining(false)} onCancel={() => setTraining(false)} />}
        {online && models.length === 0 && !training && <FirstRun />}
        {online && models.length > 0 && Object.values(TASKS).map((t) => <RegistreGroup key={t.key} task={t} models={byTask(t.key)} />)}
      </section>
    </>
  )
}
