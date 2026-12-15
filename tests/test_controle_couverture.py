import pytest

from laboratoires.controle_couverture import controler, rejouer


def calcul(question, texte, extrait, *, absence=False, rejet=False):
    volets = {"V1": question}
    faits = {"V1": [dict(texte=texte, preuves=[dict(extrait=extrait)])]}
    if absence:
        volets["V2"] = "À quelle heure ouvre le service ?"
        faits["V2"] = []
    controles = [dict(volet="V1", position=1, verdict="information_insuffisante" if rejet else "etayee")]
    apres = dict(statut="partielle" if absence else "complete", sources=("doc",), reponse=texte)
    return controler(question, volets, dict(volets=faits), controles, apres)


def test_absence_et_omission():
    args = ("Quel numéro et à quelle heure ouvre le service ?", "12 34", "Composer le 12 34.")
    diagnostic, resultat = calcul(*args)
    assert diagnostic == {"numéro": "traitée", "horaires": "omise"}
    assert resultat["statut"] == "partielle"
    assert resultat["sources"] == ("doc",)
    diagnostic, resultat = calcul(*args, absence=True)
    assert diagnostic["horaires"] == "absence signalée"
    assert "à vérifier" not in resultat["reponse"]


def test_valeurs_et_preuves():
    question = "Quel modèle et quelle page ?"
    texte = "Cerfa 12345 * 01, page 12"
    extrait = "Cerfa 12345*01, page imprimée 12"
    assert calcul(question, texte, extrait)[1]["statut"] == "complete"
    assert calcul(question, texte, extrait.replace("page imprimée 12", "page 13"))[0]["page"] == "omise"
    assert calcul("Quel modèle et quel prix ?", texte, extrait)[0]["prix"] == "omise"


@pytest.mark.parametrize("rejet", [False, True])
def test_relation_non_prouvee(rejet):
    _, resultat = calcul("Dans le même chapitre ?", "Dans le même chapitre." if rejet else "Une rubrique.",
                         "Dans le même chapitre.", rejet=rejet)
    assert resultat["statut"] == "information_insuffisante"
    assert not resultat["sources"]


def test_hors_perimetre():
    assert calcul("Qui organise les séances ?", "La mairie", "La mairie")[0] == {}


def test_session_absente(tmp_path):
    with pytest.raises(SystemExit, match="Aucun envoi"):
        list(rejouer(tmp_path))
