"""Phase 1 : direction causale (CAUSES / IS_CAUSED_BY).

La relation dit si l'événement 1 cause l'événement 2 (CAUSES) ou en résulte (IS_CAUSED_BY). Avec une
soixantaine d'exemples, un sac de mots apprend le sujet du passage plutôt que le sens de la relation.
Ce module encode donc la direction explicitement :

- l'ordre des deux événements dans le texte : on retrouve e1 et e2 dans le passage à partir des mots
  de leurs étiquettes (PERTE, CHUTE_COURS_CAOUTCHOUC…) ; le français cite souvent la cause d'abord
  (« la crise a entraîné des pertes »), et l'effet d'abord quand la relation est dite à rebours
  (« la perte est la conséquence des révoltes ») ;
- des connecteurs causaux usuels, classés selon qu'ils vont de la cause vers l'effet (entraîner,
  provoquer, d'où, inciter à…) ou de l'effet vers la cause (dû à, en raison de, conséquence de,
  souffrir de, passif en « par »…), comptés dans tout le passage et entre les deux mentions.

Les lexiques sont des connecteurs génériques du français, pas des mots tirés des données.
"""
from __future__ import annotations

import re
import unicodedata

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler


def norm(text: str) -> str:
    """Minuscules, sans accents, apostrophes unifiées."""
    text = unicodedata.normalize("NFKD", text.replace("’", "'").lower())
    return "".join(c for c in text if not unicodedata.combining(c))


# Connecteurs qui présentent la cause APRÈS l'effet (effet … cause).
BACKWARD = [
    r"en raison d", r"a cause d", r"par suite d", r"du fait d", r"grace a", r"\bdue?s? a\b", r"\bdus a\b",
    r"est due?s?\b", r"attribu", r"consequence d", r"resulte?n?t? d", r"provien", r"proviennent", r"decoul",
    r"s'expliqu", r"la cause", r"cause essentielle", r"causee?s? par", r"provoquee?s? par", r"entrainee?s? par",
    r"\bcar\b", r"parce qu", r"puisqu", r"etant donne", r"depuis que", r"souffr", r"victimes? d",
    r"sous l'effet d", r"sous l'influence d", r"a la suite d", r"faute d", r"tient a", r"tiennent a",
]
# Connecteurs qui présentent l'effet APRÈS la cause (cause … effet).
FORWARD = [
    r"entrain(?!ee?s? par)", r"provoqu(?!ee?s? par)", r"\bcause(?!e?s? par)(?:r|ra|ront|rait)?\b", r"amen",
    r"produi", r"permet", r"permis", r"aboutir", r"aboutit", r"conduit", r"conduire", r"d'ou\b", r"\bdonc\b",
    r"par consequent", r"c'est pourquoi", r"de sorte que", r"si bien que", r"incit", r"suscit",
    r"pour effet", r"a eu pour", r"se tradui", r"ont fait", r"a fait", r"rendr", r"menac", r"empech",
    r"ote[rz]?\b", r"oblig", r"contraint",
]
BACK_RE = [re.compile(p) for p in BACKWARD]
FWD_RE = [re.compile(p) for p in FORWARD]
PASSIVE_PAR = re.compile(r"\b\w+(?:e|ee|es|ees|is|ise|it|ite|u|ue|us|ues)s? par (?:l'|la |le |les |des |du |un |une )")
STOP = {"de", "du", "des", "la", "le", "les", "l", "a", "aux", "au", "et", "en", "d", "un", "une", "par", "pour",
        "sur", "dans", "avec", "son", "sa", "ses", "leur", "leurs", "ou", "ne", "pas", "plus", "s", "1930", "1935"}


def mention(label: str, text: str) -> tuple[float | None, float]:
    """Position (0-1) de la mention d'un événement dans le texte, et part des mots de l'étiquette retrouvés."""
    words = [w for w in norm(label).replace("_", " ").split() if w not in STOP and len(w) > 2]
    if not words or not text:
        return None, 0.0
    positions = []
    for w in words:
        m = re.search(r"\b" + re.escape(w[: max(4, min(len(w), 6))]), text)
        if m:
            positions.append(m.start())
    if not positions:
        return None, 0.0
    return float(np.median(positions)) / max(len(text), 1), len(positions) / len(words)


def count(patterns, text: str) -> int:
    return sum(len(p.findall(text)) for p in patterns)


FEATURES = ["e1_before_e2", "e2_before_e1", "e1_found", "e2_found", "gap", "back", "fwd", "back_between",
            "fwd_between", "passive_par", "back_x_e1first", "fwd_x_e1first", "back_x_e2first", "fwd_x_e2first"]


def direction_features(row: dict) -> list[float]:
    text = norm(row.get("span") or row.get("text") or "")
    p1, c1 = mention(row.get("e1", ""), text)
    p2, c2 = mention(row.get("e2", ""), text)
    e1_first = float(p1 is not None and p2 is not None and p1 < p2)
    e2_first = float(p1 is not None and p2 is not None and p2 < p1)
    lo, hi = sorted([p1 or 0.0, p2 or 1.0])
    between = text[int(lo * len(text)): int(hi * len(text)) + 1] if p1 is not None and p2 is not None else ""
    back, fwd = count(BACK_RE, text), count(FWD_RE, text)
    back_b, fwd_b = count(BACK_RE, between), count(FWD_RE, between)
    return [e1_first, e2_first, c1, c2, abs((p2 or 0) - (p1 or 0)), back, fwd, back_b, fwd_b,
            len(PASSIVE_PAR.findall(text)), back * e1_first, fwd * e1_first, back * e2_first, fwd * e2_first]


class DirectionFeatures(BaseEstimator, TransformerMixin):
    """Variables explicites de direction, mises à l'échelle."""

    def fit(self, rows, y=None):
        self.scaler_ = StandardScaler().fit(self._raw(rows))
        return self

    def _raw(self, rows):
        return np.array([direction_features(r) for r in rows], dtype=float)

    def transform(self, rows):
        return csr_matrix(self.scaler_.transform(self._raw(rows)))


class NLIDirection(BaseEstimator, TransformerMixin):
    """Score de direction donné par un modèle NLI multilingue pré-entraîné (voir nli.py), mis à l'échelle."""

    def _raw(self, rows):
        from .nli import direction_scores
        return np.array(direction_scores(list(rows)), dtype=float).reshape(-1, 1)

    def fit(self, rows, y=None):
        self.scaler_ = StandardScaler().fit(self._raw(rows))
        return self

    def transform(self, rows):
        return csr_matrix(self.scaler_.transform(self._raw(rows)))


def _text(rows, context=False):
    out = []
    for r in rows:
        parts = [r.get("span", "")]
        if context:
            parts = [r.get("pre", "")] + parts + [r.get("post", "")]
        out.append(" ".join(p for p in parts if p))
    return out


def _events(rows):
    """Les étiquettes d'événements comme texte : « e1:perte e2:revolte »."""
    return [" ".join(f"e1:{w}" for w in norm(r.get("e1", "")).split("_") if w) + " "
            + " ".join(f"e2:{w}" for w in norm(r.get("e2", "")).split("_") if w) for r in rows]


def build_direction_model(C: float = 1.0, with_text: bool = True, balanced: bool = True, nli: bool = False):
    """Variables de direction, score NLI (option), mots du passage (option), puis régression logistique."""
    parts = [("direction", DirectionFeatures())]
    if nli:
        parts.append(("nli", NLIDirection()))
    if with_text:
        parts.append(("words", make_pipeline(FunctionTransformer(_text),
                                            TfidfVectorizer(ngram_range=(1, 3), sublinear_tf=True, min_df=2,
                                                            preprocessor=norm))))
    return make_pipeline(FeatureUnion(parts),
                         LogisticRegression(C=C, max_iter=5000, class_weight="balanced" if balanced else None))

