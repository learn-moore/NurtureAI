from collections import Counter

from laboratoires.comparaison_volets_192 import jeu
from laboratoires.validation_paires_volets import evaluer, paires


def test_questions_distinctes_et_contrastees():
    donnees = paires()
    assert len(donnees) == 25
    questions = [v[1] for v in jeu().values()]
    for a, b in donnees.values():
        assert len(b) == len(a) + 1
        for question, *attendus in (a, b):
            questions.append(question)
            assert attendus
            suite = question
            for fragment in attendus:
                assert fragment and fragment == fragment.strip()
                avant, trouve, suite = suite.partition(fragment)
                assert trouve and avant.strip() in {"", "et", "?", "? Et", ";"}
            assert suite.strip() in {"", "?"}
    assert len({" ".join(q.casefold().split()) for q in questions}) == 242


def test_resultats_des_versions_figees():
    donnees = paires()
    lignes = list(evaluer(donnees))
    succes = [{k for k, _, _, v in lignes if v[i] == "exact"} for i in range(3)]
    assert [len(s) for s in succes] == [28, 31, 40]
    assert [sum({k+"A", k+"B"} <= s for k in donnees) for s in succes] == [3, 6, 15]
    assert succes[1] - succes[2] == {"P07A"}
    assert succes[0] - succes[2] == {"P05A", "P07A", "P09A", "P10A", "P23A"}
    assert Counter(v[-1] for _, _, _, v in lignes) == {"exact": 40, "fusion": 3, "scission": 7}
