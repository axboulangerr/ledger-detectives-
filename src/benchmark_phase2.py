"""Compare des variantes de la phase 2 (stance) en validation croisée groupée sur train + dev.

    python -m src.benchmark_phase2
    python -m src.benchmark_phase2 --variante llm --model qwen3:14b --think non

Les plis sont groupés par document (src/cv.py) : les passages d'un même texte partagent leur contexte,
et les séparer au hasard laisserait le modèle retrouver au test un texte déjà vu à l'entraînement.
C'est pourquoi les scores ici sont plus bas, et plus honnêtes, que sur un découpage aléatoire.
"""
from __future__ import annotations

import argparse
import time

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer

from . import phase2
from .cv import folds, macro_f1, n_groups
from .data import TASKS, rows_for
from .llm import MODEL


def _spans(rows):
    return [r["span"] for r in rows]


def _contexte(rows):
    return [phase2.with_context(r) for r in rows]


def officielle():
    """La baseline du kit : passage seul, mots et bigrammes."""
    return make_pipeline(FunctionTransformer(_spans),
                         TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
                         LogisticRegression(max_iter=1000, class_weight="balanced"))


def sans_contexte():
    return make_pipeline(FunctionTransformer(_spans), TfidfVectorizer(sublinear_tf=True),
                         LogisticRegression(max_iter=5000, class_weight="balanced"))


def caracteres():
    """N-grammes de caractères : robustes à l'orthographe et aux coupures de l'OCR d'archives."""
    return make_pipeline(FunctionTransformer(_contexte),
                         TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True,
                                         min_df=2),
                         LogisticRegression(C=1.0, max_iter=5000, class_weight="balanced"))


MODELES = {
    "officielle":  officielle,
    "sans_ctx":    sans_contexte,
    "actuel":      phase2.build_model,          # TF-IDF mots sur passage + contexte
    "actuel_C0.3": lambda: phase2.build_model(C=0.3),
    "actuel_C3":   lambda: phase2.build_model(C=3.0),
    "caracteres":  caracteres,
}
LLM_VARIANTES = {
    "llm":        dict(k=16, context=True),
    "llm_k8":     dict(k=8, context=True),
    "llm_k24":    dict(k=24, context=True),
    "llm_sansctx": dict(k=16, context=False),
}


def evaluer(make, rows, y, n_splits: int = 5) -> tuple[list[str], list[str]]:
    pred = [""] * len(rows)
    for train_idx, test_idx in folds(rows, n_splits):
        model = make().fit([rows[i] for i in train_idx], [y[i] for i in train_idx])
        for i, p in zip(test_idx, model.predict([rows[i] for i in test_idx])):
            pred[i] = p
    return y, pred


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Compare les variantes de la phase 2.")
    ap.add_argument("--variante", action="append",
                    help=f"parmi {list(MODELES) + list(LLM_VARIANTES)} (défaut : toutes sauf LLM)")
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--model", default=MODEL, help="modèle Ollama pour les variantes llm")
    ap.add_argument("--think", choices=("oui", "non"), default=None)
    args = ap.parse_args(argv)

    task = TASKS["phase2"]
    rows = rows_for(task, "train") + rows_for(task, "dev")
    y = [r["stance"] for r in rows]
    print(f"phase 2 — CV {args.folds} plis groupés, {len(rows)} lignes, {n_groups(rows)} documents\n")
    print(f"{'variante':14} {'macro-F1':>9} {'exactitude':>11} {'erreurs':>9}  {'durée':>7}")

    for name in args.variante or list(MODELES):
        start = time.monotonic()
        if name in MODELES:
            make = MODELES[name]
        else:
            from .llm import LLMStance
            extra = {"model": args.model}
            if args.think is not None:
                extra["think"] = args.think == "oui"
            make = lambda p=LLM_VARIANTES[name] | extra: LLMStance(**p)
        truth, pred = evaluer(make, rows, y, args.folds)
        bad = sum(t != p for t, p in zip(truth, pred))
        print(f"{name:14} {macro_f1(truth, pred):9.3f} {1 - bad / len(truth):11.3f} "
              f"{bad:4}/{len(truth):<4} {time.monotonic() - start:6.0f}s", flush=True)


if __name__ == "__main__":
    main()
