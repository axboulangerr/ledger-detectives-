"""Entraîne, évalue sur le dev et prédit le test pour chaque phase.

    python -m src.evaluate                       # les trois phases
    python -m src.evaluate --phase phase2        # une seule phase
    python -m src.evaluate --phase phase1 --phase1 llm   # phase 1 par le LLM local plutôt que mDeBERTa

Pour chaque phase : le modèle et la baseline officielle sont appris sur le train, leurs prédictions dev sont
écrites au format de soumission puis notées par src/evaluate_dev.py (qui lance le scorer officiel de
src/scorers/) ; enfin le modèle est réappris sur train + dev pour prédire le test.

Sorties dans reports/ :
  dev_scores.csv                     une ligne par (phase, modèle) : toutes les métriques du scorer officiel
  dev/<phase>_<modèle>_predictions.csv  prédictions dev notées par evaluate_dev.py
  dev/<phase>_details.csv            détail ligne par ligne du modèle sur le dev
  submission/predictions_<phase>.csv fichiers à soumettre (format Codabench)
"""
from __future__ import annotations

import argparse
import ast
import csv
import re
import subprocess
import sys
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer

from . import phase1, phase2, phase3
from .data import DATA, ROOT, TASKS, Task, label, rows_for

OUT = ROOT / "reports"
MODELS = {"phase1": phase1.build_model, "phase2": phase2.build_model, "phase3": phase3.build_model}
# Phase 1 : deux pistes. "nli" affine mDeBERTa-v3-XNLI ; "llm" interroge un LLM local via Ollama,
# sans entraînement (voir src/llm.py et le banc d'essai src/benchmark_phase1.py).
PHASE1_FAMILIES = ("nli", "llm")
CAPITALIZED = re.compile(r"\b[A-ZÉÈ][\w'’-]+(?:\s+(?:de|du|des|la|le|d')?\s*[A-ZÉÈ][\w'’-]+)*")


# ---------------------------------------------------------------- baselines officielles (kit de démarrage)

def _baseline_text(task: Task):
    if task.key == "phase1":
        return lambda rows: [f"{r['span']} || {r['e1']} || {r['e2']}" for r in rows]
    return lambda rows: [r["span"] for r in rows]


class Baseline:
    """TF-IDF + régression logistique (phases 1-2) ; suites de mots capitalisés (phase 3)."""

    def __init__(self, task: Task):
        self.task = task
        if not task.is_spans:
            self.model = make_pipeline(FunctionTransformer(_baseline_text(task)),
                                       TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
                                       LogisticRegression(max_iter=1000, class_weight="balanced"))

    def fit(self, rows, y=None):
        if not self.task.is_spans:
            self.model.fit(rows, y)
        return self

    def predict(self, rows):
        if self.task.is_spans:
            return [[(m.start(), m.end()) for m in CAPITALIZED.finditer(r["text"])] for r in rows]
        return list(self.model.predict(rows))


# ---------------------------------------------------------------- entraînement, score, export

def fit(task: Task, model, rows):
    return model.fit(rows) if task.is_spans else model.fit(rows, [label(task, r) for r in rows])


EVALUATE_DEV = Path(__file__).resolve().parent / "evaluate_dev.py"


def evaluate_dev(phase: str, predictions: Path) -> dict:
    """Note un fichier de prédictions dev avec src/evaluate_dev.py ; renvoie les métriques du scorer officiel."""
    proc = subprocess.run([sys.executable, str(EVALUATE_DEV), phase, str(predictions), str(DATA)],
                          capture_output=True, text=True)
    lines = proc.stdout.strip().splitlines()
    if proc.returncode != 0 or not lines:
        raise RuntimeError(f"evaluate_dev.py a échoué ({phase}) : {(proc.stderr or proc.stdout).strip()}")
    return ast.literal_eval(lines[-1])  # le scorer imprime le dict des scores en dernière ligne


def _write(path: Path, header, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def _iou(a, b) -> float:
    inter = max(0, min(a[1], b[1]) - max(a[0], b[0]))
    return inter / ((a[1] - a[0]) + (b[1] - b[0]) - inter)


def write_submission(task: Task, rows, preds, path: Path) -> None:
    if task.is_spans:
        _write(path, ["row_id", "start", "end"], [[r["id"], a, b] for r, ps in zip(rows, preds) for a, b in ps])
    else:
        _write(path, ["row_id", task.pred_col], [[r["id"], p] for r, p in zip(rows, preds)])


def write_details(task: Task, rows, preds, path: Path) -> None:
    if task.is_spans:
        _write(path, ["row_id", "spans_annotes", "spans_predits", "annotes_retrouves", "texte_annote", "texte_predit"],
               [[r["id"], len(r["spans"]), len(ps), sum(any(_iou(g, p) >= 0.5 for p in ps) for g in r["spans"]),
                 " | ".join(r["text"][a:b] for a, b in r["spans"]), " | ".join(r["text"][a:b] for a, b in ps)]
                for r, ps in zip(rows, preds)])
    else:
        _write(path, ["row_id", "etiquette", "prediction", "juste", "passage"],
               [[r["id"], label(task, r), p, int(label(task, r) == p), r["span"][:300]] for r, p in zip(rows, preds)])


def run(phases, out: Path = OUT, phase1_family: str = "nli") -> list[dict]:
    models = dict(MODELS)
    if phase1_family == "llm":
        from .llm import build_model as llm_model  # importé à la demande : exige Ollama
        models["phase1"] = llm_model
    results = []
    for key in phases:
        task = TASKS[key]
        train, dev, test = (rows_for(task, s) for s in ("train", "dev", "test"))
        for name, make in (("baseline officielle", lambda: Baseline(task)), ("modèle", models[key])):
            preds = fit(task, make(), train).predict(dev)
            pred_path = out / "dev" / f"{key}_{'modele' if name == 'modèle' else 'baseline'}_predictions.csv"
            write_submission(task, dev, preds, pred_path)
            scores = evaluate_dev(key, pred_path)
            results.append({"phase": key, "modele": name, "score": round(scores[task.metric], 4),
                            **{k: round(v, 4) for k, v in scores.items()}})
            print(f"{key}  {name:20} {task.metric} = {scores[task.metric]:.3f}  (dev, {len(dev)} lignes)", flush=True)
            if name == "modèle":
                write_details(task, dev, preds, out / "dev" / f"{key}_details.csv")
        final = fit(task, models[key](), train + dev)
        write_submission(task, test, final.predict(test), out / "submission" / f"predictions_{key}.csv")
    metrics = sorted({k for r in results for k in r} - {"phase", "modele", "score"})
    _write(out / "dev_scores.csv", ["phase", "modele", "score"] + metrics,
           [[r["phase"], r["modele"], r["score"]] + [r.get(k, "") for k in metrics] for r in results])
    print(f"CSV écrits dans {out}")
    return results


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Entraîne, évalue sur le dev et prédit le test.")
    ap.add_argument("--phase", choices=list(TASKS), action="append", help="phase(s) à traiter (défaut : toutes)")
    ap.add_argument("--out", type=Path, default=OUT, help="dossier de sortie (défaut : reports/)")
    ap.add_argument("--phase1", choices=PHASE1_FAMILIES, default="nli",
                    help="modèle de la phase 1 : nli (mDeBERTa affiné) ou llm (LLM local via Ollama)")
    args = ap.parse_args(argv)
    run(args.phase or list(TASKS), args.out, args.phase1)


if __name__ == "__main__":
    main()
