"""Point d’entrée Streamlit pour le chargement du profil et les écrans de suivi."""

import streamlit as st
from datetime import (
    date,
    datetime,
    timezone,
)
from nurtureai.interface.identite import ICONE_SEMAINES, ICONE_OUTILS, configurer_identite, styles_ecrans
from nurtureai.interface.notifications import afficher_notifications
from nurtureai.interface.guide import afficher_guide
from nurtureai.interface.cle_fournisseur import afficher_fournisseurs, synchroniser_cle_groq
from nurtureai.interface.etat_session import (
    initialiser_session,
    annuler_confirmation_import,
    appliquer_import,
    effacer_profil_complet,
    restaurer_profil_local,
    finaliser_effacement_global,
    remplacer_profil_session,
)
from nurtureai.modeles import (
    ConceptionJourney,
)
from nurtureai.stockage.persistance import exporter_profil, importer_profil, lire_export, sauvegarde_automatique_necessaire, etat_ecriture_transition
from nurtureai.stockage.stockage_navigateur import afficher_stockage_navigateur, lire_sauvegarde_initiale
from nurtureai.assistant.intentions import MESSAGE_URGENCE
from ecrans import LIBELLES_PARCOURS, grossesse_active_du_profil


def afficher_pied_de_page() -> None:
    """Affiche les limites du prototype et l’accès à l’aide urgente."""
    st.divider()
    st.caption(
        "NurtureAI fournit des informations générales et des estimations. Il ne remplace pas un professionnel de santé."
    )

    afficher_a_propos()
    with st.expander("Besoin d’aide en urgence ?", key="aide_urgence"):
        st.warning(MESSAGE_URGENCE)
        st.markdown(
            "[Consulter les numéros d’urgence sur Service Public]"
            "(https://www.service-public.gouv.fr/particuliers/vosdroits/F33954)"
        )


def navigation(acces_guide=False):
    return st.navigation(
        [
            st.Page("ecrans/accueil.py", title="Accueil", icon=":material/home:", default=True),
            st.Page("ecrans/mon_suivi.py", title="Mon suivi", icon=":material/monitor_heart:"),
            st.Page("ecrans/evolution.py", title="Bébé semaine par semaine", url_path="evolution",
                    icon=ICONE_SEMAINES, visibility="visible" if acces_guide else "hidden"),
            st.Page(
                "ecrans/page_calendrier.py",
                title="Calendrier", icon=":material/calendar_month:",
                url_path="calendrier",
            ),
            st.Page("ecrans/page_assistant.py", title="Assistant", icon=":material/chat_bubble_outline:", url_path="assistant"),
            st.Page("ecrans/mes_rendez_vous.py", title="Mes rendez-vous", icon=":material/event_note:"),
            st.Page("ecrans/outils_simulation.py", title="Outils de simulation", icon=ICONE_OUTILS),
        ],
    )


def afficher_a_propos() -> None:
    with st.expander("À propos de NurtureAI"):
        st.caption("V2.2 en développement · Prototype pédagogique.")

        st.markdown(
            "**Calculs.** Les repères de conception sont estimés à partir des dates et durées saisies. Les repères de grossesse utilisent "
            "la date des dernières règles ou la date prévue d’accouchement, selon la méthode choisie."
        )
        st.markdown(
            "**Sources.** Les fiches de suivi indiquent leurs sources. L’assistant documentaire affiche les références qu’il cite. "
            "Les références sont contrôlées localement. Un contrôle automatique des affirmations et des précisions manquantes "
            "peut laisser passer des erreurs."
        )
        st.markdown(
            "**Mes documents.** Dans Assistant, importez plusieurs fichiers et relisez les extraits avant de les "
            "activer. La bibliothèque reste dans cette session et ne figure pas dans le profil sauvegardé."
        )
        st.markdown(
            "**Confidentialité.** Le profil est sauvegardé dans ce navigateur lorsque l’enregistrement réussit. En cas d’utilisation de l’IA, "
            "l’aperçu présente les données qui peuvent être transmises au fournisseur choisi après autorisation. Dans le menu latéral, « Mes données » "
            "permet d’exporter le profil ou de l’effacer."
        )
        st.markdown(
            "**Limites.** Les repères affichés sont indicatifs. Pour une décision concernant votre situation personnelle, "
            "adressez-vous à un professionnel de santé."
        )


if "profil" not in st.session_state:
    lecture_initiale = lire_sauvegarde_initiale()

    if lecture_initiale is None:
        # Conserver la route demandée pendant la lecture asynchrone du navigateur.
        navigation()
        st.info("Lecture de votre sauvegarde locale…")
        afficher_pied_de_page()
        st.stop()

    st.session_state["lecture_initiale_stockage"] = (
        lecture_initiale.copy() # type: ignore
    )

    probleme_lecture = None

    if lecture_initiale["lecture"] == "erreur":
        probleme_lecture = "Le stockage du navigateur est inaccessible."
    elif lecture_initiale["texte"] != "":
        try:
            profil_sauvegarde = importer_profil(
                lecture_initiale["texte"]
            )
        except (ValueError, RecursionError):
            probleme_lecture = (
                "La sauvegarde locale ne peut pas être restaurée."
            )
        else:
            remplacer_profil_session(profil_sauvegarde)

    if probleme_lecture:
        st.error(probleme_lecture)
        st.caption(
            "Vous pouvez continuer dans une session temporaire. "
            "La sauvegarde existante ne sera pas supprimée."
        )

        if not st.button(
            "Continuer sans restauration",
            key="continuer_sans_restauration",
        ):
            afficher_pied_de_page()
            st.stop()

        st.session_state["mode_temporaire"] = True

initialiser_session()

acces_guide = grossesse_active_du_profil(st.session_state["profil"]) is not None
page = navigation(acces_guide)

configurer_identite(page.title)
styles_ecrans()

transition = st.session_state.get("transition_en_attente")

if transition is not None:
    candidat, export_candidat = transition
    st.info("Enregistrement du parcours en cours…")

    retour = afficher_stockage_navigateur(
        export_candidat,
        cle_stockage="nurtureai:profil:v1",
        key="stockage_profil",
        on_effacement=finaliser_effacement_global,
        sauvegarde_auto=True,
    )
    etat = etat_ecriture_transition(export_candidat, retour)

    # Interrompre le rendu de cette exécution pour attendre le retour du navigateur.
    if etat == "en_attente":
        afficher_pied_de_page()
        st.stop()

    st.session_state.pop("transition_en_attente", None)

    if etat == "confirmee":
        profil_precedent = st.session_state["profil"]
        ancien_parcours = next(
            (parcours for parcours in profil_precedent.journeys
             if parcours.id == profil_precedent.active_journey_id),
            None,
        )
        # La relecture a confirmé l’écriture. On peut basculer le profil en session.
        remplacer_profil_session(candidat)

        if ancien_parcours is None:
            st.session_state["message_reprise"] = "La reprise a été enregistrée."

        if ancien_parcours is not None and isinstance(
            ancien_parcours.details, ConceptionJourney
        ):
            date_suggeree = ancien_parcours.details.last_period_date
            if date_suggeree is not None and date_suggeree <= date.today():
                st.session_state["date_regles_grossesse"] = date_suggeree
    else:
        st.session_state["erreur_transition"] = (
            retour.get("erreur_operation")
            or "Le changement de parcours n’a pas pu être enregistré."
        )

    st.rerun()

message_reprise = st.session_state.pop("message_reprise", None)
if message_reprise:
    st.success(message_reprise)

erreur_transition = st.session_state.pop("erreur_transition", None)
if erreur_transition:
    st.error(erreur_transition)

if st.session_state.get("mode_temporaire", False):
    st.warning(
        "Session ouverte sans restauration. Exportez votre travail avant de quitter. Un enregistrement manuel remplacera la sauvegarde locale existante."
    )

message_effacement = st.session_state.pop("message_effacement", None)

if message_effacement:
    st.success(message_effacement)

with st.sidebar:
    synchroniser_cle_groq()

page.run()

with st.sidebar:
    afficher_notifications()

afficher_fournisseurs()

afficher_guide()

st.sidebar.subheader("Mes données")

with st.sidebar.expander("Sauvegarde dans ce navigateur", key="sauvegarde_profil"):
    message_restauration = st.session_state.pop(
        "message_restauration_locale",
        None,
    )

    if message_restauration:
        st.success(message_restauration)

    st.write(
        "Enregistrez une copie de votre profil, de ses parcours, de leurs repères et de vos fiches de rendez-vous dans ce navigateur."
    )

    st.caption(
        "Les modifications enregistrées dans les parcours sont sauvegardées automatiquement lorsque le stockage est disponible et sans conflit. "
        "Après une erreur ou pour remplacer un autre profil, un enregistrement manuel reste nécessaire."
    )

    etat_connu = st.session_state.get(
        "stockage_profil",
        st.session_state.get("lecture_initiale_stockage", {}),
    )

    sauvegarde_auto = sauvegarde_automatique_necessaire(
        st.session_state["profil"],
        etat_connu,
        mode_temporaire=st.session_state.get(
            "mode_temporaire",
            False,
        ),
    )

    resultat_stockage = afficher_stockage_navigateur(
        exporter_profil(st.session_state["profil"]),
        cle_stockage="nurtureai:profil:v1",
        key="stockage_profil",
        on_effacement=finaliser_effacement_global,
        sauvegarde_auto=sauvegarde_auto,
    )

    lecture_locale = resultat_stockage.get("lecture")
    texte_local = resultat_stockage.get("texte")
    erreur_locale = resultat_stockage.get("erreur_operation")

    if texte_local != st.session_state.get("sauvegarde_locale_previsualisee"):
        st.session_state["sauvegarde_locale_previsualisee"] = texte_local
        st.session_state["confirmer_restauration_locale"] = False

    if erreur_locale:
        st.error(erreur_locale)

    if lecture_locale == "erreur":
        st.error("Impossible de lire la sauvegarde locale. Rechargez la page après avoir rétabli l’accès au stockage.")
    elif lecture_locale is None or texte_local is None:
        st.info("Lecture de la sauvegarde locale en cours.")
    elif texte_local == "":
        st.info("Aucune sauvegarde locale disponible.")
    else:
        try:
            profil_local = importer_profil(texte_local)
        except (ValueError, RecursionError):
            st.error("La sauvegarde locale ne respecte pas le format attendu. Elle n’a pas été appliquée au profil actuel.")
        else:
            if erreur_locale:
                st.warning(
                    "La dernière opération a échoué. L’état actuel du stockage ne peut pas être confirmé."
                )
            elif profil_local == st.session_state["profil"]:
                st.success(
                    "Le profil de session correspond à la dernière sauvegarde locale lue ou enregistrée."
                )
            else:
                st.warning(
                    "Le profil de session diffère de la dernière sauvegarde confirmée. Attendez la confirmation de sauvegarde avant de quitter. "
                    "En cas d’erreur, exportez vos données."
                )
            
            st.write(
                "Nombre de parcours sauvegardés :",
                len(profil_local.journeys),
            )
            st.write(
                f"Nombre de rendez-vous sauvegardés : "
                f"{len(profil_local.appointments)}"
            )
            parcours_local_actif = next(
                (
                    journey
                    for journey in profil_local.journeys
                    if journey.id == profil_local.active_journey_id
                ),
                None,
            )

            st.write(
                "Parcours actif sauvegardé :",
                LIBELLES_PARCOURS[parcours_local_actif.type]
                if parcours_local_actif is not None
                else "Aucun",
            )

            st.warning(
                "La restauration remplacera le profil actuel et videra les saisies temporaires. Exportez d’abord votre profil actuel si vous souhaitez le conserver."
            )

            confirmation_restauration = st.checkbox(
                "Je confirme vouloir remplacer mon profil par cette sauvegarde.",
                key="confirmer_restauration_locale",
            )

            st.button(
                "Restaurer cette sauvegarde",
                key="restaurer_profil_local",
                disabled=not confirmation_restauration,
                on_click=restaurer_profil_local,
                args=(profil_local,),
            )

    st.caption(
        "L’effacement confirmé supprime la sauvegarde locale et toutes les données de session. Les fichiers JSON téléchargés restent sur votre appareil."
    )

with st.sidebar.expander("Exporter mes données", key="export_profil"):
    # Textes explicatifs et bouton de téléchargement existants.
    st.write(
        "L’export contient vos parcours, leurs repères et toutes vos fiches de rendez-vous, y compris celles des parcours archivés."
    )

    st.caption(
        "Le fichier contient des données personnelles non chiffrées. Conservez-le dans un emplacement privé."
    )

    contenu_export = exporter_profil(st.session_state["profil"])

    st.download_button(
        label="Exporter mes données",
        data=contenu_export,
        file_name="nurtureai-export.json",
        mime="application/json",
        key="exporter_profil",
        on_click="ignore",
    )

with st.sidebar.expander("Importer mes données", key="import_profil"):
    # Sélection du fichier, aperçu et confirmation existants.
    message_import = st.session_state.pop("message_import", None)

    if message_import:
        st.success(message_import)

    fichier_import = st.file_uploader(
        "Choisir un export NurtureAI",
        type=["json"],
        max_upload_size=1,
        key="fichier_import",
        on_change=annuler_confirmation_import,
    )

    if fichier_import is not None:
        if fichier_import.size > 1_048_576:
            st.error("Le fichier dépasse la limite de 1 Mio.")
        else:
            try:
                texte = fichier_import.getvalue().decode("utf-8")
                profil_importe = importer_profil(texte)
                donnees_export = lire_export(texte)
            except UnicodeDecodeError:
                st.error("Le fichier doit être encodé en UTF-8.")
            except ValueError as erreur:
                st.error(str(erreur))
            except RecursionError:
                st.error("La structure du fichier est trop complexe.")
            else:
                st.success("Le fichier respecte les contrôles d’import actuels.")

                horodatage = donnees_export.get("exported_at")

                if horodatage is None:
                    st.write("Date d’export : non disponible dans ce fichier.")
                else:
                    date_export = datetime.fromisoformat(horodatage)
                    date_export_utc = date_export.astimezone(timezone.utc)

                    st.write(
                        "Export créé le :",
                        date_export_utc.strftime("%d/%m/%Y à %H:%M:%S UTC"),
                    )

                st.write(
                    "Nombre de parcours :",
                    len(profil_importe.journeys),
                )
                st.write(
                    f"Nombre de rendez-vous : "
                    f"{len(profil_importe.appointments)}"
                )

                parcours_importe_actif = next(
                    (
                        journey
                        for journey in profil_importe.journeys
                        if journey.id == profil_importe.active_journey_id
                    ),
                    None,
                )

                if parcours_importe_actif is None:
                    st.write("Parcours actif : aucun")
                else:
                    st.write(
                        "Parcours actif :",
                        LIBELLES_PARCOURS[parcours_importe_actif.type],
                    )

                st.warning(
                    "L’import remplacera entièrement le profil actuel et videra les saisies temporaires. " \
                    "Exportez d’abord votre profil actuel si vous souhaitez le conserver."
                )

                confirmation_import = st.checkbox(
                    "Je confirme vouloir remplacer mon profil par cet export.",
                    key="confirmer_import",
                )

                st.button(
                    "Remplacer mon profil",
                    key="appliquer_import",
                    disabled=not confirmation_import,
                    on_click=appliquer_import,
                    args=(profil_importe,),
                )

with st.sidebar.expander("Effacer toutes mes données de session", key="effacer_profil"):
    # Avertissement, confirmation et bouton existants.
    st.warning(
        "Cette action supprime le profil actuel, tous ses parcours, leurs repères et les saisies temporaires. " \
        "Exportez d’abord vos données si vous souhaitez les conserver."
    )

    st.caption(
        "Cette action efface uniquement la session. Pour supprimer également la sauvegarde du navigateur, utilisez « Effacer la sauvegarde et la session » " \
        "dans la section de sauvegarde. Les fichiers JSON téléchargés restent sur votre appareil."
    )

    confirmation_totale = st.checkbox(
        "Je confirme vouloir effacer toutes les données de cette session.",
        key="confirmer_effacement_total",
    )

    st.button(
        "Effacer toutes mes données de session",
        key="effacer_profil_complet",
        disabled=not confirmation_totale,
        on_click=effacer_profil_complet,
    )

afficher_pied_de_page()
