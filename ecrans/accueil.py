import streamlit as st

from ecrans import LIBELLES_PARCOURS
from nurtureai.interface.etat_session import demarrer_nouveau_parcours


st.header("Accueil")

profil = st.session_state["profil"]
parcours_actif = next(
    (parcours for parcours in profil.journeys if parcours.id == profil.active_journey_id),
    None,
)

if parcours_actif is None:
    st.write("Choisissez le suivi que vous souhaitez démarrer.")
    type_parcours = st.radio(
        "Type de suivi",
        options=list(LIBELLES_PARCOURS),
        format_func=LIBELLES_PARCOURS.__getitem__,
        key="accueil_type_parcours",
    )
    ouvrir_suivi = st.button("Démarrer le suivi", key="accueil_demarrer_suivi")
else:
    type_parcours = parcours_actif.type
    st.write(f"Parcours actif : {LIBELLES_PARCOURS[type_parcours]}")
    ouvrir_suivi = st.button("Reprendre mon suivi", key="accueil_reprendre_suivi")

if ouvrir_suivi:
    if parcours_actif is None:
        demarrer_nouveau_parcours(type_parcours)

    ecran = "Grossesse en cours" if type_parcours == "pregnancy" else "Projet de conception"
    st.session_state["ecran_consulte"] = ecran
    st.session_state["dernier_ecran_suivi"] = ecran
    st.switch_page("ecrans/mon_suivi.py")
