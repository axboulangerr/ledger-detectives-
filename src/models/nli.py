"""Jugements d'un modèle d'inférence (NLI) multilingue pré-entraîné, utilisés sans réglage.

Pour un passage (prémisse) et une hypothèse en français, le modèle dit si le passage l'implique, est neutre,
ou la contredit. On s'en sert comme d'un lecteur qui comprend le français là où quelques dizaines d'exemples
ne suffisent pas :

- phase 1 : « e1 est une cause de e2 » contre « e1 est une conséquence de e2 » (direction_scores).

Dépendances optionnelles : pip install -e ".[nlp]" (torch, transformers). Chaque couple (passage, hypothèse)
n'est calculé qu'une fois : les scores sont mis en cache dans models/.cache/nli.json.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")  # le serveur et la validation croisée peuvent forker

from ..paths import MODELS  # noqa: E402

MODEL_NAME = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"
CACHE = MODELS / ".cache" / "nli.json"

CAUSE = "{a} est une cause de {b}."
CONSEQUENCE = "{a} est une conséquence de {b}."

_lock = threading.Lock()
_model = None
_cache: dict | None = None


def available() -> bool:
    try:
        import torch  # noqa: F401
        import transformers  # noqa: F401
        return True
    except ImportError:
        return False


def _load():
    global _model
    if _model is None:
        if not available():
            raise RuntimeError("Ce modèle demande torch et transformers : pip install -e \".[nlp]\"")
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        tok = AutoTokenizer.from_pretrained(MODEL_NAME)
        model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME).eval()
        ids = {k.lower(): v for k, v in model.config.label2id.items()}
        _model = (tok, model, ids["entailment"], ids["contradiction"])
    return _model


def _key(premise: str, hypothesis: str) -> str:
    return hashlib.sha1(f"{MODEL_NAME}\n{premise}\n{hypothesis}".encode()).hexdigest()


def judge(pairs: list[tuple[str, str]]) -> list[tuple[float, float]]:
    """(log-proba d'implication, log-proba de contradiction) pour chaque couple (passage, hypothèse)."""
    global _cache
    with _lock:
        if _cache is None:
            _cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
        todo = list({_key(p, h): (p, h) for p, h in pairs if _key(p, h) not in _cache}.items())
        if todo:
            import torch
            tok, model, ent, con = _load()
            with torch.no_grad():
                for i in range(0, len(todo), 8):
                    batch = todo[i:i + 8]
                    enc = tok([p for _, (p, _) in batch], [h for _, (_, h) in batch], truncation="only_first",
                              max_length=320, padding=True, return_tensors="pt")
                    logp = model(**enc).logits.log_softmax(-1)
                    for (k, _), row in zip(batch, logp.tolist()):
                        _cache[k] = [row[ent], row[con]]
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            CACHE.write_text(json.dumps(_cache))
        return [tuple(_cache[_key(p, h)]) for p, h in pairs]


def _phrase(label: str) -> str:
    return label.replace("_", " ").lower().strip()


def direction_scores(rows: list[dict]) -> list[float]:
    """Phase 1 : positif si le passage dit que e1 cause e2, négatif s'il dit que e1 résulte de e2."""
    pairs = []
    for r in rows:
        a, b, p = _phrase(r.get("e1", "")), _phrase(r.get("e2", "")), r.get("span", "")
        pairs += [(p, CAUSE.format(a=a, b=b)), (p, CONSEQUENCE.format(a=b, b=a)),
                  (p, CONSEQUENCE.format(a=a, b=b)), (p, CAUSE.format(a=b, b=a))]
    ent = [e for e, _ in judge(pairs)]
    return [(ent[i] + ent[i + 1]) - (ent[i + 2] + ent[i + 3]) for i in range(0, len(ent), 4)]

