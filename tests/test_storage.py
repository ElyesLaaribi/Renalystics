"""Phase 3: an assessment is still there after restart."""

import pytest

from db.database import make_engine
from db.repository import get_assessment, list_assessments, list_patients
from services.explanation import Explainer
from services.prediction import load_artifacts
from services.workflow import assess_and_save
from tests.test_prediction import FICTIONAL_RECORD


@pytest.fixture(scope="module")
def model():
    artifacts = load_artifacts()
    return artifacts, Explainer(artifacts)


def test_assessment_survives_restart(database_url, engine, doctor, model):
    artifacts, explainer = model
    _, saved = assess_and_save(engine, artifacts, explainer, doctor, "DEMO-001", FICTIONAL_RECORD)
    engine.dispose()

    reopened = make_engine(database_url)
    try:
        loaded = get_assessment(reopened, saved.id)
    finally:
        reopened.dispose()

    assert loaded == saved
    assert loaded.doctor == doctor
    assert loaded.values["sc"] == FICTIONAL_RECORD["sc"]
    assert loaded.created_at.tzinfo is not None


def test_history_is_per_patient_and_oldest_first(engine, doctor, model):
    artifacts, explainer = model
    first = dict(FICTIONAL_RECORD, sc=1.1)
    second = dict(FICTIONAL_RECORD, sc=2.4, hemo=None)
    assess_and_save(engine, artifacts, explainer, doctor, "DEMO-001", first)
    assess_and_save(engine, artifacts, explainer, doctor, "DEMO-002", FICTIONAL_RECORD)
    assess_and_save(engine, artifacts, explainer, doctor, "DEMO-001", dict(second, hemo=12.0))

    history = list_assessments(engine, "DEMO-001")

    assert list_patients(engine) == ["DEMO-001", "DEMO-002"]
    assert [record.values["sc"] for record in history] == [1.1, 2.4]
    assert {record.patient_id for record in history} == {"DEMO-001"}


def test_invalid_input_is_not_stored(engine, doctor, model):
    artifacts, explainer = model
    result, record = assess_and_save(
        engine, artifacts, explainer, doctor, "DEMO-001", dict(FICTIONAL_RECORD, sc=None)
    )
    assert record is None
    assert result.errors
    assert list_patients(engine) == []


def test_unknown_doctor_is_refused(engine, model):
    artifacts, explainer = model
    with pytest.raises(ValueError, match="Unknown doctor"):
        assess_and_save(engine, artifacts, explainer, "nobody", "DEMO-001", FICTIONAL_RECORD)
