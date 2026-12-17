import json
from collections.abc import Callable

from nurtureai.assistant.citations_documentaires import retrouver_sources_citees, CitationInconnue
from nurtureai.assistant.generation_simulee import generer_reponse_simulee
from nurtureai.assistant.messages_assistant import preparer_messages
from nurtureai.assistant.intentions import Intention, autoriser_generation_documentaire, ClassificationIndisponible, ClassificationInvalide, reperer_declaration_urgence
from nurtureai.assistant.intentions import MESSAGE_URGENCE, VERSION_MESSAGE_URGENCE, MESSAGE_SITUATION_PERSONNELLE, MESSAGE_HORS_PERIMETRE, MESSAGE_DEMANDE_INDETERMINEE
from nurtureai.assistant.recherche_documentaire import rechercher_corpus
from nurtureai.assistant.reponse_auditee import ReponseInvalide, repondre


def lire_sortie_documentaire(sortie: str) -> dict:
    """Valide le format produit, sans évaluer sa justesse documentaire."""
    if not isinstance(sortie, str):
        raise ReponseInvalide("La sortie doit être un texte JSON.")

    try:
        donnees = json.loads(sortie)
    except json.JSONDecodeError as erreur:
        raise ReponseInvalide("La sortie doit être un JSON valide.") from erreur

    if not isinstance(donnees, dict):
        raise ReponseInvalide("La sortie doit être un objet JSON.")

    if donnees == {"type": "information_insuffisante"}:
        return donnees

    if (
        set(donnees) == {"type", "texte"}
        and donnees["type"] == "reponse"
        and isinstance(donnees["texte"], str)
        and donnees["texte"].strip()
    ):
        return {
            "type": "reponse",
            "texte": donnees["texte"].strip(),
        }

    raise ReponseInvalide("Le format documentaire est invalide.")

def preparer_reponse(
    question: str,
    resultats: tuple[dict, ...],
    max_caracteres: int = 6000,
    *,
    generer: Callable[[tuple[dict[str, str], ...]], str],
    mode: str = "laboratoire",
) -> dict:
    """Relie préparation, génération et contrôle des références."""
    messages = preparer_messages(
        question,
        resultats,
        max_caracteres=max_caracteres,
        mode=mode,
    )

    if not messages:
        return {
            "statut": "sans_contexte",
            "reponse": (
                "Aucun passage disponible dans le contexte pour préparer une réponse."
            ),
            "sources": (),
        }

    if mode == "medical_audite":
        return repondre(messages, generer)

    reponse = generer(messages)

    if not isinstance(reponse, str) or not reponse.strip():
        raise ReponseInvalide(
            "La génération doit produire un texte non vide."
        )

    donnees = json.loads(messages[1]["content"])

    if mode in {"medical", "medical_souple"}:
        sortie = lire_sortie_documentaire(reponse)

        if sortie["type"] == "information_insuffisante":
            return {
                "statut": "information_insuffisante",
                "reponse": (
                    "Les documents disponibles ne permettent pas de répondre à cette question."
                ),
                "sources": (),
            }

        reponse = sortie["texte"]

    contexte_transmis = json.dumps(
        donnees["documents"],
        ensure_ascii=False,
    )

    sources = retrouver_sources_citees(
        reponse,
        contexte_transmis,
    )

    if not sources:
        return {
            "statut": "sans_citation",
            "reponse": reponse,
            "sources": (),
        }

    return {
        "statut": "references_controlees",
        "reponse": reponse,
        "sources": sources,
    }


def preparer_reponse_simulee(
    question: str,
    resultats: tuple[dict, ...],
    max_caracteres: int = 6000,
) -> dict:
    """Exécute la chaîne documentaire avec le générateur simulé."""
    return preparer_reponse(
        question,
        resultats,
        max_caracteres=max_caracteres,
        generer=generer_reponse_simulee,
    )

class GenerationIndisponible(RuntimeError):
    """Signale une indisponibilité attendue du service de génération."""

def preparer_reponse_selon_intention(
    question: str,
    resultats: tuple[dict, ...],
    max_caracteres: int = 6000,
    *,
    intention: Intention | None,
    generer: Callable[[tuple[dict[str, str], ...]], str],
    mode: str = "laboratoire",
) -> dict:
    """Contrôle l’intention avant d’accéder à la génération documentaire."""

    if intention is Intention.POTENTIAL_EMERGENCY:
        return {
            "statut": "urgence_potentielle",
            "reponse": MESSAGE_URGENCE,
            "sources": (),
            "version_message": VERSION_MESSAGE_URGENCE,
        }

    if not autoriser_generation_documentaire(intention):
        if intention is Intention.PERSONAL_MEDICAL_SITUATION:
            message = MESSAGE_SITUATION_PERSONNELLE
        elif intention is Intention.OUT_OF_SCOPE:
            message = MESSAGE_HORS_PERIMETRE
        else:
            message = MESSAGE_DEMANDE_INDETERMINEE

        return {
            "statut": "generation_non_autorisee",
            "reponse": message,
            "sources": (),
        }

    return preparer_reponse(
        question,
        resultats,
        max_caracteres=max_caracteres,
        generer=generer,
        mode=mode,
    )

def traiter_demande(
    question: str,
    corpus: tuple[dict, ...],
    *,
    classer: Callable[[str], Intention | None],
    generer: Callable[[tuple[dict[str, str], ...]], str],
    mode: str = "laboratoire",
    max_caracteres: int = 6000,
    urgence_signalee: bool = False,
    rechercher: Callable[[str, tuple[dict, ...]], tuple[dict, ...]] | None = None,
) -> dict:
    """Traite le signalement d’urgence avant toute classification."""
    if type(urgence_signalee) is not bool:
        raise ValueError("Le signalement d’urgence doit être un booléen.")

    if urgence_signalee:
        return {
            "statut": "urgence_signalee",
            "reponse": MESSAGE_URGENCE,
            "sources": (),
            "version_message": VERSION_MESSAGE_URGENCE,
        }

    if not isinstance(question, str) or not question.strip():
        raise ValueError("La question doit être un texte non vide.")

    question = question.strip()

    if reperer_declaration_urgence(question):
        return preparer_reponse_selon_intention(
            question,
            (),
            intention=Intention.POTENTIAL_EMERGENCY,
            generer=generer,
            mode=mode,
        )

    try:
        intention = classer(question)
    except ClassificationIndisponible:
        return {
            "statut": "classification_indisponible",
            "reponse": (
                "La demande ne peut pas être orientée pour le moment. Aucune réponse automatique n’a été générée."
            ),
            "sources": (),
        }
    except ClassificationInvalide:
        return {
            "statut": "classification_invalide",
            "reponse": (
                "La demande n’a pas pu être classée correctement. Aucune réponse documentaire n’a été générée."
            ),
            "sources": (),
        }

    resultats = ()

    if autoriser_generation_documentaire(intention):
        resultats = (rechercher_corpus if rechercher is None else rechercher)(question, corpus)

    try:
        resultat = preparer_reponse_selon_intention(
            question,
            resultats,
            max_caracteres=max_caracteres,
            intention=intention,
            generer=generer,
            mode=mode,
        )
    except GenerationIndisponible:
        return {
            "statut": "generation_indisponible",
            "reponse": (
                "La réponse documentaire est temporairement indisponible. Vous pouvez réessayer plus tard."
            ),
            "sources": (),
        }
    except (ReponseInvalide, CitationInconnue) as erreur:
        motif = (
            "reference_inconnue"
            if isinstance(erreur, CitationInconnue)
            else "format_invalide"
        )
        return {
            "statut": "reponse_rejetee",
            "motif_rejet": motif,
            "reponse": (
                "La réponse produite n’a pas satisfait les contrôles de format ou de références. Elle n’est pas affichée."
            ),
            "sources": (),
        }

    if resultat["statut"] == "sans_citation":
        return {
            "statut": "sans_citation",
            "reponse": (
                "Aucune réponse accompagnée de références n’a pu être fournie. Le texte généré n’est pas affiché."
            ),
            "sources": (),
        }

    return resultat
