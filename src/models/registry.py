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
from sklearn.model_selection import GroupKFold, StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC

from ..data.dataset import TASKS, Task, in_task, label_of
from ..evaluation.scoring import official_score
from ..paths import MODELS
from .phase1 import build_direction_model
from .phase2 import build_stance_model
from .phase3 import ActorSpanTagger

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
    "with_text": {"type": "bool", "default": True, "label": "Ajouter les mots du passage (TF-IDF)"},
    "threshold": {"type": "float", "min": 0.0, "max": 1.0, "default": 0.7, "label": "Seuil de probabilité d'un span"},
    "max_spans": {"type": "int", "min": 1, "max": 10, "default": 3, "label": "Nombre maximal de spans par texte"},
}

KINDS = {
    "direction_nli": {"tasks": ("phase1",), "title": "Direction causale + modèle de langue (NLI)",
                      "params": ("C", "with_text", "balanced"), "defaults": {"C": 3.0},
                      "note": "La direction causale (ordre de e1 et e2, connecteurs) plus le jugement d'un modèle "
                              "d'inférence multilingue pré-entraîné (mDeBERTa-v3) : « e1 est-il une cause ou une "
                              "conséquence de e2 ? ». Meilleure approche mesurée pour la phase 1. Demande torch."},
    "stance_encoder": {"tasks": ("phase2",), "title": "Stance : contexte + encodeur de phrases (e5)",
                       "params": ("C", "balanced"),
                       "note": "Le passage avec son contexte, lu à la fois mot à mot (TF-IDF) et par un encodeur de "
                               "phrases multilingue pré-entraîné qui reconnaît une prise de position formulée "
                               "autrement. Meilleure approche mesurée pour la phase 2. Demande torch."},
    "stance_context": {"tasks": ("phase2",), "title": "Stance : passage + contexte",
                       "params": ("C", "balanced"),
                       "note": "Lit le passage avec le texte qui l'entoure : une prise de position se joue à l'échelle "
                               "du paragraphe. TF-IDF de mots puis régression logistique. Version légère, sans "
                               "modèle de langue."},
    "direction": {"tasks": ("phase1",), "title": "Direction causale (ordre + connecteurs)",
                  "params": ("C", "with_text", "balanced"), "defaults": {"C": 3.0},
                  "note": "Repère e1 et e2 dans le passage, leur ordre et les connecteurs causaux "
                          "(« dû à », « en raison de » contre « entraîner », « d'où »…), plus les mots du passage. "
                          "Version légère, sans modèle de langue."},
    "tfidf_logreg": {"tasks": ("phase1", "phase2"), "title": "TF-IDF + régression logistique",
                     "params": ("ngram_max", "C", "context", "balanced"),
                     "note": "La baseline officielle du kit de démarrage."},
    "tfidf_svm": {"tasks": ("phase1", "phase2"), "title": "TF-IDF + SVM linéaire",
                  "params": ("ngram_max", "C", "context", "balanced"), "note": "Marge maximale, sans probabilités."},
    "majority": {"tasks": ("phase1", "phase2"), "title": "Classe majoritaire",
                 "params": (), "note": "Plancher de référence : prédit toujours la classe la plus fréquente."},
    "actor_spans": {"tasks": ("phase3",), "title": "Candidats syntaxiques + classement",
                    "params": ("C", "threshold", "max_spans"), "defaults": {"C": 0.3},
                    "note": "Propose des phrases, propositions et groupes nominaux (analyse spaCy), les note selon "
                            "leur type, leur position (le passage annoté est souvent le bloc le plus court), leur "
                            "syntaxe et leurs mots, puis garde les plus probables. Meilleure approche mesurée pour "
                            "la phase 3. Demande spaCy et son modèle français."},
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
                        "params": [{"name": p, **PARAM_SPECS[p], **({"default": k["defaults"][p]} if p in k.get("defaults", {}) else {})}
                                   for p in k["params"]]})
    return out


def clean_params(kind: str, raw: dict | None) -> dict:
    raw = raw or {}
    params = {}
    for name in KINDS[kind]["params"]:
        spec = PARAM_SPECS[name]
        value = raw.get(name, KINDS[kind].get("defaults", {}).get(name, spec["default"]))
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
        self.raw_rows = kind in ("direction", "direction_nli", "stance_context", "stance_encoder")  # lignes entières
        if kind in ("stance_context", "stance_encoder"):
            self.model = build_stance_model(C=params["C"], balanced=params["balanced"], encoder=kind == "stance_encoder")
        elif self.raw_rows:
            self.model = build_direction_model(C=params["C"], with_text=params["with_text"],
                                               balanced=params["balanced"], nli=kind == "direction_nli")
        elif kind == "majority":
            self.model = DummyClassifier(strategy="most_frequent")
        else:
            vec = TfidfVectorizer(ngram_range=(1, params["ngram_max"]), sublinear_tf=True)
            cw = "balanced" if params["balanced"] else None
            clf = (LogisticRegression(max_iter=2000, C=params["C"], class_weight=cw) if kind == "tfidf_logreg"
                   else LinearSVC(C=params["C"], class_weight=cw))
            self.model = make_pipeline(vec, clf)

    def _x(self, rows):
        if getattr(self, "raw_rows", False):
            return list(rows)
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
    if kind == "actor_spans":
        return ActorSpanTagger(C=params["C"], threshold=params["threshold"], max_spans=params["max_spans"])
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
        # score : modèle appris sur le train seul, noté sur le dev ; modèle final : appris sur train + dev
        preds = build(task, kind, params).fit(train).predict(dev)
        scores, evaluated = _score(task, dev, preds), dev
        meta = {"set": "dev", "label": f"jeu dev ({len(dev)} lignes), modèle final appris sur train + dev"}
    else:
        preds = [None] * len(train)
        labels = [label_of(task, r) for r in train]
        # Comme le split officiel : un même passage d'un même document ne se retrouve jamais des deux côtés.
        groups = [f"{r['doc']}|{r['span']}" for r in train]
        folds = min(CV_FOLDS, len(set(groups)))
        if not task.is_spans and min(labels.count(l) for l in set(labels)) >= folds:
            splitter = StratifiedGroupKFold(folds, shuffle=True, random_state=0).split(train, labels, groups)
        else:
            splitter = GroupKFold(folds).split(train, groups=groups)
        for fit_idx, test_idx in splitter:
            model = build(task, kind, params).fit([train[i] for i in fit_idx])
            for i, p in zip(test_idx, model.predict([train[i] for i in test_idx])):
                preds[i] = p
        scores, evaluated = _score(task, train, preds), train
        meta = {"set": f"cv{folds}", "label": f"validation croisée {folds} plis groupés par passage ({len(train)} lignes d'entraînement)"}
    by_row = {r["id"]: ([list(s) for s in p] if task.is_spans else p) for r, p in zip(evaluated, preds)}
    return {**meta, "n": len(evaluated), "scores": scores, "main": scores[task.metric]}, by_row, train + dev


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
