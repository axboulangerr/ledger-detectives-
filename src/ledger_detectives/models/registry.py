"""Familles de modèles, entraînement, évaluation et registre (un modèle actif par phase).

Évaluation : sur le jeu dev quand il existe (CSV locaux), sinon en validation croisée à 5 plis sur
l'entraînement public. Dans les deux cas le score vient du programme de score officiel.
"""
from __future__ import annotations

import json
import re
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import joblib
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import KFold, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC

from ..data.dataset import TASKS, Task, in_task, label_of
from ..evaluation.scoring import official_score
from ..paths import MODELS

MODELS_DIR = MODELS
CV_FOLDS = 5

# ---------------------------------------------------------------- familles

PARAM_SPECS = {
    "ngram_max": {"type": "int", "min": 1, "max": 3, "default": 2, "label": "n-grammes (max)"},
    "C": {"type": "float", "min": 0.01, "max": 100.0, "default": 1.0, "label": "Régularisation C"},
    "context": {"type": "bool", "default": False, "label": "Inclure le contexte avant/après"},
    "balanced": {"type": "bool", "default": True, "label": "Pondérer les classes"},
    "with_capitalized": {"type": "bool", "default": True, "label": "Ajouter les mots capitalisés"},
    "min_length": {"type": "int", "min": 2, "max": 20, "default": 4, "label": "Longueur minimale d'un acteur"},
}

KINDS = {
    "tfidf_logreg": {"tasks": ("phase1", "phase2"), "title": "TF-IDF + régression logistique",
                     "params": ("ngram_max", "C", "context", "balanced"),
                     "note": "La baseline officielle du kit de démarrage."},
    "tfidf_svm": {"tasks": ("phase1", "phase2"), "title": "TF-IDF + SVM linéaire",
                  "params": ("ngram_max", "C", "context", "balanced"), "note": "Marge maximale, sans probabilités."},
    "majority": {"tasks": ("phase1", "phase2"), "title": "Classe majoritaire",
                 "params": (), "note": "Plancher de référence : prédit toujours la classe la plus fréquente."},
    "capitalized": {"tasks": ("phase3",), "title": "Mots capitalisés",
                    "params": (), "note": "La baseline officielle : chaque suite de mots à majuscule initiale."},
    "gazetteer": {"tasks": ("phase3",), "title": "Lexique d'acteurs",
                  "params": ("min_length", "with_capitalized"),
                  "note": "Retrouve les acteurs vus à l'entraînement, éventuellement unis aux mots capitalisés."},
}

CAPITALIZED = re.compile(r"\b[A-ZÉÈ][\w'’-]+(?:\s+(?:de|du|des|la|le|d')?\s*[A-ZÉÈ][\w'’-]+)*")


def kinds_for(task_key: str) -> list[dict]:
    out = []
    for key, k in KINDS.items():
        if task_key in k["tasks"]:
            out.append({"kind": key, "title": k["title"], "note": k["note"],
                        "params": [{"name": p, **PARAM_SPECS[p]} for p in k["params"]]})
    return out


def clean_params(kind: str, raw: dict | None) -> dict:
    raw = raw or {}
    params = {}
    for name in KINDS[kind]["params"]:
        spec = PARAM_SPECS[name]
        value = raw.get(name, spec["default"])
        if spec["type"] == "bool":
            value = bool(value)
        else:
            cast = int if spec["type"] == "int" else float
            try:
                value = cast(value)
            except (TypeError, ValueError):
                raise ValueError(f"{spec['label']} : nombre attendu")
            if not spec["min"] <= value <= spec["max"]:
                raise ValueError(f"{spec['label']} : entre {spec['min']} et {spec['max']}")
        params[name] = value
    unknown = set(raw) - set(KINDS[kind]["params"])
    if unknown:
        raise ValueError(f"Paramètre(s) inconnu(s) pour {kind} : {', '.join(sorted(unknown))}")
    return params


def text_input(task: Task, row: dict, context: bool) -> str:
    parts = [row.get("span", "")]
    if task.key == "phase1":
        parts += [row.get("e1", ""), row.get("e2", "")]
    if context:
        parts = [row.get("pre", "")] + parts + [row.get("post", "")]
    return " || ".join(p for p in parts if p)


class Classifier:
    def __init__(self, task: Task, kind: str, params: dict):
        self.task, self.kind, self.params = task, kind, params
        if kind == "majority":
            self.model = DummyClassifier(strategy="most_frequent")
        else:
            vec = TfidfVectorizer(ngram_range=(1, params["ngram_max"]), sublinear_tf=True)
            cw = "balanced" if params["balanced"] else None
            clf = (LogisticRegression(max_iter=2000, C=params["C"], class_weight=cw) if kind == "tfidf_logreg"
                   else LinearSVC(C=params["C"], class_weight=cw))
            self.model = make_pipeline(vec, clf)

    def _x(self, rows):
        return [text_input(self.task, r, self.params.get("context", False)) for r in rows]

    def fit(self, rows):
        self.model.fit(self._x(rows), [label_of(self.task, r) for r in rows])
        return self

    def predict(self, rows) -> list[str]:
        return list(self.model.predict(self._x(rows)))

    def explain(self, row) -> dict:
        x = self._x([row])
        out = {"label": str(self.model.predict(x)[0])}
        if hasattr(self.model, "predict_proba"):
            probs = self.model.predict_proba(x)[0]
            out["probabilities"] = {str(c): round(float(p), 4) for c, p in zip(self.model.classes_, probs)}
        return out


class SpanTagger:
    def __init__(self, task: Task, kind: str, params: dict):
        self.task, self.kind, self.params = task, kind, params
        self.lexicon: list[str] = []

    def fit(self, rows):
        if self.kind == "gazetteer":
            seen = {r["text"][a:b].strip().lower() for r in rows for a, b in r["spans"]}
            self.lexicon = sorted((s for s in seen if len(s) >= self.params["min_length"]), key=len, reverse=True)
        return self

    def spans(self, text: str) -> list[tuple[int, int]]:
        found: list[tuple[int, int]] = []
        if self.kind == "gazetteer" and self.lexicon:
            low = text.lower()
            for entry in self.lexicon:
                start = 0
                while (i := low.find(entry, start)) != -1:
                    j = i + len(entry)
                    if not any(a < j and i < b for a, b in found):
                        found.append((i, j))
                    start = j
        if self.kind == "capitalized" or self.params.get("with_capitalized"):
            for m in CAPITALIZED.finditer(text):
                if not any(a < m.end() and m.start() < b for a, b in found):
                    found.append((m.start(), m.end()))
        return sorted(found)

    def predict(self, rows) -> list[list[tuple[int, int]]]:
        return [self.spans(r["text"]) for r in rows]

    def explain(self, row) -> dict:
        return {"spans": [{"start": a, "end": b, "text": row["text"][a:b]} for a, b in self.spans(row["text"])]}


def build(task: Task, kind: str, params: dict):
    return SpanTagger(task, kind, params) if task.is_spans else Classifier(task, kind, params)


# ---------------------------------------------------------------- évaluation

def _score(task: Task, rows, preds) -> dict:
    if task.is_spans:
        pred = [(r["id"], a, b) for r, ps in zip(rows, preds) for a, b in ps]
        truth = [(r["id"], a, b) for r in rows for a, b in r["spans"]]
        return official_score(task, pred, truth, [r["id"] for r in rows])
    return official_score(task, {r["id"]: p for r, p in zip(rows, preds)},
                          {r["id"]: label_of(task, r) for r in rows})


def evaluate(task: Task, kind: str, params: dict, rows: list[dict]) -> tuple[dict, dict, list[dict]]:
    """Renvoie (évaluation, prédictions par ligne évaluée, lignes d'entraînement finales)."""
    rows = [r for r in rows if in_task(task, r)]
    train = [r for r in rows if r["split"] == "train"]
    dev = [r for r in rows if r["split"] == "dev"]
    if not train:
        raise ValueError(f"Aucune ligne d'entraînement pour {task.key}")
    if dev:
        preds = build(task, kind, params).fit(train).predict(dev)
        scores, evaluated = _score(task, dev, preds), dev
        meta = {"set": "dev", "label": f"jeu dev ({len(dev)} lignes)"}
    else:
        preds = [None] * len(train)
        labels = [label_of(task, r) for r in train]
        folds = min(CV_FOLDS, len(train))
        if not task.is_spans and min(labels.count(l) for l in set(labels)) >= folds:
            splitter = StratifiedKFold(folds, shuffle=True, random_state=0).split(train, labels)
        else:
            splitter = KFold(folds, shuffle=True, random_state=0).split(train)
        for fit_idx, test_idx in splitter:
            model = build(task, kind, params).fit([train[i] for i in fit_idx])
            for i, p in zip(test_idx, model.predict([train[i] for i in test_idx])):
                preds[i] = p
        scores, evaluated = _score(task, train, preds), train
        meta = {"set": f"cv{folds}", "label": f"validation croisée {folds} plis ({len(train)} lignes d'entraînement)"}
    by_row = {r["id"]: ([list(s) for s in p] if task.is_spans else p) for r, p in zip(evaluated, preds)}
    return {**meta, "n": len(evaluated), "scores": scores, "main": scores[task.metric]}, by_row, train


# ---------------------------------------------------------------- registre

class Registry:
    def __init__(self, root: Path = MODELS_DIR):
        self.root = root
        self.lock = threading.Lock()
        self.root.mkdir(parents=True, exist_ok=True)
        self.index = self.root / "registry.json"
        self._cache: dict = {}

    def _read(self) -> dict:
        if not self.index.exists():
            return {"models": [], "active": {}}
        return json.loads(self.index.read_text(encoding="utf-8"))

    def _write(self, reg: dict) -> None:
        tmp = self.index.with_suffix(".tmp")
        tmp.write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.index)

    def _decorate(self, m: dict, active: dict) -> dict:
        return {**m, "active": active.get(m["task"]) == m["id"]}

    def list(self, task: str | None = None) -> list[dict]:
        reg = self._read()
        ms = [self._decorate(m, reg["active"]) for m in reg["models"] if not task or m["task"] == task]
        return sorted(ms, key=lambda m: m["created_at"], reverse=True)

    def get(self, model_id: str) -> dict | None:
        reg = self._read()
        for m in reg["models"]:
            if m["id"] == model_id:
                return self._decorate(m, reg["active"])
        return None

    def active(self) -> dict[str, str]:
        return self._read()["active"]

    def train(self, task_key: str, kind: str, params: dict | None, name: str | None, rows: list[dict],
              source: str) -> dict:
        task = TASKS[task_key]
        if task_key not in KINDS.get(kind, {}).get("tasks", ()):
            raise ValueError(f"La famille {kind!r} ne s'applique pas à {task_key}")
        params = clean_params(kind, params)
        t0 = time.perf_counter()
        evaluation, by_row, train = evaluate(task, kind, params, rows)
        final = build(task, kind, params).fit(train)
        with self.lock:
            reg = self._read()
            seq = 1 + sum(1 for m in reg["models"] if m["task"] == task_key)
            model_id = f"{task_key}-{uuid.uuid4().hex[:6]}"
            record = {
                "id": model_id, "task": task_key, "kind": kind, "kind_title": KINDS[kind]["title"],
                "name": (name or "").strip()[:80] or f"{KINDS[kind]['title']} n°\u00a0{seq}",
                "params": params, "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "data_source": source, "train_rows": len(train), "evaluation": evaluation,
                "duration_s": round(time.perf_counter() - t0, 2),
            }
            joblib.dump(final, self.root / f"{model_id}.joblib")
            (self.root / f"{model_id}.preds.json").write_text(json.dumps(by_row, ensure_ascii=False))
            reg["models"].append(record)
            if task_key not in reg["active"]:  # le premier modèle d'une phase devient actif
                reg["active"][task_key] = model_id
            self._write(reg)
            return self._decorate(record, reg["active"])

    def promote(self, model_id: str) -> dict:
        with self.lock:
            reg = self._read()
            m = next((m for m in reg["models"] if m["id"] == model_id), None)
            if m is None:
                raise KeyError(model_id)
            reg["active"][m["task"]] = model_id
            self._write(reg)
            self._cache.pop(model_id, None)
            return self._decorate(m, reg["active"])

    def delete(self, model_id: str) -> None:
        with self.lock:
            reg = self._read()
            m = next((m for m in reg["models"] if m["id"] == model_id), None)
            if m is None:
                raise KeyError(model_id)
            if reg["active"].get(m["task"]) == model_id:
                raise PermissionError("Ce modèle est actif : promouvez-en un autre avant de le supprimer.")
            reg["models"].remove(m)
            self._write(reg)
            for suffix in (".joblib", ".preds.json"):
                (self.root / f"{model_id}{suffix}").unlink(missing_ok=True)
            self._cache.pop(model_id, None)

    def load(self, model_id: str):
        if model_id not in self._cache:
            path = self.root / f"{model_id}.joblib"
            if not path.exists():
                raise KeyError(model_id)
            self._cache[model_id] = joblib.load(path)
        return self._cache[model_id]

    def predictions(self, model_id: str) -> dict:
        path = self.root / f"{model_id}.preds.json"
        if not path.exists():
            raise KeyError(model_id)
        return json.loads(path.read_text(encoding="utf-8"))
