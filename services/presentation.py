"""French text for a stored assessment. The screen and the PDF both use these."""

from datetime import datetime

import numpy as np

from config.fields import FIELD_GROUPS, FIELDS
from services.records import AssessmentRecord

NOT_ENTERED = "non renseigné"
NOT_AVAILABLE = "non disponible"
FACTORS_NOTE = (
    "Ces facteurs décrivent le fonctionnement du modèle pour cette saisie. "
    "Ils n'indiquent pas la cause de la maladie."
)
MISSING_NOTE = "Transmis au modèle comme valeurs manquantes, que le pipeline impute."


def format_date(moment: datetime) -> str:
    return moment.astimezone().strftime("%d/%m/%Y %H:%M")


def format_probability(probability: float | None) -> str:
    if probability is None:
        return NOT_AVAILABLE
    return f"{probability * 100:.1f} %".replace(".", ",")


def format_value(field_name: str, value) -> str:
    """French display of one stored input, with its unit."""

    if value is None:
        return NOT_ENTERED
    spec = FIELDS[field_name]
    for choice in spec.choices:
        if isinstance(choice.value, str) and choice.value == value:
            return choice.label
        if not isinstance(choice.value, str) and not isinstance(value, str):
            if np.isclose(float(choice.value), float(value)):
                return choice.label
    text = f"{value:g}".replace(".", ",") if isinstance(value, (int, float)) else str(value)
    return f"{text} {spec.unit}".strip()


def field_label(field_name: str) -> str:
    return FIELDS[field_name].label


def summary_rows(record: AssessmentRecord) -> list[tuple[str, str]]:
    return [
        ("Identifiant patient", record.patient_id),
        ("Date", format_date(record.created_at)),
        ("Médecin", record.doctor),
        ("Modèle", record.model_name),
        ("Classe prédite", record.label),
        ("Probabilité de la classe CKD selon le modèle", format_probability(record.probability_ckd)),
    ]


def missing_text(record: AssessmentRecord) -> str:
    if not record.missing_fields:
        return "Aucun champ laissé vide."
    return ", ".join(field_label(name) for name in record.missing_fields)


def factor_rows(record: AssessmentRecord) -> list[tuple[str, str, str, str]]:
    """Field, entered value, direction, contribution in probability points."""

    rows = []
    for factor in record.factors:
        direction = "vers CKD" if factor.contribution > 0 else "vers NOT CKD"
        points = f"{factor.contribution * 100:+.1f} pts".replace(".", ",")
        value = format_value(factor.field, record.values.get(factor.field))
        if record.values.get(factor.field) is None:
            value = f"{value} (imputé)"
        rows.append((field_label(factor.field), value, direction, points))
    return rows


def input_rows(record: AssessmentRecord) -> list[tuple[str, str, str]]:
    """Group, field label, entered value, in form order."""

    return [
        (group.title, spec.label, format_value(spec.name, record.values.get(spec.name)))
        for group in FIELD_GROUPS
        for spec in group.fields
    ]
