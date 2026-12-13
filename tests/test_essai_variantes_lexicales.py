from copy import deepcopy

import pytest

from laboratoires import essai_variantes_lexicales as labo


@pytest.fixture
def jeu():
    lot = labo.lire("essais/cas_enrichissement_corpus.json")["COR-06"]
    return labo.preparer(lot, "Titres adaptés")


def test_comparaison_sans_perte(jeu):
    base, cas = jeu
    avant = deepcopy(base)
    assert len(cas) == len({c["id"] for c in cas}) == 60
    assert sum(bool(c["attendu"]) for c in cas) == 45
    reference = labo.mesurer(cas, base, set())
    for regles in labo.REGLES.values():
        essais = labo.mesurer(cas, base, regles)
        assert all(r["trouves"] <= essais[k]["trouves"] for k, r in reference.items())
    assert base == avant


def test_bilan_et_intrus(jeu):
    base, cas = jeu
    essais = labo.mesurer(cas, base, labo.REGLES["Ensemble"])
    assert sum(r["complet"] for r in essais.values()) == 45
    assert sum(r["premier"] for r in essais.values()) == 40
    assert sum(r["hors"] for r in essais.values()) == 13
    assert [k for k, r in essais.items() if r["intrus"]] == ["REF-08"]
    assert essais["REF-01"]["resultats"][2]["passage"]["id"] == "nutrition_mise_au_froid_decongelation"
    assert "sa" not in essais["REF-08"]["resultats"][2]["mots_communs"]


@pytest.mark.parametrize("question", ["SA", "sa", "SG", "12sa", "SA ou SG ?", "12 sa en sg"])
def test_sigles_courts(jeu, question):
    base, _ = jeu
    resultats = labo.classer(question, base, labo.REGLES["Ensemble"])
    assert resultats[0]["passage"]["id"] == "grossesse_definitions_sa_sg"
    assert "aménorrhée" in resultats[0]["passage"]["title"]


def test_formes_et_mots_faibles(jeu):
    base, _ = jeu
    assert labo.normaliser("réfrigérées aménorrhée", {"formes"}, {"réfrigérer"}) == "réfrigérer aménorrhée"
    assert not labo.classer("combien de temps", base, {"poids"})
