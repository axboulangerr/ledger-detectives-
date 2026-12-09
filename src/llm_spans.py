"""Phase 3 par un LLM local : faire citer les passages, puis les relocaliser dans le texte.

Le modèle « candidats puis classement » de src/phase3.py plafonne parce que le classement est difficile :
les candidats couvrent 92 % des spans annotés, mais la régression logistique n'arrive pas à les
distinguer (précision ≈ 0,22 en validation croisée groupée).

Ici on contourne le classement. Le LLM ne manipule aucun offset — il en est incapable de façon fiable —
il recopie simplement les fragments du texte qui montrent les acteurs. C'est le code qui retrouve ensuite
leurs positions :

  1. recherche exacte du fragment dans le texte ;
  2. sinon recherche insensible aux accents, à la casse et aux apostrophes (l'OCR d'archives varie) ;
  3. sinon alignement approché (difflib) : la fenêtre du texte qui ressemble le plus au fragment, gardée
     seulement si la ressemblance dépasse `seuil_match`.

Un fragment que l'on ne retrouve pas est abandonné plutôt que placé au hasard : un span faux coûte de la
précision, un span manquant ne coûte que du rappel, et la métrique les pèse pareil.
"""
from __future__ import annotations

import json
import re
import unicodedata
from difflib import SequenceMatcher

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .llm import MODEL, NUM_CTX, _call
from .phase1 import norm

CONSIGNE = """Tu es un expert en analyse de textes d'affaires français d'archives (1907-1950) :
assemblées générales d'actionnaires et presse économique.

On appelle « acteur » celui à qui le texte attribue un rôle dans la marche de l'entreprise : une personne
nommée, un organe (le conseil, l'assemblée), la société elle-même (« notre Société », « nous »), un groupe
(les actionnaires, le personnel, l'État, les banques).

Recopie les fragments du texte où un acteur apparaît et se voit attribuer un rôle. Un fragment est tantôt
un groupe nominal (« M. Cercus », « notre Société », « les miliciens de l'administration »), tantôt une
proposition entière (« nous serions peut-être parvenus à solder l'exercice »).

Règles impératives :
- recopie les fragments MOT POUR MOT depuis le texte, sans rien corriger ni résumer ;
- vise des fragments courts, de quelques mots à une proposition (une quarantaine de caractères en général) ;
- donne-en un ou deux, trois au maximum, en choisissant les plus nets ;
- cherche en priorité dans le bloc central du texte, entre les lignes vides, quand il y en a un."""

FORMAT = '\nRéponds uniquement par du JSON : {"fragments": ["...", "..."]}.'


def _blocks(text: str) -> list[tuple[int, int]]:
    out, start = [], 0
    for m in re.finditer(r"\n\n", text):
        out.append((start, m.start()))
        start = m.end()
    out.append((start, len(text)))
    return out


def _passage_block(text: str) -> tuple[int, int]:
    """Le bloc où se concentrent les spans : celui du milieu quand le texte en a trois."""
    blocks = _blocks(text)
    return blocks[1] if len(blocks) == 3 else (blocks[1] if len(blocks) == 2 else blocks[0])


def fold(text: str) -> str:
    """Minuscules sans accents, EXACTEMENT un caractère rendu par caractère reçu.

    On ne peut pas réutiliser phase1.norm ici : sa normalisation NFKD décompose les ligatures
    (œ -> oe, … -> ...), ce qui décale les longueurs, donc les offsets retrouvés dans le texte
    normalisé ne vaudraient plus pour le texte d'origine. Ici chaque caractère est replié seul et
    remplacé par son premier caractère de base, ce qui garantit l'alignement des positions.
    """
    out = []
    for c in text.replace("’", "'"):
        base = unicodedata.normalize("NFKD", c)
        base = "".join(x for x in base if not unicodedata.combining(x))
        out.append((base[0] if base else c).lower())
    return "".join(out)


def _trim(text: str, a: int, b: int) -> tuple[int, int]:
    while a < b and text[a] in " \n,;:.«»\"'’(":
        a += 1
    while b > a and text[b - 1] in " \n,;:«»\"'’(":
        b -= 1
    return a, b


def locate(text: str, fragment: str, seuil_match: float = 0.75) -> tuple[int, int] | None:
    """Les offsets du fragment dans le texte, ou None si on ne le retrouve pas assez sûrement."""
    fragment = fragment.strip()
    if len(fragment) < 3:
        return None

    i = text.find(fragment)
    if i >= 0:
        return _trim(text, i, i + len(fragment))

    # l'OCR et le modèle varient sur les accents, la casse et les apostrophes : on compare replié.
    # fold() rend un caractère par caractère, donc les positions trouvées dans le texte replié
    # désignent les mêmes caractères dans le texte d'origine.
    nt, nf = fold(text), fold(fragment)
    i = nt.find(nf)
    if i >= 0:
        return _trim(text, i, i + len(nf))

    best, best_score = None, 0.0
    matcher = SequenceMatcher(a=nf, autojunk=False)
    width = len(nf)
    for start in range(0, max(1, len(nt) - width + 1), max(1, width // 4)):
        for w in (width, int(width * 1.3) + 1):
            window = nt[start:start + w]
            if not window:
                continue
            matcher.set_seq2(window)
            score = matcher.ratio()
            if score > best_score:
                best, best_score = (start, start + len(window)), score
    if best and best_score >= seuil_match:
        return _trim(text, *best)
    return None


def _parse(content: str) -> list[str]:
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        return []
    frags = data.get("fragments", data) if isinstance(data, dict) else data
    if isinstance(frags, str):
        frags = [frags]
    return [f for f in frags if isinstance(f, str)] if isinstance(frags, list) else []


class LLMSpans:
    """Extraction des spans d'acteurs par citation puis relocalisation.

    k            : nombre de textes d'exemple montrés, avec leurs fragments annotés
    max_spans    : plafond de spans retenus par texte
    seuil_match  : ressemblance minimale pour accepter un fragment relocalisé approximativement
    """

    def __init__(self, k: int = 4, max_spans: int = 3, seuil_match: float = 0.75,
                 model: str = MODEL, num_ctx: int = NUM_CTX, think: bool | None = None):
        self.k, self.max_spans, self.seuil_match = k, max_spans, seuil_match
        self.model, self.num_ctx, self.think = model, num_ctx, think

    def fit(self, rows):
        self.train_ = [r for r in rows if r.get("spans")]
        self.vec_ = TfidfVectorizer(sublinear_tf=True, preprocessor=norm).fit(
            [r["text"] for r in self.train_])
        self.X_ = self.vec_.transform([r["text"] for r in self.train_])
        return self

    def _examples(self, r: dict) -> list[dict]:
        if self.k <= 0 or not self.train_:
            return []
        sims = cosine_similarity(self.vec_.transform([r["text"]]), self.X_)[0]
        order = [i for i in np.argsort(-sims) if self.train_[i]["id"] != r["id"]][:self.k]
        return [self.train_[i] for i in reversed(order)]

    def _messages(self, r: dict) -> list[dict]:
        messages = [{"role": "system", "content": CONSIGNE + FORMAT}]
        for x in self._examples(r):
            frags = [x["text"][a:b] for a, b in x["spans"]]
            messages += [{"role": "user", "content": f"Texte :\n{x['text']}"},
                         {"role": "assistant",
                          "content": json.dumps({"fragments": frags}, ensure_ascii=False)}]
        messages.append({"role": "user", "content": f"Texte :\n{r['text']}"})
        return messages

    def spans(self, r: dict) -> list[list[int]]:
        content = _call(self._messages(r), self.model, self.num_ctx, self.think)
        kept: list[list[int]] = []
        for frag in _parse(content):
            span = locate(r["text"], frag, self.seuil_match)
            if span is None or span[1] - span[0] < 3:
                continue
            if any(_overlap(span, k) >= 0.5 for k in kept):  # pas deux fois le même span
                continue
            kept.append([span[0], span[1]])
            if len(kept) >= self.max_spans:
                break
        return sorted(kept)

    def predict(self, rows) -> list[list[list[int]]]:
        return [self.spans(r) for r in rows]


def _overlap(a, b) -> float:
    inter = max(0, min(a[1], b[1]) - max(a[0], b[0]))
    union = (a[1] - a[0]) + (b[1] - b[0]) - inter
    return inter / union if union else 0.0


def build_model():
    return LLMSpans()
