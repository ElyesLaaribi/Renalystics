"""Phase 1: a fictional record returns a class and a probability."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from services.prediction import build_input_frame, load_artifacts, predict_record

# Synthetic values only. Not a real patient and not a clinical example.
FICTIONAL_RECORD = {
    "age": 54,
    "bp": 80,
    "sg": 1.020,
    "al": 0,
    "su": 0,
    "rbc": "normal",
    "pc": "normal",
    "pcc": "notpresent",
    "ba": "notpresent",
    "bgr": 110,
    "bu": 28,
    "sc": 1.1,
    "sod": 140,
    "pot": 4.2,
    "hemo": 14.5,
    "pcv": 42,
    "wbcc": 7600,
    "rbcc": 5.0,
    "htn": "no",
    "dm": "no",
    "cad": "no",
    "appet": "good",
    "pe": "no",
    "ane": "no",
}


@pytest.fixture(scope="module")
def artifacts():
    return load_artifacts()


def test_metadata_matches_the_saved_model(artifacts):
    assert artifacts.selected_model == "Random Forest"
    assert artifacts.feature_columns[-2:] == ["pe", "ane"]
    assert "wbcc" in artifacts.feature_columns
    assert "rbcc" in artifacts.feature_columns
    assert len(artifacts.feature_columns) == 24


def test_fictional_record_returns_class_and_probability(artifacts):
    result = predict_record(artifacts, FICTIONAL_RECORD)

    assert result.label in {"CKD", "NOT CKD"}
    assert result.predicted_class in {0, 1}
    assert result.label == {1: "CKD", 0: "NOT CKD"}[result.predicted_class]
    assert result.model_name == "Random Forest"
    assert result.probability_ckd is not None
    assert 0.0 <= result.probability_ckd <= 1.0
    assert result.missing_fields == []


def test_empty_fields_are_sent_as_missing(artifacts):
    partial = {"sc": 1.2, "hemo": 13.0, "sg": 1.015, "al": 1}
    frame = build_input_frame(artifacts, partial)

    assert list(frame.columns) == artifacts.feature_columns
    assert frame.shape == (1, len(artifacts.feature_columns))
    assert pd.isna(frame.loc[0, "age"])
    assert frame.loc[0, "sc"] == 1.2

    result = predict_record(artifacts, partial)
    assert result.label in {"CKD", "NOT CKD"}
    assert "age" in result.missing_fields
    assert "sc" not in result.missing_fields
    assert np.isnan(frame.loc[0, "sod"])


def test_blank_string_is_missing(artifacts):
    values = dict(FICTIONAL_RECORD)
    values["rbc"] = "  "
    result = predict_record(artifacts, values)
    assert "rbc" in result.missing_fields


def test_missing_model_file_is_reported(tmp_path: Path):
    with pytest.raises(RuntimeError, match="Could not load the CKD model"):
        load_artifacts(tmp_path)
