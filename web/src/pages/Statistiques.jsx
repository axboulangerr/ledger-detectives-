import { TASKS } from '../api.js'
import { useApp } from '../App.jsx'
import { DistTable } from '../components.jsx'
import { fmtDocDate, fmtInt, fmtPct } from '../format.js'

const dist = (list) => list.map((d) => ({ label: String(d.value), count: d.count }))

function Cross({ data }) {
  const rels = [...new Set(data.map((d) => d.rel))]
  const stances = [...new Set(data.map((d) => d.stance))]
  const get = (r, s) => data.find((d) => d.rel === r && d.stance === s)?.count || 0
  return (
    <div className="table-wrap">
      <table className="ledger matrix">
        <thead>
          <tr><th scope="col">Relation ↓ · stance →</th>{stances.map((s) => <th key={s} scope="col" className="r">{s}</th>)}<th scope="col" className="r">Total</th></tr>
        </thead>
        <tbody>
          {rels.map((r) => (
            <tr key={r}>
              <th scope="row" className="side">{r}</th>
              {stances.map((s) => <td key={s} className="cell num">{get(r, s) ? fmtInt(get(r, s)) : <span className="muted">·</span>}</td>)}
              <td className="cell num" style={{ fontWeight: 600 }}>{fmtInt(stances.reduce((a, s) => a + get(r, s), 0))}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function TaskBlock({ k, t }) {
  const task = TASKS[k]
  return (
    <div>
      <div className="section-head" style={{ marginBottom: 8 }}>
        <h3 style={{ fontSize: '1.0625rem', fontWeight: 650 }}>Phase {task.n} · {task.title}</h3>
        <span className="muted num">{fmtInt(t.rows)} lignes</span>
      </div>
      {t.labels ? <DistTable caption={`Étiquettes de la phase ${task.n}`} labelHead="Étiquette" rows={dist(t.labels)} /> : (
        <>
          <dl className="facts" style={{ marginTop: 0 }}>
            <dt>Spans annotés</dt><dd className="num">{fmtInt(t.spans)}</dd>
            <dt>Longueur d'un span</dt><dd className="num">médiane {fmtInt(t.span_length.median)} car. · de {fmtInt(t.span_length.min)} à {fmtInt(t.span_length.max)}</dd>
            <dt>Lignes sans span</dt><dd className="num">{fmtInt(t.rows_without_span)}</dd>
            <dt>Part du texte couverte</dt><dd className="num">{fmtPct(t.coverage_mean)} en moyenne</dd>
          </dl>
          <div style={{ marginTop: 16 }}>
            <DistTable caption="Nombre de spans par ligne" labelHead="Spans par ligne" valueLabel="Lignes"
              rows={[...t.spans_per_row].sort((a, b) => a.value - b.value).map((d) => ({ label: String(d.value), count: d.count }))} />
          </div>
        </>
      )}
    </div>
  )
}

export default function Statistiques() {
  const { stats } = useApp()
  if (!stats) return <section className="section"><div className="skeleton-line" style={{ width: '50%' }} /></section>
  const s = stats

  return (
    <>
      <section className="section">
        <div className="section-head">
          <div>
            <h1>Statistiques</h1>
            <p className="lede">
              Calculées sur les {fmtInt(s.totals.rows)} lignes {s.source === 'local' ? 'des CSV locaux (dev et test compris)' : "d'entraînement publiques"}.
              Les mêmes chiffres sont servis par l'API sur <code>/api/stats</code>.
            </p>
          </div>
        </div>
        <dl className="totaux">
          <div><dt>Lignes</dt><dd className="num">{fmtInt(s.totals.rows)}</dd></div>
          <div><dt>Documents</dt><dd className="num">{fmtInt(s.totals.documents)}</dd></div>
          <div><dt>Spans d'acteurs</dt><dd className="num">{fmtInt(s.totals.spans)}</dd></div>
          <div><dt>Hors des trois phases</dt><dd className="num">{fmtInt(s.totals.in_no_phase)}</dd></div>
        </dl>
      </section>

      <section className="section">
        <div className="section-head"><h2>Les trois tâches</h2><p>Une ligne peut servir à plusieurs phases.</p></div>
        <div className="stat-grid">
          {Object.entries(s.tasks).map(([k, t]) => <TaskBlock key={k} k={k} t={t} />)}
        </div>
      </section>

      <section className="section">
        <div className="section-head"><h2>Documents</h2><p>Assemblées générales d'actionnaires et presse, 1907-1950.</p></div>
        <div className="table-wrap">
          <table className="ledger">
            <thead>
              <tr>
                <th scope="col">Document</th><th scope="col" className="hide-sm">Date</th><th scope="col" className="hide-sm">Domaine</th>
                <th scope="col" className="r">Lignes</th><th scope="col" className="r">P1</th><th scope="col" className="r">P2</th><th scope="col" className="r">P3</th><th scope="col" className="r hide-sm">Spans</th>
              </tr>
            </thead>
            <tbody>
              {s.documents.map((d) => (
                <tr key={d.doc}>
                  <td>{d.doc}</td><td className="hide-sm num">{fmtDocDate(d.date)}</td><td className="hide-sm">{d.domain === 'PRESSE' ? 'presse' : 'assemblée générale'}</td>
                  <td className="r num">{fmtInt(d.rows)}</td><td className="r num">{fmtInt(d.p1)}</td><td className="r num">{fmtInt(d.p2)}</td><td className="r num">{fmtInt(d.p3)}</td><td className="r num hide-sm">{fmtInt(d.spans)}</td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr>
                <td>Total</td><td className="hide-sm" /><td className="hide-sm" />
                {['rows', 'p1', 'p2', 'p3'].map((k) => <td key={k} className="r num">{fmtInt(s.documents.reduce((a, d) => a + d[k], 0))}</td>)}
                <td className="r num hide-sm">{fmtInt(s.documents.reduce((a, d) => a + d.spans, 0))}</td>
              </tr>
            </tfoot>
          </table>
        </div>
      </section>

      <section className="section">
        <div className="stat-grid">
          <div>
            <div className="section-head"><h2>Relation et stance</h2></div>
            <Cross data={s.relation_x_stance} />
          </div>
          <div>
            <div className="section-head"><h2>Couples d'événements</h2><p>Les plus fréquents en phase 1.</p></div>
            <div className="table-wrap">
              <table className="ledger">
                <thead><tr><th scope="col">Événement 1 → événement 2</th><th scope="col">Relation</th><th scope="col" className="r">Lignes</th></tr></thead>
                <tbody>
                  {s.events.map((e) => (
                    <tr key={`${e.e1}-${e.e2}-${e.rel}`}><td className="event-pair">{e.e1.replaceAll('_', '_\u200b')} → {e.e2.replaceAll('_', '_\u200b')}</td><td className="tag">{e.rel}</td><td className="r num">{fmtInt(e.count)}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="stat-grid">
          <div>
            <div className="section-head"><h2>Longueur des passages</h2><p>Médiane {fmtInt(s.passage_length.median)} caractères.</p></div>
            <DistTable caption="Longueur des passages annotés" labelHead="Caractères" valueLabel="Passages"
              rows={s.passage_histogram.map((b) => ({ label: b.to ? `${fmtInt(b.from)} – ${fmtInt(b.to - 1)}` : `${fmtInt(b.from)} et plus`, count: b.count }))} />
          </div>
          <div>
            <div className="section-head"><h2>Années et drapeaux</h2></div>
            <DistTable caption="Lignes par année" labelHead="Année" valueLabel="Lignes" rows={s.years.map((y) => ({ label: y.value, count: y.count }))} />
            <div style={{ marginTop: 24 }}>
              {s.flags.length ? <DistTable caption="Drapeaux de normalisation" labelHead="Drapeau" valueLabel="Lignes" rows={dist(s.flags)} />
                : <p className="muted">Aucun drapeau.</p>}
            </div>
          </div>
        </div>
      </section>
    </>
  )
}
