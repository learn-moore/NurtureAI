"""Lecture du guide sans écriture dans le parcours."""
from datetime import date

import streamlit as st
from nurtureai.interface.identite import titre_page

from ecrans import grossesse_active_du_profil
from nurtureai.interface.evolution_semaines import afficher_evolution
from nurtureai.modeles import PregnancyJourney
from nurtureai.suivi.evolution_semaines import charger_serie_candidate
from nurtureai.suivi.timeline import calculer_jours_sa_timeline

actif = grossesse_active_du_profil(st.session_state["profil"])
if actif is None:
    st.switch_page("ecrans/accueil.py")
    st.stop()

titre_page("Bébé semaine par semaine", "semaines", niveau="title")
jours = None
if isinstance(actif.details, PregnancyJourney):
    try:
        jours = calculer_jours_sa_timeline(actif.details, date.today())
    except ValueError:
        st.warning("Vérifiez les dates du parcours dans Mon suivi.")
if jours is None:
    st.caption("Consultation libre · Explorez les 43 fiches sans modifier votre suivi.")
    st.page_link("ecrans/mon_suivi.py", label="Compléter mes repères de datation")

try:
    serie = charger_serie_candidate()
except (OSError, ValueError):
    st.warning("Les fiches illustrées sont momentanément indisponibles.")
else:
    afficher_evolution(serie, jours)
