"""Compare des variantes de la phase 1 en validation croisée sur train + dev.

    python -m src.benchmark_phase1                      # toutes les variantes
    python -m src.benchmark_phase1 --variante sym       # une seule
    python -m src.benchmark_phase1 --dev                # sur le dev officiel (14 lignes) au lieu de la CV
    python -m src.benchmark_phase1 --model qwen3:14b --think non   # la même chose sur un autre modèle

Le dev officiel ne fait que 14 lignes : une erreur y vaut 7 points de macro-F1, de quoi classer deux
variantes à l'envers. On mesure donc en validation croisée à 5 plis sur les 73 lignes étiquetées
(train + dev), avec la formule de macro-F1 du programme de score officiel (src/scorers/).
"""
from __future__ import annotations

import argparse
import time

from sklearn.model_selection import StratifiedKFold

from .cv import folds as grouped_folds
from .cv import macro_f1, n_groups
from .data import TASKS, rows_for
from .llm import MODEL, LLMDirection

LABELS = ("CAUSES", "IS_CAUSED_BY")

VARIANTES = {
    "base":     dict(shots="proches", symetrie=False, indice=False),   # l'approche initiale
    "fixes":    dict(shots="fixes", symetrie=False, indice=False),
    "indice":   dict(shots="proches", symetrie=False, indice=True),
    "sym":      dict(shots="proches", symetrie=True, indice=False),
    "sym+ind":  dict(shots="proches", symetrie=True, indice=True),
    "sym+ctx":  dict(shots="proches", symetrie=True, indice=False, context=True),
    "complet":  dict(shots="proches", symetrie=True, indice=True, context=True),
    "sym+fixes": dict(shots="fixes", symetrie=True, indice=False),
    "sym+k0":   dict(shots="proches", symetrie=True, indice=False, k=0),
    "sym+k2":   dict(shots="proches", symetrie=True, indice=False, k=2),
    "sym+k4":   dict(shots="proches", symetrie=True, indice=False, k=4),
    "sym+k10":  dict(shots="proches", symetrie=True, indice=False, k=10),
    "sym+k16":  dict(shots="proches", symetrie=True, indice=False, k=16),
    "sym+k24":  dict(shots="proches", symetrie=True, indice=False, k=24),
    "sym+k32":  dict(shots="proches", symetrie=True, indice=False, k=32),
    # les deux gains se cumulent-ils ? (contexte avant/après + beaucoup d'exemples)
    "sym+ctx+k10": dict(shots="proches", symetrie=True, indice=False, context=True, k=10),
    "sym+ctx+k16": dict(shots="proches", symetrie=True, indice=False, context=True, k=16),
    "sym+ctx+k24": dict(shots="proches", symetrie=True, indice=False, context=True, k=24),
}


def cross_val(rows, y, params: dict, n_folds: int = 5, seed: int = 0,
              groupes: bool = True) -> tuple[list[str], list[str]]:
    """Prédictions hors pli pour toutes les lignes : chaque ligne est prédite par un modèle qui ne l'a pas vue.

    Par défaut les plis sont groupés par document (src/cv.py) : 73 lignes de la phase 1 ne viennent que
    de 51 documents, et deux passages du même document partagent leur contexte. Sans groupement, un
    passage presque identique à celui qu'on teste peut servir d'exemple étiqueté au LLM, ce qui revient
    à lui souffler la réponse. groupes=False reproduit le découpage stratifié simple, pour comparaison.
    """
    pred = [""] * len(rows)
    splits = (grouped_folds(rows, n_folds) if groupes
              else StratifiedKFold(n_splits=n_folds, shuffle=True, random_state=seed).split(rows, y))
    for train_idx, test_idx in splits:
        model = LLMDirection(**params).fit([rows[i] for i in train_idx], [y[i] for i in train_idx])
        for i, p in zip(test_idx, model.predict([rows[i] for i in test_idx])):
            pred[i] = p
    return y, pred


def on_dev(params: dict) -> tuple[list[str], list[str]]:
    task = TASKS["phase1"]
    train, dev = rows_for(task, "train"), rows_for(task, "dev")
    model = LLMDirection(**params).fit(train, [r["rel"] for r in train])
    return [r["rel"] for r in dev], model.predict(dev)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Compare les variantes LLM de la phase 1.")
    ap.add_argument("--variante", choices=list(VARIANTES), action="append", help="défaut : toutes")
    ap.add_argument("--dev", action="store_true", help="évaluer sur le dev officiel au lieu de la CV")
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--model", default=MODEL, help=f"modèle Ollama (défaut : {MODEL})")
    ap.add_argument("--think", choices=("oui", "non"), default=None,
                    help="mode raisonnement des modèles qui en ont un (qwen3…) ; défaut : leur réglage")
    ap.add_argument("--sans-groupes", action="store_true",
                    help="plis stratifiés simples au lieu de plis groupés par document (optimiste)")
    args = ap.parse_args(argv)
    extra = {"model": args.model}
    if args.think is not None:
        extra["think"] = args.think == "oui"

    task = TASKS["phase1"]
    rows = rows_for(task, "train") + rows_for(task, "dev")
    y = [r["rel"] for r in rows]
    if args.dev:
        jeu = f"dev officiel, {len(rows_for(task, 'dev'))} lignes"
    else:
        decoupe = "stratifiés" if args.sans_groupes else f"groupés, {n_groups(rows)} documents"
        jeu = f"CV {args.folds} plis {decoupe}, {len(rows)} lignes"
    print(f"modèle : {args.model}   ({jeu})\n")
    print(f"{'variante':14} {'macro-F1':>9} {'exactitude':>11} {'erreurs':>8}  {'durée':>7}")

    for name in args.variante or list(VARIANTES):
        params = VARIANTES[name] | extra
        start = time.monotonic()
        truth, pred = (on_dev(params) if args.dev else
                       cross_val(rows, y, params, args.folds, groupes=not args.sans_groupes))
        bad = sum(t != p for t, p in zip(truth, pred))
        print(f"{name:14} {macro_f1(truth, pred):9.3f} {1 - bad / len(truth):11.3f} "
              f"{bad:4}/{len(truth):<3} {time.monotonic() - start:6.0f}s", flush=True)


if __name__ == "__main__":
    main()
