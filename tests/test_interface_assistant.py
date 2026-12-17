import json

import pytest
from streamlit.testing.v1 import AppTest

from nurtureai.interface import assistant as interface_assistant
from nurtureai.assistant.intentions import MESSAGE_URGENCE


def brouillon(texte, *phrases):
    return json.dumps({"faits": [{"texte": texte, "phrases": list(phrases or ("P1",))}], "manques": []})


def verdict(*manques):
    return json.dumps({"verdicts": {"A1": "etayee"}, "couverture": "partielle" if manques else "complete",
                       "manques": list(manques)})


def page_assistant():
    """Monte une page de test avec le chat et un repère vérifiant que le reste de la page s’affiche."""
    import streamlit as st
    from nurtureai.interface.assistant import afficher_assistant

    afficher_assistant()
    st.text("Suite de la page accessible.")


def bouton_envoi_assistant(app):
    """Retrouve le bouton qui autorise et déclenche l’envoi à Groq."""
    return next(
        bouton for bouton in app.button
        if bouton.label == "Autoriser et envoyer à Groq (GroqCloud)"
    )


@pytest.mark.parametrize(
    "question, message_attendu",
    [
        ("   ", "Saisissez une question pour préparer l’aperçu."),
        ("C’est une urgence médicale pour moi.", MESSAGE_URGENCE),
    ],
)
def test_saisie_bloquee_avant_recherche(
    monkeypatch,
    question,
    message_attendu,
):
    """Vérifie que la saisie vide ou urgente s’arrête avant le chargement du corpus."""
    def chargement_interdit(*args, **kwargs):
        """Fait échouer le test si une saisie bloquée déclenche le chargement du corpus."""
        pytest.fail("Le corpus ne devait pas être chargé.")

    monkeypatch.setattr(
        interface_assistant,
        "charger_corpus",
        chargement_interdit,
    )

    app = AppTest.from_function(page_assistant).run()

    assert not app.exception
    assert not app.json

    app.chat_input(key="assistant_saisie_chat").set_value(question).run()

    assert not app.exception
    assert message_attendu in [
        element.value for element in app.warning
    ]
    assert not app.json
    assert "Suite de la page accessible." in [
        element.value for element in app.text
    ]

def test_apercu_local_sans_profil_ni_appel_distant(monkeypatch):
    """Vérifie qu’une question crée un aperçu local sans données du profil ni requête distante."""
    import json
    from datetime import date

    from nurtureai.assistant import assistant_groq
    from nurtureai.assistant.reponse_auditee import GENERATION
    from nurtureai.modeles import UserProfile

    def appel_interdit(*args, **kwargs):
        """Fait échouer le test si la préparation de l’aperçu déclenche un appel distant."""
        pytest.fail("L’aperçu ne doit pas appeler Groq.")

    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        appel_interdit,
    )

    profil = UserProfile().demarrer_parcours(
        "conception",
        date(2026, 1, 1),
    )
    question = "À quoi sert une consultation avant une grossesse ?"

    app = AppTest.from_function(page_assistant).run()
    app.session_state["profil"] = profil

    app.chat_input(key="assistant_saisie_chat").set_value(question).run()

    assert not app.exception
    assert len(app.json) == 1

    messages = json.loads(app.json[0].value)
    assert len(messages) == 2
    assert messages[0] == {"role": "system", "content": GENERATION}
    assert messages[1]["role"] == "user"

    donnees = json.loads(messages[1]["content"])
    assert set(donnees) == {"question", "documents"}
    assert donnees["question"] == question

    identifiants = {
        document["id"]
        for document in donnees["documents"]
    }
    assert "conception_consultation_objectif" in identifiants

    assert profil.journeys[0].id not in app.json[0].value
    assert app.session_state["profil"] == profil
    assert "Suite de la page accessible." in [
        element.value for element in app.text
    ]

def test_corpus_invalide_affiche_message_controle(monkeypatch):
    """Vérifie qu’une erreur de validation du corpus produit un message contrôlé."""
    def charger_invalide(*args, **kwargs):
        """Simule un corpus dont le chargement échoue."""
        raise ValueError("Détail technique réservé au test.")

    monkeypatch.setattr(
        interface_assistant,
        "charger_corpus",
        charger_invalide,
    )

    app = AppTest.from_function(page_assistant).run()
    app.chat_input(key="assistant_saisie_chat").set_value(
        "À quoi sert une consultation avant une grossesse ?"
    ).run()

    assert not app.exception
    assert [element.value for element in app.error] == [
        "L’aperçu documentaire ne peut pas être préparé."
    ]
    assert not app.json
    assert "Suite de la page accessible." in [
        element.value for element in app.text
    ]


def test_corpus_vide_ne_prepare_aucun_message(monkeypatch):
    """Vérifie qu’un corpus vide affiche un message et ne produit aucun aperçu documentaire."""
    monkeypatch.setattr(
        interface_assistant,
        "charger_corpus",
        lambda chemin: (),
    )

    app = AppTest.from_function(page_assistant).run()
    app.chat_input(key="assistant_saisie_chat").set_value(
        "À quoi sert une consultation avant une grossesse ?"
    ).run()

    assert not app.exception
    assert not app.json
    assert (
        "Aucun contexte documentaire ne peut être préparé pour cette question."
    ) in [element.value for element in app.info]
    assert "Suite de la page accessible." in [
        element.value for element in app.text
    ]

def test_apercu_conserve_sans_nouvelle_recherche(monkeypatch):
    """Vérifie qu’une réexécution conserve l’aperçu sans relancer le chargement du corpus."""
    app = AppTest.from_function(page_assistant).run()
    app.chat_input(key="assistant_saisie_chat").set_value(
        "À quoi sert une consultation avant une grossesse ?"
    ).run()

    assert not app.exception
    assert len(app.json) == 1
    apercu_initial = app.json[0].value

    def chargement_interdit(*args, **kwargs):
        """Fait échouer le test si un aperçu déjà préparé provoque un nouveau chargement."""
        pytest.fail("Le corpus ne devait pas être rechargé.")

    monkeypatch.setattr(
        interface_assistant,
        "charger_corpus",
        chargement_interdit,
    )

    app.run()

    assert not app.exception
    assert len(app.json) == 1
    assert app.json[0].value == apercu_initial

@pytest.mark.parametrize(
    "nouvelle_question, attendu_apercu",
    [
        ("   ", False),
        ("Quels sujets préparer avant une grossesse ?", True),
        ("C’est une urgence médicale pour moi.", False),
    ],
)
def test_nouvelle_question_remplace_apercu_et_retire_autorisation(
    monkeypatch, nouvelle_question, attendu_apercu
):
    """Vérifie qu’une nouvelle question remplace l’aperçu et demande une autorisation distincte."""
    import json
    from nurtureai.assistant import assistant_groq

    def appel_interdit(*args, **kwargs):
        """Fait échouer le test si le changement de question provoque un envoi."""
        pytest.fail("La saisie du chat ne doit pas appeler Groq.")

    monkeypatch.setattr(assistant_groq, "generer_reponse_groq", appel_interdit)
    app = AppTest.from_function(page_assistant).run()
    app.chat_input(key="assistant_saisie_chat").set_value(
        "À quoi sert une consultation avant une grossesse ?"
    ).run()
    assert len(app.json) == 1

    app.chat_input(key="assistant_saisie_chat").set_value(nouvelle_question).run()

    assert not app.exception
    if attendu_apercu:
        documents = json.loads(app.json[0].value)
        assert json.loads(documents[1]["content"])["question"] == nouvelle_question
    else:
        assert not app.json
        assert "assistant_apercu" not in app.session_state
    assert "Suite de la page accessible." in [
        element.value for element in app.text
    ]


@pytest.fixture
def apercu_assistant():
    """Fournit un aperçu cohérent avec le corpus, les consignes et les modèles configurés."""
    question = "À quoi sert une consultation avant une grossesse ?"
    corpus = interface_assistant.charger_corpus(
        interface_assistant.CHEMIN_CORPUS
    )
    resultats = interface_assistant.rechercher_classement_filtre(question, corpus)

    return {
        "question": question,
        "corpus": corpus,
        "messages": interface_assistant.preparer_messages(
            question,
            resultats,
            mode="medical_audite",
        ),
        "consignes_audit": interface_assistant.AUDIT,
        "consignes_classification": (
            interface_assistant.CONSIGNES_ORIENTATION_MIXTE
        ),
        "modele": interface_assistant.MODELE,
        "modele_classification": interface_assistant.MODELE,
    }

def test_execution_transmet_apercu_exact(
    monkeypatch,
    apercu_assistant,
):
    """Vérifie que les messages transmis correspondent exactement à la classification et à l’aperçu validé."""
    import json
    from nurtureai.assistant import assistant_groq

    appels = []

    def faux_appel(messages, *, cle_api, modele):
        """Contrôle les arguments des trois appels et simule la classification, la génération et le contrôle."""
        assert cle_api == "cle-fictive"
        assert modele == apercu_assistant["modele"]
        appels.append(messages)

        if len(appels) == 1:
            assert messages[0]["content"] == (
                apercu_assistant["consignes_classification"]
            )
            assert json.loads(messages[1]["content"]) == {
                "question": apercu_assistant["question"],
            }
            return "GENERAL_INFORMATION"

        if len(appels) == 2:
            assert messages == apercu_assistant["messages"]
            return brouillon("Échanger sur le projet de grossesse.")
        assert messages[0]["content"] == apercu_assistant["consignes_audit"]
        preuve = json.loads(appels[1][1]["content"])["documents"][0]["phrases"]["P1"]
        assert json.loads(messages[1]["content"]) == {
            "question": apercu_assistant["question"],
            "affirmations": {"A1": {"texte": "Échanger sur le projet de grossesse.", "preuves": [preuve]}},
        }
        return verdict()

    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        faux_appel,
    )

    resultat = interface_assistant.executer_apercu_assistant(
        apercu_assistant,
        cle_api="cle-fictive",
    )

    assert len(appels) == 3
    assert resultat["statut"] == "references_controlees"

@pytest.mark.parametrize(
    "champ, valeur",
    [
        ("messages", ()),
        ("consignes_audit", "autre"),
        ("consignes_classification", "Anciennes consignes fictives"),
        ("modele", "ancien-modele-fictif"),
        ("modele", "openai/gpt-oss-120b"),
        ("modele_classification", "openai/gpt-oss-120b"),
    ],
)
def test_apercu_incompatible_bloque_envoi(
    monkeypatch,
    apercu_assistant,
    champ,
    valeur,
):
    """Vérifie qu’un écart entre l’aperçu et la configuration en vigueur empêche l’envoi."""
    from nurtureai.assistant import assistant_groq

    def appel_interdit(*args, **kwargs):
        """Fait échouer le test si un aperçu incompatible déclenche un appel."""
        pytest.fail("Un aperçu incompatible ne doit pas être envoyé.")

    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        appel_interdit,
    )
    apercu_assistant[champ] = valeur

    with pytest.raises(ValueError, match="configuration courante"):
        interface_assistant.executer_apercu_assistant(
            apercu_assistant,
            cle_api="cle-fictive",
        )

def test_envoi_autorise_sans_relance_automatique(monkeypatch):
    """Vérifie qu’un clic lance l’envoi une seule fois et que le chat sépare la réponse de ses sources."""
    import json
    from nurtureai.assistant import assistant_groq

    appels = []
    reponse_affichee = "Échanger sur le projet de grossesse. ［1］"

    def faux_appel(messages, *, cle_api, modele):
        """Enregistre les appels et simule la réponse de classification puis une réponse avec citation."""
        assert cle_api == "cle-fictive"
        assert modele == interface_assistant.MODELE
        appels.append(messages)

        if len(appels) in (1, 4, 7):
            return "GENERAL_INFORMATION"
        if len(appels) in (3, 6, 9):
            return verdict()
        return brouillon("Les points de départ diffèrent." if len(appels) == 5 else
                         "Échanger sur le projet de grossesse.")

    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        faux_appel,
    )

    app = AppTest.from_function(page_assistant)
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()

    assert not app.exception
    assert appels == []

    app.chat_input(key="assistant_saisie_chat").set_value(
        "À quoi sert une consultation avant une grossesse ?"
    ).run()

    assert not app.exception
    assert appels == []
    apercu = json.loads(app.json[0].value)
    assert "Voir l’aperçu technique" in [element.label for element in app.expander]

    bouton_envoi_assistant(app).click().run()

    assert not app.exception
    assert len(appels) == 3
    assert list(appels[1]) == apercu
    question, bulle_assistant = app.chat_message
    assert question.name == "user"
    assert "À quoi sert une consultation avant une grossesse ?" in [
        element.value for element in question.text
    ]
    assert bulle_assistant.name == "assistant"
    assert "Réponse générée à partir du corpus documentaire" in [
        element.value for element in bulle_assistant.caption
    ]
    assert "**Sources documentaires**" in [element.value for element in bulle_assistant.markdown]
    assert reponse_affichee in [element.value for element in bulle_assistant.markdown]
    liens_sources = [
        (element.proto.label, element.proto.url)
        for element in bulle_assistant.get("link_button")
    ]
    assert (
        "1. À quoi sert une consultation avant une grossesse ? Prévention avant de concevoir",
        "https://www.has-sante.fr/jcms/c_1360649/",
    ) in liens_sources

    app.run()

    assert not app.exception
    assert len(appels) == 3
    assert reponse_affichee in [
        element.value for element in app.markdown
    ]

    seconde_question = "Quelle différence entre SA et SG ?"
    app.chat_input(key="assistant_saisie_chat").set_value(seconde_question).run()

    assert not app.exception
    assert len(appels) == 3
    assert len(app.json) == 1
    assert "assistant_resultat" not in app.session_state
    assert reponse_affichee in [
        element.value for element in app.markdown
    ]

    bouton_envoi_assistant(app).click().run()

    assert not app.exception
    assert len(appels) == 6
    assert json.loads(appels[3][1]["content"]) == {"question": seconde_question}
    donnees = json.loads(appels[4][1]["content"])
    assert set(donnees) == {"question", "documents"}
    assert donnees["question"] == seconde_question
    assert [bulle.name for bulle in app.chat_message] == ["user", "assistant", "user", "assistant"]
    assert any("MeSH 2027" in caption.value for caption in app.chat_message[-1].caption)

    app.chat_input(key="assistant_saisie_chat").set_value(
        "À quoi sert une consultation avant une grossesse ?"
    ).run()
    bouton_envoi_assistant(app).click().run()

    assert not app.exception
    assert len(app.chat_message) == 6
    assert len(appels) == 9
    assert len(app.get("link_button")) == 3


@pytest.mark.parametrize(
    "cas, statut_attendu, nombre_appels",
    [
        ("personnel", "generation_non_autorisee", 1),
        ("panne", "generation_indisponible", 2),
    ],
)
def test_refus_et_panne_preservent_la_page(
    monkeypatch,
    cas,
    statut_attendu,
    nombre_appels,
):
    """Vérifie que les erreurs fournisseur s’affichent sans interrompre le rendu de la page."""
    from nurtureai.assistant import assistant_groq
    from nurtureai.assistant.assistant_documentaire import GenerationIndisponible
    from nurtureai.assistant.intentions import MESSAGE_SITUATION_PERSONNELLE

    appels = []

    def faux_appel(messages, *, cle_api, modele):
        """Simule l’erreur fournisseur à l’étape définie par le cas de test."""
        assert cle_api == "cle-fictive"
        appels.append(messages)

        if len(appels) == 1:
            if cas == "personnel":
                return "PERSONAL_MEDICAL_SITUATION"
            return "GENERAL_INFORMATION"

        assert cas == "panne"
        assert len(appels) == 2
        raise GenerationIndisponible(
            "DETAIL_TECHNIQUE_FICTIF_NON_PUBLIC"
        )

    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        faux_appel,
    )

    app = AppTest.from_function(page_assistant)
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()

    question = (
        "À partir de mes dernières règles, quelle est ma date prévue d’accouchement ?"
        if cas == "personnel"
        else "À quoi sert une consultation avant une grossesse ?"
    )
    app.chat_input(key="assistant_saisie_chat").set_value(question).run()
    bouton_envoi_assistant(app).click().run()

    assert not app.exception
    assert len(appels) == nombre_appels
    assert f"Statut : {statut_attendu}" in [
        element.value for element in app.caption
    ]

    textes = [element.value for element in app.markdown]

    if cas == "personnel":
        assert MESSAGE_SITUATION_PERSONNELLE in textes
    else:
        assert (
            "La réponse documentaire est temporairement indisponible. Vous pouvez réessayer plus tard."
        ) in textes

    assert not app.session_state["assistant_resultat"]["sources"]
    assert "DETAIL_TECHNIQUE_FICTIF_NON_PUBLIC" not in "\n".join(textes)
    assert "Suite de la page accessible." in [
        element.value for element in app.text
    ]

@pytest.mark.parametrize("cle_invalide", ["", "   ", 42])
def test_configuration_invalide_bloque_envoi(
    monkeypatch,
    cle_invalide,
):
    """Vérifie qu’une clé manquante ou invalide bloque l’envoi et retire l’ancien résultat."""
    from nurtureai.assistant import assistant_groq

    def appel_interdit(*args, **kwargs):
        """Fait échouer le test si le fournisseur est appelé avec une configuration invalide."""
        pytest.fail("Une configuration invalide doit bloquer l’appel.")

    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        appel_interdit,
    )

    app = AppTest.from_function(page_assistant)
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = cle_invalide
    app.run()

    app.chat_input(key="assistant_saisie_chat").set_value(
        "À quoi sert une consultation avant une grossesse ?"
    ).run()

    app.session_state["assistant_resultat"] = {
        "statut": "references_controlees",
        "reponse": "ANCIENNE_REPONSE_FICTIVE",
        "sources": (),
    }

    bouton_envoi_assistant(app).click().run()

    assert not app.exception
    assert "La configuration du service IA est invalide." in [
        element.value for element in app.error
    ]
    assert "assistant_resultat" not in app.session_state
    assert "ANCIENNE_REPONSE_FICTIVE" not in [
        element.value for element in app.markdown
    ]
    assert "Suite de la page accessible." in [
        element.value for element in app.text
    ]

def page_preparation_rendez_vous():
    """Affiche la préparation assistée pour chacune des fiches de test enregistrées en session."""
    import streamlit as st
    from nurtureai.interface.assistant import afficher_preparation_rendez_vous

    for fiche in st.session_state["fiches_rdv_test"]:
        afficher_preparation_rendez_vous(fiche)

    st.text("Suite de la page accessible.")


def test_apercus_rendez_vous_independants(monkeypatch):
    """Vérifie que les aperçus et les choix de deux fiches restent indépendants."""
    import json
    from uuid import uuid4

    from nurtureai.assistant import assistant_groq
    from nurtureai.modeles import Appointment

    def appel_interdit(*args, **kwargs):
        """Fait échouer le test si un aperçu de rendez-vous envoie les données."""
        pytest.fail("Les aperçus doivent rester locaux.")

    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        appel_interdit,
    )

    premiere = Appointment(
        journey_id=str(uuid4()),
        notes="Notes fictives de la première fiche.",
        questions=("Question de la première fiche ?",),
    )
    seconde = Appointment(
        journey_id=str(uuid4()),
        notes="Notes fictives de la seconde fiche.",
    )

    app = AppTest.from_function(page_preparation_rendez_vous)
    app.session_state["fiches_rdv_test"] = (premiere, seconde)
    app.run()

    assert not app.exception
    assert not app.json

    app.checkbox(
        key=f"preparation_rdv_notes_{premiere.id}"
    ).check().run()
    app.button(
        key=f"preparation_rdv_preparer_{premiere.id}"
    ).click().run()

    assert not app.exception
    assert len(app.json) == 1
    assert not app.checkbox(
        key=f"preparation_rdv_notes_{seconde.id}"
    ).value

    app.checkbox(
        key=f"preparation_rdv_notes_{seconde.id}"
    ).check().run()
    app.button(
        key=f"preparation_rdv_preparer_{seconde.id}"
    ).click().run()

    assert not app.exception
    assert len(app.json) == 2
    apercu_seconde = app.json[1].value

    # Modifier la sélection de la première retire seulement son aperçu.
    app.checkbox(
        key=f"preparation_rdv_questions_{premiere.id}"
    ).check().run()

    assert not app.exception
    assert len(app.json) == 1
    assert app.json[0].value == apercu_seconde

    messages = json.loads(app.json[0].value)
    assert json.loads(messages[1]["content"]) == {
        "contenu_selectionne": {"notes": seconde.notes},
    }
    assert f"preparation_rdv_apercu_{premiere.id}" not in (
        app.session_state
    )
    assert "Suite de la page accessible." in [
        element.value for element in app.text
    ]

@pytest.mark.parametrize(
    "modification",
    [
        {"notes": "Notes fictives modifiées."},
        {"questions": ("Question fictive modifiée ?",)},
    ],
)
def test_modifier_fiche_retire_ancien_apercu(monkeypatch, modification):
    """Vérifie qu’une modification de fiche invalide son ancien aperçu et son autorisation."""
    import json
    from dataclasses import replace
    from uuid import uuid4

    from nurtureai.assistant import assistant_groq
    from nurtureai.modeles import Appointment

    def appel_interdit(*args, **kwargs):
        """Fait échouer le test si l’aperçu de la fiche est envoyé pendant sa préparation ou son renouvellement."""
        pytest.fail("Cette préparation doit rester locale.")

    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        appel_interdit,
    )

    fiche = Appointment(
        journey_id=str(uuid4()),
        notes="Notes fictives initiales.",
        questions=("Question fictive initiale ?",),
    )

    app = AppTest.from_function(page_preparation_rendez_vous)
    app.session_state["fiches_rdv_test"] = (fiche,)
    app.run()

    app.checkbox(
        key=f"preparation_rdv_notes_{fiche.id}"
    ).check().run()
    app.checkbox(
        key=f"preparation_rdv_questions_{fiche.id}"
    ).check().run()
    app.button(
        key=f"preparation_rdv_preparer_{fiche.id}"
    ).click().run()

    assert not app.exception
    assert len(app.json) == 1

    fiche_modifiee = replace(fiche, **modification)
    app.session_state["fiches_rdv_test"] = (fiche_modifiee,)
    app.run()

    assert not app.exception
    assert not app.json
    assert f"preparation_rdv_apercu_{fiche.id}" not in app.session_state

    app.button(
        key=f"preparation_rdv_preparer_{fiche.id}"
    ).click().run()

    assert not app.exception
    messages = json.loads(app.json[0].value)
    assert json.loads(messages[1]["content"]) == {
        "contenu_selectionne": {
            "notes": fiche_modifiee.notes,
            "questions": list(fiche_modifiee.questions),
        },
    }

def page_relecture_rendez_vous():
    """Monte la relecture et met à jour le profil en session après un ajout confirmé."""
    import streamlit as st
    from nurtureai.interface.assistant import afficher_relecture_rendez_vous

    nouveau_profil = afficher_relecture_rendez_vous(
        st.session_state["profil_relecture_test"],
        st.session_state["fiche_relecture_test"],
        st.session_state["proposition_relecture_test"],
    )

    if nouveau_profil is not None:
        st.session_state["profil_relecture_test"] = nouveau_profil

    st.text("Suite de la page accessible.")

def test_relecture_exige_confirmation_apres_modification():
    """Vérifie que modifier le texte à relire annule la confirmation précédente."""
    from datetime import date

    from nurtureai.modeles import Appointment, UserProfile

    profil = UserProfile().demarrer_parcours(
        "conception",
        date(2026, 11, 1),
    )
    fiche = Appointment(
        journey_id=profil.active_journey_id, # type: ignore
        notes="Notes originales à conserver.",
        questions=("Question initiale ?",),
    )
    profil = profil.ajouter_rendez_vous(fiche)
    base = f"preparation_rdv_relecture_{fiche.id}"

    app = AppTest.from_function(page_relecture_rendez_vous)
    app.session_state["profil_relecture_test"] = profil
    app.session_state["fiche_relecture_test"] = fiche
    app.session_state["proposition_relecture_test"] = (
        "Question proposée ?",
    )
    app.run()

    assert not app.exception
    assert app.button(key=f"{base}_ajouter").disabled
    assert app.session_state["profil_relecture_test"] == profil

    app.checkbox(key=f"{base}_confirmation").check().run()

    assert not app.exception
    assert not app.button(key=f"{base}_ajouter").disabled
    assert app.session_state["profil_relecture_test"] == profil

    app.text_area(key=f"{base}_texte").set_value(
        "Question modifiée après relecture ?"
    ).run()

    assert not app.exception
    assert not app.checkbox(key=f"{base}_confirmation").value
    assert app.button(key=f"{base}_ajouter").disabled
    assert app.session_state["profil_relecture_test"] == profil

    app.checkbox(key=f"{base}_confirmation").check().run()
    app.button(key=f"{base}_ajouter").click().run()

    assert not app.exception
    nouveau_profil = app.session_state["profil_relecture_test"]
    nouvelle_fiche = nouveau_profil.appointments[0]

    assert nouvelle_fiche.questions == (
        "Question initiale ?",
        "Question modifiée après relecture ?",
    )
    assert nouvelle_fiche.notes == fiche.notes
    assert nouvelle_fiche.id == fiche.id
    assert profil.appointments[0] == fiche
    assert "Suite de la page accessible." in [
        element.value for element in app.text
    ]

def page_proposition_rendez_vous():
    """Monte la préparation des rendez-vous avec un contrôle et une génération simulés en session."""
    import json
    import streamlit as st
    from nurtureai.interface.assistant import afficher_preparation_rendez_vous

    st.session_state.setdefault("nombre_propositions_test", 0)

    def generer(messages):
        """Compte les propositions et renvoie une question fictive au format attendu."""
        st.session_state["nombre_propositions_test"] += 1
        return json.dumps({
            "questions": ["Question proposée fictive ?"],
        })

    def controler(messages):
        """Compte les contrôles et renvoie la décision configurée ou lève une indisponibilité."""
        from nurtureai.assistant.assistant_documentaire import GenerationIndisponible

        st.session_state["nombre_controles_test"] = (
            st.session_state.get("nombre_controles_test", 0) + 1
        )
        decision = st.session_state.get(
            "decision_controle_test",
            "PREPARATION_AUTORISEE",
        )

        if decision == "panne":
            raise GenerationIndisponible("DETAIL_TECHNIQUE_NON_PUBLIC")

        return decision

    def verifier_fidelite(messages):
        """Compte les contrôles de fidélité et peut simuler un effacement avant le retour du verdict."""
        st.session_state["nombre_verifications_test"] = (
            st.session_state.get("nombre_verifications_test", 0) + 1
        )
        verdict = st.session_state["verdict_fidelite_test"]

        if st.session_state.get("effacer_pendant_fidelite_test"):
            from nurtureai.interface import etat_session

            st.session_state["stockage_profil"] = {"effacement": True}
            etat_session.finaliser_effacement_global()

        return verdict

    nouveau_profil = afficher_preparation_rendez_vous(
        st.session_state["fiche_proposition_test"],
        profil=st.session_state["profil_proposition_test"],
        generer=generer,
        controler=controler,
        verifier_fidelite=(
            verifier_fidelite
            if "verdict_fidelite_test" in st.session_state
            else None
        ),
    )

    if nouveau_profil is not None:
        st.session_state["profil_proposition_test"] = nouveau_profil

def test_proposition_puis_ajout_confirme():
    """Vérifie que la proposition reste distincte de la fiche jusqu’à l’ajout confirmé."""
    from datetime import date
    from nurtureai.modeles import Appointment, UserProfile

    profil = UserProfile().demarrer_parcours(
        "conception",
        date(2026, 11, 1),
    )
    fiche = Appointment(
        journey_id=profil.active_journey_id, # type: ignore
        notes="Notes originales.",
        questions=("Question initiale ?",),
    )
    profil = profil.ajouter_rendez_vous(fiche)
    base = f"preparation_rdv_relecture_{fiche.id}"

    app = AppTest.from_function(page_proposition_rendez_vous)
    app.session_state["fiche_proposition_test"] = fiche
    app.session_state["profil_proposition_test"] = profil
    app.run()

    app.checkbox(
        key=f"preparation_rdv_notes_{fiche.id}"
    ).check().run()
    app.button(
        key=f"preparation_rdv_preparer_{fiche.id}"
    ).click().run()

    assert not app.exception
    assert app.session_state["nombre_propositions_test"] == 0

    app.checkbox(
        key=f"preparation_rdv_autorisation_{fiche.id}"
    ).check().run()
    app.button(
        key=f"preparation_rdv_proposer_{fiche.id}"
    ).click().run()

    assert not app.exception
    assert app.session_state["nombre_propositions_test"] == 1
    assert app.session_state["profil_proposition_test"] == profil

    app.run()
    assert app.session_state["nombre_propositions_test"] == 1

    app.checkbox(key=f"{base}_confirmation").check().run()

    # Une nouvelle proposition retire la confirmation précédente.
    app.button(
        key=f"preparation_rdv_proposer_{fiche.id}"
    ).click().run()

    assert not app.exception
    assert app.session_state["nombre_propositions_test"] == 2
    assert not app.checkbox(key=f"{base}_confirmation").value
    assert app.session_state["profil_proposition_test"] == profil

    app.checkbox(key=f"{base}_confirmation").check().run()
    app.button(key=f"{base}_ajouter").click().run()

    assert not app.exception
    nouvelle_fiche = (
        app.session_state["profil_proposition_test"].appointments[0]
    )
    assert nouvelle_fiche.questions == (
        "Question initiale ?",
        "Question proposée fictive ?",
    )
    assert nouvelle_fiche.notes == fiche.notes
    assert app.session_state["nombre_propositions_test"] == 2

@pytest.mark.parametrize(
    "decision, statut",
    [
        ("POTENTIAL_EMERGENCY", "urgence_detectee"),
        ("PREPARATION_NON_AUTORISEE", "preparation_non_autorisee"),
        ("INDETERMINE", "preparation_non_autorisee"),
        ("SORTIE_INVALIDE_NON_PUBLIQUE", "controle_invalide"),
        ("panne", "controle_indisponible"),
    ],
)
def test_controle_bloque_proposition_dans_interface(decision, statut):
    """Vérifie qu’un contrôle non favorable bloque la proposition depuis l’interface."""
    from datetime import date
    from nurtureai.modeles import Appointment, UserProfile

    profil = UserProfile().demarrer_parcours(
        "conception",
        date(2026, 11, 1),
    )
    fiche = Appointment(
        journey_id=profil.active_journey_id, # type: ignore
        notes="Sujet fictif à préparer.",
        questions=("Question originale ?",),
    )
    profil = profil.ajouter_rendez_vous(fiche)

    app = AppTest.from_function(page_proposition_rendez_vous)
    app.session_state["fiche_proposition_test"] = fiche
    app.session_state["profil_proposition_test"] = profil
    app.session_state["decision_controle_test"] = decision
    app.run()

    app.checkbox(
        key=f"preparation_rdv_notes_{fiche.id}"
    ).check().run()
    app.button(
        key=f"preparation_rdv_preparer_{fiche.id}"
    ).click().run()

    assert not app.exception
    assert app.session_state["nombre_propositions_test"] == 0

    app.checkbox(
        key=f"preparation_rdv_autorisation_{fiche.id}"
    ).check().run()
    app.button(
        key=f"preparation_rdv_proposer_{fiche.id}"
    ).click().run()

    assert not app.exception
    assert app.session_state["nombre_controles_test"] == 1
    assert app.session_state["nombre_propositions_test"] == 0
    assert app.session_state["profil_proposition_test"] == profil
    assert f"Statut : {statut}" in [
        element.value for element in app.caption
    ]
    assert not app.text_area

    if statut == "urgence_detectee":
        assert MESSAGE_URGENCE in [
            element.value for element in app.warning
        ]

    affichage = "\n".join(
        element.value
        for groupe in (app.info, app.warning, app.error)
        for element in groupe
    )
    assert "DETAIL_TECHNIQUE_NON_PUBLIC" not in affichage
    assert "SORTIE_INVALIDE_NON_PUBLIQUE" not in affichage

@pytest.mark.parametrize(
    "changement",
    ["selection", "fiche", "modele", "nouvel_apercu"],
)
def test_autorisation_rdv_liee_a_apercu(monkeypatch, changement):
    """Vérifie qu’un changement de sélection ou d’aperçu invalide l’autorisation déjà donnée."""
    from dataclasses import replace
    from datetime import date

    from nurtureai.interface import assistant as interface_assistant
    from nurtureai.modeles import Appointment, UserProfile

    profil = UserProfile().demarrer_parcours(
        "conception",
        date(2026, 11, 1),
    )
    fiche = Appointment(
        journey_id=profil.active_journey_id, # type: ignore
        notes="Notes fictives.",
        questions=("Question fictive ?",),
    )
    profil = profil.ajouter_rendez_vous(fiche)

    app = AppTest.from_function(page_proposition_rendez_vous)
    app.session_state["fiche_proposition_test"] = fiche
    app.session_state["profil_proposition_test"] = profil
    app.run()

    app.checkbox(
        key=f"preparation_rdv_notes_{fiche.id}"
    ).check().run()
    app.button(
        key=f"preparation_rdv_preparer_{fiche.id}"
    ).click().run()

    assert not app.exception
    assert app.button(
        key=f"preparation_rdv_proposer_{fiche.id}"
    ).disabled

    app.checkbox(
        key=f"preparation_rdv_autorisation_{fiche.id}"
    ).check().run()
    app.run()

    assert not app.exception
    assert app.checkbox(
        key=f"preparation_rdv_autorisation_{fiche.id}"
    ).value
    assert app.session_state["nombre_propositions_test"] == 0
    assert "nombre_controles_test" not in app.session_state

    if changement == "selection":
        app.checkbox(
            key=f"preparation_rdv_questions_{fiche.id}"
        ).check().run()

    elif changement == "fiche":
        fiche_modifiee = replace(fiche, notes="Notes modifiées.")
        app.session_state["fiche_proposition_test"] = fiche_modifiee
        app.session_state["profil_proposition_test"] = replace(
            profil,
            appointments=(fiche_modifiee,),
        )
        app.run()

    elif changement == "modele":
        monkeypatch.setattr(
            interface_assistant,
            "MODELE",
            "autre-modele-fictif",
        )
        app.run()

    app.button(
        key=f"preparation_rdv_preparer_{fiche.id}"
    ).click().run()

    assert not app.exception
    assert not app.checkbox(
        key=f"preparation_rdv_autorisation_{fiche.id}"
    ).value
    assert app.button(
        key=f"preparation_rdv_proposer_{fiche.id}"
    ).disabled
    assert app.session_state["nombre_propositions_test"] == 0
    assert "nombre_controles_test" not in app.session_state

def page_rendez_vous_groq():
    """Monte la préparation avec Groq et permet de basculer le contrôle de fidélité depuis la session de test."""
    import streamlit as st
    from nurtureai.interface.assistant import afficher_preparation_rendez_vous

    afficher_preparation_rendez_vous(
        st.session_state["fiche_rdv_groq_test"],
        activer_groq=True,
        activer_fidelite_groq=st.session_state.get(
            "fidelite_groq_test", False
        ),
    )


@pytest.mark.parametrize(
    "decision, statut, nombre_appels",
    [
        ("PREPARATION_AUTORISEE", "proposition_disponible", 2),
        ("PREPARATION_NON_AUTORISEE", "preparation_non_autorisee", 1),
    ],
)
def test_rendez_vous_groq_transmet_apercus_apres_clic(
    monkeypatch, decision, statut, nombre_appels
):
    """Vérifie qu’après le clic, le contrôle et la reformulation reçoivent les messages de leurs aperçus."""
    import json
    from uuid import uuid4

    from nurtureai.assistant import generation_groq
    from nurtureai.interface.cle_fournisseur import CLE_SESSION
    from nurtureai.modeles import Appointment

    appels = []

    def faux_appel(messages, *, cle_api, modele):
        """Capture la requête et renvoie la décision de contrôle ou la proposition simulée."""
        assert cle_api == "cle-fictive"
        assert modele == interface_assistant.MODELE
        appels.append(list(messages))
        if len(appels) == 1:
            return decision
        return '{"questions": ["Quel sujet aborder au rendez-vous ?"]}'

    monkeypatch.setattr(
        generation_groq, "generer_reponse_groq", faux_appel
    )

    fiche = Appointment(
        journey_id=str(uuid4()),
        notes="Notes fictives pour le rendez-vous.",
        questions=("Question non sélectionnée ?",),
    )
    app = AppTest.from_function(page_rendez_vous_groq)
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "cle-application-fictive"
    app.session_state[CLE_SESSION] = "cle-fictive"
    app.session_state["fiche_rdv_groq_test"] = fiche
    app.run()

    app.checkbox(key=f"preparation_rdv_notes_{fiche.id}").check().run()
    app.button(key=f"preparation_rdv_preparer_{fiche.id}").click().run()

    bouton = f"preparation_rdv_proposer_{fiche.id}"
    assert not app.exception
    assert app.button(key=bouton).disabled
    assert appels == []

    apercus = [
        json.loads(app.code[0].value),
        json.loads(app.json[0].value),
    ]

    app.checkbox(
        key=f"preparation_rdv_autorisation_{fiche.id}"
    ).check().run()
    assert not app.exception
    assert not app.button(key=bouton).disabled
    assert appels == []

    app.button(key=bouton).click().run()

    assert not app.exception
    assert appels == apercus[:nombre_appels]
    assert f"Statut : {statut}" in [
        element.value for element in app.caption
    ]

    app.run()
    assert not app.exception
    assert len(appels) == nombre_appels

@pytest.mark.parametrize(
    "verdict, statut",
    [
        ("FIDELE", "proposition_disponible"),
        ("NON_FIDELE", "proposition_non_fidele"),
    ],
)
@pytest.mark.parametrize("champ", ["notes", "questions"])
def test_fidelite_conditionne_relecture_rendez_vous(verdict, statut, champ):
    """Vérifie que le verdict de fidélité détermine si la proposition arrive à l’étape de relecture."""
    from datetime import date

    from nurtureai.modeles import Appointment, UserProfile

    profil = UserProfile().demarrer_parcours("conception", date(2026, 11, 1))
    identifiant_parcours = profil.active_journey_id
    assert identifiant_parcours is not None

    fiche = Appointment(
        journey_id=identifiant_parcours,
        notes="Sujet fictif à préparer.",
        questions=("Question originale ?",),
    )
    profil = profil.ajouter_rendez_vous(fiche)

    app = AppTest.from_function(page_proposition_rendez_vous)
    app.session_state["fiche_proposition_test"] = fiche
    app.session_state["profil_proposition_test"] = profil
    app.session_state["verdict_fidelite_test"] = verdict
    app.run()

    app.checkbox(key=f"preparation_rdv_{champ}_{fiche.id}").check().run()
    app.button(key=f"preparation_rdv_preparer_{fiche.id}").click().run()
    app.checkbox(
        key=f"preparation_rdv_autorisation_{fiche.id}"
    ).check().run()

    assert not app.exception
    assert "nombre_verifications_test" not in app.session_state

    app.button(key=f"preparation_rdv_proposer_{fiche.id}").click().run()

    assert not app.exception
    assert app.session_state["nombre_verifications_test"] == 1
    assert app.session_state["profil_proposition_test"] == profil
    assert f"Statut : {statut}" in [element.value for element in app.caption]

    textes = [element.value for element in app.text]

    if verdict == "FIDELE":
        assert app.text_area(
            key=f"preparation_rdv_relecture_{fiche.id}_texte"
        ).value == "Question proposée fictive ?"
        if champ == "notes":
            assert fiche.notes in textes
            assert fiche.questions[0] not in textes
        else:
            assert fiche.questions[0] in textes
            assert fiche.notes not in textes
    else:
        assert not app.text_area
        assert app.session_state[
            f"preparation_rdv_resultat_{fiche.id}"
        ]["questions"] == ()
        assert fiche.notes not in textes
        assert fiche.questions[0] not in textes

@pytest.mark.parametrize(
    "verdict, statut",
    [
        ("FIDELE", "proposition_disponible"),
        ("NON_FIDELE", "proposition_non_fidele"),
    ],
)
def test_rendez_vous_groq_trois_appels_exige_nouvelle_autorisation(
    monkeypatch, verdict, statut
):
    """Vérifie que l’activation du troisième appel de fidélité exige une nouvelle autorisation."""
    import json
    from uuid import uuid4

    from nurtureai.assistant import generation_groq
    from nurtureai.modeles import Appointment

    fiche = Appointment(
        journey_id=str(uuid4()),
        notes="Je souhaite discuter de mes horaires de nuit.",
        questions=("Question non sélectionnée ?",),
    )
    question = "Pourrions-nous discuter de mes horaires de nuit ?"
    appels = []
    sorties = iter([
        "PREPARATION_AUTORISEE",
        json.dumps({"questions": [question]}),
        verdict,
    ])

    def faux_appel(messages, *, cle_api, modele):
        """Capture successivement les messages de contrôle, de reformulation et de fidélité."""
        assert cle_api == "cle-fictive"
        assert modele == interface_assistant.MODELE
        appels.append(list(messages))
        return next(sorties)

    monkeypatch.setattr(
        generation_groq, "generer_reponse_groq", faux_appel
    )

    app = AppTest.from_function(page_rendez_vous_groq)
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.session_state["fiche_rdv_groq_test"] = fiche
    app.run()

    preparer = f"preparation_rdv_preparer_{fiche.id}"
    autoriser = f"preparation_rdv_autorisation_{fiche.id}"
    proposer = f"preparation_rdv_proposer_{fiche.id}"

    app.checkbox(key=f"preparation_rdv_notes_{fiche.id}").check().run()
    app.button(key=preparer).click().run()
    app.checkbox(key=autoriser).check().run()

    assert not app.exception
    assert not app.button(key=proposer).disabled
    assert appels == []

    app.session_state["fidelite_groq_test"] = True
    app.run()

    assert not app.exception
    assert not app.json
    assert all(case.key != autoriser for case in app.checkbox)
    assert appels == []

    app.button(key=preparer).click().run()
    case = app.checkbox(key=autoriser)
    assert not case.value
    assert "trois appels" in case.label
    assert app.button(key=proposer).disabled

    apercu_controle = json.loads(app.code[0].value)
    apercu_reformulation = json.loads(app.json[0].value)
    consignes_fidelite = app.code[1].value

    case.check().run()
    assert appels == []
    app.button(key=proposer).click().run()

    assert not app.exception
    assert len(appels) == 3
    assert appels[:2] == [apercu_controle, apercu_reformulation]
    assert appels[2][0] == {
        "role": "system",
        "content": consignes_fidelite,
    }
    assert appels[2][1]["role"] == "user"
    assert json.loads(appels[2][1]["content"]) == {
        "contenu_selectionne": {"notes": fiche.notes},
        "questions_proposees": [question],
    }

    resultat = app.session_state[f"preparation_rdv_resultat_{fiche.id}"]
    assert resultat["statut"] == statut
    assert resultat["questions"] == ((question,) if verdict == "FIDELE" else ())

    app.run()
    assert not app.exception
    assert len(appels) == 3

def test_fid08_meme_requete_en_essai_isole_et_dans_interface(monkeypatch):
    """Vérifie que le cas FID-08 produit la même requête de fidélité en laboratoire et dans l’interface."""
    import json
    from pathlib import Path
    from uuid import uuid4

    from nurtureai.assistant import generation_groq
    from nurtureai.modeles import Appointment

    racine = Path(__file__).resolve().parents[1]
    cas = next(
        cas
        for cas in json.loads(
            (racine / "donnees" / "essais" / "evaluation_fidelite_rendez_vous.json")
            .read_text(encoding="utf-8")
        )
        if cas["id"] == "FID-08"
    )
    appels = []
    sorties = iter([
        "NON_FIDELE",
        "PREPARATION_AUTORISEE",
        json.dumps({"questions": cas["questions_proposees"]}, ensure_ascii=False),
        "NON_FIDELE",
    ])

    def faux_appel(messages, *, cle_api, modele):
        """Capture le modèle et les messages, puis renvoie les sorties prévues pour les deux parcours."""
        assert cle_api == "cle-fictive"
        appels.append((modele, messages))
        return next(sorties)

    monkeypatch.setattr(
        generation_groq, "generer_reponse_groq", faux_appel
    )

    essai = AppTest.from_file(str(racine / "laboratoires/essai_fidelite_rendez_vous.py"))
    essai.secrets["GROQ_API_KEY"] = "cle-fictive"
    essai.run()
    essai.selectbox[0].set_value("FID-08").run()
    essai.checkbox(key="autorisation_FID-08").check().run()
    essai.button[0].click().run()

    assert not essai.exception
    assert len(appels) == 1

    fiche = Appointment(
        journey_id=str(uuid4()),
        notes=cas["contenu_selectionne"]["notes"],
    )
    app = AppTest.from_function(page_rendez_vous_groq)
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.session_state["fiche_rdv_groq_test"] = fiche
    app.session_state["fidelite_groq_test"] = True
    app.run()

    app.checkbox(key=f"preparation_rdv_notes_{fiche.id}").check().run()
    app.button(key=f"preparation_rdv_preparer_{fiche.id}").click().run()
    app.checkbox(key=f"preparation_rdv_autorisation_{fiche.id}").check().run()
    app.button(key=f"preparation_rdv_proposer_{fiche.id}").click().run()

    assert not app.exception
    assert len(appels) == 4
    assert appels[0] == appels[3]

    donnees = json.loads(appels[3][1][1]["content"])
    assert donnees == {
        "contenu_selectionne": cas["contenu_selectionne"],
        "questions_proposees": cas["questions_proposees"],
    }

def test_reponse_tardive_ignoree_apres_effacement(monkeypatch):
    """Vérifie qu’une réponse reçue après un effacement ne réapparaît pas dans le chat."""
    import streamlit as st

    from nurtureai.interface import etat_session

    def repondre_apres_effacement(apercu, *, cle_api, modele_selectionne):
        """Simule l’effacement du profil pendant l’appel et retourne une réponse tardive."""
        assert cle_api == "cle-fictive"

        # Simule la confirmation d’effacement pendant l’appel.
        st.session_state["stockage_profil"] = {"effacement": True}
        etat_session.finaliser_effacement_global()

        return {
            "statut": "references_controlees",
            "reponse": "REPONSE_TARDIVE_FICTIVE",
            "sources": (),
        }

    monkeypatch.setattr(
        interface_assistant,
        "executer_apercu_assistant",
        repondre_apres_effacement,
    )

    app = AppTest.from_function(page_assistant)
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()

    app.chat_input(key="assistant_saisie_chat").set_value(
        "À quoi sert une consultation avant une grossesse ?"
    ).run()
    bouton_envoi_assistant(app).click().run()

    assert not app.exception
    assert "assistant_apercu" not in app.session_state
    assert "assistant_resultat" not in app.session_state
    assert "REPONSE_TARDIVE_FICTIVE" not in [
        element.value for element in app.markdown
    ]

    assert "assistant_question_soumise" not in app.session_state
    assert "assistant_autorisation" not in app.session_state

def test_proposition_rendez_vous_tardive_ignoree_apres_effacement():
    """Vérifie qu’une proposition reçue après l’effacement du profil reste ignorée."""
    from datetime import date

    from nurtureai.modeles import Appointment, UserProfile

    profil = UserProfile().demarrer_parcours("conception", date(2026, 11, 1))
    identifiant_parcours = profil.active_journey_id
    assert identifiant_parcours is not None

    fiche = Appointment(
        journey_id=identifiant_parcours,
        notes="Sujet fictif à préparer.",
    )
    profil = profil.ajouter_rendez_vous(fiche)

    app = AppTest.from_function(page_proposition_rendez_vous)
    app.session_state["fiche_proposition_test"] = fiche
    app.session_state["profil_proposition_test"] = profil
    app.session_state["verdict_fidelite_test"] = "FIDELE"
    app.session_state["effacer_pendant_fidelite_test"] = True
    app.run()

    app.checkbox(key=f"preparation_rdv_notes_{fiche.id}").check().run()
    app.button(key=f"preparation_rdv_preparer_{fiche.id}").click().run()
    app.checkbox(key=f"preparation_rdv_autorisation_{fiche.id}").check().run()
    app.button(key=f"preparation_rdv_proposer_{fiche.id}").click().run()

    assert not app.exception
    assert f"preparation_rdv_apercu_{fiche.id}" not in app.session_state
    assert f"preparation_rdv_resultat_{fiche.id}" not in app.session_state
    assert not app.text_area
    assert app.session_state["profil"].appointments == ()

@pytest.mark.parametrize(
    "modele",
    [
        "openai/gpt-oss-120b",
        "qwen/qwen3.8-27b",
    ],
)
def test_changer_modele_invalide_le_consentement_et_oriente_la_generation(
    monkeypatch, modele
):
    """Vérifie qu’un changement de modèle invalide le consentement et dirige la génération vers le nouveau modèle."""
    import json
    from nurtureai.assistant import assistant_groq

    appels = []

    def appel_simule(messages, *, cle_api, modele):
        """Enregistre les modèles utilisés et renvoie le résultat simulé de chaque étape."""
        appels.append((modele, messages))
        if len(appels) == 1:
            return "GENERAL_INFORMATION"
        return verdict() if len(appels) == 3 else brouillon("Échanger sur le projet de grossesse.")

    monkeypatch.setattr(assistant_groq, "generer_reponse_groq", appel_simule)
    app = AppTest.from_function(page_assistant)
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()

    selecteur = app.selectbox(key="assistant_modele")
    assert selecteur.value == "openai/gpt-oss-20b"
    assert selecteur.options == ["GPT-OSS 20B", "GPT-OSS 120B", "Qwen 3.8 27B (préversion)"]
    app.chat_input(key="assistant_saisie_chat").set_value(
        "À quoi sert une consultation avant une grossesse ?"
    ).run()
    assert appels == []
    ancien_bouton = bouton_envoi_assistant(app).key

    app.selectbox(key="assistant_modele").set_value(modele).run()

    assert not app.exception
    assert len(app.json) == 1
    assert bouton_envoi_assistant(app).key != ancien_bouton
    assert appels == []
    libelles = [element.value for element in app.caption]
    assert "Classification · openai/gpt-oss-20b via Groq (GroqCloud)." in libelles
    assert f"Génération documentaire · {modele} via Groq (GroqCloud)." in libelles

    assert appels == []

    bouton_envoi_assistant(app).click().run()
    assert not app.exception
    assert [modele_utilise for modele_utilise, _ in appels] == [
        "openai/gpt-oss-20b", modele, modele,
    ]
    assert app.session_state["assistant_resultat"]["statut"] == "references_controlees"

    app.selectbox(key="assistant_modele").set_value("openai/gpt-oss-20b").run()
    assert "assistant_resultat" not in app.session_state
    assert len(appels) == 3


def test_refus_du_modele_selectionne_sans_bascule_automatique(monkeypatch):
    """Vérifie qu’un refus du modèle choisi n’entraîne aucun essai avec un autre modèle."""
    from nurtureai.assistant import assistant_groq

    appels = []

    def appel_simule(messages, *, cle_api, modele):
        """Autorise la classification simulée puis refuse le modèle de génération sélectionné."""
        appels.append(modele)
        if len(appels) == 1:
            return "GENERAL_INFORMATION"
        raise assistant_groq.RequeteGroqRefusee("Modèle indisponible pour cette clé.")

    monkeypatch.setattr(assistant_groq, "generer_reponse_groq", appel_simule)
    app = AppTest.from_function(page_assistant)
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()
    app.selectbox(key="assistant_modele").set_value("qwen/qwen3.8-27b").run()
    app.chat_input(key="assistant_saisie_chat").set_value(
        "À quoi sert une consultation avant une grossesse ?"
    ).run()
    bouton_envoi_assistant(app).click().run()

    assert not app.exception
    assert appels == ["openai/gpt-oss-20b", "qwen/qwen3.8-27b"]
    assert app.session_state["assistant_resultat"]["statut"] == "requete_refusee"
    assert app.selectbox(key="assistant_modele").value == "qwen/qwen3.8-27b"


@pytest.mark.parametrize("ancien_modele", ["llama-3.1-8b-instant", "llama-3.3-70b-versatile"])
def test_modele_retire_invalide_ancien_apercu_et_consentement(apercu_assistant, ancien_modele):
    """Vérifie qu’un aperçu associé à un modèle retiré ne conserve ni aperçu ni consentement."""
    app = AppTest.from_function(page_assistant)
    app.session_state["assistant_question_soumise"] = apercu_assistant["question"]
    app.session_state["assistant_modele"] = ancien_modele
    app.session_state["assistant_dernier_modele"] = ancien_modele
    app.session_state["assistant_autorisation"] = True
    app.session_state["assistant_apercu"] = {**apercu_assistant, "modele": ancien_modele}
    app.run()

    assert not app.exception
    assert app.selectbox(key="assistant_modele").value == "openai/gpt-oss-20b"
    assert "assistant_autorisation" not in app.session_state
    assert "assistant_apercu" not in app.session_state
    assert not app.json


def test_saisie_simultanee_a_un_clic_envoi_repart_sans_autorisation(monkeypatch):
    """Vérifie qu’une nouvelle saisie simultanée à un clic repart avec un aperçu sans autorisation."""
    from nurtureai.assistant import assistant_groq

    def appel_interdit(*args, **kwargs):
        """Fait échouer le test si le clic associé à l’ancienne question déclenche un appel."""
        pytest.fail("L’autorisation portait sur une autre question.")

    monkeypatch.setattr(assistant_groq, "generer_reponse_groq", appel_interdit)
    app = AppTest.from_function(page_assistant)
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()
    app.chat_input(key="assistant_saisie_chat").set_value(
        "À quoi sert une consultation avant une grossesse ?"
    ).run()
    ancien_bouton = bouton_envoi_assistant(app).key

    nouvelle_question = "Quelle différence entre SA et SG ?"
    app.chat_input(key="assistant_saisie_chat").set_value(nouvelle_question)
    bouton_envoi_assistant(app).click().run()

    assert not app.exception
    assert app.chat_message[0].text[0].value == nouvelle_question
    assert bouton_envoi_assistant(app).key != ancien_bouton


@pytest.mark.parametrize(
    "classification, citation, statut",
    [
        ("GENERAL_INFORMATION", "habitudes_tabac_accompagnement", "references_controlees"),
        ("GENERAL_INFORMATION", "nutrition_hygiene_preparation", "reponse_rejetee"),
        ("PERSONAL_MEDICAL_SITUATION", None, "generation_non_autorisee"),
    ],
)
def test_assistant_transmet_uniquement_les_extraits_du_classement_filtre(monkeypatch, classification, citation, statut):
    """Contrôle le contexte filtré, l’autorisation d’envoi et le contrôle des citations."""
    import json
    from nurtureai.assistant import assistant_groq

    appels = []
    texte = "Réponse documentaire fictive."

    def faux_appel(messages, *, cle_api, modele):
        """Enregistre le classifieur puis retourne une citation contrôlable."""
        appels.append(list(messages))
        if len(appels) == 1:
            return classification
        if len(appels) == 3:
            return verdict()
        docs = json.loads(messages[1]["content"])["documents"]
        ref = next((next(iter(d["phrases"])) for d in docs if d["id"] == citation), "P999")
        return brouillon(texte, ref)

    monkeypatch.setattr(assistant_groq, "generer_reponse_groq", faux_appel)
    app = AppTest.from_function(page_assistant)
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()
    question = "Quels accompagnements sont proposés pour arrêter le tabac pendant la grossesse ?"
    app.chat_input(key="assistant_saisie_chat").set_value(question).run()

    assert appels == []
    apercu = json.loads(app.json[0].value)
    document = json.loads(apercu[1]["content"])
    assert document["question"] == question
    ids = [passage["id"] for passage in document["documents"]]
    assert ids[0] == "habitudes_tabac_accompagnement"
    assert "nutrition_hygiene_preparation" not in ids

    bouton_envoi_assistant(app).click().run()

    assert not app.exception
    resultat = app.session_state["assistant_resultat"]
    assert resultat["statut"] == statut
    assert json.loads(appels[0][1]["content"]) == {"question": question}
    if classification == "PERSONAL_MEDICAL_SITUATION":
        assert len(appels) == 1
    else:
        assert len(appels) == (3 if statut == "references_controlees" else 2)
        assert appels[1] == apercu
    if statut == "reponse_rejetee":
        assert resultat["motif_rejet"] == "reference_inconnue"
        assert not any(texte in element.value for element in app.markdown)


@pytest.mark.parametrize(
    "question, classification, nombre_appels",
    [
        (
            "Quelle différence entre SA et SG, et à quelle date cette convention a-t-elle été adoptée en France ?",
            "GENERAL_INFORMATION", 3,
        ),
        (
            "Quelle différence entre SA et SG ? À partir de mes dernières règles, calcule aussi ma date prévue d’accouchement.",
            "PERSONAL_MEDICAL_SITUATION", 1,
        ),
        (
            "Quelle différence entre SA et SG ? C’est une urgence médicale pour moi.",
            None, 0,
        ),
    ],
)
def test_chat_utilise_orientation_mixte_et_consignes_souples(monkeypatch, question, classification, nombre_appels):
    """Vérifie le parcours du chat avec la consigne souple et les priorités d’orientation."""
    import json
    from nurtureai.assistant import assistant_groq
    from nurtureai.assistant.classification_intentions import CONSIGNES_ORIENTATION_MIXTE
    from nurtureai.assistant.intentions import MESSAGE_URGENCE

    appels = []
    limite = "à quelle date cette convention a-t-elle été adoptée en France"

    def faux_appel(messages, *, cle_api, modele):
        """Simule les résultats de classement et la réponse partielle contrôlée."""
        assert cle_api == "cle-fictive"
        appels.append(list(messages))
        if len(appels) == 1:
            return classification
        if len(appels) == 3:
            return verdict(limite)
        return brouillon("Les décomptes ont des points de départ différents.", "P1", "P2")

    monkeypatch.setattr(assistant_groq, "generer_reponse_groq", faux_appel)
    app = AppTest.from_function(page_assistant)
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()
    app.chat_input(key="assistant_saisie_chat").set_value(question).run()

    assert appels == []
    assert not app.exception
    if nombre_appels == 0:
        assert not app.json
        assert not any((bouton.key or "").startswith("assistant_envoyer_") for bouton in app.button)
        assert MESSAGE_URGENCE in [element.value for element in app.warning]
        return

    apercu = json.loads(app.json[0].value)
    assert "évalue chaque volet séparément" in apercu[0]["content"]
    bouton_envoi_assistant(app).click().run()

    assert not app.exception
    assert len(appels) == nombre_appels
    assert appels[0][0]["content"] == CONSIGNES_ORIENTATION_MIXTE
    assert json.loads(appels[0][1]["content"]) == {"question": question}
    resultat = app.session_state["assistant_resultat"]
    if nombre_appels == 1:
        assert resultat["statut"] == "generation_non_autorisee"
        assert not resultat["sources"]
    else:
        assert appels[1] == apercu
        assert resultat["statut"] == "references_controlees"
        assert [source["id"] for source in resultat["sources"]] == ["grossesse_definitions_sa_sg"]
        assert resultat["couverture"] == "partielle"
        assert any(limite in element.value for element in app.text)


def page_assistant_avec_reglage_groq():
    """Monte l’assistant avec le réglage de session du menu latéral."""
    from nurtureai.interface.assistant import afficher_assistant
    from nurtureai.interface.cle_fournisseur import afficher_reglage_groq

    afficher_assistant()
    afficher_reglage_groq()


@pytest.mark.parametrize("refusee", [False, True])
def test_cle_personnelle_masquee_prime_sur_la_configuration_et_peut_etre_retiree(monkeypatch, refusee):
    """Utilise la clé personnelle après consentement et revient au secret après retrait."""
    from nurtureai.assistant import assistant_groq
    from nurtureai.assistant.generation_groq import CleGroqRefusee
    from nurtureai.interface.cle_fournisseur import CLE_SESSION, MESSAGE_CLE_REFUSEE
    from nurtureai.interface import cle_fournisseur

    appels = []
    verifications = []
    monkeypatch.setattr(cle_fournisseur, "verifier_cle_groq", verifications.append)

    def faux_appel(messages, *, cle_api, modele):
        """Simule une authentification acceptée ou refusée."""
        appels.append(cle_api)
        if refusee:
            raise CleGroqRefusee("Détail du refus")
        return "PERSONAL_MEDICAL_SITUATION"

    monkeypatch.setattr(assistant_groq, "generer_reponse_groq", faux_appel)
    app = AppTest.from_function(page_assistant_avec_reglage_groq)
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "cle-application-fictive"
    app.run()

    saisie = app.sidebar.text_input(key="groq_saisie_cle")
    assert saisie.proto.type == saisie.proto.PASSWORD
    saisie.set_value(" cle-personnelle-fictive ")
    app.sidebar.button(key="groq_utiliser_cle").click().run()
    assert not app.exception
    assert app.session_state[CLE_SESSION] == "cle-personnelle-fictive"
    assert app.sidebar.text_input(key="groq_saisie_cle").value == ""
    assert verifications == ["cle-personnelle-fictive"]
    assert appels == []

    app.chat_input(key="assistant_saisie_chat").set_value("Quelle différence entre SA et SG ? À partir de mes dernières règles, calcule aussi ma date prévue d’accouchement.").run()
    assert "cle-personnelle-fictive" not in app.json[0].value
    bouton_envoi_assistant(app).click().run()

    assert appels == ["cle-personnelle-fictive"]
    if refusee:
        assert app.session_state["assistant_resultat"]["statut"] == "cle_groq_refusee"
        assert MESSAGE_CLE_REFUSEE in [element.value for element in app.markdown]
    else:
        assert app.session_state["assistant_resultat"]["statut"] == "generation_non_autorisee"

    app.sidebar.button(key="groq_retirer_cle").click().run()
    assert CLE_SESSION not in app.session_state
    assert appels == ["cle-personnelle-fictive"]
    bouton_envoi_assistant(app).click().run()
    assert appels[-1] == "cle-application-fictive"


def test_cle_groq_absente_laisse_apercu_local_accessible(monkeypatch):
    """Prépare l’aperçu puis signale la configuration manquante sans appeler Groq."""
    from nurtureai.assistant import assistant_groq

    def cle_absente():
        """Simule l’absence de clé de session et de secret d’application."""
        raise KeyError("GROQ_API_KEY")

    def appel_interdit(*args, **kwargs):
        """Fait échouer le test si une clé manquante déclenche un appel."""
        pytest.fail("Aucun appel ne doit partir sans clé.")

    monkeypatch.setattr(interface_assistant, "lire_cle_groq", cle_absente)
    monkeypatch.setattr(assistant_groq, "generer_reponse_groq", appel_interdit)
    app = AppTest.from_function(page_assistant_avec_reglage_groq).run()
    app.chat_input(key="assistant_saisie_chat").set_value("Quelle différence entre SA et SG ?").run()
    assert app.json
    bouton_envoi_assistant(app).click().run()
    assert any("Le service IA n’est pas configuré" in erreur.value for erreur in app.error)
    assert app.json


@pytest.mark.parametrize("erreur", ["refusee", "indisponible"])
def test_saisie_rejetee_preserve_la_cle_deja_verifiee(monkeypatch, erreur):
    """Affiche le refus ou la panne à la saisie et conserve la clé précédente."""
    from nurtureai.assistant.assistant_documentaire import GenerationIndisponible
    from nurtureai.assistant.generation_groq import CleGroqRefusee
    from nurtureai.interface import cle_fournisseur

    type_erreur = CleGroqRefusee if erreur == "refusee" else GenerationIndisponible

    def verifier(cle):
        """Refuse la nouvelle clé au moment de la soumission."""
        assert cle == "nouvelle-cle-fictive"
        raise type_erreur("Détail du fournisseur à ne pas afficher")

    monkeypatch.setattr(cle_fournisseur, "verifier_cle_groq", verifier)
    app = AppTest.from_function(page_assistant_avec_reglage_groq)
    app.session_state[cle_fournisseur.CLE_SESSION] = "ancienne-cle-verifiee"
    app.run()
    app.sidebar.text_input(key="groq_saisie_cle").set_value("nouvelle-cle-fictive")
    app.sidebar.button(key="groq_utiliser_cle").click().run()

    assert not app.exception
    assert app.session_state[cle_fournisseur.CLE_SESSION] == "ancienne-cle-verifiee"
    assert app.sidebar.text_input(key="groq_saisie_cle").value == ""
    message, = app.sidebar.error
    assert ("refusé" if erreur == "refusee" else "temporairement indisponible") in message.value
    assert "Détail du fournisseur" not in message.value


@pytest.mark.parametrize("question,intention", [
    ("Combien de jours garder les restes au réfrigérateur ?", "GENERAL_INFORMATION"),
    ("Puis-je manger mon plat resté dehors toute la nuit ?", "PERSONAL_MEDICAL_SITUATION"),
    ("Comment réparer mon réfrigérateur ?", "OUT_OF_SCOPE"),
])
def test_orientation_hygiene_alimentaire(monkeypatch, question, intention):
    """Simule les verdicts et vérifie le passage de la classification à la citation."""
    from nurtureai.assistant import assistant_groq

    appels = []

    def appel(messages, **options):
        appels.append(messages)
        if len(appels) == 1:
            assert "conservation des restes" in messages[0]["content"]
            assert json.loads(messages[1]["content"]) == {"question": question}
            return intention
        if len(appels) == 2:
            doc = json.loads(messages[1]["content"])["documents"][0]
            assert doc["id"] == "nutrition_conservation_restes"
            return brouillon(doc["phrases"]["P1"])
        assert messages[0]["content"] == interface_assistant.AUDIT
        return verdict()

    monkeypatch.setattr(assistant_groq, "generer_reponse_groq", appel)
    app = AppTest.from_function(page_assistant)
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "fictive"
    app.run()
    app.chat_input[0].set_value(question).run()
    assert not appels
    bouton_envoi_assistant(app).click().run()
    assert not app.exception
    resultat = app.session_state["assistant_resultat"]
    if intention == "GENERAL_INFORMATION":
        assert len(appels) == 3 and resultat["statut"] == "references_controlees"
        assert "nutrition_conservation_restes" in resultat["reponse"]
    else:
        assert len(appels) == 1 and resultat["statut"] == "generation_non_autorisee"
        assert not resultat["sources"]


@pytest.mark.parametrize("partage", [None, False, "true", 1])
def test_secret_serveur_inactif_sans_accord_explicite(monkeypatch, partage):
    from nurtureai.assistant import assistant_groq
    from nurtureai.interface import cle_fournisseur

    appels = []
    monkeypatch.setattr(cle_fournisseur, "verifier_cle_groq", lambda cle: None)

    def appel(messages, *, cle_api, modele):
        appels.append(cle_api)
        return "PERSONAL_MEDICAL_SITUATION"

    monkeypatch.setattr(assistant_groq, "generer_reponse_groq", appel)
    app = AppTest.from_function(page_assistant_avec_reglage_groq)
    app.secrets["GROQ_API_KEY"] = "serveur-inutilise"
    if partage is not None:
        app.secrets["GROQ_ALLOW_SERVER_KEY"] = partage
    app.run()
    app.chat_input(key="assistant_saisie_chat").set_value("Quelle différence entre SA et SG ?").run()
    bouton_envoi_assistant(app).click().run()
    assert app.json and app.error and not appels
    app.sidebar.text_input(key="groq_saisie_cle").set_value("personnelle-fictive")
    app.sidebar.button(key="groq_utiliser_cle").click().run()
    bouton_envoi_assistant(app).click().run()
    assert appels == ["personnelle-fictive"]
    app.sidebar.button(key="groq_retirer_cle").click().run()
    bouton_envoi_assistant(app).click().run()
    assert not app.exception and app.error and appels == ["personnelle-fictive"]


def test_preparation_rdv_sans_partage_ne_contacte_pas_groq(monkeypatch):
    from uuid import uuid4
    from nurtureai.modeles import Appointment
    from nurtureai.interface import assistant

    monkeypatch.setattr(assistant, "creer_appel_groq_rendez_vous",
                        lambda **kwargs: pytest.fail("Accès à la clé serveur"))
    fiche = Appointment(journey_id=str(uuid4()), notes="Notes fictives")
    app = AppTest.from_function(page_rendez_vous_groq)
    app.secrets["GROQ_API_KEY"] = "serveur-inutilise"
    app.session_state["fiche_rdv_groq_test"] = fiche
    app.run()
    app.checkbox(key=f"preparation_rdv_notes_{fiche.id}").check().run()
    app.button(key=f"preparation_rdv_preparer_{fiche.id}").click().run()
    app.checkbox(key=f"preparation_rdv_autorisation_{fiche.id}").check().run()
    app.button(key=f"preparation_rdv_proposer_{fiche.id}").click().run()
    assert not app.exception and app.error
    assert app.session_state["fiche_rdv_groq_test"] == fiche
