# Les Détectives du Grand Livre : commandes du projet (make help)
PY ?= .venv/bin/python
NPM ?= npm --prefix web

.PHONY: help install dataset bundle static web api test logo clean

help:            ## Liste les commandes
	@grep -E '^[a-z]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-9s %s\n", $$1, $$2}'

install:         ## Crée .venv, installe le paquet (API + dev) et le front
	python3 -m venv .venv
	$(PY) -m pip install -q -e ".[dev,data]"
	$(NPM) install

dataset:         ## data/raw/ANR.xlsx -> data/processed/*.csv (tables normalisées + split)
	$(PY) -m ledger_detectives.data.build_dataset

bundle:          ## data/processed -> competition/ + dist/bundle.zip (Codabench)
	$(PY) -m ledger_detectives.data.make_bundle

static:          ## Exporte les lignes publiques pour le front (web/public/data)
	$(PY) -m ledger_detectives.data.export_static web/public/data

web: static      ## Construit le site dans docs/ (GitHub Pages)
	$(NPM) run build

api:             ## Lance l'API et le site construit sur http://127.0.0.1:8000
	$(PY) -m uvicorn ledger_detectives.api.main:app --reload

test:            ## Tests de l'API et du paquet
	$(PY) -m pytest

logo:            ## Redessine competition/logo.png
	$(PY) scripts/make_logo.py

clean:           ## Supprime les caches et artefacts locaux (pas les données ni les modèles)
	rm -rf .pytest_cache dist src/*.egg-info
	find . -name __pycache__ -type d -prune -not -path './web/node_modules/*' -exec rm -rf {} +
