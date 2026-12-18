"""Refuse invalid assessment input before it reaches the model."""

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from config.fields import FIELDS, REQUIRED_FIELDS
from config.limits import LIMITS
from services.prediction import ModelArtifacts, Prediction, predict_record


@dataclass(frozen=True)
class FieldError:
    field: str
    code: str


@dataclass
class AssessmentResult:
    patient_id: str
    values: dict
    errors: list[FieldError] = field(default_factory=list)
    missing_optional: list[str] = field(default_factory=list)
    prediction: Prediction | None = None

    @property
    def accepted(self) -> bool:
        return not self.errors and self.prediction is not None


def _blank(value) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    if isinstance(value, (list, dict)):
        return False
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _parse_number(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        text = str(value).strip().replace(",", ".")
        try:
            number = float(text)
        except ValueError:
            return None
    # "nan" and "inf" parse as floats but are not usable entries.
    return number if np.isfinite(number) else None


def _choice_match(field_name: str, number: float):
    for choice in FIELDS[field_name].choices:
        if isinstance(choice.value, str):
            continue
        if np.isclose(float(choice.value), number):
            return choice.value
    return None


def validate_assessment(patient_id: str, raw: dict) -> AssessmentResult:
    """Check one form submission. Does not call the model."""

    identifier = "" if patient_id is None else str(patient_id).strip()
    errors: list[FieldError] = []
    missing_optional: list[str] = []
    values: dict = {}

    if not identifier:
        errors.append(FieldError("patient_id", "required"))

    for name, spec in FIELDS.items():
        incoming = raw.get(name, None)
        if _blank(incoming):
            values[name] = None
            if name in REQUIRED_FIELDS:
                errors.append(FieldError(name, "required"))
            else:
                missing_optional.append(name)
            continue

        if spec.kind == "choice" and all(isinstance(choice.value, str) for choice in spec.choices):
            allowed = {choice.value for choice in spec.choices}
            text = str(incoming).strip()
            if text not in allowed:
                errors.append(FieldError(name, "invalid_choice"))
                values[name] = None
            else:
                values[name] = text
            continue

        number = _parse_number(incoming)
        if number is None:
            errors.append(FieldError(name, "non_numeric"))
            values[name] = None
            continue
        if number < 0:
            errors.append(FieldError(name, "negative"))
            values[name] = None
            continue

        if spec.kind == "choice":
            matched = _choice_match(name, number)
            if matched is None:
                errors.append(FieldError(name, "invalid_choice"))
                values[name] = None
            else:
                values[name] = matched
            continue

        bounds = LIMITS[name]
        if number < bounds.minimum or number > bounds.maximum:
            errors.append(FieldError(name, "out_of_range"))
            values[name] = None
            continue
        values[name] = number

    return AssessmentResult(
        patient_id=identifier,
        values=values,
        errors=errors,
        missing_optional=missing_optional,
    )


def run_assessment(patient_id: str, raw: dict, artifacts: ModelArtifacts) -> AssessmentResult:
    """Validate first. Predict only when every check has passed."""

    result = validate_assessment(patient_id, raw)
    if result.errors:
        return result
    result.prediction = predict_record(artifacts, result.values)
    return result
