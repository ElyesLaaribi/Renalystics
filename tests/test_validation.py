"""Phase 2: invalid input is refused and empty fields stay missing."""

import pytest

from config.fields import FIELDS, REQUIRED_FIELDS
from config.limits import LIMITS
from services.prediction import load_artifacts
from services.validation import run_assessment, validate_assessment
from tests.test_prediction import FICTIONAL_RECORD


def test_field_names_match_the_model():
    artifacts = load_artifacts()
    assert list(FIELDS) == artifacts.feature_columns
    assert set(REQUIRED_FIELDS) <= set(FIELDS)


def test_negative_and_non_numeric_are_refused(monkeypatch):
    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("The model must not run when input is invalid.")

    monkeypatch.setattr("services.validation.predict_record", fail_if_called)
    raw = dict(FICTIONAL_RECORD)
    raw["age"] = -5
    raw["bp"] = "abc"
    raw["sc"] = "1,2"

    result = run_assessment("DEMO-001", raw, artifacts=None)

    assert result.prediction is None
    assert ("age", "negative") in {(error.field, error.code) for error in result.errors}
    assert ("bp", "non_numeric") in {(error.field, error.code) for error in result.errors}
    assert result.values["sc"] == 1.2


def test_value_outside_configured_limits_is_refused():
    raw = dict(FICTIONAL_RECORD)
    raw["hemo"] = LIMITS["hemo"].maximum + 1
    result = validate_assessment("DEMO-001", raw)
    assert ("hemo", "out_of_range") in {(error.field, error.code) for error in result.errors}


def test_unknown_choice_is_refused():
    raw = dict(FICTIONAL_RECORD)
    raw["htn"] = "oui"
    result = validate_assessment("DEMO-001", raw)
    assert ("htn", "invalid_choice") in {(error.field, error.code) for error in result.errors}


def test_missing_required_field_is_refused(monkeypatch):
    monkeypatch.setattr(
        "services.validation.predict_record",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("model called")),
    )
    raw = dict(FICTIONAL_RECORD)
    raw["sc"] = None
    result = run_assessment("DEMO-001", raw, artifacts=None)
    assert result.prediction is None
    assert ("sc", "required") in {(error.field, error.code) for error in result.errors}


def test_blank_patient_id_is_refused():
    result = validate_assessment("   ", FICTIONAL_RECORD)
    assert ("patient_id", "required") in {(error.field, error.code) for error in result.errors}


def test_empty_optional_fields_reach_the_model_as_missing():
    artifacts = load_artifacts()
    raw = {"sc": 1.2, "hemo": 13.0, "sg": 1.015, "al": 1}
    result = run_assessment("DEMO-001", raw, artifacts)

    assert result.accepted
    assert result.prediction.label in {"CKD", "NOT CKD"}
    assert result.prediction.probability_ckd is not None
    assert "age" in result.missing_optional
    assert "age" in result.prediction.missing_fields
    assert "sc" not in result.prediction.missing_fields
    assert result.values["age"] is None
    assert result.values["htn"] is None


def test_complete_fictional_record_has_no_missing_fields():
    artifacts = load_artifacts()
    result = run_assessment("DEMO-001", FICTIONAL_RECORD, artifacts)
    assert result.accepted
    assert result.missing_optional == []
    assert result.prediction.missing_fields == []
    assert 0.0 <= result.prediction.probability_ckd <= 1.0
