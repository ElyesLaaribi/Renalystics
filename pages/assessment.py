"""New assessment form and result. Model and database logic live in services and db."""

import streamlit as st

from config.fields import FIELD_GROUPS, FIELDS
from config.limits import LIMITS
from db.repository import get_assessment
from pages._common import get_engine, load_model_or_stop, render_assessment, require_login
from services.validation import AssessmentResult
from services.workflow import assess_and_save

LAST_ASSESSMENT = "last_assessment_id"
EMPTY = "—"


def _label(field) -> str:
    text = field.label
    if field.unit:
        text = f"{text} ({field.unit})"
    if field.required:
        text = f"{text} *"
    return text


def _widget(field):
    label = _label(field)
    if field.kind == "choice":
        options = [None, *[choice.value for choice in field.choices]]
        labels = {None: EMPTY, **{choice.value: choice.label for choice in field.choices}}
        return st.selectbox(label, options=options, format_func=lambda value: labels[value])
    return st.number_input(label, value=None, step=field.step)


def _error_message(result: AssessmentResult, error) -> str:
    if error.field == "patient_id":
        return "L'identifiant pseudonyme est requis."
    field = FIELDS[error.field]
    if error.code == "required":
        return (
            f"{field.label} : valeur requise avant la prédiction. "
            "Ceci est un choix du projet, pas une règle clinique."
        )
    if error.code == "negative":
        return f"{field.label} : les valeurs négatives sont refusées."
    if error.code == "non_numeric":
        return f"{field.label} : une valeur numérique est requise."
    if error.code == "invalid_choice":
        return f"{field.label} : valeur non reconnue."
    if error.code == "out_of_range":
        bounds = LIMITS[error.field]
        return (
            f"{field.label} : valeur hors des limites configurées "
            f"({bounds.minimum:g} à {bounds.maximum:g}). "
            "Ces limites sont en attente de revue et ne sont pas des seuils cliniques."
        )
    return f"{field.label} : saisie refusée."


def main() -> None:
    doctor = require_login()
    st.title("Nouvelle évaluation")
    st.write(
        "Tous les champs commencent vides. Les champs marqués * "
        "(créatinine sérique, hémoglobine, densité urinaire, albumine) "
        "sont exigés avant la prédiction. C'est un choix du projet, pas une règle clinique."
    )

    artifacts, explainer = load_model_or_stop()
    engine = get_engine()

    with st.form("assessment"):
        patient_id = st.text_input("Identifiant pseudonyme")
        raw = {}
        for group in FIELD_GROUPS:
            st.subheader(group.title)
            left, right = st.columns(2)
            for index, field in enumerate(group.fields):
                column = left if index % 2 == 0 else right
                with column:
                    raw[field.name] = _widget(field)
        submitted = st.form_submit_button("Lancer la prédiction", type="primary")

    if submitted:
        result, record = assess_and_save(engine, artifacts, explainer, doctor, patient_id, raw)
        if record is None:
            st.session_state.pop(LAST_ASSESSMENT, None)
            for error in result.errors:
                st.error(_error_message(result, error))
            return
        st.session_state[LAST_ASSESSMENT] = record.id
        st.success("Évaluation enregistrée.")

    # Kept across reruns so the PDF download does not clear the result.
    last_id = st.session_state.get(LAST_ASSESSMENT)
    if last_id is not None:
        record = get_assessment(engine, last_id)
        if record is not None:
            render_assessment(record)


main()
