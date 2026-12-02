"""Évaluation locale sur le jeu de développement (étiquettes fournies), sans Codabench.

    python evaluate_dev.py phase1 mes_predictions.csv ../public_data

Le fichier de prédictions doit couvrir les row_id de dev.csv (phases 1-2) ou de dev_texts.csv
(phase 3), avec les mêmes colonnes que pour une soumission. Le score est calculé par le même
programme que sur Codabench. Les étiquettes de test ne sont pas publiques : ce score est donc
celui du jeu de développement, pas celui du classement.
"""
import csv
import subprocess
import sys
import tempfile
from pathlib import Path

phase, preds, data = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
cfg = {"phase1": ("task1_direction", "phase1_direction", "rel_type"),
       "phase2": ("task2_stance", "phase2_stance", "stance"),
       "phase3": ("task3_actors", "phase3_actors", None)}
task, folder, col = cfg[phase]
here = Path(__file__).resolve().parent
scorer = here / "scorers" / f"{task}.py"  # copie du programme de score de Codabench, fournie dans le kit
if not scorer.exists():  # dépôt complet : on utilise directement le programme de la compétition
    scorer = here.parent / "tasks" / task / "scoring_program" / "score.py"
rows = lambda p: list(csv.DictReader(open(p, newline="", encoding="utf-8")))
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    (t / "res").mkdir(); (t / "ref").mkdir()
    (t / "res" / f"predictions_{phase}.csv").write_bytes(preds.read_bytes())
    if col:
        dev = rows(data / folder / "dev.csv")
        with open(t / "ref" / "test_labels.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["row_id", col]); w.writerows([r["row_id"], r[col]] for r in dev)
    else:
        spans = rows(data / folder / "dev_spans.csv")
        with open(t / "ref" / "test_labels.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["row_id", "start", "end"]); w.writerows([r["row_id"], r["start"], r["end"]] for r in spans)
        with open(t / "ref" / "test_rows.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["row_id"]); w.writerows([r["row_id"]] for r in rows(data / folder / "dev_texts.csv"))
    sys.exit(subprocess.call([sys.executable, "-I", str(scorer), str(t / "res"), str(t / "ref"), str(t / "out")]))
