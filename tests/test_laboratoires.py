"""Contrat de la commande locale commune."""
import pytest

from laboratoires.__main__ import main


def test_simuler_un_cas(capsys):
    main(["assistant", "--cas", "PART-1"])
    sortie = capsys.readouterr().out
    assert "Vérification groupée" in sortie and "aucun appel réseau" in sortie
    assert "PART-1" in sortie and "PART-2" not in sortie


def test_comparer_corpus_actif(capsys):
    main(["corpus"])
    sortie = capsys.readouterr().out
    assert "Lot E" in sortie and "Sans preuve" in sortie
    assert "Ameli · 14 questions" in sortie and "14/14" in sortie


@pytest.mark.parametrize("commande", ["assistant", "corpus", "relecture"])
def test_aucun_mode_envoi(commande, tmp_path):
    options = ["--session", str(tmp_path)] if commande == "relecture" else []
    with pytest.raises(SystemExit) as erreur:
        main([commande, *options, "--envoyer"])
    assert erreur.value.code == 2


def test_relecture_sans_resultat(tmp_path):
    with pytest.raises(SystemExit, match="Aucun envoi"):
        main(["relecture", "--session", str(tmp_path)])
    assert not list(tmp_path.iterdir())
