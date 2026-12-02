# Ledger Detectives

A three-phase student competition on French business texts (shareholder meetings and press, 1907-1950), hosted on [Codabench](https://www.codabench.org/competitions/18766/) (open 1-10 December 2026; students choose which phases to do). The passages come from a research annotation project.

| Phase | Task | Metric |
|---|---|---|
| 1 | Cause or caused-by (`CAUSES` / `IS_CAUSED_BY`) | macro-F1 |
| 2 | Profit stance (`LEGITIMATE` / `NA`) | macro-F1 |
| 3 | Actor evidence spans (character offsets) | span F1 (IoU >= 0.5) |

The competition itself is in French.

## Repository layout

```
competition/   Codabench bundle (competition.yaml, pages, scoring programs, starting kit)
data/          data processing: scripts that build the dataset and the bundle
viewer/        HTML browser for the data and annotations (index.html loads your local CSV files)
docs/          student guide (LaTeX / Overleaf), public data site (docs/index.html)
```

## What is not in this repository

The corpus data, the derived tables and the hidden test labels are **not** committed (see `.gitignore`):
`data/v0.1/`, `competition/public_data/`, `competition/tasks/*/input_data/`, `competition/tasks/*/reference_data/`,
and the generated `viewer/viewer-local.html` (embeds all rows). Keeping them out stops participants from reading the test answers here.
The code is complete: with the source workbook you can rebuild everything.

## Rebuilding

Needs Python 3.10+ with `openpyxl` and `Pillow` (logo only); the baselines also need `pandas` and `scikit-learn`.

```sh
# 1. place the source workbook at data/v0.1/raw/ANR.xlsx
python3 -I data/scripts/build_dataset.py data/v0.1   # normalised tables + split
python3 -I data/scripts/make_bundle.py               # competition files + dist/bundle.zip
python3 -I viewer/make_viewer.py                     # optional: viewer/viewer-local.html
python3 -I data/scripts/make_logo.py                 # optional: competition/logo.png
```

Then upload `dist/bundle.zip` in Codabench (Benchmarks > Management > Upload).

## Site MLOps (React + API Python)

Le site `docs/` (React, sources dans `web/`) présente le bilan des modèles de chaque phase, le registre des modèles,
les données annotées et leurs statistiques. Sur GitHub Pages il fonctionne seul avec les 95 lignes d'entraînement publiques ;
quand l'API tourne, il s'y connecte et permet d'entraîner, d'évaluer, de comparer et de promouvoir des modèles.

```sh
# API (Python 3.10+) : données, statistiques, registre des modèles ; sert aussi le site construit
python3 -m venv .venv && .venv/bin/pip install -r requirements-api.txt
.venv/bin/uvicorn api.main:app            # http://127.0.0.1:8000 (site), /docs (documentation de l'API)

# Front (Node 20) : développement et build vers docs/
cd web && npm install
npm run data                              # exporte les lignes publiques dans web/public/data
npm run dev                               # http://localhost:5173
npm run build                             # écrit docs/index.html, docs/assets, docs/data

# Tests de l'API
.venv/bin/pip install -r requirements-dev.txt && .venv/bin/python -m pytest -q
```

- **Évaluation** : chaque modèle est scoré par le programme de score officiel (`competition/tasks/*/scoring_program/score.py`),
  sur le jeu dev s'il est présent en local, sinon en validation croisée à 5 plis sur l'entraînement public.
- **Registre** : `models/` (non versionné) ; un seul modèle actif par phase, le premier entraîné l'est d'office.
- **Données** : `LEDGER_DATA=auto|public|local` (auto : les CSV de `data/v0.1/` s'ils existent). L'export statique
  (`python -m api.export_static`) n'écrit que les lignes d'entraînement publiques, quelle que soit la source.
- **Principales routes** : `GET /api/rows`, `GET /api/stats`, `GET /api/tasks`, `GET|POST /api/models`,
  `POST /api/models/{id}/promote`, `DELETE /api/models/{id}`, `POST /api/tasks/{phase}/predict`,
  `GET /api/models/{id}/submission` (fichier de soumission, si `competition/public_data` existe).
- **Depuis le site public** : l'indicateur en haut à droite permet de saisir l'adresse de l'API locale. Chrome l'accepte ;
  Safari bloque les appels d'une page https vers `http://127.0.0.1` : utilisez alors le site servi par l'API.

## Viewer

**Website:** `docs/index.html` is a public GitHub Pages site (Settings → Pages → branch `main`, folder `/docs`) with the training rows only, at https://emanuelaboros.github.io/ledger-detectives/. Dev and test rows and labels are not on it; the source sheet and row are removed. Some training rows include neighbouring text as context, so passages that also appear as test inputs can be visible there; their labels are not.

Open `viewer/index.html` in a browser and select `data/v0.1/annotations_v0.1.csv` and `data/v0.1/actors_v0.1.csv`; nothing is uploaded anywhere. `make_viewer.py` also writes `viewer/viewer-local.html` with the data embedded (gitignored).

## Scoring and baselines

Each phase has a standard-library scorer in `competition/tasks/*/scoring_program/score.py`.
`competition/starting_kit/baselines.py` has one baseline per phase.

## If Codabench is unavailable

Everything students need is in this repository except the hidden test labels:

- **Training data:** browse it at https://emanuelaboros.github.io/ledger-detectives/. The labelled train/dev files are in the competition bundle's `public_data/` (shared with students).
- **Baselines:** `python3 -I competition/starting_kit/baselines.py phase1|phase2|phase3 <public_data> predictions_phaseN.csv`.
- **Local scoring on the dev set:** `python3 -I competition/starting_kit/evaluate_dev.py phaseN <your_dev_predictions.csv> <public_data>` runs the same scoring program as Codabench on the dev labels. Predictions must cover the dev rows (`dev.csv`, or `dev_texts.csv` for phase 3), with the same columns as a submission.
- **Test predictions:** if the site stays down, students send `predictions_phase1.csv`, `predictions_phase2.csv` and/or `predictions_phase3.csv` to the instructor, who scores them with the scoring programs in `competition/tasks/*/scoring_program/` against the hidden labels.

## Licence

MIT, see `LICENSE`. The licence covers the code only; the corpus and its annotations are not included and are not covered by it.
