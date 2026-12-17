from collections.abc import Callable
from functools import partial

from nurtureai.assistant.assistant_documentaire import traiter_demande
from nurtureai.assistant.fournisseurs import generer as generer_service
from nurtureai.assistant.quota_groq import reprise_audit_possible
from nurtureai.assistant.reponse_auditee import ReponseInvalide
from nurtureai.assistant.classification_intentions import CONSIGNES_CLASSIFICATION, classer_demande_experimentale
from nurtureai.assistant.generation_groq import (
    CleGroqRefusee,
    GenerationGroqInterrompue,
    ReponseGroqVide,
    RequeteGroqRefusee,
    generer_reponse_groq,
)


def traiter_demande_fournisseur(
    question: str,
    corpus: tuple[dict, ...],
    *,
    cle_api: str,
    modele: str,
    modele_classification: str | None = None,
    fournisseur: str = "Groq",
    urgence_signalee: bool = False,
    mode: str = "laboratoire",
    consignes_classification: str = CONSIGNES_CLASSIFICATION,
    rechercher: Callable[[str, tuple[dict, ...]], tuple[dict, ...]] | None = None,
) -> dict:
    """Relie la chaîne documentaire aux adaptateurs distants."""
    adaptateur = generer_reponse_groq if fournisseur == "Groq" else partial(generer_service, fournisseur)
    appel_distant = partial(
        adaptateur,
        cle_api=cle_api,
        modele=modele,
    )

    etape = "classification"

    def generer(messages):
        """Marque le passage à la génération documentaire avant d’appeler le modèle choisi."""
        nonlocal etape
        if etape == "audit_documentaire" and not reprise_audit_possible(modele):
            raise ReponseInvalide("Quota insuffisant pour reprendre l’audit.")
        etape = "generation_documentaire" if etape == "classification" else "audit_documentaire"
        return appel_distant(messages)

    classer = partial(
        classer_demande_experimentale,
        consignes=consignes_classification,
        generer=partial(
            adaptateur,
            cle_api=cle_api,
            modele=modele if modele_classification is None else modele_classification,
        ),
    )

    try:
        return traiter_demande(
            question,
            corpus,
            classer=classer,
            generer=generer,
            urgence_signalee=urgence_signalee,
            mode=mode,
            rechercher=rechercher,
        )
    except CleGroqRefusee:
        return {
            "statut": "cle_groq_refusee" if fournisseur == "Groq" else "cle_refusee",
            "reponse": f"{fournisseur} a refusé la clé API.",
            "sources": (),
        }
    except RequeteGroqRefusee:
        return {
            "statut": "requete_refusee",
            "reponse": (
                "Le fournisseur a refusé la requête. Vérifiez la configuration de l’essai."
            ),
            "sources": (),
        }
    except GenerationGroqInterrompue as erreur:
        return {
            "statut": "generation_interrompue",
            "etape": etape,
            "motif_interruption": erreur.raison,
            "reponse": (
                "Le traitement distant ne s’est pas terminé normalement. Aucun texte partiel n’est affiché."
            ),
            "sources": (),
        }
    except ReponseGroqVide:
        return {
            "statut": "reponse_vide",
            "reponse": (
                "Le fournisseur n’a retourné aucun texte exploitable."
            ),
            "sources": (),
        }


# Les laboratoires historiques utilisent Groq par défaut.
traiter_demande_groq = traiter_demande_fournisseur
