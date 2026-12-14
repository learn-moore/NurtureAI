from collections import Counter

from laboratoires.essai_decoupage import exemples
from laboratoires.validation_volets import annotations as precedentes
from laboratoires.validation_independante_volets import FAMILLES, annotations, evaluer


def test_questions_inedites_et_repartition():
    jeu = annotations()
    assert Counter(k.split("-")[0] for k in jeu) == {k: 10 for k in FAMILLES}
    questions = [*exemples().values(), *(v[0] for v in precedentes().values()),
                 *(v[0] for v in jeu.values())]
    assert len({" ".join(q.casefold().split()) for q in questions}) == 192
    assert Counter(len(v) - 1 for k, v in jeu.items() if k.startswith("MUL-")) == {3: 5, 4: 5}
    for question, *attendus in jeu.values():
        assert question.strip() and attendus and all(t.strip() for t in attendus)


def test_comparaison_figee():
    statuts = {}
    for ident, (question, *attendus) in annotations().items():
        statut, avant, apres, temoin, candidat = evaluer(question, attendus)
        assert (avant == "exact") == (temoin == attendus)
        assert (apres == "exact") == (candidat == attendus)
        statuts[ident] = statut
    assert Counter(statuts.values()) == {"stable": 17, "gain": 11, "régression": 3, "échec commun": 9}
    assert {k for k, s in statuts.items() if s == "régression"} == {"PIE-02", "PIE-06", "PIE-09"}
