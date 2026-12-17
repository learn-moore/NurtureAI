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


def test_jeu_independant_sans_recouvrement(jeu):
    base, historiques = jeu
    cas = labo.jeu_independant(base, historiques)
    assert len(cas) == 30
    assert sum(c["attendu"] is None for c in cas) == 6
    assert sum(isinstance(c["attendu"], list) for c in cas) == 2
    with pytest.raises(ValueError, match="Doublon"):
        labo.jeu_independant(base, [dict(cas[0], id="autre")])


def test_mesure_independante_regles_figees(jeu):
    base, historiques = jeu
    cas = labo.jeu_independant(base, historiques)
    mesures = {nom: labo.mesurer(cas, base, regles) for nom, regles in labo.REGLES.items()}
    for nom, valeurs in (("Actuel", (22, 18, 11, 6)), ("Formes", (22, 17, 11, 6)),
                         ("Sigles", (22, 19, 10, 6)), ("Poids", (22, 18, 11, 6)),
                         ("Ensemble", (23, 19, 10, 5))):
        assert tuple(sum(r[k] for r in mesures[nom].values())
                     for k in ("complet", "premier", "intrus", "hors")) == valeurs
    pertes = {k for k, r in mesures["Actuel"].items()
              if r["trouves"] - mesures["Ensemble"][k]["trouves"]}
    assert pertes == {"IND-06"}
    assert not mesures["Poids"]["IND-17"]["complet"]
    assert mesures["Ensemble"]["IND-17"]["complet"]


def test_classement_contextuel_sur_90_questions(jeu):
    base, historiques = jeu
    cas = historiques + labo.jeu_independant(base, historiques)
    assert len(cas) == len({c["id"] for c in cas}) == 90
    combine = labo.mesurer(cas, base, labo.CONTEXTES["Combiné"])
    for regles in (set(), labo.REGLES["Ensemble"]):
        reference = labo.mesurer(cas, base, regles)
        for cle, ligne in reference.items():
            assert ligne["trouves"] <= combine[cle]["trouves"], cle
            assert not ligne["premier"] or combine[cle]["premier"], cle
    assert sum(r["complet"] for r in combine.values()) == 69
    assert sum(r["premier"] for r in combine.values()) == 63
    assert sum(r["hors"] for r in combine.values()) == 17
    assert {k for k, r in combine.items() if r["intrus"]} == {"REF-08", "IND-02", "IND-25", "IND-27"}
    assert combine["IND-06"]["premier"] and combine["IND-17"]["premier"]
    assert not combine["IND-28"]["resultats"]


@pytest.mark.parametrize("question", ["valeur en sa", "sa ou sg", "12 sa en sg", "16sa", "SA", "SG"])
def test_contexte_datation(jeu, question):
    base, _ = jeu
    resultats = labo.classer(question, base, labo.CONTEXTES["Combiné"])
    assert resultats[0]["passage"]["id"] == "grossesse_definitions_sa_sg"


def test_contexte_local_et_possessif():
    assert labo.contextualiser("sa date en SG") == "date en SG"
    assert labo.contextualiser("Société anonyme (SA) et 12 sa") == "société anonyme et 12 SA"


def test_validation_contexte_figee(jeu):
    base, historiques = jeu
    precedents = historiques + labo.jeu_independant(base, historiques)
    nouveaux = labo.jeu_independant(base, precedents, "essais/cas_validation_contexte.json")
    assert len(precedents) == 90
    assert {c["id"] for c in nouveaux} == {f"CTX-{i:02}" for i in range(1, 31)}
    assert sum(c["attendu"] is None for c in nouveaux) == 6
    doubles = [c for c in nouveaux if isinstance(c["attendu"], list)]
    assert len(doubles) == 8
    assert all(len(set(c["attendu"])) == 2 for c in doubles)
    assert [c["id"] for c in doubles if len(c["themes"]) == 1] == ["CTX-19"]
    rapports = {k: labo.mesurer(nouveaux, base, v)
                for k, v in {"Actuel": set(), **labo.CONTEXTES}.items()}
    for nom, chiffres in (("Actuel", (23, 21, 16, 6)), ("Précédent", (23, 21, 13, 5)),
                          ("Contexte", (23, 21, 13, 5)), ("Thèmes", (22, 22, 6, 5)),
                          ("Combiné", (22, 22, 6, 5))):
        assert tuple(sum(r[k] for r in rapports[nom].values())
                     for k in ("complet", "premier", "intrus", "hors")) == chiffres
    combinaison = rapports["Combiné"]
    assert {i for i, r in combinaison.items() if not r["complet"] and r["trouves"]} == {"CTX-20", "CTX-21"}
    assert rapports["Actuel"]["CTX-20"]["trouves"] - combinaison["CTX-20"]["trouves"] == {
        "nutrition_guide_institutionnel"}


def test_recherche_multithematique_sur_120_questions(jeu):
    base, historiques = jeu
    cas = historiques + labo.jeu_independant(base, historiques)
    cas += labo.jeu_independant(base, cas, "essais/cas_validation_contexte.json")
    assert len(cas) == 120
    multi = labo.mesurer(cas, base, labo.MULTI)
    for regles in (set(), labo.CONTEXTES["Combiné"]):
        reference = labo.mesurer(cas, base, regles)
        for cle, ligne in reference.items():
            assert ligne["trouves"] <= multi[cle]["trouves"], cle
    for c in cas:
        ligne = multi[c["id"]]
        ids = [r["passage"]["id"] for r in ligne["resultats"]]
        assert len(set(ids)) == len(ids) <= 3
        if c["attendu"]:
            assert ligne["complet"], c["id"]
    assert sum(r["complet"] for r in multi.values()) == 93
    assert sum(r["premier"] for r in multi.values()) == 85
    assert sum(r["intrus"] for r in multi.values()) == 10
    assert sum(r["hors"] for r in multi.values()) == 22


@pytest.mark.parametrize("question, attendus", [
    ("Comment compter les semaines en SG et parle-t-on de prévention avant de concevoir ?",
     {"grossesse_definitions_sa_sg", "conception_consultation_objectif"}),
    ("Quel numéro appeler pour le tabac et quel guide parle d’alimentation pendant la grossesse ?",
     {"habitudes_tabac_aide_distance", "nutrition_guide_institutionnel"}),
])
def test_volets_inverses(jeu, question, attendus):
    base, _ = jeu
    resultats = labo.classer(question, base, labo.MULTI)
    assert {r["passage"]["id"] for r in resultats[:2]} == attendus


def test_pas_de_decoupage_sur_un_seul_theme():
    assert not labo.volets("Quelle différence entre SA et SG ?")
    assert not labo.volets("Fumer et arrêter le tabac ?")
