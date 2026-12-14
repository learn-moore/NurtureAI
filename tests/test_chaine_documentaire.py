import json

import pytest

from laboratoires import essai_chaine_documentaire as essai
from laboratoires.chaine_documentaire import executer


@pytest.fixture(scope="module")
def base():
    return essai.preparer(essai.lire("essais/cas_enrichissement_corpus.json")["COR-06"], "Titres adaptés")[0]


@pytest.mark.parametrize("ident, statut, verifications", [
    ("CTX-20", "complete", 3), ("CTX-21", "complete", 2),
    ("CTX-28", "information_insuffisante", 0), ("CTX-29", "information_insuffisante", 0),
    ("PART-1", "partielle", 2), ("PART-2", "partielle", 1),
])
def test_parcours_nominal(base, ident, statut, verifications):
    r = essai.simulation(base, ident)
    assert r["apres"]["statut"] == statut
    assert r["apres"]["reponse"] == r["avant"]["reponse"]
    assert r["apres"]["sources"] == r["avant"]["sources"]
    assert len(r["mesures"]["generation"]) == 1
    assert len(r["mesures"]["verification"]) == len(r["controles"]) == verifications
    assert r["duree"] >= r["recherche"] + sum(map(sum, r["mesures"].values()))


@pytest.mark.parametrize("scenario, conserve, retire", [
    ("inversion", "conception_consultation_objectif", "grossesse_definitions_sa_sg"),
    ("ajout", "habitudes_tabac_aide_distance", "nutrition_guide_institutionnel"),
])
def test_retrait_du_volet_entier_et_des_sources(base, scenario, conserve, retire):
    r = essai.simulation(base, essai.SCENARIOS[scenario], scenario)
    assert r["avant"]["statut"] == "complete"
    assert r["apres"]["statut"] == "partielle"
    assert [s["id"] for s in r["apres"]["sources"]] == [conserve]
    assert retire in r["avant"]["reponse"]
    assert retire not in r["apres"]["reponse"]
    assert "pas pu être confirmé" in r["apres"]["reponse"]
    for fait in r["avant"]["volets"]["guide" if scenario == "ajout" else "sg"]:
        assert fait["texte"] not in r["apres"]["reponse"]


@pytest.mark.parametrize("scenario, statut, g, v", [
    ("sms", "rejetee", 1, 1),
    ("citation", "sortie_invalide", 2, 0),
    ("panne", "verification_indisponible", 1, 2),
    ("verdict-invalide", "verification_indisponible", 1, 1),
])
def test_aucune_fuite_apres_echec(base, scenario, statut, g, v):
    r = essai.simulation(base, essai.SCENARIOS[scenario], scenario)
    assert r["apres"]["statut"] == statut
    assert r["apres"]["sources"] == ()
    assert len(r["mesures"]["generation"]) == g
    assert len(r["mesures"]["verification"]) == v
    for faits in (r["avant"]["volets"] or {}).values():
        for fait in faits:
            assert fait["texte"] not in r["apres"]["reponse"]


def test_correction_avant_verification(base):
    r = essai.simulation(base, "PART-2", "correction")
    assert len(r["mesures"]["generation"]) == 2
    assert len(r["mesures"]["verification"]) == 1
    assert r["apres"]["statut"] == "partielle"
    assert "P0" not in json.dumps(r["apres"])


def test_panne_generation(base):
    def panne(_):
        raise TimeoutError

    r = executer(essai.questions()["CTX-20"], essai.VOLETS["CTX-20"], base, panne,
                 lambda _: pytest.fail("Vérification inattendue"))
    assert r["avant"] is None
    assert r["apres"]["statut"] == "generation_indisponible"
    assert r["apres"]["sources"] == ()
    assert len(r["mesures"]["generation"]) == 1


def test_sans_contexte(base):
    def interdit(_):
        pytest.fail("Appel inattendu")

    r = executer("xyzzy", {"a": "Sujet"}, base, interdit, interdit)
    assert r["apres"]["statut"] == "sans_contexte"
    assert r["mesures"] == {"generation": [], "verification": []}


def test_appels_distants_simules_par_affirmation(monkeypatch, tmp_path, capsys):
    (tmp_path / ".streamlit").mkdir()
    (tmp_path / ".streamlit/secrets.toml").write_text('GROQ_API_KEY = "fictive"')
    monkeypatch.setattr(essai, "DONNEES", tmp_path / "donnees")
    monkeypatch.setattr("sys.argv", ["essai", "--envoyer", "--details"])
    pauses = []
    monkeypatch.setattr(essai, "sleep", pauses.append)
    envois = []

    def fournisseur(messages, *, cle_api, modele):
        donnees = json.loads(messages[1]["content"])
        envois.append(donnees)
        if "question" in donnees:
            assert donnees["question"] in essai.questions().values()
            return essai.simuler(messages)
        assert set(donnees) == {"affirmation", "phrases"}
        assert donnees["affirmation"] in donnees["phrases"]
        return json.dumps(dict(verdict="etayee", motif="Essai local"))

    monkeypatch.setattr(essai, "generer_reponse_groq", fournisseur)
    essai.main()
    assert len(envois) == 14
    assert pauses == [16] * 13
    texte = capsys.readouterr().out
    assert "generation · 6 appels" in texte
    assert "verification · 8 appels" in texte
    assert "Durée locale simulée" not in texte


def test_pauses_exclues_du_chronometrage(monkeypatch, base):
    horloge = [0]
    monkeypatch.setattr("laboratoires.chaine_documentaire.perf_counter", lambda: horloge[0])

    def espacer():
        horloge[0] += 16

    def generation(messages):
        horloge[0] += 2
        return essai.simuler(messages)

    def verification(messages):
        horloge[0] += 1
        return json.dumps(dict(verdict="etayee", motif="Test"))

    bilan = executer(essai.questions()["PART-2"], essai.VOLETS["PART-2"], base,
                     generation, verification, avant_appel=espacer)
    assert bilan["pauses"] == 32
    assert bilan["duree"] == 3
    assert bilan["mesures"] == {"generation": [2], "verification": [1]}


def test_aucun_incident_simule_transmis(monkeypatch):
    monkeypatch.setattr("sys.argv", ["essai", "--incident", "sms", "--envoyer"])
    with pytest.raises(SystemExit) as erreur:
        essai.main()
    assert erreur.value.code == 2


def test_arret_quota_sans_afficher_erreur_brute(monkeypatch, tmp_path, capsys):
    from types import SimpleNamespace

    (tmp_path / ".streamlit").mkdir()
    (tmp_path / ".streamlit/secrets.toml").write_text('GROQ_API_KEY = "fictive"')
    monkeypatch.setattr(essai, "DONNEES", tmp_path / "donnees")
    monkeypatch.setattr("sys.argv", ["essai", "--envoyer", "--cas", "PART-1", "--cas", "PART-2"])
    monkeypatch.setattr(essai, "sleep", lambda _: pytest.fail("Nouvelle requête après quota"))

    class Limite(Exception):
        status_code = 429
        response = SimpleNamespace(headers={"retry-after": "864"})

    def fournisseur(*args, **kwargs):
        try:
            raise Limite("contenu confidentiel")
        except Limite:
            raise essai.GenerationIndisponible("Indisponible") from None

    monkeypatch.setattr(essai, "generer_reponse_groq", fournisseur)
    essai.main()
    texte = capsys.readouterr().out
    assert "HTTP 429" in texte and "864 s" in texte
    assert "PART-1" in texte and "PART-2" not in texte
    assert "confidentiel" not in texte


@pytest.mark.parametrize("ident,scenario", [(i, None) for i in essai.VOLETS] +
                         [(i, s) for s, i in essai.SCENARIOS.items()])
def test_groupe_preserve_la_restitution(base, ident, scenario):
    simple = essai.simulation(base, ident, scenario)
    groupe = essai.simulation(base, ident, scenario, groupe=True)
    assert simple["avant"] == groupe["avant"]
    assert simple["apres"] == groupe["apres"]
    assert simple["controles"] == groupe["controles"]
    assert len(groupe["mesures"]["verification"]) == int(bool(simple["mesures"]["verification"]))


@pytest.mark.parametrize("sortie", [
    "pas de JSON", "[]", "{}",
    '{"A1":{"verdict":"etayee","motif":"ok"}}',
    '{"A1":{},"A1":{},"A2":{}}',
    '{"A1":{"verdict":"etayee","motif":"ok"},"A3":{"verdict":"etayee","motif":"ok"}}',
    '{"A1":{"verdict":"etayee","motif":"ok"},"A2":{"verdict":"etayee","motif":"ok"},"A3":{}}',
    '{"A1":{"verdict":"etayee","motif":"ok"},"A2":{"verdict":"inconnu","motif":"test"}}',
])
def test_groupe_invalide_bloque_tout(base, sortie):
    bilan = executer(essai.questions()["CTX-21"], essai.VOLETS["CTX-21"], base,
                     essai.simuler, lambda _: sortie, groupe=True)
    assert bilan["apres"]["statut"] == "verification_indisponible"
    assert not bilan["apres"]["sources"] and not bilan["controles"]
    assert len(bilan["mesures"]["verification"]) == 1


def test_groupe_associe_seulement_les_preuves_de_chaque_affirmation(base):
    def verifier(messages):
        entrees = json.loads(messages[1]["content"])
        assert set(entrees) == {"A1", "A2", "A3"}
        for entree in entrees.values():
            assert set(entree) == {"affirmation", "phrases"}
            assert entree["phrases"] == [entree["affirmation"]]
        return json.dumps({k: dict(verdict="etayee", motif="test") for k in entrees})

    bilan = executer(essai.questions()["CTX-20"], essai.VOLETS["CTX-20"], base,
                     essai.simuler, verifier, groupe=True)
    assert bilan["apres"]["statut"] == "complete"


def test_comparatif_local_uniquement(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["essai", "--comparer"])
    essai.main()
    assert capsys.readouterr().out.splitlines()[-1].split()[-2:] == ["14", "10"]
    monkeypatch.setattr("sys.argv", ["essai", "--comparer", "--envoyer"])
    with pytest.raises(SystemExit):
        essai.main()


@pytest.mark.parametrize("ident, scenario", [
    *((ident, None) for ident in essai.VOLETS),
    *((ident, nom) for nom, ident in essai.SCENARIOS.items()),
])
def test_decoupage_automatique(base, ident, scenario):
    fixe = essai.simulation(base, ident, scenario)
    for groupe in (False, True):
        auto = essai.simulation(base, ident, scenario, groupe=groupe, automatique=True)
        for champ in ("statut", "sources"):
            assert auto["apres"][champ] == fixe["apres"][champ]
        if auto["avant"]["volets"]:
            assert list(auto["avant"]["volets"]) == list(essai.decouper(essai.questions()[ident]))
