"""Compare des variantes de la phase 3 (spans d'acteurs) en validation croisée groupée sur train + dev.

    python -m src.benchmark_phase3
    python -m src.benchmark_phase3 --variante actuel --variante max2

Les candidats sont produits par spaCy une seule fois (cache interne de phase3), puis chaque variante ne
change que le classement et le décodage. Métrique : le F1 de span officiel (IoU >= 0,5), reproduit à
l'identique dans src/cv.py.
"""
from __future__ import annotations

import argparse
import time

from . import phase3
from .cv import folds, n_groups, span_f1
from .data import TASKS, rows_for

# Le texte contient 1,74 span annoté en moyenne (69 textes sur 102 en ont exactement 2, 31 en ont 1) :
# autoriser 3 spans coûte de la précision. Les seuils et plafonds ci-dessous explorent ce compromis.
VARIANTES = {
    "actuel":   dict(threshold=0.7, max_spans=3),
    "max2":     dict(threshold=0.7, max_spans=2),
    "max1":     dict(threshold=0.7, max_spans=1),
    "s0.5_m2":  dict(threshold=0.5, max_spans=2),
    "s0.6_m2":  dict(threshold=0.6, max_spans=2),
    "s0.8_m2":  dict(threshold=0.8, max_spans=2),
    "s0.9_m2":  dict(threshold=0.9, max_spans=2),
    "s0.6_m3":  dict(threshold=0.6, max_spans=3),
    "s0.8_m3":  dict(threshold=0.8, max_spans=3),
}

# Le LLM recopie les fragments, le code les relocalise (src/llm_spans.py) : pas de classement à apprendre.
LLM_VARIANTES = {
    "llm":      dict(k=4, max_spans=3),
    "llm_m2":   dict(k=4, max_spans=2),
    "llm_k8":   dict(k=8, max_spans=3),
    "llm_k8m2": dict(k=8, max_spans=2),
}


def evaluer(make, rows, n_splits: int = 5):
    pred: list[list] = [[] for _ in rows]
    for train_idx, test_idx in folds(rows, n_splits):
        model = make().fit([rows[i] for i in train_idx])
        for i, p in zip(test_idx, model.predict([rows[i] for i in test_idx])):
            pred[i] = p
    return [r["spans"] for r in rows], pred


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Compare les variantes de la phase 3.")
    ap.add_argument("--variante", action="append",
                    help=f"parmi {list(VARIANTES) + list(LLM_VARIANTES)} (défaut : toutes sauf LLM)")
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--model", default=None, help="modèle Ollama pour les variantes llm")
    ap.add_argument("--think", choices=("oui", "non"), default=None)
    args = ap.parse_args(argv)

    manque = phase3.why_unavailable()
    if manque:
        raise SystemExit(f"La phase 3 a besoin de l'analyse syntaxique : {manque}")

    task = TASKS["phase3"]
    rows = rows_for(task, "train") + rows_for(task, "dev")
    print(f"phase 3 — CV {args.folds} plis groupés, {len(rows)} textes, {n_groups(rows)} documents")
    print(f"{sum(len(r['spans']) for r in rows)} spans annotés "
          f"({sum(len(r['spans']) for r in rows) / len(rows):.2f} par texte)\n")
    print(f"{'variante':10} {'F1':>7} {'précision':>10} {'rappel':>8} {'spans prédits':>14}  {'durée':>7}")

    for name in args.variante or list(VARIANTES):
        start = time.monotonic()
        if name in VARIANTES:
            make = lambda p=VARIANTES[name]: phase3.ActorSpanTagger(**p)
        else:
            from .llm_spans import LLMSpans
            extra = {k: v for k, v in (("model", args.model),) if v}
            if args.think is not None:
                extra["think"] = args.think == "oui"
            make = lambda p=LLM_VARIANTES[name] | extra: LLMSpans(**p)
        truth, pred = evaluer(make, rows, args.folds)
        f1, p, r = span_f1(truth, pred)
        print(f"{name:10} {f1:7.3f} {p:10.3f} {r:8.3f} {sum(len(x) for x in pred):14} "
              f"{time.monotonic() - start:6.0f}s", flush=True)


if __name__ == "__main__":
    main()
