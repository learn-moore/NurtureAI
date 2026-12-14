import json

import pytest

from laboratoires import essai_chaine_documentaire as essai
from laboratoires.chaine_documentaire import executer


@pytest.fixture(scope="module")
def base():
    return essai.preparer(essai.lire("essais/cas_enrichissement_corpus.json")["COR-06"], "Titres adaptés")[0]


@pytest.mark.parametrize("ident, statut, verifications", [
    ("CTX-20", "complete", 3), ("CTX-21", "complete", 2),
    ("CTX-28", "information_insuffisante", 0), ("CTX-29", "information_insuffisante", 0),
    ("PART-1", "partielle", 2), ("PART-2", "partielle", 1),
])
def test_parcours_nominal(base, ident, statut, verifications):
    r = essai.simulation(base, ident)
    assert r["apres"]["statut"] == statut
    assert r["apres"]["reponse"] == r["avant"]["reponse"]
    assert r["apres"]["sources"] == r["avant"]["sources"]
    assert len(r["mesures"]["generation"]) == 1
    assert len(r["mesures"]["verification"]) == len(r["controles"]) == verifications
    assert r["duree"] >= r["recherche"] + sum(map(sum, r["mesures"].values()))


@pytest.mark.parametrize("scenario, conserve, retire", [
    ("inversion", "conception_consultation_objectif", "grossesse_definitions_sa_sg"),
    ("ajout", "habitudes_tabac_aide_distance", "nutrition_guide_institutionnel"),
])
def test_retrait_du_volet_entier_et_des_sources(base, scenario, conserve, retire):
    r = essai.simulation(base, essai.SCENARIOS[scenario], scenario)
    assert r["avant"]["statut"] == "complete"
    assert r["apres"]["statut"] == "partielle"
    assert [s["id"] for s in r["apres"]["sources"]] == [conserve]
    assert retire in r["avant"]["reponse"]
    assert retire not in r["apres"]["reponse"]
    assert "pas pu être confirmé" in r["apres"]["reponse"]
    for fait in r["avant"]["volets"]["guide" if scenario == "ajout" else "sg"]:
        assert fait["texte"] not in r["apres"]["reponse"]


@pytest.mark.parametrize("scenario, statut, g, v", [
    ("sms", "rejetee", 1, 1),
    ("citation", "sortie_invalide", 2, 0),
    ("panne", "verification_indisponible", 1, 2),
    ("verdict-invalide", "verification_indisponible", 1, 1),
])
def test_aucune_fuite_apres_echec(base, scenario, statut, g, v):
    r = essai.simulation(base, essai.SCENARIOS[scenario], scenario)
    assert r["apres"]["statut"] == statut
    assert r["apres"]["sources"] == ()
    assert len(r["mesures"]["generation"]) == g
    assert len(r["mesures"]["verification"]) == v
    for faits in (r["avant"]["volets"] or {}).values():
        for fait in faits:
            assert fait["texte"] not in r["apres"]["reponse"]


def test_correction_avant_verification(base):
    r = essai.simulation(base, "PART-2", "correction")
    assert len(r["mesures"]["generation"]) == 2
    assert len(r["mesures"]["verification"]) == 1
    assert r["apres"]["statut"] == "partielle"
    assert "P0" not in json.dumps(r["apres"])


def test_panne_generation(base):
    def panne(_):
        raise TimeoutError

    r = executer(essai.questions()["CTX-20"], essai.VOLETS["CTX-20"], base, panne,
                 lambda _: pytest.fail("Vérification inattendue"))
    assert r["avant"] is None
    assert r["apres"]["statut"] == "generation_indisponible"
    assert r["apres"]["sources"] == ()
    assert len(r["mesures"]["generation"]) == 1


def test_sans_contexte(base):
    def interdit(_):
        pytest.fail("Appel inattendu")

    r = executer("xyzzy", {"a": "Sujet"}, base, interdit, interdit)
    assert r["apres"]["statut"] == "sans_contexte"
    assert r["mesures"] == {"generation": [], "verification": []}
