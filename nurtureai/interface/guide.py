"""Rubriques partagées entre le guide du dépôt et l’aide de l’application."""
from pathlib import Path

import streamlit as st

GUIDE = Path(__file__).resolve().parents[2] / "docs" / "GUIDE_UTILISATEUR.md"
RUBRIQUE_GROQ = "Obtenir une clé Groq (GroqCloud)"


def rubriques_guide():
    sections = {}
    for bloc in GUIDE.read_text(encoding="utf-8").split("### "):
        if bloc.strip():
            titre, _, texte = bloc.partition("\n")
            sections[titre.strip()] = texte.strip()
    return sections


def afficher_guide():
    with st.sidebar.expander("Guide utilisateur", key="aide_guide"):
        rubriques = rubriques_guide()
        rubrique = st.selectbox("Rubrique d’aide", list(rubriques), key="guide_rubrique")
        st.markdown(rubriques[rubrique])
