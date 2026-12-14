import pytest

from laboratoires.comparaison_volets_192 import essais, jeu, succes


def test_apports_et_stabilite():
    cas = jeu()
    assert len(cas) == 192
    scores = {nom: succes(cas, sorties) for nom, sorties in essais(cas)}
    base = scores["Précédente"]
    recents = {k for k, (groupe, _, _) in cas.items() if groupe == 2}
    gains = (base - scores["Témoin"]) & recents
    pertes = (scores["Témoin"] - base) & recents
    assert len(gains) == 11
    assert pertes == {"PIE-02", "PIE-06", "PIE-09"}
    assert scores["action"] - base == pertes
    assert scores["nominal"] - base == {"ELL-02", "ELL-03", "ELL-05", "ELL-08", "MUL-06", "MUL-10"}
    assert scores["oral"] - base == {"CON-03", "CON-07", "PIE-08"}
    for nom, ok in scores.items():
        if nom != "Témoin":
            assert base <= ok
    final = scores["action + nominal + oral"]
    assert gains | pertes <= final
    assert final == set(cas)


@pytest.mark.parametrize("question, attendus", [
    ("La demande est déposée ; je me demande où suivre son avancement.",
     ["La demande est déposée ; je me demande où suivre son avancement."]),
    ("Qui signe ; je voudrais savoir où envoyer le papier ?",
     ["Qui signe", "je voudrais savoir où envoyer le papier"]),
    ("Quel fichier contient les tarifs et les horaires ?",
     ["Quel fichier contient les tarifs et les horaires"]),
    ("Un planning et une brochure ?", ["Un planning", "une brochure"]),
    ("On réserve où et ça prend combien de temps ?", ["On réserve où", "ça prend combien de temps"]),
])
def test_exemples_hors_serie(question, attendus):
    sorties = dict(essais({"libre": (0, question, attendus)}))
    assert sorties["action + nominal + oral"]["libre"] == attendus
