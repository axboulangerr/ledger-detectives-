"""Appel des programmes de score officiels de la compétition (les mêmes que sur Codabench)."""
from __future__ import annotations

import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from ..data.dataset import Task

SCORERS = Path(__file__).resolve().parent / "scorers"


class ScoringError(RuntimeError):
    pass


def scorer_path(task: Task) -> Path:
    return SCORERS / f"{task.scorer}.py"


def _write(path: Path, header: list[str], rows) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def official_score(task: Task, pred, truth, row_ids: list[str] | None = None) -> dict[str, float]:
    """Classification : pred et truth sont des dict row_id -> étiquette.
    Spans : pred et truth sont des listes (row_id, start, end) ; row_ids liste les lignes évaluées."""
    phase_num = task.key[-1]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        res, ref, out = tmp / "res", tmp / "ref", tmp / "out"
        res.mkdir()
        ref.mkdir()
        if task.is_spans:
            _write(res / f"predictions_phase{phase_num}.csv", ["row_id", "start", "end"], pred)
            _write(ref / "test_labels.csv", ["row_id", "start", "end"], truth)
            _write(ref / "test_rows.csv", ["row_id"], [[r] for r in row_ids or []])
        else:
            _write(res / f"predictions_phase{phase_num}.csv", ["row_id", task.pred_col], sorted(pred.items()))
            _write(ref / "test_labels.csv", ["row_id", task.pred_col], sorted(truth.items()))
        proc = subprocess.run([sys.executable, "-I", str(scorer_path(task)), str(res), str(ref), str(out)],
                              capture_output=True, text=True, timeout=120)
        if proc.returncode != 0:
            raise ScoringError((proc.stderr or proc.stdout).strip() or f"code {proc.returncode}")
        return json.loads((out / "scores.json").read_text())
