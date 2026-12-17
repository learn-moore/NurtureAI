from nurtureai.assistant.conversation import resoudre
from functools import partial
from nurtureai.assistant.fournisseurs import LIBELLES, SERVICES, generer as appeler_service, ErreurService
from nurtureai.interface.cle_fournisseur import fournisseur
import json
import streamlit as st
from nurtureai.interface.identite import avatar_assistant, titre_page

from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from nurtureai.interface.documents_prives import afficher_bibliotheque, afficher_provenance, bibliotheque
from nurtureai.assistant.documents_prives import passages_actifs, rechercher_avec_documents
from nurtureai.interface.cle_fournisseur import MESSAGE_CLE_REFUSEE, lire_cle_groq, afficher_attente, quotas_session
from nurtureai.assistant.quota_groq import suivre_quota
from nurtureai.assistant.corpus_documentaire import charger_corpus
from nurtureai.assistant.intentions import MESSAGE_URGENCE, reperer_declaration_urgence
from nurtureai.assistant.messages_assistant import preparer_messages
from nurtureai.assistant.reponse_auditee import AUDIT
from nurtureai.assistant.recherche_documentaire import rechercher_classement_filtre
from nurtureai.assistant.classification_intentions import CONSIGNES_ORIENTATION_MIXTE
from nurtureai.assistant.assistant_groq import traiter_demande_fournisseur
from nurtureai.rendez_vous.fiches_rendez_vous import PreparationRendezVousUrgente
from nurtureai.assistant.messages_assistant import preparer_messages_rendez_vous
from nurtureai.rendez_vous.preparation_rendez_vous import enregistrer_questions_relues, controler_et_proposer_questions
from nurtureai.rendez_vous.securite_rendez_vous import preparer_controle_rendez_vous
from nurtureai.assistant.generation_groq import (
    CleGroqRefusee, GenerationGroqInterrompue, ReponseGroqVide, creer_appel_groq_rendez_vous,
)
from nurtureai.rendez_vous.fidelite_rendez_vous import CONSIGNES_FIDELITE_RENDEZ_VOUS
from nurtureai.rendez_vous.preparation_rendez_vous import controler_proposer_et_verifier_questions


CHEMIN_CORPUS = (
    Path(__file__).resolve().parents[2]
    / "donnees" / "application"
    / "corpus_medical.json"
)
MODELE = SERVICES["Groq"].principal
MODELES_GENERATION_GROQ = SERVICES["Groq"].modeles


def lire_cle_active():
    if fournisseur() == "Groq":
        return lire_cle_groq()
    return st.session_state[fournisseur().lower() + "_cle_personnelle"]


def conditions():
    return f"[Conditions de traitement des données par {LIBELLES[fournisseur()]}]({SERVICES[fournisseur()].conditions})"


def effacer_apercu_assistant():
    """Invalide l’aperçu et son autorisation en conservant dans l’historique l’échange déjà traité."""
    st.session_state.pop("assistant_envoi_termine", None)
    st.session_state.pop("assistant_apercu", None)
    resultat = st.session_state.pop("assistant_resultat", None)
    question = st.session_state.get("assistant_question_soumise")
    if question and resultat is not None:
        historique = st.session_state.setdefault("assistant_historique", [])
        historique.append((resultat.get("question_contextualisee", question), resultat))
    st.session_state.pop("assistant_autorisation", None)


def executer_apercu_assistant(apercu, *, cle_api, modele_selectionne=MODELE):
    """Compare l’aperçu aux messages et modèles courants avant le traitement distant.

    La classification utilise le modèle fixe, puis la génération admissible utilise
    le modèle sélectionné. La confirmation d’envoi est gérée par l’appelant.
    """
    prives = passages_actifs(bibliotheque()) if apercu.get("prives") else ()
    if prives != apercu.get("prives", ()):
        raise ValueError("La sélection privée a changé.")
    resultats = (rechercher_avec_documents(apercu["question"], apercu["corpus"], prives)
                 if prives else rechercher_classement_filtre(apercu["question"], apercu["corpus"]))
    messages_attendus = preparer_messages(
        apercu["question"],
        resultats,
        mode="medical_audite",
    )

    if (
        not messages_attendus or messages_attendus != apercu["messages"]
        or apercu.get("consignes_audit") != AUDIT
        or apercu["consignes_classification"] != CONSIGNES_ORIENTATION_MIXTE
        or apercu.get("fournisseur", "Groq") != fournisseur()
        or apercu.get("modele_classification") != SERVICES[fournisseur()].principal
        or modele_selectionne not in SERVICES[fournisseur()].modeles
        or apercu.get("modele") != modele_selectionne
    ):
        raise ValueError(
            "L’aperçu ne correspond plus à la configuration courante."
        )

    return traiter_demande_fournisseur(
        apercu["question"],
        apercu["corpus"],
        cle_api=cle_api,
        modele=modele_selectionne,
        fournisseur=fournisseur(),
        modele_classification=SERVICES[fournisseur()].principal,
        mode="medical_audite",
        rechercher=lambda _question, _corpus: resultats,
        consignes_classification=CONSIGNES_ORIENTATION_MIXTE,
    )


def nouvelle_conversation():
    for cle in ("assistant_apercu", "assistant_question_soumise", "assistant_resultat",
                "assistant_historique", "assistant_envoi_termine", "assistant_exclusion",
                "assistant_autorisation", "assistant_saisie_chat"):
        st.session_state.pop(cle, None)


def afficher_assistant():
    """Affiche le choix du modèle, la conversation et le champ de saisie du chat."""
    titre_page("Assistant documentaire", "assistant")
    st.caption(
        "Informations générales sur la conception et la grossesse. Cet assistant ne peut pas évaluer une situation médicale personnelle."
    )
    st.caption("En aperçu local, vous décidez après relecture. En direct, Entrée transmet la question "
               "et son éventuel sujet reformulé, puis les passages publics et les affirmations à vérifier "
               "au fournisseur choisi (jusqu’à quatre appels). Les extraits privés exigent votre accord. "
               "Ne saisissez aucune information personnelle.")

    with st.container(key="reglages_assistant"):
        afficher_bibliotheque()
        dernier_modele = st.session_state.get("assistant_dernier_modele")
        if st.session_state.get("assistant_modele") not in SERVICES[fournisseur()].modeles:
            st.session_state["assistant_modele"] = (
                dernier_modele if dernier_modele in SERVICES[fournisseur()].modeles else SERVICES[fournisseur()].principal
            )

        modele = st.selectbox(
            f"Modèle de génération chez {LIBELLES[fournisseur()]}",
            options=list(SERVICES[fournisseur()].modeles),
            format_func=SERVICES[fournisseur()].modeles.__getitem__,
            key="assistant_modele",
            help="Qwen 3.8 est en préversion." if fournisseur() == "Groq" else None,
            on_change=effacer_apercu_assistant,
        )
        st.session_state["assistant_dernier_modele"] = modele

    gauche, droite = st.columns([2, 1])
    with gauche:
        if "assistant_direct" not in st.session_state:
            st.session_state["assistant_direct"] = st.session_state.get("assistant_mode_session", False)
        direct = st.toggle("Envoi direct pour cette session", key="assistant_direct")
        st.session_state["assistant_mode_session"] = direct
        st.caption(f"{LIBELLES[fournisseur()]} · {'Envoi direct' if direct else 'Aperçu local'}")
    droite.button("Nouvelle conversation", on_click=nouvelle_conversation, icon=":material/add_comment:")
    echange = st.container()
    with st.container():
        saisie = st.chat_input(
            "Poser une question",
            max_chars=2000,
            key="assistant_saisie_chat",
        )

    with echange:
        afficher_echange_assistant(
            saisie,
            modele,
            modele_modifie=dernier_modele in SERVICES[fournisseur()].modeles and modele != dernier_modele,
        )


def afficher_echange_assistant(saisie: str | None, modele: str, *, modele_modifie: bool):
    """Affiche l’historique et traite la question courante jusqu’à la réponse.

    Une nouvelle saisie ou un changement de modèle renouvelle l’aperçu local.
    En direct, seule une nouvelle saisie sans extrait privé déclenche un appel.
    """
    if saisie is not None:
        effacer_apercu_assistant()
        st.session_state.pop("assistant_exclusion", None)
        st.session_state["assistant_question_soumise"] = saisie.strip()
    historique = st.session_state.get("assistant_historique", [])
    for indice, (question_precedente, resultat_precedent) in enumerate(historique):
        afficher_question_assistant(question_precedente)
        afficher_reponse_assistant(resultat_precedent, indice)

    if saisie is not None and not saisie.strip():
        st.warning("Saisissez une question pour préparer l’aperçu.")
        return

    question = st.session_state.get("assistant_question_soumise")
    if not question:
        return

    afficher_question_assistant(question)

    if reperer_declaration_urgence(question):
        st.warning(MESSAGE_URGENCE)
        return

    reformulation = resoudre(question, historique)
    if not reformulation or len(reformulation) > 2000:
        st.info("Pouvez-vous préciser le sujet de votre question ? Aucun envoi effectué.")
        return
    if question != reformulation:
        st.caption(f"Question contextualisée · {reformulation}")
        question = reformulation
    precedent = st.session_state.get("assistant_apercu")
    exclure = bool(precedent and precedent.get("id_envoi") and
                   st.session_state.pop("assistant_exclusion", None) == precedent["id_envoi"])
    if exclure:
        st.session_state.pop("assistant_apercu", None)
    renouveler_apercu = saisie is not None or modele_modifie or exclure
    if renouveler_apercu:
        try:
            corpus = charger_corpus(CHEMIN_CORPUS)
            prives = () if exclure else passages_actifs(bibliotheque())
            resultats = (rechercher_avec_documents(question, corpus, prives)
                         if prives else rechercher_classement_filtre(question, corpus))
            messages = preparer_messages(
                question,
                resultats,
                mode="medical_audite",
            )
        except ValueError:
            st.error("L’aperçu documentaire ne peut pas être préparé.")
            return

        if not messages:
            st.info(
                "Aucun contexte documentaire ne peut être préparé pour cette question."
            )
            return

        st.session_state["assistant_apercu"] = {
            "question": question.strip(),
            "messages": messages,
            "corpus": corpus,
            "prives": prives,
            "consignes_audit": AUDIT,
            "consignes_classification": CONSIGNES_ORIENTATION_MIXTE,
            "fournisseur": fournisseur(),
            "modele": modele,
            "modele_classification": SERVICES[fournisseur()].principal,
            "id_envoi": uuid4().hex,
        }

    apercu = st.session_state.get("assistant_apercu")

    if apercu is None:
        return

    if (
        apercu["question"] != question.strip()
        or apercu.get("modele") != modele
        or apercu.get("fournisseur", "Groq") != fournisseur()
        or apercu.get("modele_classification") != SERVICES[fournisseur()].principal
        or apercu.get("consignes_audit") != AUDIT
        or not apercu.get("id_envoi")
    ):
        effacer_apercu_assistant()
        return

    ids_prives = []
    if apercu.get("prives"):
        documents = json.loads(apercu["messages"][1]["content"])["documents"]
        ids_prives = [d["id"] for d in documents if d["id"].startswith("prive_")]
    if ids_prives:
        st.warning(f"Votre accord autorise aussi l’envoi à {LIBELLES[fournisseur()]} des extraits privés ci-dessous. "
                   "Le nom du fichier, son emplacement et la provenance saisie restent dans la session.")
        if "assistant_resultat" not in st.session_state and st.button(
            "Exclure ces extraits", key="exclure_" + apercu["id_envoi"]
        ):
            st.session_state["assistant_exclusion"] = apercu["id_envoi"]

            st.rerun()
        for identifiant in ids_prives:
            afficher_provenance(identifiant)
    with st.expander("Voir l’aperçu technique"):
        st.caption(
            "Documents proposés par la recherche locale. Leur présence ne garantit pas qu’ils répondent à la question. "
            "Cet aperçu ne constitue pas une réponse médicale."
        )
        st.json(list(apercu["messages"]), expanded=False)

        with st.expander("Consignes de classification"):
            st.code(
                apercu["consignes_classification"],
                language="text",
            )

        with st.expander("Consignes du contrôle groupé"):
            st.code(apercu["consignes_audit"], language="text")

        st.write(
            f"Le traitement distant prévu utilise {LIBELLES[fournisseur()]}. Un premier appel transmet les consignes de classification "
            "et votre question. Si la demande est autorisée, un second appel peut transmettre les consignes documentaires, "
            "votre question et les passages présentés dans l’aperçu. Le troisième appel éventuel "
            "vérifie ensemble les affirmations produites et la couverture de votre question. "
            "Les affirmations seront créées après votre accord. Le modèle de génération effectue aussi ce contrôle."
        )
        st.caption(
            "Le profil et les rendez-vous ne sont pas ajoutés automatiquement. Les informations personnelles que vous "
            "écrivez dans la question feraient partie de l’envoi."
        )
        st.markdown(conditions())

        st.caption(f"Classification · {apercu['modele_classification']} via {LIBELLES[fournisseur()]}.")
        st.caption(f"Génération documentaire · {apercu['modele']} via {LIBELLES[fournisseur()]}.")

    deja_traite = st.session_state.get("assistant_envoi_termine") == apercu["id_envoi"]
    direct = st.session_state.get("assistant_direct", False) and not ids_prives
    envoyer = direct and saisie is not None
    if not direct or (not envoyer and not deja_traite and "assistant_resultat" not in st.session_state):
        st.caption("Votre accord porte uniquement sur cette question et les extraits affichés. "
                   "Jusqu’à quatre appels, dont une reprise éventuelle du contrôle.")
        envoyer = st.button(
            f"Autoriser et envoyer à {LIBELLES[fournisseur()]}",
            key=f"assistant_envoyer_{apercu['id_envoi']}",
            disabled=deja_traite,
            type="primary",
        ) and not renouveler_apercu

    # Le clic est lié à l’aperçu déjà affiché, identifié par sa clé de bouton.
    if afficher_attente(SERVICES[fournisseur()].principal, modele):
        envoyer = False
    if envoyer and not deja_traite:
        st.session_state.pop("assistant_resultat", None)

        try:
            cle = lire_cle_active()
        except (FileNotFoundError, KeyError):
            st.error("Le service IA n’est pas configuré. Ajoutez une clé dans « Fournisseurs IA » dans le menu latéral.")
            return

        if not isinstance(cle, str) or not cle.strip():
            st.error("La configuration du service IA est invalide.")
            return

        try:
            with suivre_quota(quotas_session()), st.spinner("Traitement en cours…"):
                resultat = executer_apercu_assistant(
                    apercu,
                    cle_api=cle,
                    modele_selectionne=modele,
                )
                if question != st.session_state.get("assistant_question_soumise"):
                    resultat["question_contextualisee"] = question
                if ids_prives:
                    resultat["contexte_prive"] = True
        except ErreurService as exc:
            st.error(str(exc))
            return None
        except ValueError:
            st.error(
                "La demande ne peut pas être envoyée. Saisissez à nouveau votre question pour réessayer."
            )
            return

        # Rattacher la réponse seulement à l’aperçu qui a déclenché l’envoi.
        if st.session_state.get("assistant_apercu") is not apercu:
            return
        if afficher_attente(SERVICES[fournisseur()].principal, modele):
            return
        st.session_state["assistant_resultat"] = resultat
        if resultat["statut"] in {"references_controlees", "information_insuffisante"}:
            st.session_state["assistant_envoi_termine"] = apercu["id_envoi"]

    resultat = st.session_state.get("assistant_resultat")
    if resultat is None:
        return

    afficher_reponse_assistant(resultat, len(historique))
    if resultat["statut"] in {"references_controlees", "information_insuffisante"}:
        afficher_retour(apercu["id_envoi"])


def afficher_retour(identifiant):
    """Recueillir un seul retour facultatif par échange, limité à deux choix prédéfinis."""
    if st.session_state.get("assistant_retour_effectue") == identifiant:
        st.caption("Retour enregistré pour cette session.")
        return
    with st.expander("Réponse incomplète ?"):
        st.caption("Facultatif. Seuls le thème et le motif sont comptés dans cette session. Aucun envoi.")
        with st.form(f"assistant_retour_{identifiant}"):
            theme = st.selectbox("Thème", ("Conception", "Grossesse", "Alimentation", "Autre"), index=None)
            motif = st.selectbox("Motif", ("Question oubliée", "Précision manquante", "Source peu adaptée"), index=None)
            if st.form_submit_button("Signaler une réponse incomplète"):
                if not theme or not motif:
                    st.warning("Choisissez un thème et un motif.")
                else:
                    retours = st.session_state.setdefault("assistant_retours", {})
                    retours[theme, motif] = retours.get((theme, motif), 0) + 1
                    st.session_state["assistant_retour_effectue"] = identifiant
                    st.rerun()


def afficher_question_assistant(question: str):
    """Affiche la question dans une bulle utilisateur sous forme de texte brut."""
    with st.chat_message("user"):
        st.text(question)


def afficher_reponse_assistant(resultat: dict, indice_echange: int):
    """Affiche la réponse ou son statut, puis les sources numérotées dans un bloc séparé."""
    sources = resultat["sources"]
    reponse = resultat["reponse"]
    if resultat["statut"] in {"cle_groq_refusee", "cle_refusee"}:
        reponse = MESSAGE_CLE_REFUSEE.replace("Groq (GroqCloud)", LIBELLES[fournisseur()])
    for numero, source in enumerate(sources, start=1):
        reponse = reponse.replace(f"[{source['id']}]", f"［{numero}］")

    with st.chat_message("assistant", avatar=avatar_assistant()):
        if resultat["statut"] == "references_controlees":
            st.caption("Réponse générée à partir du corpus documentaire")
            if resultat.get("couverture") == "partielle":
                st.info("Réponse partielle. Certaines précisions n’ont pas pu être confirmées.")
        else:
            st.caption(f"Statut : {resultat['statut']}")
        if resultat.get("contexte_prive"):
            st.text(reponse)
        else:
            st.markdown(reponse, unsafe_allow_html=False)

        for manque in resultat.get("manques", ()):
            st.text(f"Précision non confirmée · {manque}")

        if sources:
            with st.container(key=f"references_{indice_echange}"):
                st.markdown("**Sources documentaires**")
                for numero, source in enumerate(sources, start=1):
                    if source["id"].startswith("prive_"):
                        st.markdown(f"**{numero}. Document privé · contenu non vérifié par NurtureAI**")
                        afficher_provenance(source["id"])
                        continue
                    st.link_button(
                        f"{numero}. {source['title']}",
                        source["url"],
                        key=f"assistant_source_{indice_echange}_{numero}",
                        type="tertiary",
                        wrap=True,
                    )
                    attribution = source["source"]
                    if "source_version" in source:
                        attribution += f" · {source['source_version']}"
                    st.caption(attribution)
                    if source.get("ameli_url"):
                        st.link_button("Assurance Maladie · ameli.fr", source["ameli_url"],
                                       key=f"ameli_{indice_echange}_{numero}", type="tertiary")
                    if "reuse_notice" in source:
                        st.caption(source["reuse_notice"])
                if any(s["url"] for s in sources):
                    st.caption("Les liens permettent de vérifier les affirmations de la réponse.")


def effacer_apercu_rendez_vous(identifiant):
    """Retire les états de préparation et de relecture associés à une fiche donnée."""
    cles = {
        f"preparation_rdv_apercu_{identifiant}",
        f"preparation_rdv_resultat_{identifiant}",
        f"preparation_rdv_autorisation_{identifiant}",
    }
    prefixe_relecture = f"preparation_rdv_relecture_{identifiant}_"

    for cle in list(st.session_state):
        if cle in cles or cle.startswith(prefixe_relecture): # type: ignore
            del st.session_state[cle]


def afficher_preparation_rendez_vous(
    fiche,
    *,
    profil=None,
    generer=None,
    controler=None,
    activer_groq=False,
    verifier_fidelite=None,
    activer_fidelite_groq=False,
):
    """Gère l’aperçu, l’autorisation, la proposition et la relecture d’une fiche.

    Utilise les fonctions simulées fournies ou branche le fournisseur choisi.
    Renvoie un profil mis à jour si la relecture aboutit à un ajout confirmé.
    """
    cle_apercu = f"preparation_rdv_apercu_{fiche.id}"
    apercu = st.session_state.get(cle_apercu)

    simuler_fidelite = not activer_groq and verifier_fidelite is not None

    fidelite_groq = activer_groq and activer_fidelite_groq
    verifier_proposition = simuler_fidelite or fidelite_groq
    consignes_fidelite = (
        CONSIGNES_FIDELITE_RENDEZ_VOUS if verifier_proposition else None
    )

    if apercu is not None and (
        apercu["fiche"] != fiche
        or "messages_controle" not in apercu
        or apercu.get("fournisseur", "Groq") != fournisseur()
        or apercu.get("modele") != SERVICES[fournisseur()].principal
        or apercu.get("simuler_fidelite", False) != simuler_fidelite
        or apercu.get("activer_groq") != activer_groq
        or apercu.get("fidelite_groq", False) != fidelite_groq
        or apercu.get("consignes_fidelite") != consignes_fidelite
    ):
        effacer_apercu_rendez_vous(fiche.id)

    st.write("**Préparer mes questions**")
    st.caption(
        "Sélectionnez les champs à utiliser. Cette étape prépare uniquement un aperçu local, sans envoi IA."
    )

    inclure_notes = st.checkbox(
        "Utiliser les notes de cette fiche",
        key=f"preparation_rdv_notes_{fiche.id}",
        disabled=not fiche.notes.strip(),
        on_change=effacer_apercu_rendez_vous,
        args=(fiche.id,),
    )
    inclure_questions = st.checkbox(
        "Utiliser les questions de cette fiche",
        key=f"preparation_rdv_questions_{fiche.id}",
        disabled=not fiche.questions,
        on_change=effacer_apercu_rendez_vous,
        args=(fiche.id,),
    )

    preparer = st.button(
        "Préparer l’aperçu des questions",
        key=f"preparation_rdv_preparer_{fiche.id}",
        on_click=effacer_apercu_rendez_vous,
        args=(fiche.id,),
    )

    if preparer:
        try:
            messages_controle = preparer_controle_rendez_vous(
                fiche,
                inclure_notes=inclure_notes,
                inclure_questions=inclure_questions,
            )

            messages = preparer_messages_rendez_vous(
                fiche,
                inclure_notes=inclure_notes,
                inclure_questions=inclure_questions,
            )
        except PreparationRendezVousUrgente:
            st.warning(MESSAGE_URGENCE)
            return
        except ValueError:
            st.warning(
                "Sélectionnez au moins un champ non vide à préparer."
            )
            return

        st.session_state[cle_apercu] = {
            "fiche": fiche,
            "messages": messages,
            "messages_controle": messages_controle,
            "inclure_notes": inclure_notes,
            "inclure_questions": inclure_questions,
            "fournisseur": fournisseur(),
            "modele": SERVICES[fournisseur()].principal,
            "simuler_fidelite": simuler_fidelite,
            "activer_groq": activer_groq,
            "fidelite_groq": fidelite_groq,
            "consignes_fidelite": consignes_fidelite,
        }

    apercu = st.session_state.get(cle_apercu)

    if apercu is None:
        return None

    st.caption("Premier appel éventuel : contrôle préalable.")
    st.code(
        json.dumps(
            list(apercu["messages_controle"]),
            ensure_ascii=False,
            indent=2,
        ),
        language="json",
    )

    st.caption("Second appel éventuel : reformulation.")
    st.json(list(apercu["messages"]))

    st.caption(f"Fournisseur : {LIBELLES[fournisseur()]}. Modèle : {apercu['modele']}.")
    st.write(
        "Un premier appel transmet les consignes de contrôle et les champs sélectionnés. Si le contrôle autorise la préparation, "
        "un second appel transmet les consignes de reformulation et ces mêmes champs."
    )
    st.caption(
        "Les notes et questions sélectionnées peuvent contenir des données personnelles. Les autres champs de la fiche et "
        "le reste du profil ne sont pas ajoutés."
    )
    st.markdown(conditions())

    libelle_autorisation = (
        f"J’autorise ces envois à {LIBELLES[fournisseur()]}, jusqu’à deux appels par clic de proposition."
    )

    if simuler_fidelite:
        st.caption(
            "Simulation sans envoi distant. Si une proposition valide est produite, le troisième contrôle reçoit les champs sélectionnés "
            "et les questions générées. Ces questions ne sont pas encore disponibles dans l’aperçu."
        )
        st.code(CONSIGNES_FIDELITE_RENDEZ_VOUS, language="text")
        libelle_autorisation = "J’autorise la simulation des trois étapes."

    if fidelite_groq:
        st.caption(
            f"Si la reformulation produit une proposition valide, un troisième appel transmet à {LIBELLES[fournisseur()]} les champs sélectionnés "
            "et les questions générées pour vérifier leur fidélité. Ces questions n’existent pas encore au moment de l’aperçu."
        )
        st.code(apercu["consignes_fidelite"], language="text")
        libelle_autorisation = (
            f"J’autorise ces envois à {LIBELLES[fournisseur()]}, jusqu’à trois appels par clic de proposition."
        )

    autorisation = st.checkbox(
        libelle_autorisation,
        key=f"preparation_rdv_autorisation_{fiche.id}",
    )

    proposition_disponible = activer_groq or (
        generer is not None and controler is not None
    )

    proposer = st.button(
        "Proposer des questions",
        key=f"preparation_rdv_proposer_{fiche.id}",
        disabled=not proposition_disponible or not autorisation,
    )

    if not proposition_disponible:
        st.caption(
            "La proposition automatique n’est pas disponible pour le moment. Vous pouvez continuer à préparer la fiche manuellement."
        )
        return None

    cle_resultat = f"preparation_rdv_resultat_{fiche.id}"

    if activer_groq and afficher_attente(apercu["modele"]):
        proposer = False
    if proposer and autorisation:
        st.session_state.pop(cle_resultat, None)

        prefixe = f"preparation_rdv_relecture_{fiche.id}_"
        for cle in list(st.session_state):
            if cle.startswith(prefixe): # type: ignore
                del st.session_state[cle]

        if activer_groq:
            try:
                cle = lire_cle_active()
            except (FileNotFoundError, KeyError):
                st.error("Le service de préparation IA n’est pas configuré. Ajoutez une clé dans « Fournisseurs IA » dans le menu latéral.")
                return None

            if not isinstance(cle, str) or not cle.strip():
                st.error("La configuration du service IA est invalide.")
                return None

            appel = creer_appel_groq_rendez_vous(
                cle_api=cle,
                modele=apercu["modele"],
                signaler_refus_cle=True,
            ) if fournisseur() == "Groq" else partial(
                appeler_service, fournisseur(), cle_api=cle, modele=apercu["modele"]
            )
            controler = appel
            generer = appel
            if fidelite_groq:
                verifier_fidelite = appel

        def controler_apercu_verifie(messages):
            """Appelle le contrôle de préparation si ses messages correspondent à l’aperçu autorisé."""
            if messages != apercu["messages_controle"]:
                raise ValueError("L’aperçu doit être préparé à nouveau.")
            return controler(messages) # type: ignore

        def generer_apercu_verifie(messages):
            """Appelle le générateur si ses messages correspondent à l’aperçu autorisé."""
            if messages != apercu["messages"]:
                raise ValueError("L’aperçu doit être préparé à nouveau.")
            return generer(messages) # type: ignore

        try:
            options = {
                "controler": controler_apercu_verifie,
                "generer": generer_apercu_verifie,
                "inclure_notes": apercu["inclure_notes"],
                "inclure_questions": apercu["inclure_questions"],
            }

            with suivre_quota(quotas_session() if activer_groq else None):
                if verifier_proposition:
                    resultat = controler_proposer_et_verifier_questions(
                        apercu["fiche"],
                        verifier_fidelite=verifier_fidelite, # type: ignore
                        **options,
                    )
                else:
                    resultat = controler_et_proposer_questions(
                        apercu["fiche"],
                        **options,
                    )
        except (GenerationGroqInterrompue, ReponseGroqVide):
            st.error("Réponse vide ou interrompue. Aucune proposition conservée.")
            return None
        except CleGroqRefusee:
            st.error(MESSAGE_CLE_REFUSEE.replace("Groq (GroqCloud)", LIBELLES[fournisseur()]))
            return None
        except ErreurService as exc:
            st.error(str(exc))
            return None
        except ValueError:
            st.error("Préparez un nouvel aperçu avant de réessayer.")
            return None

        if st.session_state.get(cle_apercu) is not apercu:
            return None
        if activer_groq:
            afficher_attente(apercu["modele"])
        st.session_state[cle_resultat] = resultat

    resultat = st.session_state.get(cle_resultat)

    if resultat is None:
        return None

    st.caption(f"Statut : {resultat['statut']}")

    if resultat["statut"] in ("urgence_locale", "urgence_detectee"):
        st.warning(resultat["message"])
        return None

    st.info(resultat["message"])

    if (
        resultat["statut"] == "proposition_disponible"
        and profil is not None
    ):
        return afficher_relecture_rendez_vous(
            profil,
            apercu["fiche"],
            resultat["questions"],
            contenu_selectionne=json.loads(
                apercu["messages"][1]["content"]
            )["contenu_selectionne"],
        )

    return None

def retirer_confirmation_rendez_vous(cle):
    """Réinitialise la case de confirmation lorsque la proposition en cours est éditée."""
    st.session_state[cle] = False


def afficher_relecture_rendez_vous(
    profil,
    fiche_reference,
    questions_proposees,
    *,
    contenu_selectionne=None,
):
    """Retourne un nouveau profil après ajout explicitement confirmé."""
    base = f"preparation_rdv_relecture_{fiche_reference.id}"
    cle_texte = f"{base}_texte"
    cle_confirmation = f"{base}_confirmation"
    cle_reference = f"{base}_reference"

    reference = (fiche_reference, questions_proposees)

    if st.session_state.get(cle_reference) != reference:
        st.session_state[cle_reference] = reference
        st.session_state[cle_texte] = "\n".join(questions_proposees)
        st.session_state[cle_confirmation] = False

    st.write("**Relire la proposition**")
    if contenu_selectionne:
        st.caption("Texte sélectionné pour cette proposition")

        if "notes" in contenu_selectionne:
            st.write("**Notes sélectionnées**")
            st.text(contenu_selectionne["notes"])

        if "questions" in contenu_selectionne:
            st.write("**Questions sélectionnées**")
            for question in contenu_selectionne["questions"]:
                st.text(question)

        st.caption(
            "Comparez les questions proposées à ce texte. Modifiez ou retirez tout détail que vous ne souhaitez pas aborder."
        )
    st.caption(
        "Modifiez ou retirez les questions proposées avant de confirmer. L’ajout conserve vos notes et vos questions déjà enregistrées."
    )

    texte = st.text_area(
        "Questions proposées, une par ligne",
        key=cle_texte,
        max_chars=15030,
        on_change=retirer_confirmation_rendez_vous,
        args=(cle_confirmation,),
    )
    confirmation = st.checkbox(
        "J’ai relu ces questions et je souhaite les ajouter à ma fiche.",
        key=cle_confirmation,
    )
    ajouter = st.button(
        "Ajouter les questions relues",
        key=f"{base}_ajouter",
        disabled=not confirmation,
    )

    if not ajouter or not confirmation:
        return None

    questions = tuple(
        ligne.strip()
        for ligne in texte.splitlines()
        if ligne.strip()
    )

    if not questions:
        st.warning("Conservez au moins une question à ajouter.")
        return None

    try:
        return enregistrer_questions_relues(
            profil,
            fiche_reference,
            questions,
            modifie_le=datetime.now(timezone.utc),
            confirmer=True,
        )
    except ValueError as erreur:
        st.error(str(erreur))
        return None
