"""Input fields confirmed against model_metadata.joblib feature_columns.

French labels are for the interface. The `value` sent to the model stays English.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Choice:
    value: str | float | int
    label: str


@dataclass(frozen=True)
class Field:
    name: str
    label: str
    unit: str
    kind: str  # "number" or "choice"
    required: bool = False
    step: float | None = None
    choices: tuple[Choice, ...] = ()


@dataclass(frozen=True)
class FieldGroup:
    title: str
    fields: tuple[Field, ...]


# Minimum set required before prediction. Project choice, not a clinical rule.
REQUIRED_FIELDS = ("sc", "hemo", "sg", "al")

YES_NO = (
    Choice("yes", "Oui"),
    Choice("no", "Non"),
)
PRESENT = (
    Choice("present", "Présent"),
    Choice("notpresent", "Absent"),
)
NORMAL = (
    Choice("normal", "Normal"),
    Choice("abnormal", "Anormal"),
)
SG_CHOICES = tuple(Choice(value, f"{value:.3f}") for value in (1.005, 1.010, 1.015, 1.020, 1.025))
ZERO_TO_FIVE = tuple(Choice(value, str(value)) for value in range(6))

FIELD_GROUPS = (
    FieldGroup(
        "Général",
        (
            Field("age", "Âge", "années", "number", step=1),
            Field(
                "bp",
                "Pression artérielle (diastolique, à confirmer)",
                "mm Hg",
                "number",
                step=1,
            ),
        ),
    ),
    FieldGroup(
        "Urine",
        (
            Field("sg", "Densité urinaire", "", "choice", required=True, choices=SG_CHOICES),
            Field("al", "Albumine", "", "choice", required=True, choices=ZERO_TO_FIVE),
            Field("su", "Sucre", "", "choice", choices=ZERO_TO_FIVE),
            Field("rbc", "Globules rouges", "", "choice", choices=NORMAL),
            Field("pc", "Cellules de pus", "", "choice", choices=NORMAL),
            Field("pcc", "Amas de cellules de pus", "", "choice", choices=PRESENT),
            Field("ba", "Bactéries", "", "choice", choices=PRESENT),
        ),
    ),
    FieldGroup(
        "Sang",
        (
            Field("bgr", "Glycémie aléatoire", "mg/dL", "number", step=1),
            Field("bu", "Urée sanguine", "mg/dL", "number", step=0.1),
            Field("sc", "Créatinine sérique", "mg/dL", "number", required=True, step=0.1),
            Field("sod", "Sodium", "mEq/L", "number", step=0.1),
            Field("pot", "Potassium", "mEq/L", "number", step=0.1),
            Field("hemo", "Hémoglobine", "g/dL", "number", required=True, step=0.1),
            Field("pcv", "Hématocrite", "%", "number", step=1),
            Field("wbcc", "Globules blancs", "cells/mm³", "number", step=1),
            Field("rbcc", "Numération des globules rouges", "millions/mm³", "number", step=0.1),
        ),
    ),
    FieldGroup(
        "Antécédents",
        (
            Field("htn", "Hypertension", "", "choice", choices=YES_NO),
            Field("dm", "Diabète", "", "choice", choices=YES_NO),
            Field("cad", "Maladie coronarienne", "", "choice", choices=YES_NO),
        ),
    ),
    FieldGroup(
        "Symptômes",
        (
            Field("appet", "Appétit", "", "choice", choices=(Choice("good", "Bon"), Choice("poor", "Mauvais"))),
            Field("pe", "Œdème des pieds", "", "choice", choices=YES_NO),
            Field("ane", "Anémie", "", "choice", choices=YES_NO),
        ),
    ),
)

FIELDS = {field.name: field for group in FIELD_GROUPS for field in group.fields}
