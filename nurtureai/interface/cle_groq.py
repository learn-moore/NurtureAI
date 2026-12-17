"""Réglage de la clé Groq personnelle et mémorisation facultative."""

from datetime import datetime, timezone
from uuid import uuid4

import streamlit as st

from nurtureai.assistant.assistant_documentaire import GenerationIndisponible
from nurtureai.assistant.quota_groq import attente
from nurtureai.assistant.generation_groq import CleGroqRefusee, verifier_cle_groq
from nurtureai.interface.guide import RUBRIQUE_GROQ, rubriques_guide
from nurtureai.stockage.stockage_cle_groq import synchroniser_stockage_cle_groq


CLE_SESSION = "groq_cle_personnelle"
CLE_SAISIE = "groq_saisie_cle"
CLE_OPERATION = "groq_operation_stockage"
CLE_ORIGINE = "groq_origine_cle"
MESSAGE_CLE_REFUSEE = "Groq a refusé la clé API. Vérifiez-la dans « Clé Groq » dans le menu latéral."


def partage_groq_autorise():
    """Seul le booléen TOML true active le recours à la clé du serveur."""
    try:
        return st.secrets.get("GROQ_ALLOW_SERVER_KEY", False) is True
    except FileNotFoundError:
        return False


def lire_cle_groq():
    """Lit le secret serveur uniquement si le partage a été activé explicitement."""
    cle_personnelle = st.session_state.get(CLE_SESSION)
    if cle_personnelle:
        return cle_personnelle
    if not partage_groq_autorise():
        raise KeyError("Clé Groq personnelle requise")
    return st.secrets["GROQ_API_KEY"]


def retirer_cle_groq() -> None:
    """Retire la clé personnelle et la saisie masquée de la session."""
    st.session_state.pop("groq_quotas", None)
    st.session_state.pop(CLE_SESSION, None)
    st.session_state.pop(CLE_SAISIE, None)
    st.session_state.pop("groq_erreur_verification", None)
    memorisee = st.session_state.get(CLE_ORIGINE) == "navigateur"
    st.session_state[CLE_ORIGINE] = "session"
    if memorisee or st.session_state.get("groq_retrait_a_reessayer"):
        st.session_state[CLE_OPERATION] = {"id": uuid4().hex, "cle": None}


def enregistrer_cle_groq() -> None:
    """Active la clé uniquement après vérification et efface le champ soumis."""
    cle = st.session_state.get(CLE_SAISIE, "").strip()
    st.session_state[CLE_SAISIE] = ""
    st.session_state.pop("groq_erreur_verification", None)
    if not cle:
        st.session_state["groq_erreur_verification"] = "Saisissez une clé Groq."
        return

    try:
        verifier_cle_groq(cle)
    except CleGroqRefusee:
        st.session_state["groq_erreur_verification"] = "Groq a refusé cette clé ou ses droits d’accès."
    except GenerationIndisponible:
        st.session_state["groq_erreur_verification"] = "La vérification est temporairement indisponible. Réessayez dans un instant."
    else:
        if cle != st.session_state.get(CLE_SESSION):
            st.session_state.pop("groq_quotas", None)
        st.session_state[CLE_SESSION] = cle
        memoriser = st.session_state.get("groq_memoriser_cle", False)
        memorisee_avant = st.session_state.get(CLE_ORIGINE) == "navigateur"
        st.session_state[CLE_ORIGINE] = "navigateur" if memoriser else "session"
        if memoriser or memorisee_avant or st.session_state.get("groq_retrait_a_reessayer"):
            st.session_state[CLE_OPERATION] = {"id": uuid4().hex, "cle": cle if memoriser else None}


def synchroniser_cle_groq() -> None:
    """Applique la clé mémorisée et traite les confirmations de stockage."""
    operation = st.session_state.get(CLE_OPERATION)
    retour = synchroniser_stockage_cle_groq(operation)
    if retour is None:
        return

    if operation is not None:
        if retour.get("operation") != operation["id"]:
            return
        st.session_state.pop(CLE_OPERATION, None)
        if retour["erreur"]:
            st.session_state[CLE_ORIGINE] = "session"
            st.session_state["groq_erreur_stockage"] = (
                "La copie navigateur n’a pas pu être retirée. Réessayez depuis ce menu."
                if operation["cle"] is None
                else "La clé est active pour cette session. Le navigateur n’a pas pu la mémoriser."
            )
            st.session_state["groq_retrait_a_reessayer"] = operation["cle"] is None
            return
        st.session_state.pop("groq_erreur_stockage", None)
        st.session_state.pop("groq_retrait_a_reessayer", None)

    if st.session_state.get(CLE_ORIGINE) != "session" and not retour["erreur"]:
        if (retour["cle"] or None) != st.session_state.get(CLE_SESSION):
            st.session_state.pop("groq_quotas", None)
        if retour["cle"]:
            st.session_state[CLE_SESSION] = retour["cle"]
            st.session_state[CLE_ORIGINE] = "navigateur"
        else:
            st.session_state.pop(CLE_SESSION, None)
            st.session_state.pop(CLE_ORIGINE, None)


def afficher_reglage_groq() -> None:
    """Affiche les commandes de saisie et de retrait de la clé partagée par les fonctions IA."""
    with st.sidebar.popover("Clé Groq", icon=":material/key:"):
        st.caption("La clé personnelle est utilisée pour l’assistant et la préparation IA des rendez-vous.")
        if st.session_state.get(CLE_SESSION):
            st.success("Clé personnelle vérifiée et active pour cette session.")
            if st.session_state.get(CLE_ORIGINE) == "navigateur" and CLE_OPERATION not in st.session_state:
                st.caption("Clé mémorisée sur ce navigateur.")
        elif partage_groq_autorise():
            st.caption("Une clé serveur peut être utilisée si elle est configurée. Votre clé personnelle reste prioritaire.")
        else:
            st.caption("Une clé personnelle est nécessaire pour les envois à Groq. Le suivi et les aperçus restent accessibles sans clé.")
        if st.session_state.get(CLE_SESSION) or st.session_state.get("groq_retrait_a_reessayer"):
            st.button("Retirer ma clé", key="groq_retirer_cle", on_click=retirer_cle_groq)

        with st.expander(RUBRIQUE_GROQ, icon=":material/help_outline:"):
            st.markdown(rubriques_guide()[RUBRIQUE_GROQ])
        afficher_quotas()
        with st.form("groq_formulaire_cle", clear_on_submit=True):
            st.text_input("Clé API Groq personnelle", type="password", key=CLE_SAISIE)
            st.checkbox(
                "Mémoriser sur ce navigateur",
                key="groq_memoriser_cle",
                help="La clé sera stockée sans chiffrement dans le stockage local de ce site. À utiliser sur un navigateur privé.",
            )
            st.caption("La mémorisation conserve la clé sans chiffrement. Sur un appareil partagé, laissez cette case décochée.")
            st.form_submit_button("Vérifier et utiliser", key="groq_utiliser_cle", on_click=enregistrer_cle_groq)

        erreur = st.session_state.get("groq_erreur_verification")
        if erreur:
            st.error(erreur)
        if erreur_stockage := st.session_state.get("groq_erreur_stockage"):
            st.warning(erreur_stockage)


def quotas_session():
    return st.session_state.setdefault("groq_quotas", {})


def afficher_attente(*modeles):
    secondes = attente(quotas_session(), *modeles)
    if not secondes:
        return False
    minutes, reste = divmod(secondes, 60)
    delai = f"{minutes} min {reste:02d} s" if minutes else f"{reste} s"
    st.warning(f"Limite Groq atteinte. Attente minimale au dernier contrôle · {delai}. "
               "Un nouveau clic vérifiera le délai avant l’envoi. Aucun renvoi automatique.")
    return True


def afficher_quotas():
    for modele, releve in quotas_session().items():
        date = datetime.fromtimestamp(releve["date"], timezone.utc).strftime("%d/%m à %H:%M:%S UTC")
        st.caption(f"{modele} · Dernier relevé le {date}")
        for unite, libelle in (("requests", "Requêtes par jour"), ("tokens", "Jetons par minute")):
            solde = releve.get(f"remaining_{unite}")
            plafond = releve.get(f"limit_{unite}")
            if solde is not None:
                suffixe = f" sur {plafond}" if plafond is not None else ""
                st.write(f"{libelle} · {solde}{suffixe} disponibles au dernier relevé")
        if afficher_attente(modele) and releve.get("estimation"):
            st.caption("Groq n’a pas précisé de délai. Pause locale de 60 secondes.")
