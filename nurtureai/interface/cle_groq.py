"""Réglage de la clé Groq personnelle pour la session Streamlit."""

import streamlit as st

from nurtureai.assistant.assistant_documentaire import GenerationIndisponible
from nurtureai.assistant.generation_groq import CleGroqRefusee, verifier_cle_groq


CLE_SESSION = "groq_cle_personnelle"
CLE_SAISIE = "groq_saisie_cle"
MESSAGE_CLE_REFUSEE = "Groq a refusé la clé API. Vérifiez-la dans « Clé Groq » dans le menu latéral."


def lire_cle_groq():
    """Utilise la clé personnelle en priorité, puis le secret configuré pour l’application."""
    cle_personnelle = st.session_state.get(CLE_SESSION)
    if cle_personnelle:
        return cle_personnelle
    return st.secrets["GROQ_API_KEY"]


def retirer_cle_groq() -> None:
    """Retire la clé personnelle et la saisie masquée de la session."""
    st.session_state.pop(CLE_SESSION, None)
    st.session_state.pop(CLE_SAISIE, None)
    st.session_state.pop("groq_erreur_verification", None)


def enregistrer_cle_groq() -> None:
    """Active la clé uniquement après vérification et efface le champ soumis."""
    cle = st.session_state.get(CLE_SAISIE, "").strip()
    st.session_state[CLE_SAISIE] = ""
    st.session_state.pop("groq_erreur_verification", None)
    if not cle:
        st.session_state["groq_erreur_verification"] = "Saisissez une clé Groq."
        return

    try:
        verifier_cle_groq(cle)
    except CleGroqRefusee:
        st.session_state["groq_erreur_verification"] = "Groq a refusé cette clé ou ses droits d’accès."
    except GenerationIndisponible:
        st.session_state["groq_erreur_verification"] = "La vérification est temporairement indisponible. Réessayez dans un instant."
    else:
        st.session_state[CLE_SESSION] = cle


def afficher_reglage_groq() -> None:
    """Affiche les commandes de saisie et de retrait de la clé partagée par les fonctions IA."""
    with st.sidebar.popover("Clé Groq", icon=":material/key:"):
        st.caption("La clé personnelle est utilisée pour l’assistant et la préparation IA des rendez-vous pendant cette session.")
        if st.session_state.get(CLE_SESSION):
            st.success("Clé personnelle vérifiée et active pour cette session.")
            st.button("Retirer ma clé", key="groq_retirer_cle", on_click=retirer_cle_groq)
        else:
            st.caption("La configuration de l’application est utilisée lorsqu’elle est disponible.")

        with st.form("groq_formulaire_cle", clear_on_submit=True):
            st.text_input("Clé API Groq personnelle", type="password", key=CLE_SAISIE)
            st.form_submit_button("Vérifier et utiliser", key="groq_utiliser_cle", on_click=enregistrer_cle_groq)

        erreur = st.session_state.get("groq_erreur_verification")
        if erreur:
            st.error(erreur)
