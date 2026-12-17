import json
from collections import Counter

import pytest

from laboratoires import essai_verification_semantique as essai
from laboratoires import verification_semantique as audit
from laboratoires.essai_volets import VOLETS, simuler, questions
from laboratoires.essai_variantes_lexicales import MULTI, classer, lire, preparer
from laboratoires.reponse_structuree import traiter


def test_jeu_equilibre_et_entrees_isolees():
    jeu = essai.exemples()
    assert len(jeu) == 12
    assert Counter(c["attendu"] for c, _ in jeu.values()) == dict.fromkeys(audit.VERDICTS, 3)
    for cas, fait in jeu.values():
        systeme, utilisateur = audit.messages_verification(fait)
        assert systeme == {"role": "system", "content": audit.CONSIGNE}
        assert json.loads(utilisateur["content"]) == {
            "affirmation": cas["texte"], "phrases": [p["extrait"] for p in fait["preuves"]]}
    assert "deux semaines" not in jeu["SEM-07"][1]["preuves"][-1]["extrait"]
    assert len(jeu["SEM-07"][1]["preuves"]) == 2


@pytest.mark.parametrize("sortie", [
    "Pas du JSON", "[]", "{}", '{"verdict":"etayee"}',
    '{"verdict":"etayee","motif":" "}', '{"verdict":"incertain","motif":"test"}',
    '{"verdict":"etayee","motif":"test","autre":0}',
    '{"verdict":"contradictoire","verdict":"etayee","motif":"test"}',
])
def test_verdict_invalide(sortie):
    with pytest.raises(audit.ReponseInvalide):
        audit.lire_verdict(sortie)


@pytest.mark.parametrize("verdict", audit.VERDICTS)
def test_audit_sur_reponse_structuree(verdict):
    base, _ = preparer(lire("essais/cas_enrichissement_corpus.json")["COR-06"], "Titres adaptés")
    question = questions()["PART-1"]
    resultat = traiter(question, VOLETS["PART-1"], classer(question, base, MULTI), simuler, phrases=True)
    demandes = []

    def generer(messages):
        demandes.append(json.loads(messages[1]["content"]))
        return json.dumps(dict(verdict="etayee" if len(demandes) == 1 else verdict, motif="Simulation"))

    bilan = audit.auditer(resultat, generer)
    assert len(demandes) == 2
    assert demandes[0]["phrases"] != demandes[1]["phrases"]
    assert [(c["volet"], c["position"]) for c in bilan["controles"]] == [
        ("definitions", 1), ("definitions", 2)]
    assert bilan["statut"] == ("etayee" if verdict == "etayee" else "a_revoir")


@pytest.mark.parametrize("statut", ["sans_contexte", "sortie_invalide", "information_insuffisante"])
def test_aucun_appel_sans_affirmation(statut):
    assert audit.auditer({"statut": statut}, lambda _: pytest.fail())["statut"] == "non_evaluable"


def test_revue_sans_secret(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["essai", "--details", "--cas", "SEM-01"])
    monkeypatch.setattr(essai.tomllib, "load", lambda _: pytest.fail())
    monkeypatch.setattr(essai, "generer_reponse_groq", lambda *a, **k: pytest.fail())
    essai.main()
    sortie = capsys.readouterr().out
    assert "SEM-01" in sortie and "SEM-02" not in sortie
    assert "aucune évaluation LLM" in sortie


def test_mesure_des_acceptations_a_tort(monkeypatch, capsys, tmp_path):
    (tmp_path / ".streamlit").mkdir()
    (tmp_path / ".streamlit/secrets.toml").write_text('GROQ_API_KEY = "fictif"')
    jeu = essai.exemples()
    monkeypatch.setattr(essai, "exemples", lambda: jeu)
    monkeypatch.setattr(essai, "DONNEES", tmp_path / "donnees")
    monkeypatch.setattr("sys.argv", ["essai", "--envoyer"])
    monkeypatch.setattr(essai, "sleep", lambda _: None)
    monkeypatch.setattr(essai, "generer_reponse_groq",
                        lambda *a, **k: '{"verdict":"etayee","motif":"Test"}')
    essai.main()
    assert "Accords 3/12 · Acceptations à tort 9 · Sans verdict 0" in capsys.readouterr().out


def test_matrice_distingue_erreur_absence_et_acceptation(capsys):
    essai.afficher_bilan([
        ("A", "etayee", "etayee", 0.5),
        ("B", "contradictoire", "etayee", 1.0),
        ("C", "information_insuffisante", None, 2.0),
        ("D", "partiellement_etayee", "contradictoire", 3.0),
    ])
    sortie = capsys.readouterr().out
    assert "Accords 1/4 · Acceptations à tort 1 · Sans verdict 1" in sortie
    assert "Acceptations injustifiées · 1 sur 3 B" in sortie
    assert "médiane 1.50 s" in sortie
    lignes = [l.split()[-5:] for l in sortie.splitlines()
              if l.startswith(tuple(essai.LIBELLES.values()))]
    assert lignes == [list("10000"), list("10000"), list("00001"), list("01000")]
