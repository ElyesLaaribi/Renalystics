"""Validate, predict, explain and store one assessment."""

from sqlalchemy.engine import Engine

from db.repository import save_assessment
from services.explanation import Explainer
from services.prediction import ModelArtifacts
from services.records import AssessmentRecord, NewAssessment
from services.validation import AssessmentResult, run_assessment


def assess_and_save(
    engine: Engine,
    artifacts: ModelArtifacts,
    explainer: Explainer,
    doctor: str,
    patient_id: str,
    raw: dict,
) -> tuple[AssessmentResult, AssessmentRecord | None]:
    """Nothing is stored when validation fails."""

    result = run_assessment(patient_id, raw, artifacts)
    if not result.accepted:
        return result, None

    prediction = result.prediction
    record = save_assessment(
        engine,
        NewAssessment(
            patient_id=result.patient_id,
            doctor=doctor,
            values=result.values,
            label=prediction.label,
            predicted_class=prediction.predicted_class,
            probability_ckd=prediction.probability_ckd,
            model_name=prediction.model_name,
            missing_fields=prediction.missing_fields,
            factors=explainer.top_factors(result.values),
        ),
    )
    return result, record
