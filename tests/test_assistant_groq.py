import json
from pathlib import Path

import pytest

from nurtureai.assistant import assistant_groq
from nurtureai.assistant.corpus_documentaire import charger_corpus


CHEMIN_CORPUS = (
    Path(__file__).resolve().parents[1]
    / "donnees" / "essais"
    / "corpus_fictif.json"
)


def test_branchement_classification_puis_generation(monkeypatch):
    """Vérifie que Groq reçoit la classification avant la génération avec contexte et citations."""
    appels = []

    def faux_appel(messages, *, cle_api, modele):
        """Contrôle les arguments reçus et simule une classification générale puis une réponse citée."""
        assert cle_api == "cle-fictive"
        assert modele == "modele-fictif"

        donnees = json.loads(messages[1]["content"])
        appels.append(donnees)

        if len(appels) == 1:
            assert donnees == {"question": "calendrier"}
            return "GENERAL_INFORMATION"

        assert len(appels) == 2
        assert donnees["question"] == "calendrier"
        assert [
            document["id"]
            for document in donnees["documents"]
        ] == ["calendrier"]

        return "Le calendrier présente les rendez-vous [calendrier]."

    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        faux_appel,
    )

    resultat = assistant_groq.traiter_demande_groq(
        "calendrier",
        charger_corpus(CHEMIN_CORPUS),
        cle_api="cle-fictive",
        modele="modele-fictif",
    )

    assert len(appels) == 2
    assert resultat["statut"] == "references_controlees"
    assert [source["id"] for source in resultat["sources"]] == [
        "calendrier",
    ]


@pytest.mark.parametrize(
    "question, signalement, statut",
    [
        ("", True, "urgence_signalee"),
        (
            "C’est une urgence médicale pour moi.",
            False,
            "urgence_potentielle",
        ),
    ],
)
def test_branchement_urgence_sans_appel(
    monkeypatch,
    question,
    signalement,
    statut,
):
    """Vérifie que le parcours d’urgence répond sans appeler Groq."""
    def appel_interdit(*args, **kwargs):
        """Fait échouer le test si le fournisseur est appelé dans un cas d’urgence."""
        pytest.fail("Aucun appel distant ne doit être effectué.")

    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        appel_interdit,
    )

    resultat = assistant_groq.traiter_demande_groq(
        question,
        (),
        cle_api="",
        modele="modele-fictif",
        urgence_signalee=signalement,
    )

    assert resultat["statut"] == statut
    assert resultat["sources"] == ()

@pytest.mark.parametrize("appel_en_echec", [1, 2])
@pytest.mark.parametrize(
    "type_erreur, statut",
    [
        (assistant_groq.RequeteGroqRefusee, "requete_refusee"),
        (
            assistant_groq.GenerationGroqInterrompue,
            "generation_interrompue",
        ),
        (assistant_groq.ReponseGroqVide, "reponse_vide"),
    ],
)
def test_erreur_fournisseur_interrompt_la_chaine(
    monkeypatch,
    appel_en_echec,
    type_erreur,
    statut,
):
    """Vérifie que l’échec du fournisseur interrompt la chaîne avec le statut et l’étape attendus."""
    appels = []

    def faux_appel(messages, *, cle_api, modele):
        """Compte les appels et déclenche l’erreur au stade choisi par le cas de test."""
        appels.append(messages)

        if len(appels) == appel_en_echec:
            raise type_erreur("Détail technique fictif")

        return "GENERAL_INFORMATION"

    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        faux_appel,
    )

    resultat = assistant_groq.traiter_demande_groq(
        "calendrier",
        charger_corpus(CHEMIN_CORPUS),
        cle_api="cle-fictive",
        modele="modele-fictif",
    )

    assert len(appels) == appel_en_echec
    assert resultat["statut"] == statut
    assert resultat["sources"] == ()
    assert resultat["reponse"]
    assert "Détail technique fictif" not in resultat["reponse"]

    if statut == "generation_interrompue":
        assert resultat["etape"] == (
            "classification"
            if appel_en_echec == 1
            else "generation_documentaire"
        )
        assert resultat["motif_interruption"] == "autre"

@pytest.mark.parametrize("mode", ["laboratoire", "medical"])
def test_branchement_transmet_mode_generation(monkeypatch, mode):
    """Vérifie que le mode sélectionne les consignes et le format du second appel."""
    from nurtureai.assistant.classification_intentions import CONSIGNES_CLASSIFICATION
    from nurtureai.assistant.messages_assistant import (
        CONSIGNES_LABORATOIRE,
        CONSIGNES_MEDICALES,
    )

    appels = []

    def faux_appel(messages, *, cle_api, modele):
        """Simule la classification puis une réponse de laboratoire ou une sortie JSON selon le mode."""
        appels.append(messages)

        if len(appels) == 1:
            return "GENERAL_INFORMATION"

        assert len(appels) == 2
        if mode == "medical":
            return (
                '{"type": "reponse", '
                '"texte": "Réponse de test [calendrier]."}'
            )

        return "Réponse de test [calendrier]."

    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        faux_appel,
    )

    resultat = assistant_groq.traiter_demande_groq(
        "calendrier",
        charger_corpus(CHEMIN_CORPUS),
        cle_api="cle-fictive",
        modele="modele-fictif",
        mode=mode,
    )

    consignes_attendues = (
        CONSIGNES_MEDICALES
        if mode == "medical"
        else CONSIGNES_LABORATOIRE
    )

    assert len(appels) == 2
    assert appels[0][0]["content"] == CONSIGNES_CLASSIFICATION
    assert appels[1][0]["content"] == consignes_attendues
    assert resultat["statut"] == "references_controlees"