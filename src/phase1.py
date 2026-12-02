"""Phase 1 : direction causale (CAUSES / IS_CAUSED_BY).

La relation dit si l'événement 1 cause l'événement 2 (CAUSES) ou en résulte (IS_CAUSED_BY). On affine un
modèle d'inférence multilingue pré-entraîné (mDeBERTa-v3 XNLI) sur des paires (passage, hypothèse) :

  « e1 est une cause de e2 »        « e2 est une conséquence de e1 »   vraies si CAUSES
  « e1 est une conséquence de e2 »  « e2 est une cause de e1 »         vraies si IS_CAUSED_BY

Chaque ligne d'entraînement donne quatre paires étiquetées implication / contradiction. Pour prédire, on compare
l'implication des deux hypothèses « CAUSES » à celle des deux hypothèses « IS_CAUSED_BY ».

Réglage : 4 passes, taux d'apprentissage 2e-5, table des embeddings gelée (mémoire, sur-apprentissage).
Dev (src/evaluate_dev.py) : 0,905 sur 3 graines (1 erreur sur 14), contre 0,714 pour connecteurs causaux +
NLI sans affinage et 0,440 pour la baseline officielle.
"""
from __future__ import annotations

import os
import random
import unicodedata

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

MODEL_NAME = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"
CAUSE = "{a} est une cause de {b}."
CONSEQUENCE = "{a} est une conséquence de {b}."


def norm(text: str) -> str:
    """Minuscules, sans accents, apostrophes unifiées (utilisé aussi par la phase 3)."""
    text = unicodedata.normalize("NFKD", text.replace("’", "'").lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def _phrase(label: str) -> str:
    return label.replace("_", " ").lower().strip()


def _hypotheses(row: dict) -> tuple[list[str], list[str]]:
    a, b = _phrase(row["e1"]), _phrase(row["e2"])
    causes = [CAUSE.format(a=a, b=b), CONSEQUENCE.format(a=b, b=a)]
    caused_by = [CONSEQUENCE.format(a=a, b=b), CAUSE.format(a=b, b=a)]
    return causes, caused_by


class FinetunedDirection:
    def __init__(self, epochs: int = 4, lr: float = 2e-5, batch_size: int = 8, max_length: int = 256, seed: int = 0):
        self.epochs, self.lr, self.batch_size, self.max_length, self.seed = epochs, lr, batch_size, max_length, seed

    def _encode(self, premises, hypotheses):
        return self.tok_(premises, hypotheses, truncation="only_first", max_length=self.max_length,
                         padding=True, return_tensors="pt").to(self.device_)

    def fit(self, rows, y):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        torch.manual_seed(self.seed)
        rng = random.Random(self.seed)
        self.device_ = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
        self.tok_ = AutoTokenizer.from_pretrained(MODEL_NAME)
        model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME).to(self.device_)
        for p in model.deberta.embeddings.parameters():
            p.requires_grad = False
        ids = {k.lower(): v for k, v in model.config.label2id.items()}
        self.ent_, con = ids["entailment"], ids["contradiction"]

        data = []
        for r, label in zip(rows, y):
            causes, caused_by = _hypotheses(r)
            yes = label == "CAUSES"
            data += [(r["span"], h, self.ent_ if yes else con) for h in causes]
            data += [(r["span"], h, con if yes else self.ent_) for h in caused_by]

        opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=self.lr, weight_decay=0.01)
        model.train()
        for _ in range(self.epochs):
            rng.shuffle(data)
            for i in range(0, len(data), self.batch_size):
                batch = data[i:i + self.batch_size]
                enc = self._encode([p for p, _, _ in batch], [h for _, h, _ in batch])
                loss = model(**enc, labels=torch.tensor([lab for _, _, lab in batch], device=self.device_)).loss
                loss.backward()
                opt.step()
                opt.zero_grad()
        self.model_ = model.eval()
        return self

    def predict(self, rows) -> list[str]:
        import torch

        out = []
        with torch.no_grad():
            for r in rows:
                causes, caused_by = _hypotheses(r)
                logp = self.model_(**self._encode([r["span"]] * 4, causes + caused_by)).logits.log_softmax(-1)
                s = logp[:, self.ent_].tolist()
                out.append("CAUSES" if (s[0] + s[1]) - (s[2] + s[3]) > 0 else "IS_CAUSED_BY")
        return out


def build_model():
    return FinetunedDirection()
