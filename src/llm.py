"""Phase 1 par un LLM local (Ollama), sans entraînement : consigne + exemples étiquetés + passage à classer.

Le modèle tourne sur la machine (aucun texte ne la quitte) ; température 0 et graine fixe : même entrée,
même réponse. Deux façons de choisir les exemples montrés au LLM :
  - "fixes"   : les mêmes pour tous les passages, équilibrés entre les deux classes ;
  - "proches" : les passages d'entraînement les plus semblables (TF-IDF) à celui à classer.

Prérequis : Ollama lancé (http://127.0.0.1:11434) et le modèle téléchargé (ollama pull mistral).
"""
from __future__ import annotations

import json
import urllib.request

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .phase1 import norm

OLLAMA = "http://127.0.0.1:11434/api/chat"
MODEL = "mistral"  # Mistral 7B (4,1 Go) : tient confortablement dans 16 Go

SYSTEM = """Tu es un expert en histoire économique et en analyse de textes d'affaires français (1907-1950).
On te donne un passage et deux événements, E1 et E2, liés par une relation causale. Tu dois dire dans quel sens va la causalité :
- CAUSES : E1 est la cause, E2 est la conséquence (E1 provoque, entraîne, permet E2).
- IS_CAUSED_BY : E1 est la conséquence, E2 est la cause (E1 est dû à, résulte de, s'explique par E2).
Lis le passage attentivement : la direction se lit dans le sens de la phrase, pas dans l'ordre où les événements apparaissent.
Réponds uniquement en JSON : {"relation": "CAUSES"} ou {"relation": "IS_CAUSED_BY"}."""


def _event(label: str) -> str:
    return label.replace("_", " ").lower()


def _user(r: dict) -> str:
    return f"Passage : {r['span']}\nE1 : {_event(r['e1'])}\nE2 : {_event(r['e2'])}"


def _ask(messages: list[dict]) -> str:
    body = json.dumps({"model": MODEL, "messages": messages, "stream": False, "format": "json",
                       "options": {"temperature": 0, "seed": 0, "num_ctx": 8192}}).encode()
    req = urllib.request.Request(OLLAMA, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        content = json.loads(resp.read())["message"]["content"]
    try:
        rel = json.loads(content).get("relation", "")
    except json.JSONDecodeError:
        rel = content
    return "IS_CAUSED_BY" if "IS_CAUSED_BY" in str(rel).upper() else "CAUSES"


class LLMDirection:
    def __init__(self, shots: str = "proches", k: int = 6):
        self.shots, self.k = shots, k

    def fit(self, rows, y):
        self.train_ = [dict(r, rel=label) for r, label in zip(rows, y)]
        self.vec_ = TfidfVectorizer(sublinear_tf=True, preprocessor=norm).fit([_user(r) for r in self.train_])
        self.X_ = self.vec_.transform([_user(r) for r in self.train_])
        return self

    def _examples(self, r: dict) -> list[dict]:
        if self.shots == "fixes":
            per_class = self.k // 2
            pos = [x for x in self.train_ if x["rel"] == "IS_CAUSED_BY"][:per_class]
            neg = [x for x in self.train_ if x["rel"] == "CAUSES"][:self.k - len(pos)]
            return [x for pair in zip(neg, pos) for x in pair] + neg[len(pos):]
        sims = cosine_similarity(self.vec_.transform([_user(r)]), self.X_)[0]
        order = [i for i in np.argsort(-sims) if self.train_[i]["id"] != r["id"]][:self.k]
        return [self.train_[i] for i in reversed(order)]  # le plus proche juste avant la question

    def predict(self, rows) -> list[str]:
        out = []
        for r in rows:
            messages = [{"role": "system", "content": SYSTEM}]
            for x in self._examples(r):
                messages += [{"role": "user", "content": _user(x)},
                             {"role": "assistant", "content": json.dumps({"relation": x["rel"]})}]
            messages.append({"role": "user", "content": _user(r)})
            out.append(_ask(messages))
        return out
