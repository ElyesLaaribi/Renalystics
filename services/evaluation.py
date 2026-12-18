"""Offline evaluation helpers: dataset loading, metrics and perturbation checks.

The deployed pipeline was refit on every labelled record (notebook cell 42), so
metrics computed here on the UCI file are resubstitution figures on data the
model has already seen. They are not test-set performance. The honest test-set
figures are the notebook outputs read by services.model_info.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from config.fields import FIELDS

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ARFF_PATH = PROJECT_ROOT / "reference" / "chronic_kidney_disease.arff"

NUMERIC_FIELDS = [name for name, spec in FIELDS.items() if spec.kind == "number"]
ORDINAL_FIELDS = ("sg", "al", "su")


@dataclass(frozen=True)
class Dataset:
    features: pd.DataFrame
    target: pd.Series  # 1 = CKD, 0 = NOT CKD
    skipped_lines: list[int]


def load_uci_arff(path: Path | None = None, columns: list[str] | None = None) -> Dataset:
    """Parse the UCI ARFF file. Malformed rows are skipped and reported, not repaired."""

    source = Path(path) if path is not None else ARFF_PATH
    columns = list(columns) if columns is not None else list(FIELDS)
    expected = len(columns) + 1
    rows, labels, skipped = [], [], []
    in_data = False
    for number, line in enumerate(source.read_text(encoding="utf-8").splitlines(), start=1):
        text = line.strip()
        if not text or text.startswith("%"):
            continue
        if text.lower().startswith("@data"):
            in_data = True
            continue
        if not in_data:
            continue
        parts = [part.strip() for part in text.split(",")]
        if len(parts) != expected:
            skipped.append(number)
            continue
        label = parts[-1].lower()
        if label not in {"ckd", "notckd"}:
            skipped.append(number)
            continue
        rows.append([np.nan if value in {"?", ""} else value for value in parts[:-1]])
        labels.append(1 if label == "ckd" else 0)

    frame = pd.DataFrame(rows, columns=columns)
    for column in NUMERIC_FIELDS + list(ORDINAL_FIELDS):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return Dataset(features=frame, target=pd.Series(labels, name="target"), skipped_lines=skipped)


def classification_metrics(y_true, y_pred, y_score) -> dict:
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision_ckd": precision_score(y_true, y_pred, pos_label=1, zero_division=0),
        "recall_ckd": recall_score(y_true, y_pred, pos_label=1, zero_division=0),
        "f1_ckd": f1_score(y_true, y_pred, pos_label=1, zero_division=0),
        "roc_auc": roc_auc_score(y_true, y_score) if len(set(y_true)) == 2 else float("nan"),
        "true_negatives": int(tn),
        "false_positives": int(fp),
        "false_negatives": int(fn),
        "true_positives": int(tp),
    }


def perturb_numeric(frame: pd.DataFrame, relative: float, rng: np.random.Generator) -> pd.DataFrame:
    """Multiply each observed continuous value by a random factor in [1-relative, 1+relative].

    Ordinal fields (sg, al, su) and categorical fields are left unchanged.
    Missing values stay missing.
    """

    noisy = frame.copy()
    for column in NUMERIC_FIELDS:
        factors = rng.uniform(1.0 - relative, 1.0 + relative, size=len(noisy))
        noisy[column] = noisy[column] * factors
    return noisy


def flip_rate(pipeline, frame: pd.DataFrame, relative: float, repeats: int, seed: int = 0) -> dict:
    """Share of records whose predicted class changes under small numeric noise."""

    rng = np.random.default_rng(seed)
    base_class = pipeline.predict(frame)
    base_proba = pipeline.predict_proba(frame)[:, list(pipeline.classes_).index(1)]
    flipped_any = np.zeros(len(frame), dtype=bool)
    max_shift = np.zeros(len(frame))
    total_flips = 0
    for _ in range(repeats):
        noisy = perturb_numeric(frame, relative, rng)
        noisy_class = pipeline.predict(noisy)
        noisy_proba = pipeline.predict_proba(noisy)[:, list(pipeline.classes_).index(1)]
        changed = noisy_class != base_class
        flipped_any |= changed
        total_flips += int(changed.sum())
        max_shift = np.maximum(max_shift, np.abs(noisy_proba - base_proba))
    return {
        "relative_noise": relative,
        "repeats": repeats,
        "records": len(frame),
        "flip_rate": total_flips / (repeats * len(frame)),
        "records_ever_flipped": int(flipped_any.sum()),
        "max_probability_shift": float(max_shift.max()) if len(frame) else 0.0,
        "flipped_indices": [int(i) for i in np.flatnonzero(flipped_any)],
    }
