"""Chargement des lignes annotées et définition des trois tâches.

Deux sources possibles :
- « public » : les 95 lignes d'entraînement publiées (data/public/train_rows.json) ;
- « local »  : les CSV dérivés du classeur (data/v0.1/annotations_v0.1.csv + actors_v0.1.csv),
  qui contiennent aussi dev et test. Ils ne sont jamais publiés.

La variable d'environnement LEDGER_DATA choisit la source : auto (défaut : local si présent), public, local.
"""
from __future__ import annotations

import csv
import json
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC_ROWS = ROOT / "data" / "public" / "train_rows.json"
LOCAL_DIR = ROOT / "data" / "v0.1"
LOCAL_ANN = LOCAL_DIR / "annotations_v0.1.csv"
LOCAL_ACT = LOCAL_DIR / "actors_v0.1.csv"
PUBLIC_DATA = ROOT / "competition" / "public_data"


@dataclass(frozen=True)
class Task:
    key: str
    title: str
    short: str
    metric: str          # clé principale dans scores.json
    metric_label: str
    scorer_dir: str      # competition/tasks/<scorer_dir>/scoring_program/score.py
    public_folder: str   # competition/public_data/<public_folder>
    pred_col: str | None
    labels: tuple[str, ...] = ()

    @property
    def is_spans(self) -> bool:
        return self.pred_col is None


TASKS: dict[str, Task] = {
    "phase1": Task("phase1", "Relation causale", "Cause ou causé par", "rel_macro_f1", "macro-F1",
                   "task1_direction", "phase1_direction", "rel_type", ("CAUSES", "IS_CAUSED_BY")),
    "phase2": Task("phase2", "Stance sur le profit", "Profit légitime ou non annoté", "stance_macro_f1", "macro-F1",
                   "task2_stance", "phase2_stance", "stance", ("LEGITIMATE", "NA")),
    "phase3": Task("phase3", "Spans d'acteurs", "Passages où un acteur apparaît", "span_f1", "F1 de span (IoU ≥ 0,5)",
                   "task3_actors", "phase3_actors", None),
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
    return label_of(task, row) is not None


def _read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def rows_from_csv(ann: list[dict], act: list[dict]) -> list[dict]:
    """Même construction que la visionneuse d'origine (viewer/index.html)."""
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


def resolve_source(source: str | None = None) -> str:
    source = (source or os.environ.get("LEDGER_DATA", "auto")).lower()
    if source == "auto":
        return "local" if local_available() else "public"
    if source not in ("public", "local"):
        raise ValueError(f"LEDGER_DATA inconnu : {source!r} (auto, public ou local)")
    if source == "local" and not local_available():
        raise FileNotFoundError(f"CSV locaux absents : {LOCAL_ANN} et {LOCAL_ACT}")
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
