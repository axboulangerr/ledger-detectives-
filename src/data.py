"""Chargement des données de la compétition (data/public_data/) et définition des trois tâches.

Les fichiers de chaque phase (train, dev étiqueté, test sans étiquettes) sont réunis par row_id : une même
ligne peut servir à plusieurs phases. Chaque ligne est un dict :
  id, split, domain, pre, span, post (passage et contexte), text (texte complet de la phase 3),
  e1, e2, rel (phase 1), stance (phase 2), spans (phase 3, offsets [début, fin) dans text), p1/p2/p3.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "public_data"
SPLITS = ("train", "dev", "test")


@dataclass(frozen=True)
class Task:
    key: str
    metric: str          # clé principale dans scores.json du programme de score
    scorer: str          # src/scorers/<scorer>.py
    pred_col: str | None  # colonne de la soumission (None : spans start,end)
    labels: tuple[str, ...] = ()

    @property
    def is_spans(self) -> bool:
        return self.pred_col is None


TASKS = {
    "phase1": Task("phase1", "rel_macro_f1", "task1_direction", "rel_type", ("CAUSES", "IS_CAUSED_BY")),
    "phase2": Task("phase2", "stance_macro_f1", "task2_stance", "stance", ("LEGITIMATE", "NA")),
    "phase3": Task("phase3", "span_f1", "task3_actors", None),
}


def _read(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _blocks(text: str) -> tuple[str, str, str]:
    """(avant, passage, après) d'un texte « contexte / ligne vide / passage / ligne vide / contexte »."""
    parts = text.split("\n\n")
    return (parts[0], parts[1], parts[2]) if len(parts) == 3 else ("", text, "")


@lru_cache(maxsize=1)
def load() -> list[dict]:
    if not DATA.exists():
        raise FileNotFoundError(f"Données de la compétition absentes : {DATA}")
    rows: dict[str, dict] = {}

    def row(rid: str, split: str, domain: str) -> dict:
        if rid not in rows:
            rows[rid] = {"id": rid, "split": split, "domain": domain, "pre": "", "span": "", "post": "", "text": "",
                         "e1": "", "e2": "", "rel": "", "stance": "", "spans": [], "p1": False, "p2": False, "p3": False}
        return rows[rid]

    for split in SPLITS:
        name = "test_inputs.csv" if split == "test" else f"{split}.csv"
        for f in _read(DATA / "phase1_direction" / name):
            row(f["row_id"], split, f["domain"]).update(
                pre=f["pre_context"], span=f["span_text"], post=f["post_context"], e1=f["e1_event"],
                e2=f["e2_event"], rel=f.get("rel_type", ""), p1=True)
        for f in _read(DATA / "phase2_stance" / name):
            row(f["row_id"], split, f["domain"]).update(
                pre=f["pre_context"], span=f["span_text"], post=f["post_context"], stance=f.get("stance", ""), p2=True)
        for f in _read(DATA / "phase3_actors" / f"{split}_texts.csv"):
            r = row(f["row_id"], split, f["domain"])
            r.update(text=f["text"], p3=True)
            if not r["span"]:
                r["pre"], r["span"], r["post"] = _blocks(f["text"])
        if split != "test":
            for f in _read(DATA / "phase3_actors" / f"{split}_spans.csv"):
                rows[f["row_id"]]["spans"].append([int(f["start"]), int(f["end"])])
    for r in rows.values():
        r["text"] = r["text"] or "\n\n".join(x for x in (r["pre"], r["span"], r["post"]) if x)
        r["spans"].sort()
    return list(rows.values())


def label(task: Task, r: dict) -> str:
    return r["rel"] if task.key == "phase1" else r["stance"]


def rows_for(task: Task, split: str) -> list[dict]:
    """Lignes d'une phase pour un split (train, dev ou test)."""
    flag = {"phase1": "p1", "phase2": "p2", "phase3": "p3"}[task.key]
    return [r for r in load() if r["split"] == split and r[flag]]
