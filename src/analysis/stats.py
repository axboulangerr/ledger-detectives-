"""Statistiques descriptives sur les lignes annotées (mêmes chiffres en API et dans l'export statique)."""
from __future__ import annotations

from collections import Counter
from statistics import mean, median

from ..data.dataset import TASKS, in_task, label_of


def _dist(values) -> list[dict]:
    c = Counter(values)
    total = sum(c.values()) or 1
    return [{"value": k, "count": n, "share": n / total} for k, n in c.most_common()]


def _lengths(values: list[int]) -> dict:
    if not values:
        return {"n": 0, "mean": 0, "median": 0, "min": 0, "max": 0}
    return {"n": len(values), "mean": round(mean(values), 1), "median": median(values),
            "min": min(values), "max": max(values)}


def _histogram(values: list[int], edges: list[int]) -> list[dict]:
    bins = []
    for lo, hi in zip(edges, edges[1:] + [None]):
        n = sum(1 for v in values if v >= lo and (hi is None or v < hi))
        bins.append({"from": lo, "to": hi, "count": n})
    return bins


def compute(rows: list[dict], source: str) -> dict:
    docs: dict[str, dict] = {}
    for r in rows:
        d = docs.setdefault(r["doc"], {"doc": r["doc"], "date": r["date"], "domain": r["domain"], "rows": 0,
                                       "p1": 0, "p2": 0, "p3": 0, "spans": 0})
        d["rows"] += 1
        d["spans"] += len(r["spans"])
        for p in ("p1", "p2", "p3"):
            d[p] += int(bool(r[p]))

    tasks = {}
    for key, task in TASKS.items():
        sel = [r for r in rows if in_task(task, r)]
        entry = {"title": task.title, "metric": task.metric_label, "rows": len(sel),
                 "by_split": _dist(r["split"] for r in sel)}
        if task.is_spans:
            per_row = [len(r["spans"]) for r in sel]
            entry["spans"] = sum(per_row)
            entry["spans_per_row"] = _dist(per_row)
            entry["span_length"] = _lengths([b - a for r in sel for a, b in r["spans"]])
            entry["rows_without_span"] = sum(1 for n in per_row if n == 0)
            covered = [sum(b - a for a, b in r["spans"]) / max(len(r["text"]), 1) for r in sel]
            entry["coverage_mean"] = round(mean(covered), 4) if covered else 0
        else:
            entry["labels"] = _dist(label_of(task, r) for r in sel)
        tasks[key] = entry

    rel_by_event = Counter((r["e1"] or "—", r["e2"] or "—", r["rel"]) for r in rows if r["p1"] and r["rel"])
    flags = Counter(f for r in rows for f in r["flags"].split(";") if f)
    years = Counter(r["date"][:4] for r in rows if r["date"])
    crossing = Counter((r["rel"] or "hors phase 1", ("ILLEGITIMATE" if r["held"] else r["stance"]) or "—")
                       for r in rows)

    return {
        "source": source,
        "totals": {"rows": len(rows), "documents": len(docs),
                   "spans": sum(len(r["spans"]) for r in rows),
                   "in_no_phase": sum(1 for r in rows if not (r["p1"] or r["p2"] or r["p3"]))},
        "splits": _dist(r["split"] for r in rows),
        "domains": _dist(r["domain"] for r in rows),
        "years": [{"value": y, "count": n} for y, n in sorted(years.items())],
        "documents": sorted(docs.values(), key=lambda d: d["date"]),
        "tasks": tasks,
        "flags": [{"value": k, "count": n} for k, n in flags.most_common()],
        "events": [{"e1": a, "e2": b, "rel": c, "count": n} for (a, b, c), n in rel_by_event.most_common(12)],
        "relation_x_stance": [{"rel": a, "stance": b, "count": n} for (a, b), n in sorted(crossing.items())],
        "text_length": _lengths([len(r["text"]) for r in rows]),
        "passage_length": _lengths([len(r["span"]) for r in rows]),
        "passage_histogram": _histogram([len(r["span"]) for r in rows], [0, 200, 400, 600, 800, 1000, 1500]),
    }
