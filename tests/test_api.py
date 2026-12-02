import json
import os
import tempfile

os.environ["LEDGER_MODELS"] = tempfile.mkdtemp(prefix="ledger-models-")
os.environ["LEDGER_DATA"] = "public"

from fastapi.testclient import TestClient  # noqa: E402

from src.data.export_static import main as export_static  # noqa: E402
from src.api.main import app  # noqa: E402

client = TestClient(app)


def test_health_and_rows():
    h = client.get("/api/health").json()
    assert h["data_source"] == "public" and h["rows"] == 95
    page = client.get("/api/rows", params={"phase": "p1", "rel": "CAUSES"}).json()
    assert page["matched"] == 42 and all(r["rel"] == "CAUSES" for r in page["rows"])
    one = client.get(f"/api/rows/{page['rows'][0]['id']}").json()
    assert "text" in one and "spans" in one
    assert client.get("/api/rows/NOPE").status_code == 404


def test_stats():
    s = client.get("/api/stats").json()
    assert s["totals"] == {"rows": 95, "documents": 7, "spans": s["totals"]["spans"], "in_no_phase": s["totals"]["in_no_phase"]}
    assert {l["value"] for l in s["tasks"]["phase1"]["labels"]} == {"CAUSES", "IS_CAUSED_BY"}
    assert s["tasks"]["phase2"]["rows"] == sum(l["count"] for l in s["tasks"]["phase2"]["labels"])


def test_model_lifecycle():
    first = client.post("/api/models", json={"task": "phase1", "kind": "tfidf_logreg"})
    assert first.status_code == 201, first.text
    first = first.json()
    assert first["active"] and first["evaluation"]["set"] == "cv5"
    assert 0 <= first["evaluation"]["main"] <= 1

    second = client.post("/api/models", json={"task": "phase1", "kind": "majority", "name": "Plancher"}).json()
    assert not second["active"] and second["name"] == "Plancher"
    assert client.delete(f"/api/models/{first['id']}").status_code == 409  # actif : protégé

    assert client.post(f"/api/models/{second['id']}/promote").json()["active"]
    tasks = {t["key"]: t for t in client.get("/api/tasks").json()}
    assert tasks["phase1"]["active_model"] == second["id"]
    assert client.delete(f"/api/models/{first['id']}").status_code == 204
    assert client.get(f"/api/models/{first['id']}").status_code == 404

    pred = client.post("/api/tasks/phase1/predict", json={"text": "La perte provient de la révolte."}).json()
    assert pred["label"] in ("CAUSES", "IS_CAUSED_BY")
    preds = client.get(f"/api/models/{second['id']}/predictions").json()["predictions"]
    assert len(preds) == 59
    # données publiques : aucune ligne de test, donc pas de fichier de soumission
    assert client.get(f"/api/models/{second['id']}/submission").status_code == 409


def test_spans_model_and_validation():
    m = client.post("/api/models", json={"task": "phase3", "kind": "gazetteer", "params": {"min_length": 5}}).json()
    assert m["params"] == {"min_length": 5, "with_capitalized": True}
    out = client.post(f"/api/models/{m['id']}/predict", json={"text": "Le Conseil d'Administration de la Société."}).json()
    assert all(s["text"] for s in out["spans"])
    bad = client.post("/api/models", json={"task": "phase3", "kind": "tfidf_logreg"})
    assert bad.status_code == 422
    bad = client.post("/api/models", json={"task": "phase1", "kind": "tfidf_logreg", "params": {"C": -1}})
    assert bad.status_code == 422


def test_static_export_is_train_only(tmp_path):
    export_static(str(tmp_path))
    rows = json.loads((tmp_path / "rows.json").read_text())
    assert len(rows) == 95 and {r["split"] for r in rows} == {"train"}
    assert json.loads((tmp_path / "stats.json").read_text())["source"] == "public"


def test_phase1_direction_model():
    m = client.post("/api/models", json={"task": "phase1", "kind": "direction"}).json()
    assert m["params"]["C"] == 3.0 and 0 <= m["evaluation"]["main"] <= 1
    back = {"text": "La perte de l'exercice est due à la révolte des indigènes.", "e1": "PERTE", "e2": "REVOLTE"}
    fwd = {"text": "La révolte des indigènes a entraîné une lourde perte.", "e1": "REVOLTE", "e2": "PERTE"}
    assert client.post(f"/api/models/{m['id']}/predict", json=back).json()["label"] == "IS_CAUSED_BY"
    assert client.post(f"/api/models/{m['id']}/predict", json=fwd).json()["label"] == "CAUSES"


def test_phase1_direction_nli_model():
    import pytest
    from src.models import nli
    if not nli.available():
        pytest.skip("torch/transformers absents (pip install -e '.[nlp]')")
    m = client.post("/api/models", json={"task": "phase1", "kind": "direction_nli"}).json()
    assert m["kind"] == "direction_nli" and 0 <= m["evaluation"]["main"] <= 1
    back = {"text": "La perte de l'exercice est due à la révolte des indigènes.", "e1": "PERTE", "e2": "REVOLTE"}
    assert client.post(f"/api/models/{m['id']}/predict", json=back).json()["label"] == "IS_CAUSED_BY"


def test_phase2_stance_context_model():
    m = client.post("/api/models", json={"task": "phase2", "kind": "stance_context"}).json()
    assert m["kind"] == "stance_context" and m["evaluation"]["set"] == "cv5"
    assert "groupés" in m["evaluation"]["label"] and 0 <= m["evaluation"]["main"] <= 1
    out = client.post(f"/api/models/{m['id']}/predict", json={"text": "Le dividende a été maintenu à 100 francs."}).json()
    assert out["label"] in ("LEGITIMATE", "NA") and set(out["probabilities"]) == {"LEGITIMATE", "NA"}


def test_phase2_stance_encoder_model():
    import pytest
    from src.models import nli
    if not nli.available():
        pytest.skip("torch/transformers absents (pip install -e '.[nlp]')")
    m = client.post("/api/models", json={"task": "phase2", "kind": "stance_encoder"}).json()
    assert m["kind"] == "stance_encoder" and 0 <= m["evaluation"]["main"] <= 1
    out = client.post(f"/api/models/{m['id']}/predict", json={"text": "Le dividende a été maintenu à 100 francs."}).json()
    assert out["label"] in ("LEGITIMATE", "NA")


def test_phase3_actor_spans_model():
    import pytest
    from src.models.phase3 import spacy_available
    if not spacy_available():
        pytest.skip("spaCy ou fr_core_news_md absent")
    m = client.post("/api/models", json={"task": "phase3", "kind": "actor_spans"}).json()
    assert m["kind"] == "actor_spans" and m["params"] == {"C": 0.3, "threshold": 0.7, "max_spans": 3}
    assert 0 <= m["evaluation"]["main"] <= 1
    text = "Le Conseil d'administration de notre Société a décidé de maintenir le dividende malgré la crise."
    out = client.post(f"/api/models/{m['id']}/predict", json={"text": text}).json()
    assert len(out["spans"]) <= 3 and all(text[s["start"]:s["end"]] == s["text"] for s in out["spans"])


def test_evaluate_dev_exports_csv(tmp_path):
    from src.analysis.evaluate_dev import main as evaluate
    client.post("/api/models", json={"task": "phase1", "kind": "majority"})
    assert evaluate(["--all", "--phase", "phase1", "--out", str(tmp_path)]) == 0
    summary = (tmp_path / "summary.csv").read_text().splitlines()
    assert summary[0].startswith("phase,modele,nom,famille,actif,evaluation,lignes,score") and len(summary) > 1
    assert list((tmp_path / "phase1").glob("*_predictions.csv")) and list((tmp_path / "phase1").glob("*_details.csv"))
    # fichier externe : pas de jeu dev dans les données publiques
    assert evaluate(["--phase", "phase1", "--predictions", str(next((tmp_path / "phase1").glob("*_predictions.csv"))),
                     "--out", str(tmp_path)]) == 1


def test_competition_source_merges_phases():
    import pytest
    from src.data.dataset import TASKS, competition_available, in_task, load_rows
    if not competition_available():
        pytest.skip("src/data/public_data absent")
    rows, src = load_rows("competition")
    assert src == "competition"
    train = [r for r in rows if r["split"] == "train"]
    assert len(train) == 95 and any(r["split"] == "dev" for r in rows) and any(r["split"] == "test" for r in rows)
    for task in TASKS.values():
        test = [r for r in rows if r["split"] == "test" and in_task(task, r)]
        assert test and all(not r["spans"] and not r["rel"] and not r["stance"] for r in test)
