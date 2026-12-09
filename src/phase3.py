"""Phase 3 : passages où l'on voit les acteurs (spans, offsets de caractères, F1 de span à IoU ≥ 0,5).

Un « span d'acteur » est tantôt un groupe nominal (« M. Cercus », « notre Société », « les miliciens de
l'administration »), tantôt une proposition entière (« nous serions peut-être parvenus à solder l'exercice »).
Approche « candidats puis classement », adaptée à peu de données :

1. candidats : phrases, propositions (découpe sur la ponctuation et fusions de segments voisins), groupes
   nominaux et leurs compléments, sous-arbres des sujets, objets et compléments, propositions verbales
   (analyse syntaxique spaCy, modèle français) ; ils retrouvent environ 92 % des spans annotés ;
2. classement : une régression logistique note chaque candidat (type, longueur, position dans le texte et
   dans le bloc du passage, traits syntaxiques, mots), apprise sur les candidats qui recouvrent un span annoté ;
3. décodage : par texte, on garde les candidats au-dessus d'un seuil, du plus probable au moins probable, en
   écartant ceux qui doublonnent un span déjà retenu (IoU ≥ 0,5), dans la limite de `max_spans`.

Mesures (F1 de span officiel, 5 plis groupés par texte, graines neuves 3/4/5) : baseline mots capitalisés
0,014 ; ce modèle 0,245 (précision 0,20, rappel 0,32). Ce qui a compté : les repères de blocs (le passage
annoté est souvent le bloc le plus court) et un seuil assez haut.

Seul le texte est utilisé (pas les événements e1/e2), comme dans les entrées officielles de la phase 3.
Le texte suit la structure « contexte avant / ligne vide / passage / ligne vide / contexte après » : quand il a
trois blocs, le passage annoté est celui du milieu, et c'est là que se trouvent la plupart des spans.
Dépendance : spaCy et son modèle français (python -m spacy download fr_core_news_md).
"""
from __future__ import annotations

import math
import re
import threading

import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from .phase1 import norm

SPACY_MODEL = "fr_core_news_md"
KINDS = ("phrase", "prop1", "prop2", "prop3", "gn", "gn+", "sous-arbre", "verbe")
ACTOR_DEPS = ("nsubj", "nsubj:pass", "obj", "obl", "obl:agent", "obl:arg", "nmod")
TRIM_LEFT, TRIM_RIGHT = " \n,;:.«»\"'’(", " \n,;:«»\"'’("

_lock = threading.Lock()
_nlp = None
_docs: dict[str, object] = {}


def why_unavailable() -> str | None:
    """Ce qui manque pour analyser le texte, ou None si tout est là.

    spaCy importe sa CLI au chargement : il manque parfois une de ses dépendances (click…) et non le
    modèle français. Distinguer les deux évite d'envoyer retélécharger un modèle déjà présent.
    """
    try:
        import spacy
    except ImportError as exc:
        return f"spaCy ou une de ses dépendances est absent ({exc.name}) : pip install -e ."
    if not spacy.util.is_package(SPACY_MODEL):
        return f"le modèle français de spaCy est absent : python -m spacy download {SPACY_MODEL}"
    return None


def spacy_available() -> bool:
    return why_unavailable() is None


def _parse(text: str):
    global _nlp
    with _lock:
        if text not in _docs:
            if _nlp is None:
                manque = why_unavailable()
                if manque:
                    raise RuntimeError(f"Ce modèle demande spaCy et son modèle français : {manque}")
                import spacy
                _nlp = spacy.load(SPACY_MODEL)
            _docs[text] = _nlp(text)
        return _docs[text]


def iou(a, b) -> float:
    inter = max(0, min(a[1], b[1]) - max(a[0], b[0]))
    return inter / ((a[1] - a[0]) + (b[1] - b[0]) - inter)


def _trim(t: str, a: int, b: int) -> tuple[int, int]:
    while a < b and t[a] in TRIM_LEFT:
        a += 1
    while b > a and t[b - 1] in TRIM_RIGHT:
        b -= 1
    return a, b


def _blocks(text: str) -> list[tuple[int, int]]:
    """Bornes des blocs séparés par une ligne vide."""
    out, start = [], 0
    for m in re.finditer(r"\n\n", text):
        out.append((start, m.start()))
        start = m.end()
    out.append((start, len(text)))
    return out


def candidates(text: str) -> dict[tuple[int, int], str]:
    """Spans candidats (début, fin) -> type."""
    doc = _parse(text)
    c: dict[tuple[int, int], str] = {}
    for s in doc.sents:
        c.setdefault(_trim(text, s.start_char, s.end_char), "phrase")
        cuts = sorted({s.start_char, s.end_char} | {s.start_char + m.end()
                                                    for m in re.finditer(r"[,;:]", text[s.start_char:s.end_char])})
        for i in range(len(cuts) - 1):
            for j in range(i + 1, min(i + 4, len(cuts))):
                c.setdefault(_trim(text, cuts[i], cuts[j]), f"prop{j - i}")
    for nc in doc.noun_chunks:
        c.setdefault(_trim(text, nc.start_char, nc.end_char), "gn")
        right = nc.root.right_edge
        c.setdefault(_trim(text, nc.start_char, max(nc.end_char, right.idx + len(right.text))), "gn+")
    for tok in doc:
        if tok.dep_ in ACTOR_DEPS or tok.pos_ == "VERB":
            sub = list(tok.subtree)
            c.setdefault(_trim(text, sub[0].idx, sub[-1].idx + len(sub[-1].text)),
                         "verbe" if tok.pos_ == "VERB" else "sous-arbre")
    return {k: v for k, v in c.items() if k[1] - k[0] >= 3}


def _features(text: str, span: tuple[int, int], kind: str, blocks, doc) -> dict:
    a, b = span
    n = len(blocks)
    bi = next((i for i, (s, e) in enumerate(blocks) if s <= a < e), 0)
    bs, be = blocks[bi]
    toks = doc.char_span(a, b, alignment_mode="expand")
    f = {f"type={kind}": 1.0, "log_len": math.log1p(b - a), "pos_texte": a / max(len(text), 1),
         f"blocs={min(n, 3)}": 1.0, f"bloc={bi}/{min(n, 3)}": 1.0,
         "bloc_milieu_de_3": float(n == 3 and bi == 1),
         "pos_bloc": (a - bs) / max(be - bs, 1), "couvre_bloc": (b - a) / max(be - bs, 1),
         # le passage annoté est souvent le bloc le plus court : longueur et rang de longueur du bloc
         "log_len_bloc": math.log1p(be - bs),
         f"rang_longueur_bloc={sorted(e - s for s, e in blocks).index(be - bs)}/{min(n, 3)}": 1.0}
    if toks is not None and len(toks):
        root = toks.root
        f.update({f"racine_pos={root.pos_}": 1.0, f"racine_dep={root.dep_}": 1.0,
                  "nb_mots": math.log1p(len(toks)),
                  "nom_propre": float(any(t.pos_ == "PROPN" for t in toks)),
                  "verbe": float(any(t.pos_ == "VERB" for t in toks)),
                  "pronom_1pl": float(any(t.lower_ in ("nous", "notre", "nos") for t in toks)),
                  "possessif_debut": float(toks[0].lower_ in ("notre", "nos", "votre", "vos", "leur", "leurs", "son", "sa", "ses")),
                  "determinant_debut": float(toks[0].pos_ == "DET"),
                  "majuscule_debut": float(text[a:a + 1].isupper())})
    return f


class ActorSpanTagger:
    """Génère les candidats, les classe, puis décode les spans retenus pour chaque texte."""

    def __init__(self, C: float = 0.3, threshold: float = 0.7, max_spans: int = 3):
        self.C, self.threshold, self.max_spans = C, threshold, max_spans

    def _table(self, text: str):
        doc = _parse(text)
        blocks = _blocks(text)
        cands = candidates(text)
        spans = list(cands)
        feats = [_features(text, s, cands[s], blocks, doc) for s in spans]
        words = [norm(text[a:b]) for a, b in spans]
        return spans, feats, words

    def _matrix(self, feats, words, fit=False):
        if fit:
            self.dv_ = DictVectorizer().fit(feats)
            self.tv_ = TfidfVectorizer(sublinear_tf=True, min_df=2).fit(words)
        return hstack([self.dv_.transform(feats), self.tv_.transform(words) * 0.5]).tocsr()

    def fit(self, rows):
        feats, words, y = [], [], []
        for r in rows:
            spans, f, w = self._table(r["text"])
            feats += f
            words += w
            y += [int(any(iou(s, g) >= 0.5 for g in r["spans"])) for s in spans]
        self.clf_ = LogisticRegression(C=self.C, max_iter=5000, class_weight="balanced").fit(
            self._matrix(feats, words, fit=True), y)
        return self

    def spans(self, text: str) -> list[tuple[int, int]]:
        cand, f, w = self._table(text)
        if not cand:
            return []
        p = self.clf_.predict_proba(self._matrix(f, w))[:, 1]
        kept: list[tuple[int, int]] = []
        for i in np.argsort(-p):
            if p[i] < self.threshold or len(kept) >= self.max_spans:
                break
            if all(iou(cand[i], k) < 0.5 for k in kept):
                kept.append(cand[i])
        return sorted(kept)

    def predict(self, rows) -> list[list[tuple[int, int]]]:
        return [self.spans(r["text"]) for r in rows]


def build_model():
    return ActorSpanTagger()
