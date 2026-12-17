from datetime import date, datetime, time, timedelta, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo
import re

import pytest
from streamlit.testing.v1 import AppTest

from nurtureai.modeles import Appointment, UserProfile
from nurtureai.rappels import courriel as service
from nurtureai.rappels.calendrier import echeance, planifier, conseil

PARIS = ZoneInfo("Europe/Paris")
MAIL = "essai@example.invalid"


@pytest.mark.parametrize("jour,heure,debut,fin,utc", [
    ("2026-03-29", 2, 0, 0, 1),
    ("2026-10-25", 2, 0, 0, 0),
    ("2026-12-17", 6, 21, 8, 7),
    ("2026-12-17", 12, 12, 14, 13),
    ("2026-12-17", 22, 21, 8, None),
])
def test_horaires(jour, heure, debut, fin, utc):
    instant = echeance(date.fromisoformat(jour), 0, time(heure), PARIS, time(debut), time(fin))
    assert (instant.hour if instant else None) == utc


def exemple(jour):
    profil = UserProfile().demarrer_parcours("conception", jour)
    fiche = Appointment(journey_id=profil.active_journey_id, date=jour, notes="Confidentiel")
    return profil.ajouter_rendez_vous(fiche), fiche


def test_fiches():
    maintenant = datetime(2026, 12, 17, 12, tzinfo=timezone.utc)
    profil, fiche = exemple(maintenant.date())
    profil = profil.ajouter_rendez_vous(Appointment(journey_id=fiche.journey_id, notes="Sans date"))
    def calcul(p):
        return list(planifier(p, maintenant, "Europe/Paris", 1, time(22), time(21), time(8)))
    assert calcul(profil) == [(fiche, maintenant - timedelta(hours=5))]
    assert "questions" in conseil(fiche)
    assert not calcul(profil.supprimer_rendez_vous(fiche.id))
    assert not calcul(profil.terminer_parcours_actif(maintenant.date()))


@pytest.fixture
def serveur(monkeypatch, tmp_path):
    for k in ("SMTP", "COMPTE", "SECRET", "BASE"):
        monkeypatch.setenv("RAPPELS_" + k, str(tmp_path / "file.db") if k == "BASE" else "test")
    boite = []
    horloge = [1800000000]
    monkeypatch.setattr(service, "time", SimpleNamespace(time=lambda: horloge[0]))
    monkeypatch.setattr(service, "envoyer", lambda mail, texte: boite.append((mail, texte)))
    return boite, horloge


def verifier(boite):
    service.demander(MAIL)
    code = re.search(r"\d{8}", boite[-1][1])[0]
    assert not service.verifier(MAIL, "faux")
    jeton = service.verifier(MAIL, code)
    assert jeton and not service.verifier(MAIL, code)
    return jeton


def test_deplacement_reprise_et_suppression(serveur):
    boite, t = serveur
    jeton = verifier(boite)
    with pytest.raises(ValueError):
        service.programmer("invalide", [("a", t[0]+1)])
    service.programmer(jeton, [("a", t[0]+1)])
    service.programmer(jeton, [("b", t[0]+10)])
    t[0] += 2
    service.traiter()
    assert len(boite) == 1
    t[0] += 10
    service.traiter()
    service.traiter()
    assert len(boite) == 2 and "rappel" in boite[-1][1]
    assert not any(m in boite[-1][1] for m in ("grossesse", "Confidentiel", "conception"))
    service.programmer(jeton, [("c", t[0]+10)])
    nouveau = verifier(boite)
    t[0] += 20
    service.traiter()
    assert len(boite) == 3
    service.supprimer(nouveau)
    with service.transaction() as (db,_):
        for table in ("codes", "abonnements", "file"):
            assert not db.execute("SELECT * FROM " + table).fetchall()


def test_expiration_et_panne(serveur, monkeypatch):
    boite, t = serveur
    jeton = verifier(boite)
    service.programmer(jeton, [("a", t[0]+10), ("b", t[0]+400)])
    t[0] += 410
    def panne(*args):
        raise OSError()
    monkeypatch.setattr(service, "envoyer", panne)
    service.traiter()
    service.traiter()
    with service.transaction() as (db,_):
        assert set(db.execute("SELECT etat FROM file")) == {("expiré",), ("échec",)}


def page():
    import streamlit as st
    from nurtureai.interface.notifications import afficher_notifications
    with st.sidebar:
        afficher_notifications()


def test_interface(serveur):
    boite, t = serveur
    t[0] = int(datetime.now(timezone.utc).timestamp())
    app = AppTest.from_function(page)
    app.session_state["profil"] = exemple(datetime.now(PARIS).date()+timedelta(days=3))[0]
    app.run()
    assert not app.exception and not boite
    assert not app.toggle(key="notif_actif").value
    app.toggle(key="notif_conseils").set_value(True).run()
    app.text_input(key="notif_mail").set_value(MAIL)
    def clic(libelle):
        next(b for b in app.button if b.label == libelle).click().run()
        assert not app.exception
    clic("Recevoir un code")
    app.text_input(key="notif_code").set_value(re.search(r"\d{8}", boite[-1][1])[0])
    clic("Vérifier et annuler les anciens rappels")
    assert "notif_plan" not in app.session_state
    clic("Programmer les rappels par courriel")
    assert app.session_state["notif_plan"]
    clic("Me désabonner et supprimer mon adresse")
    assert "notif_jeton" not in app.session_state


def test_restauration_revoque_sans_reactiver(serveur):
    boite, t = serveur
    jeton = verifier(boite)
    service.programmer(jeton, [("ref", t[0]+300)])
    def restaurer():
        import streamlit as st
        from nurtureai.interface.etat_session import remplacer_profil_session
        from nurtureai.modeles import UserProfile
        remplacer_profil_session(UserProfile())
    app = AppTest.from_function(restaurer)
    app.session_state["notif_jeton"] = jeton
    app.session_state["notif_plan"] = [("ref", t[0]+300)]
    app.run()
    assert not app.exception and "notif_plan" not in app.session_state
    assert service.bilan(jeton) is None


def test_code_et_file_expirent(serveur):
    boite, t = serveur
    service.demander(MAIL)
    code = re.search(r"\d{8}", boite[-1][1])[0]
    with pytest.raises(ValueError):
        service.demander(MAIL)
    t[0] += 601
    assert not service.verifier(MAIL, code)
    jeton = verifier(boite)
    assert service.bilan(jeton) == (False, [])
    service.traiter()
    assert service.bilan(jeton) == (True, [])
    t[0] += 1801
    assert service.bilan(jeton) is None


def test_notification_lue_et_sans_service(monkeypatch):
    monkeypatch.delenv("RAPPELS_BASE", raising=False)
    app = AppTest.from_function(page)
    app.session_state["profil"] = exemple(datetime.now(PARIS).date())[0]
    app.run()
    assert any("indisponibles" in c.value for c in app.caption)
    app.time_input(key="notif_debut").set_value(time(8)).run()
    app.toggle(key="notif_actif").set_value(True).run()
    next(b for b in app.button if b.label == "Marquer comme lu").click().run()
    assert not app.exception
    assert not any(b.label == "Marquer comme lu" for b in app.button)
