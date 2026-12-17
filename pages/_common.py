"""Shared Streamlit helpers: branding, cached resources, login guard, result display."""

from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

from db.database import make_engine
from services import presentation
from services.auth import authenticate
from services.explanation import Explainer
from services.prediction import load_artifacts
from services.records import AssessmentRecord
from services.report import build_report

SESSION_USER = "doctor"
APP_NAME = "Renalystics"
STATIC_DIR = Path(__file__).resolve().parents[1] / "static"
LOGO = STATIC_DIR / "logo.png"
LOGO_ICON = STATIC_DIR / "logo_icon.png"


def apply_branding() -> None:
    """Logo in the sidebar and the presentation's look on every page."""

    st.logo(str(LOGO), size="large", icon_image=str(LOGO_ICON))
    st.html(f"<style>{(STATIC_DIR / 'style.css').read_text(encoding='utf-8')}</style>")


def centered_logo() -> None:
    # Served by Streamlit static file serving (see .streamlit/config.toml).
    st.markdown(
        f'<div class="ckd-logo"><img src="app/static/logo.png" alt="{APP_NAME}"></div>',
        unsafe_allow_html=True,
    )


@st.cache_resource
def get_engine():
    return make_engine()


@st.cache_resource
def get_artifacts():
    return load_artifacts()


@st.cache_resource
def get_explainer():
    return Explainer(get_artifacts())


def current_doctor() -> str | None:
    return st.session_state.get(SESSION_USER)


def login_form() -> None:
    _, middle, _ = st.columns([1, 1.3, 1])
    with middle:
        centered_logo()
        st.title("Connexion")
        with st.container(key="card-login"):
            with st.form("login", border=False):
                username = st.text_input("Identifiant")
                password = st.text_input("Mot de passe", type="password")
                submitted = st.form_submit_button("Se connecter", type="primary", width="stretch")
            st.caption("Les comptes sont créés par l'administrateur avec `scripts/create_user.py`.")
    if submitted:
        if authenticate(get_engine(), username, password):
            st.session_state[SESSION_USER] = username.strip()
            st.rerun()
        st.error("Identifiant ou mot de passe incorrect.")


def require_login() -> str:
    """Show the login form instead of the page unless a doctor is logged in."""

    doctor = current_doctor()
    if not doctor:
        st.error("Connexion requise.")
        login_form()
        st.stop()
    return doctor


def load_model_or_stop():
    try:
        return get_artifacts(), get_explainer()
    except RuntimeError as exc:
        st.error(str(exc))
        st.stop()


def render_assessment(record: AssessmentRecord) -> None:
    """Result screen. The PDF report is built from the same presentation rows."""

    st.subheader("Résultat")
    headline, details = st.columns([1, 2])
    with headline, st.container(key=f"card-strong-result-{record.id}"):
        st.markdown(
            '<div class="ckd-caption">Classe prédite</div>'
            f'<div class="ckd-label">{escape(record.label)}</div>'
            '<div class="ckd-caption">Probabilité CKD selon le modèle : '
            f"{escape(presentation.format_probability(record.probability_ckd))}</div>",
            unsafe_allow_html=True,
        )
    with details, st.container(key=f"card-summary-{record.id}"):
        for label, value in presentation.summary_rows(record):
            st.markdown(f"**{label} :** {value}")

    st.markdown("**Champs manquants**")
    if record.missing_fields:
        st.warning(f"{presentation.missing_text(record)}. {presentation.MISSING_NOTE}")
    else:
        st.write(presentation.missing_text(record))

    st.markdown("**Principaux facteurs**")
    rows = presentation.factor_rows(record)
    if rows:
        st.dataframe(
            pd.DataFrame(rows, columns=["Champ", "Valeur saisie", "Effet", "Contribution"]),
            hide_index=True,
        )
    else:
        st.write(presentation.NOT_AVAILABLE)
    st.caption(presentation.FACTORS_NOTE)

    with st.expander("Données saisies"):
        st.dataframe(
            pd.DataFrame(presentation.input_rows(record), columns=["Groupe", "Champ", "Valeur"]),
            hide_index=True,
        )

    st.download_button(
        "Télécharger le rapport PDF",
        data=build_report(record),
        file_name=f"evaluation_{record.id}.pdf",
        mime="application/pdf",
        key=f"pdf_{record.id}",
        type="primary",
    )
