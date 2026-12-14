import json

import pytest

from laboratoires import essai_volets as essai
from laboratoires.reponse_structuree import traiter

VOLETS = {"a": "Première demande", "b": "Deuxième demande"}
FAIT = dict(texte="Le document concerne un guide.", source="guide", extrait="Un guide.")
RANGS = tuple({"passage": dict(id=cle, title=cle, content=contenu, source="Éditeur",
                               url="https://example.org/" + cle)}
              for cle, contenu in (("guide", "Un guide."), ("autre", "Un autre document.")))


def produire(fait=FAIT):
    return json.dumps({"a": [fait], "b": []})


@pytest.mark.parametrize("ident,statut", [
    ("CTX-20", "complete"), ("CTX-21", "complete"),
    ("CTX-28", "information_insuffisante"), ("CTX-29", "information_insuffisante"),
    ("PART-1", "partielle"), ("PART-2", "partielle"),
])
@pytest.mark.parametrize("phrases", [False, True])
def test_six_cas(ident, statut, phrases):
    base, _ = essai.preparer(essai.lire("essais/cas_enrichissement_corpus.json")["COR-06"], "Titres adaptés")
    question = essai.questions()[ident]
    rangs = essai.classer(question, base, essai.MULTI)
    r = traiter(question, essai.VOLETS[ident], rangs, essai.simuler, phrases=phrases)
    assert r["statut"] == statut
    assert r["appels"] == 1
    assert len(r["sources"]) == {"complete": 2, "partielle": 1, "information_insuffisante": 0}[statut]
    if statut == "partielle":
        assert "Précision absente" in r["reponse"]
    for faits in r["volets"].values():
        for fait in faits:
            preuve = fait["preuves"][0] if phrases else fait
            assert f"{fait['texte']} [{preuve['source']}]" in r["reponse"]
            assert preuve["extrait"] in next(item["passage"]["content"] for item in rangs
                                             if item["passage"]["id"] == preuve["source"])


@pytest.mark.parametrize("invalide", [
    "pas du JSON", '{"a":[]}', '{"a":[],"b":[],"c":[]}', '{"a":[],"a":[],"b":[]}',
    '{"a":null,"b":[]}', '{"a":[{}],"b":[]}', produire(dict(FAIT, source="inconnue")),
    produire(dict(FAIT, source="autre")), produire(dict(FAIT, texte="[autre]")),
    produire(dict(FAIT, extrait="Inventé")), produire(dict(FAIT, extrait=" ")),
    produire(dict(FAIT, source=["guide"])), produire(dict(FAIT, url="https://example.org")),
])
def test_correction_unique_sans_reinjecter_la_sortie(invalide):
    appels = []

    def generer(messages):
        appels.append(messages)
        return invalide if len(appels) == 1 else produire()

    r = traiter("Question", VOLETS, RANGS, generer)
    assert r["statut"] == "partielle"
    assert len(appels) == r["appels"] == 2
    assert appels[0][1] == appels[1][1]
    assert appels[1][0]["content"].endswith(r["erreurs"][0])
    assert invalide not in appels[1][0]["content"]
    assert [s["id"] for s in r["sources"]] == ["guide"]


def test_rejet_integral_si_citation_hors_budget():
    appels = []

    def generer(messages):
        appels.append(messages)
        docs = json.loads(messages[1]["content"])["documents"]
        assert [d["id"] for d in docs] == ["guide"]
        return json.dumps({"a": [FAIT], "b": [dict(FAIT, source="autre", extrait="Un autre document.")]})

    r = traiter("Question", VOLETS, RANGS, generer, max_caracteres=150)
    assert len(appels) == 2
    assert r["statut"] == "sortie_invalide"
    assert not r["sources"] and r["volets"] is None
    assert FAIT["texte"] not in r["reponse"]


def test_aucun_contexte_aucun_appel():
    r = traiter("Question", VOLETS, (), lambda _: pytest.fail("Appel inattendu"))
    assert r["statut"] == "sans_contexte" and r["appels"] == 0


def test_incident_technique_sans_relance_structurelle():
    appels = []

    def generer(messages):
        appels.append(messages)
        raise TimeoutError

    with pytest.raises(TimeoutError):
        traiter("Question", VOLETS, RANGS, generer)
    assert len(appels) == 1


def test_interruption_isolee_et_mesure_hors_pause(tmp_path, monkeypatch, capsys):
    (tmp_path / ".streamlit").mkdir()
    (tmp_path / ".streamlit/secrets.toml").write_text('GROQ_API_KEY = "fictive"')
    monkeypatch.setattr(essai, "DONNEES", tmp_path / "donnees")
    monkeypatch.setattr("sys.argv", ["essai", "--envoyer", "--justificatifs",
                                     "--cas", "CTX-20", "--cas", "PART-2"])
    temps = iter([0, 1, 17, 19, 35, 38])
    monkeypatch.setattr(essai, "perf_counter", lambda: next(temps))
    pauses = []
    monkeypatch.setattr(essai, "sleep", pauses.append)
    appels = []

    def generer(messages, **options):
        appels.append(messages)
        if len(appels) == 1:
            raise essai.GenerationGroqInterrompue("test", raison="length")
        return "{}" if len(appels) == 2 else essai.simuler(messages)

    monkeypatch.setattr(essai, "generer_reponse_groq", generer)
    essai.main()
    sortie = capsys.readouterr().out
    assert "Essai interrompu · length · Appels 1" in sortie
    assert "partielle · Appels 2" in sortie
    assert "2.00 s + 3.00 s" in sortie
    assert "numero 1 · habitudes_tabac_aide_distance" in sortie
    assert pauses == [16, 16]


def test_reconstruction_multi_sources():
    premier = dict(RANGS[0]["passage"], content="Un guide. Une édition à 2.50 euros !")
    rangs = ({"passage": premier}, RANGS[1])

    def generer(messages):
        docs = json.loads(messages[1]["content"])["documents"]
        assert docs[0]["phrases"] == {"P1": "Un guide.", "P2": "Une édition à 2.50 euros !"}
        assert "content" not in docs[0]
        return produire({"texte": "Test.", "phrases": ["P2", "P1", "P3"]})

    r = traiter("Question", VOLETS, rangs, generer, phrases=True)
    assert r["statut"] == "partielle"
    assert "Test. [guide] [autre]" in r["reponse"]
    assert [s["id"] for s in r["sources"]] == ["guide", "autre"]
    assert [p["id"] for p in r["volets"]["a"][0]["preuves"]] == ["P2", "P1", "P3"]


@pytest.mark.parametrize("ids", [[], "P1", ["P1", "P1"], ["P2"], [1], [None], [["P1"]]])
def test_identifiant_invalide_ou_hors_budget(ids):
    def generer(messages):
        docs = json.loads(messages[1]["content"])["documents"]
        assert len(docs) == 1
        return produire({"texte": "Test.", "phrases": ids})

    r = traiter("Question", VOLETS, RANGS, generer, max_caracteres=150, phrases=True)
    assert r["statut"] == "sortie_invalide" and r["appels"] == 2
    assert not r["sources"] and not r["volets"]


def test_correction_sans_changement_des_identifiants():
    appels = []

    def generer(messages):
        appels.append(messages)
        if len(appels) == 1:
            return produire(FAIT)
        return produire({"texte": "Un guide.", "phrases": ["P1"]})

    r = traiter("Question", VOLETS, RANGS, generer, phrases=True)
    assert r["statut"] == "partielle"
    assert appels[0][1] == appels[1][1]
    assert len(r["erreurs"]) == 1
