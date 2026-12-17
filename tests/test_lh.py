import json
from dataclasses import replace
from datetime import date, datetime, timedelta

import pytest
from streamlit.testing.v1 import AppTest

from nurtureai.modeles import ConceptionJourney, UserProfile
from nurtureai.stockage.persistance import exporter_profil, importer_profil
from nurtureai.suivi.lh import JournalLH, ObservationLH, PARIS, position

J1 = date(2026, 6, 1)
REP = ConceptionJourney(J1, cycle_regularity="regular")


def profil():
    return UserProfile().demarrer_parcours("conception", J1).renseigner_reperes_actifs(REP)


@pytest.mark.parametrize("jour,attendu", [(8, "avant"), (9, "pendant"), (12, "pendant"),
                                          (14, "pendant"), (15, "après"), (29, None)])
def test_comparaison(jour, attendu):
    t = ObservationLH(J1.replace(day=jour), "Positif")
    assert position(t, REP) == attendu
    for resultat in ("Négatif", "Invalide", "Incertain"):
        assert position(replace(t, resultat=resultat), REP) is None
    for regularite in ("irregular", "unknown"):
        assert position(t, replace(REP, cycle_regularity=regularite)) is None
    assert position(t, replace(REP, average_cycle_length=19)) is None


def test_cycle_et_migration():
    p = profil()
    assert json.loads(exporter_profil(p))["schema_version"] == 4
    p = importer_profil(exporter_profil(p))
    j = JournalLH().definir_debut(J1)
    t = ObservationLH(J1, "Positif", "08:00", j.cycles[0].id)
    assert j.enregistrer(t).enregistrer(t).tests == (t,)
    j = j.enregistrer(t).enregistrer(ObservationLH(J1, "Négatif", "17:15", t.cycle_id))
    assert j.par_jour()[J1] == ["08:00 · Positif", "17:15 · Négatif"]
    p = replace(p, journeys=(replace(p.journeys[0], journal_lh=j),))
    texte = exporter_profil(p)
    assert json.loads(texte)["schema_version"] == 5
    assert importer_profil(texte) == p
    autre = replace(REP, last_period_date=J1.replace(day=28))
    correction = p.renseigner_reperes_actifs(autre).journeys[0].journal_lh
    assert correction.cycles[0].id == t.cycle_id
    assert all(x.cycle_id is None and x.jour == J1 for x in correction.tests)
    suite = p.renseigner_reperes_actifs(autre, nouveau_cycle=True)
    historique = suite.journeys[0].journal_lh
    assert historique.par_jour(actif=True) == {}
    assert historique.tests == j.tests
    assert importer_profil(exporter_profil(suite)) == suite
    assert not p.changer_parcours("pregnancy", J1).journeys[-1].journal_lh.tests
    for cle, valeur in (("id", "x"), ("heure", "26:01"), ("resultat", "Oui"), ("cycle_id", p.id)):
        objet = json.loads(texte)
        objet["profil"]["journeys"][0]["journal_lh"]["tests"][0][cle] = valeur
        with pytest.raises(ValueError):
            importer_profil(json.dumps(objet))


def test_sans_cycle():
    with pytest.raises(ValueError):
        ObservationLH(datetime.now(PARIS).date() + timedelta(days=1), "Positif")
    p = UserProfile().demarrer_parcours("conception", J1)
    t = ObservationLH(J1, "Incertain")
    p = replace(p, journeys=(replace(p.journeys[0], journal_lh=JournalLH(tests=(t,))),))
    assert importer_profil(exporter_profil(p)).renseigner_reperes_actifs(REP).journeys[0].journal_lh.tests == (t,)


def test_interface_lh(monkeypatch):
    from nurtureai.stockage import stockage_navigateur

    def stockage(*args, **kwargs):
        return {"lecture": "ok", "texte": "", "erreur_operation": None}

    monkeypatch.setattr(stockage_navigateur, "afficher_stockage_navigateur", stockage)
    monkeypatch.setattr(stockage_navigateur, "lire_sauvegarde_initiale", stockage)
    app = AppTest.from_file("../app.py", default_timeout=10).switch_page("ecrans/mon_suivi.py").run()
    p = profil()
    app.session_state["profil"] = p
    app.run()
    cle = f"lh_{p.active_journey_id}_0"
    app.date_input(key=cle+"_jour").set_value(J1.replace(day=12))
    app.radio(key=cle+"_resultat").set_value("Positif")
    next(b for b in app.button if b.label == "Enregistrer le test").click().run()
    assert not app.exception
    t, = app.session_state["profil"].journeys[0].journal_lh.tests
    app.toggle(key="conception_diagramme_simulation").set_value(True).run()
    assert any("pendant la période" in c.value for c in app.caption)
    assert "Tests LH" in app.get("plotly_chart")[0].proto.spec
    app.radio(key=f"lh_{p.active_journey_id}_{t.id}_resultat").set_value("Négatif")
    next(b for b in app.button if b.label == "Modifier le test").click().run()
    assert app.session_state["profil"].journeys[0].journal_lh.tests == (replace(t, resultat="Négatif"),)
    assert not any("pendant la période" in c.value for c in app.caption)
    app.switch_page("ecrans/page_calendrier.py").run()
    assert not app.exception
    app.date_input(key="calendrier_mois").set_value(J1).run()
    assert "LH 1" in app.get("plotly_chart")[0].proto.spec
    app.switch_page("ecrans/mon_suivi.py").run()
    app.button(key="supprimer_lh_"+t.id).click().run()
    assert not app.exception
    assert not app.session_state["profil"].journeys[0].journal_lh.tests
