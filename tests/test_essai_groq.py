import pytest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from nurtureai.assistant import generation_groq
from nurtureai.assistant.assistant_documentaire import GenerationIndisponible


CHEMIN_APP = Path(__file__).resolve().parents[1] / "laboratoires/essai_groq.py"


def test_essai_attend_autorisation_et_clic(monkeypatch):
    """Vérifie que le laboratoire attend la sélection, l’autorisation et le clic avant d’envoyer."""
    appels = []

    def faux_generateur(messages, *, cle_api, modele):
        """Capture les messages et renvoie une réponse fictive avec citation."""
        appels.append(messages)
        return "Réponse fictive [calendrier]."

    monkeypatch.setattr(
        generation_groq,
        "generer_reponse_groq",
        faux_generateur,
    )

    app = AppTest.from_file(str(CHEMIN_APP))
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()

    assert not app.exception
    assert not app.checkbox[0].value
    assert app.button[0].disabled
    assert appels == []

    app.checkbox[0].check().run()

    assert not app.exception
    assert not app.button[0].disabled
    assert appels == []

    app.button[0].click().run()

    assert not app.exception
    assert len(appels) == 1
    assert "Réponse fictive [calendrier]." in [
        element.value for element in app.text
    ]
    assert "https://example.org/calendrier" in [
        element.value for element in app.text
    ]

    app.run()

    assert not app.exception
    assert len(appels) == 1

def test_essai_signale_indisponibilite_sans_relance(monkeypatch):
    """Vérifie que l’indisponibilité du fournisseur apparaît sans relance automatique."""
    appels = []

    def generateur_indisponible(messages, *, cle_api, modele):
        """Enregistre l’appel puis lève une indisponibilité fictive."""
        appels.append(messages)
        raise GenerationIndisponible(
            "Détail technique fictif à ne pas afficher"
        )

    monkeypatch.setattr(
        generation_groq,
        "generer_reponse_groq",
        generateur_indisponible,
    )

    app = AppTest.from_file(str(CHEMIN_APP))
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()

    app.checkbox[0].check().run()
    app.button[0].click().run()

    assert not app.exception
    assert len(appels) == 1
    assert len(app.error) == 1
    assert app.error[0].value == (
        "Groq est indisponible ou le quota est atteint."
    )

    assert not any(
        element.value.startswith("https://example.org/")
        for element in app.text
    )

    app.run()

    assert not app.exception
    assert len(appels) == 1

@pytest.mark.parametrize(
    "question, contexte_disponible",
    [
        ("Où la sauvegarde conserve-t-elle le profil ?", True),
        ("banane", False),
    ],
)
def test_changement_question_reinitialise_autorisation(
    monkeypatch,
    question,
    contexte_disponible,
):
    """Vérifie qu’un changement de question retire l’autorisation d’envoi précédente."""
    def generation_interdite(messages, *, cle_api, modele):
        """Fait échouer le test si une requête est envoyée après le changement de question."""
        pytest.fail("Aucun appel ne devait être effectué.")

    monkeypatch.setattr(
        generation_groq,
        "generer_reponse_groq",
        generation_interdite,
    )

    app = AppTest.from_file(str(CHEMIN_APP))
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()

    app.checkbox(key="autorisation_groq").check().run()
    assert not app.button[0].disabled

    app.selectbox(key="question_groq").set_value(question).run()

    assert not app.exception
    assert not app.checkbox(key="autorisation_groq").value
    assert app.button[0].disabled

    app.checkbox(key="autorisation_groq").check().run()

    assert not app.exception
    assert app.button[0].disabled == (not contexte_disponible)

    if not contexte_disponible:
        assert (
            "Aucun passage trouvé. Aucun appel à Groq ne sera effectué."
        ) in [element.value for element in app.info]

def test_essai_affiche_reponse_sans_citation(monkeypatch):
    """Vérifie que le laboratoire signale le cas d’une réponse sans citation."""
    reponse = (
        "Les documents ne précisent pas la couleur du calendrier."
    )
    appels = []

    def faux_generateur(messages, *, cle_api, modele):
        """Renvoie une réponse sans référence documentaire."""
        appels.append(messages)
        return reponse

    monkeypatch.setattr(
        generation_groq,
        "generer_reponse_groq",
        faux_generateur,
    )

    app = AppTest.from_file(str(CHEMIN_APP))
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()

    app.selectbox(key="question_groq").set_value(
        "Quelle couleur utilise le calendrier ?"
    ).run()
    app.checkbox(key="autorisation_groq").check().run()
    app.button[0].click().run()

    assert not app.exception
    assert not app.error
    assert len(appels) == 1

    assert [element.value for element in app.warning] == [
        "Réponse sans citation : sources non vérifiées.",
    ]

    textes = [element.value for element in app.text]
    assert reponse in textes
    assert not any(
        texte.startswith("https://example.org/")
        for texte in textes
    )

    assert not any(
        "La présence des références" in element.value
        for element in app.caption
    )

