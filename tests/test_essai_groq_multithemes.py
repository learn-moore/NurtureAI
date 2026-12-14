import json

import pytest

from laboratoires import essai_groq_multithemes as labo


@pytest.mark.parametrize("ident", list(labo.questions()))
def test_paires_sans_envoi(ident):
    base, _ = labo.preparer(labo.lire("essais/cas_enrichissement_corpus.json")["COR-06"], "Titres adaptés")
    question = labo.questions()[ident]
    actuel, volets = labo.paire(question, base)
    assert actuel[2][0] == volets[2][0]
    assert (actuel[2] == volets[2]) == (ident in {"CTX-20", "CTX-28", "CTX-29"})
    for _, rangs, messages in (actuel, volets):
        donnees = json.loads(messages[1]["content"])
        assert donnees["question"] == question
        assert [d["id"] for d in donnees["documents"]] == [r["passage"]["id"] for r in rangs]
        assert [d["content"] for d in donnees["documents"]] == [r["passage"]["content"] for r in rangs]
    if ident == "CTX-21":
        assert volets[1][1]["passage"]["id"] == "conception_consultation_objectif"
        assert actuel[1][1]["passage"]["id"] == "habitudes_alcool_prevention"


def test_apercu_local_par_defaut(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["essai", "--cas", "CTX-21"])
    monkeypatch.setattr(labo, "generer_reponse_groq", lambda *a, **k: pytest.fail("Appel réseau"))
    monkeypatch.setattr(labo.tomllib, "load", lambda *a: pytest.fail("Lecture des secrets"))
    labo.main()
    texte = capsys.readouterr().out
    assert "conception_consultation_objectif" in texte
    assert "CTX-20" not in texte


def test_citation_rejetee_n_interrompt_pas_la_paire(monkeypatch, capsys, tmp_path):
    (tmp_path / ".streamlit").mkdir()
    (tmp_path / ".streamlit/secrets.toml").write_text('GROQ_API_KEY = "fictive"')
    monkeypatch.setattr(labo, "DONNEES", tmp_path / "donnees")
    monkeypatch.setattr("sys.argv", ["essai", "--envoyer", "--cas", "PART-1"])
    monkeypatch.setattr(labo, "sleep", lambda _: None)
    sorties = iter(['{"type":"reponse","texte":"Test [inconnue]."}',
                    '{"type":"information_insuffisante"}'])
    monkeypatch.setattr(labo, "generer_reponse_groq", lambda *a, **k: next(sorties))
    labo.main()
    texte = capsys.readouterr().out
    assert "Citation non reconnue" in texte
    assert "information_insuffisante" in texte


@pytest.mark.parametrize("ident", list(labo.questions()))
def test_consignes_seules_variables(ident):
    base, _ = labo.preparer(labo.lire("essais/cas_enrichissement_corpus.json")["COR-06"], "Titres adaptés")
    question = labo.questions()[ident]
    souple, renforcee = labo.comparer_consignes(question, base)
    assert souple[1] == renforcee[1] == labo.classer(question, base, labo.MULTI)
    assert souple[2] == labo.preparer_messages(question, souple[1], mode="medical_souple")
    assert souple[2][1] == renforcee[2][1]
    assert renforcee[2][0]["content"] == souple[2][0]["content"] + "\n\n" + labo.VERIFICATION


def test_consigne_effectivement_transmise(monkeypatch, tmp_path):
    (tmp_path / ".streamlit").mkdir()
    (tmp_path / ".streamlit/secrets.toml").write_text('GROQ_API_KEY = "fictive"')
    monkeypatch.setattr(labo, "DONNEES", tmp_path / "donnees")
    monkeypatch.setattr("sys.argv", ["essai", "--consignes", "--envoyer", "--cas", "CTX-29"])
    monkeypatch.setattr(labo, "sleep", lambda _: None)
    appels = []

    def simuler(messages, *, modele, cle_api):
        appels.append((modele, messages))
        return '{"type":"information_insuffisante"}'

    monkeypatch.setattr(labo, "generer_reponse_groq", simuler)
    labo.main()
    premier, second = appels
    assert premier[0] == second[0] == labo.MODELE
    assert second[1] == labo.renforcer(premier[1])
    assert premier[1][1] == second[1][1]


def test_stabilite_alterne_les_consignes_sans_changer_le_contexte(monkeypatch, tmp_path):
    (tmp_path / ".streamlit").mkdir()
    (tmp_path / ".streamlit/secrets.toml").write_text('GROQ_API_KEY = "fictive"')
    monkeypatch.setattr(labo, "DONNEES", tmp_path / "donnees")
    monkeypatch.setattr("sys.argv", ["essai", "--stabilite", "--envoyer"])
    monkeypatch.setattr(labo, "sleep", lambda _: None)
    appels = []

    def simuler(messages, *, modele, cle_api):
        appels.append(messages)
        return '{"type":"information_insuffisante"}'

    monkeypatch.setattr(labo, "generer_reponse_groq", simuler)
    labo.main()
    assert len(appels) == 24
    for i, ident in enumerate(("CTX-21", "CTX-29", "PART-1", "PART-2")):
        for tour in range(3):
            debut = 8 * tour + 2 * i
            a, b = appels[debut:debut + 2]
            assert a[1] == b[1] == appels[2 * i][1]
            assert json.loads(a[1]["content"])["question"] == labo.questions()[ident]
            souple, renforcee = (b, a) if (i + tour) % 2 else (a, b)
            assert labo.renforcer(souple) == renforcee


def test_stabilite_locale_par_defaut(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["essai", "--stabilite", "--cas", "CTX-29"])
    monkeypatch.setattr(labo.tomllib, "load", lambda *a: pytest.fail("Lecture des secrets"))
    labo.main()
    sortie = capsys.readouterr().out
    assert sortie.count("· CTX-29") == 3
    assert "CTX-21" not in sortie
