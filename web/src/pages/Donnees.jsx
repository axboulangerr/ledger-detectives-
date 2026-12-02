import { useEffect, useMemo, useRef, useState } from 'react'
import { labelOf } from '../api.js'
import { href, useApp } from '../App.jsx'
import { Galley, GalleyLegend } from '../components.jsx'
import { fmtDocDate, fmtInt } from '../format.js'

const FLAGS = ['rel_type_not_v2', 'stance_unmappable', 'window_not_span']
const stanceOf = (r) => (r.held ? 'ILLEGITIMATE' : r.p2 ? r.stance : '')

function useActivePredictions() {
  const { api, models } = useApp()
  const [preds, setPreds] = useState({})
  const active = models.filter((m) => m.active)
  const key = active.map((m) => m.id).join(',')
  useEffect(() => {
    if (!api || !active.length) { setPreds({}); return }
    let alive = true
    Promise.all(active.map((m) => api.predictions(m.id).then((r) => [m.task, { model: m, values: r.predictions }])))
      .then((entries) => { if (alive) setPreds(Object.fromEntries(entries)) })
      .catch(() => { if (alive) setPreds({}) })
    return () => { alive = false }
  }, [api, key]) // eslint-disable-line react-hooks/exhaustive-deps
  return preds
}

function Filters({ f, set, docs }) {
  const field = (name, label, options) => (
    <label className="field">
      <span>{label}</span>
      <select value={f[name]} onChange={(e) => set({ ...f, [name]: e.target.value })}>
        {options.map(([v, t]) => <option key={v} value={v}>{t}</option>)}
      </select>
    </label>
  )
  return (
    <div className="filters" role="search">
      <label className="field search">
        <span>Rechercher</span>
        <input type="search" value={f.q} onChange={(e) => set({ ...f, q: e.target.value })} placeholder="Texte, événement, identifiant" />
      </label>
      {field('doc', 'Document', [['', 'Tous'], ...docs.map((d) => [d, d])])}
      {field('phase', 'Phase', [['', 'Toutes'], ['p1', 'Phase 1 · cause'], ['p2', 'Phase 2 · stance'], ['p3', 'Phase 3 · acteurs'], ['none', 'Dans aucune phase']])}
      {field('rel', 'Relation', [['', 'Toutes'], ['CAUSES', 'CAUSES'], ['IS_CAUSED_BY', 'IS_CAUSED_BY']])}
      {field('stance', 'Stance', [['', 'Toutes'], ['LEGITIMATE', 'LEGITIMATE'], ['NA', 'NA'], ['ILLEGITIMATE', 'ILLEGITIMATE (mise de côté)']])}
      {field('flag', 'Drapeau', [['', 'Tous'], ['any', 'Avec un drapeau'], ...FLAGS.map((x) => [x, x])])}
    </div>
  )
}

function matches(r, f) {
  if (f.doc && r.doc !== f.doc) return false
  if (f.phase === 'none' ? (r.p1 || r.p2 || r.p3) : f.phase && !r[f.phase]) return false
  if (f.rel && r.rel !== f.rel) return false
  if (f.stance && stanceOf(r) !== f.stance) return false
  const flags = r.flags ? r.flags.split(';') : []
  if (f.flag === 'any' ? !flags.length : f.flag && !flags.includes(f.flag)) return false
  if (f.q) {
    const q = f.q.trim().toLowerCase()
    if (q && !`${r.text} ${r.e1} ${r.e2} ${r.id}`.toLowerCase().includes(q)) return false
  }
  return true
}

function Verdict({ task, row, preds }) {
  const p = preds[task]?.values?.[row.id]
  if (p == null) return null
  const gold = labelOf(task, row)
  return (
    <span className={p === gold ? 'verdict-ok' : 'verdict-ko'}>
      {' '}· modèle actif : {p}{p === gold ? ' (juste)' : ' (faux)'}
    </span>
  )
}

function Reader({ row, preds }) {
  const predicted = preds.phase3?.values?.[row.id] || []
  const phases = ['p1', 'p2', 'p3'].map((p, i) => (row[p] ? `phase ${i + 1}` : null)).filter(Boolean)
  return (
    <article className="reader" aria-labelledby="reader-title">
      <div className="reader-head">
        <h2 id="reader-title">{row.id} · {row.doc}</h2>
        <p className="reader-meta">
          {fmtDocDate(row.date)} · {row.domain === 'PRESSE' ? 'presse' : 'assemblée générale'} · {row.split}
          {' · '}{phases.length ? phases.join(', ') : 'dans aucune phase'}
          {row.sheet ? ` · feuille « ${row.sheet} », ligne ${row.srow}` : ''}
        </p>
      </div>
      <GalleyLegend withPredictions={Boolean(preds.phase3)} />
      <Galley row={row} predicted={predicted} />
      <dl className="facts">
        <dt>Événement 1</dt><dd>{row.e1 || '—'}</dd>
        <dt>Événement 2</dt><dd>{row.e2 || '—'}</dd>
        <dt>Relation</dt>
        <dd><span className="tag">{row.rel || '—'}</span> <span className="orig">valeur d'origine : {row.rel_raw || '—'}</span><Verdict task="phase1" row={row} preds={preds} /></dd>
        <dt>Stance</dt>
        <dd><span className="tag">{stanceOf(row) || '—'}</span> <span className="orig">valeur d'origine : {row.stance_raw || '—'}</span><Verdict task="phase2" row={row} preds={preds} /></dd>
        <dt>Drapeaux</dt><dd>{row.flags ? row.flags.split(';').join(', ') : '—'}</dd>
        <dt>Spans d'acteurs</dt>
        <dd>
          {row.spans.length === 0 ? '—' : row.spans.map(([a, b]) => (
            <div key={`${a}-${b}`}><span className="num muted">{a}–{b}</span> {row.text.slice(a, b)}</div>
          ))}
        </dd>
      </dl>
    </article>
  )
}

export default function Donnees({ id }) {
  const { rows, mode } = useApp()
  const [f, setF] = useState({ q: '', doc: '', phase: '', rel: '', stance: '', flag: '' })
  const preds = useActivePredictions()
  const readerRef = useRef(null)

  const docs = useMemo(() => [...new Set((rows || []).map((r) => r.doc))].sort(), [rows])
  const list = useMemo(() => (rows || []).filter((r) => matches(r, f)), [rows, f])
  const selected = rows?.find((r) => r.id === id) || null

  useEffect(() => {
    if (id && readerRef.current && window.matchMedia('(max-width: 960px)').matches) {
      readerRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }, [id])

  if (!rows) return <section className="section"><div className="skeleton-line" style={{ width: '50%' }} /></section>
  const splits = [...new Set(rows.map((r) => r.split))]

  return (
    <section className="section">
      <div className="section-head">
        <div>
          <h1>Données annotées</h1>
          <p className="lede">
            {fmtInt(rows.length)} lignes, {fmtInt(docs.length)} documents ({splits.join(', ')}).
            {mode !== 'online' || splits.length === 1 ? " Seul l'entraînement est public : dev et test ne sont pas publiés." : ''}
          </p>
        </div>
      </div>
      <div className="data-layout">
        <div>
          <Filters f={f} set={setF} docs={docs} />
          <div className="count-line" aria-live="polite">
            <span>{fmtInt(list.length)} ligne(s) affichée(s) sur {fmtInt(rows.length)}</span>
            {Object.values(f).some(Boolean) && <button className="btn quiet" onClick={() => setF({ q: '', doc: '', phase: '', rel: '', stance: '', flag: '' })}>Effacer les filtres</button>}
          </div>
          {list.length === 0 ? (
            <div className="empty-state"><h3>Aucune ligne ne correspond.</h3><p>Élargissez un filtre ou effacez la recherche.</p></div>
          ) : (
            <div className="rows-table">
              <table className="ledger">
                <thead>
                  <tr><th scope="col">Ligne · document</th><th scope="col">Phases</th><th scope="col">Relation · stance</th><th scope="col" className="hide-sm">Passage</th></tr>
                </thead>
                <tbody>
                  {list.map((r) => (
                    <tr key={r.id} className={r.id === id ? 'is-selected' : ''} onClick={() => { location.hash = href('donnees', r.id) }}>
                      <td className="row-id"><a href={href('donnees', r.id)} onClick={(e) => e.stopPropagation()} aria-current={r.id === id ? 'true' : undefined}>{r.id}</a><small title={r.doc}>{r.doc}</small></td>
                      <td className="phases-cell num">{['p1', 'p2', 'p3'].map((p, i) => (r[p] ? `P${i + 1}` : null)).filter(Boolean).join(' ') || '—'}</td>
                      <td><span className="tag">{r.rel || '—'}</span><span className="tag muted">{stanceOf(r) || '—'}</span></td>
                      <td className="excerpt hide-sm">{r.span.slice(0, 120)}{r.span.length > 120 ? '…' : ''}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
        <div ref={readerRef}>
          {selected ? <Reader row={selected} preds={preds} /> : (
            <div className="reader empty-state">
              <h3>Choisissez une ligne pour lire le passage.</h3>
              <p>Le texte s'affiche avec son contexte, le passage annoté, les spans d'acteurs de la phase 3 et, si l'API tourne, les prédictions des modèles actifs.</p>
            </div>
          )}
        </div>
      </div>
    </section>
  )
}
