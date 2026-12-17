from groq import APITimeoutError, APIConnectionError, APIStatusError, Groq

from nurtureai.assistant import quota_groq
from nurtureai.assistant.assistant_documentaire import GenerationIndisponible


class RequeteGroqRefusee(ValueError):
    """Signale un refus de la requête par le fournisseur."""


class CleGroqRefusee(RequeteGroqRefusee):
    """Signale une erreur d’authentification retournée par Groq."""


class GenerationGroqInterrompue(ValueError):
    """Signale une génération qui ne s’est pas terminée normalement."""

    def __init__(self, message: str, *, raison: str = "autre"):
        """Conserve le message et ramène le motif d’interruption aux catégories prises en charge."""
        super().__init__(message)
        self.raison = (
            raison
            if raison in {"length", "tool_calls", "content_filter"}
            else "autre"
        )


class ReponseGroqVide(ValueError):
    """Signale une absence de réponse textuelle exploitable."""


class VerificationGroqImpossible(GenerationIndisponible):
    """Motif local affichable sans détail du fournisseur."""


def verifier_cle_groq(cle_api: str) -> None:
    """Vérifie que Groq autorise la lecture des modèles, sans lancer de génération."""
    if not isinstance(cle_api, str) or not cle_api.strip():
        raise ValueError("La clé API Groq est absente.")

    try:
        with Groq(api_key=cle_api, timeout=5.0, max_retries=0) as client:
            catalogue = client.models.list()
            if catalogue is not None and not any(m.id == "openai/gpt-oss-20b" for m in catalogue.data):
                raise VerificationGroqImpossible("Le modèle de classification Groq est inaccessible.")
    except APITimeoutError:
        raise VerificationGroqImpossible("Délai de vérification Groq dépassé.") from None
    except APIStatusError as erreur:
        if erreur.status_code == 429:
            raise VerificationGroqImpossible("Quota Groq atteint. Réessayez plus tard.") from None
        if erreur.status_code in (401, 403):
            raise CleGroqRefusee("Groq a refusé la clé ou ses droits d’accès.") from None
        raise GenerationIndisponible("La vérification de la clé Groq est indisponible.") from None
    except APIConnectionError:
        raise GenerationIndisponible("La vérification de la clé Groq est indisponible.") from None


def generer_reponse_groq(
    messages: tuple[dict[str, str], ...],
    *,
    cle_api: str,
    modele: str,
) -> str:
    """Appelle Groq et retourne une réponse textuelle complète."""
    if not messages:
        raise ValueError("La génération nécessite des messages.")

    if not isinstance(cle_api, str) or not cle_api.strip():
        raise ValueError("La clé API Groq est absente.")

    if not isinstance(modele, str) or not modele.strip():
        raise ValueError("Le modèle Groq doit être renseigné.")

    if quota_groq.en_pause(modele):
        raise GenerationIndisponible("Délai de reprise Groq en cours.")

    try:
        with Groq(
            api_key=cle_api,
            timeout=20.0,
            max_retries=0,
        ) as client:
            completions = client.chat.completions
            brut = getattr(completions, "with_raw_response", None) if quota_groq.suivi_actif() else None
            resultat = (brut or completions).create(
                model=modele,
                messages=list(messages), # type: ignore
                max_completion_tokens=1024,
                stream=False,
            ) # type: ignore
            if brut is not None:
                quota_groq.enregistrer(modele, resultat.headers)
                resultat = resultat.parse()
    except APIConnectionError:
        raise GenerationIndisponible(
            "Connexion à Groq indisponible."
        ) from None
    except APIStatusError as erreur:
        if erreur.status_code == 429:
            quota_groq.enregistrer(modele, erreur.response.headers, limite=True)
        if erreur.status_code in (408, 429) or erreur.status_code >= 500:
            raise GenerationIndisponible(
                "Service Groq temporairement indisponible."
            ) from None

        type_refus = CleGroqRefusee if erreur.status_code == 401 else RequeteGroqRefusee
        raise type_refus(
            "La requête Groq a été refusée. Vérifier la configuration de la clé et du modèle."
        ) from None

    if not resultat.choices:
        raise ReponseGroqVide("Groq n’a retourné aucune réponse.")

    choix = resultat.choices[0]

    # Interpréter le motif de fin avant de lire un éventuel texte partiel.
    if choix.finish_reason != "stop":
        raise GenerationGroqInterrompue(
            "La génération ne s’est pas terminée normalement.",
            raison=choix.finish_reason,
        )

    texte = choix.message.content

    if not isinstance(texte, str) or not texte.strip():
        raise ReponseGroqVide("Groq n’a retourné aucun texte exploitable.")

    return texte

def creer_appel_groq_rendez_vous(*, cle_api: str, modele: str, signaler_refus_cle: bool = False):
    """Prépare un appel Groq sans contacter le fournisseur."""
    def appeler(messages: tuple[dict[str, str], ...]) -> str:
        """Envoie les messages à Groq et traite les réponses refusées ou inexploitables comme une indisponibilité."""
        try:
            return generer_reponse_groq(
                messages,
                cle_api=cle_api,
                modele=modele,
            )
        except CleGroqRefusee:
            if signaler_refus_cle:
                raise
            raise GenerationIndisponible("Groq n’a pas fourni de réponse exploitable.") from None
        except (
            RequeteGroqRefusee,
            GenerationGroqInterrompue,
            ReponseGroqVide,
        ):
            raise GenerationIndisponible(
                "Groq n’a pas fourni de réponse exploitable."
            ) from None

    return appeler
