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
