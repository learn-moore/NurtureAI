from collections import Counter

import pytest

from laboratoires import couverture_paires as labo
from laboratoires.validation_paires_volets import evaluer, paires


@pytest.fixture(scope="module")
def resultats():
    base = labo.corpus()
    return {k: labo.preparer_essai(base, k, q, a) for k, q, a, _ in labo.questions()}


def test_selection_et_couverture(resultats):
    erreurs = {k for k, _, _, v in evaluer(paires()) if v[-1] != "exact"}
    assert set(labo.ABSENCES) == {k[:-1] for k in erreurs}
    initiaux = {k: r for k, r in resultats.items() if k.startswith("P")}
    assert len(initiaux) == 20
    assert {k for k, (a, b, *_) in initiaux.items() if a != b} == erreurs
    assert {k for k, r in initiaux.items() if not r[2]} == {"P05B", "P07A", "P20A"}
    assert Counter(r[4] for r in initiaux.values()) == {"abstention": 17, "sans contexte": 3}


def test_messages_et_controles(resultats):
    comparaisons = 0
    for k, (a, b, docs, preuves, statut, messages) in resultats.items():
        if not docs:
            assert messages == []
            continue
        assert len(messages) == 2
        assert (messages[0] == messages[1]) == (a == b)
        comparaisons += a != b
        if k.startswith("T"):
            assert (len(a), len(b)) == (2, 1)
            assert preuves[0]
            assert bool(preuves[1]) == (k in {"T01", "T03"})
            assert statut == ("complète" if preuves[1] else "partielle")
    assert comparaisons == 12


def test_relecture_si_source_modifiee(monkeypatch):
    monkeypatch.setattr(labo, "EMPREINTE", "autre")
    with pytest.raises(ValueError, match="revue documentaire"):
        labo.corpus()
