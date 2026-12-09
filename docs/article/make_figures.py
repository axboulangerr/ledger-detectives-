"""Figures et tableaux de l'article qui manquaient au rapport HTML (données, scores dev, erreurs).

    .venv/bin/python docs/article/make_figures.py

Lit data/public_data/ et les prédictions dev de reports/dev/ (produites par python -m src.evaluate),
recalcule deux variantes sur le dev, puis écrit :
  docs/article/figures/*.svg et *.pdf   figures 07 à 10, et conversion PDF des figures 00 à 06
  docs/article/tables/*.tex            tableaux LaTeX (booktabs) à inclure par \\input
Les PDF demandent rsvg-convert (brew install librsvg).
"""
from __future__ import annotations

import csv
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import FunctionTransformer  # noqa: E402

from src import phase2, phase3  # noqa: E402
from src.data import TASKS, label, load, rows_for  # noqa: E402
from src.evaluate import evaluate_dev, fit, write_submission  # noqa: E402

FIG, TAB = HERE / "figures", HERE / "tables"
REPORTS = ROOT / "reports" / "dev"

# Palette de référence (validée daltonisme) : bleu / orange / aqua, gris pour le programme de départ.
BLUE, BLUE_L, ORANGE, AQUA, GREY, GREY_L = "#257de0", "#9dc8f7", "#f47230", "#00b894", "#9c9c9c", "#e2dfd8"
INK, MUTED, RULE = "#191919", "#666666", "#e2dfd8"
FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"


# ------------------------------------------------------------------------------------------- utilitaires

def fr(x: float, d: int = 3) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def tex(s: str) -> str:
    for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"),
                 ("{", r"\{"), ("}", r"\}"), ("_", r"\_\allowbreak{}"), ("’", "'"), ("—", "---"),
                 ("« ", "«~"), (" »", "~»")):  # guillemets insécables : jamais seuls en début de ligne
        s = s.replace(a, b)
    return s


def R(spec: str) -> str:
    """Colonnes p{} alignées à gauche (pas de justification forcée dans les cases étroites)."""
    return " ".join(r">{\raggedright\arraybackslash}" + c if c.startswith("p") else c for c in spec.split())


def cut(s: str, n: int) -> str:
    s = " ".join(s.split())
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + " […]"


def read(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def preds(path: Path) -> dict:
    return {r["row_id"]: (r.get("rel_type") or r.get("stance")) for r in read(path)}


def spans_of(path: Path) -> dict:
    out: dict[str, list] = {}
    for r in read(path):
        out.setdefault(r["row_id"], []).append((int(r["start"]), int(r["end"])))
    return out


class Svg:
    def __init__(self, w: int, h: int, label: str):
        self.w, self.h, self.parts = w, h, []
        self.label = label

    def text(self, x, y, s, size=13, color=INK, anchor="start", weight="normal"):
        self.parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
                          f'font-weight="{weight}">{esc(s)}</text>')

    def rect(self, x, y, w, h, fill, rx=0, stroke=None):
        st = f' stroke="{stroke}" stroke-width="1"' if stroke else ""
        self.parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 0):.1f}" height="{h:.1f}" rx="{rx}" '
                          f'fill="{fill}"{st}/>')

    def line(self, x1, y1, x2, y2, color=RULE, width=1, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" '
                          f'stroke-width="{width}"{d}/>')

    def legend(self, x, y, items):
        for name, color in items:
            self.rect(x, y - 10, 12, 12, color, rx=2)
            self.text(x + 18, y, name, 12, MUTED)
            x += 30 + 7 * len(name)

    def save(self, name: str) -> None:
        FIG.mkdir(parents=True, exist_ok=True)
        body = "\n".join(self.parts)
        (FIG / f"{name}.svg").write_text(
            f'<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" '
            f'height="{self.h}" viewBox="0 0 {self.w} {self.h}" font-family="{FONT}" role="img" '
            f'aria-label="{esc(self.label)}">\n<rect width="100%" height="100%" fill="#fff"/>\n{body}\n</svg>\n',
            encoding="utf-8")


def write_tex(name: str, body: str) -> None:
    TAB.mkdir(parents=True, exist_ok=True)
    (TAB / f"{name}.tex").write_text(body, encoding="utf-8")


# ------------------------------------------------------------------------------------------- données

def data_section():
    """Figure 07 et tableau des données : effectifs par split et proportions des classes."""
    stats = {}
    for key, task in TASKS.items():
        for split in ("train", "dev", "test"):
            rs = rows_for(task, split)
            if task.is_spans:
                c = Counter(min(len(r["spans"]), 3) for r in rs) if split != "test" else Counter()
                stats[key, split] = (len(rs), c, sum(len(r["spans"]) for r in rs), len({r["text"] for r in rs}))
            else:
                c = Counter(label(task, r) for r in rs) if split != "test" else Counter()
                stats[key, split] = (len(rs), c, 0, len({r["pre"] + r["post"] for r in rs}))

    panels = [("phase1", "Phase 1 · direction causale (passages)", [("CAUSES", BLUE), ("IS_CAUSED_BY", ORANGE)]),
              ("phase2", "Phase 2 · stance sur le profit (passages)", [("LEGITIMATE", BLUE), ("NA", ORANGE)]),
              ("phase3", "Phase 3 · spans d'acteurs (textes, par nombre de spans annotés)",
               [(1, BLUE), (2, ORANGE), (3, AQUA)])]
    W, x0, scale = 880, 90, 7.0
    s = Svg(W, 470, "Effectifs train, dev et test de chaque phase, et répartition des classes ; le test n'a pas "
                    "d'étiquettes publiques.")
    y = 34
    for key, title, classes in panels:
        s.text(20, y, title, 14, INK, weight="bold")
        names = [("1 span" if c == 1 else "2 spans" if c == 2 else "3 spans ou plus") if key == "phase3" else c
                 for c, _ in classes]
        s.legend(500, y, [(n, col) for n, (_, col) in zip(names, classes)] + [("sans étiquette", GREY_L)])
        y += 14
        for split in ("train", "dev", "test"):
            n, c, _, _ = stats[key, split]
            s.text(x0 - 12, y + 16, split, 12, MUTED, "end")
            x = x0
            if split == "test":
                s.rect(x, y + 4, n * scale, 18, GREY_L, rx=2)
                x += n * scale
            else:
                for cl, col in classes:
                    k = c.get(cl, 0)
                    if k:
                        s.rect(x, y + 4, k * scale - 2, 18, col, rx=2)
                        if k * scale >= 20:
                            s.text(x + k * scale / 2 - 1, y + 17, str(k), 11, "#fff", "middle", "bold")
                        x += k * scale
            pct = ""
            if split != "test" and key != "phase3":
                maj = max(c.values())
                pct = f" · classe majoritaire {round(100 * maj / n)} %"
            s.text(x + 8, y + 17, f"{n}{pct}", 12, INK)
            y += 26
        y += 34
    s.text(20, y - 14, "Une case = un passage (phases 1 et 2) ou un texte (phase 3). Le test (19, 23 et 20) n'a pas "
                       "d'étiquettes publiques.", 12, MUTED)
    s.h = y
    s.save("07-donnees")

    rows = []
    for key, task in TASKS.items():
        tr, dv, te = (stats[key, sp] for sp in ("train", "dev", "test"))
        if task.is_spans:
            classes = (f"train : {tr[2]} spans ({fr(tr[2] / tr[0], 2)} par texte) @@ "
                       f"dev : {dv[2]} spans ({fr(dv[2] / dv[0], 2)} par texte)")
            docs = f"{tr[3]} / {dv[3]} / {te[3]}"
        else:
            a, b = task.labels
            classes = (f"train : {a} {tr[1][a]}, {b} {tr[1][b]} @@ dev : {a} {dv[1][a]}, {b} {dv[1][b]}")
            docs = f"{tr[3]} / {dv[3]} / {te[3]}"
        rows.append(f"{key[-1]} & {tr[0]} & {dv[0]} & {te[0]} & {docs} & {tex(classes).replace(' @@ ', r' \newline ')} \\\\")
    write_tex("tab-donnees", "\n".join([
        r"\begin{tabular}{@{}l r r r c >{\raggedright\arraybackslash}p{7.2cm}@{}}",
        r"\toprule",
        r"Phase & Train & Dev & Test & Contextes distincts & Classes \\",
        r"\midrule", *rows, r"\bottomrule", r"\end{tabular}", ""]))
    return stats


# ------------------------------------------------------------------------------------------- scores dev

def dev_variants() -> dict:
    """Recalcule sur le dev deux variantes de méthode, notées par evaluate_dev.py (scorer officiel)."""
    out = {}
    t2, t3 = TASKS["phase2"], TASKS["phase3"]
    tr2, dv2 = rows_for(t2, "train"), rows_for(t2, "dev")
    variants2 = {
        "mots, passage seul": make_pipeline(FunctionTransformer(lambda rs: [r["span"] for r in rs]),
                                            TfidfVectorizer(sublinear_tf=True),
                                            LogisticRegression(max_iter=5000, class_weight="balanced")),
        "caractères 3-5 + contexte": make_pipeline(FunctionTransformer(phase2._context),
                                                   TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2,
                                                                   sublinear_tf=True),
                                                   LogisticRegression(max_iter=5000, class_weight="balanced")),
    }
    tr3, dv3 = rows_for(t3, "train"), rows_for(t3, "dev")
    with tempfile.TemporaryDirectory() as tmp:
        for name, model in variants2.items():
            p = Path(tmp) / "p2.csv"
            write_submission(t2, dv2, list(fit(t2, model, tr2).predict(dv2)), p)
            out["phase2", name] = evaluate_dev("phase2", p)
        tagger = phase3.ActorSpanTagger().fit(tr3)
        for thr, k in ((0.8, 2), (0.7, 1)):
            tagger.threshold, tagger.max_spans = thr, k
            p = Path(tmp) / "p3.csv"
            write_submission(t3, dv3, tagger.predict(dv3), p)
            out["phase3", f"seuil {fr(thr, 1)}, {k} span{'s' if k > 1 else ''} max"] = evaluate_dev("phase3", p)
        # rappel des candidats : part des spans annotés du dev qu'au moins un candidat recouvre (IoU ≥ 0,5)
        hit = sum(any(phase3.iou(c, g) >= 0.5 for c in phase3.candidates(r["text"])) for r in dv3 for g in r["spans"])
        out["phase3", "rappel des candidats"] = hit / sum(len(r["spans"]) for r in dv3)
    return out


def scores_section(variants: dict):
    base = {(r["phase"], r["modele"]): r for r in read(ROOT / "reports" / "dev_scores.csv")}
    g = lambda p, m: float(base[p, m]["score"])  # noqa: E731
    rows = [  # (phase, libellé, score, rôle)
        ("phase1", "Programme de départ : TF-IDF mots + bigrammes", g("phase1", "baseline officielle"), "base"),
        ("phase1", "mDeBERTa-v3-XNLI affiné, 4 hypothèses (retenu)", g("phase1", "modèle"), "retenu"),
        ("phase2", "Programme de départ : TF-IDF mots + bigrammes, passage seul", g("phase2", "baseline officielle"), "base"),
        ("phase2", "Variante : mots, passage seul", variants["phase2", "mots, passage seul"]["stance_macro_f1"], "var"),
        ("phase2", "Mots + contexte (retenu)", g("phase2", "modèle"), "retenu"),
        ("phase2", "Variante : caractères 3-5 + contexte",
         variants["phase2", "caractères 3-5 + contexte"]["stance_macro_f1"], "var"),
        ("phase3", "Programme de départ : mots capitalisés", g("phase3", "baseline officielle"), "base"),
        ("phase3", "Candidats + classement, seuil 0,7, 3 spans max (retenu)", g("phase3", "modèle"), "retenu"),
        ("phase3", "Variante : seuil 0,8, 2 spans max", variants["phase3", "seuil 0,8, 2 spans max"]["span_f1"], "var"),
        ("phase3", "Variante : seuil 0,7, 1 span max", variants["phase3", "seuil 0,7, 1 span max"]["span_f1"], "var"),
    ]
    color = {"base": GREY, "var": BLUE_L, "retenu": BLUE}
    titles = {"phase1": "Phase 1 · macro-F1 (14 passages)", "phase2": "Phase 2 · macro-F1 (29 passages)",
              "phase3": "Phase 3 · F1 de span, IoU ≥ 0,5 (28 textes)"}
    W, x0, bw = 880, 400, 400
    s = Svg(W, 10, "Scores sur le jeu de développement, calculés par evaluate_dev.py : programme de départ, "
                   "variantes et méthode retenue pour chaque phase.")
    s.legend(20, 24, [("programme de départ", GREY), ("variante", BLUE_L), ("méthode retenue", BLUE)])
    y, cur = 40, None
    for phase, name, v, role in rows:
        if phase != cur:
            y += 22
            s.text(20, y, titles[phase], 14, INK, weight="bold")
            y += 10
            cur = phase
        s.text(x0 - 12, y + 15, name, 12, INK if role == "retenu" else MUTED, "end",
               "bold" if role == "retenu" else "normal")
        s.rect(x0, y + 3, max(v * bw, 2), 16, color[role], rx=3)
        s.text(x0 + v * bw + 8, y + 16, fr(v), 12, INK)
        y += 24
    for t in (0, 0.25, 0.5, 0.75, 1):
        s.line(x0 + t * bw, 58, x0 + t * bw, y, RULE, 1, "2 3")
        s.text(x0 + t * bw, y + 16, fr(t, 2), 11, MUTED, "middle")
    s.h = y + 30
    s.save("08-scores-dev")

    # La méthode retenue est marquée d'une dague, et non en gras : le gras désigne d'ordinaire le meilleur score,
    # et sur le dev la méthode retenue n'est pas toujours la meilleure (elle est choisie en validation croisée).
    # La ligne LLM et les intervalles de confiance restent à compléter (prédictions dev du LLM non conservées).
    llm_dev = {"phase1": "Qwen3 14B, symétrie + contexte (sans entraînement)"}
    lines = [r"\begin{tabular}{@{}l l r l l@{}}", r"\toprule",
             r"Phase & Méthode & Dev & IC 95\,\% & Test (Codabench) \\", r"\midrule"]
    cur = None
    for phase, name, v, role in rows:
        if cur and phase != cur:
            lines.append(r"\addlinespace")
        cur = phase
        cell = f"{fr(v)}$^\\dagger$" if role == "retenu" else fr(v)
        ic = r"\todo{[ ; ]}" if role in ("retenu", "base") else "---"
        test = r"\todo{à compléter}" if role in ("retenu", "base") else "---"
        lines.append(f"{phase[-1]} & {tex(name)} & {cell} & {ic} & {test} \\\\")
        if role == "retenu" and phase in llm_dev:
            lines.append(f"{phase[-1]} & {tex(llm_dev[phase])} & \\todo{{à compléter}} & \\todo{{[ ; ]}} & --- \\\\")
    lines += [r"\bottomrule", r"\end{tabular}", ""]
    write_tex("tab-scores-dev", "\n".join(lines))

    p3 = {k: v for k, v in base[("phase3", "modèle")].items()}
    write_tex("tab-phase3-detail", "\n".join([
        r"\begin{tabular}{@{}l r r r r@{}}", r"\toprule",
        r"Méthode (phase 3, dev) & Précision & Rappel & F1 de span & F1 exact \\", r"\midrule",
        f"Programme de départ & {fr(float(base['phase3', 'baseline officielle']['span_precision']))} & "
        f"{fr(float(base['phase3', 'baseline officielle']['span_recall']))} & "
        f"{fr(float(base['phase3', 'baseline officielle']['span_f1']))} & "
        f"{fr(float(base['phase3', 'baseline officielle']['span_exact_f1']))} \\\\",
        f"Candidats + classement (retenu) & {fr(float(p3['span_precision']))} & {fr(float(p3['span_recall']))} & "
        rf"{fr(float(p3['span_f1']))}$^\dagger$ & {fr(float(p3['span_exact_f1']))} \\",
        *[f"{tex(n)} & {fr(variants['phase3', n]['span_precision'])} & {fr(variants['phase3', n]['span_recall'])} & "
          f"{fr(variants['phase3', n]['span_f1'])} & {fr(variants['phase3', n]['span_exact_f1'])} \\\\"
          for n in ("seuil 0,8, 2 spans max", "seuil 0,7, 1 span max")],
        r"\midrule",
        rf"\multicolumn{{5}}{{@{{}}l}}{{Rappel des candidats (borne haute du rappel) : "
        rf"{fr(variants['phase3', 'rappel des candidats'], 3)}}} \\",
        r"\bottomrule", r"\end{tabular}", ""]))


# ------------------------------------------------------------------------------------------- erreurs

def confusion_section():
    """Figure 09 : matrices de confusion dev (phases 1 et 2), programme de départ contre méthode retenue."""
    s = Svg(880, 280, "Matrices de confusion sur le dev. Le programme de départ de la phase 1 prédit toujours "
                      "CAUSES ; la méthode retenue ne fait qu'une erreur.")
    panels = []
    for key in ("phase1", "phase2"):
        task = TASKS[key]
        gold = {r["id"]: label(task, r) for r in rows_for(task, "dev")}
        for who, f in (("programme de départ", "baseline"), ("méthode retenue", "modele")):
            p = preds(REPORTS / f"{key}_{f}_predictions.csv")
            m = Counter((gold[i], p[i]) for i in gold)
            panels.append((key, who, task.labels, m, len(gold)))
    cell = 58
    for i, (key, who, labs, m, n) in enumerate(panels):
        x = 30 + i * 215
        y = 40
        s.text(x, y - 14, f"Phase {key[-1]} · {who}", 13, INK, weight="bold")
        short = {"CAUSES": "CAUSES", "IS_CAUSED_BY": "IS_CAUSED", "LEGITIMATE": "LEGIT.", "NA": "NA"}
        top = max(m.values())
        gx = x + 78
        for c, pl in enumerate(labs):
            s.text(gx + c * cell + cell / 2, y + 12, short[pl], 11, MUTED, "middle")
        s.text(gx + cell, y + 2 * cell + 50, "prédit →", 11, MUTED, "middle")
        for r, gl in enumerate(labs):
            s.text(gx - 8, y + 22 + r * cell + cell / 2 + 4, short[gl], 11, MUTED, "end")
            for c, pl in enumerate(labs):
                k = m.get((gl, pl), 0)
                t = k / top if top else 0
                fill = BLUE if r == c else ORANGE
                op = 0.12 + 0.88 * t if k else 0
                s.parts.append(f'<rect x="{gx + c * cell + 1}" y="{y + 22 + r * cell + 1}" width="{cell - 2}" '
                               f'height="{cell - 2}" rx="3" fill="{fill}" fill-opacity="{op:.2f}" stroke="{RULE}"/>')
                s.text(gx + c * cell + cell / 2, y + 22 + r * cell + cell / 2 + 5, str(k), 15,
                       "#fff" if t > 0.55 else INK, "middle", "bold")
        s.parts.append(f'<text x="{x + 10}" y="{y + 22 + cell}" font-size="11" fill="{MUTED}" text-anchor="middle" '
                       f'transform="rotate(-90 {x + 10} {y + 22 + cell})">← réel</text>')
    s.text(30, 262, "Bleu : bonnes réponses (diagonale). Orange : erreurs. Intensité proportionnelle à l'effectif "
                    "de la case.", 12, MUTED)
    s.save("09-confusion-dev")


def phase3_errors(stats):
    """Figure 10 : typologie des erreurs de spans et effet des textes partagés, sur le dev."""
    task = TASKS["phase3"]
    dev = rows_for(task, "dev")
    pred = spans_of(REPORTS / "phase3_modele_predictions.csv")
    by_text = Counter(r["text"] for r in dev)

    def kind(span, others):
        best = max((phase3.iou(span, o) for o in others), default=0)
        return "juste" if best >= 0.5 else "bornes" if best > 0 else "hors"

    pk = Counter(kind(p, r["spans"]) for r in dev for p in pred.get(r["id"], []))
    gk = Counter(kind(g, pred.get(r["id"], [])) for r in dev for g in r["spans"])
    shared = {True: [0, 0], False: [0, 0]}
    for r in dev:
        k = shared[by_text[r["text"]] > 1]
        k[0] += sum(any(phase3.iou(g, p) >= 0.5 for p in pred.get(r["id"], [])) for g in r["spans"])
        k[1] += len(r["spans"])

    s = Svg(880, 330, "Phase 3 sur le dev : nature des spans prédits et des spans annotés, et rappel selon que le "
                      "texte est propre à une ligne ou partagé par plusieurs.")
    s.text(20, 28, "A · Que deviennent les spans ? (IoU = recouvrement intersection / union)", 14, INK, weight="bold")
    cats = [("juste", "IoU ≥ 0,5", BLUE), ("bornes", "chevauche, IoU < 0,5", AQUA), ("hors", "aucun chevauchement", ORANGE)]
    W0, bw = 200, 560
    for i, (name, counts, tot) in enumerate((("spans prédits", pk, sum(pk.values())),
                                             ("spans annotés", gk, sum(gk.values())))):
        y = 50 + i * 40
        s.text(W0 - 12, y + 17, f"{name} ({tot})", 12, MUTED, "end")
        x = W0
        for c, _, col in cats:
            k = counts.get(c, 0)
            w = bw * k / tot
            if k:
                s.rect(x, y + 4, w - 2, 20, col, rx=2)
                s.text(x + w / 2 - 1, y + 18, f"{k}", 11, "#fff", "middle", "bold")
            x += w
    s.legend(W0, 142, [(f"{lab}", col) for _, lab, col in cats])

    s.text(20, 190, "B · Rappel selon que le texte est partagé par plusieurs lignes", 14, INK, weight="bold")
    n_sh = sum(v for v in by_text.values() if v > 1)
    for i, (flag, name) in enumerate(((False, f"texte propre à une ligne ({len(dev) - n_sh} lignes)"),
                                      (True, f"texte partagé ({n_sh} lignes, {sum(v > 1 for v in by_text.values())} textes)"))):
        y = 206 + i * 34
        got, tot = shared[flag]
        v = got / tot
        s.text(W0 + 120, y + 16, name, 12, MUTED, "end")
        s.rect(W0 + 132, y + 3, v * 400, 18, BLUE if not flag else ORANGE, rx=3)
        s.text(W0 + 132 + v * 400 + 8, y + 16, f"{fr(v, 2)} ({got}/{tot} spans retrouvés)", 12, INK)
    s.text(20, 300, "Un même texte reçoit toujours les mêmes spans prédits, alors que chaque ligne qui le partage a "
                    "ses propres spans annotés.", 12, MUTED)
    s.save("10-erreurs-phase3")
    return pk, gk, shared


def error_examples():
    """Un seul tableau d'exemples d'erreurs commentés, deux par phase (extraits du dev)."""
    rows = {r["id"]: r for r in load()}
    p1b = preds(REPORTS / "phase1_baseline_predictions.csv")
    p1 = preds(REPORTS / "phase1_modele_predictions.csv")
    p2 = preds(REPORTS / "phase2_modele_predictions.csv")
    p3 = spans_of(REPORTS / "phase3_modele_predictions.csv")

    def lab(s):
        return s.replace("_", r"\_\allowbreak{}")

    out = [rf"\begin{{tabular}}{{@{{}}{R('p{1cm} p{8cm} p{6cm}')}@{{}}}}", r"\toprule",
           r"Ligne & Extrait du passage, ou spans annotés et prédits & Explication \\"]

    def group(title, items):
        out.extend([r"\midrule", rf"\multicolumn{{3}}{{@{{}}l}}{{\textbf{{{title}}}}} \\", r"\addlinespace[2pt]"])
        for i, it in enumerate(items):
            if i:
                out.append(r"\addlinespace[4pt]")
            out.append(" & ".join(it) + r" \\")

    items = []
    for rid, note in (
        ("R0019", "Seule erreur de la méthode retenue. La causalité est implicite (« En effet » relie deux phrases), "
                  "et le texte ne parle jamais de « gestion des risques », l'étiquette de E1."),
        ("R0126", "La cause vient après l'effet, introduite par « parce que » (de même « car » dans R0156). "
                  "Le TF-IDF ignore le sens du connecteur, le modèle d'inférence textuelle en tient compte."),
    ):
        r = rows[rid]
        ev = tex(r["e1"].replace("_", " ").lower()) + r" $\to$ " + tex(r["e2"].replace("_", " ").lower())
        verdict = f"Réel {lab(r['rel'])}, départ {lab(p1b.get(rid, ''))}, retenu {lab(p1.get(rid, ''))}. "
        items.append([rid, tex(cut(r["span"], 200)) + rf" \emph{{({ev})}}", verdict + note])
    group("Phase 1", items)

    items = []
    for rid, note in (
        ("R0019", "Trois lignes du même document (R0019 à R0021), manquées ensemble : le plaidoyer contre le fisc "
                  "passe par des termes techniques (« profit réel », « prime d'assurance »), et le contexte commun "
                  "répète l'erreur."),
        ("R0156", "Le passage justifie des difficultés sur un ton défensif, mais les annotateurs l'ont jugé descriptif."),
    ):
        r = rows[rid]
        verdict = f"Réel {lab(r['stance'])}, prédit {lab(p2.get(rid, ''))}. "
        items.append([rid, tex(cut(r["span"], 200)), verdict + note])
    group("Phase 2", items)

    items = []
    for rid, note in (
        ("R0036", "R0036 à R0039 ont le même texte et annotent chacune un acteur différent ; le modèle donne les "
                  "mêmes spans aux quatre lignes."),
        ("R0134", "Le modèle propose « légitimement » et ses extensions, l'annotation couvre toute la proposition : "
                  "l'IoU reste sous 0,5."),
    ):
        r = rows[rid]
        g = " | ".join(r["text"][a:b] for a, b in r["spans"])
        p = " | ".join(r["text"][a:b] for a, b in p3.get(rid, []))
        items.append([rid, r"\emph{Annoté :} " + tex(cut(g, 120)) + r" \newline \emph{Prédit :} " + tex(cut(p, 150)),
                      note])
    group("Phase 3", items)
    write_tex("tab-erreurs", "\n".join(out + [r"\bottomrule", r"\end{tabular}", ""]))


def ocr_example():
    """Un passage brut du train qui montre les accidents d'OCR (pour la partie Données)."""
    for r in load():
        if r["id"] == "R0156":
            write_tex("ex-ocr", "\n".join([
                r"\begin{quote}\small",
                tex(r["span"]) + r" \textbf{L'année 1917 est semblable comme activité -Pt résultat à 1916}",
                r"\end{quote}", ""]))


# ------------------------------------------------------------------------------------------- conversion

def to_pdf():
    if not shutil.which("rsvg-convert"):
        print("rsvg-convert absent : figures laissées en SVG")
        return
    for src in [*sorted((ROOT / "docs" / "figures").glob("*.svg")), *sorted(FIG.glob("*.svg"))]:
        subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(FIG / (src.stem + ".pdf")), str(src)], check=True)


def main():
    stats = data_section()
    variants = dev_variants()
    scores_section(variants)
    confusion_section()
    pk, gk, shared = phase3_errors(stats)
    error_examples()
    ocr_example()
    to_pdf()
    print("variantes dev :", {k: (round(v, 3) if isinstance(v, float) else {m: round(x, 3) for m, x in v.items()})
                              for k, v in variants.items()})
    print("phase 3 prédits", dict(pk), "annotés", dict(gk), "rappel propre/partagé", shared)
    print(f"écrit dans {FIG} et {TAB}")


if __name__ == "__main__":
    main()
