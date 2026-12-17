import json
import sys

import pytest

from laboratoires import essai_paires_reel as essai


def test_alternance_et_audit_simules():
    demandes = []
    audits = []

    def simuler(messages):
        contenu = json.loads(messages[1]["content"])
        if "volets" in contenu:
            volets = contenu.pop("volets")
            demandes.append((contenu, len(volets)))
            reponse = {k: [] for k in volets}
            if len(demandes) <= 8:
                reponse["V1"] = [{"texte": "Affirmation fictive", "phrases": ["P1"]}]
            return json.dumps(reponse)
        audits.append(contenu)
        return json.dumps({k: dict(verdict="etayee", motif="Simulation") for k in contenu})

    bilans = essai.comparer(simuler)
    assert len(bilans) == len(demandes) == 10
    assert len(audits) == 8
    assert [n for _, n in demandes] == [2, 1, 1, 2, 2, 1, 1, 2, 1, 2]
    for i in range(0, 10, 2):
        assert demandes[i][0] == demandes[i+1][0]
    assert bilans["T02", "automatique"][2]["statut"] == "complete"
    assert bilans["T02", "annoté"][2]["statut"] == "partielle"
    assert bilans["P10A", "annoté"][2]["statut"] == "information_insuffisante"


def test_relecture_sans_envoi(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["essai", "--session", str(tmp_path)])
    monkeypatch.setattr(essai, "generer_reponse_groq", lambda *a, **k: pytest.fail("Appel réseau"))
    with pytest.raises(SystemExit, match="Aucun envoi"):
        essai.main()
