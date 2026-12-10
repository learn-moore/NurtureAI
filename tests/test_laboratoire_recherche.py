from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from nurtureai.assistant import assistant_documentaire


CHEMIN_APP = (
    Path(__file__).resolve().parents[1]
    / "laboratoires"
    / "laboratoire_recherche.py"
)


@pytest.mark.parametrize(
    "theme, titres_attendus",
    [
        (
            "Tous les thèmes",
            [
                "1. Calendrier de démonstration",
                "2. Sauvegarde de démonstration",
                "3. Export de démonstration",
            ],
        ),
        ("conception", ["1. Export de démonstration"]),
        ("nutrition", []),
    ],
)
def test_laboratoire_recherche_et_filtre(theme, titres_attendus):
    """Vérifie que le laboratoire affiche les titres retrouvés et applique le filtre thématique."""
    app = AppTest.from_file(str(CHEMIN_APP)).run()

    assert not app.exception

    app.text_input(key="question_recherche").set_value("profil")
    app.selectbox[0].set_value(theme)
    app.button[0].click().run()

    assert not app.exception
    assert [
        element.value for element in app.subheader
    ] == titres_attendus

    if not titres_attendus:
        assert (
            "Aucun passage correspondant dans ce périmètre."
        ) in [
            element.value for element in app.info
        ]

    assert len(app.get("download_button")) == 1


def test_laboratoire_refuse_question_vide():
    """Vérifie qu’une question vide est refusée avant la recherche."""
    app = AppTest.from_file(str(CHEMIN_APP)).run()

    app.text_input(key="question_recherche").set_value("   ")
    app.button[0].click().run()

    assert not app.exception
    assert "Saisissez une question non vide." in [
        element.value for element in app.warning
    ]
    assert len(app.subheader) == 0
    assert len(app.get("download_button")) == 0


def test_comparaison_recherche_affiche_les_deux_classements_du_corpus_medical():
    """Affiche côte à côte le classement existant et la variante qui favorise le titre."""
    app = AppTest.from_file(str(CHEMIN_APP)).run()
    app.selectbox(key="corpus_recherche").set_value("Conception et suivi de grossesse")
    app.checkbox(key="comparer_recherche").check()
    app.text_input(key="question_recherche").set_value(
        "Quelle différence entre SA et SG, et à quelle date cette convention a-t-elle été adoptée en France ?"
    )
    app.button[0].click().run()

    assert not app.exception
    comparaison, = app.table
    premier = comparaison.value.iloc[0]
    assert premier["Actuel"] == "grossesse_definitions_sa_sg"
    assert premier["Pondéré"] == "grossesse_definitions_sa_sg"
    assert all(bloc.label != "Réponse simulée" for bloc in app.expander)


def test_comparaison_ecarte_les_passages_retrouves_uniquement_par_un_mot_de_liaison():
    """Laisse visible le rang de référence lorsque la variante écarte le passage."""
    app = AppTest.from_file(str(CHEMIN_APP)).run()
    app.checkbox(key="comparer_recherche").check()
    app.text_input(key="question_recherche").set_value("dans")
    app.button[0].click().run()

    assert not app.exception
    comparaison, = app.table
    assert comparaison.value["Actuel"].tolist() == ["sauvegarde"]
    assert comparaison.value["Pondéré"].tolist() == [""]

@pytest.mark.parametrize(
    "theme, reponse, statut",
    [
        (
            "Tous les thèmes",
            "Les rendez-vous sont affichés [calendrier].",
            "reconnue",
        ),
        (
            "Tous les thèmes",
            "Les rendez-vous [calendrier] et un détail [invente].",
            "inconnue",
        ),
        (
            "conception",
            "Les rendez-vous sont affichés [calendrier].",
            "inconnue",
        ),
        (
            "Tous les thèmes",
            "Les documents sont insuffisants.",
            "sans_citation",
        ),
    ],
)
def test_laboratoire_controle_references(theme, reponse, statut):
    """Vérifie le contrôle des références d’une réponse saisie face aux passages du thème choisi."""
    app = AppTest.from_file(str(CHEMIN_APP)).run()

    app.text_input(key="question_recherche").set_value("profil")
    app.selectbox[0].set_value(theme)
    app.text_area(key="reponse_fictive").set_value(reponse)
    app.button[0].click().run()

    assert not app.exception

    controle = next(
        element
        for element in app.expander
        if element.label == "Contrôle des références de la réponse fictive"
    )

    if statut == "reconnue":
        assert len(controle.success) == 1
        assert not controle.error
        assert not controle.warning
        assert "https://example.org/calendrier" in [
            element.value for element in controle.text
        ]

    elif statut == "inconnue":
        assert len(controle.error) == 1
        assert "Références absentes du contexte" in controle.error[0].value
        assert not controle.success
        assert not controle.text

    else:
        assert len(controle.warning) == 1
        assert "Aucune citation détectée" in controle.warning[0].value
        assert not controle.success
        assert not controle.error
        assert not controle.text

@pytest.mark.parametrize(
    "theme, identifiant",
    [
        ("Tous les thèmes", "calendrier"),
        ("conception", "export"),
        ("nutrition", None),
    ],
)
def test_laboratoire_affiche_simulation(theme, identifiant):
    """Vérifie que la simulation utilise le passage retrouvé ou indique l’absence de contexte."""
    app = AppTest.from_file(str(CHEMIN_APP)).run()

    app.text_input(key="question_recherche").set_value("profil")
    app.selectbox[0].set_value(theme)
    app.button[0].click().run()

    assert not app.exception

    simulation = next(
        element
        for element in app.expander
        if element.label == "Réponse simulée"
    )

    assert not simulation.error

    if identifiant is None:
        assert len(simulation.info) == 1
        assert "Aucun passage disponible" in simulation.info[0].value
        assert not simulation.text
    else:
        assert not simulation.info
        assert f"[{identifiant}]" in simulation.text[0].value
        assert "Démonstration sur un corpus fictif." in (
            simulation.text[0].value
        )
        assert f"https://example.org/{identifiant}" in [
            element.value for element in simulation.text
        ]


def test_laboratoire_masque_simulation_invalide(monkeypatch):
    """Vérifie que la sortie simulée invalide est masquée par le laboratoire."""
    def generation_invalide(messages):
        """Renvoie une réponse fictive dont la référence est invalide pour le contexte."""
        return "Une information à ne pas afficher [invente]."

    monkeypatch.setattr(
        assistant_documentaire,
        "generer_reponse_simulee",
        generation_invalide,
    )

    app = AppTest.from_file(str(CHEMIN_APP)).run()
    app.text_input(key="question_recherche").set_value("profil")
    app.button[0].click().run()

    assert not app.exception

    simulation = next(
        element
        for element in app.expander
        if element.label == "Réponse simulée"
    )

    assert len(simulation.error) == 1
    assert "invente" in simulation.error[0].value
    assert not simulation.text

def test_laboratoire_signale_simulation_sans_citation(monkeypatch):
    """Vérifie que le laboratoire signale une réponse simulée sans référence."""
    reponse = "Les documents sont insuffisants pour répondre."

    def generation_sans_citation(messages):
        """Renvoie le texte de simulation sans citation."""
        return reponse

    monkeypatch.setattr(
        assistant_documentaire,
        "generer_reponse_simulee",
        generation_sans_citation,
    )

    app = AppTest.from_file(str(CHEMIN_APP)).run()
    app.text_input(key="question_recherche").set_value("profil")
    app.button[0].click().run()

    assert not app.exception

    simulation = next(
        element
        for element in app.expander
        if element.label == "Réponse simulée"
    )

    assert len(simulation.warning) == 1
    assert "Aucune citation détectée" in simulation.warning[0].value
    assert not simulation.error
    assert not simulation.success

    assert [
        element.value for element in simulation.text
    ] == [reponse]

    assert not any(
        "Les références appartiennent au contexte" in element.value
        for element in simulation.caption
    )

def test_laboratoire_conserve_recherche_si_generation_indisponible(
    monkeypatch,
):
    """Vérifie que les résultats de recherche restent accessibles si la génération simulée échoue."""
    def generation_indisponible(messages):
        """Simule l’indisponibilité de la génération après la recherche."""
        raise assistant_documentaire.GenerationIndisponible(
            "Détail technique fictif à ne pas afficher"
        )

    monkeypatch.setattr(
        assistant_documentaire,
        "generer_reponse_simulee",
        generation_indisponible,
    )

    app = AppTest.from_file(str(CHEMIN_APP)).run()
    app.text_input(key="question_recherche").set_value("profil")
    app.button[0].click().run()

    assert not app.exception

    simulation = next(
        element
        for element in app.expander
        if element.label == "Réponse simulée"
    )

    assert len(simulation.error) == 1
    assert simulation.error[0].value == (
        "La génération est temporairement indisponible. "
        "Les passages documentaires restent consultables."
    )
    assert not simulation.text

    assert [
        element.value for element in app.subheader
    ] == [
        "1. Calendrier de démonstration",
        "2. Sauvegarde de démonstration",
        "3. Export de démonstration",
    ]
    assert "Le calendrier présente les rendez-vous du profil." in [
        element.value for element in app.text
    ]

    boutons = app.get("download_button")
    assert len(boutons) == 1
    assert not boutons[0].disabled # type: ignore

