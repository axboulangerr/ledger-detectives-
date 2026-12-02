"""Phase 2 : stance sur le profit (LEGITIMATE / NA).

LEGITIMATE ne signifie pas « le passage parle de profit », mais « le passage défend ou justifie la situation
de l'entreprise » (rassurer les actionnaires, plaider contre le fisc, présenter un résultat comme sain).
NA décrit sans prendre position.

Ce qui marche : lire le passage AVEC son contexte (texte avant et après). Une prise de position se joue à
l'échelle du paragraphe, pas de la phrase isolée ; les passages voisins partagent presque toujours leur
stance. Un TF-IDF de mots simples (sans bigrammes) sur passage + contexte, puis une régression logistique.

Mesures (validation croisée 5 plis × 10, scorer officiel, plis groupés comme le split officiel, 3 graines) :
  passage seul (baseline officielle)             ≈ 0,54
  passage + contexte, mots seuls                 ≈ 0,85   (0,78 si aucun contexte n'est partagé entre plis)
Essayés sans gain : marqueurs rhétoriques (concession, réassurance, adresse aux actionnaires…), hypothèses
NLI (« le texte défend les intérêts de la société »…), vote des k passages voisins, bigrammes, n-grammes de
caractères, SVM, encodeur de phrases multilingual-e5 (même score sur le dev).
"""
from __future__ import annotations

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer


def with_context(row: dict) -> str:
    """Le passage entouré de son contexte avant et après."""
    return " ".join(x for x in (row.get("pre", ""), row.get("span", ""), row.get("post", "")) if x)


def _context(rows):
    return [with_context(r) for r in rows]


def build_model(C: float = 1.0):
    return make_pipeline(FunctionTransformer(_context), TfidfVectorizer(sublinear_tf=True),
                         LogisticRegression(C=C, max_iter=5000, class_weight="balanced"))
