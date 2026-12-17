"""Réglage de la clé Groq personnelle et mémorisation facultative."""

from nurtureai.assistant.fournisseurs import LIBELLES, SERVICES, ErreurService, verifier_cle
from datetime import datetime, timezone
from uuid import uuid4

import streamlit as st

from nurtureai.assistant.assistant_documentaire import GenerationIndisponible
from nurtureai.assistant.quota_groq import attente
from nurtureai.assistant.generation_groq import CleGroqRefusee, VerificationGroqImpossible, verifier_cle_groq
from nurtureai.interface.guide import RUBRIQUE_GROQ, rubriques_guide
from nurtureai.stockage.stockage_cle_groq import synchroniser_stockage_cle_groq


CLE_SESSION = "groq_cle_personnelle"
CLE_SAISIE = "groq_saisie_cle"
CLE_OPERATION = "groq_operation_stockage"
CLE_ORIGINE = "groq_origine_cle"
MESSAGE_CLE_REFUSEE = "Groq (GroqCloud) a refusé la clé API. Vérifiez-la dans « Fournisseurs IA » dans le menu latéral."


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


def verifier_destination(nom, cle):
    """Intercepter localement les erreurs de collage reconnaissables."""
    if not cle.isascii() or not cle.isprintable() or " " in cle:
        raise CleGroqRefusee()
    for prefixe, cible in (("sk-ant-", "Anthropic"), ("sk-proj-", "OpenAI"),
                           ("gsk_", "Groq"), ("AIza", "Gemini")):
        if cle.startswith(prefixe) and cible != nom:
            raise VerificationGroqImpossible(f"Cette clé semble destinée à {LIBELLES[cible]}. Aucun envoi effectué.")


def enregistrer_cle_groq() -> None:
    """Active la clé uniquement après vérification et efface le champ soumis."""
    cle = st.session_state.get(CLE_SAISIE, "").strip()
    st.session_state[CLE_SAISIE] = ""
    st.session_state.pop("groq_erreur_verification", None)
    if not cle:
        st.session_state["groq_erreur_verification"] = "Saisissez une clé Groq (GroqCloud)."
        return

    try:
        verifier_destination("Groq", cle)
        verifier_cle_groq(cle)
    except CleGroqRefusee:
        st.session_state["groq_erreur_verification"] = "Groq (GroqCloud) a refusé cette clé ou ses droits d’accès."
    except VerificationGroqImpossible as exc:
        st.session_state["groq_erreur_verification"] = str(exc)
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


def fournisseur():
    return st.session_state.get("ia_fournisseur", "Groq")


def changer_fournisseur():
    for cle in list(st.session_state):
        if cle.startswith(("preparation_rdv_", "assistant_envoyer_")) or cle in {
            "assistant_direct", "assistant_mode_session", "assistant_exclusion",
            "assistant_apercu", "assistant_question_soumise", "assistant_resultat",
            "assistant_historique", "assistant_autorisation", "assistant_envoi_termine",
            "assistant_modele", "assistant_dernier_modele", "assistant_saisie_chat",
        }:
            st.session_state.pop(cle, None)


def retirer(nom):
    if nom == "Groq":
        retirer_cle_groq()
    else:
        for suffixe in ("cle_personnelle", "saisie_cle", "quotas", "erreur_verification"):
            st.session_state.pop(f"{nom.lower()}_{suffixe}", None)


def retirer_tout():
    for nom in SERVICES:
        retirer(nom)
    changer_fournisseur()


def enregistrer(nom):
    prefixe = nom.lower()
    saisie = prefixe + "_saisie_cle"
    erreur = prefixe + "_erreur_verification"
    session = prefixe + "_cle_personnelle"
    cle = st.session_state.get(saisie, "").strip()
    st.session_state[saisie] = ""
    if not cle:
        st.session_state[erreur] = f"Saisissez une clé {LIBELLES[nom]}."
        return
    try:
        # Une nouvelle clé ne doit pas hériter du quota de la précédente.
        verifier_destination(nom, cle)
        verifier_cle(nom, cle)
    except CleGroqRefusee:
        st.session_state[erreur] = f"{LIBELLES[nom]} a refusé la clé ou ses droits d’accès."
    except (ErreurService, VerificationGroqImpossible) as exc:
        st.session_state[erreur] = str(exc)
    else:
        if st.session_state.get(session) != cle:
            st.session_state.pop(prefixe + "_quotas", None)
        st.session_state[session] = cle
        st.session_state.pop(erreur, None)


def afficher_fournisseurs():
    with st.sidebar.popover("Fournisseurs IA", icon=":material/key:"):
        nom = st.radio("Fournisseur actif", list(SERVICES), key="ia_fournisseur",
                       format_func=LIBELLES.get, on_change=changer_fournisseur)
        st.caption("Assistant et rendez-vous · Changer de fournisseur efface la conversation et les aperçus.")
        actifs = [n for n in SERVICES if st.session_state.get(n.lower() + "_cle_personnelle")]
        st.markdown(f"**{LIBELLES[nom]}**")
        if nom == "Groq":
            afficher_cle_groq()
        else:
            prefixe = nom.lower()
            st.caption(f"Modèle · {SERVICES[nom].principal}")
            if nom in actifs:
                st.success("Clé personnelle vérifiée et active pour cette session.")
                st.button("Retirer ma clé", key=prefixe + "_retirer", on_click=retirer, args=(nom,))
            else:
                st.info("Clé absente. Les aperçus locaux restent disponibles.")
            with st.expander(f"Obtenir une clé {LIBELLES[nom]}"):
                st.markdown(rubriques_guide()[f"Obtenir une clé {LIBELLES[nom]}"])
            st.caption("Clé limitée à cette session. La vérification consulte le modèle sans génération.")
            afficher_quotas()
            with st.form(prefixe + "_formulaire", clear_on_submit=True):
                st.text_input(f"Clé API {LIBELLES[nom]} personnelle", type="password", key=prefixe + "_saisie_cle")
                st.form_submit_button("Vérifier et utiliser", key=prefixe + "_utiliser",
                                      on_click=enregistrer, args=(nom,))
            if erreur := st.session_state.get(prefixe + "_erreur_verification"):
                st.error(erreur)
        if actifs:
            st.button("Retirer toutes mes clés", key="ia_retirer_tout", on_click=retirer_tout)

        if st.toggle("Afficher le récapitulatif des clés", key="ia_afficher_cles"):
            st.markdown("| Fournisseur | Clé personnelle |\n|---|---|\n" + "\n".join(
                f"| {libelle} | {'✅ Vérifiée' if n in actifs else 'Absente'} |"
                for n, libelle in LIBELLES.items()
            ))


def afficher_cle_groq():
    if st.session_state.get(CLE_SESSION):
        st.success("Clé personnelle vérifiée et active pour cette session.")
        if st.session_state.get(CLE_ORIGINE) == "navigateur" and CLE_OPERATION not in st.session_state:
            st.caption("Clé mémorisée sur ce navigateur.")
    elif partage_groq_autorise():
        st.caption("Une clé serveur peut être utilisée si elle est configurée. Votre clé personnelle reste prioritaire.")
    else:
        st.caption("Une clé personnelle est nécessaire pour les envois à Groq (GroqCloud). Le suivi et les aperçus restent accessibles sans clé.")
    if st.session_state.get(CLE_SESSION) or st.session_state.get("groq_retrait_a_reessayer"):
        st.button("Retirer ma clé", key="groq_retirer_cle", on_click=retirer_cle_groq)

    with st.expander(RUBRIQUE_GROQ, icon=":material/help_outline:"):
        st.markdown(rubriques_guide()[RUBRIQUE_GROQ])
    afficher_quotas()
    with st.form("groq_formulaire_cle", clear_on_submit=True):
        st.text_input("Clé API Groq (GroqCloud) personnelle", type="password", key=CLE_SAISIE)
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
    return st.session_state.setdefault(fournisseur().lower() + "_quotas", {})


def afficher_attente(*modeles):
    secondes = attente(quotas_session(), *modeles)
    if not secondes:
        return False
    minutes, reste = divmod(secondes, 60)
    delai = f"{minutes} min {reste:02d} s" if minutes else f"{reste} s"
    st.warning(f"Limite {LIBELLES[fournisseur()]} atteinte. Attente minimale au dernier contrôle · {delai}. "
               "Un nouveau clic vérifiera le délai avant l’envoi. Aucun renvoi automatique.")
    return True


def afficher_quotas():
    nom = fournisseur()
    service = SERVICES[nom]
    st.markdown("**Quotas · dernier relevé**")
    st.caption("Limites de débit partagées, hors facturation. — indique une valeur non communiquée.")
    releves = quotas_session()
    for modele in dict.fromkeys([service.principal, *releves]):
        releve = releves.get(modele, {})
        st.caption(service.modeles.get(modele, modele))
        lignes = ["| Unité | Total | Consommé | Restant |", "|---|---:|---:|---:|"]
        for unite, titre in (("requests", "Requêtes"), ("tokens", "Jetons")):
            if nom == "Groq":
                titre += "/j" if unite == "requests" else "/min"
            total = releve.get("limit_" + unite)
            reste = releve.get("remaining_" + unite)
            utilise = total - reste if total is not None and reste is not None and total >= reste else None
            lignes.append("| " + titre + " | " + " | ".join(
                str(v) if v is not None else "—" for v in (total, utilise, reste)) + " |")
        st.markdown("\n".join(lignes))
        if releve:
            date = datetime.fromtimestamp(releve["date"], timezone.utc)
            st.caption(date.strftime("%d/%m à %H:%M:%S UTC"))
        if afficher_attente(modele) and releve.get("estimation"):
            st.caption("Délai non communiqué. Pause locale de 60 secondes.")
    lien = {"Groq": "https://console.groq.com/settings/limits",
            "OpenAI": "https://platform.openai.com/settings/organization/limits",
            "Anthropic": "https://platform.claude.com/settings/limits",
            "Gemini": "https://aistudio.google.com/rate-limit"}[nom]
    st.markdown(f"[Consulter les limites chez {LIBELLES[nom]}]({lien})")


afficher_reglage_groq = afficher_fournisseurs
