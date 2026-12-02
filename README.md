# Les Détectives du Grand Livre (Ledger Detectives)

Trois tâches de TAL sur des textes d'affaires français (assemblées générales d'actionnaires et presse, 1907-1950), issues de la
compétition étudiante [Codabench](https://www.codabench.org/competitions/18766/). Ce dépôt contient la construction des données
et un tableau de bord MLOps (site React + API Python) pour entraîner, évaluer et choisir le modèle de chaque phase.

| Phase | Tâche | Métrique |
|---|---|---|
| 1 | Relation causale (`CAUSES` / `IS_CAUSED_BY`) | macro-F1 |
| 2 | Stance sur le profit (`LEGITIMATE` / `NA`) | macro-F1 |
| 3 | Spans d'acteurs (offsets de caractères) | F1 de span (IoU ≥ 0,5) |

## Organisation du dépôt

```
data/
  raw/                 classeur source ANR.xlsx (non versionné)
  processed/           tables normalisées produites par `make dataset` (non versionnées)
  public/              95 lignes d'entraînement publiables (train_rows.json)
  README.md            dictionnaire des données
src/ledger_detectives/ paquet Python
  paths.py             tous les chemins du projet
  data/                chargement (dataset), construction depuis le classeur (build_dataset), export du site
  analysis/            statistiques descriptives
  evaluation/          programmes de score officiels de la compétition (scorers/) et leur appel
  models/              familles de modèles, entraînement, évaluation, registre
  api/                 API FastAPI (sert aussi le site construit)
web/                   tableau de bord React (Vite), construit dans docs/
docs/                  site publié sur GitHub Pages, guide étudiant (LaTeX + PDF), slides
references/            PRODUCT.md (produit) et DESIGN.md (système visuel du site)
tests/                 tests de l'API et du paquet
models/                registre local des modèles entraînés (non versionné)
```

## Démarrage

Python 3.10+ et Node 20.

```sh
make install        # .venv, paquet Python (API + outils de données), dépendances du front
make api            # API + tableau de bord sur http://127.0.0.1:8000 (documentation de l'API : /docs)
make test           # tests
make help           # toutes les commandes
```

Pour développer le front avec rechargement à chaud : `make static` puis `npm --prefix web run dev` (http://localhost:5173, qui se connecte à l'API locale).

## Le tableau de bord

- **Tableau de bord** : modèle actif et score de chaque phase, alerte quand un modèle du registre fait mieux, derniers entraînements, état des données.
- **Modèles** : registre complet ; entraîner (5 familles, dont les baselines officielles), comparer à l'actif, promouvoir, supprimer, télécharger un fichier de soumission.
- **Données** : passages d'archive filtrables, avec étiquettes, spans d'acteurs et prédictions des modèles actifs.
- **Statistiques** et **Essai** (prédire avec le modèle actif d'une phase).

Chaque score vient du programme de score officiel de la compétition (`src/ledger_detectives/evaluation/scorers/`) : sur le jeu dev quand
`data/processed/` existe, sinon en validation croisée à 5 plis sur les lignes d'entraînement publiques.
Sur GitHub Pages (Settings → Pages → branche `main`, dossier `/docs`), le site fonctionne seul avec les données publiques ;
la gestion des modèles demande l'API locale (Chrome accepte qu'une page publique l'appelle ; Safari non).

## Reconstruire les données

```sh
# déposer le classeur source dans data/raw/ANR.xlsx
make dataset        # data/processed/annotations_v0.1.csv + actors_v0.1.csv (split partagé par les trois phases)
make web            # export des lignes publiques + build du site dans docs/
```

Avec `data/processed/`, l'API évalue sur le jeu dev et la page d'un modèle propose son fichier `predictions_phaseN.csv`
sur les lignes de test. `LEDGER_DATA=auto|public|local` choisit la source de l'API (auto : `data/processed/` si présent). L'export du site
n'écrit jamais que les lignes d'entraînement publiques.

## Ce qui n'est pas versionné

Le corpus, les tables dérivées et les étiquettes de test (`data/raw/`, `data/processed/`) ne sont pas dans ce dépôt, pour que
les réponses du test ne soient jamais publiques. Avec le classeur source, tout se reconstruit.

## Licence

MIT, voir `LICENSE`. La licence couvre le code ; le corpus et ses annotations ne sont pas inclus et n'en relèvent pas.
