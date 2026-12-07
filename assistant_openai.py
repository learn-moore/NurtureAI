from functools import partial

from openai import APIConnectionError, APIStatusError, OpenAI

from assistant_documentaire import GenerationIndisponible, traiter_demande
from classification_intentions import classer_demande_experimentale


class ReponseOpenAIInexploitable(RuntimeError):
    def __init__(self, statut: str, message: str):
        super().__init__(message)
        self.statut = statut


def generer_reponse_openai(
    messages: tuple[dict[str, str], ...], *, cle_api: str, modele: str
) -> str:
    """Envoie les messages prévisualisés à l’API Responses."""
    try:
        with OpenAI(
            api_key=cle_api,
            base_url="https://api.openai.com/v1",
            timeout=20.0,
            max_retries=0,
        ) as client:
            resultat = client.responses.create(
                model=modele,
                input=list(messages),
                max_output_tokens=1024,
                store=False,
            )
    except APIConnectionError:
        raise GenerationIndisponible("Connexion à OpenAI indisponible.") from None
    except APIStatusError as erreur:
        if erreur.status_code in (408, 429) or erreur.status_code >= 500:
            raise GenerationIndisponible("Service OpenAI temporairement indisponible.") from None
        raise ReponseOpenAIInexploitable(
            "requete_refusee",
            "OpenAI a refusé la requête. Vérifiez la configuration ou l’accès au modèle.",
        ) from None

    if resultat.status != "completed":
        raise ReponseOpenAIInexploitable(
            "generation_interrompue",
            "Le traitement OpenAI est incomplet. Aucun texte partiel n’est affiché.",
        )

    texte = resultat.output_text.strip()
    if not texte:
        raise ReponseOpenAIInexploitable(
            "reponse_vide",
            "OpenAI n’a retourné aucun texte exploitable.",
        )
    return texte


def traiter_demande_openai(
    question: str,
    corpus: tuple[dict, ...],
    *,
    cle_api: str,
    modele: str,
    modele_classification: str,
    mode: str = "medical",
) -> dict:
    appel = partial(generer_reponse_openai, cle_api=cle_api)
    classer = partial(
        classer_demande_experimentale,
        generer=partial(appel, modele=modele_classification),
    )

    try:
        return traiter_demande(
            question,
            corpus,
            classer=classer,
            generer=partial(appel, modele=modele),
            mode=mode,
        )
    except ReponseOpenAIInexploitable as erreur:
        return {"statut": erreur.statut, "reponse": str(erreur), "sources": ()}
