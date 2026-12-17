"""Load the trusted CKD pipeline and score one raw patient row."""

from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "models"
MODEL_FILENAME = "best_ckd_model.joblib"
METADATA_FILENAME = "model_metadata.joblib"

LABELS = {1: "CKD", 0: "NOT CKD"}


@dataclass(frozen=True)
class ModelArtifacts:
    """Fitted pipeline plus the metadata that defines its inputs."""

    pipeline: object
    feature_columns: list[str]
    selected_model: str


@dataclass(frozen=True)
class Prediction:
    """One model result. This is not a diagnosis."""

    label: str
    predicted_class: int
    probability_ckd: float | None
    model_name: str
    missing_fields: list[str]


def load_artifacts(models_dir: Path | None = None) -> ModelArtifacts:
    """Load the two trusted joblib files. Raise if either file cannot be read."""

    directory = Path(models_dir) if models_dir is not None else MODELS_DIR
    model_path = directory / MODEL_FILENAME
    metadata_path = directory / METADATA_FILENAME

    try:
        pipeline = joblib.load(model_path)
        metadata = joblib.load(metadata_path)
    except Exception as exc:
        raise RuntimeError(
            f"Could not load the CKD model from {directory}. "
            f"Expected {MODEL_FILENAME} and {METADATA_FILENAME}. {exc}"
        ) from exc

    feature_columns = list(metadata["feature_columns"])
    selected_model = str(metadata["selected_model"])
    if not feature_columns:
        raise RuntimeError("model_metadata.joblib has no feature_columns.")

    return ModelArtifacts(
        pipeline=pipeline,
        feature_columns=feature_columns,
        selected_model=selected_model,
    )


def build_input_frame(artifacts: ModelArtifacts, values: dict) -> pd.DataFrame:
    """Build a one-row frame in feature_columns order. Empty values become NaN."""

    row = {}
    for column in artifacts.feature_columns:
        value = values.get(column, np.nan)
        if value is None or (isinstance(value, str) and value.strip() == ""):
            value = np.nan
        row[column] = value
    return pd.DataFrame([row], columns=artifacts.feature_columns)


def predict_record(artifacts: ModelArtifacts, values: dict) -> Prediction:
    """Score raw values. The pipeline imputes missing fields itself."""

    frame = build_input_frame(artifacts, values)
    predicted = artifacts.pipeline.predict(frame)[0]
    predicted_class = int(predicted)
    if predicted_class not in LABELS:
        raise RuntimeError(f"Model returned an unexpected class: {predicted_class}")

    probability_ckd = None
    if hasattr(artifacts.pipeline, "predict_proba"):
        probabilities = artifacts.pipeline.predict_proba(frame)[0]
        classes = [int(item) for item in artifacts.pipeline.classes_]
        probability_ckd = float(probabilities[classes.index(1)])

    missing_fields = [
        column
        for column in artifacts.feature_columns
        if pd.isna(frame.iloc[0][column])
    ]
    return Prediction(
        label=LABELS[predicted_class],
        predicted_class=predicted_class,
        probability_ckd=probability_ckd,
        model_name=artifacts.selected_model,
        missing_fields=missing_fields,
    )
