from types import SimpleNamespace

import httpx
import pytest
from streamlit.testing.v1 import AppTest

from nurtureai.assistant import generation_groq as groq, quota_groq as quota


def test_releves_isoles_et_entetes_limites(monkeypatch):
    monkeypatch.setattr(quota, "time", lambda: 100)
    etat = {}
    with quota.suivre_quota(etat):
        quota.enregistrer("m", {"retry-after": "4.2", "authorization": "secret",
                                "x-ratelimit-remaining-requests": "0"}, limite=True)
        assert quota.attente(etat, "m", "autre") == 5
        assert not quota.en_pause("autre")
        assert "secret" not in repr(etat)
        with quota.suivre_quota({}):
            assert not quota.en_pause("m")
        assert quota.en_pause("m")
    assert not quota.suivi_actif()
    assert not quota.en_pause("m")


@pytest.mark.parametrize("valeur", ["", "NaN", "-3", "inf", "inconnu"])
def test_delai_absent_ou_invalide(valeur):
    with quota.suivre_quota(etat := {}):
        quota.enregistrer("m", {"retry-after": valeur}, limite=True)
        assert quota.attente(etat, "m") == 60
        assert etat["m"]["estimation"]


def page():
    from nurtureai.interface.assistant import afficher_assistant
    from nurtureai.interface.cle_fournisseur import afficher_reglage_groq

    afficher_assistant()
    afficher_reglage_groq()


def test_quota_assistant_avec_client_groq_reel_et_transport_simule(monkeypatch):
    appels = []
    instant = [1000]
    monkeypatch.setattr(quota, "time", lambda: instant[0])
    client = groq.Groq

    def transport(requete):
        appels.append(requete.url.path)
        if len(appels) == 1:
            return httpx.Response(429, headers={"retry-after": "864", "x-ratelimit-limit-requests": "100",
                                                "x-ratelimit-remaining-requests": "0"},
                                  json={"error": {"message": "secret confidentiel"}})
        return httpx.Response(200, headers={"x-ratelimit-limit-tokens": "500", "x-ratelimit-remaining-tokens": "450"},
                              json={"choices": [{"finish_reason": "stop", "message": {
                                  "role": "assistant", "content": "PERSONAL_MEDICAL_SITUATION"}}]})

    def construire(**kwargs):
        return client(**kwargs, http_client=httpx.Client(transport=httpx.MockTransport(transport)))

    monkeypatch.setattr(groq, "Groq", construire)
    app = AppTest.from_function(page)
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "fictive"
    app.run()
    app.chat_input[0].set_value("Quelle différence entre SA et SG ?").run()

    def envoyer():
        next(b for b in app.button if b.label == "Autoriser et envoyer à Groq (GroqCloud)").click().run()
        assert not app.exception

    envoyer()
    assert len(appels) == 1
    assert any("14 min 24 s" in w.value for w in app.warning)
    assert any("| 100 | 100 | 0 |" in m.value for m in app.sidebar.markdown)
    assert "confidentiel" not in str(app.session_state["groq_quotas"])
    envoyer()
    assert len(appels) == 1
    instant[0] += 864
    app.run()
    assert len(appels) == 1
    envoyer()
    assert len(appels) == 2
    assert any("| 500 | 50 | 450 |" in m.value for m in app.sidebar.markdown)
    assert not any("Limite Groq" in w.value for w in app.warning)


def test_aucun_client_pendant_pause(monkeypatch):
    monkeypatch.setattr(groq, "Groq", lambda **kw: pytest.fail("Connexion inattendue"))
    with quota.suivre_quota({}):
        quota.enregistrer("m", {"retry-after": "30"}, limite=True)
        appel = groq.creer_appel_groq_rendez_vous(cle_api="fictive", modele="m")
        with pytest.raises(groq.GenerationIndisponible):
            appel(({"role": "user", "content": "test"},))


def test_retrait_et_changement_de_cle_effacent_le_releve(monkeypatch):
    from nurtureai.interface import cle_fournisseur

    monkeypatch.setattr(cle_fournisseur, "verifier_cle_groq", lambda cle: None)
    app = AppTest.from_function(page)
    app.session_state["groq_quotas"] = {"m": {"date": 1, "remaining_tokens": 8}}
    app.run()
    app.sidebar.text_input(key="groq_saisie_cle").set_value("cle-fictive")
    app.sidebar.button(key="groq_utiliser_cle").click().run()
    assert not app.exception
    assert not app.session_state["groq_quotas"]
    app.session_state["groq_quotas"] = {"m": {"date": 2, "remaining_tokens": 9}}
    app.sidebar.button(key="groq_retirer_cle").click().run()
    assert not app.exception
    assert not app.session_state["groq_quotas"]


def test_double_clic_sur_un_apercu_deja_traite(monkeypatch):
    from nurtureai.interface import assistant

    appels = []
    def traiter(apercu, **options):
        appels.append(apercu["id_envoi"])
        return dict(statut="references_controlees", reponse="Exemple", sources=())

    monkeypatch.setattr(assistant, "executer_apercu_assistant", traiter)
    app = AppTest.from_function(page)
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "fictive"
    app.run()
    for _ in range(2):
        app.chat_input[0].set_value("Quelle différence entre SA et SG ?").run()
        for clic in range(2):
            next(b for b in app.button if b.label == "Autoriser et envoyer à Groq (GroqCloud)").click().run()
            assert not app.exception
    assert len(set(appels)) == len(appels) == 2


def page_rdv():
    import streamlit as st
    from nurtureai.interface.assistant import afficher_preparation_rendez_vous

    afficher_preparation_rendez_vous(st.session_state["fiche"], activer_groq=True)


def test_pause_commune_protege_la_preparation_rdv(monkeypatch):
    from uuid import uuid4
    from nurtureai.interface.assistant import MODELE
    from nurtureai.modeles import Appointment

    fiche = Appointment(journey_id=str(uuid4()), notes="Notes fictives")
    app = AppTest.from_function(page_rdv)
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "fictive"
    app.session_state["fiche"] = fiche
    app.session_state["groq_quotas"] = {MODELE: {"date": 1, "reprise": quota.time() + 180}}
    monkeypatch.setattr(groq, "generer_reponse_groq", lambda *a, **k: pytest.fail("Appel pendant la pause"))
    app.run()
    app.checkbox(key=f"preparation_rdv_notes_{fiche.id}").check().run()
    app.button(key=f"preparation_rdv_preparer_{fiche.id}").click().run()
    app.checkbox(key=f"preparation_rdv_autorisation_{fiche.id}").check().run()
    app.button(key=f"preparation_rdv_proposer_{fiche.id}").click().run()
    assert not app.exception
    assert any("Limite Groq" in w.value for w in app.warning)
    assert app.session_state["fiche"] == fiche
