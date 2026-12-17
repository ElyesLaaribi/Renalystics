"""About the model: data, limitations and metrics exported by the notebook."""

import streamlit as st

from pages._common import load_model_or_stop, require_login
from services.model_info import load_metric_tables
from services.presentation import NOT_AVAILABLE


def main() -> None:
    require_login()
    st.title("À propos du modèle")
    artifacts, _ = load_model_or_stop()

    # Figures copied from the notebook outputs (reference/CKD_Complete_CRISP_DM_Google_Colab.ipynb).
    figures, text = st.columns([1, 2])
    with figures, st.container(key="card-strong-dataset"):
        st.metric("Patients", "400")
        st.metric("Variables d'entrée", str(len(artifacts.feature_columns)))
        st.metric("Modèle retenu", artifacts.selected_model)
    with text:
        st.subheader("Données")
        st.markdown(
            "- Source : UCI Machine Learning Repository, jeu « Chronic Kidney Disease » (ID 336).\n"
            "- 400 enregistrements : 250 CKD (62,5 %) et 150 NOT CKD (37,5 %).\n"
            "- Découpage stratifié : 320 enregistrements d'entraînement, 80 de test."
        )

    with st.container(key="card-limits"):
        st.subheader("Limites")
        st.markdown(
            "- Jeu de données petit et d'une seule source : les résultats ne se généralisent pas "
            "à d'autres populations.\n"
            "- Le jeu de test ne compte que 80 enregistrements. Un score parfait sur un échantillon "
            "aussi petit est probablement optimiste.\n"
            "- Beaucoup de valeurs manquantes dans les données d'origine (par exemple 152 sur 400 "
            "pour les globules rouges). Le pipeline les impute (médiane ou valeur la plus fréquente).\n"
            "- L'unité exacte de la pression artérielle (diastolique ou non) reste à confirmer.\n"
            "- Les limites de saisie ne sont pas des seuils cliniques et attendent la revue "
            "d'une personne qualifiée.\n"
            "- Les facteurs affichés (SHAP) décrivent le modèle, pas la cause de la maladie.\n"
            "- Aucune validation clinique. Ce programme n'est pas un dispositif médical."
        )

    st.subheader("Métriques du notebook")
    st.caption("Copiées des fichiers exportés par le notebook, sans recalcul.")
    for table in load_metric_tables():
        st.markdown(f"**{table.title}**")
        if table.frame is None:
            st.write(NOT_AVAILABLE)
        else:
            st.dataframe(table.frame, hide_index=True)
        st.caption(f"Source : {table.source}")


main()
