"""Expériences de révision de l'article : ce que la relecture demandait de mesurer.

    cd ledger-detectives
    .venv/bin/python docs/article/experiences_revision.py rapide     # sklearn + phase 3 (quelques minutes)
    .venv/bin/python docs/article/experiences_revision.py mdeberta   # mDeBERTa en CV groupée, 3 graines (GPU/MPS conseillé)
    .venv/bin/python docs/article/experiences_revision.py llm        # Qwen2.5 7B via Ollama : taux de recours au plus proche voisin
    .venv/bin/python docs/article/experiences_revision.py bilan      # intervalles de confiance et tests appariés -> resultats/bilan.json

Toutes les prédictions hors pli sont gardées dans docs/article/resultats/ (une entrée par système : ids, vérité,
prédiction, groupe de document), pour que les intervalles et les tests se recalculent sans relancer les modèles.

Mesures ajoutées :
  - phase 1 : programme de départ, classe majoritaire et plus proche voisin seul en CV groupée ; mDeBERTa en CV
    groupée sur 3 graines ; part des lignes tranchées par le plus proche voisin dans la piste LLM ;
  - phase 3 : références triviales (bloc central, première phrase, première proposition) et, en analyse, ce
    qu'apporteraient les événements E1/E2 de la phase 1 (absents des entrées officielles de la phase 3) ;
  - partout : intervalles de confiance à 95 % par bootstrap sur les documents, tests appariés.
"""
from __future__ import annotations

import json
import random
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
from scipy.stats import binomtest  # noqa: E402
from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics.pairwise import cosine_similarity  # noqa: E402
from sklearn.model_selection import GroupKFold  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import FunctionTransformer  # noqa: E402

from src import phase2, phase3  # noqa: E402
from src.data import TASKS, rows_for  # noqa: E402
from src.evaluate import Baseline  # noqa: E402
from src.phase1 import norm  # noqa: E402

OUT = Path(__file__).resolve().parent / "resultats"
N_BOOT = 2000


# ----------------------------------------------------------------- plis groupés et métriques officielles
# (repris de src/cv.py, retiré du dépôt avec les bancs d'essai : mêmes groupes, mêmes formules)

def groups(rows: list[dict]) -> list[int]:
    parent: dict[str, str] = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    keys = []
    for r in rows:
        own = f"id:{r['id']}"
        for b in (r.get("pre", ""), r.get("post", ""), r.get("text", "")):
            if b and len(b) > 40:
                ra, rb = find(own), find(f"bloc:{b}")
                if ra != rb:
                    parent[ra] = rb
        keys.append(own)
    roots: dict[str, int] = {}
    return [roots.setdefault(find(k), len(roots)) for k in keys]


def folds(rows, n_splits=5):
    g = groups(rows)
    return GroupKFold(n_splits=min(n_splits, len(set(g)))).split(rows, groups=g)


def macro_f1(truth, pred) -> float:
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


def span_counts(gold, got, seuil=0.5) -> tuple[int, int, int]:
    """(vrais positifs, spans prédits, spans annotés) d'une ligne, comme le scorer officiel."""
    g_set, p_set = {tuple(g) for g in gold}, {tuple(p) for p in got}
    paires = sorted(((_iou(p, g), p, g) for p in p_set for g in g_set), reverse=True)
    used_p, used_g, tp = set(), set(), 0
    for s, p, g in paires:
        if s >= seuil and p not in used_p and g not in used_g:
            used_p.add(p)
            used_g.add(g)
            tp += 1
    return tp, len(p_set), len(g_set)


def span_f1(truth, pred) -> tuple[float, float, float]:
    tp = n_p = n_t = 0
    for g, p in zip(truth, pred):
        a, b, c = span_counts(g, p)
        tp, n_p, n_t = tp + a, n_p + b, n_t + c
    pr = tp / n_p if n_p else 0.0
    rc = tp / n_t if n_t else 0.0
    return (2 * pr * rc / (pr + rc) if pr + rc else 0.0), pr, rc


# ----------------------------------------------------------------- stockage des prédictions

def save(name: str, rows, truth, pred, extra: dict | None = None) -> None:
    (OUT / "predictions").mkdir(parents=True, exist_ok=True)
    (OUT / "predictions" / f"{name}.json").write_text(json.dumps(
        {"ids": [r["id"] for r in rows], "groups": groups(rows), "truth": truth, "pred": pred, **(extra or {})},
        ensure_ascii=False))


def load_all() -> dict:
    data = {}
    old = OUT / "predictions.json"  # ancien format, un seul fichier
    if old.exists():
        data.update(json.loads(old.read_text()))
    for f in sorted((OUT / "predictions").glob("*.json")):
        data[f.stem] = json.loads(f.read_text())
    return data


def oof(make, rows, y=None, spans=False):
    """Prédictions hors pli, plis groupés par document."""
    pred = [None] * len(rows)
    for tr, te in folds(rows):
        tr_rows = [rows[i] for i in tr]
        model = make().fit(tr_rows) if spans else make().fit(tr_rows, [y[i] for i in tr])
        for i, p in zip(te, model.predict([rows[i] for i in te])):
            pred[i] = [list(x) for x in p] if spans else p
    return pred


def report(name, truth, pred, spans=False):
    if spans:
        f, p, r = span_f1(truth, pred)
        print(f"  {name:42} F1 {f:.3f}  P {p:.3f}  R {r:.3f}", flush=True)
    else:
        bad = sum(t != p for t, p in zip(truth, pred))
        print(f"  {name:42} macro-F1 {macro_f1(truth, pred):.3f}  erreurs {bad}/{len(truth)}", flush=True)


# ----------------------------------------------------------------- phase 1 : références simples

class Majority:
    def fit(self, rows, y):
        self.lab_ = max(set(y), key=list(y).count)
        return self

    def predict(self, rows):
        return [self.lab_] * len(rows)


class NearestNeighbour:
    """La règle de secours de la piste LLM (src/llm.py, _fallback), seule : étiquette du voisin TF-IDF le plus proche."""

    def __init__(self, context=False):
        self.context = context

    def _text(self, r):
        from src.llm import _user
        return _user(r, context=self.context)

    def fit(self, rows, y):
        self.y_ = list(y)
        self.vec_ = TfidfVectorizer(sublinear_tf=True, preprocessor=norm).fit([self._text(r) for r in rows])
        self.X_ = self.vec_.transform([self._text(r) for r in rows])
        return self

    def predict(self, rows):
        sims = cosine_similarity(self.vec_.transform([self._text(r) for r in rows]), self.X_)
        return [self.y_[int(np.argmax(s))] for s in sims]


def phase1_rapide():
    task = TASKS["phase1"]
    rows = rows_for(task, "train") + rows_for(task, "dev")
    y = [r["rel"] for r in rows]
    print(f"Phase 1 — CV 5 plis groupés, {len(rows)} lignes, {len(set(groups(rows)))} documents")
    for name, make in [("p1_cv_majoritaire", Majority), ("p1_cv_depart", lambda: Baseline(task)),
                       ("p1_cv_ppv", NearestNeighbour), ("p1_cv_ppv_contexte", lambda: NearestNeighbour(True))]:
        pred = oof(make, rows, y)
        report(name, y, pred)
        save(name, rows, y, pred)


# ----------------------------------------------------------------- phase 1 : mDeBERTa

def phase1_mdeberta(seeds=(0, 1, 2)):
    from src.phase1 import FinetunedDirection
    task = TASKS["phase1"]
    train, dev = rows_for(task, "train"), rows_for(task, "dev")
    rows = train + dev
    y = [r["rel"] for r in rows]
    for seed in seeds:
        t0 = time.monotonic()
        pred = oof(lambda: FinetunedDirection(seed=seed), rows, y)
        report(f"p1_cv_mdeberta_g{seed}", y, pred)
        save(f"p1_cv_mdeberta_g{seed}", rows, y, pred)
        dpred = FinetunedDirection(seed=seed).fit(train, [r["rel"] for r in train]).predict(dev)
        report(f"p1_dev_mdeberta_g{seed}", [r["rel"] for r in dev], dpred)
        save(f"p1_dev_mdeberta_g{seed}", dev, [r["rel"] for r in dev], dpred)
        print(f"    ({time.monotonic() - t0:.0f} s)", flush=True)


# ----------------------------------------------------------------- phase 1 : LLM, recours au plus proche voisin

def phase1_llm(model="qwen2.5:7b-instruct"):
    from src.llm import LLMDirection

    class Instrumented(LLMDirection):
        def predict(self, rows):
            out = []
            for r in rows:
                v = self._vote(r)
                out.append((v or self._fallback(r), v is None))
            return out

    task = TASKS["phase1"]
    rows = rows_for(task, "train") + rows_for(task, "dev")
    y = [r["rel"] for r in rows]
    variantes = {"base": dict(symetrie=False, indice=False), "sym": dict(symetrie=True, indice=False)}
    for v, params in variantes.items():
        t0 = time.monotonic()
        res = oof(lambda: Instrumented(model=model, **params), rows, y)
        pred, secours = [p for p, _ in res], [s for _, s in res]
        name = f"p1_cv_llm7b_{v}"
        report(name, y, pred)
        n = sum(secours)
        ok = sum(s and p == t for p, s, t in zip(pred, secours, y))
        print(f"    recours au plus proche voisin : {n}/{len(rows)} lignes, dont {ok} justes "
              f"({time.monotonic() - t0:.0f} s)", flush=True)
        save(name, rows, y, pred, {"secours": secours})


# ----------------------------------------------------------------- phase 2

def phase2_rapide():
    task = TASKS["phase2"]
    rows = rows_for(task, "train") + rows_for(task, "dev")
    y = [r["stance"] for r in rows]
    passage = FunctionTransformer(lambda rs: [r["span"] for r in rs])
    contexte = FunctionTransformer(phase2._context)
    lr = lambda C=1.0: LogisticRegression(C=C, max_iter=5000, class_weight="balanced")  # noqa: E731
    variantes = {
        "p2_cv_depart": lambda: Baseline(task),
        "p2_cv_mots_passage": lambda: make_pipeline(passage, TfidfVectorizer(sublinear_tf=True), lr()),
        "p2_cv_mots_contexte": lambda: phase2.build_model(),
        "p2_cv_mots_contexte_C03": lambda: phase2.build_model(C=0.3),
        "p2_cv_car_contexte": lambda: make_pipeline(
            contexte, TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True), lr()),
    }
    print(f"Phase 2 — CV 5 plis groupés, {len(rows)} lignes, {len(set(groups(rows)))} documents")
    for name, make in variantes.items():
        pred = oof(make, rows, y)
        report(name, y, pred)
        save(name, rows, y, pred)


# ----------------------------------------------------------------- phase 3

def _central(text):
    bl = phase3._blocks(text)
    return bl[1] if len(bl) == 3 else (0, len(text))


class Trivial:
    """Références sans apprentissage : un seul span, tiré du bloc central."""

    def __init__(self, mode):
        self.mode = mode

    def fit(self, rows):
        return self

    def _one(self, text):
        a, b = _central(text)
        if self.mode == "bloc":
            return [phase3._trim(text, a, b)]
        doc = phase3._parse(text)
        if self.mode == "phrase":
            for s in doc.sents:
                if s.end_char > a and s.start_char < b:
                    return [phase3._trim(text, max(a, s.start_char), min(b, s.end_char))]
        if self.mode == "proposition":
            m = re.search(r"[,;:.]", text[a:b])
            return [phase3._trim(text, a, a + m.start() if m else b)]
        return []

    def predict(self, rows):
        return [self._one(r["text"]) for r in rows]


def _mots(s: str) -> set[str]:
    """Mots pleins, réduits à 5 lettres sans accents : « intérieurs » et INTERIEURS donnent « inter »."""
    return {w[:5] for w in re.findall(r"[a-z]+", norm(s.replace("_", " "))) if len(w) >= 3}


class WithEvents(phase3.ActorSpanTagger):
    """Analyse : le classifieur de candidats reçoit en plus le recouvrement lexical entre le candidat et les
    étiquettes d'événements E1/E2 de la phase 1 (même row_id), quand la ligne en a."""

    def _rows_table(self, r):
        spans, feats, words = self._table(r["text"])
        evs = [_mots(e) for e in (r["e1"], r["e2"]) if e]
        for (a, b), f in zip(spans, feats):
            c = _mots(r["text"][a:b])
            best_rec = best_prec = 0.0
            for e in evs:
                inter = len(c & e)
                if e:
                    best_rec = max(best_rec, inter / len(e))
                if c:
                    best_prec = max(best_prec, inter / len(c))
            f.update({"a_evenements": float(bool(evs)), "ev_rappel": best_rec, "ev_precision": best_prec,
                      "ev_f": 2 * best_rec * best_prec / (best_rec + best_prec) if best_rec + best_prec else 0.0})
        return spans, feats, words

    def fit(self, rows):
        feats, words, y = [], [], []
        for r in rows:
            spans, f, w = self._rows_table(r)
            feats += f
            words += w
            y += [int(any(phase3.iou(s, g) >= 0.5 for g in r["spans"])) for s in spans]
        self.clf_ = LogisticRegression(C=self.C, max_iter=5000, class_weight="balanced").fit(
            self._matrix(feats, words, fit=True), y)
        return self

    def predict(self, rows):
        out = []
        for r in rows:
            cand, f, w = self._rows_table(r)
            p = self.clf_.predict_proba(self._matrix(f, w))[:, 1] if cand else []
            kept = []
            for i in np.argsort(-np.asarray(p)):
                if p[i] < self.threshold or len(kept) >= self.max_spans:
                    break
                if all(phase3.iou(cand[i], k) < 0.5 for k in kept):
                    kept.append(cand[i])
            out.append(sorted(kept))
        return out


def phase3_rapide():
    task = TASKS["phase3"]
    train, dev = rows_for(task, "train"), rows_for(task, "dev")
    rows = train + dev
    truth = [r["spans"] for r in rows]
    a_ev = [bool(r["e1"]) for r in rows]
    print(f"Phase 3 — CV 5 plis groupés, {len(rows)} textes, {len(set(groups(rows)))} documents, "
          f"{sum(a_ev)} avec E1/E2 de la phase 1")
    variantes = {
        "p3_cv_depart": lambda: Baseline(task),
        "p3_cv_bloc": lambda: Trivial("bloc"),
        "p3_cv_phrase": lambda: Trivial("phrase"),
        "p3_cv_proposition": lambda: Trivial("proposition"),
        "p3_cv_retenu": lambda: phase3.ActorSpanTagger(),
        "p3_cv_m2": lambda: phase3.ActorSpanTagger(max_spans=2),
        "p3_cv_s08_m2": lambda: phase3.ActorSpanTagger(threshold=0.8, max_spans=2),
        "p3_cv_s09_m2": lambda: phase3.ActorSpanTagger(threshold=0.9, max_spans=2),
        "p3_cv_m1": lambda: phase3.ActorSpanTagger(max_spans=1),
        "p3_cv_evenements": lambda: WithEvents(),
        "p3_cv_evenements_s08_m2": lambda: WithEvents(threshold=0.8, max_spans=2),
    }
    for name, make in variantes.items():
        pred = oof(make, rows, spans=True)
        report(name, truth, pred, spans=True)
        sub = [i for i, x in enumerate(a_ev) if x]
        f, p, r = span_f1([truth[i] for i in sub], [pred[i] for i in sub])
        f0, p0, r0 = span_f1([truth[i] for i in range(len(rows)) if not a_ev[i]],
                             [pred[i] for i in range(len(rows)) if not a_ev[i]])
        print(f"      lignes avec E1/E2 : F1 {f:.3f} (R {r:.3f}) ; sans : F1 {f0:.3f} (R {r0:.3f})")
        save(name, rows, truth, pred, {"a_evenements": a_ev})
    # sur le dev officiel (appris sur le train)
    dtruth = [r["spans"] for r in dev]
    for name, make in [("p3_dev_bloc", lambda: Trivial("bloc")), ("p3_dev_phrase", lambda: Trivial("phrase")),
                       ("p3_dev_proposition", lambda: Trivial("proposition")),
                       ("p3_dev_evenements", lambda: WithEvents())]:
        pred = [[list(x) for x in p] for p in make().fit(train).predict(dev)]
        report(name, dtruth, pred, spans=True)
        save(name, dev, dtruth, pred)


def dev_reports():
    """Les prédictions dev des systèmes de l'article (reports/dev/), pour leurs intervalles."""
    import csv
    for key, col in (("phase1", "rel_type"), ("phase2", "stance")):
        task = TASKS[key]
        dev = rows_for(task, "dev")
        truth = [r["rel"] if key == "phase1" else r["stance"] for r in dev]
        for who in ("baseline", "modele"):
            with open(ROOT / "reports" / "dev" / f"{key}_{who}_predictions.csv", encoding="utf-8") as f:
                p = {x["row_id"]: x[col] for x in csv.DictReader(f)}
            save(f"p{key[-1]}_dev_{who}", dev, truth, [p[r["id"]] for r in dev])
    dev = rows_for(TASKS["phase3"], "dev")
    for who in ("baseline", "modele"):
        p: dict[str, list] = {r["id"]: [] for r in dev}
        with open(ROOT / "reports" / "dev" / f"phase3_{who}_predictions.csv", encoding="utf-8") as f:
            for x in csv.DictReader(f):
                p[x["row_id"]].append([int(x["start"]), int(x["end"])])
        save(f"p3_dev_{who}", dev, [r["spans"] for r in dev], [p[r["id"]] for r in dev])


# ----------------------------------------------------------------- bilan : intervalles et tests

def _metric(e, idx):
    t, p = [e["truth"][i] for i in idx], [e["pred"][i] for i in idx]
    return span_f1(t, p)[0] if isinstance(e["truth"][0], list) else macro_f1(t, p)


def _boot_idx(g, rng):
    by: dict[int, list[int]] = {}
    for i, x in enumerate(g):
        by.setdefault(x, []).append(i)
    keys = list(by)
    return [i for k in rng.choices(keys, k=len(keys)) for i in by[k]]


def ci(e, n=N_BOOT, seed=0):
    """Intervalle à 95 % par bootstrap sur les documents (les lignes d'un même document restent ensemble)."""
    rng = random.Random(seed)
    vals = []
    for _ in range(n):
        idx = _boot_idx(e["groups"], rng)
        if len({json.dumps(e["truth"][i]) for i in idx}) > 1 or isinstance(e["truth"][0], list):
            vals.append(_metric(e, idx))
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def paired(a, b, n=N_BOOT, seed=0):
    """Écart a - b, intervalle à 95 % par bootstrap apparié sur les documents, et p bilatéral."""
    assert a["ids"] == b["ids"]
    rng = random.Random(seed)
    d = []
    for _ in range(n):
        idx = _boot_idx(a["groups"], rng)
        d.append(_metric(a, idx) - _metric(b, idx))
    d = np.array(d)
    p = min(1.0, 2 * min((d <= 0).mean(), (d >= 0).mean()))
    return float(_metric(a, range(len(a["ids"]))) - _metric(b, range(len(b["ids"])))), \
        float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)), float(p)


def mcnemar(a, b):
    ja = [t == p for t, p in zip(a["truth"], a["pred"])]
    jb = [t == p for t, p in zip(b["truth"], b["pred"])]
    n01 = sum(x and not y for x, y in zip(ja, jb))
    n10 = sum(y and not x for x, y in zip(ja, jb))
    return n01, n10, (binomtest(n01, n01 + n10).pvalue if n01 + n10 else 1.0)


def mcnemar_worst(err_a, err_b, n):
    """Le p de McNemar le plus défavorable compatible avec deux décomptes d'erreurs sur les mêmes n lignes,
    quand les prédictions ligne à ligne ne sont plus disponibles."""
    best = 0.0
    lo, hi = sorted((err_a, err_b))
    for c in range(0, min(lo, n - hi) + 1):  # c lignes que seul le meilleur rate
        b = hi - lo + c
        best = max(best, binomtest(c, b + c).pvalue)
    return best


def bilan():
    data = load_all()
    res: dict = {"ic": {}, "apparies": {}, "mcnemar": {}, "mcnemar_pire_cas": {}}
    for name, e in sorted(data.items()):
        val = _metric(e, range(len(e["ids"])))
        lo, hi = ci(e)
        res["ic"][name] = [round(val, 3), round(lo, 3), round(hi, 3)]
        print(f"{name:32} {val:.3f}  [{lo:.3f} ; {hi:.3f}]")
    comps = [("p1_cv_mdeberta_g0", "p1_cv_depart"), ("p1_cv_mdeberta_g0", "p1_cv_ppv"),
             ("p1_cv_llm7b_sym", "p1_cv_llm7b_base"), ("p1_cv_llm7b_sym", "p1_cv_ppv"),
             ("p1_cv_mdeberta_g0", "p1_cv_llm7b_sym"), ("p1_dev_modele", "p1_dev_baseline"),
             ("p2_cv_mots_contexte", "p2_cv_mots_passage"), ("p2_cv_car_contexte", "p2_cv_mots_contexte"),
             ("p2_cv_mots_contexte", "p2_cv_depart"), ("p2_dev_modele", "p2_dev_baseline"),
             ("p3_cv_retenu", "p3_cv_bloc"), ("p3_cv_retenu", "p3_cv_proposition"), ("p3_cv_retenu", "p3_cv_phrase"),
             ("p3_cv_s08_m2", "p3_cv_retenu"), ("p3_cv_evenements", "p3_cv_retenu")]
    print()
    for a, b in comps:
        if a in data and b in data:
            d, lo, hi, p = paired(data[a], data[b])
            res["apparies"][f"{a} - {b}"] = [round(d, 3), round(lo, 3), round(hi, 3), round(p, 4)]
            line = f"{a} - {b}: {d:+.3f} [{lo:+.3f} ; {hi:+.3f}] p={p:.3f}"
            if not isinstance(data[a]["truth"][0], list):
                n01, n10, pm = mcnemar(data[a], data[b])
                res["mcnemar"][f"{a} - {b}"] = [n01, n10, round(pm, 4)]
                line += f"   McNemar {n01}/{n10} p={pm:.4f}"
            print(line)
    # Tableau 3 de l'article (LLM, 73 lignes) : prédictions ligne à ligne non conservées.
    for a, b, ea, eb in [("sym 7B", "consigne initiale 7B", 21, 44), ("sym+ctx 14B", "consigne initiale 7B", 8, 44),
                         ("sym+ctx 14B", "sym 7B", 8, 21)]:
        p = mcnemar_worst(ea, eb, 73)
        res["mcnemar_pire_cas"][f"{a} - {b}"] = round(p, 4)
        print(f"McNemar pire cas {a} ({ea}) vs {b} ({eb}) : p <= {p:.4f}")
    (OUT / "bilan.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "rapide"
    if cmd == "rapide":
        dev_reports()
        phase1_rapide()
        phase2_rapide()
        phase3_rapide()
    elif cmd == "mdeberta":
        phase1_mdeberta()
    elif cmd == "phase3":
        phase3_rapide()
    elif cmd == "llm":
        phase1_llm(*sys.argv[2:3])
    elif cmd == "bilan":
        bilan()
