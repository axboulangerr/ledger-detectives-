"""Représentations de phrases par un encodeur multilingue pré-entraîné (multilingual-e5), sans réglage.

Le vecteur résume le sens du texte : deux passages qui défendent l'entreprise avec des mots différents sont
proches. Moyenne des états cachés sur les jetons, normalisée. Dépendances optionnelles : pip install -e ".[nlp]".
Chaque texte n'est encodé qu'une fois : les vecteurs sont mis en cache dans models/.cache/encoder.json.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

from ..paths import MODELS  # noqa: E402
from .nli import available  # noqa: E402,F401  (même condition : torch + transformers)

MODEL_NAME = "intfloat/multilingual-e5-base"
CACHE = MODELS / ".cache" / "encoder.json"

_lock = threading.Lock()
_model = None
_cache: dict | None = None


def _key(text: str) -> str:
    return hashlib.sha1(f"{MODEL_NAME}\n{text}".encode()).hexdigest()


def embed(texts: list[str]) -> list[list[float]]:
    global _model, _cache
    with _lock:
        if _cache is None:
            _cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
        todo = list({_key(t): t for t in texts if _key(t) not in _cache}.items())
        if todo:
            if not available():
                raise RuntimeError("Ce modèle demande torch et transformers : pip install -e \".[nlp]\"")
            import torch
            from transformers import AutoModel, AutoTokenizer
            if _model is None:
                _model = (AutoTokenizer.from_pretrained(MODEL_NAME), AutoModel.from_pretrained(MODEL_NAME).eval())
            tok, enc = _model
            with torch.no_grad():
                for i in range(0, len(todo), 8):
                    batch = todo[i:i + 8]
                    b = tok(["query: " + t for _, t in batch], truncation=True, max_length=512, padding=True,
                            return_tensors="pt")
                    mask = b["attention_mask"].unsqueeze(-1)
                    v = (enc(**b).last_hidden_state * mask).sum(1) / mask.sum(1)
                    for (k, _), vec in zip(batch, torch.nn.functional.normalize(v, dim=-1).tolist()):
                        _cache[k] = [round(x, 6) for x in vec]
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            CACHE.write_text(json.dumps(_cache))
        return [_cache[_key(t)] for t in texts]
