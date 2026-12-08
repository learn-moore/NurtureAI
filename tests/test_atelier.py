from copy import deepcopy
from pathlib import Path

import pytest
import json

from nurtureai.assistant.corpus_documentaire import charger_corpus
from nurtureai.assistant.recherche_documentaire import rechercher_corpus
from nurtureai.assistant.rapport_recherche import construire_rapport_recherche
from nurtureai.assistant.contexte_documentaire import construire_contexte
from nurtureai.assistant.citations_documentaires import trouver_citations_inconnues, retrouver_sources_citees
from nurtureai.assistant.messages_assistant import preparer_messages
from nurtureai.assistant.generation_simulee import generer_reponse_simulee
from nurtureai.assistant.intentions import Intention

from nurtureai.assistant import assistant_documentaire


CHEMIN = Path(__file__).resolve().parents[1] / "donnees" / "essais" / "corpus_fictif.json"


@pytest.fixture
def corpus():
    """Charge le corpus fictif utilisé par les tests de l’atelier documentaire."""
    return charger_corpus(CHEMIN)


@pytest.mark.parametrize(
    "question, theme, attendus",
    [
        ("profil", None, ["calendrier", "sauvegarde", "export"]),
        ("profil", "conception", ["export"]),
        ("profil", "nutrition", []),
        ("calendrier rendez-vous", None, ["calendrier"]),
        ("sauvegarde navigateur", None, ["sauvegarde"]),
        ("exporter", None, []),
        ("banane", None, []),
    ],
)
def test_atelier_classement(corpus, question, theme, attendus):
    """Vérifie les identifiants retournés par le classement lexical avec ou sans filtre thématique."""
    resultats = rechercher_corpus(question, corpus, theme=theme)
    assert [r["passage"]["id"] for r in resultats] == attendus


def test_atelier_mots_expliquent_score(corpus):
    """Vérifie que les mots communs affichés expliquent le score attribué au passage."""
    resultats = rechercher_corpus("calendrier calendrier rendez-vous", corpus)
    assert len(resultats) == 1
    assert resultats[0]["mots_communs"] == ("calendrier", "rendez", "vous")
    assert resultats[0]["score"] == len(resultats[0]["mots_communs"])


def test_atelier_recherche_ne_modifie_pas_corpus(corpus):
    """Vérifie que la recherche ne modifie ni les données ni l’ordre du corpus."""
    avant = deepcopy(corpus)
    rechercher_corpus("profil", corpus)
    assert corpus == avant


def test_atelier_rapport_sans_resultat():
    """Vérifie le texte du rapport lorsqu’aucun passage ne correspond."""
    texte = construire_rapport_recherche("banane", ())
    assert "Question : banane" in texte
    assert "Aucun passage correspondant." in texte
    assert "URL :" not in texte


def test_atelier_rapport_conserve_passages_et_sources(corpus):
    """Vérifie que le rapport conserve le contenu et l’URL des passages retrouvés."""
    resultats = rechercher_corpus("profil", corpus)
    texte = construire_rapport_recherche("profil", resultats)
    for numero, resultat in enumerate(resultats, start=1):
        passage = resultat["passage"]
        assert f"[{numero}] {passage['title']}" in texte
        assert passage["content"] in texte
        assert f"URL : {passage['url']}" in texte
    assert "https://example.org/brouillon" not in texte
    assert "https://example.org/recoupement" not in texte
    assert "https://example.org/droits" not in texte


def test_atelier_chargement_independant_du_dossier(corpus, tmp_path, monkeypatch):
    """Vérifie que le corpus peut être chargé après changement du répertoire courant."""
    monkeypatch.chdir(tmp_path)
    assert charger_corpus(CHEMIN) == corpus


def test_contexte_depuis_recherche_sur_corpus(corpus):
    """Vérifie que le contexte établi depuis la recherche conserve les documents et leurs sources."""
    resultats = rechercher_corpus("profil", corpus)

    contexte = construire_contexte(resultats)
    documents = json.loads(contexte)

    assert [document["id"] for document in documents] == [
        "calendrier",
        "sauvegarde",
        "export",
    ]
    assert [document["url"] for document in documents] == [
        resultat["passage"]["url"]
        for resultat in resultats
    ]


def test_contexte_limite_depuis_recherche_sur_corpus(corpus):
    """Vérifie que le budget réduit le contexte aux passages complets qui y tiennent."""
    resultats = rechercher_corpus("profil", corpus)

    contexte_premier_resultat = construire_contexte(resultats[:1])
    budget = len(contexte_premier_resultat)

    contexte = construire_contexte(
        resultats,
        max_caracteres=budget,
    )
    documents = json.loads(contexte)

    assert len(contexte) <= budget
    assert [document["id"] for document in documents] == [
        "calendrier",
    ]
    assert documents[0]["url"] == "https://example.org/calendrier"

def test_citations_limitees_aux_documents_transmis(corpus):
    """Vérifie qu’un passage retrouvé mais écarté du contexte ne constitue plus une référence reconnue."""
    resultats = rechercher_corpus("profil", corpus)

    assert [resultat["passage"]["id"] for resultat in resultats] == [
        "calendrier",
        "sauvegarde",
        "export",
    ]

    budget = len(construire_contexte(resultats[:1]))
    messages = preparer_messages(
        "profil",
        resultats,
        max_caracteres=budget,
    )

    donnees_transmises = json.loads(messages[1]["content"])
    documents_transmis = donnees_transmises["documents"]

    assert [document["id"] for document in documents_transmis] == [
        "calendrier",
    ]

    contexte_transmis = json.dumps(
        documents_transmis,
        ensure_ascii=False,
    )
    reponse = (
        "Les rendez-vous figurent dans le calendrier [calendrier]. "
        "Le profil est conservé dans le navigateur [sauvegarde]."
    )

    assert trouver_citations_inconnues(
        reponse,
        contexte_transmis,
    ) == ("sauvegarde",)

@pytest.mark.parametrize(
    "theme, identifiant_attendu",
    [
        ("suivi_grossesse", "calendrier"),
        ("conception", "export"),
    ],
)
def test_generation_simulee_utilise_document_transmis(
    corpus,
    theme,
    identifiant_attendu,
):
    """Vérifie que la réponse simulée reprend le contenu du document transmis et cite sa source."""
    resultats = rechercher_corpus("profil", corpus, theme=theme)
    messages = preparer_messages("profil", resultats)

    reponse = generer_reponse_simulee(messages)

    donnees = json.loads(messages[1]["content"])
    contexte_transmis = json.dumps(
        donnees["documents"],
        ensure_ascii=False,
    )
    sources = retrouver_sources_citees(reponse, contexte_transmis)

    assert "Démonstration sur un corpus fictif." in reponse
    assert resultats[0]["passage"]["content"] in reponse
    assert [source["id"] for source in sources] == [
        identifiant_attendu,
    ]
    assert sources[0]["url"] == (
        f"https://example.org/{identifiant_attendu}"
    )


def test_generation_simulee_refuse_messages_vides():
    """Rejette une génération simulée ne recevant aucun message."""
    with pytest.raises(ValueError, match="nécessite des messages"):
        generer_reponse_simulee(())

@pytest.mark.parametrize(
    "question, budget",
    [
        ("banane", 6000),
        ("profil", 2),
    ],
)
def test_assistant_ne_genere_pas_sans_contexte(
    corpus,
    monkeypatch,
    question,
    budget,
):
    """Vérifie que l’assistant ne génère rien quand les résultats ne fournissent aucun contexte exploitable."""
    resultats = rechercher_corpus(question, corpus)

    def generation_interdite(messages):
        """Fait échouer le test si une génération est tentée sans contexte."""
        pytest.fail("Le générateur ne devait pas être appelé.")

    monkeypatch.setattr(
        assistant_documentaire,
        "generer_reponse_simulee",
        generation_interdite,
    )

    resultat = assistant_documentaire.preparer_reponse_simulee(
        question,
        resultats,
        max_caracteres=budget,
    )

    assert resultat["statut"] == "sans_contexte"
    assert resultat["sources"] == ()
    assert "Aucun passage disponible" in resultat["reponse"]


def test_assistant_refuse_reference_inventee(corpus, monkeypatch):
    """Vérifie qu’une référence inventée entraîne le rejet de la réponse."""
    resultats = rechercher_corpus("profil", corpus)
    appels = []

    def generation_invalide(messages):
        """Simule une réponse qui cite un identifiant absent du contexte."""
        appels.append(messages)
        return "Une information fictive [invente]."

    monkeypatch.setattr(
        assistant_documentaire,
        "generer_reponse_simulee",
        generation_invalide,
    )

    with pytest.raises(ValueError, match="invente"):
        assistant_documentaire.preparer_reponse_simulee(
            "profil",
            resultats,
        )

    assert len(appels) == 1

@pytest.mark.parametrize("reponse", ["", "   ", None, 42])
def test_assistant_refuse_generation_inexploitable(
    corpus,
    monkeypatch,
    reponse,
):
    """Vérifie que les sorties non exploitables sont rejetées avant affichage."""
    resultats = rechercher_corpus("profil", corpus)

    def generation_inexploitable(messages):
        """Renvoie la sortie inexploitable paramétrée pour le cas."""
        return reponse

    monkeypatch.setattr(
        assistant_documentaire,
        "generer_reponse_simulee",
        generation_inexploitable,
    )

    with pytest.raises(ValueError, match="texte non vide"):
        assistant_documentaire.preparer_reponse_simulee(
            "profil",
            resultats,
        )

@pytest.mark.parametrize(
    "reponse",
    [
        "Les documents sont insuffisants pour répondre.",
        "Le calendrier présente les rendez-vous.",
    ],
)
def test_assistant_signale_absence_de_citation(
    corpus,
    monkeypatch,
    reponse,
):
    """Vérifie qu’une réponse sans citation produit le statut prévu."""
    resultats = rechercher_corpus("profil", corpus)

    def generation_sans_citation(messages):
        """Renvoie la réponse simulée sans ajouter de citation."""
        return reponse

    monkeypatch.setattr(
        assistant_documentaire,
        "generer_reponse_simulee",
        generation_sans_citation,
    )

    resultat = assistant_documentaire.preparer_reponse_simulee(
        "profil",
        resultats,
    )

    assert resultat["statut"] == "sans_citation"
    assert resultat["reponse"] == reponse
    assert resultat["sources"] == ()

def test_assistant_utilise_generateur_fourni(corpus):
    """Vérifie que la chaîne utilise le générateur injecté avec les messages préparés."""
    resultats = rechercher_corpus("profil", corpus)
    appels = []

    def autre_generateur(messages):
        """Capture les messages et retourne une réponse de remplacement citée."""
        appels.append(messages)
        return "Le profil est conservé dans le navigateur [sauvegarde]."

    resultat = assistant_documentaire.preparer_reponse(
        "profil",
        resultats,
        generer=autre_generateur,
    )

    assert len(appels) == 1

    messages_recus = appels[0]
    assert [message["role"] for message in messages_recus] == [
        "system",
        "user",
    ]

    donnees = json.loads(messages_recus[1]["content"])
    assert donnees["question"] == "profil"
    assert [document["id"] for document in donnees["documents"]] == [
        "calendrier",
        "sauvegarde",
        "export",
    ]

    assert resultat["statut"] == "references_controlees"
    assert resultat["reponse"] == (
        "Le profil est conservé dans le navigateur [sauvegarde]."
    )
    assert [source["id"] for source in resultat["sources"]] == [
        "sauvegarde",
    ]
    assert resultat["sources"][0]["url"] == (
        "https://example.org/sauvegarde"
    )

def test_assistant_transmet_indisponibilite_generateur(corpus):
    """Vérifie que l’appelant peut traiter l’indisponibilité du générateur."""
    resultats = rechercher_corpus("profil", corpus)
    appels = []

    def generateur_indisponible(messages):
        """Simule l’indisponibilité du générateur après réception des messages."""
        appels.append(messages)
        raise assistant_documentaire.GenerationIndisponible(
            "Indisponibilité simulée"
        )

    with pytest.raises(
        assistant_documentaire.GenerationIndisponible,
        match="Indisponibilité simulée",
    ):
        assistant_documentaire.preparer_reponse(
            "profil",
            resultats,
            generer=generateur_indisponible,
        )

    assert len(appels) == 1

@pytest.mark.parametrize(
    "question, budget, statut_attendu, source_attendue",
    [
        ("calendrier", 6000, "references_controlees", "calendrier"),
        ("sauvegarde", 6000, "references_controlees", "sauvegarde"),
        ("banane", 6000, "sans_contexte", None),
        ("calendrier", 2, "sans_contexte", None),
    ],
)
def test_traiter_demande_generale_sur_corpus(
    corpus,
    question,
    budget,
    statut_attendu,
    source_attendue,
):
    """Vérifie la chaîne de bout en bout pour une question générale avec ou sans contexte exploitable."""
    etapes = []

    def faux_classifieur(texte):
        """Enregistre la question classée et simule une intention d’information générale."""
        etapes.append(("classification", texte))
        return Intention.GENERAL_INFORMATION

    def generateur_fictif(messages):
        """Contrôle le document transmis puis délègue à la génération simulée."""
        etapes.append(("generation", None))

        donnees = json.loads(messages[1]["content"])
        assert donnees["question"] == question
        assert donnees["documents"][0]["id"] == source_attendue

        return generer_reponse_simulee(messages)

    resultat = assistant_documentaire.traiter_demande(
        question,
        corpus,
        classer=faux_classifieur,
        generer=generateur_fictif,
        max_caracteres=budget,
    )

    assert resultat["statut"] == statut_attendu

    if source_attendue is None:
        assert etapes == [("classification", question)]
        assert resultat["sources"] == ()
    else:
        assert etapes == [
            ("classification", question),
            ("generation", None),
        ]
        assert [source["id"] for source in resultat["sources"]] == [
            source_attendue,
        ]
        assert resultat["sources"][0]["url"] == (
            f"https://example.org/{source_attendue}"
        )

def test_traiter_demande_generation_indisponible(corpus):
    """Vérifie qu’une indisponibilité pendant la génération se traduit par un statut de repli."""
    etapes = []

    def faux_classifieur(question):
        """Enregistre la question et autorise la demande en la classant comme générale."""
        etapes.append("classification")
        return Intention.GENERAL_INFORMATION

    def generateur_indisponible(messages):
        """Enregistre la tentative de génération puis simule une indisponibilité."""
        etapes.append("generation")

        donnees = json.loads(messages[1]["content"])
        assert donnees["question"] == "calendrier"
        assert [
            document["id"]
            for document in donnees["documents"]
        ] == ["calendrier"]

        raise assistant_documentaire.GenerationIndisponible(
            "Détail technique fictif à ne pas afficher"
        )

    resultat = assistant_documentaire.traiter_demande(
        "calendrier",
        corpus,
        classer=faux_classifieur,
        generer=generateur_indisponible,
    )

    assert etapes == ["classification", "generation"]
    assert resultat == {
        "statut": "generation_indisponible",
        "reponse": (
            "La réponse documentaire est temporairement indisponible. Vous pouvez réessayer plus tard."
        ),
        "sources": (),
    }

@pytest.mark.parametrize(
    "reponse, motif",
    [
        ("", "format_invalide"),
        ("   ", "format_invalide"),
        (None, "format_invalide"),
        (
            "Texte à ne pas afficher [source_inventee].",
            "reference_inconnue",
        ),
    ],
)
def test_traiter_demande_rejette_reponse_invalide(corpus, reponse, motif):
    """Vérifie qu’une réponse invalide est masquée et accompagnée du motif de rejet attendu."""
    appels = []

    def faux_generateur(messages):
        """Capture l’appel puis retourne la réponse invalide fournie par le cas."""
        appels.append(messages)
        return reponse

    resultat = assistant_documentaire.traiter_demande(
        "calendrier",
        corpus,
        classer=lambda question: Intention.GENERAL_INFORMATION,
        generer=faux_generateur,
    )

    assert len(appels) == 1
    assert resultat == {
        "statut": "reponse_rejetee",
        "motif_rejet": motif,
        "reponse": (
            "La réponse produite n’a pas satisfait les contrôles de format ou de références. Elle n’est pas affichée."
        ),
        "sources": (),
    }

@pytest.mark.parametrize(
    "reponse_brute",
    [
        "Le calendrier présente les rendez-vous.",
        "Les documents sont insuffisants pour répondre.",
    ],
)
def test_traiter_demande_masque_reponse_sans_citation(
    corpus,
    reponse_brute,
):
    """Vérifie que le texte brut d’une réponse sans citation est remplacé par le message prévu."""
    appels = []

    def faux_generateur(messages):
        """Capture l’appel puis retourne le texte non cité du cas."""
        appels.append(messages)
        return reponse_brute

    resultat = assistant_documentaire.traiter_demande(
        "calendrier",
        corpus,
        classer=lambda question: Intention.GENERAL_INFORMATION,
        generer=faux_generateur,
    )

    assert len(appels) == 1
    assert resultat == {
        "statut": "sans_citation",
        "reponse": (
            "Aucune réponse accompagnée de références n’a pu être fournie. Le texte généré n’est pas affiché."
        ),
        "sources": (),
    }
    assert reponse_brute not in resultat["reponse"]

def test_sortie_documentaire_accepte_insuffisance():
    """Vérifie l’interprétation du marqueur JSON d’insuffisance documentaire."""
    from nurtureai.assistant.assistant_documentaire import lire_sortie_documentaire

    assert lire_sortie_documentaire(
        '{"type": "information_insuffisante"}'
    ) == {"type": "information_insuffisante"}


def test_sortie_documentaire_accepte_reponse():
    """Vérifie l’interprétation d’une réponse textuelle dans l’enveloppe JSON attendue."""
    from nurtureai.assistant.assistant_documentaire import lire_sortie_documentaire

    assert lire_sortie_documentaire(
        '{"type": "reponse", "texte": " Réponse [source]. "}'
    ) == {
        "type": "reponse",
        "texte": "Réponse [source].",
    }


def test_sortie_documentaire_refuse_formats_invalides():
    """Rejette les formes qui ne respectent pas le contrat de sortie documentaire."""
    import pytest

    from nurtureai.assistant.assistant_documentaire import (
        ReponseInvalide,
        lire_sortie_documentaire,
    )

    sorties_invalides = (
        None,
        "Texte libre",
        "[]",
        "{}",
        '{"type": "inconnu"}',
        '{"type": "reponse", "texte": ""}',
        '{"type": "reponse", "texte": 42}',
        '{"type": "information_insuffisante", "texte": "Un prix inventé"}',
    )

    for sortie in sorties_invalides:
        with pytest.raises(ReponseInvalide):
            lire_sortie_documentaire(sortie) # type: ignore

@pytest.mark.parametrize(
    "sortie, statut",
    [
        (
            '{"type": "information_insuffisante"}',
            "information_insuffisante",
        ),
        (
            '{"type": "information_insuffisante", "texte": "Prix inventé"}',
            "reponse_rejetee",
        ),
        (
            '{"type": "reponse", "texte": "Réponse sans référence."}',
            "sans_citation",
        ),
        (
            '{"type": "reponse", "texte": "Réponse [inconnue]."}',
            "reponse_rejetee",
        ),
    ],
)
def test_sortie_medicale_controlee(corpus, sortie, statut):
    """Vérifie les statuts du mode médical pour les sorties insuffisantes ou rejetées."""
    resultat = assistant_documentaire.traiter_demande(
        "calendrier",
        corpus,
        classer=lambda question: Intention.GENERAL_INFORMATION,
        generer=lambda messages: sortie,
        mode="medical",
    )

    assert resultat["statut"] == statut
    assert resultat["sources"] == ()
    assert "Prix inventé" not in resultat["reponse"]

    if statut == "information_insuffisante":
        assert resultat["reponse"] == (
            "Les documents disponibles ne permettent pas de répondre à cette question."
        )

@pytest.mark.parametrize(
    "sortie, motif",
    [
        (
            '{"type": "information_insuffisante", "texte": "Texte interdit"}',
            "format_invalide",
        ),
        (
            '{"type": "reponse", "texte": "Texte [inconnue]."}',
            "reference_inconnue",
        ),
    ],
)
def test_rejet_medical_precise_le_motif(corpus, sortie, motif):
    """Vérifie que le mode médical distingue le format invalide d’une référence inconnue."""
    resultat = assistant_documentaire.traiter_demande(
        "calendrier",
        corpus,
        classer=lambda question: Intention.GENERAL_INFORMATION,
        generer=lambda messages: sortie,
        mode="medical",
    )

    assert resultat["statut"] == "reponse_rejetee"
    assert resultat["motif_rejet"] == motif
    assert resultat["sources"] == ()
    assert "Texte interdit" not in resultat["reponse"]
    assert "inconnue" not in resultat["reponse"]