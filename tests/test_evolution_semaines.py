"""V2X-10 · Continuité, datation, axes et ordres de grandeur du lot D."""
import json
from datetime import date

import pytest
from streamlit.testing.v1 import AppTest

from nurtureai.modeles import PregnancyJourney
from nurtureai.suivi.evolution_semaines import charger_serie_candidate, situer_semaine
from nurtureai.suivi.timeline import calculer_jours_sa_timeline


def test_continuite_et_borne_sans_extrapolation():
    serie = charger_serie_candidate()
    for jour in range(295):
        fiche = situer_semaine(serie, jour)
        assert fiche["week_sa"] == jour // 7
        assert (fiche["measure"] is not None) == (42 <= jour < 294)
    for jour in (None, 295, 300, 365):
        assert situer_semaine(serie, jour) is None
    for jour in (-1, True, 7.5):
        with pytest.raises(ValueError):
            situer_semaine(serie, jour)


@pytest.mark.parametrize("terme,sa", [(280, 40), (287, 41), (None, None)])
def test_convention_dpa_preservee(terme, sa):
    dpa = date(2026, 12, 16)
    reperes = PregnancyJourney(dating_method="due_date", estimated_due_date=dpa,
                               term_reference_days=terme,
                               dating_rule_version="sa-reference-v1" if terme else None)
    fiche = situer_semaine(charger_serie_candidate(), calculer_jours_sa_timeline(reperes, dpa))
    assert (fiche["week_sa"] if fiche else None) == sa


@pytest.mark.parametrize("erreur", ["trou", "doublon", "source", "objet", "axe", "precoce", "borne"])
def test_rejet_donnees_incoherentes(tmp_path, erreur):
    serie = charger_serie_candidate()
    fiches = serie["fiches"]
    if erreur == "trou":
        fiches.pop(9)
    elif erreur == "doublon":
        fiches[7]["week_sa"] = 6
    elif erreur == "source":
        fiches[10]["reference"] = "inconnue"
    elif erreur == "objet":
        fiches[30]["measure"]["comparison"]["mm"] = 40
    elif erreur == "axe":
        fiches[20]["measure"]["axis"] = "tete_fesses"
    else:
        fiches[3 if erreur == "precoce" else 42]["measure"] = fiches[6]["measure"]
    chemin = tmp_path / "serie.json"
    chemin.write_text(json.dumps(serie))
    with pytest.raises(ValueError):
        charger_serie_candidate(chemin)


def test_apercu_semaines():
    app = AppTest.from_file("../nurtureai/interface/evolution_semaines.py").run()
    assert not app.exception and not app.metric
    for sa, longueur in [(6, "4 mm"), (9, "23 mm"), (19, "15,5 cm"), (20, "25,5 cm"),
                         (32, "42,5 cm"), (41, "51,5 cm"), (42, None)]:
        app.selectbox[0].set_value(sa).run()
        assert not app.exception
        if longueur:
            assert app.metric[0].value == "≈ " + longueur
            assert ("tête-fesses" if sa < 20 else "tête-talons") in app.metric[0].label
        else:
            assert not app.metric


def test_43_illustrations_et_navigation():
    from xml.etree import ElementTree
    from nurtureai.suivi.evolution_semaines import ILLUSTRATIONS

    serie = charger_serie_candidate()
    semaines = list(range(43))
    assert [f["week_sa"] for f in serie["fiches"] if "illustration" in f] == semaines
    app = AppTest.from_file("../nurtureai/interface/evolution_semaines.py").run()
    assert not app.toggle
    assert app.selectbox[0].options == [f"{n} SA" for n in semaines]
    for sa in semaines:
        image = serie["fiches"][sa]["illustration"]
        svg = ElementTree.parse(ILLUSTRATIONS / image["file"]).getroot()
        assert svg.attrib["viewBox"] == "0 0 800 360"
        assert svg.findtext("{*}title")
        app.selectbox[0].set_value(sa).run()
        assert not app.exception and len(app.get("image")) == 1
        assert image["caption"] in [c.value for c in app.caption]
        assert bool(app.metric) == (6 <= sa <= 41)
        if 6 <= sa <= 41:
            objet = serie["fiches"][sa]["measure"]["comparison"]["object"]
            assert any(objet in m.value for m in app.markdown)
        assert any("24 et 25 SA" in message.value for message in app.info) == (sa in (24, 25))


@pytest.mark.parametrize("champ,valeur", [("file", "../autre.svg"), ("file", "sa-6.svg"), ("caption", "")])
def test_illustration_invalide(tmp_path, champ, valeur):
    serie = charger_serie_candidate()
    serie["fiches"][3]["illustration"][champ] = valeur
    chemin = tmp_path / "serie.json"
    chemin.write_text(json.dumps(serie))
    with pytest.raises(ValueError):
        charger_serie_candidate(chemin)


def test_identite_limitee_a_apercu_et_focus_32_sa():
    from xml.etree import ElementTree
    from nurtureai.interface.evolution_semaines import IDENTITE

    for nom in ("sources", "suivi", "motif-bandeau", "nurtureai-horizontal-fond-sombre"):
        svg = ElementTree.parse(IDENTITE / f"{nom}.svg").getroot()
        assert svg.attrib["viewBox"]
        assert not svg.findall(".//{*}script")
    app = AppTest.from_file("../nurtureai/interface/evolution_semaines.py").run()
    app.selectbox[0].set_value(32).run()
    assert not app.exception
    assert any("médaillon" in c.value for c in app.caption)
    assert app.metric[0].value == "≈ 42,5 cm"
    assert len(app.get("html")) >= 3


def test_navigation_entre_fiches_illustrees_et_bornes():
    app = AppTest.from_file("../nurtureai/interface/evolution_semaines.py").run()
    assert app.button[0].disabled and app.selectbox[0].value == 0
    app.selectbox[0].set_value(41).run()
    app.button[1].click().run()
    assert app.button[1].disabled and app.selectbox[0].value == 42
    app.button[0].click().run()
    assert app.selectbox[0].value == 41 and not app.exception


def test_fiche_sans_illustration(tmp_path):
    serie = charger_serie_candidate()
    del serie["fiches"][42]["illustration"]
    chemin = tmp_path / "serie.json"
    chemin.write_text(json.dumps(serie))
    with pytest.raises(ValueError, match="Illustration invalide à 42 SA"):
        charger_serie_candidate(chemin)


@pytest.mark.parametrize("cas,attendue", [
    ("libre", None), ("conception", None), ("archive", None), ("incomplet", 0), ("sans_terme", 0),
    ("regles", 23), ("dpa", 41), ("borne", 42), ("depasse", 0),
])
def test_guide_dans_application(cas, attendue, monkeypatch):
    from datetime import timedelta
    from nurtureai.modeles import UserProfile
    from nurtureai.stockage import stockage_navigateur

    monkeypatch.setattr(stockage_navigateur, "afficher_stockage_navigateur",
                        lambda *args, **kwargs: {"lecture": "ok", "texte": ""})

    profil = UserProfile()
    origine = date.today() - timedelta(days={"borne": 294, "depasse": 295}.get(cas, 164))
    if cas != "libre":
        profil = profil.demarrer_parcours("conception" if cas == "conception" else "pregnancy", origine)
    if cas == "archive":
        profil = profil.terminer_parcours_actif(date.today())
    if cas in ("regles", "borne", "depasse"):
        profil = profil.renseigner_reperes_actifs(
            PregnancyJourney(dating_method="last_period", last_period_date=origine))
    if cas in ("dpa", "sans_terme"):
        profil = profil.renseigner_reperes_actifs(PregnancyJourney(
            dating_method="due_date", estimated_due_date=date.today(),
            term_reference_days=287 if cas == "dpa" else None,
            dating_rule_version="sa-reference-v1" if cas == "dpa" else None))
    app = AppTest.from_file("../app.py").switch_page("ecrans/evolution.py")
    app.session_state["profil"] = profil
    app.run()
    assert not app.exception

    if attendue is None:
        assert "Accueil" in [x.value for x in app.header]
        assert not app.get("image")
        assert not any("semaine" in x.proto.label for x in app.get("page_link"))
        assert app.session_state["profil"] == profil
        return

    def select():
        return next(x for x in app.selectbox if x.key and x.key.startswith("evolution_sa_"))

    assert select().value == attendue
    if cas == "depasse":
        assert any("dépasse" in x.value for x in app.info)
    select().set_value(15).run()
    assert select().value == 15
    assert app.metric[0].value == "≈ 10 cm"
    assert any("Un dessous de verre carré" in m.value for m in app.markdown)
    retour = [b for b in app.button if b.label.startswith("Revenir à ma semaine")]
    assert bool(retour) == bool(attendue)
    if retour:
        retour[0].click().run()
        assert select().value == attendue
    assert not app.exception and app.session_state["profil"] == profil
