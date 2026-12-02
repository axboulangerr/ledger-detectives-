import pytest

from src.data import DATA, TASKS, rows_for
from src.evaluate import evaluate_dev

pytestmark = pytest.mark.skipif(not DATA.exists(), reason="data/public_data absent")


def test_splits_per_phase():
    sizes = {k: [len(rows_for(t, s)) for s in ("train", "dev", "test")] for k, t in TASKS.items()}
    assert sizes == {"phase1": [59, 14, 19], "phase2": [77, 29, 23], "phase3": [74, 28, 20]}
    assert all(not r["rel"] and not r["stance"] and not r["spans"] for t in TASKS.values() for r in rows_for(t, "test"))


def test_evaluate_dev_perfect_predictions(tmp_path):
    dev = rows_for(TASKS["phase2"], "dev")
    path = tmp_path / "predictions_phase2.csv"
    path.write_text("row_id,stance\n" + "".join(f"{r['id']},{r['stance']}\n" for r in dev))
    assert evaluate_dev("phase2", path)["stance_macro_f1"] == 1.0


def test_evaluate_phase2_writes_csv(tmp_path):
    from src.evaluate import run
    results = run(["phase2"], tmp_path)
    model = next(r for r in results if r["modele"] == "modèle")
    baseline = next(r for r in results if r["modele"] != "modèle")
    assert model["score"] > baseline["score"]
    assert (tmp_path / "dev_scores.csv").exists() and (tmp_path / "dev" / "phase2_details.csv").exists()
    sub = (tmp_path / "submission" / "predictions_phase2.csv").read_text().splitlines()
    assert sub[0] == "row_id,stance" and len(sub) == 1 + 23
