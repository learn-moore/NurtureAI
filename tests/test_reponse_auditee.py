"""Recette consolidée du lot A dans le chat, avec fournisseur simulé."""

import json

import pytest
from streamlit.testing.v1 import AppTest

from laboratoires.couverture_paires import questions
from nurtureai.assistant import assistant_groq
from nurtureai.assistant.assistant_documentaire import GenerationIndisponible
from nurtureai.assistant.reponse_auditee import AUDIT


def page():
    from nurtureai.interface.assistant import afficher_assistant
    afficher_assistant()


def envoyer(monkeypatch, cas, generation, audit):
    appels = []

    def appel(messages, **options):
        appels.append(messages)
        if len(appels) == 1:
            return "GENERAL_INFORMATION"
        if len(appels) == 2:
            return generation
        assert messages[0]["content"] == AUDIT
        if isinstance(audit, Exception):
            raise audit
        return audit

    monkeypatch.setattr(assistant_groq, "generer_reponse_groq", appel)
    app = AppTest.from_function(page)
    app.secrets["GROQ_API_KEY"] = "fictive"
    app.run()
    q = next(q for k, q, *_ in questions() if k == cas)
    app.chat_input[0].set_value(q).run()
    assert not app.exception and not appels
    apercu = json.loads(app.json[0].value)
    next(b for b in app.button if b.label == "Autoriser et envoyer à Groq").click().run()
    assert not app.exception and list(appels[1]) == apercu
    return app, appels


@pytest.mark.parametrize("cas, texte, refs, couverture, manques", [
    ("T01", "Le service est gratuit et joignable au 39 89.", ["P1", "P2"], "complete", []),
    ("T02", "Le numéro est le 39 89.", ["P1"], "partielle", ["à quelle heure le dimanche"]),
    ("T03", "Le modèle Cerfa 17595*01 indique la page 28.", ["P1"], "complete", []),
    ("T04", "Le modèle est le Cerfa 17595*01.", ["P1"], "partielle", ["à quel prix"]),
    ("P10A", "Le livret décrit les signes.", ["P8"], "aucune", ["dans le même chapitre"]),
])
def test_cinq_cas(monkeypatch, cas, texte, refs, couverture, manques):
    generation = json.dumps(dict(faits=[dict(texte=texte, phrases=refs)], manques=[]))
    audit = json.dumps(dict(verdicts={"A1": "rejetee" if couverture == "aucune" else "etayee"},
                            couverture=couverture, manques=manques))
    app, appels = envoyer(monkeypatch, cas, generation, audit)
    assert len(appels) == 3
    r = app.session_state["assistant_resultat"]
    if cas == "P10A":
        assert r["statut"] == "information_insuffisante" and not r["sources"]
        assert texte not in r["reponse"]
    else:
        assert r["couverture"] == couverture and list(r["manques"]) == manques
        assert len(r["sources"]) == 1 and texte in r["reponse"]
    if cas == "T02":
        for element, choix in (("Thème", "Autre"), ("Motif", "Question oubliée")):
            next(s for s in app.selectbox if s.label == element).select(choix)
        next(b for b in app.button if b.label == "Signaler une réponse incomplète").click().run()
        assert not app.exception
        assert app.session_state["assistant_retours"] == {("Autre", "Question oubliée"): 1}
        assert len(appels) == 3


@pytest.mark.parametrize("audit", [
    "{}", '{"verdicts":{"A1":"etayee","A1":"etayee"},"manques":[],"couverture":"complete"}',
    '{"verdicts":{},"manques":[],"couverture":"complete"}',
    '{"verdicts":{"A1":"etayee"},"manques":["invention"],"couverture":"partielle"}',
    '{"verdicts":{"A1":"etayee"},"manques":[],"couverture":"partielle"}',
    '{"verdicts":{"A1":"peut-être"},"manques":[],"couverture":"complete"}',
    GenerationIndisponible("panne"),
])
def test_blocage_audit(monkeypatch, audit):
    generation = json.dumps(dict(faits=[dict(texte="NON_PUBLIC", phrases=["P1"])], manques=[]))
    app, appels = envoyer(monkeypatch, "T01", generation, audit)
    r = app.session_state["assistant_resultat"]
    assert len(appels) == 3 and not r["sources"]
    assert r["statut"] in {"generation_indisponible", "reponse_rejetee"}
    assert "NON_PUBLIC" not in r["reponse"]


def test_retrait_des_sources_non_confirmees(monkeypatch):
    generation = json.dumps(dict(faits=[dict(texte="Le modèle est le Cerfa 17595*01.", phrases=["P1"]),
                                        dict(texte="NON_PUBLIC", phrases=["P3"])], manques=[]))
    audit = json.dumps(dict(verdicts={"A1":"etayee", "A2":"rejetee"},
                            couverture="partielle", manques=["quelle page"]))
    app, _ = envoyer(monkeypatch, "T03", generation, audit)
    r = app.session_state["assistant_resultat"]
    assert "NON_PUBLIC" not in r["reponse"]
    assert [s["id"] for s in r["sources"]] == ["alerte_carnet_maternite_ressource"]


def test_abstention_sans_audit(monkeypatch):
    app, appels = envoyer(monkeypatch, "P10A", '{"faits":[],"manques":[]}', None)
    assert len(appels) == 2
    assert app.session_state["assistant_resultat"]["statut"] == "information_insuffisante"


def test_variantes_de_format_observees(monkeypatch):
    sortie = json.dumps(dict(facts=[dict(texte="Le modèle est identifié.", phrases=["P1"])],
                             manques=["à quel prix ?"]))
    verdict = json.dumps(dict(verdicts={"A1": "etayee"}, couverture="partielle",
                              manques=["on le commande à quel prix?"]))
    app, _ = envoyer(monkeypatch, "T04", sortie, verdict)
    assert app.session_state["assistant_resultat"]["manques"] == ("on le commande à quel prix",)


@pytest.mark.parametrize("sortie", [
    '{"facts":[],"faits":[],"manques":[]}',
    '{"faits":[],"manques":["?"]}',
    '{"faits":[{"texte":"inconnu","phrases":["P1","P1"]}],"manques":[]}',
    '{"faits":[{"texte":"[source_inventee]","phrases":["P1"]}],"manques":[]}',
])
def test_structure_invalide_sans_audit(monkeypatch, sortie):
    app, appels = envoyer(monkeypatch, "T04", sortie, None)
    assert len(appels) == 2
    assert app.session_state["assistant_resultat"]["statut"] == "reponse_rejetee"
