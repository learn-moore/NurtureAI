import pytest

from laboratoires.comparaison_volets import CONFIGS, mesurer
from laboratoires.decoupage_volets import decouper
from laboratoires.essai_decoupage import exemples
from laboratoires.variantes_volets import variante


@pytest.mark.parametrize("question, attendus", [
    ("Où lire « Où aller ? Et quand ? » et qui contacter ?",
     ["Où lire « Où aller ? Et quand ? »", "qui contacter"]),
    ('Que dit "Guide [S1] ; édition 2" ?', ['Que dit "Guide ［S1］ ; édition 2"']),
    ("Pour info, je suis en déplacement ; où aller ?",
     ["Pour info, je suis en déplacement ; où aller"]),
    ("À prévoir :\n• les délais\n• les tarifs", ["À prévoir : les délais", "les tarifs"]),
    ("Je cherche les tarifs et les horaires.", ["Je cherche les tarifs", "les horaires."]),
    ("Dans quelle case noter la date et le lieu de naissance ?",
     ["Dans quelle case noter la date et le lieu de naissance"]),
    ("Où dois-je saisir le numéro et l’adresse ?", ["Où dois-je saisir le numéro et l’adresse"]),
    ("Où noter la date et quel numéro appeler ?", ["Où noter la date", "quel numéro appeler"]),
    ("Où noter le poids et la taille ?", ["Où noter le poids et la taille"]),
    ("Quel lien entre la durée et le prix ?", ["Quel lien entre la durée et le prix"]),
    ("Où lire “§0§ ?” et comment y accéder ?", ["Où lire “§0§ ?”", "comment y accéder"]),
])
def test_fragments_combines(question, attendus):
    assert list(variante(question, **CONFIGS["Ensemble"]).values()) == attendus


def test_comparaison_complete():
    resultats = {nom: (scores, sorties) for nom, scores, sorties in mesurer()}
    assert len({frozenset(c) for c in CONFIGS.values()}) == len(resultats) == 8
    for _, sorties in resultats.values():
        assert len(sorties) == 152
    scores, sorties = resultats["Ensemble"]
    assert list(map(len, scores)) == [122, 30]
    for ident, question in exemples().items():
        assert sorties[ident] == list(decouper(question).values())
