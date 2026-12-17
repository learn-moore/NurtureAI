import json

import pytest

from laboratoires import essai_comparatif_reel as essai
from laboratoires.essai_volets import simuler
from nurtureai.assistant.assistant_documentaire import GenerationIndisponible


def test_reprise_et_identite_des_affirmations(tmp_path, capsys):
    base, _ = essai.preparer(essai.lire("essais/cas_enrichissement_corpus.json")["COR-06"], "Titres adaptés")
    envois = []
    pauses = []

    def fournisseur(messages):
        donnees = json.loads(messages[1]["content"])
        envois.append(donnees)
        if len(envois) == 2:
            raise GenerationIndisponible("quota")
        if "question" in donnees:
            return simuler(messages)
        verdict = dict(verdict="etayee", motif="test")
        if "affirmation" in donnees:
            return json.dumps(verdict)
        return json.dumps({k: verdict for k in reversed(donnees)})

    def lancer():
        essai.comparer(base, essai.session(tmp_path, fournisseur, pauses.append))

    with pytest.raises(GenerationIndisponible):
        lancer()
    assert len(envois) == 2
    assert len(list(tmp_path.iterdir())) == 1
    lancer()
    assert len(envois) == 8
    assert envois[1] == envois[2]
    assert list(envois[6].values()) == envois[2:4]
    assert list(envois[7].values()) == [envois[5]]
    assert capsys.readouterr().out.count("Verdicts identiques") == 2
    lancer()
    assert len(envois) == 8
    assert pauses == [16] * 6


def test_changement_consigne_ou_modele_invalide_reprise(tmp_path, monkeypatch):
    appels = []
    def fournisseur(messages):
        appels.append(messages)
        return "test"
    appeler = essai.session(tmp_path, fournisseur, lambda _: None)
    a = ({"role": "system", "content": "première"},)
    b = ({"role": "system", "content": "seconde"},)
    for messages in (a, a, b):
        appeler(messages)
    monkeypatch.setattr(essai, "MODELE", "autre")
    appeler(b)
    assert appels == [a, b, b]
