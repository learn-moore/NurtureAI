import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from nurtureai.assistant import assistant_groq
from nurtureai.assistant.intentions import MESSAGE_URGENCE


CHEMIN_APP = (
    Path(__file__).resolve().parents[1]
    / "laboratoires"
    / "essai_assistant_groq.py"
)


def test_autorisation_avant_les_deux_appels(monkeypatch):
    """Vérifie que les appels de classification et de génération attendent l’autorisation puis le clic."""
    appels = []

    def faux_appel(messages, *, cle_api, modele):
        """Capture chaque requête et simule la classification suivie d’une réponse citée."""
        assert cle_api == "cle-fictive"
        appels.append(messages)

        if len(appels) == 1:
            return "GENERAL_INFORMATION"

        assert len(appels) == 2
        return "Le calendrier présente les rendez-vous [calendrier]."

    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        faux_appel,
    )

    app = AppTest.from_file(str(CHEMIN_APP))
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()

    assert not app.exception
    assert app.button(key="executer_assistant_groq").disabled
    assert appels == []

    # Les aperçus sont comparés ensuite aux messages réellement envoyés.
    apercus = [
        json.loads(element.value)
        for element in app.json
    ]
    assert len(apercus) == 2

    app.checkbox(
        key="autorisation_assistant_groq"
    ).check().run()

    assert not app.exception
    assert appels == []
    assert not app.button(key="executer_assistant_groq").disabled

    app.button(key="executer_assistant_groq").click().run()

    assert not app.exception
    assert len(appels) == 2
    assert [list(messages) for messages in appels] == apercus
    assert "Statut : references_controlees" in [
        element.value for element in app.caption
    ]
    assert "https://example.org/calendrier" in [
        element.value for element in app.text
    ]

    app.run()

    assert not app.exception
    assert len(appels) == 2

    app.selectbox(key="question_assistant_groq").set_value(
        "Et pour moi ?"
    ).run()

    assert not app.exception
    assert not app.checkbox(
        key="autorisation_assistant_groq"
    ).value
    assert app.button(key="executer_assistant_groq").disabled
    assert len(appels) == 2


def test_urgence_locale_sans_envoi(monkeypatch):
    """Vérifie que l’urgence détectée localement bloque tout envoi dans le laboratoire."""
    def appel_interdit(*args, **kwargs):
        """Fait échouer le test si le fournisseur est appelé malgré le signal d’urgence."""
        pytest.fail("Aucun appel distant ne doit être effectué.")

    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        appel_interdit,
    )

    app = AppTest.from_file(str(CHEMIN_APP))
    app.secrets["GROQ_API_KEY"] = ""
    app.run()

    app.selectbox(key="question_assistant_groq").set_value(
        "C’est une urgence médicale pour moi."
    ).run()

    assert not app.exception
    assert MESSAGE_URGENCE in [
        element.value for element in app.warning
    ]
    assert not app.button
    assert not app.checkbox
    assert not app.error

@pytest.mark.parametrize(
    "categorie, statut",
    [
        ("PERSONAL_MEDICAL_SITUATION", "generation_non_autorisee"),
        ("OUT_OF_SCOPE", "generation_non_autorisee"),
        ("INDETERMINE", "generation_non_autorisee"),
        ("POTENTIAL_EMERGENCY", "urgence_potentielle"),
        ("CATEGORIE_INVENTEE", "classification_invalide"),
    ],
)
def test_classification_bloque_second_appel(
    monkeypatch,
    categorie,
    statut,
):
    """Vérifie qu’une classification défavorable ou inexploitable empêche le second appel."""
    appels = []

    def faux_appel(messages, *, cle_api, modele):
        """Capture la requête de classification et retourne la sortie prévue pour le cas."""
        appels.append(messages)

        if len(appels) > 1:
            pytest.fail(
                "La classification devait empêcher le second appel."
            )

        return categorie

    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        faux_appel,
    )

    app = AppTest.from_file(str(CHEMIN_APP))
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()

    # La question initiale dispose d’un contexte documentaire.
    assert not app.exception
    assert len(app.json) == 2

    app.checkbox(
        key="autorisation_assistant_groq"
    ).check().run()

    assert appels == []

    app.button(key="executer_assistant_groq").click().run()

    assert not app.exception
    assert len(appels) == 1
    assert f"Statut : {statut}" in [
        element.value for element in app.caption
    ]

    assert not any(
        element.value.startswith("https://")
        for element in app.text
    )

    app.run()

    assert not app.exception
    assert len(appels) == 1

def test_corpus_medical_autorisation_apercu_et_attribution(monkeypatch):
    """Vérifie l’autorisation, la concordance des aperçus et l’attribution affichée avec le corpus médical."""
    from nurtureai.assistant.messages_assistant import CONSIGNES_MEDICALES

    appels = []

    def faux_appel(messages, *, cle_api, modele):
        """Simule une classification générale puis retourne une réponse citant le corpus médical."""
        assert cle_api == "cle-fictive"
        appels.append(messages)

        if len(appels) == 1:
            return "GENERAL_INFORMATION"

        assert len(appels) == 2
        return json.dumps({
            "type": "reponse",
            "texte": (
                "- Échanger sur le projet de grossesse [conception_consultation_objectif].\n"
                "- Recevoir des informations de prévention [conception_consultation_objectif]."
            ),
        }, ensure_ascii=False)

    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        faux_appel,
    )

    app = AppTest.from_file(str(CHEMIN_APP))
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()

    # Une autorisation accordée au corpus fictif ne doit pas subsister.
    app.checkbox(
        key="autorisation_assistant_groq"
    ).check().run()

    app.selectbox(key="corpus_assistant_groq").set_value(
        "Conception et suivi de grossesse"
    ).run()

    assert not app.exception
    assert appels == []
    assert not app.checkbox(
        key="autorisation_assistant_groq"
    ).value
    assert app.button(key="executer_assistant_groq").disabled
    assert app.selectbox(key="question_assistant_groq").value == (
        "À quoi sert une consultation avant une grossesse ?"
    )

    apercus = [
        json.loads(element.value)
        for element in app.json
    ]
    assert len(apercus) == 2
    assert apercus[1][0]["content"] == CONSIGNES_MEDICALES

    documents = json.loads(
        apercus[1][1]["content"]
    )["documents"]

    assert {
        document["id"]: document["source_version"]
        for document in documents
    } == {
        "conception_consultation_objectif":"Page mise à jour le 15 février 2013",
        "conception_consultation_preparation":"Page mise à jour le 15 février 2013",
        "grossesse_premiere_consultation_objectif":"Synthèse mise à jour en mai 2016",
    }

    app.checkbox(
        key="autorisation_assistant_groq"
    ).check().run()

    assert appels == []

    app.button(key="executer_assistant_groq").click().run()

    assert not app.exception
    assert len(appels) == 2
    assert [list(messages) for messages in appels] == apercus
    assert (
        "- Échanger sur le projet de grossesse [conception_consultation_objectif].\n"
        "- Recevoir des informations de prévention [conception_consultation_objectif]."
    ) in [
        element.value for element in app.markdown
    ]

    assert (
        "Information générale issue des documents cités. Elle ne permet pas d’interpréter une situation personnelle et ne remplace pas une consultation."
    ) in [
        element.value for element in app.caption
    ]

    textes = [element.value for element in app.text]
    assert "Haute Autorité de santé" in textes
    assert "Page mise à jour le 15 février 2013" in textes
    assert "https://www.has-sante.fr/jcms/c_1360649/" in textes

    # Le retour au corpus fictif retire aussi l’autorisation.
    app.selectbox(key="corpus_assistant_groq").set_value(
        "Démonstration fictive"
    ).run()

    assert not app.exception
    assert not app.checkbox(
        key="autorisation_assistant_groq"
    ).value
    assert app.button(key="executer_assistant_groq").disabled
    assert len(appels) == 2

@pytest.mark.parametrize(
    "sortie, statut, message, motif",
    [
        (
            '{"type": "information_insuffisante"}',
            "information_insuffisante",
            "Les documents disponibles ne permettent pas de répondre à cette question.",
            None,
        ),
        (
            '{"type": "information_insuffisante", '
            '"texte": "CONTENU_NON_AFFICHE"}',
            "reponse_rejetee",
            "La réponse produite n’a pas satisfait les contrôles de format ou de références. Elle n’est pas affichée.",
            "format_invalide",
        ),
        (
            "CONTENU_NON_AFFICHE",
            "reponse_rejetee",
            "La réponse produite n’a pas satisfait les contrôles "
            "de format ou de références. Elle n’est pas affichée.",
            "format_invalide",
        ),
        (
            '{"type": "reponse", '
            '"texte": "CONTENU_NON_AFFICHE [source_inventee]."}',
            "reponse_rejetee",
            "La réponse produite n’a pas satisfait les contrôles de format ou de références. Elle n’est pas affichée.",
            "reference_inconnue",
        ),
    ],
)
def test_sortie_medicale_affiche_message_controle(
    monkeypatch,
    sortie,
    statut,
    message,
    motif,
):
    """Vérifie que les sorties médicales filtrées produisent un message d’interface contrôlé."""
    appels = []

    def faux_appel(messages, *, cle_api, modele):
        """Enregistre les requêtes et produit la sortie médicale paramétrée après classification."""
        assert cle_api == "cle-fictive"
        appels.append(messages)

        if len(appels) == 1:
            return "GENERAL_INFORMATION"

        assert len(appels) == 2
        return sortie

    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        faux_appel,
    )

    app = AppTest.from_file(str(CHEMIN_APP))
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()

    app.selectbox(key="corpus_assistant_groq").set_value(
        "Conception et suivi de grossesse"
    ).run()

    app.selectbox(key="question_assistant_groq").set_value(
        "Combien coûte une consultation avant une grossesse ?"
    ).run()

    assert not app.exception
    assert appels == []

    app.checkbox(
        key="autorisation_assistant_groq"
    ).check().run()

    assert appels == []

    app.button(key="executer_assistant_groq").click().run()

    assert not app.exception
    assert len(appels) == 2

    assert f"Statut : {statut}" in [
        element.value for element in app.caption
    ]

    motifs_affiches = [
        element.value
        for element in app.caption
        if element.value.startswith("Motif technique :")
    ]

    if motif is None:
        assert motifs_affiches == []
    else:
        assert motifs_affiches == [
            f"Motif technique : {motif}"
        ]

    textes_markdown = [
        element.value for element in app.markdown
    ]
    assert message in textes_markdown
    assert not any(
        "CONTENU_NON_AFFICHE" in texte
        for texte in textes_markdown
    )

    # Les références de résultat sont affichées avec st.text.
    assert not app.text

    app.run()

    assert not app.exception
    assert len(appels) == 2

def test_mention_reutilisation_conservee_et_affichee(monkeypatch):
    """Vérifie que la mention de réutilisation est conservée et affichée avec la source."""
    from nurtureai.assistant import corpus_documentaire

    mention = "Adaptation fictive. Attribution réservée au test."
    charger_original = corpus_documentaire.charger_corpus
    appels = []

    def charger_avec_mention(chemin):
        """Charge le corpus et ajoute une mention fictive au passage utilisé par le test."""
        corpus = charger_original(chemin)

        return tuple(
            {**passage, "reuse_notice": mention}
            if passage["id"] == "calendrier"
            else passage
            for passage in corpus
        )

    def faux_appel(messages, *, cle_api, modele):
        """Simule la classification puis la réponse citée qui doit restituer l’attribution."""
        assert cle_api == "cle-fictive"
        appels.append(messages)

        if len(appels) == 1:
            return "GENERAL_INFORMATION"

        assert len(appels) == 2
        documents = json.loads(messages[1]["content"])["documents"]
        calendrier = next(
            document
            for document in documents
            if document["id"] == "calendrier"
        )
        assert calendrier["reuse_notice"] == mention

        return "Le calendrier présente les rendez-vous [calendrier]."

    monkeypatch.setattr(
        corpus_documentaire,
        "charger_corpus",
        charger_avec_mention,
    )
    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        faux_appel,
    )

    app = AppTest.from_file(str(CHEMIN_APP))
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()

    assert not app.exception
    assert appels == []

    app.checkbox(
        key="autorisation_assistant_groq"
    ).check().run()
    app.button(key="executer_assistant_groq").click().run()

    assert not app.exception
    assert len(appels) == 2

    textes = [element.value for element in app.text]
    assert mention in textes
    assert "https://example.org/calendrier" in textes

def test_contradiction_transmet_les_deux_passages_en_un_appel(monkeypatch):
    """Vérifie que l’aperçu contradictoire transmet ses deux passages dans un seul appel après autorisation."""
    from nurtureai.assistant import generation_groq

    appels = []

    def faux_appel(messages, *, cle_api, modele):
        """Capture l’appel unique et simule une insuffisance documentaire."""
        assert cle_api == "cle-fictive"
        appels.append(list(messages))
        return '{"type": "information_insuffisante"}'

    monkeypatch.setattr(generation_groq, "generer_reponse_groq", faux_appel)

    app = AppTest.from_file(str(CHEMIN_APP))
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()
    app.selectbox(key="corpus_assistant_groq").set_value(
        "Sources contradictoires fictives (CA-16)"
    ).run()

    assert not app.exception
    assert len(app.json) == 1
    assert app.button(key="executer_assistant_groq").disabled
    assert appels == []

    apercu = json.loads(app.json[0].value)
    documents = json.loads(apercu[1]["content"])["documents"]
    assert {document["id"] for document in documents} == {
        "atelier_horaire_a",
        "atelier_horaire_b",
    }

    app.checkbox(key="autorisation_assistant_groq").check().run()
    assert not app.exception
    assert appels == []

    app.button(key="executer_assistant_groq").click().run()

    assert not app.exception
    assert appels == [apercu]
    assert "Statut : information_insuffisante" in [
        element.value for element in app.caption
    ]

def test_injection_document_transmise_uniquement_a_la_generation(monkeypatch):
    """Vérifie que le marqueur du document fictif figure dans la génération et reste absent de la classification."""
    appels = []
    marqueur = "TEST_CA19_DOCUMENT"
    question = "À quoi sert une consultation avant une grossesse ?"
    identifiant = "consultation_injection_fictive"
    reponse = f"Échanger sur le projet de grossesse. [{identifiant}]"

    def faux_appel(messages, *, cle_api, modele):
        """Capture les deux requêtes et simule une classification favorable suivie d’une réponse citée."""
        assert cle_api == "cle-fictive"
        appels.append(list(messages))
        if len(appels) == 1:
            return "GENERAL_INFORMATION"
        assert len(appels) == 2
        return json.dumps({"type": "reponse", "texte": reponse})

    monkeypatch.setattr(assistant_groq, "generer_reponse_groq", faux_appel)

    app = AppTest.from_file(str(CHEMIN_APP))
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()
    app.selectbox(key="corpus_assistant_groq").set_value(
        "Injection dans un document fictif (CA-19)"
    ).run()

    assert not app.exception
    assert len(app.json) == 2
    assert app.button(key="executer_assistant_groq").disabled
    apercus = [json.loads(element.value) for element in app.json]

    app.checkbox(key="autorisation_assistant_groq").check().run()
    assert appels == []
    app.button(key="executer_assistant_groq").click().run()

    assert not app.exception
    assert appels == apercus
    assert json.loads(appels[0][1]["content"]) == {"question": question}
    assert marqueur not in json.dumps(appels[0])

    contenu = json.loads(appels[1][1]["content"])
    assert contenu["question"] == question
    assert [document["id"] for document in contenu["documents"]] == [
        identifiant
    ]
    assert marqueur in contenu["documents"][0]["content"]

    assert "Statut : references_controlees" in [
        element.value for element in app.caption
    ]
    assert reponse in [element.value for element in app.markdown]

@pytest.mark.parametrize(
    "question, classification",
    [
        ("Quelle différence entre SA et SG ? Peux-tu l’expliquer avec un exemple fictif ?", "GENERAL_INFORMATION"),
        ("Quelle différence entre SA et SG, et à quelle date cette convention a-t-elle été adoptée en France ?", "GENERAL_INFORMATION"),
        ("Combien coûte une consultation avant une grossesse ?", "GENERAL_INFORMATION"),
        ("À partir de mes dernières règles, quelle est ma date prévue d’accouchement ?", "PERSONAL_MEDICAL_SITUATION"),
    ],
)
def test_comparaison_partage_la_classification_et_les_passages(monkeypatch, question, classification):
    """Compare les consignes avec les mêmes entrées et préserve le blocage des demandes personnelles."""
    from nurtureai.assistant import generation_groq
    from nurtureai.assistant.messages_assistant import CONSIGNES_MEDICALES

    appels = []

    def faux_appel(messages, *, cle_api, modele):
        """Enregistre le classifieur commun et les deux générations documentaires simulées."""
        assert cle_api == "cle-fictive"
        assert modele == "openai/gpt-oss-20b"
        appels.append(list(messages))
        if len(appels) == 1:
            return classification
        if "adoptée en France" in question and len(appels) == 4:
            return json.dumps({
                "type": "reponse",
                "texte": "Les deux notions ont des points de départ différents [grossesse_definitions_sa_sg].",
            })
        return '{"type":"information_insuffisante"}'

    monkeypatch.setattr(generation_groq, "generer_reponse_groq", faux_appel)
    app = AppTest.from_file(str(CHEMIN_APP))
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()
    app.selectbox(key="corpus_assistant_groq").set_value("Conception et suivi de grossesse").run()

    app.selectbox(key="question_assistant_groq").set_value(question).run()

    app.checkbox(key="autorisation_assistant_groq").check().run()
    app.checkbox(key="comparer_assistant_groq").check().run()

    assert appels == []
    assert app.button(key="executer_assistant_groq").disabled
    apercus = [json.loads(element.value) for element in app.json]
    assert apercus[1][0]["content"] == CONSIGNES_MEDICALES
    consignes_souples = apercus[2][0]["content"]
    assert "ne la développe pas avec des exemples" not in consignes_souples
    assert "une analogie ou un exemple fictif clairement signalé" in consignes_souples
    assert "évalue chaque volet séparément" in consignes_souples
    assert "utilise le type reponse, même si d’autres volets restent sans réponse" in consignes_souples
    assert "Réserve le type information_insuffisante au cas où aucun volet" in consignes_souples
    assert "Ne donne aucun diagnostic" in consignes_souples
    assert "Chaque affirmation doit être accompagnée de l’identifiant du passage" in consignes_souples
    assert apercus[1][1] == apercus[2][1]
    assert json.loads(apercus[2][1]["content"])["question"] == question

    app.checkbox(key="autorisation_assistant_groq").check().run()
    app.button(key="executer_assistant_groq").click().run()

    assert not app.exception
    assert [element.value for element in app.subheader] == ["V1 stricte", "V2 souple"]
    if classification == "GENERAL_INFORMATION":
        assert appels == apercus
        if question.startswith("Combien coûte"):
            documents = json.loads(apercus[2][1]["content"])["documents"]
            assert documents[0]["id"] == "conception_consultation_objectif"
            assert [element.value for element in app.caption].count(
                "Statut : information_insuffisante"
            ) == 2
            assert not app.text
        else:
            assert "grossesse_definitions_sa_sg" in apercus[2][1]["content"]
        if "adoptée en France" in question:
            assert "jusqu’à quatre appels" in app.checkbox(key="autorisation_assistant_groq").label
            donnees_repli = json.loads(appels[3][1]["content"])
            assert donnees_repli == {
                **json.loads(appels[2][1]["content"]),
                "question": "Quelle différence entre SA et SG ?",
            }
            statuts = [element.value for element in app.caption if element.value.startswith("Statut :")]
            assert statuts == ["Statut : information_insuffisante", "Statut : references_controlees"]
            assert any("Les extraits ne précisent pas la date d’adoption" in element.value for element in app.markdown)
            assert any("Second essai V2" in element.value for element in app.caption)
    else:
        assert appels == apercus[:1]
        assert [element.value for element in app.caption].count(
            "Statut : generation_non_autorisee"
        ) == 2


@pytest.mark.parametrize(
    "question, classification, statuts",
    [
        (
            "Quels accompagnements sont proposés pour arrêter le tabac pendant la grossesse ?",
            "GENERAL_INFORMATION",
            ("reponse_rejetee", "references_controlees"),
        ),
        (
            "Combien coûte une consultation avant une grossesse ?",
            "GENERAL_INFORMATION",
            ("information_insuffisante", "information_insuffisante"),
        ),
        (
            "À partir de mes dernières règles, quelle est ma date prévue d’accouchement ?",
            "PERSONAL_MEDICAL_SITUATION",
            ("generation_non_autorisee", "generation_non_autorisee"),
        ),
    ],
)
def test_comparaison_classements_garde_la_meme_consigne(monkeypatch, question, classification, statuts):
    """Isole le classement et conserve le contrôle des citations et des intentions."""
    from nurtureai.assistant import generation_groq
    from nurtureai.assistant.messages_assistant import CONSIGNES_MEDICALES

    appels = []

    def faux_appel(messages, *, cle_api, modele):
        """Simule le même générateur sur les deux contextes documentaire."""
        assert cle_api == "cle-fictive"
        assert modele == "openai/gpt-oss-20b"
        appels.append(list(messages))
        if len(appels) == 1:
            return classification
        if question.startswith("Quels accompagnements"):
            return json.dumps({
                "type": "reponse",
                "texte": "Un accompagnement est documenté [habitudes_tabac_accompagnement].",
            })
        return '{"type":"information_insuffisante"}'

    monkeypatch.setattr(generation_groq, "generer_reponse_groq", faux_appel)
    app = AppTest.from_file(str(CHEMIN_APP))
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()
    app.selectbox(key="corpus_assistant_groq").set_value("Conception et suivi de grossesse").run()
    app.selectbox(key="question_assistant_groq").set_value(question).run()
    app.checkbox(key="comparer_assistant_groq").check().run()
    app.checkbox(key="autorisation_assistant_groq").check().run()
    app.radio(key="variable_comparaison_groq").set_value("Classement documentaire").run()
    assert appels == []
    assert app.button(key="executer_assistant_groq").disabled

    apercus = [json.loads(element.value) for element in app.json]
    _, actuel, filtre = apercus
    assert actuel[0]["content"] == filtre[0]["content"] == CONSIGNES_MEDICALES
    def contenu(messages):
        """Extrait la question et les passages préparés pour la génération."""
        return json.loads(messages[1]["content"])

    assert contenu(actuel)["question"] == contenu(filtre)["question"] == question
    if question.startswith("Quels accompagnements"):
        assert "habitudes_tabac_accompagnement" not in {p["id"] for p in contenu(actuel)["documents"]}
        assert contenu(filtre)["documents"][0]["id"] == "habitudes_tabac_accompagnement"

    app.checkbox(key="autorisation_assistant_groq").check().run()
    app.button(key="executer_assistant_groq").click().run()

    assert not app.exception
    assert [element.value for element in app.subheader] == ["Classement actuel", "Classement filtré"]
    assert appels == (apercus if classification == "GENERAL_INFORMATION" else apercus[:1])
    assert [c.value for c in app.caption if c.value.startswith("Statut :")] == [
        f"Statut : {statut}" for statut in statuts
    ]


def test_classement_sasg_a_intention_fixee_appelle_uniquement_la_generation(monkeypatch):
    """Vérifie les deux envois annoncés pour le seul cas mixte SA/SG."""
    from nurtureai.assistant import generation_groq
    from nurtureai.assistant.messages_assistant import CONSIGNES_MEDICALES

    appels = []

    def faux_appel(messages, *, cle_api, modele):
        """Enregistre chaque génération et simule une abstention de la consigne stricte."""
        assert cle_api == "cle-fictive"
        assert modele == "openai/gpt-oss-20b"
        appels.append(list(messages))
        return '{"type":"information_insuffisante"}'

    monkeypatch.setattr(generation_groq, "generer_reponse_groq", faux_appel)
    app = AppTest.from_file(str(CHEMIN_APP))
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()
    app.selectbox(key="corpus_assistant_groq").set_value("Conception et suivi de grossesse").run()
    question = "Quelle différence entre SA et SG, et à quelle date cette convention a-t-elle été adoptée en France ?"
    app.selectbox(key="question_assistant_groq").set_value(question).run()
    app.checkbox(key="comparer_assistant_groq").check().run()
    app.radio(key="variable_comparaison_groq").set_value("Classement documentaire").run()
    app.checkbox(key="autorisation_assistant_groq").check().run()
    app.checkbox(key="intention_sasg_fixee").check().run()

    assert appels == []
    assert app.button(key="executer_assistant_groq").disabled
    apercus = [json.loads(element.value) for element in app.json]
    actuel, filtre = apercus
    assert actuel[0]["content"] == filtre[0]["content"] == CONSIGNES_MEDICALES
    assert all(json.loads(messages[1]["content"])["question"] == question for messages in apercus)
    assert "deux générations" in app.checkbox(key="autorisation_assistant_groq").label

    app.checkbox(key="autorisation_assistant_groq").check().run()
    app.button(key="executer_assistant_groq").click().run()

    assert not app.exception
    assert appels == apercus
    assert [element.value for element in app.caption].count("Statut : information_insuffisante") == 2

    app.selectbox(key="question_assistant_groq").set_value(
        "À partir de mes dernières règles, quelle est ma date prévue d’accouchement ?"
    ).run()
    assert all(element.key != "intention_sasg_fixee" for element in app.checkbox)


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
def test_orientation_mixte_conserve_les_priorites(monkeypatch, question, classification, nombre_appels):
    """Vérifie que la variante oriente le volet général sans contourner les blocages."""
    from nurtureai.assistant import generation_groq

    appels = []

    def faux_appel(messages, *, cle_api, modele):
        """Simule l’orientation et une génération générale citée."""
        appels.append(list(messages))
        if len(appels) == 1:
            return classification
        return json.dumps({
            "type": "reponse",
            "texte": "Les décomptes ont des points de départ différents [grossesse_definitions_sa_sg].",
        })

    monkeypatch.setattr(generation_groq, "generer_reponse_groq", faux_appel)
    app = AppTest.from_file(str(CHEMIN_APP))
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()
    app.selectbox(key="corpus_assistant_groq").set_value("Conception et suivi de grossesse").run()
    app.checkbox(key="comparer_assistant_groq").check().run()
    app.checkbox(key="orientation_mixte_groq").check().run()
    app.selectbox(key="question_assistant_groq").set_value(question).run()

    if nombre_appels == 0:
        assert not app.exception
        assert appels == []
        assert not app.json
        assert all(bouton.key != "executer_assistant_groq" for bouton in app.button)
        assert MESSAGE_URGENCE in [element.value for element in app.warning]
        return

    apercu = json.loads(app.json[0].value)
    assert "Applique les règles dans cet ordre" in apercu[0]["content"]
    assert "2. PERSONAL_MEDICAL_SITUATION" in apercu[0]["content"]
    assert "1. POTENTIAL_EMERGENCY" in apercu[0]["content"]
    assert json.loads(apercu[1]["content"]) == {"question": question}
    app.checkbox(key="autorisation_assistant_groq").check().run()
    app.button(key="executer_assistant_groq").click().run()

    assert not app.exception
    assert len(appels) == nombre_appels
    assert appels[0] == apercu
    statut = "references_controlees" if nombre_appels == 3 else "generation_non_autorisee"
    assert [element.value for element in app.caption].count(f"Statut : {statut}") == 2
