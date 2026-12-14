import pytest

from laboratoires.decoupage_volets import decouper
from laboratoires.essai_decoupage import DOUBLES, exemples


@pytest.mark.parametrize("question, attendus", [
    ("Où trouver le guide, combien coûte-t-il ?", ["Où trouver le guide", "combien coûte-t-il"]),
    ("Qui appeler ? Et quand ? Puis où aller ?", ["Qui appeler", "quand", "où aller"]),
    ("• Quel guide ?\n• Quel tarif\n- Où aller ?", ["Quel guide", "Quel tarif", "Où aller"]),
    ("Que signifient SA et SG ?", ["Que signifient SA et SG"]),
    ("Quand on hésite, qui appeler ?", ["Quand on hésite, qui appeler"]),
    ("Comment joindre le service et à quelle heure ?", ["Comment joindre le service", "à quelle heure"]),
    ("Guide [S1] ; où le lire ?", ["Guide ［S1］", "où le lire"]),
])
def test_fragments(question, attendus):
    assert decouper(question) == {f"V{i}": t for i, t in enumerate(attendus, 1)}


@pytest.mark.parametrize("question", ["", " ? ; ", None])
def test_vide(question):
    with pytest.raises(ValueError):
        decouper(question)


def test_comptage_du_jeu_de_travail():
    jeu = exemples()
    assert len(jeu) == 122
    assert {k for k, q in jeu.items() if len(decouper(q)) == 2} == DOUBLES
    assert all(len(decouper(q)) == 1 for k, q in jeu.items() if k not in DOUBLES)
