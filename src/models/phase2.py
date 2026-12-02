"""Phase 2 : stance sur le profit (LEGITIMATE / NA).

LEGITIMATE ne signifie pas « le passage parle de profit », mais « le passage défend ou justifie la situation
de l'entreprise » (rassurer les actionnaires, plaider contre le fisc, présenter un résultat comme sain).
NA décrit sans prendre position.

Ce qui marche : lire le passage AVEC son contexte (texte avant et après). Une prise de position se joue à
l'échelle du paragraphe, pas de la phrase isolée ; les passages voisins partagent presque toujours leur
stance. Un TF-IDF de mots simples (sans bigrammes) sur passage + contexte, puis une régression logistique.

Option : ajouter le vecteur d'un encodeur de phrases multilingue (encoder.py), qui reconnaît une même
prise de position formulée avec d'autres mots.

Mesures (validation croisée 5 plis × 10, scorer officiel, plis groupés comme le split officiel, 3 graines) :
  passage seul (baseline officielle)             ≈ 0,54
  passage + contexte, mots seuls                 ≈ 0,85   (0,78 si aucun contexte n'est partagé entre plis)
  passage + contexte, mots + encodeur e5         ≈ 0,86   (0,80 si aucun contexte n'est partagé entre plis)
Essayés sans gain : marqueurs rhétoriques (concession, réassurance, adresse aux actionnaires…), hypothèses
NLI (« le texte défend les intérêts de la société »…), vote des k passages voisins, bigrammes, n-grammes de
caractères, SVM, encodeur + caractères.
"""
from __future__ import annotations

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, make_pipeline
from sklearn.preprocessing import FunctionTransformer


def with_context(row: dict) -> str:
    """Le passage entouré de son contexte avant et après."""
    return " ".join(x for x in (row.get("pre", ""), row.get("span", ""), row.get("post", "")) if x)


def _context(rows):
    return [with_context(r) for r in rows]


class ContextEmbedding(BaseEstimator, TransformerMixin):
    """Vecteur de l'encodeur de phrases pour le passage + contexte (déjà normalisé)."""

    def fit(self, rows, y=None):
        return self

    def transform(self, rows):
        from .encoder import embed
        return csr_matrix(np.array(embed(_context(rows)), dtype=float))


def build_stance_model(C: float = 1.0, balanced: bool = True, encoder: bool = False):
    words = make_pipeline(FunctionTransformer(_context), TfidfVectorizer(sublinear_tf=True))
    features = FeatureUnion([("words", words), ("encoder", ContextEmbedding())]) if encoder else words
    return make_pipeline(features,
                         LogisticRegression(C=C, max_iter=5000, class_weight="balanced" if balanced else None))
