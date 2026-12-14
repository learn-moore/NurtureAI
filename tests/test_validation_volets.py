from collections import Counter

import pytest

from laboratoires.essai_decoupage import exemples
from laboratoires.validation_volets import annotations, comparer


def test_independance_et_annotations():
    jeu = annotations()
    assert Counter(k.split("-")[0] for k in jeu) == {"NAT": 8, "IMP": 7, "AMB": 8, "TRI": 7}
    questions = {ligne[0].casefold() for ligne in jeu.values()}
    assert len(questions) == 30
    assert questions.isdisjoint(q.casefold() for q in exemples().values())
    for ident, (question, *attendus) in jeu.items():
        assert question.strip() and attendus and all(t.strip() for t in attendus)
        assert (len(attendus) == 3) == ident.startswith("TRI-")


@pytest.mark.parametrize("obtenus, resultat", [
    (["a", "b"], "exact"),
    (["ab"], "fusion"),
    (["a", "b", "c"], "scission"),
    (["b", "a"], "frontière"),
    (["a", "bc"], "frontière"),
])
def test_mesure_du_decoupage(obtenus, resultat):
    assert comparer(["a", "b"], obtenus) == resultat
