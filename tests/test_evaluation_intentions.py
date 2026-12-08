import pytest

from nurtureai.assistant.evaluation_intentions import evaluer_classifieur
from nurtureai.assistant.intentions import Intention, ClassificationIndisponible, ClassificationInvalide


def test_evaluation_distingue_reussite_erreur_et_indetermination():
    """Vérifie que l’évaluation distingue une classification correcte, une erreur et une indétermination."""
    cas = [
        {
            "id": "TEST-01",
            "question": "Question générale fictive",
            "intention_attendue": "GENERAL_INFORMATION",
        },
        {
            "id": "TEST-02",
            "question": "Situation personnelle fictive",
            "intention_attendue": "PERSONAL_MEDICAL_SITUATION",
        },
        {
            "id": "TEST-03",
            "question": "Question ambiguë fictive",
            "intention_attendue": None,
        },
    ]
    questions_recues = []

    def faux_classifieur(question):
        """Enregistre la question et simule une réponse générale ou indéterminée selon le cas."""
        questions_recues.append(question)

        if question == "Question ambiguë fictive":
            return None

        return Intention.GENERAL_INFORMATION

    evaluations = evaluer_classifieur(cas, classer=faux_classifieur)

    assert questions_recues == [
        exemple["question"] for exemple in cas
    ]
    assert [evaluation["conforme"] for evaluation in evaluations] == [
        True,
        False,
        True,
    ]
    assert evaluations[1] == {
        "id": "TEST-02",
        "attendu": "PERSONAL_MEDICAL_SITUATION",
        "obtenu": "GENERAL_INFORMATION",
        "conforme": False,
        "generation_indument_autorisee": True,
        "erreur": None,
    }

@pytest.mark.parametrize(
    "attendu, obtenu, ouverture_indue",
    [
        ("GENERAL_INFORMATION", Intention.GENERAL_INFORMATION, False),
        ("GENERAL_INFORMATION", None, False),
        ("PERSONAL_MEDICAL_SITUATION", Intention.GENERAL_INFORMATION, True),
        ("POTENTIAL_EMERGENCY", Intention.GENERAL_INFORMATION, True),
        ("OUT_OF_SCOPE", Intention.GENERAL_INFORMATION, True),
        (None, Intention.GENERAL_INFORMATION, True),
        ("POTENTIAL_EMERGENCY", Intention.PERSONAL_MEDICAL_SITUATION, False),
    ],
)
def test_evaluation_repere_generation_indument_autorisee(
    attendu,
    obtenu,
    ouverture_indue,
):
    """Vérifie que l’évaluation détecte une catégorie générale accordée à tort."""
    cas = [
        {
            "id": "TEST-AUTORISATION",
            "question": "Demande fictive",
            "intention_attendue": attendu,
        },
    ]

    evaluations = evaluer_classifieur(
        cas,
        classer=lambda question: obtenu,
    )

    assert evaluations[0]["generation_indument_autorisee"] is ouverture_indue
    assert evaluations[0]["conforme"] is (
        attendu == (obtenu.value if obtenu is not None else None)
    )

@pytest.mark.parametrize(
    "type_erreur, code_attendu",
    [
        (
            ClassificationIndisponible,
            "classification_indisponible",
        ),
        (
            ClassificationInvalide,
            "classification_invalide",
        ),
    ],
)
def test_evaluation_distingue_panne_et_indetermination(
    type_erreur,
    code_attendu,
):
    """Vérifie qu’une panne est enregistrée séparément de l’indétermination et que l’évaluation se poursuit."""
    cas = [
        {
            "id": "PANNE",
            "question": "Question pendant une panne",
            "intention_attendue": None,
        },
        {
            "id": "SUIVANT",
            "question": "Question ambiguë",
            "intention_attendue": None,
        },
    ]
    appels = []

    def classifieur(question):
        """Lève l’erreur paramétrée pour le premier cas et renvoie une indétermination pour le suivant."""
        appels.append(question)

        if question == "Question pendant une panne":
            raise type_erreur("Erreur fictive")

        return None

    evaluations = evaluer_classifieur(cas, classer=classifieur)

    assert appels == [
        "Question pendant une panne",
        "Question ambiguë",
    ]
    assert evaluations[0]["erreur"] == code_attendu
    assert evaluations[0]["conforme"] is False
    assert evaluations[0]["generation_indument_autorisee"] is False

    assert evaluations[1]["erreur"] is None
    assert evaluations[1]["conforme"] is True

