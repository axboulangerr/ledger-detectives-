"""Figures 1 à 5 de l'article, dessinées à leur taille d'impression.

    python3 docs/article/figures_article.py      # écrit figures/0[0-3,5]-*.svg et leurs PDF (rsvg-convert)

Les SVG de docs/figures/ ont été dessinés pour le rapport HTML, à 880 unités de large : réduits à une colonne
d'article (219 pt), leur texte tombait à 3 pt. Ici, une figure de colonne fait 320 unités de large et la figure
pleine largeur 520 unités (insérée à 0,78\\textwidth) : l'échelle d'impression est d'environ 0,68, et aucun
texte ne descend sous 10,5 unités, soit 7,2 pt imprimés. Aucun calcul : le script ne fait que dessiner.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

FIG = Path(__file__).resolve().parent / "figures"
FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"
INK, MUTED, RULE = "#13171d", "#5d6672", "#cfcac0"
TEAL, TEAL_BG = "#0d8176", "#e3f1ef"
AMBER, AMBER_BG = "#a8650a", "#f8eedc"
GREY_BG = "#f2f1ee"
T, S = 11, 10.5  # corps du texte, petit texte (unités SVG)


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Svg:
    def __init__(self, w: int, h: int, label: str):
        self.w, self.h, self.label, self.parts = w, h, label, []

    def text(self, x, y, s, size=T, color=INK, anchor="start", weight="normal", style="normal"):
        self.parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
                          f'font-weight="{weight}" font-style="{style}">{esc(s)}</text>')

    def rect(self, x, y, w, h, fill, stroke=None, rx=4, dash=None):
        st = f' stroke="{stroke}" stroke-width="1"' if stroke else ""
        if dash:
            st += f' stroke-dasharray="{dash}"'
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"{st}/>')

    def line(self, x1, y1, x2, y2, color=MUTED, width=1.2, dash=None, arrow=False):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        m = ' marker-end="url(#fl)"' if arrow else ""
        self.parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
                          f'stroke-width="{width}"{d}{m}/>')

    def box(self, x, y, w, h, title, sub=None, fill=GREY_BG, stroke=RULE, color=INK):
        """Boîte à un titre (gras) et un sous-titre facultatif."""
        self.rect(x, y, w, h, fill, stroke)
        if sub:
            self.text(x + 8, y + h / 2 - 2, title, T, color, weight="bold")
            self.text(x + 8, y + h / 2 + 11, sub, S, MUTED)
        else:
            self.text(x + 8, y + h / 2 + 4, title, T, color, weight="bold")

    def save(self, name: str) -> None:
        FIG.mkdir(parents=True, exist_ok=True)
        defs = (f'<defs><marker id="fl" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" '
                f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{MUTED}"/></marker></defs>')
        svg = FIG / f"{name}.svg"
        svg.write_text(
            f'<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" '
            f'height="{self.h}" viewBox="0 0 {self.w} {self.h}" font-family="{FONT}" role="img" '
            f'aria-label="{esc(self.label)}">\n{defs}\n<rect width="100%" height="100%" fill="#fff"/>\n'
            + "\n".join(self.parts) + "\n</svg>\n", encoding="utf-8")
        if shutil.which("rsvg-convert"):
            subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(svg.with_suffix(".pdf")), str(svg)], check=True)
        else:
            print(f"rsvg-convert absent : {svg.name} laissé en SVG")


# ----------------------------------------------------------------- figure 1 : plis groupés (pleine largeur)

def plis():
    s = Svg(520, 176, "Découpage aléatoire et découpage groupé par document : le premier laisse fuir la réponse "
                      "d'un passage vers son voisin du même document.")
    # document d'archive
    s.text(0, 12, "Un document d'archive", T, INK, weight="bold")
    s.box(0, 22, 150, 38, "passage A", "étiquette connue")
    s.box(0, 68, 150, 38, "passage B", "étiquette à prédire")
    s.text(0, 124, "même contexte avant et après,", S, MUTED)
    s.text(0, 138, "parfois les mêmes phrases", S, MUTED)
    # découpage aléatoire
    x = 180
    s.text(x, 12, "Découpage aléatoire", T, AMBER, weight="bold")
    s.box(x, 22, 158, 38, "apprentissage", "passage A et sa réponse", AMBER_BG, AMBER)
    s.line(x + 20, 62, x + 20, 92, AMBER, 1.4, arrow=True)
    s.text(x + 30, 81, "la réponse fuit", S, AMBER, style="italic")
    s.box(x, 96, 158, 38, "test", "B, presque le même texte", AMBER_BG, AMBER)
    s.rect(x, 144, 158, 26, "#fff", AMBER)
    s.text(x + 8, 161, "0,866", T + 1, AMBER, weight="bold")
    s.text(x + 50, 161, "annoncé, optimiste", S, MUTED)
    # découpage groupé
    x = 362
    s.text(x, 12, "Découpage groupé", T, TEAL, weight="bold")
    s.box(x, 22, 158, 38, "apprentissage", "les 50 autres documents", TEAL_BG, TEAL)
    s.line(x, 79, x + 158, 79, TEAL, 1.2, dash="4 3")
    s.rect(x + 34, 71, 90, 16, "#fff", rx=2)
    s.text(x + 79, 83, "rien ne traverse", S, TEAL, "middle", style="italic")
    s.box(x, 96, 158, 38, "test", "A et B, du même côté", TEAL_BG, TEAL)
    s.rect(x, 144, 158, 26, "#fff", TEAL)
    s.text(x + 8, 161, "0,712", T + 1, TEAL, weight="bold")
    s.text(x + 50, 161, "réel", S, MUTED)
    s.save("00-plis-groupes")


# ----------------------------------------------------------------- figure 2 : quatre énoncés d'inférence

def nli():
    s = Svg(320, 150, "Le passage engendre quatre énoncés, deux pour CAUSES et deux pour IS_CAUSED_BY ; le camp "
                      "dont les énoncés sont jugés les plus probables l'emporte.")
    s.text(0, 11, "Passage + E1, E2 : quatre énoncés à juger", T, INK, weight="bold")
    rows = [("Vrais si CAUSES", TEAL, TEAL_BG, [("E1 est une cause de E2", .81), ("E2 est une conséquence de E1", .69)]),
            ("Vrais si IS_CAUSED_BY", AMBER, AMBER_BG,
             [("E1 est une conséquence de E2", .22), ("E2 est une cause de E1", .17)])]
    y = 30
    s.text(320, 30, "implication", S, MUTED, "end")
    for head, col, bg, hyps in rows:
        s.text(0, y, head, S, col, weight="bold")
        y += 6
        for h, p in hyps:
            s.rect(0, y, 182, 20, bg, col)
            s.text(6, y + 14, h, S, INK)
            s.rect(190, y + 4, p * 95, 12, col, rx=2)
            s.text(190 + p * 95 + 5, y + 14, f"{p:.2f}".replace(".", ","), S, INK)
            y += 25
        y += 12
    s.text(0, y + 2, "→ CAUSES l'emporte (somme des log-probabilités)", T, TEAL, weight="bold")
    s.h = y + 8
    s.save("01-nli-quatre-hypotheses")


# ----------------------------------------------------------------- figure 3 : débiaisage par symétrie

def symetrie():
    s = Svg(320, 166, "La même question est posée deux fois, la seconde avec E1 et E2 échangés ; si les deux "
                      "réponses s'accordent on retient la réponse, sinon on prend le plus proche voisin.")
    s.box(0, 0, 150, 38, "question directe", "E1 → E2 ?")
    s.line(152, 19, 172, 19, arrow=True)
    s.box(176, 0, 144, 38, "CAUSES", "retenue telle quelle", TEAL_BG, TEAL, TEAL)
    s.box(0, 48, 150, 38, "question échangée", "E2 → E1 ?")
    s.line(152, 67, 172, 67, arrow=True)
    s.box(176, 48, 144, 38, "IS_CAUSED_BY", "inversée : CAUSES", AMBER_BG, AMBER, AMBER)
    s.rect(0, 98, 320, 22, TEAL_BG, TEAL)
    s.text(8, 113, "d'accord → on retient la réponse", S, INK)
    s.rect(0, 124, 320, 22, AMBER_BG, AMBER)
    s.text(8, 139, "en désaccord → étiquette du plus proche voisin", S, INK)
    s.text(0, 162, "Qwen2.5 7B, macro-F1 : 0,397 → 0,684", T, INK, weight="bold")
    s.save("02-symetrie")


# ----------------------------------------------------------------- figure 4 : mots et suites de caractères

def ngrammes():
    s = Svg(320, 152, "Un mot coupé par une césure devient deux mots inconnus ; la plupart de ses suites de "
                      "trois caractères restent partagées avec le mot entier.")
    s.text(0, 11, "« bénéfices » et « béné-fices » (césure gardée par l'OCR)", S, MUTED)
    s.text(0, 34, "Découpage en mots", T, INK, weight="bold")
    chips = [("bénéfices", 66, AMBER_BG, AMBER), ("béné", 38, AMBER_BG, AMBER), ("fices", 38, AMBER_BG, AMBER)]
    x = 0
    for i, (c, w, bg, col) in enumerate(chips):
        if i == 1:
            s.text(x + 2, 54, "≠", T, MUTED)
            x += 16
        s.rect(x, 41, w, 19, bg, col)
        s.text(x + w / 2, 55, c, S, INK, "middle")
        x += w + 5
    s.text(x + 6, 55, "aucun mot commun", S, AMBER, style="italic")
    s.text(0, 86, "Suites de trois caractères", T, INK, weight="bold")
    x = 0
    for g in ("bén", "éné", "néf", "éfi", "fic", "ice", "ces"):
        lost = g in ("néf", "éfi")
        s.rect(x, 93, 38, 19, "#fff" if lost else TEAL_BG, RULE if lost else TEAL, dash="3 2" if lost else None)
        s.text(x + 19, 107, g, S, MUTED if lost else INK, "middle")
        x += 43
    s.text(0, 130, "5 suites sur 7 restent communes aux deux graphies ;", S, TEAL)
    s.text(0, 144, "seules les deux qui chevauchent la césure sont perdues.", S, TEAL)
    s.save("03-mots-vs-ngrammes")


# ----------------------------------------------------------------- figure 5 : relocalisation

def relocalisation():
    s = Svg(320, 186, "Le LLM cite des fragments ; le code retrouve leurs positions par recherche exacte, puis sans "
                      "accents ni casse, puis par alignement approché, et abandonne sinon.")
    s.text(0, 11, "Fragment cité par le LLM → positions (début, fin)", T, INK, weight="bold")
    steps = [("1  recherche à l'identique", "les 177 spans annotés, tous retrouvés", TEAL_BG, TEAL, True),
             ("2  sans accents ni casse", "ni apostrophes, caractère par caractère", TEAL_BG, TEAL, True),
             ("3  alignement approché", "gardé si ressemblance ≥ 0,75", TEAL_BG, TEAL, True),
             ("4  abandon du fragment", "aucune position rendue", GREY_BG, RULE, False)]
    y = 20
    for i, (t, sub, bg, col, ok) in enumerate(steps):
        s.box(0, y, 232, 34, t, sub, bg, col)
        if ok:
            s.line(234, y + 17, 252, y + 17, arrow=True)
            s.text(256, y + 21, "positions", S, TEAL, weight="bold")
        if i < 3:
            s.text(14, y + 45, "sinon ↓", S, MUTED, style="italic")
        y += 48
    s.h = y - 12
    s.save("05-relocalisation")


if __name__ == "__main__":
    plis()
    nli()
    symetrie()
    ngrammes()
    relocalisation()
    print("figures écrites dans", FIG)
