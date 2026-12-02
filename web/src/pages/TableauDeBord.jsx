import { TASKS } from '../api.js'
import { href, useApp } from '../App.jsx'
import { fmtInt, fmtPct, fmtScore, fmtWhen, nameOf } from '../format.js'
import { BilanPostes, FirstRun } from './Modeles.jsx'

// Une barre par valeur, valeurs écrites : la répartition d'une phase en un coup d'œil.
function MiniDist({ rows }) {
  const max = Math.max(1, ...rows.map((r) => r.count))
  const total = rows.reduce((s, r) => s + r.count, 0) || 1
  return (
    <table className="ledger compact">
      <tbody>
        {rows.map((r) => (
          <tr key={r.label} title={`${r.label} : ${fmtInt(r.count)} (${fmtPct(r.count / total)})`}>
            <td className="tag">{r.label}</td>
            <td className="r num">{fmtInt(r.count)}</td>
            <td className="r num muted">{fmtPct(r.count / total)}</td>
            <td className="bar-cell" aria-hidden="true"><div className="bar" style={{ width: `${(r.count / max) * 100}%` }} /></td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function DerniersModeles() {
  const { mode, models } = useApp()
  if (mode === 'checking') return <div className="skeleton-line" />
  if (mode !== 'online') {
    return (
      <p className="muted">
        Le registre vit dans l'API Python. Lancez <code>make api</code> puis connectez-vous depuis l'indicateur de la barre latérale.
      </p>
    )
  }
  if (models.length === 0) return <FirstRun />
  const latest = [...models].sort((a, b) => b.created_at.localeCompare(a.created_at)).slice(0, 6)
  return (
    <div className="table-wrap">
      <table className="ledger compact">
        <thead>
          <tr><th scope="col">Modèle</th><th scope="col">Phase</th><th scope="col" className="r">Score</th><th scope="col" className="r hide-sm">Entraîné</th></tr>
        </thead>
        <tbody>
          {latest.map((m) => (
            <tr key={m.id} className={m.active ? 'is-active' : ''}>
              <td className="model-name">
                <a href={href('modeles', m.id)}>{nameOf(m.name)}</a>
                {m.active && <span className="actif-mark"> · actif</span>}
              </td>
              <td className="params num">P{TASKS[m.task].n}</td>
              <td className="r num score-cell">{fmtScore(m.evaluation.main)}</td>
              <td className="r params num hide-sm">{fmtWhen(m.created_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default function TableauDeBord() {
  const { mode, stats, health, models } = useApp()
  const online = mode === 'online'
  const evalWord = health?.has_dev ? 'sur le jeu dev' : 'en validation croisée à 5 plis'

  return (
    <>
      <header className="page-head">
        <div>
          <h1>Tableau de bord</h1>
          <p className="lede">
            Les modèles qui servent chaque phase, leur score officiel{online ? ` ${evalWord}` : ''}, et l'état des données.
          </p>
        </div>
        {online && models.length > 0 && <a className="btn" href={href('modeles', 'nouveau')}>Entraîner un modèle</a>}
      </header>

      <section className="panel" aria-labelledby="tb-actifs">
        <div className="panel-head">
          <h2 id="tb-actifs">Modèles actifs</h2>
          <a href={href('modeles')}>Tout le registre</a>
        </div>
        <BilanPostes />
      </section>

      <div className="dash-grid">
        <section className="panel" aria-labelledby="tb-derniers">
          <div className="panel-head">
            <h2 id="tb-derniers">Derniers entraînements</h2>
            {online && <span className="muted num">{fmtInt(models.length)} au registre</span>}
          </div>
          <DerniersModeles />
        </section>

        <section className="panel" aria-labelledby="tb-donnees">
          <div className="panel-head">
            <h2 id="tb-donnees">Données</h2>
            <a href={href('donnees')}>Parcourir</a>
          </div>
          {stats ? (
            <>
              <dl className="totaux compact">
                <div><dt>Lignes</dt><dd className="num">{fmtInt(stats.totals.rows)}</dd></div>
                <div><dt>Documents</dt><dd className="num">{fmtInt(stats.totals.documents)}</dd></div>
                <div><dt>Spans d'acteurs</dt><dd className="num">{fmtInt(stats.totals.spans)}</dd></div>
                <div><dt>Hors phases</dt><dd className="num">{fmtInt(stats.totals.in_no_phase)}</dd></div>
              </dl>
              <p className="muted panel-note">
                {stats.source === 'local' ? 'CSV locaux, dev et test compris.' : "Lignes d'entraînement publiques ; dev et test ne sont pas publiés."}
                {' '}Années {stats.years[0]?.value}–{stats.years[stats.years.length - 1]?.value}.
              </p>
            </>
          ) : <div className="skeleton-line" />}
        </section>
      </div>

      {stats && (
        <section className="panel" aria-labelledby="tb-etiquettes">
          <div className="panel-head">
            <h2 id="tb-etiquettes">Étiquettes par phase</h2>
            <a href={href('statistiques')}>Toutes les statistiques</a>
          </div>
          <div className="dash-grid three">
            {Object.entries(stats.tasks).map(([k, t]) => (
              <div key={k}>
                <h3 className="field-title">Phase {TASKS[k].n} · {TASKS[k].title} <span className="muted num">· {fmtInt(t.rows)} lignes</span></h3>
                {t.labels
                  ? <MiniDist rows={t.labels.map((l) => ({ label: l.value, count: l.count }))} />
                  : <MiniDist rows={[...t.spans_per_row].sort((a, b) => a.value - b.value).map((d) => ({ label: `${d.value} span${d.value > 1 ? 's' : ''}`, count: d.count }))} />}
              </div>
            ))}
          </div>
        </section>
      )}
    </>
  )
}
