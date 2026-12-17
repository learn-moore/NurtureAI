import streamlit as st
from nurtureai.interface.identite import titre_page
from datetime import date, datetime, timezone
from nurtureai.modeles import Appointment, THEMES_RENDEZ_VOUS
from nurtureai.rendez_vous.fiches_rendez_vous import exporter_fiche_texte, LIBELLES_TYPES as types_rdv, LIBELLES_THEMES as libelles_themes_rdv
from nurtureai.interface.assistant import afficher_preparation_rendez_vous
from ecrans import LIBELLES_PARCOURS


titre_page("Mes rendez-vous", "rendez-vous")

message_modification = st.session_state.pop(
    "message_modification_rdv",
    None,
)

if message_modification:
    st.success(message_modification)

message_suppression = st.session_state.pop(
    "message_suppression_rdv",
    None,
)

if message_suppression:
    st.success(message_suppression)

profil = st.session_state["profil"]
parcours_rdv = next(
    (
        journey for journey in profil.journeys
        if journey.id == profil.active_journey_id
    ),
    None,
)

if parcours_rdv is None:
    st.info("Démarrez un parcours pour créer une fiche de rendez-vous.")
    st.page_link("ecrans/accueil.py", label="Démarrer un suivi depuis Accueil")
else:
    fiche_demandee = st.session_state.get("fiche_rdv_demandee")
    fiche_mise_en_avant = st.container()

    if st.session_state.pop(f"vider_rdv_{parcours_rdv.id}", False):
        st.session_state[f"type_rdv_{parcours_rdv.id}"] = "other"
        st.session_state[f"date_rdv_{parcours_rdv.id}"] = None
        st.session_state[f"themes_rdv_{parcours_rdv.id}"] = []
        st.session_state[f"notes_rdv_{parcours_rdv.id}"] = ""
        st.session_state[f"questions_rdv_{parcours_rdv.id}"] = ""
        st.success("Fiche ajoutée au profil.")

    with st.container(
        key="creation_rdv", horizontal=True, vertical_alignment="center",
        horizontal_alignment="distribute",
    ):
        st.caption(f"Parcours actif · {LIBELLES_PARCOURS[parcours_rdv.type]}")
        creation_rdv = st.popover("Nouveau rendez-vous", type="primary", icon=":material/add:")

    with creation_rdv, st.form(f"nouveau_rdv_{parcours_rdv.id}"):
        type_rdv = st.selectbox(
            "Type de rendez-vous",
            options=list(types_rdv),
            index=4,
            format_func=lambda valeur: types_rdv[valeur],
            key=f"type_rdv_{parcours_rdv.id}",
        )

        date_rdv = st.date_input(
            "Date du rendez-vous, si connue",
            value=None,
            format="DD/MM/YYYY",
            key=f"date_rdv_{parcours_rdv.id}",
        )

        themes_rdv = st.multiselect(
            "Thèmes à aborder",
            options=THEMES_RENDEZ_VOUS,
            placeholder="Choisir des thèmes",
            format_func=lambda valeur: libelles_themes_rdv[valeur],
            help="Facultatif. Vous pouvez sélectionner plusieurs thèmes.",
            key=f"themes_rdv_{parcours_rdv.id}",
        )

        notes_rdv = st.text_area(
            "Notes pour le rendez-vous",
            max_chars=5000,
            help=("Facultatif, 5 000 caractères maximum. Ces notes restent telles que vous les saisissez."),
            key=f"notes_rdv_{parcours_rdv.id}",
        )

        questions_rdv = st.text_area(
            "Questions à poser",
            help=("Facultatif. Une question par ligne, 30 questions maximum et 500 caractères par question. Les lignes vides sont ignorées."),
            key=f"questions_rdv_{parcours_rdv.id}",
        )

        creer_rdv = st.form_submit_button(
            "Créer la fiche",
            key="creer_rendez_vous",
        )

    if creer_rdv:
        try:
            fiche = Appointment(
                journey_id=parcours_rdv.id,
                appointment_type=type_rdv, # type: ignore
                date=date_rdv,
                notes=notes_rdv,
                topics=tuple(themes_rdv),
                questions=tuple(
                    ligne for ligne in questions_rdv.splitlines()
                    if ligne.strip()
                ),
            )
            profil = profil.ajouter_rendez_vous(fiche)
        except ValueError as erreur:
            creation_rdv.error(str(erreur))
        else:
            st.session_state["profil"] = profil
            st.session_state[f"vider_rdv_{parcours_rdv.id}"] = True
            st.rerun()

    fiches_parcours = sorted(
        (
            fiche for fiche in profil.appointments
            if fiche.journey_id == parcours_rdv.id
        ),
        key=lambda fiche: (
            fiche.date is None,
            fiche.date or date.max,
        ),
    )

    st.write(f"Fiches du parcours actif : {len(fiches_parcours)}")

    if not fiches_parcours:
        st.info("Aucune fiche de rendez-vous pour ce parcours.")

    for numero, fiche in enumerate(fiches_parcours, start=1):
        date_affichee = (
            fiche.date.strftime("%d/%m/%Y")
            if fiche.date is not None
            else "Date à définir"
        )

        demandee = fiche.id == fiche_demandee
        emplacement = fiche_mise_en_avant if demandee else st.container()
        with emplacement, st.expander(
            f"Fiche {numero} : "
            f"{types_rdv[fiche.appointment_type]} ({date_affichee})",
            expanded=demandee, key=f"fiche_rdv_visuelle_{fiche.id}",
        ):
            st.write(f"Type : {types_rdv[fiche.appointment_type]}")
            st.write(f"Date : {date_affichee}")
            if fiche.copied_from_id is not None:
                st.caption("Fiche copiée depuis le parcours d’origine.")
            if fiche.topics:
                themes_affiches = ", ".join(
                    libelles_themes_rdv[theme]
                    for theme in fiche.topics
                )
                st.write(f"Thèmes : {themes_affiches}")
            else:
                st.caption("Aucun thème sélectionné.")

            st.write("Notes")
            if fiche.notes:
                st.text(fiche.notes)
            else:
                st.caption("Aucune note renseignée.")

            st.write("Questions")
            if fiche.questions:
                for numero_question, question in enumerate(
                    fiche.questions, start=1
                ):
                    st.text(f"{numero_question}. {question}")
            else:
                st.caption("Aucune question renseignée.")

            st.download_button(
                label="Télécharger la fiche (.txt)",
                data=exporter_fiche_texte(fiche).encode("utf-8"),
                file_name=f"nurtureai-rendez-vous-{fiche.id}.txt",
                mime="text/plain; charset=utf-8",
                key=f"telecharger_rdv_{fiche.id}",
                on_click="ignore",
            )

            nouveau_profil = afficher_preparation_rendez_vous(
                fiche,
                profil=st.session_state["profil"],
                activer_groq=True,
                activer_fidelite_groq=True,
            )

            if nouveau_profil is not None:
                st.session_state["profil"] = nouveau_profil
                st.rerun()

            cle_edition = (
                f"edition_rdv_{fiche.id}_{fiche.updated_at.isoformat()}"
            )

            if st.checkbox(
                "Modifier cette fiche",
                key=cle_edition,
                help="Décochez pour abandonner les modifications non enregistrées.",
            ):
                with st.form(f"formulaire_{cle_edition}"):
                    type_modifie = st.selectbox(
                        "Type",
                        options=list(types_rdv),
                        index=list(types_rdv).index(fiche.appointment_type),
                        format_func=lambda valeur: types_rdv[valeur],
                        key=f"type_{cle_edition}",
                    )

                    date_modifiee = st.date_input(
                        "Date, si connue",
                        value=fiche.date,
                        format="DD/MM/YYYY",
                        key=f"date_{cle_edition}",
                    )

                    themes_modifies = st.multiselect(
                        "Thèmes",
                        options=THEMES_RENDEZ_VOUS,
                        placeholder="Choisir des thèmes",
                        default=list(fiche.topics),
                        format_func=lambda valeur: libelles_themes_rdv[valeur],
                        key=f"themes_{cle_edition}",
                    )

                    notes_modifiees = st.text_area(
                        "Notes, 5 000 caractères maximum",
                        value=fiche.notes,
                        max_chars=5000,
                        key=f"notes_{cle_edition}",
                    )

                    questions_modifiees = st.text_area(
                        "Questions, une par ligne",
                        value="\n".join(fiche.questions),
                        help=(
                            "30 questions maximum, 500 caractères chacune. "
                            "Les lignes vides sont ignorées."
                        ),
                        key=f"questions_{cle_edition}",
                    )

                    enregistrer_modification = st.form_submit_button(
                        "Enregistrer les modifications",
                        key=f"enregistrer_{cle_edition}",
                    )

                if enregistrer_modification:
                    try:
                        profil = st.session_state["profil"].modifier_rendez_vous(
                            fiche.id,
                            appointment_type=type_modifie,
                            date=date_modifiee,
                            notes=notes_modifiees,
                            questions=tuple(
                                ligne
                                for ligne in questions_modifiees.splitlines()
                                if ligne.strip()
                            ),
                            topics=tuple(themes_modifies),
                            modifie_le=datetime.now(timezone.utc),
                        )
                    except ValueError as erreur:
                        st.error(str(erreur))
                    else:
                        st.session_state["profil"] = profil
                        st.session_state["message_modification_rdv"] = (
                            "Fiche modifiée dans le profil."
                        )
                        st.rerun()

            confirmation_suppression = st.checkbox(
                "Je confirme vouloir supprimer cette fiche et son contenu.",
                key=f"confirmer_suppression_rdv_{fiche.id}",
            )

            if st.button(
                "Supprimer cette fiche",
                key=f"supprimer_rdv_{fiche.id}",
                disabled=not confirmation_suppression,
            ) and confirmation_suppression:
                try:
                    profil = st.session_state["profil"].supprimer_rendez_vous(
                        fiche.id
                    )
                except ValueError as erreur:
                    st.error(str(erreur))
                else:
                    st.session_state["profil"] = profil
                    st.session_state["message_suppression_rdv"] = (
                        "Fiche supprimée du profil."
                    )
                    st.rerun()
