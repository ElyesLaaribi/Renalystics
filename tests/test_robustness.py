"""Robustness tests driven by tests/data/ckd_test_cases.csv (fictional values only).

Categories: normal, missing, invalid, unknown, format, perturbed, outlier, edge.
Expected statuses describe the app's validation rules. No expected class is
asserted for a fictional profile: that would be inventing a clinical answer.
"""

import csv
from pathlib import Path

import numpy as np
import pytest

from config.fields import FIELDS, REQUIRED_FIELDS
from services.evaluation import NUMERIC_FIELDS, flip_rate, load_uci_arff
from services.prediction import build_input_frame, load_artifacts, predict_record
from services.validation import run_assessment
from tests.test_prediction import FICTIONAL_RECORD

CASES_PATH = Path(__file__).parent / "data" / "ckd_test_cases.csv"


def _load_cases():
    with CASES_PATH.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


CASES = _load_cases()


@pytest.fixture(scope="module")
def artifacts():
    return load_artifacts()


def test_case_file_covers_every_category():
    categories = {case["category"] for case in CASES}
    assert {"normal", "missing", "invalid", "unknown", "perturbed", "outlier", "edge"} <= categories
    assert len({case["id"] for case in CASES}) == len(CASES)


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_case_behaves_as_expected(case, artifacts):
    raw = {name: case[name] for name in FIELDS}
    result = run_assessment(case["patient_id"], raw, artifacts)

    expected_errors = {
        tuple(item.split(":")) for item in case["expected_errors"].split(";") if item
    }
    actual_errors = {(error.field, error.code) for error in result.errors}

    if case["expected_status"] == "accepted":
        assert actual_errors == set(), case["description"]
        assert result.prediction is not None
        assert result.prediction.label in {"CKD", "NOT CKD"}
        assert 0.0 <= result.prediction.probability_ckd <= 1.0
        # Every field left empty must reach the model as missing, and be reported.
        empty = {name for name in FIELDS if case[name].strip() == ""}
        assert set(result.prediction.missing_fields) == empty
        assert set(result.missing_optional) == empty
    else:
        assert result.prediction is None, case["description"]
        assert expected_errors <= actual_errors, case["description"]


# --- Missing data: increasing levels -------------------------------------------------

OPTIONAL_FIELDS = [name for name in FIELDS if name not in REQUIRED_FIELDS]


@pytest.mark.parametrize("dropped", [0, 1, 5, 10, 15, len(OPTIONAL_FIELDS)])
def test_prediction_survives_increasing_missing_data(dropped, artifacts):
    raw = dict(FICTIONAL_RECORD)
    for name in OPTIONAL_FIELDS[:dropped]:
        raw[name] = ""
    result = run_assessment("FICTIF-MISS", raw, artifacts)

    assert result.accepted
    assert len(result.prediction.missing_fields) == dropped
    frame = build_input_frame(artifacts, result.values)
    assert int(frame.isna().sum(axis=1).iloc[0]) == dropped


# --- Unknown categories reaching the pipeline directly ------------------------------


def test_pipeline_alone_silently_accepts_unknown_category(artifacts):
    """Documents a risk: OneHotEncoder(handle_unknown='ignore') does not raise.

    The form validation is the only guard against unknown categories, so every
    caller must go through services.validation.run_assessment.
    """

    values = dict(FICTIONAL_RECORD, htn="oui", appet="excellent")
    result = predict_record(artifacts, values)
    assert result.label in {"CKD", "NOT CKD"}
    assert run_assessment("FICTIF-UNK", values, artifacts).prediction is None


# --- Perturbation stability ---------------------------------------------------------


def test_perturbation_check_is_reproducible(artifacts):
    frame = build_input_frame(artifacts, FICTIONAL_RECORD)
    first = flip_rate(artifacts.pipeline, frame, relative=0.05, repeats=20, seed=1)
    second = flip_rate(artifacts.pipeline, frame, relative=0.05, repeats=20, seed=1)
    assert first == second
    assert 0.0 <= first["flip_rate"] <= 1.0


def test_perturbation_leaves_categories_and_missing_values_alone(artifacts):
    from services.evaluation import perturb_numeric

    values = dict(FICTIONAL_RECORD, bgr="")
    frame = build_input_frame(artifacts, values)
    frame[NUMERIC_FIELDS] = frame[NUMERIC_FIELDS].astype(float)
    noisy = perturb_numeric(frame, 0.05, np.random.default_rng(0))

    assert np.isnan(noisy.loc[0, "bgr"])
    for name in FIELDS:
        if name not in NUMERIC_FIELDS:
            assert noisy.loc[0, name] == frame.loc[0, name]
    assert abs(noisy.loc[0, "sc"] / frame.loc[0, "sc"] - 1) <= 0.05


# --- UCI dataset (records already seen by the deployed model) -----------------------


def test_uci_file_parses_and_every_record_gets_a_prediction(artifacts):
    data = load_uci_arff(columns=artifacts.feature_columns)

    assert len(data.features) + len(data.skipped_lines) == 400
    assert set(data.target.unique()) == {0, 1}
    predictions = artifacts.pipeline.predict(data.features)
    assert set(np.unique(predictions)) <= {0, 1}
    assert len(predictions) == len(data.features)
