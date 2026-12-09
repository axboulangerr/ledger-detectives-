"""Phase 1 par un LLM local (Ollama), sans entraînement : consigne + exemples étiquetés + passage à classer.

Le modèle tourne sur la machine (aucun texte ne la quitte) ; température 0 et graine fixe : même entrée,
même réponse. Les réponses sont mises en cache sur disque (.cache/llm/), donc ré-évaluer est gratuit.

Trois leviers, tous mesurés en validation croisée (src/benchmark_phase1.py) :

  - choix des exemples : "proches" (les plus semblables au passage, TF-IDF) ou "fixes" (les mêmes
    pour tous). Les plus proches sont rééquilibrés : le train est à 71 % CAUSES, et des exemples tous
    du même bord poussent le modèle à recopier cette majorité.
  - symétrie : on pose deux fois la question, la seconde avec E1 et E2 échangés. La bonne réponse
    doit alors s'inverser. Deux réponses d'accord = prédiction sûre ; en désaccord, on tranche par
    le plus proche voisin étiqueté. Cela annule le biais de position du modèle.
  - indice : on demande d'abord de citer le fragment du passage qui porte la causalité, puis la
    relation. Le modèle doit s'appuyer sur le texte au lieu de deviner.

Prérequis : Ollama lancé (http://127.0.0.1:11434) et le modèle téléchargé
(ollama pull qwen2.5:7b-instruct). LEDGER_LLM_MODEL change le modèle sans toucher au code.
"""
from __future__ import annotations

import hashlib
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .data import ROOT
from .phase1 import norm

OLLAMA = os.environ.get("LEDGER_OLLAMA", "http://127.0.0.1:11434") + "/api/chat"
MODEL = os.environ.get("LEDGER_LLM_MODEL", "qwen2.5:7b-instruct")
# Fenêtre de contexte. 16 exemples avec leur contexte avant/après dépassent largement 8192 tokens,
# et Ollama tronque alors le début du prompt sans prévenir : la consigne disparaît et le score chute.
NUM_CTX = int(os.environ.get("LEDGER_LLM_CTX", "32768"))
CACHE = ROOT / ".cache" / "llm"
LABELS = ("CAUSES", "IS_CAUSED_BY")

CONSIGNE = """Tu es un expert en histoire économique et en analyse de textes d'affaires français (1907-1950).
On te donne un passage d'archive et deux événements, E1 et E2, dont le passage dit qu'ils sont liés par une
relation causale. E1 et E2 sont des étiquettes de type d'événement, pas des citations : retrouve dans le
passage ce dont chacune parle, puis dis dans quel sens va la causalité.

- CAUSES : E1 est la cause, E2 en est la conséquence (E1 provoque, entraîne, permet, impose E2).
- IS_CAUSED_BY : E1 est la conséquence, E2 en est la cause (E1 est dû à, résulte de, s'explique par E2).

La direction se lit dans la logique de la phrase, jamais dans l'ordre d'apparition des événements : dans
« les bénéfices ont reculé en raison de la hausse des charges », l'événement cité en premier est l'effet.
Attention aux tournures renversées (« par suite de », « grâce à », « sous l'effet de », « ce qui a permis »)
et à la voix passive."""

FORMAT_SIMPLE = '\nRéponds uniquement par du JSON : {"relation": "CAUSES"} ou {"relation": "IS_CAUSED_BY"}.'
FORMAT_INDICE = ('\nRéponds uniquement par du JSON, dans cet ordre : {"indice": "<le fragment du passage qui'
                 ' porte la causalité, 15 mots maximum>", "relation": "CAUSES" ou "IS_CAUSED_BY"}.')


def _event(label: str) -> str:
    return label.replace("_", " ").lower()


def _user(r: dict, swap: bool = False, context: bool = False) -> str:
    e1, e2 = (r["e2"], r["e1"]) if swap else (r["e1"], r["e2"])
    passage = r["span"]
    if context:
        passage = " ".join(x for x in (r.get("pre", ""), r["span"], r.get("post", "")) if x)
    return f"Passage : {passage}\nE1 : {_event(e1)}\nE2 : {_event(e2)}"


def _invert(rel: str) -> str:
    return "IS_CAUSED_BY" if rel == "CAUSES" else "CAUSES"


def _parse(content: str) -> str | None:
    """La relation lue dans la réponse, ou None si elle n'en contient aucune."""
    try:
        rel = json.loads(content).get("relation", "")
    except (json.JSONDecodeError, AttributeError):
        rel = content
    text = str(rel).upper()
    if "IS_CAUSED_BY" in text:
        return "IS_CAUSED_BY"
    return "CAUSES" if "CAUSES" in text else None


def _call(messages: list[dict], model: str = MODEL, num_ctx: int = NUM_CTX,
          think: bool | None = None, cache: bool = True) -> str:
    """La réponse brute du LLM, mise en cache sur disque (même question = même fichier).

    num_ctx et think entrent dans la clé : une fenêtre trop courte fait tronquer le prompt en
    silence, et le raisonnement change la réponse, donc ce ne sont pas les mêmes questions.
    think ne vaut que pour les modèles qui raisonnent (qwen3…) ; None laisse leur réglage par défaut."""
    key = hashlib.sha256(json.dumps([model, num_ctx, think, messages], ensure_ascii=False).encode())
    path = CACHE / f"{key.hexdigest()[:32]}.json"
    if cache and path.exists():
        return path.read_text(encoding="utf-8")

    payload = {"model": model, "messages": messages, "stream": False, "format": "json",
               "options": {"temperature": 0, "seed": 0, "num_ctx": num_ctx}}
    if think is not None:
        payload["think"] = think
    body = json.dumps(payload).encode()
    req = urllib.request.Request(OLLAMA, data=body, headers={"Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=600) as resp:
                content = json.loads(resp.read())["message"]["content"]
            break
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError) as exc:
            if attempt == 2:
                raise RuntimeError(f"Ollama injoignable ou réponse illisible ({model}) : {exc}") from exc
    if cache:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return content


def _ask(messages: list[dict], model: str = MODEL, num_ctx: int = NUM_CTX,
         think: bool | None = None) -> str | None:
    """La relation causale lue dans la réponse du LLM, ou None si elle n'en contient aucune."""
    return _parse(_call(messages, model, num_ctx, think))


class LLMDirection:
    """Classifieur de direction causale par LLM local.

    shots    : "proches" (voisins TF-IDF) ou "fixes" (les mêmes exemples pour tous)
    k        : nombre d'exemples montrés
    symetrie : poser aussi la question E1/E2 échangés et croiser les deux réponses
    indice   : faire citer le fragment causal avant de répondre
    context  : joindre le contexte avant/après au passage
    """

    def __init__(self, shots: str = "proches", k: int = 6, symetrie: bool = True,
                 indice: bool = True, context: bool = False, model: str = MODEL,
                 num_ctx: int = NUM_CTX, think: bool | None = None):
        self.shots, self.k = shots, k
        self.symetrie, self.indice, self.context, self.model = symetrie, indice, context, model
        self.num_ctx, self.think = num_ctx, think

    def fit(self, rows, y):
        self.train_ = [dict(r, rel=lab) for r, lab in zip(rows, y)]
        texts = [_user(r, context=self.context) for r in self.train_]
        self.vec_ = TfidfVectorizer(sublinear_tf=True, preprocessor=norm).fit(texts)
        self.X_ = self.vec_.transform(texts)
        return self

    # ------------------------------------------------------------------ exemples

    def _fixed(self) -> list[dict]:
        per_class = self.k // 2
        pos = [x for x in self.train_ if x["rel"] == "IS_CAUSED_BY"][:per_class]
        neg = [x for x in self.train_ if x["rel"] == "CAUSES"][:self.k - len(pos)]
        return [x for pair in zip(neg, pos) for x in pair] + neg[len(pos):]

    def _similar(self, r: dict) -> list[int]:
        sims = cosine_similarity(self.vec_.transform([_user(r, context=self.context)]), self.X_)[0]
        return [i for i in np.argsort(-sims) if self.train_[i]["id"] != r["id"]]

    def _examples(self, r: dict) -> list[dict]:
        """Les k exemples montrés, rééquilibrés : au moins k//3 de chaque classe quand c'est possible."""
        if self.shots == "fixes":
            return self._fixed()
        if self.k <= 0:
            return []
        order = self._similar(r)
        quota = min(max(1, self.k // 3), self.k // 2 or 1)
        chosen: list[int] = []
        for lab in LABELS:  # d'abord le quota de chaque classe, par ordre de proximité
            chosen += [i for i in order if self.train_[i]["rel"] == lab][:quota]
        chosen = chosen[:self.k]
        chosen += [i for i in order if i not in chosen][:max(0, self.k - len(chosen))]
        chosen.sort(key=order.index, reverse=True)  # le plus proche juste avant la question
        return [self.train_[i] for i in chosen]

    # ------------------------------------------------------------------ interrogation

    def _messages(self, r: dict, swap: bool) -> list[dict]:
        """Les exemples sont des tours de dialogue, sauf quand on demande un indice : le modèle
        recopierait alors le format des réponses montrées et sauterait l'indice. Dans ce cas ils
        sont listés dans la consigne, et seule la question finale impose le format."""
        examples = [(_user(x, swap, self.context), _invert(x["rel"]) if swap else x["rel"])
                    for x in self._examples(r)]
        if not self.indice:
            messages = [{"role": "system", "content": CONSIGNE + FORMAT_SIMPLE}]
            for text, rel in examples:
                messages += [{"role": "user", "content": text},
                             {"role": "assistant", "content": json.dumps({"relation": rel})}]
        else:
            cas = "\n\n".join(f"Exemple {i} —\n{text}\nRelation : {rel}"
                              for i, (text, rel) in enumerate(examples, 1))
            messages = [{"role": "system", "content":
                         f"{CONSIGNE}\n\nCas déjà tranchés, à prendre pour modèle :\n\n{cas}{FORMAT_INDICE}"}]
        messages.append({"role": "user", "content": _user(r, swap, self.context)})
        return messages

    def _vote(self, r: dict) -> str | None:
        """La relation si les deux sens d'interrogation s'accordent, sinon None."""
        direct = _ask(self._messages(r, swap=False), self.model, self.num_ctx, self.think)
        if not self.symetrie:
            return direct
        swapped = _ask(self._messages(r, swap=True), self.model, self.num_ctx, self.think)
        inverted = _invert(swapped) if swapped else None
        if direct and direct == inverted:
            return direct
        return direct if inverted is None else (inverted if direct is None else None)

    def _fallback(self, r: dict) -> str:
        """Départage un désaccord par le plus proche voisin étiqueté du train."""
        order = self._similar(r)
        return self.train_[order[0]]["rel"] if order else "CAUSES"

    def predict(self, rows) -> list[str]:
        return [self._vote(r) or self._fallback(r) for r in rows]


def build_model():
    return LLMDirection()


# ===================================================================== phase 2 : stance sur le profit

CONSIGNE_STANCE = """Tu es un expert en histoire économique et en analyse de textes d'affaires français (1907-1950).
On te donne un passage d'archive (assemblée générale d'actionnaires ou presse), avec le texte qui l'entoure.
Dis si le passage prend position pour défendre la situation de l'entreprise, ou s'il se contente de décrire.

- LEGITIMATE : le passage défend, justifie ou légitime la situation de l'entreprise — rassurer les
  actionnaires, expliquer un résultat décevant par des causes extérieures, plaider contre l'impôt,
  présenter les bénéfices comme mérités, nécessaires ou sains, souligner la prudence de la gestion.
- NA : le passage décrit, informe ou raconte sans prendre parti — chiffres, faits, décisions,
  déroulé d'une opération, sans argumentaire en faveur de l'entreprise.

Ce n'est pas la présence du mot « bénéfice » qui tranche, mais l'intention : y a-t-il un plaidoyer ?
La prise de position se joue à l'échelle du paragraphe : appuie-toi aussi sur le texte alentour."""

FORMAT_STANCE = '\nRéponds uniquement par du JSON : {"stance": "LEGITIMATE"} ou {"stance": "NA"}.'
STANCES = ("LEGITIMATE", "NA")


def _parse_stance(content: str) -> str | None:
    try:
        val = json.loads(content).get("stance", "")
    except (json.JSONDecodeError, AttributeError):
        val = content
    text = str(val).upper()
    if "LEGITIMATE" in text:
        return "LEGITIMATE"
    return "NA" if "NA" in text else None


def _user_stance(r: dict, context: bool = True) -> str:
    if not context:
        return f"Passage : {r['span']}"
    avant, apres = r.get("pre", ""), r.get("post", "")
    parts = [f"Texte avant : {avant}" if avant else "", f"Passage : {r['span']}",
             f"Texte après : {apres}" if apres else ""]
    return "\n".join(p for p in parts if p)


class LLMStance:
    """Stance par LLM local, même recette qu'en phase 1 : exemples proches et rééquilibrés, cache disque.

    La symétrie n'a pas de sens ici (pas de couple d'événements à échanger). Le levier qui reste est le
    choix des exemples, et le contexte avant/après, décisif pour cette tâche.
    """

    def __init__(self, k: int = 16, context: bool = True, model: str = MODEL,
                 num_ctx: int = NUM_CTX, think: bool | None = None):
        self.k, self.context, self.model = k, context, model
        self.num_ctx, self.think = num_ctx, think

    def fit(self, rows, y):
        self.train_ = [dict(r, stance=lab) for r, lab in zip(rows, y)]
        texts = [_user_stance(r, self.context) for r in self.train_]
        self.vec_ = TfidfVectorizer(sublinear_tf=True, preprocessor=norm).fit(texts)
        self.X_ = self.vec_.transform(texts)
        return self

    def _similar(self, r: dict) -> list[int]:
        sims = cosine_similarity(self.vec_.transform([_user_stance(r, self.context)]), self.X_)[0]
        return [i for i in np.argsort(-sims) if self.train_[i]["id"] != r["id"]]

    def _examples(self, r: dict) -> list[dict]:
        if self.k <= 0:
            return []
        order = self._similar(r)
        quota = min(max(1, self.k // 3), self.k // 2 or 1)
        chosen: list[int] = []
        for lab in STANCES:
            chosen += [i for i in order if self.train_[i]["stance"] == lab][:quota]
        chosen = chosen[:self.k]
        chosen += [i for i in order if i not in chosen][:max(0, self.k - len(chosen))]
        chosen.sort(key=order.index, reverse=True)
        return [self.train_[i] for i in chosen]

    def _messages(self, r: dict) -> list[dict]:
        messages = [{"role": "system", "content": CONSIGNE_STANCE + FORMAT_STANCE}]
        for x in self._examples(r):
            messages += [{"role": "user", "content": _user_stance(x, self.context)},
                         {"role": "assistant", "content": json.dumps({"stance": x["stance"]})}]
        messages.append({"role": "user", "content": _user_stance(r, self.context)})
        return messages

    def predict(self, rows) -> list[str]:
        out = []
        for r in rows:
            content = _call(self._messages(r), self.model, self.num_ctx, self.think)
            out.append(_parse_stance(content) or self._fallback(r))
        return out

    def _fallback(self, r: dict) -> str:
        order = self._similar(r)
        return self.train_[order[0]]["stance"] if order else "NA"


def build_stance_model():
    return LLMStance()
