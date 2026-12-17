import streamlit as st
from nurtureai.interface.identite import ICONE_SEMAINES, titre_page
from datetime import date
from nurtureai.interface.etat_session import (
    effacer_reperes_grossesse,
    effacer_reperes_conception,
    terminer_parcours_actif,
    changer_parcours_actif,
    reprendre_reperes_conception,
    reprendre_reperes_grossesse,
    demarrer_nouveau_parcours,
    reprendre_parcours_archive,
)
from nurtureai.suivi.calculs import (
    estimer_prochaines_regles, calculer_jour_cycle, valider_durees_cycle, calculer_age_depuis_dernieres_regles, estimer_semaines_grossesse,
    calculer_age_depuis_dpa, convertir_sa_en_sg, determiner_trimestre, calculer_progression_grossesse, estimer_dpa,
    preparer_reperes_diagramme_cycle,
)
from nurtureai.modeles import Appointment, ConceptionJourney, Journey, PregnancyJourney, UserProfile
from nurtureai.rendez_vous.fiches_rendez_vous import exporter_fiche_texte
from nurtureai.suivi.timeline import construire_timeline, choisir_etape_a_mettre_en_avant, calculer_jours_sa_timeline
from nurtureai.suivi.evolution_semaines import BORNE_JOURS
from nurtureai.suivi.fiches_hebdomadaires import charger_fiches_hebdomadaires, selectionner_fiche_semaine
from ecrans import LIBELLES_PARCOURS, ecran_du_parcours, grossesse_active_du_profil
from nurtureai.interface.lh import afficher_journal, comparer
from nurtureai.interface.cycle import afficher_diagramme_cycle
from nurtureai.interface.timeline import LIBELLES_POSITIONS, afficher_graphique_timeline


def afficher_reperes_historique(journey: Journey) -> None:
    """Affiche les dates, le statut et les repères enregistrés d’un parcours."""
    st.write(
        "Début du suivi :",
        journey.start_date.strftime("%d/%m/%Y"),
    )

    if journey.status == "active":
        st.write("Statut : en cours")
    else:
        st.write("Statut : terminé")
        st.write(
            "Fin du suivi :",
            journey.end_date.strftime("%d/%m/%Y"),
        )

    if isinstance(journey.details, ConceptionJourney):
        if journey.details.last_period_date is not None:
            st.write(
                "Dernières règles renseignées :",
                journey.details.last_period_date.strftime("%d/%m/%Y"),
            )

        st.write(
            "Durée moyenne du cycle :",
            journey.details.average_cycle_length,
            "jours",
        )
    elif isinstance(journey.details, PregnancyJourney):
        if journey.details.dating_method == "last_period":
            st.write(
                "Dernières règles renseignées :",
                journey.details.last_period_date.strftime("%d/%m/%Y"), # type: ignore
            )
        else:
            st.write(
                "DPA renseignée :",
                journey.details.estimated_due_date.strftime("%d/%m/%Y"), # type: ignore
            )


def lister_fiches_archivees(profil: UserProfile, archive: Journey) -> list[Appointment]:
    """Renvoie les fiches du parcours dans l’ordre des dates, puis les fiches sans date."""
    return sorted(
        (
            fiche for fiche in profil.appointments
            if fiche.journey_id == archive.id
        ),
        key=lambda fiche: (
            fiche.date is None,
            fiche.date or date.max,
        ),
    )


@st.dialog("Archive d’origine")
def ouvrir_archive_origine(profil: UserProfile, archive: Journey, numero: int) -> None:
    """Consulte l’archive d’origine en lecture seule depuis le parcours repris."""
    st.markdown(f"**Parcours {numero} · {LIBELLES_PARCOURS[archive.type]}**")
    st.caption("Archive en lecture seule.")
    afficher_reperes_historique(archive)
    if archive.resume_note:
        st.text(archive.resume_note)

    fiches = lister_fiches_archivees(profil, archive)
    if not fiches:
        st.caption("Aucune fiche de rendez-vous pour ce parcours.")
    for fiche in fiches:
        st.text(exporter_fiche_texte(fiche))


encart_parcours = st.container()
profil_initial = st.session_state["profil"]
parcours_initial = next(
    (journey for journey in profil_initial.journeys if journey.id == profil_initial.active_journey_id),
    None,
)
parcours = ecran_du_parcours(parcours_initial)

if parcours == "Projet de conception":
    suivi = st.session_state["suivi_conception"]
    choix_regularite = ["Je ne sais pas", "Régulier", "Irrégulier"]
    if "conception_duree_cycle" not in st.session_state:
        st.session_state["conception_duree_cycle"] = (
            suivi["duree_cycle"] if suivi is not None else 28
        )

    modification_cycle = st.popover("Modifier les repères du cycle", icon=":material/edit_calendar:")
    with modification_cycle, st.form("formulaire_conception"):
        dernieres_regles = st.date_input(
            "Premier jour de vos dernières règles",
            value = suivi["dernieres_regles"] if suivi is not None else None,
            max_value = date.today(),
            format = "DD/MM/YYYY",
            key="conception_dernieres_regles",
        )
        duree_cycle = st.number_input(
            "Durée moyenne de votre cycle, en jours",
            min_value = 1,
            step = 1,
            help = "28 jours est une valeur proposée. Adaptez-la à votre cycle.",
            key="conception_duree_cycle",
        )
        duree_regles = st.number_input(
            "Durée moyenne de vos règles, en jours",
            min_value = 1,
            value = suivi.get("duree_regles", 5) if suivi is not None else 5,
            step = 1,
            key="conception_duree_regles",
        )
        regularite_cycle = st.radio(
            "Votre cycle est-il généralement régulier ?",
            choix_regularite,
            index=(
                choix_regularite.index(suivi["regularite_cycle"]) if suivi is not None else 0
            ),
            key="conception_regularite",
        )

        formulaire_envoye = st.form_submit_button("Calculer mes repères")

    if formulaire_envoye:
        if dernieres_regles is None:
            st.error("Renseignez le premier jour de vos dernières règles.")
        else:
            try:
                valider_durees_cycle(duree_cycle, duree_regles)
            except ValueError as erreur:
                st.error(str(erreur))
            else:
                st.session_state["suivi_conception"] = {
                    "dernieres_regles": dernieres_regles,
                    "duree_cycle": duree_cycle,
                    "duree_regles": duree_regles,
                    "regularite_cycle": regularite_cycle,
                }

    suivi = st.session_state["suivi_conception"]

    if suivi is not None:
        jour_cycle = calculer_jour_cycle(
            suivi["dernieres_regles"], date.today(),
        )
        st.metric("Jour du cycle", jour_cycle)

        prochaines_regles = estimer_prochaines_regles(
            suivi["dernieres_regles"], suivi["duree_cycle"],
        )

        st.write(
            "Prochaines règles estimées : ",
            prochaines_regles.strftime("%d/%m/%Y"),
        )

        if prochaines_regles < date.today():
            st.info(
                "La date estimée des prochaines règles est passée. Si de nouvelles règles ont commencé, actualiser leur date de " \
                "début dans le formulaire. Sinon, conservez les informations actuelles. Cette estimation ne permet pas de conclure" \
                "à une grossesse ou à un problème de santé."
            )

        if suivi["regularite_cycle"] == "Régulier":
            st.caption(
                "Cette date est une estimation basée sur les informations renseignées. La durée réelle du cycle peut varier."
            )
        else:
            st.warning(
                "La régularité de votre cycle est inconnue ou vous avez indiqué un cycle irrégulier. " \
                "La date estimée des prochaines règles est donc à interpréter avec davantage de prudence."
            )

    profil = st.session_state["profil"]

    parcours_actif = next(
        (
            journey
            for journey in profil.journeys
            if journey.id == profil.active_journey_id
        ),
        None,
    )

    if (
        suivi is not None
        and parcours_actif is not None
        and parcours_actif.type == "conception"
    ):
        cycles = parcours_actif.journal_lh.cycles
        choix_cycle = None
        changement = cycles and suivi["dernieres_regles"] != cycles[-1].debut
        if changement:
            choix_cycle = st.radio(
                "Le début des règles change. Que souhaitez-vous faire ?",
                ["Corriger le cycle actuel", "Déclarer un nouveau cycle"],
                index=None, key=f"cycle_lh_{parcours_actif.id}_{suivi['dernieres_regles']}",
            )
            st.caption("Les dates des tests sont conservées. Vérifiez ensuite les tests à rattacher.")
        if st.button(
            "Enregistrer les repères validés dans le parcours actif",
            key="enregistrer_reperes_conception", disabled=bool(changement and not choix_cycle),
        ):
            regularites = {
                "Régulier": "regular",
                "Irrégulier": "irregular",
                "Je ne sais pas": "unknown",
            }

            try:
                reperes = ConceptionJourney(
                    last_period_date=suivi["dernieres_regles"],
                    average_cycle_length=suivi["duree_cycle"],
                    period_length=suivi["duree_regles"],
                    cycle_regularity=regularites[suivi["regularite_cycle"]], # type: ignore
                )

                nouveau_profil = profil.renseigner_reperes_actifs(
                    reperes, nouveau_cycle=choix_cycle == "Déclarer un nouveau cycle"
                )

            except ValueError as erreur:
                st.error(str(erreur))
            else:
                st.session_state["profil"] = nouveau_profil
                st.success("Repères enregistrés dans le parcours actif.")

    if (
        parcours_actif is not None
        and isinstance(parcours_actif.details, ConceptionJourney)
    ):
        modification_cycle.button(
            "Reprendre les repères enregistrés",
            key="reprendre_reperes_conception",
            on_click=reprendre_reperes_conception,
        )

        modification_cycle.caption("Cette action remplace les champs du formulaire par les repères du parcours actif.")

    if parcours_actif and parcours_actif.type == "conception":
        profil_lh = st.session_state["profil"]
        afficher_journal(next(p for p in profil_lh.journeys if p.id == profil_lh.active_journey_id))

    with st.expander("Réinitialiser la saisie conception"):
        confirmation_effacement = st.checkbox(
            "Je confirme vouloir vider la saisie temporaire. Les repères enregistrés dans les parcours seront conservés.",
            key="confirmer_effacement_conception",
        )

        st.button(
            "Réinitialiser la saisie conception",
            disabled=not confirmation_effacement,
            key="effacer_reperes_conception",
            on_click=effacer_reperes_conception,
        )
elif parcours == "Grossesse en cours":
    onglet_resume, onglet_timeline = st.tabs(["Résumé", "Timeline"])

    with onglet_resume:
        suivi_grossesse = st.session_state["suivi_grossesse"]

        libelles_datation = {
            "dernieres_regles": "Date des dernières règles",
            "dpa": "Date prévue d'accouchement connue",
        }

        if suivi_grossesse is not None and "methode_datation_grossesse" not in st.session_state:

            st.session_state["methode_datation_grossesse"] = suivi_grossesse["methode_datation"]

            if suivi_grossesse["methode_datation"] == "dernieres_regles":
                cle_date = "date_regles_grossesse"
            else:
                cle_date = "date_accouchement_grossesse"

            st.session_state[cle_date] = suivi_grossesse["date_reference"]


        modification_datation = st.popover("Modifier les repères de datation", icon=":material/edit_calendar:")
        with modification_datation:
            methode_datation = st.radio(
                "Quel repère souhaitez-vous utiliser ?",
                options = list(libelles_datation),
                format_func = lambda identifiant: libelles_datation[identifiant],
                key = "methode_datation_grossesse",
            )

            for cle in ["date_regles_grossesse", "date_accouchement_grossesse"]:
                if cle not in st.session_state:
                    st.session_state[cle] = None

            if "terme_reference_grossesse" not in st.session_state:
                st.session_state["terme_reference_grossesse"] = (
                    suivi_grossesse.get("term_reference_days")
                    if suivi_grossesse is not None
                    else None
                )

            with st.form("formulaire_grossesse"):
                if methode_datation == "dernieres_regles":
                    date_reference = st.date_input(
                        "Premier jour de vos dernières règles",
                        max_value=date.today(),
                        format="DD/MM/YYYY",
                        key="date_regles_grossesse",
                    )
                else:
                    date_reference = st.date_input(
                        "Date prévue d'accouchement",
                        format="DD/MM/YYYY",
                        key="date_accouchement_grossesse",
                    )

                duree_reference = st.selectbox(
                    "Convention de calcul du terme (40 ou 41 SA)",
                    options=[None, 280, 287],
                    format_func=lambda valeur: {
                        None: "Je ne sais pas",
                        280: "40 SA",
                        287: "41 SA",
                    }[valeur],
                    key="terme_reference_grossesse",
                    help=(
                        "Choix explicite pour simuler les repères. Si la convention de votre suivi est inconnue, gardez « Je ne sais pas ». Une DPA saisie est conservée telle quelle."
                    ),
                )

                grossesse_envoyee = st.form_submit_button("Valider mes repères")

        if grossesse_envoyee:
            if date_reference is None:
                st.error("Renseignez une date pour continuer.")
            else:
                st.session_state["suivi_grossesse"] = {
                    "methode_datation": methode_datation,
                    "date_reference": date_reference,
                    "term_reference_days": duree_reference,
                }

        suivi_grossesse = st.session_state["suivi_grossesse"]

        if suivi_grossesse is not None:
            age_sa_jours = None
            dpa_affichee = None

            st.caption("Repères issus de la dernières saisie validée.")
            st.write(
                "Repère choisi :",
                libelles_datation[suivi_grossesse["methode_datation"]],
                )
            st.write(
                "Date renseignée :",
                suivi_grossesse["date_reference"].strftime("%d/%m/%Y"),
                )

            if suivi_grossesse["methode_datation"] == "dernieres_regles":
                semaines, jours = calculer_age_depuis_dernieres_regles(
                    suivi_grossesse["date_reference"], date.today(),
                )

                age_sa_jours = semaines * 7 + jours

                st.metric(
                    "Âge estimé depuis les dernières règles",
                    f"{semaines} SA + {jours} jours",
                )

                terme_dpa = suivi_grossesse.get("term_reference_days")

                if terme_dpa is not None:
                    dpa_estimee = estimer_dpa(
                        suivi_grossesse["date_reference"],
                        terme_reference_jours=terme_dpa,
                    )

                    dpa_affichee = dpa_estimee

                    st.write(f"DPA estimée : {dpa_estimee:%d/%m/%Y}")

                    st.caption(
                        f"Estimation depuis les dernières règles avec une durée de {terme_dpa // 7} SA. Elle ne remplace pas une datation médicale."
                    )
                else:
                    st.info("DPA non estimée : aucune durée de référence renseignée.")

                age_sg = estimer_semaines_grossesse(
                    suivi_grossesse["date_reference"],
                    date.today(),
                )

                if age_sg is None:
                    st.info("Estimation en SG non affichable avant 2 SA.")
                else:
                    semaines_sg, jours_sg = age_sg

                    st.metric(
                        "Semaines de grossesse estimées",
                        f"{semaines_sg} SG + {jours_sg} jours",
                    )

                st.caption(
                    "SA : semaines d’aménorrhée, comptées depuis le premier jour des dernières règles. SG : semaines de grossesse estimées ici en retirant 14 jours. " \
                    "Ce décalage conventionnel peut ne pas correspondre à la date réelle de fécondation et ne remplace pas une datation médicale. "
                    "[Source : Assurance Maladie] (https://www.ameli.fr/assure/sante/devenir-parent/grossesse/grossesse-en-bonne-sante/grossesse/premiers-symptomes-grossesse)"
                )
            else:
                dpa_affichee = suivi_grossesse["date_reference"]
                duree_validee = suivi_grossesse.get("term_reference_days")

                if duree_validee is None:
                    st.info("DPA conservée. Le calcul des SA nécessite une convention renseignée.")
                else:
                    try:
                        semaines, jours = calculer_age_depuis_dpa(
                            suivi_grossesse["date_reference"],
                            date.today(),
                            terme_reference_jours=duree_validee,
                        )
                    except ValueError as erreur:
                        st.warning(str(erreur))
                    else:
                        age_sa_jours = semaines * 7 + jours

                        st.metric(
                            "Âge estimé à partir de la DPA",
                            f"{semaines} SA + {jours} jours",
                        )

                        age_sg = convertir_sa_en_sg(semaines, jours)

                        if age_sg is None:
                            st.info("Estimation en SG non affichable avant 2 SA.")
                        else:
                            semaines_sg, jours_sg = age_sg

                            st.metric(
                                "Semaines de grossesse estimées",
                                f"{semaines_sg} SG + {jours_sg} jours",
                            )

                        st.caption(
                            f"Convention renseignée : {duree_validee // 7} SA. Les SG sont estimées en retirant 14 jours aux SA. "
                            "Ce calcul ne détermine pas la date réelle de fécondation, ne modifie pas votre DPA et ne remplace pas une datation médicale."
                        )

            if dpa_affichee is not None and dpa_affichee < date.today():
                st.info(
                    "La DPA affichée est passée. Ce repère de calendrier ne permet pas de conclure à un accouchement ou à un problème de santé. "
                    "Votre parcours reste inchangé."
                )

            if age_sa_jours is not None:
                trimestre = determiner_trimestre(
                    age_sa_jours,
                    debut_deuxieme=14 * 7,
                    debut_troisieme=28 * 7,
                )

                st.write(f"Trimestre estimé : {trimestre}")

                st.caption(
                    "Repère pédagogique : deuxième trimestre à 14 SA, troisième à 28 SA. Ces seuils ne définissent pas le calendrier de vos examens. "
                    "[Source : ACOG](https://www.acog.org/womens-health/faqs/how-your-fetus-grows-during-pregnancy)"
                )

            duree_progression = suivi_grossesse.get("term_reference_days")

            if age_sa_jours is not None and duree_progression is not None:
                progression = calculer_progression_grossesse(
                    age_sa_jours,
                    terme_reference_jours=duree_progression,
                )

                st.progress(
                    progression,
                    text=f"Progression chronologique indicative : {progression:.0%}",
                )

                st.caption(
                    "Cette proportion compare l’âge estimé à la durée de référence renseignée. Elle ne représente ni un état de santé ni une probabilité d’accouchement. "
                    "Atteindre 100 % ne termine pas votre parcours."
                )

            with st.expander("Réinitialiser la saisie grossesse"):
                confirmation_effacement = st.checkbox(
                    "Je confirme vouloir vider la saisie temporaire. Les repères enregistrés dans les parcours seront conservés.",
                    key = "confirmer_effacement_grossesse",
                )

                st.button(
                    "Réinitialiser la saisie grossesse",
                    disabled = not confirmation_effacement,
                    key = "effacer_reperes_grossesse",
                    on_click = effacer_reperes_grossesse,
                )

        profil = st.session_state["profil"]

        parcours_actif = next(
            (
                journey
                for journey in profil.journeys
                if journey.id == profil.active_journey_id
            ),
            None,
        )

        if (
            suivi_grossesse is not None
            and parcours_actif is not None
            and parcours_actif.type == "pregnancy"
        ):
            if st.button(
                "Enregistrer les repères validés dans le parcours actif",
                key="enregistrer_reperes_grossesse",
            ):
                try:
                    if suivi_grossesse["methode_datation"] == "dernieres_regles":
                        reperes = PregnancyJourney(
                            dating_method="last_period",
                            last_period_date=suivi_grossesse["date_reference"],
                            term_reference_days=suivi_grossesse.get(
                                "term_reference_days"
                            ),
                            dating_rule_version=(
                                "sa-reference-v1"
                                if suivi_grossesse.get("term_reference_days") is not None
                                else None
                            ),
                        )
                    else:
                        reperes = PregnancyJourney(
                            dating_method="due_date",
                            estimated_due_date=suivi_grossesse["date_reference"],
                            term_reference_days=suivi_grossesse.get(
                                "term_reference_days"
                            ),
                            dating_rule_version=(
                                "sa-reference-v1"
                                if suivi_grossesse.get("term_reference_days")
                                is not None
                                else None
                            ),
                        )

                    nouveau_profil = profil.renseigner_reperes_actifs(reperes)
                except ValueError as erreur:
                    st.error(str(erreur))
                else:
                    st.session_state["profil"] = nouveau_profil
                    st.success("Repères enregistrés dans le parcours actif.")

        if (
            parcours_actif is not None
            and isinstance(parcours_actif.details, PregnancyJourney)
        ):
            modification_datation.button(
                "Reprendre les repères enregistrés",
                key="reprendre_reperes_grossesse",
                on_click=reprendre_reperes_grossesse,
            )

            modification_datation.caption("Cette action remplace la méthode et les champs du formulaire par les repères du parcours actif.")

    grossesse_active = grossesse_active_du_profil(st.session_state["profil"])

    with onglet_timeline:
        st.subheader("Les étapes de mon suivi grossesse")

        with st.expander("Déclaration de grossesse"):
            st.write(
                "La déclaration est une démarche de début de grossesse. "
                "Demandez lors du premier rendez-vous prénatal si elle sera transmise "
                "en ligne ou si un formulaire vous sera remis."
            )
            st.markdown(
                "[Consulter les démarches selon votre régime]"
                "(https://www.service-public.gouv.fr/particuliers/vosdroits/F968)"
            )
            st.caption("Source : Service Public / DILA, fiche vérifiée le 30 octobre 2026.")

        with st.expander("Préparation à la naissance et à la parentalité"):
            st.write(
                "Les séances permettent d’aborder la naissance et les premiers jours avec le bébé. "
                "Lors du suivi, demandez à votre sage-femme ou à votre médecin quels thèmes "
                "seront abordés et comment organiser les séances."
            )
            st.markdown(
                "[Consulter le guide de l’Assurance Maladie sur la préparation à la naissance]"
                "(https://www.ameli.fr/assure/sante/devenir-parent/grossesse/grossesse-en-bonne-sante/grossesse/preparation-parentalite)"
            )

        if grossesse_active is None:
            st.info("Démarrez un parcours grossesse pour consulter ses étapes de suivi.")
        else:
            st.caption(
                "Les étapes utilisent les repères enregistrés du parcours actif. Une période passée ne signifie pas qu’un examen a été réalisé."
            )

            try:
                aujourd_hui_timeline = date.today()
                elements_timeline = construire_timeline(
                    grossesse_active.details,
                    aujourd_hui_timeline,
                )
                jours_sa_timeline = calculer_jours_sa_timeline(
                    grossesse_active.details,
                    aujourd_hui_timeline,
                )
            except ValueError:
                st.warning(
                    "Les étapes de suivi sont indisponibles. Vérifiez les repères enregistrés ; si le problème persiste, le contenu doit être vérifié."
                )
            else:
                if not elements_timeline:
                    st.info("Aucune fiche de suivi disponible pour le moment.")

                repere = choisir_etape_a_mettre_en_avant(elements_timeline)

                if repere is not None:
                    titre_repere = (
                        "Repère actuel"
                        if repere["position"] == "current"
                        else "Prochaine période disponible"
                    )

                    st.write(f"**{titre_repere}**")
                    st.text(repere["etape"]["title"])
                    st.caption("Repère parmi les fiches disponibles. Consultez le détail et les sources ci-dessous.")

                elif elements_timeline:
                    if any(
                        element["position"] == "unknown"
                        for element in elements_timeline
                    ):
                        st.info("Complétez les repères de datation enregistrés pour situer les étapes de suivi.")
                    else:
                        st.info("Aucune prochaine période dans les fiches disponibles. Cela ne signifie pas que le suivi est terminé.")

                afficher_graphique_timeline(elements_timeline, jours_sa_timeline)

                for element in elements_timeline:
                    etape = element["etape"]
                    position = element["position"]

                    with st.expander(etape["title"]):
                        st.caption(LIBELLES_POSITIONS[position])

                        if position == "unknown":
                            st.info("Les repères enregistrés ne permettent pas de situer cette étape dans le temps.")

                        for champ, titre in (
                            ("when", "Quand ?"),
                            ("why", "Pourquoi ?"),
                            ("how", "Comment cela se déroule généralement ?"),
                        ):
                            st.write(f"**{titre}**")
                            st.text(etape[champ])

                        st.write("**Questions possibles**")

                        for numero, question in enumerate(
                            etape["questions"],
                            start=1,
                        ):
                            st.text(f"{numero}. {question}")

                        source = etape["source"]
                        st.text(source["title"])
                        st.caption(
                            f"Source : {source['name']} ; "
                            f"consultée le {source['retrieved_at']}."
                        )
                        st.link_button(
                            "Consulter la source",
                            source["url"],
                        )
                        for secondaire in etape.get(
                            "secondary_sources", []
                        ):
                            st.write("**Source secondaire**")
                            st.text(secondaire["title"])
                            st.caption(
                                f"{secondaire['name']} ; "
                                f"consultée le {secondaire['retrieved_at']}. "
                                "Référence de recoupement ; "
                                "son texte n’est pas reproduit."
                            )
                            st.link_button(
                                "Consulter la référence secondaire",
                                secondaire["url"],
                            )
                            st.link_button(
                                "Conditions de réutilisation",
                                secondaire["terms_url"],
                            )

    with onglet_resume:
        st.subheader("Ma fiche de la semaine")
        if grossesse_active is None:
            st.info("Le guide est réservé aux parcours grossesse actifs.")
        else:
            st.page_link("ecrans/evolution.py", label="Bébé semaine par semaine · Guide illustré de 0 à 42 SA",
                         icon=ICONE_SEMAINES)
            st.caption("Le guide utilise les repères enregistrés du parcours actif.")

            try:
                jours_fiche = calculer_jours_sa_timeline(
                    grossesse_active.details,
                    date.today(),
                )

                fiche_semaine = None

                if jours_fiche is not None:
                    fiche_semaine = selectionner_fiche_semaine(
                        charger_fiches_hebdomadaires(),
                        jours_fiche,
                    )
            except ValueError:
                st.warning("La fiche hebdomadaire est indisponible : les repères ou le contenu doivent être vérifiés.")
            else:
                if jours_fiche is None:
                    st.info("Complétez les repères enregistrés pour déterminer la semaine SA.")
                elif fiche_semaine is None:
                    if jours_fiche > BORNE_JOURS:
                        st.info("Le repère enregistré dépasse la fin du guide.")
                else:
                    st.caption(f"Lecture complémentaire · {jours_fiche // 7} SA révolues.")
                    st.text(fiche_semaine["title"])
                    st.text(fiche_semaine["body"])

                    attribution = fiche_semaine.get("attribution")
                    mode = attribution["mode"] if attribution is not None else None

                    if mode == "licence":
                        st.text(attribution["text"]) # type: ignore
                        st.link_button(
                            "Licence de la fiche hebdomadaire",
                            attribution["url"], # type: ignore
                        )
                    else:
                        source = fiche_semaine["source"]
                        st.text(source["title"])
                        st.caption(
                            f"Source : {source['name']} ; "
                            f"consultée le {source['retrieved_at']}."
                        )
                        st.link_button(
                            "Source de la fiche hebdomadaire",
                            source["url"],
                        )

                        if mode == "reference":
                            st.link_button(
                                attribution["text"], # type: ignore
                                attribution["url"], # type: ignore
                            )

                    secondaires = fiche_semaine.get("secondary_sources", [])

                    if secondaires:
                        with st.expander("Références complémentaires"):
                            st.caption("Documents utilisés pour recouper les informations de cette fiche.")

                            for secondaire in secondaires:
                                st.text(secondaire["title"])
                                st.caption(
                                    f"{secondaire['name']} ; "
                                    f"consultée le {secondaire['retrieved_at']}."
                                )
                                st.link_button(
                                    f"Consulter : {secondaire['title']}",
                                    secondaire["url"],
                                )


commandes_parcours = st.container()

with encart_parcours:
    titre_page("Mon parcours actif", "suivi")

    profil = st.session_state["profil"]

    types_parcours = {
        "Projet de conception": "conception",
        "Grossesse en cours": "pregnancy",
    }

    if profil.active_journey_id is None:
        st.write("Aucun parcours actif.")

        st.caption(
            "Le démarrage réinitialise les saisies temporaires des formulaires. Les parcours déjà enregistrés restent dans l’historique."
        )

        if parcours is None:
            st.page_link("ecrans/accueil.py", label="Démarrer un suivi depuis Accueil")
            st.page_link("ecrans/outils_simulation.py", label="Ouvrir les outils de simulation")
        else:
            commandes_parcours.button(
                f"Démarrer le parcours : {parcours}",
                key="demarrer_parcours",
                on_click=demarrer_nouveau_parcours,
                args=(types_parcours[parcours],),
            )
    else:
        for journey in profil.journeys:
            if journey.id == profil.active_journey_id:
                libelle = (
                    "Projet de conception"
                    if journey.type == "conception"
                    else "Grossesse en cours"
                )

                with st.container(key="resume_parcours"):
                    st.write(f"**{libelle}**")
                    st.write(
                        "Suivi commencé le",
                        journey.start_date.strftime("%d/%m/%Y"),
                    )
                    st.page_link("ecrans/mes_rendez_vous.py", label="Ouvrir Mes rendez-vous")

                reperes_actifs = journey.details
                aujourd_hui = date.today()

                if isinstance(reperes_actifs, ConceptionJourney):
                    reperes_cycle = preparer_reperes_diagramme_cycle(
                        reperes_actifs.last_period_date,
                        aujourd_hui,
                        duree_cycle=reperes_actifs.average_cycle_length,
                        duree_regles=reperes_actifs.period_length,
                    )
                    if reperes_cycle is None:
                        st.info("Renseignez le début des dernières règles pour afficher les repères du cycle.")
                    else:
                        with st.container(key="chiffres"):
                            jour_col, date_col = st.columns(2)
                        jour_col.metric("Jour du cycle (suivi actif)", reperes_cycle.jour_cycle)
                        prochaines_regles = reperes_cycle.prochaines_regles_estimees
                        if prochaines_regles is None:
                            st.caption("La date estimée dépasse la plage de dates disponible.")
                        else:
                            date_col.metric(
                                "Prochaines règles estimées (suivi actif)",
                                prochaines_regles.strftime("%d/%m/%Y"),
                            )
                        if reperes_cycle.jour_dans_cycle_de_reference is None:
                            st.caption("Actualisez les repères si de nouvelles règles ont commencé.")
                        afficher_diagramme_cycle(reperes_cycle, tests_lh=journey.journal_lh.par_jour(actif=True))
                        if st.session_state.get("conception_diagramme_simulation"):
                            comparer(journey)

                elif isinstance(reperes_actifs, PregnancyJourney):
                    dpa = reperes_actifs.estimated_due_date
                    if (
                        reperes_actifs.dating_method == "last_period"
                        and reperes_actifs.last_period_date is not None
                        and reperes_actifs.term_reference_days is not None
                    ):
                        dpa = estimer_dpa(
                            reperes_actifs.last_period_date,
                            terme_reference_jours=reperes_actifs.term_reference_days,
                        )
                    chiffres = st.container(key="chiffres", horizontal=True)
                    if dpa is not None:
                        chiffres.metric("DPA (suivi actif)", dpa.strftime("%d/%m/%Y"))
                    try:
                        jours_sa = calculer_jours_sa_timeline(reperes_actifs, aujourd_hui)
                    except ValueError as erreur:
                        st.warning(str(erreur))
                    else:
                        if jours_sa is not None:
                            semaines, jours = divmod(jours_sa, 7)
                            chiffres.metric("Âge estimé (suivi actif)", f"{semaines} SA + {jours} jours")
                            age_sg = convertir_sa_en_sg(semaines, jours)
                            if age_sg is not None:
                                chiffres.metric(
                                    "Semaines de grossesse estimées (suivi actif)",
                                    f"{age_sg[0]} SG + {age_sg[1]} jours",
                                )
                            trimestre = determiner_trimestre(
                                jours_sa, debut_deuxieme=14 * 7, debut_troisieme=28 * 7
                            )
                            chiffres.metric("Trimestre estimé (suivi actif)", trimestre)
                            st.caption("Convention pédagogique : début des deuxième et troisième trimestres à 14 et 28 SA, selon l’ACOG.")
                            terme = reperes_actifs.term_reference_days
                            if terme is not None:
                                progression = calculer_progression_grossesse(
                                    jours_sa, terme_reference_jours=terme
                                )
                                st.progress(
                                    progression,
                                    text=f"Progression chronologique du suivi actif : {progression:.0%}",
                                )
                                st.caption("Repère indicatif fondé sur la durée de référence. Il ne mesure pas l’état de santé.")
                        else:
                            st.caption("Les SA nécessitent une durée de référence enregistrée.")

                with commandes_parcours, st.expander("Terminer ce parcours"):
                    confirmation_fin = st.checkbox(
                        "Je confirme vouloir terminer ce parcours. Il restera dans mon historique.",
                        key="confirmer_fin_parcours",
                    )

                    st.button(
                        "Terminer mon parcours",
                        disabled=not confirmation_fin,
                        key="terminer_parcours_actif",
                        on_click=terminer_parcours_actif,
                    )

                destination = (
                    "grossesse"
                    if journey.type == "conception"
                    else "conception"
                )

                with commandes_parcours, st.expander("Changer de parcours"):
                    st.caption(
                        "Les saisies temporaires seront réinitialisées. Enregistrez les repères à conserver dans le parcours actuel avant de confirmer."
                    )
                    confirmation_changement = st.checkbox(
                        f"Je confirme vouloir terminer le parcours actuel et démarrer un parcours {destination}. L’ancien parcours restera dans mon historique.",
                        key="confirmer_changement_parcours",
                    )

                    st.button(
                        f"Passer au parcours {destination}",
                        disabled=not confirmation_changement,
                        key="changer_parcours_actif",
                        on_click=changer_parcours_actif,
                    )

st.subheader("Historique des parcours")

profil = st.session_state["profil"]
actif = next(
    (parcours for parcours in profil.journeys if parcours.id == profil.active_journey_id),
    None,
)
message_copie = st.session_state.pop("message_copie_archive", None)
if message_copie:
    st.success(message_copie)

if not profil.journeys:
    st.write("Aucun parcours enregistré.")
else:
    numeros_parcours = {
        parcours.id: numero for numero, parcours in enumerate(profil.journeys, start=1)
    }
    archives = {journey.id: journey for journey in profil.journeys if journey.status == "completed"}
    for numero, journey in enumerate(profil.journeys, start=1):
        with st.expander(
            f"Parcours {numero} : {LIBELLES_PARCOURS[journey.type]}"
        ):
            afficher_reperes_historique(journey)

            if journey.resumed_from_id is not None:
                origine = archives[journey.resumed_from_id]
                numero_origine = numeros_parcours[origine.id]
                if st.button(
                    f"Repris depuis le parcours {numero_origine}",
                    key=f"voir_origine_{journey.id}",
                    icon=":material/history:",
                ):
                    ouvrir_archive_origine(profil, origine, numero_origine)
                if journey.resume_note:
                    st.text(journey.resume_note)

            if journey.status == "completed":
                if profil.active_journey_id is None:
                    with st.form(f"reprise_archive_{journey.id}"):
                        st.caption(
                            "La reprise crée un suivi du même type, avec des repères à renseigner. "
                            "Les rendez-vous restent dans l’archive."
                        )
                        st.text_area(
                            "Commentaire de reprise (facultatif)",
                            max_chars=500,
                            key=f"commentaire_reprise_{journey.id}",
                        )
                        st.form_submit_button(
                            "Reprendre ce parcours",
                            key=f"reprendre_archive_{journey.id}",
                            on_click=reprendre_parcours_archive,
                            args=(journey.id,),
                        )
                else:
                    st.caption("Terminez le suivi actif pour reprendre ce parcours.")

                st.write("Rendez-vous de ce parcours")
                st.caption("Fiches archivées en lecture seule.")

                if st.button(
                    "Consulter ce parcours dans Calendrier",
                    key=f"consulter_calendrier_archive_{journey.id}",
                ):
                    st.session_state["calendrier_archive_demandee"] = journey.id
                    st.switch_page("ecrans/page_calendrier.py")

                fiches_archivees = lister_fiches_archivees(profil, journey)

                if not fiches_archivees:
                    st.caption(
                        "Aucune fiche de rendez-vous pour ce parcours."
                    )

                for fiche_archivee in fiches_archivees:
                    st.text(exporter_fiche_texte(fiche_archivee))

                    if actif is not None and actif.resumed_from_id == journey.id:
                        deja_copiee = any(
                            fiche.journey_id == actif.id and fiche.copied_from_id == fiche_archivee.id
                            for fiche in profil.appointments
                        )
                        if deja_copiee:
                            st.caption("Cette fiche a été copiée dans Mes rendez-vous.")
                        elif st.button(
                            "Copier cette fiche sans date",
                            key=f"copier_fiche_archivee_{fiche_archivee.id}",
                        ):
                            st.session_state["profil"] = profil.copier_fiche_archivee(fiche_archivee.id)
                            st.session_state["message_copie_archive"] = "La copie sans date est disponible dans Mes rendez-vous."
                            st.rerun()

                    st.download_button(
                        label="Télécharger cette fiche archivée (.txt)",
                        data=exporter_fiche_texte(
                            fiche_archivee
                        ).encode("utf-8"),
                        file_name=(
                            f"nurtureai-rendez-vous-{fiche_archivee.id}.txt"
                        ),
                        mime="text/plain; charset=utf-8",
                        key=f"telecharger_archive_rdv_{fiche_archivee.id}",
                        on_click="ignore",
                    )
