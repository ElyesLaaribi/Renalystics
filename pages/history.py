"""Past assessments for one pseudonymous patient."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config.fields import FIELDS
from db.repository import list_assessments, list_patients
from pages._common import get_engine, render_assessment, require_login
from services import presentation

SERIES_COLOR = "#166c59"  # theme green from the presentation
CHARTED_FIELDS = ("sc", "hemo")


def _trend_chart(records, field_name: str) -> go.Figure | None:
    points = [(r.created_at.astimezone(), r.values.get(field_name)) for r in records]
    points = [(when, value) for when, value in points if value is not None]
    if not points:
        return None
    spec = FIELDS[field_name]
    figure = go.Figure(
        go.Scatter(
            x=[when for when, _ in points],
            y=[value for _, value in points],
            mode="lines+markers",
            line={"color": SERIES_COLOR, "width": 2},
            marker={"color": SERIES_COLOR, "size": 8},
            hovertemplate=f"%{{x|%d/%m/%Y %H:%M}}<br>%{{y}} {spec.unit}<extra></extra>",
        )
    )
    figure.update_layout(
        title={"text": f"{spec.label} ({spec.unit})", "font": {"color": SERIES_COLOR}},
        xaxis={"tickformat": "%d/%m/%Y"},
        showlegend=False,
        height=300,
        margin={"l": 10, "r": 10, "t": 50, "b": 10},
        yaxis_title=spec.unit,
    )
    return figure


def main() -> None:
    require_login()
    st.title("Historique")
    engine = get_engine()

    patients = list_patients(engine)
    if not patients:
        st.write("Aucune évaluation enregistrée.")
        return
    patient_id = st.selectbox("Identifiant pseudonyme", patients)
    records = list_assessments(engine, patient_id)

    table = pd.DataFrame(
        [
            {
                "N°": r.id,
                "Date": presentation.format_date(r.created_at),
                "Médecin": r.doctor,
                "Classe prédite": r.label,
                "Probabilité CKD": presentation.format_probability(r.probability_ckd),
                **{FIELDS[name].label: presentation.format_value(name, r.values.get(name)) for name in CHARTED_FIELDS},
            }
            for r in reversed(records)
        ]
    )
    st.dataframe(table, hide_index=True)

    columns = st.columns(len(CHARTED_FIELDS))
    for column, field_name in zip(columns, CHARTED_FIELDS):
        with column:
            figure = _trend_chart(records, field_name)
            if figure is None:
                st.write(f"{FIELDS[field_name].label} : aucune valeur enregistrée.")
            else:
                st.plotly_chart(figure)
    st.caption("Les valeurs non renseignées ne sont pas tracées. Aucun seuil clinique n'est affiché.")

    by_id = {r.id: r for r in records}
    chosen = st.selectbox(
        "Détail d'une évaluation",
        options=list(reversed(by_id)),
        format_func=lambda i: f"N° {i} du {presentation.format_date(by_id[i].created_at)}",
    )
    render_assessment(by_id[chosen])


main()
