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
        return next(audit) if hasattr(audit, "__next__") else audit

    monkeypatch.setattr(assistant_groq, "generer_reponse_groq", appel)
    app = AppTest.from_function(page)
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "fictive"
    app.run()
    q = next(q for k, q, *_ in questions() if k == cas)
    app.chat_input[0].set_value(q).run()
    assert not app.exception and not appels
    apercu = json.loads(app.json[0].value)
    next(b for b in app.button if b.label == "Autoriser et envoyer à Groq (GroqCloud)").click().run()
    assert not app.exception and list(appels[1]) == apercu
    return app, appels


@pytest.mark.parametrize("cas, texte, refs, couverture, manques", [
    ("T01", "Le service est gratuit et joignable au 39 89.", ["P1", "P2"], "complete", []),
    ("T02", "Le numéro est le 39 89.", ["P1"], "partielle", ["à quelle heure le dimanche"]),
    ("T03", "Le modèle Cerfa 17595*01 indique la page 28.", ["P1"], "complete", []),
    ("T04", "Le modèle est le Cerfa 17595*01.", ["P1"], "partielle", ["à quel prix"]),
    ("P10A", "Le livret décrit les signes.", ["P3"], "aucune", ["dans le même chapitre"]),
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
    assert len(appels) == (3 if isinstance(audit, Exception) else 4) and not r["sources"]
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


def test_comparaison_deux_definitions_une_source():
    from nurtureai.assistant.reponse_auditee import GENERATION, repondre
    from nurtureai.interface import assistant as interface

    question = "Quelle différence entre DLC et DDM ?"
    corpus = interface.charger_corpus(interface.CHEMIN_CORPUS)
    resultats = interface.rechercher_classement_filtre(question, corpus)
    messages = interface.preparer_messages(question, resultats, mode="medical_audite")
    assert messages[0]["content"] == GENERATION
    document = json.loads(messages[1]["content"])["documents"][0]
    assert document["id"] == "nutrition_dates"
    preuves = document["phrases"]

    def fournisseur(requete):
        if requete == messages:
            faits = [dict(texte=preuves[k], phrases=[k]) for k in ("P1", "P2")]
            return json.dumps(dict(faits=faits, manques=[]))
        assert requete[0]["content"] == AUDIT
        affirmations = json.loads(requete[1]["content"])["affirmations"]
        assert affirmations["A1"]["preuves"] == [preuves["P1"]]
        assert affirmations["A2"]["preuves"] == [preuves["P2"]]
        return json.dumps(dict(verdicts={"A1": "etayee", "A2": "etayee"},
                               couverture="complete", manques=[]))

    resultat = repondre(messages, fournisseur)
    assert resultat["couverture"] == "complete"
    assert len(resultat["sources"]) == 1
    assert resultat["reponse"].count("[nutrition_dates]") == 2


def test_p10a_faits_etayes_sans_preuve_du_lien(monkeypatch):
    """Une couverture nulle bloque les deux faits, même déclarés fidèles séparément."""
    generation = json.dumps(dict(faits=[
        dict(texte="Le carnet comporte une rubrique sur les signes d’alerte.", phrases=["P3"]),
        dict(texte="Une liste générale ne décrit pas tous les symptômes.", phrases=["P1"]),
    ], manques=[]))
    audit = json.dumps(dict(verdicts={"A1": "etayee", "A2": "etayee"},
                            couverture="aucune", manques=["les signes et les symptômes"]))
    app, appels = envoyer(monkeypatch, "P10A", generation, audit)
    assert len(appels) == 3
    resultat = app.session_state["assistant_resultat"]
    assert resultat["statut"] == "information_insuffisante"
    assert not resultat["sources"]


def test_reprise_audit_identique_sans_regeneration(monkeypatch):
    generation = json.dumps(dict(faits=[dict(texte="Le numéro est le 39 89.", phrases=["P1"])],
                                 manques=[]))
    succes = json.dumps(dict(verdicts={"A1": "etayee"}, couverture="complete", manques=[]))
    app, appels = envoyer(monkeypatch, "T01", generation, iter(["format invalide", succes]))
    assert len(appels) == 4 and appels[2] == appels[3]
    assert app.session_state["assistant_resultat"]["statut"] == "references_controlees"
    app.run()
    assert len(appels) == 4


@pytest.mark.parametrize("unite", ["requests", "tokens"])
def test_audit_invalide_sans_quota(monkeypatch, unite):
    from nurtureai.assistant import quota_groq
    from nurtureai.interface.assistant import MODELE

    def audit():
        quota_groq.enregistrer(MODELE, {f"x-ratelimit-remaining-{unite}": "0"})
        yield "{}"

    generation = json.dumps(dict(faits=[dict(texte="NON_PUBLIC", phrases=["P1"])], manques=[]))
    app, appels = envoyer(monkeypatch, "T01", generation, audit())
    assert len(appels) == 3
    assert app.session_state["assistant_resultat"]["statut"] == "reponse_rejetee"
