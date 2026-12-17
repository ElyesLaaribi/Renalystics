"""Metrics exported by the training notebook. Read as-is, never recomputed."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUTS_DIR = PROJECT_ROOT / "reference" / "notebook_outputs"

METRIC_FILES = {
    "baseline": ("Comparaison initiale (validation croisée)", "baseline_model_comparison.csv"),
    "tuning": ("Réglage des hyperparamètres", "hyperparameter_tuning_results.csv"),
    "test": ("Résultats sur le jeu de test", "final_test_results.csv"),
}


@dataclass(frozen=True)
class MetricTable:
    title: str
    source: str
    frame: pd.DataFrame | None  # None means the file is absent: show "non disponible"


def load_metric_tables(outputs_dir: Path | None = None) -> list[MetricTable]:
    directory = Path(outputs_dir) if outputs_dir is not None else OUTPUTS_DIR
    tables = []
    for title, filename in METRIC_FILES.values():
        path = directory / filename
        try:
            frame = pd.read_csv(path)
        except (OSError, pd.errors.ParserError, pd.errors.EmptyDataError):
            frame = None
        tables.append(MetricTable(title=title, source=f"reference/notebook_outputs/{filename}", frame=frame))
    return tables
