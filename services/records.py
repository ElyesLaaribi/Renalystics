"""Typed records shared by the database, the screens and the PDF report."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class Factor(BaseModel):
    """Contribution of one original field to the model's CKD probability."""

    model_config = ConfigDict(frozen=True)

    field: str
    contribution: float


class NewAssessment(BaseModel):
    """An accepted assessment, ready to be stored."""

    patient_id: str
    doctor: str
    values: dict[str, str | float | int | None]
    label: str
    predicted_class: int
    probability_ckd: float | None
    model_name: str
    missing_fields: list[str]
    factors: list[Factor]


class AssessmentRecord(NewAssessment):
    """A stored assessment. Screens and reports are rendered from this."""

    id: int
    created_at: datetime
