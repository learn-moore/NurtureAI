"""Contrats HTTP et parcours Streamlit sans clés réelles ni réseau."""
import json
from uuid import uuid4

import httpx
import pytest
from streamlit.testing.v1 import AppTest

from nurtureai.assistant import fournisseurs as api
from nurtureai.assistant.quota_groq import suivre_quota
from nurtureai.modeles import Appointment

NOMS = ("OpenAI", "Anthropic", "Gemini")
MESSAGES = ({"role": "system", "content": "Consigne"}, {"role": "user", "content": "Question"})


def page():
    import streamlit as st
    from nurtureai.interface.cle_fournisseur import afficher_reglage_groq
    from nurtureai.interface.assistant import afficher_assistant, afficher_preparation_rendez_vous

    afficher_reglage_groq()
    afficher_assistant()
    if "fiche" in st.session_state:
        afficher_preparation_rendez_vous(st.session_state.fiche, activer_groq=True, activer_fidelite_groq=True)


def simuler(monkeypatch, nom, sorties):
    appels = []
    service = api.SERVICES[nom]

    def requete(methode, url, *, headers, json, **options):
        assert url.startswith(service.api + "/") and "fictive" not in url
        assert not options["follow_redirects"]
        assert any(v.endswith("fictive-" + nom) for v in headers.values())
        appels.append(methode)
        if methode == "GET":
            assert json is None and url.endswith("/models/" + service.principal)
            return httpx.Response(200, json={"id": service.principal, "name": "models/" + service.principal,
                                             "supportedGenerationMethods": ["generateContent"]})
        texte = next(sorties)
        if nom == "OpenAI":
            assert url.endswith("/responses") and json["store"] is False
            assert json["input"][0]["role"] == "system"
            contenu = {"status": "completed", "output": [{"type": "message", "content": [
                {"type": "output_text", "text": texte}]}]}
        elif nom == "Anthropic":
            assert url.endswith("/messages") and json["system"] and json["messages"][0]["role"] == "user"
            contenu = {"stop_reason": "end_turn", "content": [{"type": "text", "text": texte}]}
        else:
            assert url.endswith(":generateContent") and json["systemInstruction"]["parts"][0]["text"]
            assert json["contents"][0]["role"] == "user"
            contenu = {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": texte}]}}]}
        return httpx.Response(200, json=contenu)

    monkeypatch.setattr(httpx, "request", requete)
    return appels


@pytest.mark.parametrize("nom", NOMS)
def test_parcours(monkeypatch, nom):
    appels = simuler(monkeypatch, nom, iter([
        "GENERAL_INFORMATION",
        json.dumps({"faits": [{"texte": "Information fictive.", "phrases": ["P1"]}], "manques": []}),
        json.dumps({"verdicts": {"A1": "etayee"}, "couverture": "complete", "manques": []}),
        "PREPARATION_AUTORISEE", json.dumps({"questions": ["Question fictive ?"]}), "FIDELE",
    ]))
    app = AppTest.from_function(page)
    fiche = Appointment(journey_id=str(uuid4()), notes="Sujet fictif.")
    app.session_state["fiche"] = fiche
    app.session_state["groq_cle_personnelle"] = "autre"
    app.run()
    app.radio(key="ia_fournisseur").set_value(nom).run()
    app.chat_input[0].set_value("Quelle différence entre SA et SG ?").run()
    def envoyer():
        next(b for b in app.button if b.label == "Autoriser et envoyer à " + api.LIBELLES[nom]).click().run()
    envoyer()
    assert not appels and app.error
    cle = nom.lower()
    champ = app.text_input(key=cle + "_saisie_cle")
    assert champ.proto.type == champ.proto.PASSWORD
    champ.set_value("fictive-" + nom)
    app.button(key=cle + "_utiliser").click().run()
    assert appels == ["GET"] and not app.text_input(key=cle + "_saisie_cle").value
    envoyer()
    assert not app.exception
    assert app.session_state["assistant_resultat"]["statut"] == "references_controlees"
    app.checkbox(key="preparation_rdv_notes_" + fiche.id).check().run()
    app.button(key="preparation_rdv_preparer_" + fiche.id).click().run()
    app.checkbox(key="preparation_rdv_autorisation_" + fiche.id).check().run()
    app.button(key="preparation_rdv_proposer_" + fiche.id).click().run()
    assert not app.exception and appels == ["GET"] + ["POST"] * 6
    assert app.session_state["preparation_rdv_resultat_" + fiche.id]["questions"] == ("Question fictive ?",)
    app.radio(key="ia_fournisseur").set_value("Groq").run()
    assert "assistant_resultat" not in app.session_state and "assistant_apercu" not in app.session_state
    assert "preparation_rdv_apercu_" + fiche.id not in app.session_state
    assert app.session_state[cle + "_cle_personnelle"] == "fictive-" + nom
    app.button(key="ia_retirer_tout").click().run()
    assert not app.exception
    for n in api.SERVICES:
        assert n.lower() + "_cle_personnelle" not in app.session_state


@pytest.mark.parametrize("nom", NOMS)
@pytest.mark.parametrize("code,motif", [(401, "refusée"), (404, "Modèle"), (429, "Quota"),
                                         (503, "indisponible"), (200, "illisible"), (0, "Délai")])
def test_erreurs(monkeypatch, nom, code, motif):
    appels = []
    def erreur(*args, **kwargs):
        appels.append(args)
        if not code:
            raise httpx.ReadTimeout("secret")
        return httpx.Response(code, text="secret", headers={"retry-after": "9"})
    monkeypatch.setattr(httpx, "request", erreur)
    modele = api.SERVICES[nom].principal
    quotas = {}
    with suivre_quota(quotas):
        with pytest.raises((api.ErreurService, api.CleGroqRefusee), match=motif) as exc:
            api.generer(nom, MESSAGES, cle_api="secret", modele=modele)
        assert "secret" not in str(exc.value)
        if code == 429:
            with pytest.raises(api.ErreurService, match="Quota"):
                api.generer(nom, MESSAGES, cle_api="secret", modele=modele)
    assert len(appels) == 1


@pytest.mark.parametrize("nom", NOMS)
def test_refus_preserve_cle_et_retrait_individuel(monkeypatch, nom):
    appels = []
    def refuser(*args, **kwargs):
        appels.append(args)
        return httpx.Response(403, text="detail-prive")
    monkeypatch.setattr(httpx, "request", refuser)
    app = AppTest.from_function(page)
    prefixe = nom.lower()
    app.session_state[prefixe + "_cle_personnelle"] = "ancienne"
    app.session_state["groq_cle_personnelle"] = "independante"
    app.run()
    app.radio(key="ia_fournisseur").set_value(nom).run()
    for cle, nombre in [("gsk_fictive", 0), ("refusee", 1)]:
        app.text_input(key=prefixe + "_saisie_cle").set_value(cle)
        app.button(key=prefixe + "_utiliser").click().run()
        assert len(appels) == nombre and not app.exception
        assert "detail-prive" not in app.error[0].value
        assert app.session_state[prefixe + "_cle_personnelle"] == "ancienne"
    app.button(key=prefixe + "_retirer").click().run()
    assert prefixe + "_cle_personnelle" not in app.session_state
    assert app.session_state["groq_cle_personnelle"] == "independante"


@pytest.mark.parametrize("nom,corps", [
    ("OpenAI", {"status": "incomplete"}),
    ("Anthropic", {"stop_reason": "max_tokens"}),
    ("Gemini", {"candidates": [{"finishReason": "MAX_TOKENS"}]}),
])
def test_interruption(monkeypatch, nom, corps):
    monkeypatch.setattr(httpx, "request", lambda *a, **k: httpx.Response(200, json=corps))
    with pytest.raises(api.GenerationGroqInterrompue):
        api.generer(nom, MESSAGES, cle_api="fictive", modele=api.SERVICES[nom].principal)


def test_tableau_quotas_et_modeles():
    from nurtureai.assistant.quota_groq import enregistrer
    for service in api.SERVICES.values():
        assert len(service.modeles) >= 2
    releves = {}
    with suivre_quota(releves):
        enregistrer(api.SERVICES["Anthropic"].principal, {
            "anthropic-ratelimit-requests-limit": "100",
            "anthropic-ratelimit-requests-remaining": "72",
        })
    app = AppTest.from_function(page)
    app.session_state["anthropic_quotas"] = releves
    app.run()
    app.radio(key="ia_fournisseur").set_value("Anthropic").run()
    assert any("| 100 | 28 | 72 |" in m.value and "| — | — | — |" in m.value for m in app.markdown)
    titre = "| Fournisseur | Clé personnelle |"
    assert not any(titre in m.value for m in app.sidebar.markdown)
    app.toggle(key="ia_afficher_cles").set_value(True).run()
    tableau = app.sidebar.markdown[-1].value
    assert titre in tableau and all(n in tableau for n in api.LIBELLES.values())
    app.toggle(key="ia_afficher_cles").set_value(False).run()
    assert not any(titre in m.value for m in app.sidebar.markdown)


def test_conversation_directe(monkeypatch):
    from nurtureai.assistant import assistant_groq
    appels = []
    def simuler(messages, **options):
        appels.append(messages)
        return ("GENERAL_INFORMATION",
                json.dumps({"faits": [{"texte": "Texte fictif.", "phrases": ["P1"]}], "manques": []}),
                json.dumps({"verdicts": {"A1": "etayee"}, "couverture": "complete", "manques": []})
                )[(len(appels)-1) % 3]
    monkeypatch.setattr(assistant_groq, "generer_reponse_groq", simuler)
    app = AppTest.from_function(page)
    app.session_state["groq_cle_personnelle"] = "fictive"
    app.run()
    app.chat_input[0].set_value("Que signifient les SA ?").run()
    app.toggle(key="assistant_direct").set_value(True).run()
    assert not appels
    app.chat_input[0].set_value("Que signifient les SA ? Exemple fictif Zéphyr").run()
    app.run()
    assert len(appels) == 3 and not app.exception
    app.chat_input[0].set_value("Et en SG ?").run()
    assert len(appels) == 6 and "Zéphyr" not in str(appels[3:])
    assert "SA et SG" in appels[3][1]["content"]
    next(b for b in app.button if b.label == "Nouvelle conversation").click().run()
    app.chat_input[0].set_value("Et en SG ?").run()
    assert app.info and len(appels) == 6
    app.chat_input[0].set_value("C’est une urgence médicale pour moi.").run()
    assert app.warning and len(appels) == 6
    app.radio(key="ia_fournisseur").set_value("Gemini").run()
    assert not app.toggle(key="assistant_direct").value and not app.exception
