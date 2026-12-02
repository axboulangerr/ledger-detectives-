# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

React (Vite) pour le front, API Python (FastAPI) pour les données, les statistiques et les modèles.
Déploiement : build statique dans `docs/` pour GitHub Pages, avec les données publiques embarquées ;
quand l'API tourne (en local ou sur un serveur), le site l'utilise et débloque la gestion des modèles.

## Users

- **L'équipe d'étudiants participants** (les auteurs du fork) : ils entraînent, comparent et choisissent
  les modèles utilisés pour chacune des trois phases de la compétition, puis produisent leurs prédictions.
- **Les autres lecteurs** (étudiants, organisateurs, annotateurs) : ils lisent les passages annotés,
  vérifient les étiquettes, les valeurs d'origine et les drapeaux, et consultent les statistiques.

## Product Purpose

Un site MLOps pour la compétition « Les Détectives du Grand Livre » (Ledger Detectives) :
lire les données, en voir les statistiques, et gérer les modèles de chaque tâche
(entraîner, évaluer avec les scorers officiels, comparer, promouvoir le modèle actif, prédire).
Réussite : l'équipe sait à tout moment quel modèle sert chaque phase, avec quel score, et pourquoi.

## Positioning

Les modèles sont évalués par les mêmes programmes de score que Codabench
(`competition/tasks/*/scoring_program/score.py`), et chaque prédiction se lit directement
sur le texte d'archive (1907-1950) qu'elle concerne.

## Operating Context

- Trois tâches : phase 1 relation causale (`CAUSES` / `IS_CAUSED_BY`, macro-F1), phase 2 stance sur le
  profit (`LEGITIMATE` / `NA`, macro-F1), phase 3 spans d'acteurs (offsets de caractères, F1 de span IoU >= 0,5).
- Compétition ouverte du 1er au 10 décembre 2026 sur Codabench ; travail en local sur un portable.
- Les textes sont des assemblées générales d'actionnaires et de la presse française, 1907-1950.

## Capabilities and Constraints

- Données publiques : 95 lignes d'entraînement, 7 documents (extraites de l'ancienne page `docs/index.html`).
  Les ensembles dev et test et leurs étiquettes ne sont pas publics et ne doivent jamais partir sur le site public.
- Si le classeur ou les CSV dérivés (`data/v0.1/`, `competition/public_data/`) existent en local, l'API peut les utiliser ;
  l'export statique pour GitHub Pages n'utilise que les lignes d'entraînement publiques.
- Langue de l'interface : français.
- Dépôt : travail uniquement sur le fork ; le dépôt d'origine (celui de l'enseignante) n'est jamais modifié.

## Brand Commitments

- Nom : « Les Détectives du Grand Livre » / Ledger Detectives. Logo existant : `competition/logo.png`.

## Evidence on Hand

- Lignes annotées publiques : `data/public/train_rows.json` (95 lignes).
- Scorers officiels et baselines : `competition/tasks/*/scoring_program/`, `competition/starting_kit/baselines.py`.
- Aucun score de classement, aucun résultat Codabench : ne pas en inventer.

## Product Principles

1. Le score affiché vient du scorer officiel, et le jeu sur lequel il est calculé est toujours nommé.
2. Le texte d'archive reste lisible : une étiquette ou une prédiction se vérifie sur le passage lui-même.
3. Un seul modèle actif par phase, visible partout.
4. Rien de non public ne quitte la machine.
