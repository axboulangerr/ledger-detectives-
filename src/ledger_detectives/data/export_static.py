"""Exporte les données publiques pour le site statique (GitHub Pages).

    python -m ledger_detectives.data.export_static web/public/data

N'écrit que les lignes d'entraînement de la source publique, quelle que soit LEDGER_DATA :
dev, test et leurs étiquettes ne doivent jamais partir sur le site public.
"""
import json
import sys
from pathlib import Path

from ..analysis import stats
from .dataset import load_rows, public_only


def main(out_dir: str) -> None:
    rows, _ = load_rows("public")
    rows = public_only(rows)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "rows.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    (out / "stats.json").write_text(json.dumps(stats.compute(rows, "public"), ensure_ascii=False), encoding="utf-8")
    print(f"{len(rows)} lignes publiques exportées dans {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "web/public/data")
