"""Chargement des lignes annotées et définition des trois tâches.

Deux sources possibles :
- « public » : les 95 lignes d'entraînement publiées (data/public/train_rows.json) ;
- « competition » : les fichiers distribués aux participants (src/data/public_data/) : train, dev étiqueté et
  entrées de test sans étiquettes, réunis par row_id à travers les trois phases ;
- « local »  : les CSV dérivés du classeur (data/processed/annotations_v0.1.csv + actors_v0.1.csv),
  qui contiennent aussi dev et test. Ils ne sont jamais publiés.

La variable d'environnement LEDGER_DATA choisit la source : auto (défaut : local, sinon competition, sinon
public), public, competition, local.
"""
from __future__ import annotations

import csv
import json
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from ..paths import ACTORS as LOCAL_ACT
from ..paths import ANNOTATIONS as LOCAL_ANN
from ..paths import COMPETITION_DATA, PUBLIC_ROWS


@dataclass(frozen=True)
class Task:
    key: str
    title: str
    short: str
    metric: str          # clé principale dans scores.json
    metric_label: str
    scorer: str          # evaluation/scorers/<scorer>.py
    pred_col: str | None
    labels: tuple[str, ...] = ()

    @property
    def is_spans(self) -> bool:
        return self.pred_col is None


TASKS: dict[str, Task] = {
    "phase1": Task("phase1", "Relation causale", "Cause ou causé par", "rel_macro_f1", "macro-F1",
                   "task1_direction", "rel_type", ("CAUSES", "IS_CAUSED_BY")),
    "phase2": Task("phase2", "Stance sur le profit", "Profit légitime ou non annoté", "stance_macro_f1", "macro-F1",
                   "task2_stance", "stance", ("LEGITIMATE", "NA")),
    "phase3": Task("phase3", "Spans d'acteurs", "Passages où un acteur apparaît", "span_f1", "F1 de span (IoU ≥ 0,5)",
                   "task3_actors", None),
}


def label_of(task: Task, row: dict) -> str | None:
    if task.key == "phase1":
        return row["rel"] if row["p1"] and row["rel"] in task.labels else None
    if task.key == "phase2":
        return row["stance"] if row["p2"] and row["stance"] in task.labels else None
    return None


def in_task(task: Task, row: dict) -> bool:
    if task.is_spans:
        return bool(row["p3"])
    if row.get("split") == "test":  # pas d'étiquette en test : l'appartenance vient du fichier d'entrées
        return bool(row["p1" if task.key == "phase1" else "p2"])
    return label_of(task, row) is not None


def _read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def rows_from_csv(ann: list[dict], act: list[dict]) -> list[dict]:
    """Une ligne par passage annoté, avec ses spans d'acteurs (offsets dans `text`)."""
    spans: dict[str, list[list[int]]] = {}
    texts: dict[str, str] = {}
    for a in act:
        spans.setdefault(a["row_id"], []).append([int(a["start"]), int(a["end"])])
        texts[a["row_id"]] = a["text"]
    out = []
    for r in ann:
        rid = r["row_id"]
        out.append({
            "id": rid, "doc": r["doc_id"], "date": r["doc_date"], "domain": r["domain"], "split": r["split"],
            "sheet": r.get("source_sheet", ""), "srow": r.get("source_row", ""),
            "pre": r["pre_context"], "span": r["span_text"], "post": r["post_context"],
            "text": texts.get(rid) or "\n\n".join(x for x in (r["pre_context"], r["span_text"], r["post_context"]) if x),
            "e1": r["e1_event"], "e2": r["e2_event"], "rel_raw": r["rel_type_raw"], "rel": r["rel_type_v2"],
            "stance_raw": r["stance_raw"], "stance": r["stance_v2"], "flags": r["flags"],
            "p1": bool(r["rel_type_v2"]), "p2": r["in_stance_task"] == "True", "p3": r["in_actor_task"] == "True",
            "held": r["held_illegitimate"] == "True",
            "spans": sorted(spans.get(rid, [])),
        })
    return out


def local_available() -> bool:
    return LOCAL_ANN.exists() and LOCAL_ACT.exists()


def competition_available() -> bool:
    return (COMPETITION_DATA / "phase1_direction" / "dev.csv").exists()


def _blocks_of(text: str) -> tuple[str, str, str]:
    """(avant, passage, après) d'un texte « contexte / ligne vide / passage / ligne vide / contexte »."""
    parts = text.split("\n\n")
    if len(parts) == 3:
        return parts[0], parts[1], parts[2]
    return "", text, ""


def rows_from_competition(train_rows: list[dict]) -> list[dict]:
    """Train (lignes publiques complètes) + dev et test des fichiers de la compétition, réunis par row_id."""
    d = COMPETITION_DATA
    rows = {r["id"]: r for r in train_rows}

    def get(rid: str, split: str, domain: str) -> dict:
        if rid not in rows:
            rows[rid] = {"id": rid, "doc": "", "date": "", "domain": domain, "split": split, "sheet": "", "srow": "",
                         "pre": "", "span": "", "post": "", "text": "", "e1": "", "e2": "", "rel_raw": "", "rel": "",
                         "stance_raw": "", "stance": "", "flags": "", "p1": False, "p2": False, "p3": False,
                         "held": False, "spans": []}
        return rows[rid]

    for split in ("dev", "test"):
        name = "dev.csv" if split == "dev" else "test_inputs.csv"
        for f in _read_csv(d / "phase1_direction" / name):
            r = get(f["row_id"], split, f["domain"])
            r.update(pre=f["pre_context"], span=f["span_text"], post=f["post_context"], e1=f["e1_event"],
                     e2=f["e2_event"], rel=f.get("rel_type", ""), p1=True)
        for f in _read_csv(d / "phase2_stance" / name):
            r = get(f["row_id"], split, f["domain"])
            r.update(pre=f["pre_context"], span=f["span_text"], post=f["post_context"], stance=f.get("stance", ""),
                     p2=True)
        for f in _read_csv(d / "phase3_actors" / f"{split}_texts.csv"):
            r = get(f["row_id"], split, f["domain"])
            r.update(text=f["text"], p3=True)
            if not r["span"]:
                r["pre"], r["span"], r["post"] = _blocks_of(f["text"])
        if split == "dev":
            for f in _read_csv(d / "phase3_actors" / "dev_spans.csv"):
                rows[f["row_id"]]["spans"].append([int(f["start"]), int(f["end"])])
    for r in rows.values():
        if not r["text"]:
            r["text"] = "\n\n".join(x for x in (r["pre"], r["span"], r["post"]) if x)
        r["spans"] = sorted(r["spans"])
    return list(rows.values())


def resolve_source(source: str | None = None) -> str:
    source = (source or os.environ.get("LEDGER_DATA", "auto")).lower()
    if source == "auto":
        return "local" if local_available() else "competition" if competition_available() else "public"
    if source not in ("public", "competition", "local"):
        raise ValueError(f"LEDGER_DATA inconnu : {source!r} (auto, public, competition ou local)")
    if source == "local" and not local_available():
        raise FileNotFoundError(f"CSV locaux absents : {LOCAL_ANN} et {LOCAL_ACT}")
    if source == "competition" and not competition_available():
        raise FileNotFoundError(f"Fichiers de la compétition absents : {COMPETITION_DATA}")
    return source


@lru_cache(maxsize=2)
def load_rows(source: str | None = None) -> tuple[list[dict], str]:
    """Renvoie (lignes, source effective)."""
    src = resolve_source(source)
    if src == "local":
        return rows_from_csv(_read_csv(LOCAL_ANN), _read_csv(LOCAL_ACT)), src
    rows = json.loads(PUBLIC_ROWS.read_text(encoding="utf-8"))
    for r in rows:
        r["spans"] = sorted([int(a), int(b)] for a, b in r["spans"])
    if src == "competition":
        return rows_from_competition(rows), src
    return rows, src


def public_only(rows: list[dict]) -> list[dict]:
    """Garde-fou : seules les lignes d'entraînement peuvent quitter la machine."""
    return [r for r in rows if r["split"] == "train"]


def summary(row: dict) -> dict:
    keys = ("id", "doc", "date", "domain", "split", "rel", "stance", "flags", "p1", "p2", "p3", "held", "e1", "e2")
    out = {k: row[k] for k in keys}
    out["excerpt"] = row["span"][:180]
    out["n_spans"] = len(row["spans"])
    return out


def filter_rows(rows: list[dict], *, q: str = "", doc: str = "", split: str = "", phase: str = "",
                rel: str = "", stance: str = "", flag: str = "") -> list[dict]:
    q = q.strip().lower()
    out = []
    for r in rows:
        if doc and r["doc"] != doc:
            continue
        if split and r["split"] != split:
            continue
        if phase == "none":
            if r["p1"] or r["p2"] or r["p3"]:
                continue
        elif phase in ("p1", "p2", "p3") and not r[phase]:
            continue
        if rel and r["rel"] != rel:
            continue
        if stance and (("ILLEGITIMATE" if r["held"] else r["stance"]) != stance):
            continue
        flags = [f for f in r["flags"].split(";") if f]
        if flag == "any" and not flags:
            continue
        if flag and flag != "any" and flag not in flags:
            continue
        if q and q not in f"{r['text']} {r['e1']} {r['e2']} {r['id']}".lower():
            continue
        out.append(r)
    return out
