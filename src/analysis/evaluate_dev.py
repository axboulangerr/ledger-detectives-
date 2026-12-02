"""Évaluation des modèles avec le programme de score officiel, et export des CSV d'évaluation.

    python -m src.analysis.evaluate_dev                    # modèles actifs du registre
    python -m src.analysis.evaluate_dev --all              # tous les modèles du registre
    python -m src.analysis.evaluate_dev --phase phase1     # une seule phase
    python -m src.analysis.evaluate_dev --phase phase1 --predictions mes_predictions.csv   # fichier externe

Modèles du registre : leurs prédictions d'évaluation (jeu dev si data/processed/ existe, sinon validation
croisée groupée sur l'entraînement public, voir models/registry.py) sont rescorées par le programme officiel.
Fichier externe : il est noté sur les lignes dev de data/processed/ (format de soumission : row_id + étiquette,
ou row_id,start,end pour la phase 3).

Sorties dans reports/evaluation/ (--out pour changer) :
  summary.csv                         une ligne par modèle : phase, modèle, jeu évalué, toutes les métriques
  <phase>/<id>_predictions.csv        prédictions au format de soumission
  <phase>/<id>_details.csv            détail par ligne (étiquette, prédiction, juste/faux ; spans retrouvés)
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from ..data.dataset import TASKS, in_task, label_of, load_rows
from ..evaluation.scoring import official_score
from ..models.registry import Registry
from ..paths import ROOT

OUT = ROOT / "reports" / "evaluation"


def _iou(a, b) -> float:
    inter = max(0, min(a[1], b[1]) - max(a[0], b[0]))
    return inter / ((a[1] - a[0]) + (b[1] - b[0]) - inter)


def _write(path: Path, header: list[str], rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def score(task, preds: dict, rows: list[dict]) -> dict:
    """Score officiel de prédictions {row_id: étiquette | [[start, end], ...]} sur les lignes données."""
    rows = [r for r in rows if r["id"] in preds]
    if task.is_spans:
        pred = [(r["id"], a, b) for r in rows for a, b in preds[r["id"]]]
        truth = [(r["id"], a, b) for r in rows for a, b in r["spans"]]
        return official_score(task, pred, truth, [r["id"] for r in rows])
    return official_score(task, {r["id"]: preds[r["id"]] for r in rows}, {r["id"]: label_of(task, r) for r in rows})


def export(task, name: str, preds: dict, rows: list[dict], out: Path) -> None:
    """Prédictions au format de soumission et détail ligne par ligne."""
    rows = [r for r in rows if r["id"] in preds]
    base = out / task.key / name
    if task.is_spans:
        _write(Path(f"{base}_predictions.csv"), ["row_id", "start", "end"],
               [[r["id"], a, b] for r in rows for a, b in preds[r["id"]]])
        details = []
        for r in rows:
            gold, pred = [tuple(g) for g in r["spans"]], [tuple(p) for p in preds[r["id"]]]
            found = sum(any(_iou(g, p) >= 0.5 for p in pred) for g in gold)
            details.append([r["id"], r["doc"], len(gold), len(pred), found,
                            " | ".join(r["text"][a:b] for a, b in gold), " | ".join(r["text"][a:b] for a, b in pred)])
        _write(Path(f"{base}_details.csv"),
               ["row_id", "document", "spans_annotes", "spans_predits", "annotes_retrouves", "texte_annote", "texte_predit"],
               details)
    else:
        _write(Path(f"{base}_predictions.csv"), ["row_id", task.pred_col], [[r["id"], preds[r["id"]]] for r in rows])
        _write(Path(f"{base}_details.csv"), ["row_id", "document", "etiquette", "prediction", "juste", "passage"],
               [[r["id"], r["doc"], label_of(task, r), preds[r["id"]], int(label_of(task, r) == preds[r["id"]]),
                 r["span"][:300]] for r in rows])


def read_predictions(task, path: Path) -> dict:
    with open(path, newline="", encoding="utf-8") as f:
        data = list(csv.DictReader(f))
    if task.is_spans:
        out: dict = {}
        for d in data:
            out.setdefault(d["row_id"], []).append([int(d["start"]), int(d["end"])])
        return out
    return {d["row_id"]: d[task.pred_col] for d in data}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--phase", choices=list(TASKS), help="une seule phase (par défaut : toutes)")
    ap.add_argument("--all", action="store_true", help="tous les modèles du registre, pas seulement les actifs")
    ap.add_argument("--predictions", type=Path, help="fichier de prédictions externe à noter sur le jeu dev")
    ap.add_argument("--out", type=Path, default=OUT, help=f"dossier de sortie (défaut : {OUT.relative_to(ROOT)})")
    args = ap.parse_args(argv)

    rows, source = load_rows()
    summary = []

    if args.predictions:
        if not args.phase:
            ap.error("--predictions demande --phase")
        task = TASKS[args.phase]
        dev = [r for r in rows if r["split"] == "dev" and in_task(task, r)]
        if not dev:
            print("Pas de jeu dev local : placez le classeur dans data/raw/ puis lancez `make dataset`.", file=sys.stderr)
            return 1
        preds = read_predictions(task, args.predictions)
        missing = [r["id"] for r in dev if r["id"] not in preds]
        if missing:
            print(f"{len(missing)} ligne(s) dev sans prédiction, ex. {missing[:5]}", file=sys.stderr)
            return 1
        scores = score(task, preds, dev)
        export(task, args.predictions.stem, preds, dev, args.out)
        summary.append([task.key, args.predictions.stem, args.predictions.name, "", "", f"jeu dev ({len(dev)} lignes)",
                        len(dev), scores])
    else:
        registry = Registry()
        models = [m for m in registry.list(args.phase) if args.all or m["active"]]
        if not models:
            print("Aucun modèle à évaluer : entraînez-en depuis le tableau de bord ou l'API.", file=sys.stderr)
            return 1
        for m in sorted(models, key=lambda m: (m["task"], not m["active"], -m["evaluation"]["main"])):
            task = TASKS[m["task"]]
            preds = registry.predictions(m["id"])
            scores = score(task, preds, [r for r in rows if in_task(task, r)])
            export(task, m["id"], preds, rows, args.out)
            summary.append([task.key, m["id"], m["name"], m["kind"], int(m["active"]), m["evaluation"]["label"],
                            len(preds), scores])

    metrics = sorted({k for *_, s in summary for k in s})
    _write(args.out / "summary.csv",
           ["phase", "modele", "nom", "famille", "actif", "evaluation", "lignes", "score"] + metrics,
           [row[:-1] + [round(row[-1][TASKS[row[0]].metric], 4)]
            + [round(row[-1][k], 4) if k in row[-1] else "" for k in metrics] for row in summary])

    print(f"Source des données : {source}. CSV écrits dans {args.out}")
    for phase, mid, name, _, active, label, n, s in summary:
        main_metric = TASKS[phase].metric
        print(f"  {phase}  {s[main_metric]:.3f}  {'actif ' if active == 1 else '      '}{name}  ({label})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
