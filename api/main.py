"""API du site MLOps Ledger Detectives.

    uvicorn api.main:app --reload            # http://127.0.0.1:8000, documentation sur /docs

Sert aussi le site React construit (docs/) à la racine quand il existe.
"""
from __future__ import annotations

import csv
import io
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import stats as stats_mod
from .data import PUBLIC_DATA, ROOT, TASKS, filter_rows, load_rows, local_available, summary
from .models import KINDS, Registry, kinds_for
from .scoring import ScoringError

app = FastAPI(title="Ledger Detectives — API MLOps", version="1.0.0",
              description="Données, statistiques et registre des modèles pour les trois phases.")

DEFAULT_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173,https://axboulangerr.github.io"
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.environ.get("LEDGER_CORS", DEFAULT_ORIGINS).split(",") if o.strip()],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def private_network(request: Request, call_next):
    """Le site public (https) peut joindre l'API locale : Chrome exige cet en-tête (Private Network Access)."""
    response = await call_next(request)
    if request.method == "OPTIONS" and request.headers.get("access-control-request-private-network"):
        response.headers["Access-Control-Allow-Private-Network"] = "true"
    return response


registry = Registry(Path(os.environ.get("LEDGER_MODELS", ROOT / "models")))


def rows_and_source():
    try:
        return load_rows()
    except (FileNotFoundError, ValueError) as e:
        raise HTTPException(500, str(e))


# ------------------------------------------------------------------ état et données

@app.get("/api/health")
def health():
    rows, source = rows_and_source()
    return {"status": "ok", "data_source": source, "rows": len(rows), "local_csv": local_available(),
            "has_dev": any(r["split"] == "dev" for r in rows),
            "has_test_inputs": (PUBLIC_DATA / "phase1_direction" / "test_inputs.csv").exists(),
            "models": len(registry.list())}


@app.get("/api/rows")
def list_rows(q: str = "", doc: str = "", split: str = "", phase: str = "", rel: str = "", stance: str = "",
              flag: str = "", limit: int = Query(200, ge=1, le=5000), offset: int = Query(0, ge=0),
              full: bool = False):
    """Lignes filtrées ; full=true renvoie les lignes complètes (texte, spans) au lieu des résumés."""
    rows, _ = rows_and_source()
    sel = filter_rows(rows, q=q, doc=doc, split=split, phase=phase, rel=rel, stance=stance, flag=flag)
    return {"total": len(rows), "matched": len(sel), "rows": [r if full else summary(r) for r in sel[offset:offset + limit]]}


@app.get("/api/rows/{row_id}")
def get_row(row_id: str):
    rows, _ = rows_and_source()
    for r in rows:
        if r["id"] == row_id:
            return r
    raise HTTPException(404, f"Ligne inconnue : {row_id}")


@app.get("/api/stats")
def get_stats():
    rows, source = rows_and_source()
    return stats_mod.compute(rows, source)


# ------------------------------------------------------------------ tâches et modèles

@app.get("/api/tasks")
def list_tasks():
    active = registry.active()
    return [{"key": t.key, "title": t.title, "short": t.short, "metric": t.metric, "metric_label": t.metric_label,
             "labels": list(t.labels), "kinds": kinds_for(t.key), "active_model": active.get(t.key)}
            for t in TASKS.values()]


class TrainRequest(BaseModel):
    task: str
    kind: str
    name: str | None = Field(default=None, max_length=80)
    params: dict = Field(default_factory=dict)


@app.get("/api/models")
def list_models(task: str | None = None):
    if task and task not in TASKS:
        raise HTTPException(404, f"Tâche inconnue : {task}")
    return registry.list(task)


@app.post("/api/models", status_code=201)
def train_model(req: TrainRequest):
    if req.task not in TASKS:
        raise HTTPException(404, f"Tâche inconnue : {req.task}")
    if req.kind not in KINDS:
        raise HTTPException(422, f"Famille de modèle inconnue : {req.kind}")
    rows, source = rows_and_source()
    try:
        return registry.train(req.task, req.kind, req.params, req.name, rows, source)
    except ValueError as e:
        raise HTTPException(422, str(e))
    except ScoringError as e:
        raise HTTPException(500, f"Le programme de score a échoué : {e}")


def _model_or_404(model_id: str) -> dict:
    m = registry.get(model_id)
    if m is None:
        raise HTTPException(404, f"Modèle inconnu : {model_id}")
    return m


@app.get("/api/models/{model_id}")
def get_model(model_id: str):
    return _model_or_404(model_id)


@app.post("/api/models/{model_id}/promote")
def promote_model(model_id: str):
    _model_or_404(model_id)
    return registry.promote(model_id)


@app.delete("/api/models/{model_id}", status_code=204)
def delete_model(model_id: str):
    _model_or_404(model_id)
    try:
        registry.delete(model_id)
    except PermissionError as e:
        raise HTTPException(409, str(e))


@app.get("/api/models/{model_id}/predictions")
def model_predictions(model_id: str):
    m = _model_or_404(model_id)
    return {"model": model_id, "evaluation": m["evaluation"]["label"], "predictions": registry.predictions(model_id)}


class PredictRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20000, description="Passage (phases 1-2) ou texte complet (phase 3)")
    e1: str = ""
    e2: str = ""
    pre: str = ""
    post: str = ""


def _predict(model_id: str, req: PredictRequest) -> dict:
    m = _model_or_404(model_id)
    row = {"span": req.text, "text": req.text, "e1": req.e1, "e2": req.e2, "pre": req.pre, "post": req.post}
    return {"model": model_id, "task": m["task"], **registry.load(model_id).explain(row)}


@app.post("/api/models/{model_id}/predict")
def predict_with(model_id: str, req: PredictRequest):
    return _predict(model_id, req)


@app.post("/api/tasks/{task}/predict")
def predict_active(task: str, req: PredictRequest):
    if task not in TASKS:
        raise HTTPException(404, f"Tâche inconnue : {task}")
    model_id = registry.active().get(task)
    if not model_id:
        raise HTTPException(409, f"Aucun modèle actif pour {task} : entraînez-en un d'abord.")
    return _predict(model_id, req)


@app.get("/api/models/{model_id}/submission", response_class=PlainTextResponse)
def submission(model_id: str):
    """Fichier predictions_phaseN.csv sur les entrées de test, si competition/public_data est présent."""
    m = _model_or_404(model_id)
    task = TASKS[m["task"]]
    name = "test_texts.csv" if task.is_spans else "test_inputs.csv"
    path = PUBLIC_DATA / task.public_folder / name
    if not path.exists():
        raise HTTPException(409, f"Entrées de test absentes ({path.relative_to(ROOT)}) : "
                                 "reconstruisez le bundle avec data/scripts/make_bundle.py.")
    with open(path, newline="", encoding="utf-8") as f:
        inputs = list(csv.DictReader(f))
    rows = [{"id": r["row_id"], "span": r.get("span_text", ""), "text": r.get("text", ""),
             "pre": r.get("pre_context", ""), "post": r.get("post_context", ""),
             "e1": r.get("e1_event", ""), "e2": r.get("e2_event", "")} for r in inputs]
    model = registry.load(model_id)
    out = io.StringIO()
    w = csv.writer(out)
    if task.is_spans:
        w.writerow(["row_id", "start", "end"])
        for r, spans in zip(rows, model.predict(rows)):
            w.writerows([r["id"], a, b] for a, b in spans)
    else:
        w.writerow(["row_id", task.pred_col])
        w.writerows([r["id"], p] for r, p in zip(rows, model.predict(rows)))
    filename = f"predictions_{task.key}.csv"
    return PlainTextResponse(out.getvalue(), media_type="text/csv",
                             headers={"Content-Disposition": f'attachment; filename="{filename}"'})


# ------------------------------------------------------------------ site construit

SITE = ROOT / "docs"
if (SITE / "index.html").exists() and (SITE / "assets").exists():
    app.mount("/", StaticFiles(directory=SITE, html=True), name="site")
