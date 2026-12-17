from datetime import date

import streamlit as st
from nurtureai.interface.identite import titre_page

from nurtureai.interface.cycle import afficher_diagramme_cycle
from nurtureai.suivi.calculs import (
    calculer_age_depuis_dpa,
    calculer_age_depuis_dernieres_regles,
    calculer_jour_cycle,
    estimer_dpa,
    estimer_prochaines_regles,
    preparer_reperes_diagramme_cycle,
    simuler_fenetre_fertile,
)


titre_page("Outils de simulation", "outils", niveau="header")
with st.container(key="choix_outil"):
    st.caption("Les saisies de ces outils ne modifient pas votre parcours.")

    outil = st.radio(
        "Outil",
        ["Repères du cycle", "Repères de grossesse", "Ovulation et fenêtre fertile"],
        horizontal=True,
        key="outil_simulation",
    )
aujourdhui = date.today()

if outil == "Repères du cycle":
    debut = st.date_input("Premier jour des dernières règles", value=None, max_value=aujourdhui, format="DD/MM/YYYY", key="outil_cycle_date")
    duree = st.number_input("Durée moyenne du cycle (jours)", min_value=1, value=28, step=1, key="outil_cycle_duree")
    if debut is not None:
        try:
            prochaines = estimer_prochaines_regles(debut, duree)
        except (OverflowError, ValueError):
            st.info("La durée saisie dépasse la plage de dates de l’outil.")
        else:
            st.metric("Jour du cycle", calculer_jour_cycle(debut, aujourdhui))
            st.write(f"Prochaines règles estimées : {prochaines:%d/%m/%Y}.")
            st.caption("La durée réelle d’un cycle peut varier, en particulier si les cycles sont irréguliers.")
elif outil == "Repères de grossesse":
    methode = st.radio("Repère de départ", ["Dernières règles", "Date prévue d’accouchement"], key="outil_grossesse_methode")
    terme = st.selectbox("Durée de référence", [None, 280, 287], format_func=lambda choix: "Inconnue" if choix is None else f"{choix // 7} SA", key="outil_grossesse_terme")
    if methode == "Dernières règles":
        date_reference = st.date_input("Premier jour des dernières règles", value=None, max_value=aujourdhui, format="DD/MM/YYYY", key="outil_grossesse_regles")
    else:
        date_reference = st.date_input("Date prévue d’accouchement", value=None, format="DD/MM/YYYY", key="outil_grossesse_dpa")

    if date_reference is not None:
        try:
            if methode == "Dernières règles":
                semaines, jours = calculer_age_depuis_dernieres_regles(date_reference, aujourdhui)
                st.metric("Âge estimé", f"{semaines} SA + {jours} jours")
                if terme is not None:
                    dpa = estimer_dpa(date_reference, terme_reference_jours=terme)
                    st.write(f"Date prévue d’accouchement estimée : {dpa:%d/%m/%Y}.")
            elif terme is not None:
                semaines, jours = calculer_age_depuis_dpa(date_reference, aujourdhui, terme_reference_jours=terme)
                st.metric("Âge estimé", f"{semaines} SA + {jours} jours")
            else:
                st.info("Choisissez une durée de référence si vous souhaitez estimer les SA à partir de cette date.")
        except (OverflowError, ValueError) as erreur:
            st.info(str(erreur))
    st.caption("Ces repères sont indicatifs. Ils ne remplacent pas une datation médicale.")
else:
    st.warning(
        "Simulation à visée pédagogique. Un calendrier ne permet pas de "
        "prédire de façon fiable votre ovulation, même si vos cycles sont réguliers. "
        "N’utilisez pas ce simulateur pour guider vos rapports sexuels ou comme "
        "méthode contraceptive."
    )
    st.write(
        "L’ovulation correspond à la libération d’un ovule par un ovaire. "
        "Les spermatozoïdes peuvent survivre plusieurs jours, ce qui rend "
        "une fécondation possible après un rapport précédant l’ovulation. "
        "L’ovule reste fécondable environ 24 heures après sa libération. "
        "Les dates affichées ne permettent pas d’identifier des jours sans risque de grossesse."
    )
    mode = st.radio(
        "Mode du simulateur",
        ("Exemple fictif", "Saisie libre"),
        key="simulateur_mode",
    )
    if mode == "Exemple fictif":
        debut_simule = date(2026, 9, 12)
        duree_simulee = st.selectbox(
            "Durée du cycle fictif",
            (28, 30, 32),
            format_func=lambda duree: f"{duree} jours",
            key="simulateur_duree_cycle_fictif",
        )
    else:
        debut_simule = st.date_input(
            "Premier jour des dernières règles à simuler",
            value=None,
            min_value=date(1900, 1, 1),
            max_value=date.today(),
            format="DD/MM/YYYY",
            key="simulateur_date_regles",
        )
        duree_simulee = st.number_input(
            "Durée du cycle à simuler (jours)",
            min_value=1,
            value=28,
            step=1,
            key="simulateur_duree_cycle",
        )
    if debut_simule is None:
        st.info("Saisissez une date pour afficher la simulation.")
    else:
        try:
            fenetre = simuler_fenetre_fertile(debut_simule, duree_simulee)
        except OverflowError:
            st.info("La durée saisie dépasse la plage de dates du simulateur.")
        else:
            if fenetre is None:
                st.info(
                    "La convention ne peut pas placer ses six jours dans ce cycle. "
                    "Aucune date n’est affichée pour cette durée."
                )
            else:
                st.write(f"Premier jour du cycle simulé : {debut_simule:%d/%m/%Y}")
                st.write(
                    f"Ovulation simulée : {fenetre.ovulation:%d/%m/%Y} "
                    f"(jour {fenetre.jour_ovulation})"
                )
                st.write(
                    f"Fenêtre fertile simulée : du {fenetre.debut:%d/%m/%Y} "
                    f"au {fenetre.ovulation:%d/%m/%Y} inclus."
                )
                reperes = preparer_reperes_diagramme_cycle(
                    debut_simule,
                    debut_simule,
                    duree_cycle=duree_simulee,
                    duree_regles=1,
                )
                if reperes is not None:
                    st.caption("L’arc vert représente la fenêtre fertile simulée. L’étoile indique le jour d’ovulation simulé.")
                    afficher_diagramme_cycle(reperes, simulation=True)
    st.caption(
        "Le premier jour des règles compte comme jour 1. La simulation place "
        "l’ovulation au jour égal à la durée du cycle moins 14 et affiche les "
        "cinq jours précédents ainsi que ce jour. Ces six dates sont une convention "
        "de calcul. Les saisies restent dans le simulateur."
    )
    st.markdown(
        "[HAS, limites des méthodes de prédiction (R28)]"
        "(https://www.has-sante.fr/jcms/p_3632767/fr/sante-sexuelle-et-reproductive-volet-1-fertilite-et-sante-globale-volet-2-infertilite-exploration-en-1ere-intention)"
        " · [Assurance Maladie, ovulation et fécondité]"
        "(https://www.ameli.fr/assure/sante/themes/contraception-urgence/comprendre-contraception-urgence)"
        " · [ASRM, convention illustrée et fenêtre de six jours]"
        "(https://doi.org/10.1016/j.fertnstert.2021.10.007)"
    )
