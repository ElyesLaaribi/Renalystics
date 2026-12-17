"""Home page. French interface, no model calls."""

import streamlit as st

from pages._common import centered_logo, require_login

PAGES = (
    ("pages/assessment.py", "Nouvelle évaluation", "Saisir les données d'un patient et obtenir la prédiction du modèle."),
    ("pages/history.py", "Historique", "Retrouver les évaluations passées et l'évolution de la créatinine et de l'hémoglobine."),
    ("pages/about.py", "À propos", "Données, limites et métriques du modèle Random Forest."),
)

require_login()
centered_logo()
st.title("Renalystics")
st.markdown(
    '<p class="ckd-tagline">Prédiction de la maladie rénale chronique à l\'aide du Machine Learning</p>',
    unsafe_allow_html=True,
)
st.write("")

for column, (path, title, text) in zip(st.columns(len(PAGES)), PAGES):
    with column, st.container(key=f"card-home-{path.split('/')[-1][:-3]}", height="stretch"):
        st.subheader(title)
        st.write(text)
        st.page_link(path, label="Ouvrir", icon=":material/arrow_forward:")
