from copy import deepcopy

import pytest

from laboratoires import essai_enrichissement_corpus as labo


def test_plusieurs_brouillons_et_variantes_isoles():
    actif = labo.charger_corpus(labo.DONNEES / "application/corpus_medical.json")
    candidat = labo.lire("candidats/passages_candidats.json")[0]
    candidats = {cle: dict(candidat, id=cle) for cle in ("a", "b", "c")}
    avant = deepcopy((actif, candidats))
    lot = {"candidats": ["a", "b"], "variantes": {"Essai": {"a": {"content": "Autre texte"}}}}
    bases = labo.configurations(actif, candidats, lot)
    assert [p["id"] for p in bases["Simulation"][-2:]] == ["a", "b"]
    assert bases["Essai"][-2]["content"] == "Autre texte"
    assert bases["Simulation"][-2]["content"] == candidat["content"]
    assert (actif, candidats) == avant
    with pytest.raises(ValueError):
        labo.configurations(actif, {"a": dict(candidat, editorial_status="rejected")}, lot)
    lot["variantes"]["Essai"]["a"] = {"usage": "cross_check"}
    with pytest.raises(ValueError):
        labo.configurations(actif, candidats, lot)


def test_perte_partielle_et_intrus(monkeypatch):
    bases = {"Actif": [{"id": "a"}], "Simulation": [{"id": k} for k in "abc"]}
    monkeypatch.setattr(labo, "classer", lambda q, b: ["a"] if len(b) == 1 else ["b", "c"])
    lignes = labo.comparer([dict(id="mixte", question="?", attendu=["a", "b"], indesirables=["c"])], bases, {})
    simulation = lignes[0][1]["Simulation"]
    assert simulation["pertes"] == {"a"}
    assert simulation["intrus"] == {"c"}


def test_cor06_et_regression(monkeypatch, capsys):
    monkeypatch.setenv("COLUMNS", "80")
    monkeypatch.setattr("sys.argv", ["essai", "--lot", "COR-06"])
    labo.main()
    rapport = capsys.readouterr().out
    lignes = [l.split()[-3:] for l in rapport.splitlines() if l.startswith("Tous les passages")]
    assert lignes == [["1/8", "7/8", "8/8"], ["2/12", "10/12", "11/12"], ["24/24", "25/25", "25/25"]]
    assert "COR-06-hors" in rapport
    assert "À RELIRE" in rapport
    assert "nutrition_" not in rapport
    assert max(map(len, rapport.splitlines())) <= 80


def test_cas_unique(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["essai", "--cas", "RES-1"])
    labo.main()
    texte = capsys.readouterr().out
    assert "RES-1" in texte and "RES-2" not in texte
    assert "[intrus]" in texte and "[attendu]" in texte and "Absent" in texte


def test_details_etroits(monkeypatch, capsys):
    monkeypatch.setenv("COLUMNS", "48")
    monkeypatch.setattr("sys.argv", ["essai", "--details"])
    labo.main()
    texte = capsys.readouterr().out
    assert "RES-8" in texte and "VAL-H07" in texte
    assert max(map(len, texte.splitlines())) <= 48


def test_reformulation_et_origine_intrus(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["essai", "--cas", "REF-08"])
    labo.main()
    texte = capsys.readouterr().out.split("Titres adaptés ·")[-1]
    assert "3. [intrus]" in texte
    assert "Mots communs · date, permet, sa" in texte
    assert "RES-1" not in texte


def test_recette_lot_b_contexte_application():
    avant = labo.charger_corpus(labo.DONNEES / "essais/corpus_avant_lot_b.json")
    apres = labo.charger_corpus(labo.DONNEES / "essais/corpus_avant_lot_e.json")
    assert len(avant) == 16
    anciens = {p["id"]: p["content"] for p in avant}
    assert anciens.items() <= {p["id"]: p["content"] for p in apres}.items()
    nouveaux = {p["id"]: p for p in apres if p["id"] not in anciens}
    questions = labo.lire("essais/recette_lot_b.json")
    assert len(nouveaux) == 24
    assert nouveaux.keys() == questions.keys() - {"sans_preuve"}
    assert {p["source_format"] for p in nouveaux.values()} == {"PDF", "XML", "HTML"}
    for ident, passage in nouveaux.items():
        assert len(set(questions[ident])) == 2
        assert passage["source_version"] and passage["reuse_notice"]
    lignes = list(labo.mesurer_lot_b(avant, apres))
    assert len(lignes) == len({r["id"] for r in lignes}) == 174
    assert sum(bool(r["cibles"]) for r in lignes) == 143
    assert sum(r["groupe"] == "Sans preuve" for r in lignes) == 6
    for r in lignes:
        assert not r["pertes"], r["id"]
        assert r["cibles"].issubset(r["apres"]), r["id"]


def test_lot_e_contexte_et_references():
    from nurtureai.assistant.citations_documentaires import retrouver_sources_citees
    avant = labo.charger_corpus(labo.DONNEES / "essais/corpus_avant_lot_e.json")
    actif = labo.charger_corpus(labo.DONNEES / "application/corpus_medical.json")
    lignes = list(labo.mesurer_lot_b(avant, actif, labo.cas_lot_e))
    assert len(lignes) == 191
    assert all(r["avant"] == r["apres"] for r in lignes[:174])
    assert all(r["cibles"] <= set(r["apres"]) for r in lignes)
    assert sum(bool(r["cibles"]) for r in lignes[174:]) == 14
    for r in lignes[174:]:
        if r["cibles"]:
            contexte = labo.construire_contexte(labo.rechercher_classement_filtre(r["question"], actif))
            source, = retrouver_sources_citees(f"[{next(iter(r['cibles']))}]", contexte)
            assert source["ameli_url"].startswith("https://www.ameli.fr/assure/")
