"""Entry point and login. Logged-out visitors only get the login page."""

import streamlit as st

from pages._common import APP_NAME, LOGO_ICON, apply_branding, current_doctor, login_form

st.set_page_config(page_title=APP_NAME, page_icon=str(LOGO_ICON), layout="wide")
apply_branding()


def logout() -> None:
    # Runs as a callback, before the next script run, so no protected page renders.
    for key in list(st.session_state.keys()):
        del st.session_state[key]


doctor = current_doctor()
if doctor:
    with st.sidebar:
        st.write(f"Connecté : {doctor}")
        st.button("Se déconnecter", on_click=logout, width="stretch")
    pages = [
        st.Page("pages/home.py", title="Accueil", default=True),
        st.Page("pages/assessment.py", title="Nouvelle évaluation"),
        st.Page("pages/history.py", title="Historique"),
        st.Page("pages/about.py", title="À propos du modèle"),
    ]
else:
    pages = [st.Page(login_form, title="Connexion", default=True)]

st.navigation(pages).run()
