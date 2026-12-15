from collections import Counter

from laboratoires.validation_couverture import FAMILLES, evaluer, exemples


def test_repartition_annotations():
    jeu = exemples()
    assert Counter(k.split("-")[0] for k in jeu) == {k: 10 for k in FAMILLES}
    assert len({c["question"] for c in jeu.values()}) == 40
    for ident, cas in jeu.items():
        assert cas["alerte"] == ident.startswith(("OMI", "LEU"))
        assert bool(cas["absence"]) == ident.startswith("PAR")
        assert cas["reponse"] and cas["extrait"]


def test_matrice_figee():
    lignes = list(evaluer(exemples()))
    assert Counter(c for _, c, _, _ in lignes) == {"VP": 6, "FP": 5, "VN": 15, "FN": 14}
    assert {k for k, _, d, _ in lignes if not d} == {"DOC-10", "OMI-06", "PAR-07"}
    assert all(c == "FN" for k, c, _, _ in lignes if k.startswith("LEU"))
    assert all("Précision absente" in r["reponse"] for k, _, _, r in lignes if k.startswith("PAR"))


def test_annotation_sans_effet_sur_le_diagnostic():
    cas = exemples()["OMI-01"]
    a, b = evaluer({"A": cas, "B": dict(cas, alerte=False, motif="")})
    assert a[2:] == b[2:]
    assert (a[1], b[1]) == ("VP", "FP")
