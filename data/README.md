# Données

| Dossier | Contenu | Versionné |
|---|---|---|
| `raw/` | Classeur source d'annotation `ANR.xlsx`, à déposer à la main. Jamais modifié. | non |
| `processed/` | Tables normalisées produites par `make dataset` : `annotations_v0.1.csv`, `actors_v0.1.csv`. Contiennent dev et test. | non |
| `public/` | `train_rows.json` : les 95 lignes d'entraînement publiables (7 documents). Source du site public. | oui |

Le pipeline : `data/raw/ANR.xlsx` → `make dataset` → `data/processed/` (lu par l'API) ; `data/public/` → `make web` → site public.
Les étiquettes de test ne quittent jamais `data/processed/`, ignoré par git.

## `public/train_rows.json`

Une entrée par passage annoté.

| Champ | Type | Description |
|---|---|---|
| `id` | texte | Identifiant de ligne (`R0001`…) |
| `doc`, `date`, `domain` | texte | Document source, date (AAAA-MM-JJ), `GA` (assemblée générale) ou `PRESSE` |
| `split` | texte | `train` uniquement dans les données publiques |
| `pre`, `span`, `post` | texte | Contexte avant, passage annoté, contexte après |
| `text` | texte | Texte complet dans lequel sont exprimés les offsets des spans |
| `e1`, `e2` | texte | Événements reliés (phase 1), ex. `PERTE` → `REVOLTE` |
| `rel_raw`, `rel` | texte | Relation d'origine et normalisée : `CAUSES` / `IS_CAUSED_BY` |
| `stance_raw`, `stance` | texte | Position d'origine et normalisée : `LEGITIMATE` / `NA` |
| `flags` | texte | Drapeaux de normalisation séparés par `;` (`rel_type_not_v2`, `stance_unmappable`, `window_not_span`) |
| `p1`, `p2`, `p3` | booléen | La ligne sert à la phase 1, 2, 3 |
| `held` | booléen | Stance `ILLEGITIMATE` mise de côté (hors phase 2) |
| `spans` | liste | Spans d'acteurs `[début, fin)` dans `text` (phase 3) |

Pour la définition exacte des tâches et des métriques, voir le guide étudiant (`docs/student-guide/`) et les programmes de score
(`src/ledger_detectives/evaluation/scorers/`).
