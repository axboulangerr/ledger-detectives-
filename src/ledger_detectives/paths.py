"""Chemins du projet, définis à un seul endroit.

La racine est le dossier du dépôt (deux niveaux au-dessus de src/ledger_detectives/) ;
la variable d'environnement LEDGER_ROOT permet de la déplacer (tests, déploiement).
"""
import os
from pathlib import Path

ROOT = Path(os.environ.get("LEDGER_ROOT", Path(__file__).resolve().parents[2]))

DATA = ROOT / "data"
RAW = DATA / "raw"                      # classeur source ANR.xlsx (jamais versionné, jamais modifié)
PROCESSED = DATA / "processed"          # tables normalisées produites par build_dataset (non versionnées)
PUBLIC = DATA / "public"                # lignes d'entraînement publiables (versionnées)

RAW_WORKBOOK = RAW / "ANR.xlsx"
ANNOTATIONS = PROCESSED / "annotations_v0.1.csv"
ACTORS = PROCESSED / "actors_v0.1.csv"
PUBLIC_ROWS = PUBLIC / "train_rows.json"

COMPETITION = ROOT / "competition"      # bundle Codabench (structure imposée par Codabench)
PUBLIC_DATA = COMPETITION / "public_data"
DIST = ROOT / "dist"                    # bundle.zip à téléverser sur Codabench

MODELS = Path(os.environ.get("LEDGER_MODELS", ROOT / "models"))  # registre local des modèles
SITE = ROOT / "docs"                    # site construit (GitHub Pages)
