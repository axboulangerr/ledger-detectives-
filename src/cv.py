"""Validation croisée groupée et métriques officielles, partagées par les bancs d'essai des trois phases.

Les jeux sont minuscules (73 à 106 lignes étiquetées) : le dev officiel, de 14 à 29 lignes, ne permet pas
de départager deux variantes, car une erreur y vaut plusieurs points de métrique. On mesure donc en
validation croisée sur train + dev.

Mais les lignes ne sont pas indépendantes : un même document d'archive fournit plusieurs passages, qui
partagent leur contexte avant/après (106 lignes de la phase 2 pour seulement 55 contextes distincts).
Découpées au hasard, deux lignes du même document se retrouvent de part et d'autre du pli, et le modèle
retrouve au test un texte presque identique à celui qu'il a appris : le score monte sans que le modèle
soit meilleur. `groups` regroupe donc les lignes qui partagent un contexte, et les plis respectent ces
groupes — c'est aussi ainsi qu'est construit le split officiel.
"""
from __future__ import annotations

from sklearn.model_selection import GroupKFold


def groups(rows: list[dict]) -> list[int]:
    """Un identifiant de document par ligne : deux lignes qui partagent un contexte sont du même document.

    Union-find sur les blocs de texte (pre, post, text) : le partage est transitif, une chaîne de
    passages qui se recouvrent deux à deux forme un seul document.
    """
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    keys = []
    for r in rows:
        own = f"id:{r['id']}"
        blocks = [b for b in (r.get("pre", ""), r.get("post", ""), r.get("text", "")) if b and len(b) > 40]
        for b in blocks:
            union(own, f"bloc:{b}")
        keys.append(own)
    roots = {}
    return [roots.setdefault(find(k), len(roots)) for k in keys]


def n_groups(rows: list[dict]) -> int:
    return len(set(groups(rows)))


def folds(rows: list[dict], n_splits: int = 5):
    """Les plis d'une validation croisée groupée : aucun document à cheval sur deux plis."""
    g = groups(rows)
    n_splits = min(n_splits, len(set(g)))
    return GroupKFold(n_splits=n_splits).split(rows, groups=g)


# ----------------------------------------------------------------- métriques des programmes officiels

def macro_f1(truth: list[str], pred: list[str]) -> float:
    """Macro-F1 des scorers des phases 1 et 2 : moyenne des F1 des classes présentes dans la référence."""
    f1s = []
    for lab in sorted(set(truth)):
        tp = sum(t == lab and p == lab for t, p in zip(truth, pred))
        fp = sum(t != lab and p == lab for t, p in zip(truth, pred))
        fn = sum(t == lab and p != lab for t, p in zip(truth, pred))
        f1s.append(2 * tp / (2 * tp + fp + fn) if tp else 0.0)
    return sum(f1s) / len(f1s)


def _iou(a, b) -> float:
    inter = max(0, min(a[1], b[1]) - max(a[0], b[0]))
    union = (a[1] - a[0]) + (b[1] - b[0]) - inter
    return inter / union if union else 0.0


def span_f1(truth: list[list], pred: list[list], seuil: float = 0.5) -> tuple[float, float, float]:
    """F1 de span du scorer de la phase 3 (src/scorers/task3_actors.py), reproduit à l'identique.

    Les spans d'une ligne sont dédoublonnés, puis appariés au meilleur IoU d'abord — et non dans
    l'ordre des prédictions — chaque span prédit et chaque span annoté ne servant qu'une fois.
    Renvoie (F1, précision, rappel).
    """
    tp = n_pred = n_true = 0
    for gold, got in zip(truth, pred):
        g_set = {tuple(g) for g in gold}
        p_set = {tuple(p) for p in got}
        n_pred += len(p_set)
        n_true += len(g_set)
        paires = sorted(((_iou(p, g), p, g) for p in p_set for g in g_set), reverse=True)
        used_p, used_g = set(), set()
        for score, p, g in paires:
            if score >= seuil and p not in used_p and g not in used_g:
                used_p.add(p)
                used_g.add(g)
                tp += 1
    precision = tp / n_pred if n_pred else 0.0
    rappel = tp / n_true if n_true else 0.0
    f1 = 2 * precision * rappel / (precision + rappel) if precision + rappel else 0.0
    return f1, precision, rappel
