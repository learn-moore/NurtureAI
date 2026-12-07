import json
from types import SimpleNamespace

import httpx2
import pytest
from openai import APIStatusError
from streamlit.testing.v1 import AppTest

import assistant_groq
import assistant_openai


def page_assistant():
    from interface_assistant import afficher_assistant

    afficher_assistant()


@pytest.mark.parametrize(
    "cas, statut, nombre_appels",
    [
        ("documentaire", "references_controlees", 2),
        ("personnel", "generation_non_autorisee", 1),
        ("incomplet", "generation_interrompue", 2),
        ("quota", "generation_indisponible", 2),
        ("refuse", "requete_refusee", 2),
        ("vide", "reponse_vide", 2),
    ],
)
def test_openai_respecte_apercu_consentement_et_fournisseur(
    monkeypatch, cas, statut, nombre_appels
):
    appels = []
    modele = "gpt-5.4-mini-2026-03-17"
    question = (
        "À partir de mes dernières règles, quelle est ma date prévue d’accouchement ?"
        if cas == "personnel"
        else "Que signifient semaines d’aménorrhée et semaines de grossesse ?"
    )
    reponse = "Les points de départ diffèrent [grossesse_definitions_sa_sg]."

    class FauxOpenAI:
        def __init__(self, *, api_key, base_url, timeout, max_retries):
            assert api_key == "cle-openai-fictive"
            assert base_url == "https://api.openai.com/v1"
            assert timeout == 20
            assert max_retries == 0
            self.responses = SimpleNamespace(create=self.creer_reponse)

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def creer_reponse(self, **requete):
            appels.append(requete)
            if len(appels) == 1:
                return SimpleNamespace(
                    status="completed",
                    output_text=(
                        "PERSONAL_MEDICAL_SITUATION"
                        if cas == "personnel" else "GENERAL_INFORMATION"
                    ),
                )
            if cas in ("quota", "refuse"):
                code = 429 if cas == "quota" else 403
                raise APIStatusError(
                    "DETAIL_PRIVE_FICTIF",
                    response=httpx2.Response(
                        code, request=httpx2.Request("POST", "https://api.openai.com/v1/responses")
                    ),
                    body=None,
                )
            return SimpleNamespace(
                status="incomplete" if cas == "incomplet" else "completed",
                output_text="" if cas == "vide" else json.dumps(
                    {"type": "reponse", "texte": reponse}
                ),
            )

    def interdire_groq(*args, **kwargs):
        pytest.fail("Aucun appel Groq dans ce scénario.")

    monkeypatch.setattr(assistant_openai, "OpenAI", FauxOpenAI)
    monkeypatch.setattr(assistant_groq, "generer_reponse_groq", interdire_groq)
    app = AppTest.from_function(page_assistant)
    app.secrets["GROQ_API_KEY"] = "cle-groq-fictive"
    app.secrets["OPENAI_API_KEY"] = "cle-openai-fictive"
    app.run()

    assert app.selectbox(key="assistant_fournisseur").value == "Groq"
    app.text_area(key="assistant_question").set_value(question)
    app.button(key="assistant_preparer").click().run()
    app.checkbox(key="assistant_autorisation").check().run()
    assert appels == []

    app.selectbox(key="assistant_fournisseur").set_value("OpenAI").run()
    assert not app.exception
    assert not app.json
    assert "assistant_apercu" not in app.session_state
    assert appels == []

    app.button(key="assistant_preparer").click().run()
    assert not app.checkbox(key="assistant_autorisation").value
    assert app.button(key="assistant_envoyer").label == "Envoyer à OpenAI"
    assert app.button(key="assistant_envoyer").disabled
    apercu = json.loads(app.json[0].value)
    libelles = [element.value for element in app.caption]
    assert f"Classification · {modele} via OpenAI." in libelles
    assert f"Génération documentaire · {modele} via OpenAI." in libelles

    app.checkbox(key="assistant_autorisation").check().run()
    assert appels == []
    app.button(key="assistant_envoyer").click().run()

    assert not app.exception
    assert len(appels) == nombre_appels
    assert app.session_state["assistant_resultat"]["statut"] == statut
    for requete in appels:
        assert set(requete) == {"model", "input", "max_output_tokens", "store"}
        assert requete["model"] == modele
        assert requete["store"] is False
        assert requete["max_output_tokens"] == 1024
    assert json.loads(appels[0]["input"][1]["content"]) == {"question": question}
    if nombre_appels == 2:
        assert appels[1]["input"] == apercu
    textes = [element.value for element in app.markdown]
    assert (reponse in textes) == (cas == "documentaire")
    assert "DETAIL_PRIVE_FICTIF" not in "\n".join(textes)


def test_openai_sans_cle_ne_se_replie_pas_sur_groq(monkeypatch):
    def interdire_appel(*args, **kwargs):
        pytest.fail("Aucun fournisseur ne doit être appelé.")

    monkeypatch.setattr(assistant_openai, "OpenAI", interdire_appel)
    monkeypatch.setattr(assistant_groq, "generer_reponse_groq", interdire_appel)
    app = AppTest.from_function(page_assistant)
    app.secrets["GROQ_API_KEY"] = "cle-groq-fictive"
    app.run()
    app.selectbox(key="assistant_fournisseur").set_value("OpenAI").run()
    app.text_area(key="assistant_question").set_value("Quelle différence entre SA et SG ?")
    app.button(key="assistant_preparer").click().run()
    app.checkbox(key="assistant_autorisation").check().run()
    app.button(key="assistant_envoyer").click().run()

    assert not app.exception
    assert "Le service IA n’est pas configuré." in [
        element.value for element in app.error
    ]
