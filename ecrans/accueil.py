from datetime import date

import streamlit as st

from ecrans import LIBELLES_PARCOURS
from nurtureai.interface.etat_session import demarrer_nouveau_parcours
from nurtureai.modeles import ConceptionJourney, Journey, PregnancyJourney
from nurtureai.rendez_vous.fiches_rendez_vous import LIBELLES_TYPES as types_rdv
from nurtureai.suivi.fiches_hebdomadaires import (
    charger_fiches_hebdomadaires,
    selectionner_fiche_semaine,
)
from nurtureai.suivi.timeline import calculer_jours_sa_timeline


def afficher_resume_parcours(parcours: Journey, aujourd_hui: date) -> None:
    """Présente les repères enregistrés qui aident à reprendre le parcours actif."""
    details = parcours.details
    if details is None:
        st.write("Renseignez vos premiers repères depuis Mon suivi.")
    elif isinstance(details, ConceptionJourney):
        if details.last_period_date is None:
            st.write("Renseignez le début de vos dernières règles depuis Mon suivi.")
        else:
            st.write(f"Dernières règles enregistrées le {details.last_period_date:%d/%m/%Y}.")
        st.caption(f"Durée moyenne du cycle renseignée : {details.average_cycle_length} jours.")
    elif isinstance(details, PregnancyJourney):
        if details.estimated_due_date is not None:
            st.write(f"Date prévue d’accouchement renseignée : {details.estimated_due_date:%d/%m/%Y}.")

        try:
            jours_sa = calculer_jours_sa_timeline(details, aujourd_hui)
        except ValueError:
            st.write("Vérifiez les repères de datation dans Mon suivi.")
            return

        if jours_sa is not None:
            st.write(f"Datation estimée : {jours_sa // 7} SA révolues.")
            try:
                fiche = selectionner_fiche_semaine(charger_fiches_hebdomadaires(), jours_sa)
            except ValueError:
                st.caption("La fiche de la semaine est indisponible.")
            else:
                if fiche is not None:
                    st.caption(f"À lire dans Mon suivi : {fiche['title']}")


st.header("Accueil")

profil = st.session_state["profil"]
parcours_actif = next(
    (parcours for parcours in profil.journeys if parcours.id == profil.active_journey_id),
    None,
)

if parcours_actif is None:
    st.subheader("Bienvenue")
    st.write("Choisissez le parcours qui vous accompagne aujourd’hui.")

    conception, grossesse = st.columns(2)
    with conception, st.container(border=True):
        st.markdown("**Projet de conception**")
        st.write("Retrouvez vos repères de cycle et préparez vos rendez-vous.")
        if st.button(
            "Démarrer le suivi conception",
            key="accueil_demarrer_conception",
            icon=":material/calendar_month:",
        ):
            demarrer_nouveau_parcours("conception")
            st.switch_page("ecrans/mon_suivi.py")

    with grossesse, st.container(border=True):
        st.markdown("**Suivi de grossesse**")
        st.write("Consultez les étapes de la grossesse et préparez vos rendez-vous.")
        if st.button(
            "Démarrer le suivi grossesse",
            key="accueil_demarrer_pregnancy",
            icon=":material/timeline:",
        ):
            demarrer_nouveau_parcours("pregnancy")
            st.switch_page("ecrans/mon_suivi.py")

    if profil.journeys:
        st.page_link(
            "ecrans/mon_suivi.py",
            label="Retrouver mes parcours dans Mon suivi",
            icon=":material/history:",
        )
else:
    aujourd_hui = date.today()
    with st.container(border=True):
        st.caption("Mon parcours actif")
        st.subheader(LIBELLES_PARCOURS[parcours_actif.type])
        afficher_resume_parcours(parcours_actif, aujourd_hui)
        if st.button(
            "Reprendre mon suivi",
            key="accueil_reprendre_suivi",
            type="primary",
            icon=":material/arrow_forward:",
        ):
            st.switch_page("ecrans/mon_suivi.py")

    prochain_rdv = min(
        (
            fiche for fiche in profil.appointments
            if fiche.journey_id == parcours_actif.id
            and fiche.date is not None
            and fiche.date >= aujourd_hui
        ),
        key=lambda fiche: fiche.date,
        default=None,
    )
    if prochain_rdv is not None:
        with st.container(border=True):
            st.subheader("Prochain rendez-vous")
            st.write(f"{prochain_rdv.date:%d/%m/%Y} · {types_rdv[prochain_rdv.appointment_type]}")
            if st.button(
                "Ouvrir la fiche du prochain rendez-vous",
                key="accueil_prochain_rdv",
                icon=":material/calendar_month:",
            ):
                st.session_state["fiche_rdv_demandee"] = prochain_rdv.id
                st.switch_page("ecrans/mes_rendez_vous.py")
