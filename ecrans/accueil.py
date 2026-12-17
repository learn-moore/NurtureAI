from datetime import date

import streamlit as st

from ecrans import LIBELLES_PARCOURS
from nurtureai.interface.calendrier import date_paris
from nurtureai.interface.identite import ICONE_SEMAINES, style_accueil, titre_carte
from nurtureai.interface.etat_session import demarrer_nouveau_parcours
from nurtureai.modeles import ConceptionJourney, Journey, PregnancyJourney
from nurtureai.rendez_vous.fiches_rendez_vous import LIBELLES_TYPES as types_rdv
from nurtureai.suivi.evolution_semaines import charger_serie_candidate, situer_semaine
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
            jour = (aujourd_hui - details.last_period_date).days + 1
            if jour > 0:
                st.html(f'<div class="na-repere">Jour {jour} du cycle</div>')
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
                fiche = situer_semaine(charger_serie_candidate(), jours_sa)
            except (OSError, ValueError):
                st.caption("La fiche de la semaine est indisponible.")
            else:
                if fiche is not None:
                    st.page_link("ecrans/evolution.py", label=f"{fiche['week_sa']} SA · {fiche['title']}",
                                 icon=ICONE_SEMAINES)


style_accueil()

profil = st.session_state["profil"]
parcours_actif = next(
    (parcours for parcours in profil.journeys if parcours.id == profil.active_journey_id),
    None,
)

if parcours_actif is None:
    with st.container(key="bienvenue"):
        st.header("Accueil", anchor=False)
        st.subheader("Bienvenue", anchor=False)
        st.write("Que souhaitez-vous suivre aujourd’hui ?")

    conception, grossesse = st.columns(2)
    with conception, st.container(key="choix_conception"):
        titre_carte("suivi", "Conception")
        st.write("Suivez votre cycle, notez vos tests LH et retrouvez vos repères.")
        if st.button(
            "Démarrer le suivi conception",
            key="accueil_demarrer_conception",
            width="stretch", type="primary",
        ):
            demarrer_nouveau_parcours("conception")
            st.switch_page("ecrans/mon_suivi.py")

    with grossesse, st.container(key="choix_grossesse"):
        titre_carte("calendrier", "Grossesse")
        st.write("Explorez les semaines de grossesse et préparez vos rendez-vous.")
        if st.button(
            "Démarrer le suivi grossesse",
            key="accueil_demarrer_pregnancy",
            width="stretch", type="primary",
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
    aujourd_hui = date_paris()
    with st.container(key="parcours"):
        st.header("Accueil", anchor=False)
        st.subheader(LIBELLES_PARCOURS[parcours_actif.type], anchor=False)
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
        with st.container(key="prochain"):
            titre_carte("rendez-vous", "Prochain rendez-vous")
            st.write(f"{prochain_rdv.date:%d/%m/%Y} · {types_rdv[prochain_rdv.appointment_type]}")
            if st.button(
                "Ouvrir la fiche du prochain rendez-vous",
                key="accueil_prochain_rdv",
                icon=":material/calendar_month:",
            ):
                st.session_state["fiche_rdv_demandee"] = prochain_rdv.id
                st.switch_page("ecrans/mes_rendez_vous.py")

    else:
        with st.container(key="prochain"):
            titre_carte("calendrier", "Mon calendrier")
            st.page_link("ecrans/page_calendrier.py", label="Voir les repères du mois", icon=":material/arrow_forward:")
