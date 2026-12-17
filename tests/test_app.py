import pytest

from datetime import date, timedelta, datetime, timezone
from streamlit.testing.v1 import AppTest

from nurtureai.modeles import UserProfile, PregnancyJourney, Appointment, ConceptionJourney
from nurtureai.stockage.persistance import exporter_profil, importer_profil

def app_mon_suivi():
    """Construit un test Streamlit qui ouvre la page Mon suivi de l’application."""
    return AppTest.from_file("../app.py").switch_page("ecrans/mon_suivi.py")


def ecran_affiche(app):
    """Identifie le formulaire rendu par Mon suivi."""
    if any(element.key == "methode_datation_grossesse" for element in app.radio):
        return "Grossesse en cours"
    if any(element.key == "conception_regularite" for element in app.radio):
        return "Projet de conception"
    return None


def choisir_ecran_de_test(app, ecran):
    """Sélectionne le contexte des anciens tests unitaires des formulaires."""
    app.session_state["ecran_de_test"] = ecran
    return app.run()


@pytest.fixture(autouse=True)
def isoler_anciens_tests_de_formulaire(monkeypatch):
    """Permet aux tests historiques de cibler les formulaires indépendamment de la navigation."""
    import streamlit as st
    import ecrans

    ecran_reel = ecrans.ecran_du_parcours

    def ecran_simule(parcours):
        """Utilise un écran forcé uniquement quand le scénario de test le demande."""
        return st.session_state.get("ecran_de_test", ecran_reel(parcours) or "Projet de conception")

    monkeypatch.setattr(ecrans, "ecran_du_parcours", ecran_simule)


@pytest.mark.parametrize(
    "type_parcours, ecran",
    [("conception", "Projet de conception"), ("pregnancy", "Grossesse en cours")],
)
def test_accueil_demarre_le_suivi_choisi(type_parcours, ecran):
    """Vérifie que le parcours choisi à l’accueil devient actif et ouvre l’écran correspondant."""
    app = AppTest.from_file("../app.py").run(timeout=20)
    assert not app.exception
    assert "Accueil" in [element.value for element in app.header]
    assert "Mes données" in [element.value for element in app.sidebar.subheader]
    assert "Mes données" not in [element.value for element in app.main.subheader]
    aide = next(element for element in app.main.expander if element.label == "Besoin d’aide en urgence ?")
    assert list(app.main).index(app.button(key=f"accueil_demarrer_{type_parcours}")) < list(app.main).index(aide)

    app.button(key=f"accueil_demarrer_{type_parcours}").click().run()

    assert not app.exception
    profil = app.session_state["profil"]
    parcours, = profil.journeys
    assert parcours.id == profil.active_journey_id
    assert parcours.type == type_parcours
    assert ecran_affiche(app) == ecran
    assert not any(element.key == "ecran_consulte" for element in app.radio)


def test_accueil_reprend_le_profil_restaure(monkeypatch):
    """Vérifie que l’accueil retrouve le profil local et reprend son suivi avec la DPA sauvegardée."""
    from nurtureai.stockage import stockage_navigateur

    profil = UserProfile().demarrer_parcours("pregnancy", date(2026, 1, 1))
    profil = profil.renseigner_reperes_actifs(
        PregnancyJourney(
            dating_method="due_date",
            estimated_due_date=date(2026, 10, 20),
        )
    )
    monkeypatch.setattr(
        stockage_navigateur,
        "lire_sauvegarde_initiale",
        lambda: {"lecture": "ok", "texte": exporter_profil(profil)},
    )

    app = AppTest.from_file("../app.py").run()
    assert not app.exception
    assert "Grossesse" in [element.value for element in app.subheader]
    assert "Date prévue d’accouchement renseignée : 20/10/2026." in [
        element.value for element in app.markdown
    ]
    assert not any(bouton.key.startswith("accueil_demarrer_") for bouton in app.button if bouton.key)
    app.button(key="accueil_reprendre_suivi").click().run()

    assert not app.exception
    assert app.session_state["profil"] == profil
    assert ecran_affiche(app) == "Grossesse en cours"
    assert "DPA renseignée : 20/10/2026" in [element.value for element in app.markdown]


def test_accueil_presente_la_fiche_de_la_semaine(monkeypatch):
    """Affiche une fiche disponible à partir des repères restaurés dès l’accueil."""
    from nurtureai.stockage import stockage_navigateur

    date_origine = date.today() - timedelta(weeks=20)
    profil = UserProfile().demarrer_parcours("pregnancy", date_origine)
    profil = profil.renseigner_reperes_actifs(
        PregnancyJourney(dating_method="last_period", last_period_date=date_origine)
    )
    monkeypatch.setattr(
        stockage_navigateur,
        "lire_sauvegarde_initiale",
        lambda: {"lecture": "ok", "texte": exporter_profil(profil)},
    )

    app = AppTest.from_file("../app.py").run()

    assert not app.exception
    assert "Datation estimée : 20 SA révolues." in [element.value for element in app.markdown]
    assert any(element.proto.label.startswith("20 SA ·") for element in app.get("page_link"))


@pytest.mark.parametrize("avec_rendez_vous_a_venir", [False, True])
def test_accueil_ouvre_le_prochain_rendez_vous_du_parcours_actif(avec_rendez_vous_a_venir):
    """Ignore les fiches passées, sans date ou archivées et ouvre la première fiche à venir."""
    jour = date.today()
    profil = UserProfile().demarrer_parcours("conception", jour - timedelta(days=3))
    profil = profil.ajouter_rendez_vous(Appointment(journey_id=profil.active_journey_id, date=jour))
    profil = profil.changer_parcours("pregnancy", jour - timedelta(days=2))
    for date_rdv in (None, jour - timedelta(days=1)):
        profil = profil.ajouter_rendez_vous(Appointment(journey_id=profil.active_journey_id, date=date_rdv))

    if avec_rendez_vous_a_venir:
        for date_rdv in (jour + timedelta(days=5), jour):
            fiche = Appointment(journey_id=profil.active_journey_id, date=date_rdv, appointment_type="ultrasound")
            profil = profil.ajouter_rendez_vous(fiche)

    app = AppTest.from_file("../app.py").run()
    app.session_state["profil"] = profil
    app.run()

    assert not app.exception
    if avec_rendez_vous_a_venir:
        assert f"{jour:%d/%m/%Y} · Échographie" in [element.value for element in app.markdown]
        app.button(key="accueil_prochain_rdv").click().run()
        assert not app.exception
        assert app.session_state["fiche_rdv_demandee"] == fiche.id
        fiche_ouverte = next(bloc for bloc in app.expander if bloc.label.startswith("Fiche "))
        assert fiche_ouverte.proto.expanded
        assert f"Échographie ({jour:%d/%m/%Y})" in fiche_ouverte.label
    else:
        assert all(bouton.key != "accueil_prochain_rdv" for bouton in app.button)

    assert app.session_state["profil"] == profil


@pytest.fixture(autouse=True)
def simuler_stockage_navigateur(monkeypatch):
    """Remplace le stockage navigateur par une réponse modifiable et une lecture initiale vide."""
    from nurtureai.stockage import stockage_navigateur

    reponse = {
        "lecture": "ok",
        "texte": "",
        "erreur_operation": None,
    }

    def faux_stockage(json_propose, *, cle_stockage, key, on_effacement, sauvegarde_auto=False,):
        """Renvoie une copie de la réponse navigateur simulée pour le rendu courant."""
        return reponse.copy()

    monkeypatch.setattr(
        stockage_navigateur,
        "afficher_stockage_navigateur",
        faux_stockage,
    )

    monkeypatch.setattr(
        stockage_navigateur,
        "lire_sauvegarde_initiale",
        lambda: {"lecture": "ok", "texte": ""},
    )

    return reponse

def confirmer_ecriture_transition(app, stockage):
    """Simule la relecture du candidat et vérifie que la transition installe ce profil en session."""
    candidat, export_candidat = app.session_state["transition_en_attente"]
    assert app.session_state["profil"].active_journey_id != (
        candidat.active_journey_id
    )

    stockage["texte"] = export_candidat
    app.run()

    assert not app.exception
    assert "transition_en_attente" not in app.session_state
    assert app.session_state["profil"] == candidat

def test_reperes_grossesse_conserves_apres_changement_parcours():
    """Vérifie que les repères grossesse restent disponibles lorsque l’utilisateur change d’écran."""
    app = app_mon_suivi().run()
    assert not app.exception

    # Ouvrir le parcours grossesse.
    choisir_ecran_de_test(app, "Grossesse en cours")

    # Saisir une date située 65 jours avant aujourd'hui.
    dernieres_regles = date.today() - timedelta(days=65)
    app.date_input(key="date_regles_grossesse").set_value(
        dernieres_regles
    )

    # Valider le formulaire.
    app.button[0].click().run()

    assert not app.exception
    assert len(app.metric) == 2
    assert app.metric[0].value == "9 SA + 2 jours"
    assert app.metric[1].value == "7 SG + 2 jours"

    # Aller au parcours conception, puis revenir.
    choisir_ecran_de_test(app, "Projet de conception")
    choisir_ecran_de_test(app, "Grossesse en cours")

    assert not app.exception
    assert len(app.metric) == 2
    assert app.metric[0].value == "9 SA + 2 jours"
    assert (
        app.date_input(key="date_regles_grossesse").value == dernieres_regles
    )

def test_dpa_conservee_apres_changement_parcours():
    """Vérifie qu’une DPA saisie reste disponible lors du retour à l’écran grossesse."""
    app = app_mon_suivi().run()

    choisir_ecran_de_test(app, "Grossesse en cours")

    app.radio(key="methode_datation_grossesse").set_value("dpa").run()

    dpa = date.today() + timedelta(days=100)
    app.date_input(key="date_accouchement_grossesse").set_value(dpa)
    app.button[0].click().run()

    assert not app.exception
    assert len(app.metric) == 0

    choisir_ecran_de_test(app, "Projet de conception")
    choisir_ecran_de_test(app, "Grossesse en cours")

    assert not app.exception
    assert app.radio(key="methode_datation_grossesse").value == "dpa"
    assert app.date_input(key="date_accouchement_grossesse").value == dpa
    assert len(app.metric) == 0

def test_date_vide_ne_remplace_pas_les_reperes_valides():
    """Vérifie qu’une date vidée dans le formulaire ne remplace pas les repères déjà enregistrés."""
    app = app_mon_suivi().run()
    choisir_ecran_de_test(app, "Grossesse en cours")

    # Enregistrer une première saisie valide.
    dernieres_regles = date.today() - timedelta(days=65)
    app.date_input(key="date_regles_grossesse").set_value(
        dernieres_regles
    )
    app.button[0].click().run()

    assert not app.exception
    assert app.metric[0].value == "9 SA + 2 jours"

    # Vider le champ et soumettre à nouveau.
    app.date_input(key="date_regles_grossesse").set_value(None)
    app.button[0].click().run()

    assert not app.exception
    assert len(app.error) == 1
    assert app.error[0].value == "Renseignez une date pour continuer."

    # Les derniers repères valides doivent rester présents.
    assert (
        app.session_state["suivi_grossesse"]["date_reference"]
        == dernieres_regles
    )
    assert app.metric[0].value == "9 SA + 2 jours"

def test_changement_methode_sans_validation_conserve_les_reperes():
    """Vérifie qu’un changement de méthode non validé ne modifie pas les repères enregistrés."""
    app = app_mon_suivi().run()
    choisir_ecran_de_test(app, "Grossesse en cours")

    # Valider des repères fondés sur les dernières règles.
    dernieres_regles = date.today() - timedelta(days=65)
    app.date_input(key="date_regles_grossesse").set_value(
        dernieres_regles
    )
    app.button[0].click().run()

    assert not app.exception
    assert app.metric[0].value == "9 SA + 2 jours"

    # Choisir la méthode DPA sans soumettre le formulaire.
    app.radio(key="methode_datation_grossesse").set_value("dpa").run()

    assert not app.exception
    assert app.radio(key="methode_datation_grossesse").value == "dpa"

    # Les résultats doivent toujours utiliser la saisie validée.
    suivi = app.session_state["suivi_grossesse"]

    assert suivi["methode_datation"] == "dernieres_regles"
    assert suivi["date_reference"] == dernieres_regles
    assert app.metric[0].value == "9 SA + 2 jours"

@pytest.mark.parametrize(
    "methode, cle_date, decalage",
    [
        ("dernieres_regles", "date_regles_grossesse", -65),
        ("dpa", "date_accouchement_grossesse", 100),
    ],
)
def test_effacement_reperes_grossesse(methode, cle_date, decalage):
    """Vérifie l’effacement des repères grossesse pour les deux méthodes de datation."""
    app = app_mon_suivi().run()
    choisir_ecran_de_test(app, "Grossesse en cours")

    app.radio(key="methode_datation_grossesse").set_value(methode).run()

    date_saisie = date.today() + timedelta(days=decalage)
    app.date_input(key=cle_date).set_value(date_saisie)
    app.button[0].click().run()

    assert not app.exception
    assert app.session_state["suivi_grossesse"] is not None

    # L'effacement nécessite une confirmation.
    assert app.button(key="effacer_reperes_grossesse").disabled

    app.checkbox(key="confirmer_effacement_grossesse").check().run()

    assert not app.button(key="effacer_reperes_grossesse").disabled

    # Effacer les données validées et remettre le formulaire à zéro.
    app.button(key="effacer_reperes_grossesse").click().run()

    assert not app.exception
    assert app.session_state["suivi_grossesse"] is None
    assert app.radio(key="methode_datation_grossesse").value == "dernieres_regles"
    assert app.date_input(key="date_regles_grossesse").value is None
    assert len(app.metric) == 0

    # Vérifier qu'un changement de parcours ne restaure rien.
    choisir_ecran_de_test(app, "Projet de conception")
    choisir_ecran_de_test(app, "Grossesse en cours")

    assert not app.exception
    assert app.session_state["suivi_grossesse"] is None
    assert app.date_input(key="date_regles_grossesse").value is None

def test_effacement_conception_preserve_grossesse():
    """Vérifie que l’effacement des repères conception préserve les données de grossesse."""
    app = app_mon_suivi().run()

    # Enregistrer des repères grossesse.
    choisir_ecran_de_test(app, "Grossesse en cours")

    date_grossesse = date.today() - timedelta(days=65)
    app.date_input(key="date_regles_grossesse").set_value(date_grossesse)
    app.button[0].click().run()

    assert not app.exception
    assert app.metric[0].value == "9 SA + 2 jours"

    # Enregistrer des repères conception.
    choisir_ecran_de_test(app, "Projet de conception")

    app.date_input(key="conception_dernieres_regles").set_value(
        date.today() - timedelta(days=10)
    )
    app.number_input(key="conception_duree_cycle").set_value(30)
    app.number_input(key="conception_duree_regles").set_value(6)
    app.radio(key="conception_regularite").set_value("Irrégulier")
    app.button[0].click().run()

    assert not app.exception
    assert app.session_state["suivi_conception"] is not None

    # Confirmer puis effacer uniquement le suivi conception.
    assert app.button(key="effacer_reperes_conception").disabled

    app.checkbox(key="confirmer_effacement_conception").check().run()

    assert not app.button(key="effacer_reperes_conception").disabled

    app.button(key="effacer_reperes_conception").click().run()

    assert not app.exception
    assert app.session_state["suivi_conception"] is None
    assert app.date_input(key="conception_dernieres_regles").value is None
    assert app.number_input(key="conception_duree_cycle").value == 28
    assert app.number_input(key="conception_duree_regles").value == 5
    assert app.radio(key="conception_regularite").value == "Je ne sais pas"
    assert len(app.metric) == 0

    # Le suivi grossesse doit rester disponible.
    choisir_ecran_de_test(app, "Grossesse en cours")

    assert not app.exception
    assert app.session_state["suivi_grossesse"]["date_reference"] == date_grossesse
    assert app.metric[0].value == "9 SA + 2 jours"

    # Le suivi conception effacé ne doit pas réapparaître.
    choisir_ecran_de_test(app, "Projet de conception")

    assert not app.exception
    assert app.session_state["suivi_conception"] is None
    assert app.date_input(key="conception_dernieres_regles").value is None
    assert len(app.metric) == 0

def test_consulter_autre_ecran_ne_change_pas_parcours_actif():
    """Vérifie qu’ouvrir un autre écran de suivi ne change pas le parcours actif."""
    app = app_mon_suivi().run()

    assert not app.exception
    assert app.session_state["profil"].active_journey_id is None

    # Démarrer un parcours conception.
    app.button(key="demarrer_parcours").click().run()

    assert not app.exception

    profil = app.session_state["profil"]
    identifiant_actif = profil.active_journey_id

    assert len(profil.journeys) == 1
    assert profil.journeys[0].type == "conception"
    assert identifiant_actif == profil.journeys[0].id

    # Consulter l'écran grossesse.
    choisir_ecran_de_test(app, "Grossesse en cours")

    assert not app.exception

    profil = app.session_state["profil"]

    assert profil.active_journey_id == identifiant_actif
    assert len(profil.journeys) == 1
    assert profil.journeys[0].type == "conception"

    # Aucun bouton ne doit proposer un deuxième démarrage.
    assert all(
        bouton.key != "demarrer_parcours"
        for bouton in app.button
    )

def test_terminer_parcours_conserve_historique():
    """Vérifie que la clôture conserve le parcours terminé dans l’historique."""
    app = app_mon_suivi().run()

    app.button(key="demarrer_parcours").click().run()

    identifiant = app.session_state["profil"].active_journey_id

    assert app.button(key="terminer_parcours_actif").disabled

    app.checkbox(key="confirmer_fin_parcours").check().run()
    app.button(key="terminer_parcours_actif").click().run()

    assert not app.exception

    profil = app.session_state["profil"]

    assert profil.active_journey_id is None
    assert len(profil.journeys) == 1
    assert profil.journeys[0].id == identifiant
    assert profil.journeys[0].status == "completed"
    assert profil.journeys[0].end_date == date.today()
    assert app.button(key="demarrer_parcours") is not None

@pytest.mark.parametrize(
    "ecran_depart, ecran_consulte, ancien_type, nouveau_type",
    [
        (
            "Projet de conception",
            "Grossesse en cours",
            "conception",
            "pregnancy",
        ),
        (
            "Grossesse en cours",
            "Projet de conception",
            "pregnancy",
            "conception",
        ),
    ],
)
def test_transition_depuis_parcours_actif(ecran_depart, ecran_consulte, ancien_type, nouveau_type, simuler_stockage_navigateur,):
    """Vérifie que la transition part du parcours actif même si un autre écran est consulté."""
    app = app_mon_suivi().run()

    # Démarrer le parcours choisi.
    choisir_ecran_de_test(app, ecran_depart)
    app.button(key="demarrer_parcours").click().run()

    assert not app.exception

    ancien_identifiant = app.session_state["profil"].active_journey_id

    # Consulter l'autre écran ne doit pas déterminer la transition.
    choisir_ecran_de_test(app, ecran_consulte)

    assert app.button(key="changer_parcours_actif").disabled

    app.checkbox(key="confirmer_changement_parcours").check().run()

    assert not app.button(key="changer_parcours_actif").disabled

    app.button(key="changer_parcours_actif").click().run()
    confirmer_ecriture_transition(app, simuler_stockage_navigateur)

    assert not app.exception

    profil = app.session_state["profil"]
    assert len(profil.journeys) == 2

    ancien, nouveau = profil.journeys

    assert ancien.id == ancien_identifiant
    assert ancien.type == ancien_type
    assert ancien.status == "completed"
    assert ancien.end_date == date.today()

    assert nouveau.type == nouveau_type
    assert nouveau.status == "active"
    assert nouveau.start_date == date.today()
    assert nouveau.id != ancien.id
    assert profil.active_journey_id == nouveau.id

    # La confirmation doit être renouvelée pour une autre transition.
    assert not app.checkbox(key="confirmer_changement_parcours").value
    assert app.button(key="changer_parcours_actif").disabled

def test_transition_ouvre_ecran_du_nouveau_parcours(simuler_stockage_navigateur,):
    """Vérifie qu’après la confirmation du stockage l’écran du nouveau parcours s’ouvre."""
    app = app_mon_suivi().run()

    # Démarrer en conception et rester sur cet écran.
    app.button(key="demarrer_parcours").click().run()

    assert ecran_affiche(app) == "Projet de conception"

    # Passer à la grossesse.
    app.checkbox(key="confirmer_changement_parcours").check().run()
    app.button(key="changer_parcours_actif").click().run()
    confirmer_ecriture_transition(app, simuler_stockage_navigateur)

    assert not app.exception
    assert ecran_affiche(app) == "Grossesse en cours"
    assert app.date_input(key="date_regles_grossesse").value is None
    assert app.session_state["suivi_grossesse"] is None

    # Revenir à un nouveau parcours conception.
    app.checkbox(key="confirmer_changement_parcours").check().run()
    app.button(key="changer_parcours_actif").click().run()
    confirmer_ecriture_transition(app, simuler_stockage_navigateur)

    assert not app.exception
    assert ecran_affiche(app) == "Projet de conception"

def test_reperes_conception_conserves_apres_transition(simuler_stockage_navigateur,):
    """Vérifie que les repères conception restent attachés au parcours clôturé après la transition."""
    app = app_mon_suivi().run()

    # Démarrer le parcours conception.
    app.button(key="demarrer_parcours").click().run()

    # Valider les repères du formulaire.
    dernieres_regles = date.today() - timedelta(days=12)

    app.date_input(key="conception_dernieres_regles").set_value(
        dernieres_regles
    )
    app.number_input(key="conception_duree_cycle").set_value(30)
    app.number_input(key="conception_duree_regles").set_value(6)
    app.radio(key="conception_regularite").set_value("Irrégulier")
    app.button[0].click().run()

    # Rattacher les repères au parcours actif.
    app.button(key="enregistrer_reperes_conception").click().run()

    assert not app.exception

    profil = app.session_state["profil"]
    ancien_identifiant = profil.active_journey_id
    reperes = profil.journeys[0].details

    assert reperes is not None
    assert reperes.last_period_date == dernieres_regles
    assert reperes.average_cycle_length == 30
    assert reperes.period_length == 6
    assert reperes.cycle_regularity == "irregular"

    # Passer au parcours grossesse.
    app.checkbox(key="confirmer_changement_parcours").check().run()
    app.button(key="changer_parcours_actif").click().run()
    confirmer_ecriture_transition(app, simuler_stockage_navigateur)

    assert not app.exception

    profil = app.session_state["profil"]
    ancien, nouveau = profil.journeys

    assert ancien.id == ancien_identifiant
    assert ancien.status == "completed"
    assert ancien.details == reperes

    assert nouveau.type == "pregnancy"
    assert nouveau.status == "active"
    assert nouveau.details is None
    assert profil.active_journey_id == nouveau.id
    assert app.date_input(key="date_regles_grossesse").value == dernieres_regles
    assert app.session_state["suivi_grossesse"] is None

    date_modifiee = date.today() - timedelta(days=65)
    app.date_input(key="date_regles_grossesse").set_value(date_modifiee)
    validation = next(
        bouton for bouton in app.button if bouton.label == "Valider mes repères"
    )
    validation.click().run()

    assert not app.exception
    assert app.metric[0].value == "9 SA + 2 jours"
    ancien_apres_validation = app.session_state["profil"].journeys[0]
    assert ancien_apres_validation.details == reperes


@pytest.mark.parametrize(
    "methode_formulaire, cle_date, decalage, methode_modele",
    [
        (
            "dernieres_regles",
            "date_regles_grossesse",
            -65,
            "last_period",
        ),
        (
            "dpa",
            "date_accouchement_grossesse",
            100,
            "due_date",
        ),
    ],
)
def test_enregistrer_reperes_grossesse(
    methode_formulaire,
    cle_date,
    decalage,
    methode_modele,
):
    """Vérifie que la validation du formulaire de grossesse enregistre les repères de la méthode choisie."""
    app = app_mon_suivi().run()

    # Démarrer un parcours grossesse.
    choisir_ecran_de_test(app, "Grossesse en cours")
    app.button(key="demarrer_parcours").click().run()

    # Saisir et valider les repères.
    app.radio(key="methode_datation_grossesse").set_value(
        methode_formulaire
    ).run()

    date_saisie = date.today() + timedelta(days=decalage)
    app.date_input(key=cle_date).set_value(date_saisie)
    app.button[0].click().run()

    # Enregistrer dans le parcours actif.
    app.button(key="enregistrer_reperes_grossesse").click().run()

    assert not app.exception
    assert not app.error

    profil = app.session_state["profil"]
    reperes = profil.journeys[0].details

    assert reperes is not None
    assert reperes.dating_method == methode_modele

    if methode_modele == "last_period":
        assert reperes.last_period_date == date_saisie
        assert reperes.estimated_due_date is None
    else:
        assert reperes.estimated_due_date == date_saisie
        assert reperes.last_period_date is None

    # Terminer le parcours sans perdre les repères.
    app.checkbox(key="confirmer_fin_parcours").check().run()
    app.button(key="terminer_parcours_actif").click().run()

    assert not app.exception

    profil = app.session_state["profil"]

    assert profil.active_journey_id is None
    assert profil.journeys[0].status == "completed"
    assert profil.journeys[0].details == reperes

@pytest.mark.parametrize(
    "methode, cle_date, decalage",
    [
        ("dernieres_regles", "date_regles_grossesse", -65),
        ("dpa", "date_accouchement_grossesse", 100),
    ],
)
def test_reprendre_reperes_grossesse(methode, cle_date, decalage):
    """Vérifie que la reprise des repères grossesse rétablit la méthode et la date enregistrées."""
    app = app_mon_suivi().run()

    # Créer le parcours et enregistrer ses repères.
    choisir_ecran_de_test(app, "Grossesse en cours")
    app.button(key="demarrer_parcours").click().run()

    app.radio(key="methode_datation_grossesse").set_value(methode).run()

    date_saisie = date.today() + timedelta(days=decalage)
    app.date_input(key=cle_date).set_value(date_saisie)
    app.button[0].click().run()

    app.button(key="enregistrer_reperes_grossesse").click().run()

    assert not app.exception
    assert not app.error

    profil_enregistre = app.session_state["profil"]

    # Réinitialiser uniquement la saisie temporaire.
    app.checkbox(key="confirmer_effacement_grossesse").check().run()
    app.button(key="effacer_reperes_grossesse").click().run()

    assert app.session_state["suivi_grossesse"] is None
    assert app.date_input(key="date_regles_grossesse").value is None

    # Reprendre les repères du parcours actif.
    app.button(key="reprendre_reperes_grossesse").click().run()

    assert not app.exception
    assert app.radio(key="methode_datation_grossesse").value == methode
    assert app.date_input(key=cle_date).value == date_saisie

    # Les métriques affichées proviennent uniquement du parcours enregistré.
    assert app.session_state["suivi_grossesse"] is None
    assert app.metric
    assert all("(suivi actif)" in mesure.label for mesure in app.metric)

    # Le profil enregistré reste inchangé.
    assert app.session_state["profil"] == profil_enregistre

    # La personne peut ensuite valider les champs restaurés.
    app.button[0].click().run()

    assert not app.exception
    assert not app.error
    assert (
        app.session_state["suivi_grossesse"]["date_reference"]
        == date_saisie
    )

def test_import_remplace_profil_apres_confirmation():
    """Vérifie que l’import remplace le profil uniquement après confirmation."""
    app = app_mon_suivi().run()

    # Créer un profil et une saisie temporaire dans l'application.
    app.button(key="demarrer_parcours").click().run()
    app.date_input(key="conception_dernieres_regles").set_value(
        date.today() - timedelta(days=10)
    )
    app.button[0].click().run()

    assert not app.exception
    assert app.session_state["suivi_conception"] is not None

    profil_initial = app.session_state["profil"]

    # Préparer un autre profil à importer.
    profil_attendu = UserProfile().demarrer_parcours(
        "pregnancy",
        date.today(),
    )
    profil_attendu = profil_attendu.renseigner_reperes_actifs(
        PregnancyJourney(
            dating_method="due_date",
            estimated_due_date=date.today() + timedelta(days=100),
        )
    )

    contenu = exporter_profil(profil_attendu).encode("utf-8")

    # Sélectionner le fichier ne doit rien remplacer.
    app.file_uploader(key="fichier_import").upload(
        "profil-test.json",
        contenu,
        "application/json",
    ).run()

    assert not app.exception
    assert not app.error
    assert app.session_state["profil"] == profil_initial
    assert app.button(key="appliquer_import").disabled

    # Cocher la confirmation ne suffit pas non plus.
    app.checkbox(key="confirmer_import").check().run()

    assert app.session_state["profil"] == profil_initial
    assert not app.button(key="appliquer_import").disabled

    # Seul le clic applique le remplacement.
    app.button(key="appliquer_import").click().run()

    assert not app.exception
    assert not app.error
    assert app.session_state["profil"] == profil_attendu

    assert app.session_state["suivi_conception"] is None
    assert app.session_state["suivi_grossesse"] is None
    assert ecran_affiche(app) == "Grossesse en cours"
    assert app.date_input(key="date_regles_grossesse").value is None

    assert not app.checkbox(key="confirmer_import").value
    assert app.button(key="appliquer_import").disabled

def test_changer_fichier_annule_confirmation_import():
    """Vérifie qu’un nouveau fichier annule la confirmation donnée pour le précédent."""
    app = app_mon_suivi().run()
    app.button(key="demarrer_parcours").click().run()

    profil_initial = app.session_state["profil"]

    premier_profil = UserProfile().demarrer_parcours(
        "conception",
        date.today(),
    )
    second_profil = UserProfile().demarrer_parcours(
        "pregnancy",
        date.today(),
    )

    # Sélectionner un premier fichier et confirmer.
    app.file_uploader(key="fichier_import").set_value(
        (
            "premier.json",
            exporter_profil(premier_profil).encode("utf-8"),
            "application/json",
        )
    ).run()

    assert not app.exception
    assert not app.error

    app.checkbox(key="confirmer_import").check().run()

    assert not app.button(key="appliquer_import").disabled

    # Remplacer le fichier sélectionné par un autre.
    app.file_uploader(key="fichier_import").set_value(
        (
            "second.json",
            exporter_profil(second_profil).encode("utf-8"),
            "application/json",
        )
    ).run()

    assert not app.exception
    assert not app.error
    assert not app.checkbox(key="confirmer_import").value
    assert app.button(key="appliquer_import").disabled
    assert app.session_state["profil"] == profil_initial

    # Confirmer à nouveau, puis importer le second fichier.
    app.checkbox(key="confirmer_import").check().run()
    app.button(key="appliquer_import").click().run()

    assert not app.exception
    assert app.session_state["profil"] == second_profil

@pytest.mark.parametrize(
    "contenu",
    [
        b"ceci n'est pas du JSON",
        b'{"schema_version": 2, "profil": {}}',
        b'{"schema_version": 1, "profil": {}}',
        b"\xff\xfe",
    ],
)
def test_import_invalide_preserve_profil(contenu):
    """Vérifie qu’un contenu d’import invalide laisse le profil courant intact."""
    app = app_mon_suivi().run()
    app.button(key="demarrer_parcours").click().run()

    profil_initial = app.session_state["profil"]

    app.file_uploader(key="fichier_import").set_value(
        (
            "export-invalide.json",
            contenu,
            "application/json",
        )
    ).run()

    assert not app.exception
    assert len(app.error) == 1
    assert app.session_state["profil"] == profil_initial

    assert all(
        bouton.key != "appliquer_import"
        for bouton in app.button
    )

def test_effacement_complet_apres_import():
    """Vérifie que l’effacement complet supprime aussi les données d’un profil importé."""
    app = app_mon_suivi().run()

    profil_importe = UserProfile().demarrer_parcours(
        "pregnancy",
        date.today(),
    )

    # Importer un profil.
    app.file_uploader(key="fichier_import").upload(
        "profil-test.json",
        exporter_profil(profil_importe).encode("utf-8"),
        "application/json",
    ).run()

    app.checkbox(key="confirmer_import").check().run()
    app.button(key="appliquer_import").click().run()

    assert not app.exception
    assert app.session_state["profil"] == profil_importe

    # L'effacement nécessite sa propre confirmation.
    assert app.button(key="effacer_profil_complet").disabled

    app.checkbox(key="confirmer_effacement_total").check().run()
    app.button(key="effacer_profil_complet").click().run()

    assert not app.exception

    profil_vide = app.session_state["profil"]

    assert profil_vide.id != profil_importe.id
    assert profil_vide.journeys == ()
    assert profil_vide.active_journey_id is None

    assert app.session_state["suivi_conception"] is None
    assert app.session_state["suivi_grossesse"] is None
    assert app.file_uploader(key="fichier_import").value is None

    assert not app.checkbox(key="confirmer_effacement_total").value
    assert app.button(key="effacer_profil_complet").disabled

    # Une nouvelle exécution ne doit rien restaurer.
    app.run()

    assert not app.exception
    assert app.session_state["profil"] == profil_vide
    assert app.file_uploader(key="fichier_import").value is None

def test_nouveau_parcours_conception_demarre_sans_anciens_reperes(simuler_stockage_navigateur,):
    """Vérifie qu’un nouveau parcours conception ne reprend pas les anciens repères."""
    app = app_mon_suivi().run()

    # Créer un premier parcours conception et enregistrer ses repères.
    app.button(key="demarrer_parcours").click().run()

    ancienne_date = date.today() - timedelta(days=12)

    app.date_input(key="conception_dernieres_regles").set_value(
        ancienne_date
    )
    app.number_input(key="conception_duree_cycle").set_value(30)
    app.number_input(key="conception_duree_regles").set_value(6)
    app.radio(key="conception_regularite").set_value("Irrégulier")
    app.button[0].click().run()

    app.button(key="enregistrer_reperes_conception").click().run()

    assert not app.exception
    assert not app.error

    anciens_reperes = app.session_state["profil"].journeys[0].details

    # Passer en grossesse, puis démarrer un nouveau parcours conception.
    for _ in range(2):
        app.checkbox(key="confirmer_changement_parcours").check().run()
        app.button(key="changer_parcours_actif").click().run()
        confirmer_ecriture_transition(app, simuler_stockage_navigateur)

        assert not app.exception

    profil = app.session_state["profil"]

    assert len(profil.journeys) == 3

    ancien = profil.journeys[0]
    nouveau = profil.journeys[2]

    # L'ancien parcours conserve ses repères.
    assert ancien.status == "completed"
    assert ancien.details == anciens_reperes
    assert ancien.details.last_period_date == ancienne_date

    # Le nouveau parcours est actif, sans repères hérités.
    assert nouveau.type == "conception"
    assert nouveau.status == "active"
    assert nouveau.details is None
    assert profil.active_journey_id == nouveau.id

    # Le formulaire est lui aussi réinitialisé.
    assert app.session_state["suivi_conception"] is None
    assert app.date_input(key="conception_dernieres_regles").value is None
    assert app.number_input(key="conception_duree_cycle").value == 28
    assert app.number_input(key="conception_duree_regles").value == 5
    assert app.radio(key="conception_regularite").value == "Je ne sais pas"

def test_restauration_locale_remplace_profil_apres_confirmation(simuler_stockage_navigateur,):
    """Vérifie que la restauration locale remplace le profil seulement après confirmation."""
    app = app_mon_suivi().run()

    # Préparer un profil actuel avec une saisie temporaire.
    app.button(key="demarrer_parcours").click().run()
    app.date_input(key="conception_dernieres_regles").set_value(
        date.today() - timedelta(days=10)
    )
    app.button[0].click().run()

    assert not app.exception
    assert app.session_state["suivi_conception"] is not None

    profil_initial = app.session_state["profil"]

    # Préparer une sauvegarde différente du profil actuel.
    profil_attendu = UserProfile().demarrer_parcours(
        "pregnancy",
        date.today(),
    )
    profil_attendu = profil_attendu.renseigner_reperes_actifs(
        PregnancyJourney(
            dating_method="due_date",
            estimated_due_date=date.today() + timedelta(days=100),
        )
    )

    simuler_stockage_navigateur["texte"] = exporter_profil(
        profil_attendu
    )
    app.run()

    # La présence d'une sauvegarde ne remplace rien.
    assert not app.exception
    assert not app.error
    assert app.session_state["profil"] == profil_initial
    assert app.button(key="restaurer_profil_local").disabled

    # La confirmation seule ne remplace rien non plus.
    app.checkbox(key="confirmer_restauration_locale").check().run()

    assert app.session_state["profil"] == profil_initial
    assert not app.button(key="restaurer_profil_local").disabled

    # Le clic déclenche la restauration.
    app.button(key="restaurer_profil_local").click().run()

    assert not app.exception
    assert not app.error
    assert app.session_state["profil"] == profil_attendu

    assert app.session_state["suivi_conception"] is None
    assert app.session_state["suivi_grossesse"] is None
    assert ecran_affiche(app) == "Grossesse en cours"
    assert app.date_input(key="date_regles_grossesse").value is None

    assert not app.checkbox(key="confirmer_restauration_locale").value
    assert app.button(key="restaurer_profil_local").disabled

def test_changer_sauvegarde_annule_confirmation_locale(simuler_stockage_navigateur,):
    """Vérifie qu’un changement de sauvegarde locale annule la confirmation en cours."""
    premier_profil = UserProfile().demarrer_parcours(
        "conception",
        date.today(),
    )
    second_profil = UserProfile().demarrer_parcours(
        "pregnancy",
        date.today(),
    )

    # Présenter une première sauvegarde.
    simuler_stockage_navigateur["texte"] = exporter_profil(
        premier_profil
    )
    app = app_mon_suivi().run()

    assert not app.exception
    profil_initial = app.session_state["profil"]

    # Confirmer sa restauration, sans encore cliquer.
    app.checkbox(key="confirmer_restauration_locale").check().run()

    assert not app.exception
    assert not app.button(key="restaurer_profil_local").disabled

    # Le composant transmet maintenant une autre sauvegarde.
    simuler_stockage_navigateur["texte"] = exporter_profil(
        second_profil
    )
    app.run()

    assert not app.exception
    assert not app.error
    assert app.session_state["profil"] == profil_initial
    assert not app.checkbox(key="confirmer_restauration_locale").value
    assert app.button(key="restaurer_profil_local").disabled

    # Une nouvelle confirmation permet de restaurer le second profil.
    app.checkbox(key="confirmer_restauration_locale").check().run()
    app.button(key="restaurer_profil_local").click().run()

    assert not app.exception
    assert not app.error
    assert app.session_state["profil"] == second_profil

@pytest.mark.parametrize(
    "lecture, texte, erreur_attendue",
    [
        ("ok", "", False),
        ("ok", "ceci n'est pas du JSON", True),
        ("ok", '{"schema_version": 99, "profil": {}}', True),
        ("erreur", None, True),
    ],
    ids=[
        "absente",
        "json_invalide",
        "version_inconnue",
        "lecture_refusee",
    ],
)
def test_sauvegarde_inutilisable_preserve_profil(
    simuler_stockage_navigateur,
    lecture,
    texte,
    erreur_attendue,
):
    """Vérifie qu’une sauvegarde inutilisable laisse le profil courant intact."""
    app = app_mon_suivi().run()

    # Préparer un profil et une saisie temporaire.
    app.button(key="demarrer_parcours").click().run()
    app.date_input(key="conception_dernieres_regles").set_value(
        date.today() - timedelta(days=10)
    )
    app.button[0].click().run()

    assert not app.exception

    profil_initial = app.session_state["profil"]
    saisie_initiale = app.session_state["suivi_conception"].copy()

    # Simuler la réponse du navigateur.
    simuler_stockage_navigateur.update(
        lecture=lecture,
        texte=texte,
    )
    app.run()

    # Aucun remplacement ni effacement des données actuelles.
    assert not app.exception
    assert app.session_state["profil"] == profil_initial
    assert app.session_state["suivi_conception"] == saisie_initiale

    assert bool(app.error) == erreur_attendue
    assert all(
        bouton.key != "restaurer_profil_local"
        for bouton in app.button
    )

def test_demarrage_attend_puis_restaure_sans_ecraser_la_session(
    monkeypatch,
):
    """Vérifie que l’application attend la lecture initiale et restaure le profil avant toute écriture."""
    from nurtureai.stockage import stockage_navigateur

    # Le navigateur n'a pas encore répondu.
    reponse_initiale = {"resultat": None}

    monkeypatch.setattr(
        stockage_navigateur,
        "lire_sauvegarde_initiale",
        lambda: reponse_initiale["resultat"],
    )

    app = app_mon_suivi().run()

    assert not app.exception
    assert "profil" not in app.session_state
    assert not app.radio

    # Le navigateur transmet une sauvegarde valide.
    profil_attendu = UserProfile().demarrer_parcours(
        "pregnancy",
        date.today(),
    )
    profil_attendu = profil_attendu.renseigner_reperes_actifs(
        PregnancyJourney(
            dating_method="due_date",
            estimated_due_date=date.today() + timedelta(days=100),
        )
    )

    reponse_initiale["resultat"] = { # type: ignore
        "lecture": "ok",
        "texte": exporter_profil(profil_attendu),
    }
    app.run()

    assert not app.exception
    assert not app.error
    assert app.session_state["profil"] == profil_attendu
    assert ecran_affiche(app) == "Grossesse en cours"

    # Modifier le profil restauré en terminant son parcours.
    app.checkbox(key="confirmer_fin_parcours").check().run()
    app.button(key="terminer_parcours_actif").click().run()

    assert not app.exception

    profil_modifie = app.session_state["profil"]

    assert profil_modifie.active_journey_id is None
    assert profil_modifie.journeys[0].status == "completed"

    # Une réexécution ne doit pas réappliquer l'ancienne sauvegarde.
    app.run()

    assert not app.exception
    assert app.session_state["profil"] == profil_modifie

def test_sauvegarde_auto_attend_confirmation_et_sarrete_sur_erreur(
    monkeypatch,
    simuler_stockage_navigateur,
):
    """Vérifie les demandes de sauvegarde après modification, confirmation et erreur du navigateur."""
    from nurtureai.stockage import stockage_navigateur

    demandes = []
    reponse = simuler_stockage_navigateur

    def observer_stockage(
        json_propose,
        *,
        cle_stockage,
        key,
        on_effacement,
        sauvegarde_auto=False,
    ):
        """Enregistre les demandes de sauvegarde automatique et retourne la réponse simulée."""
        demandes.append(sauvegarde_auto)
        return reponse.copy()

    monkeypatch.setattr(
        stockage_navigateur,
        "afficher_stockage_navigateur",
        observer_stockage,
    )

    # Un profil initial vide ne déclenche pas de sauvegarde.
    app = app_mon_suivi().run()

    assert not app.exception
    assert demandes[-1] is False

    # La création d'un parcours demande une sauvegarde.
    app.button(key="demarrer_parcours").click().run()

    assert not app.exception
    assert demandes[-1] is True

    profil_cree = app.session_state["profil"]

    # Simuler la confirmation du navigateur.
    reponse["texte"] = exporter_profil(profil_cree)
    app.session_state["stockage_profil"] = reponse.copy()
    app.run()

    assert not app.exception
    assert demandes[-1] is False

    # Une nouvelle modification demande un nouvel enregistrement.
    app.checkbox(key="confirmer_fin_parcours").check().run()
    app.button(key="terminer_parcours_actif").click().run()

    assert not app.exception
    assert demandes[-1] is True

    profil_modifie = app.session_state["profil"]
    assert profil_modifie.active_journey_id is None

    # Simuler un échec, sans actualiser la copie sauvegardée.
    reponse["erreur_operation"] = "Conflit de sauvegarde simulé."
    app.session_state["stockage_profil"] = reponse.copy()
    app.run()

    assert not app.exception
    assert app.error
    assert demandes[-1] is False
    assert app.session_state["profil"] == profil_modifie

    # L'erreur persistante empêche une nouvelle tentative automatique.
    app.run()

    assert not app.exception
    assert demandes[-1] is False

@pytest.mark.parametrize(
    "duree, attendu, attendu_sg",
    [
        (280, "25 SA + 5 jours", "23 SG + 5 jours"),
        (287, "26 SA + 5 jours", "24 SG + 5 jours"),
    ],
)
def test_convention_dpa_conservee_apres_reinitialisation(
    duree,
    attendu,
    attendu_sg,
):
    """Vérifie que la convention de terme associée à la DPA est conservée après réinitialisation."""
    app = app_mon_suivi().run()

    choisir_ecran_de_test(app, "Grossesse en cours")
    app.button(key="demarrer_parcours").click().run()
    app.radio(key="methode_datation_grossesse").set_value("dpa").run()

    # Valider une DPA et sa convention.
    dpa = date.today() + timedelta(days=100)

    app.date_input(key="date_accouchement_grossesse").set_value(dpa)
    app.selectbox(key="terme_reference_grossesse").set_value(duree)
    app.button[0].click().run()

    assert not app.exception
    mesures = {mesure.label: mesure.value for mesure in app.metric}
    assert mesures["Âge estimé à partir de la DPA"] == attendu
    assert mesures["Semaines de grossesse estimées"] == attendu_sg

    # Enregistrer les repères dans le parcours.
    app.button(key="enregistrer_reperes_grossesse").click().run()

    assert not app.exception

    profil_enregistre = app.session_state["profil"]
    reperes = profil_enregistre.journeys[0].details

    assert reperes.estimated_due_date == dpa
    assert reperes.term_reference_days == duree
    assert reperes.dating_rule_version == "sa-reference-v1"

    # Vider le formulaire sans modifier le parcours.
    app.checkbox(key="confirmer_effacement_grossesse").check().run()
    app.button(key="effacer_reperes_grossesse").click().run()

    assert not app.exception
    assert app.session_state["suivi_grossesse"] is None
    assert app.session_state["terme_reference_grossesse"] is None
    assert app.session_state["profil"] == profil_enregistre

    # Reprendre les repères enregistrés.
    app.button(key="reprendre_reperes_grossesse").click().run()

    assert not app.exception
    assert app.radio(key="methode_datation_grossesse").value == "dpa"
    assert app.date_input(key="date_accouchement_grossesse").value == dpa
    assert app.selectbox(key="terme_reference_grossesse").value == duree

    app.button[0].click().run()

    assert not app.exception
    mesures = {mesure.label: mesure.value for mesure in app.metric}
    assert mesures["Âge estimé à partir de la DPA"] == attendu
    assert mesures["Semaines de grossesse estimées"] == attendu_sg

@pytest.mark.parametrize("methode, duree, attendu", [
    ("dernieres_regles", None, "Trimestre estimé : 2"),
    ("dpa", 280, "Trimestre estimé : 2"),
    ("dpa", None, None),
])
def test_affichage_trimestre_selon_reperes(methode, duree, attendu):
    """Vérifie le trimestre affiché selon les repères et la méthode de datation."""
    app = app_mon_suivi().run()

    app.session_state["suivi_grossesse"] = {
        "methode_datation": methode,
        "date_reference": (
            date.today() - timedelta(days=98)
            if methode == "dernieres_regles"
            else date.today() + timedelta(days=182)
        ),
        "term_reference_days": duree,
    }

    choisir_ecran_de_test(app, "Grossesse en cours")

    assert not app.exception

    trimestres = [
        element.value for element in app.markdown
        if element.value.startswith("Trimestre estimé :")
    ]

    assert trimestres == ([] if attendu is None else [attendu])

@pytest.mark.parametrize(
    "methode, terme, decalage, attendu",
    [
        ("dpa", 280, 140, 50),
        ("dpa", 287, 147, 48),
        ("dpa", 280, -10, 100),
        ("dpa", None, 140, None),
        ("dpa", 280, 300, None),
        ("dernieres_regles", None, -140, None),
    ],
)
def test_barre_progression_grossesse(methode, terme, decalage, attendu):
    """Vérifie la progression affichée selon les repères, le terme choisi et la date de référence."""
    app = app_mon_suivi().run()
    profil_avant = app.session_state["profil"]

    app.session_state["suivi_grossesse"] = {
        "methode_datation": methode,
        "date_reference": date.today() + timedelta(days=decalage),
        "term_reference_days": terme,
    }

    choisir_ecran_de_test(app, "Grossesse en cours")

    assert not app.exception

    barres = app.get("progress")

    if attendu is None:
        assert len(barres) == 0
    else:
        assert len(barres) == 1
        assert barres[0].proto.value == attendu

    assert app.session_state["profil"] == profil_avant

@pytest.mark.parametrize(
    "terme, attendu",
    [(None, None), (280, 50), (287, 48)],
)
def test_progression_ddr_et_convention_enregistree(terme, attendu):
    """Vérifie que la progression depuis les dernières règles utilise la convention enregistrée."""
    app = app_mon_suivi().run()
    choisir_ecran_de_test(app, "Grossesse en cours")
    app.button(key="demarrer_parcours").click().run()

    app.date_input(key="date_regles_grossesse").set_value(
        date.today() - timedelta(days=140)
    )
    app.selectbox(key="terme_reference_grossesse").set_value(terme)
    app.button[0].click().run()

    assert not app.exception

    barres = app.get("progress")
    assert len(barres) == (0 if attendu is None else 1)

    if attendu is not None:
        assert barres[0].proto.value == attendu

    app.button(key="enregistrer_reperes_grossesse").click().run()

    assert not app.exception

    profil = app.session_state["profil"]
    reperes = next(
        journey.details
        for journey in profil.journeys
        if journey.id == profil.active_journey_id
    )

    assert reperes.term_reference_days == terme
    assert reperes.dating_rule_version == (
        None if terme is None else "sa-reference-v1"
    )

    app.checkbox(key="confirmer_effacement_grossesse").check().run()
    app.button(key="effacer_reperes_grossesse").click().run()
    app.button(key="reprendre_reperes_grossesse").click().run()

    assert not app.exception
    assert app.selectbox(key="terme_reference_grossesse").value == terme

@pytest.mark.parametrize(
    "methode, terme",
    [
        ("dernieres_regles", 280),
        ("dernieres_regles", 287),
        ("dernieres_regles", None),
        ("dpa", 280),
        ("dpa", None),
    ],
)
def test_affichage_dpa_estimee_sans_modifier_reperes(methode, terme):
    """Vérifie que la DPA estimée s’affiche sans réécrire les repères de grossesse."""
    app = app_mon_suivi().run()

    reference = (
        date.today() - timedelta(days=140)
        if methode == "dernieres_regles"
        else date.today() + timedelta(days=140)
    )

    suivi = {
        "methode_datation": methode,
        "date_reference": reference,
        "term_reference_days": terme,
    }

    app.session_state["suivi_grossesse"] = suivi.copy()
    profil_avant = app.session_state["profil"]

    choisir_ecran_de_test(app, "Grossesse en cours")

    assert not app.exception

    estimations = [
        element.value for element in app.markdown
        if element.value.startswith("DPA estimée :")
    ]

    if methode == "dernieres_regles" and terme is not None:
        attendu = reference + timedelta(days=terme)
        assert estimations == [
            f"DPA estimée : {attendu:%d/%m/%Y}"
        ]
    else:
        assert estimations == []

    assert app.session_state["suivi_grossesse"] == suivi
    assert app.session_state["profil"] == profil_avant

@pytest.mark.parametrize(
    "methode, terme, decalage, message_attendu",
    [
        ("dpa", None, -1, True),
        ("dpa", 280, -1, True),
        ("dpa", 280, 0, False),
        ("dpa", 280, 1, False),
        ("dernieres_regles", 280, -281, True),
        ("dernieres_regles", 287, -287, False),
        ("dernieres_regles", None, -300, False),
    ],
)
def test_dpa_depassee_sans_cloture(
    methode, terme, decalage, message_attendu
):
    """Vérifie que dépasser la DPA ne clôture pas automatiquement le parcours."""
    app = app_mon_suivi().run()

    profil = UserProfile().demarrer_parcours(
        "pregnancy",
        date.today(),
    )
    app.session_state["profil"] = profil
    app.session_state["suivi_grossesse"] = {
        "methode_datation": methode,
        "date_reference": date.today() + timedelta(days=decalage),
        "term_reference_days": terme,
    }

    choisir_ecran_de_test(app, "Grossesse en cours")

    assert not app.exception

    messages = [
        element.value for element in app.info
        if element.value.startswith("La DPA affichée est passée.")
    ]

    assert len(messages) == int(message_attendu)
    assert app.session_state["profil"] == profil
    assert app.session_state["profil"].active_journey_id is not None

@pytest.mark.parametrize(
    "date_rdv",
    [None, date(2026, 10, 15)],
)
def test_creer_et_afficher_fiche_rendez_vous(date_rdv):
    """Vérifie la création et l’affichage d’une fiche datée ou laissée sans date."""
    app = app_mon_suivi().run()
    app.button(key="demarrer_parcours").click().run()
    app.switch_page("ecrans/mes_rendez_vous.py").run()

    identifiant = app.session_state["profil"].active_journey_id

    app.selectbox(
        key=f"type_rdv_{identifiant}"
    ).set_value("follow_up")
    app.date_input(
        key=f"date_rdv_{identifiant}"
    ).set_value(date_rdv)
    app.button(key="creer_rendez_vous").click().run()

    assert not app.exception

    profil = app.session_state["profil"]
    assert len(profil.appointments) == 1

    fiche = profil.appointments[0]
    assert fiche.journey_id == identifiant
    assert fiche.appointment_type == "follow_up"
    assert fiche.date == date_rdv

    attendu = (
        date_rdv.strftime("%d/%m/%Y")
        if date_rdv else "Date à définir"
    )
    titres = [
        element.label for element in app.expander
        if element.label.startswith("Fiche ")
    ]
    assert titres == [
        f"Fiche 1 : Consultation de suivi ({attendu})"
    ]
    assert importer_profil(exporter_profil(profil)) == profil

    app.run()

    assert not app.exception
    assert app.session_state["profil"].appointments == (fiche,)


def test_creation_rendez_vous_absente_sans_parcours():
    """Vérifie que la création d’un rendez-vous est indisponible sans parcours."""
    app = app_mon_suivi().run()
    app.switch_page("ecrans/mes_rendez_vous.py").run()

    assert not app.exception
    assert all(
        bouton.key != "creer_rendez_vous"
        for bouton in app.button
    )


def test_liste_rendez_vous_filtre_et_trie():
    """Vérifie que la liste du suivi filtre et trie les rendez-vous."""
    profil = UserProfile().demarrer_parcours(
        "conception",
        date(2026, 9, 1),
    )
    ancienne = Appointment(
        journey_id=profil.active_journey_id, # type: ignore
        appointment_type="preconception",
    )
    profil = profil.ajouter_rendez_vous(ancienne)
    profil = profil.changer_parcours(
        "pregnancy",
        date(2026, 9, 28),
    )

    sans_date = Appointment(journey_id=profil.active_journey_id) # type: ignore
    datee = Appointment(
        journey_id=profil.active_journey_id, # type: ignore
        appointment_type="follow_up",
        date=date(2026, 10, 15),
    )
    profil = profil.ajouter_rendez_vous(sans_date)
    profil = profil.ajouter_rendez_vous(datee)

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.switch_page("ecrans/mes_rendez_vous.py").run()

    assert not app.exception

    titres = [
        element.label for element in app.expander
        if element.label.startswith("Fiche ")
    ]
    assert titres == [
        "Fiche 1 : Consultation de suivi (15/10/2026)",
        "Fiche 2 : Autre (Date à définir)",
    ]
    assert app.session_state["profil"] == profil

@pytest.mark.parametrize(
    "notes",
    [
        "",
        "Première ligne\n**À conserver tel quel**",
        "n" * 5000,
    ],
)
def test_notes_rendez_vous_saisies_et_affichees(notes):
    """Vérifie la saisie et la restitution des notes dans une fiche de rendez-vous."""
    app = app_mon_suivi().run()
    app.button(key="demarrer_parcours").click().run()
    app.switch_page("ecrans/mes_rendez_vous.py").run()

    identifiant = app.session_state["profil"].active_journey_id
    champ = app.text_area(key=f"notes_rdv_{identifiant}")

    assert champ.proto.max_chars == 5000

    champ.set_value(notes)
    app.button(key="creer_rendez_vous").click().run()

    assert not app.exception

    profil = app.session_state["profil"]
    assert profil.appointments[0].notes == notes
    assert importer_profil(exporter_profil(profil)) == profil

    fiche_affichee = next(
        element for element in app.expander
        if element.label.startswith("Fiche 1 :")
    )

    if notes:
        assert notes in [
            element.value for element in fiche_affichee.text
        ]
    else:
        assert "Aucune note renseignée." in [
            element.value for element in fiche_affichee.caption
        ]

@pytest.mark.parametrize(
    "themes, libelle",
    [
        ([], None),
        (["travel", "nutrition"], "Thèmes : Voyage, Alimentation"),
    ],
)
def test_themes_rendez_vous_saisis_et_affiches(themes, libelle):
    """Vérifie la saisie des thèmes et l’affichage de leurs libellés."""
    app = app_mon_suivi().run()
    app.button(key="demarrer_parcours").click().run()
    app.switch_page("ecrans/mes_rendez_vous.py").run()

    identifiant = app.session_state["profil"].active_journey_id
    champ = app.multiselect(key=f"themes_rdv_{identifiant}")

    assert champ.options == [
        "Alimentation",
        "Activité physique",
        "Symptômes",
        "Médicaments",
        "Examens",
        "Travail",
        "Voyage",
        "Accouchement",
        "Autre",
    ]

    champ.set_value(themes)
    app.button(key="creer_rendez_vous").click().run()

    assert not app.exception

    profil = app.session_state["profil"]
    assert profil.appointments[0].topics == tuple(themes)
    assert importer_profil(exporter_profil(profil)) == profil

    fiche = next(
        element for element in app.expander
        if element.label.startswith("Fiche 1 :")
    )

    if libelle is None:
        assert "Aucun thème sélectionné." in [
            element.value for element in fiche.caption
        ]
    else:
        assert libelle in [
            element.value for element in fiche.markdown
        ]

@pytest.mark.parametrize(
    "texte, attendu",
    [
        ("", ()),
        (
            "  Première question ?  \n\nDeuxième question ?",
            ("  Première question ?  ", "Deuxième question ?"),
        ),
    ],
)
def test_questions_rendez_vous_et_reinitialisation(texte, attendu):
    """Vérifie l’enregistrement des questions puis la réinitialisation du formulaire."""
    app = app_mon_suivi().run()
    app.button(key="demarrer_parcours").click().run()
    app.switch_page("ecrans/mes_rendez_vous.py").run()
    identifiant = app.session_state["profil"].active_journey_id

    app.text_area(
        key=f"questions_rdv_{identifiant}"
    ).set_value(texte)
    app.button(key="creer_rendez_vous").click().run()

    assert not app.exception

    profil = app.session_state["profil"]
    assert len(profil.appointments) == 1
    assert profil.appointments[0].questions == attendu
    assert importer_profil(exporter_profil(profil)) == profil
    assert app.text_area(
        key=f"questions_rdv_{identifiant}"
    ).value == ""

    fiche = next(
        element for element in app.expander
        if element.label.startswith("Fiche 1 :")
    )

    if attendu:
        assert [element.value for element in fiche.text] == [
            f"{numero}. {question}".rstrip()
            for numero, question in enumerate(attendu, start=1)
        ]
    else:
        assert "Aucune question renseignée." in [
            element.value for element in fiche.caption
        ]


@pytest.mark.parametrize(
    "texte",
    ["q" * 501, "\n".join(["Question ?"] * 31)],
)
def test_questions_invalides_conservent_saisie(texte):
    """Vérifie que les questions invalides sont refusées sans effacer la saisie."""
    app = app_mon_suivi().run()
    app.button(key="demarrer_parcours").click().run()
    app.switch_page("ecrans/mes_rendez_vous.py").run()
    identifiant = app.session_state["profil"].active_journey_id

    app.text_area(
        key=f"questions_rdv_{identifiant}"
    ).set_value(texte)
    app.text_area(
        key=f"notes_rdv_{identifiant}"
    ).set_value("Notes à garder")
    app.button(key="creer_rendez_vous").click().run()

    assert not app.exception
    assert len(app.error) == 1
    assert app.session_state["profil"].appointments == ()
    assert app.text_area(
        key=f"questions_rdv_{identifiant}"
    ).value == texte
    assert app.text_area(
        key=f"notes_rdv_{identifiant}"
    ).value == "Notes à garder"

    app.text_area(
        key=f"questions_rdv_{identifiant}"
    ).set_value("Question corrigée ?")
    app.button(key="creer_rendez_vous").click().run()

    assert not app.exception
    assert len(app.error) == 0
    assert len(app.session_state["profil"].appointments) == 1

def test_telechargements_correspondent_aux_fiches(monkeypatch):
    """Vérifie que chaque téléchargement correspond à la fiche affichée."""
    import streamlit as st
    from nurtureai.rendez_vous.fiches_rendez_vous import exporter_fiche_texte

    appels = []
    bouton_original = st.download_button

    def observer_telechargement(*args, **kwargs):
        """Capture les arguments du téléchargement pour comparer son contenu aux fiches."""
        if kwargs.get("label") == "Télécharger la fiche (.txt)":
            appels.append(kwargs.copy())
        return bouton_original(*args, **kwargs)

    monkeypatch.setattr(
        st,
        "download_button",
        observer_telechargement,
    )

    profil = UserProfile().demarrer_parcours(
        "pregnancy",
        date(2026, 9, 28),
    )
    premiere = Appointment(
        journey_id=profil.active_journey_id, # type: ignore
        notes="Première fiche",
    )
    seconde = Appointment(
        journey_id=profil.active_journey_id, # type: ignore
        notes="Deuxième fiche",
    )
    profil = profil.ajouter_rendez_vous(premiere)
    profil = profil.ajouter_rendez_vous(seconde)

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.switch_page("ecrans/mes_rendez_vous.py").run()

    assert not app.exception
    assert len(appels) == 2

    for appel, fiche in zip(appels, (premiere, seconde)):
        assert appel["data"] == exporter_fiche_texte(fiche).encode("utf-8")
        assert appel["file_name"] == (
            f"nurtureai-rendez-vous-{fiche.id}.txt"
        )
        assert appel["mime"] == "text/plain; charset=utf-8"
        assert appel["key"] == f"telecharger_rdv_{fiche.id}"
        assert appel["on_click"] == "ignore"

    assert app.session_state["profil"] == profil

@pytest.mark.parametrize("nombre_fiches", [1, 2])
def test_suppression_fiche_confirmee(nombre_fiches):
    """Vérifie qu’une suppression confirmée retire la fiche voulue et préserve le reste du suivi."""
    profil = UserProfile().demarrer_parcours(
        "pregnancy",
        date(2026, 9, 28),
    )
    fiches = tuple(
        Appointment(journey_id=profil.active_journey_id) # type: ignore
        for _ in range(nombre_fiches)
    )

    for fiche in fiches:
        profil = profil.ajouter_rendez_vous(fiche)

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.switch_page("ecrans/mes_rendez_vous.py").run()

    cible = fiches[0]
    cle_confirmation = f"confirmer_suppression_rdv_{cible.id}"
    cle_bouton = f"supprimer_rdv_{cible.id}"

    assert app.button(key=cle_bouton).disabled

    app.checkbox(key=cle_confirmation).check().run()

    assert not app.button(key=cle_bouton).disabled
    assert app.session_state["profil"] == profil

    app.checkbox(key=cle_confirmation).uncheck().run()

    assert app.button(key=cle_bouton).disabled
    assert app.session_state["profil"] == profil

    app.checkbox(key=cle_confirmation).check().run()
    app.button(key=cle_bouton).click().run()

    assert not app.exception

    resultat = app.session_state["profil"]
    assert resultat.appointments == fiches[1:]
    assert resultat.journeys == profil.journeys
    assert resultat.active_journey_id == profil.active_journey_id
    assert importer_profil(exporter_profil(resultat)) == resultat

    assert all(
        bouton.key != cle_bouton
        for bouton in app.button
    )
    assert "Fiche supprimée du profil." in [
        element.value for element in app.success
    ]

    if nombre_fiches == 2:
        assert app.button(
            key=f"supprimer_rdv_{fiches[1].id}"
        ).disabled
    else:
        assert "Aucune fiche de rendez-vous pour ce parcours." in [
            element.value for element in app.info
        ]

@pytest.fixture
def fiche_pour_edition():
    """Fournit un profil de test et sa fiche pour les scénarios d’édition."""
    profil = UserProfile().demarrer_parcours(
        "pregnancy",
        date(2026, 9, 28),
    )
    fiche = Appointment(
        journey_id=profil.active_journey_id, # type: ignore
        appointment_type="follow_up",
        notes="Notes initiales",
        questions=("Question initiale ?",),
        topics=("nutrition",),
        created_at=datetime(2026, 9, 28, tzinfo=timezone.utc),
    )

    return profil.ajouter_rendez_vous(fiche), fiche


def test_modifier_fiche_depuis_interface(fiche_pour_edition):
    """Vérifie la mise à jour de la fiche existante depuis l’interface."""
    profil, fiche = fiche_pour_edition
    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.switch_page("ecrans/mes_rendez_vous.py").run()

    cle = f"edition_rdv_{fiche.id}_{fiche.updated_at.isoformat()}"
    app.checkbox(key=cle).check().run()

    assert app.text_area(key=f"notes_{cle}").value == fiche.notes
    assert app.text_area(
        key=f"questions_{cle}"
    ).value == "Question initiale ?"

    app.selectbox(key=f"type_{cle}").set_value("other")
    app.date_input(key=f"date_{cle}").set_value(date(2026, 10, 20))
    app.multiselect(key=f"themes_{cle}").set_value(["travel"])
    app.text_area(key=f"notes_{cle}").set_value("Notes corrigées")
    app.text_area(
        key=f"questions_{cle}"
    ).set_value("Nouvelle question ?")
    app.button(key=f"enregistrer_{cle}").click().run()

    assert not app.exception

    resultat = app.session_state["profil"]
    assert len(resultat.appointments) == 1

    modifiee = resultat.appointments[0]
    assert modifiee.id == fiche.id
    assert modifiee.journey_id == fiche.journey_id
    assert modifiee.created_at == fiche.created_at
    assert modifiee.updated_at > fiche.updated_at
    assert modifiee.appointment_type == "other"
    assert modifiee.date == date(2026, 10, 20)
    assert modifiee.topics == ("travel",)
    assert modifiee.notes == "Notes corrigées"
    assert modifiee.questions == ("Nouvelle question ?",)
    assert importer_profil(exporter_profil(resultat)) == resultat

    assert "Fiche modifiée dans le profil." in [
        element.value for element in app.success
    ]

    app.switch_page("ecrans/mon_suivi.py").run()
    assert not app.exception
    assert all(bouton.key != "creer_rendez_vous" for bouton in app.button)
    app.switch_page("ecrans/mes_rendez_vous.py").run()

    assert not app.exception
    assert app.session_state["profil"] == resultat
    fiche_affichee = next(
        element for element in app.expander if element.label.startswith("Fiche 1 :")
    )
    assert modifiee.notes in [element.value for element in fiche_affichee.text]


def test_edition_invalide_et_abandon(fiche_pour_edition):
    """Vérifie qu’une édition invalide ou abandonnée ne modifie pas la fiche existante."""
    profil, fiche = fiche_pour_edition
    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.switch_page("ecrans/mes_rendez_vous.py").run()

    cle = f"edition_rdv_{fiche.id}_{fiche.updated_at.isoformat()}"
    app.checkbox(key=cle).check().run()
    app.text_area(key=f"notes_{cle}").set_value("Brouillon")
    app.text_area(key=f"questions_{cle}").set_value("q" * 501)
    app.button(key=f"enregistrer_{cle}").click().run()

    assert not app.exception
    assert len(app.error) == 1
    assert app.session_state["profil"] == profil
    assert app.text_area(key=f"notes_{cle}").value == "Brouillon"
    assert app.text_area(key=f"questions_{cle}").value == "q" * 501

    app.checkbox(key=cle).uncheck().run()
    app.checkbox(key=cle).check().run()

    assert not app.exception
    assert app.session_state["profil"] == profil
    assert app.text_area(key=f"notes_{cle}").value == fiche.notes
    assert app.text_area(
        key=f"questions_{cle}"
    ).value == "Question initiale ?"

@pytest.mark.parametrize("nouveau_parcours", [False, True])
def test_fiche_archivee_consultable_sans_modification(nouveau_parcours):
    """Vérifie qu’une fiche archivée reste consultable en lecture seule."""
    profil = UserProfile().demarrer_parcours(
        "conception",
        date(2026, 9, 1),
    )
    fiche = Appointment(
        journey_id=profil.active_journey_id, # type: ignore
        notes="Notes du parcours terminé",
        date=date(2026, 12, 1),
    )
    profil = profil.ajouter_rendez_vous(fiche)
    profil = profil.terminer_parcours_actif(date(2026, 9, 28))

    if nouveau_parcours:
        profil = profil.demarrer_parcours(
            "pregnancy",
            date(2026, 9, 28),
        )
        profil = profil.ajouter_rendez_vous(
            Appointment(
                journey_id=profil.active_journey_id, # type: ignore
                notes="Notes du nouveau parcours",
            )
        )

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.run()

    assert not app.exception

    archive = next(
        element for element in app.expander
        if element.label.startswith("Parcours 1 :")
    )
    textes = "\n".join(element.value for element in archive.text)

    assert "Notes du parcours terminé" in textes
    assert "01/12/2026" in textes
    assert "Notes du nouveau parcours" not in textes
    assert len(archive.get("download_button")) == 1
    boutons_attendus = [f"consulter_calendrier_archive_{fiche.journey_id}"]
    if not nouveau_parcours:
        boutons_attendus.insert(0, f"reprendre_archive_{fiche.journey_id}")
    assert [bouton.key for bouton in archive.button] == boutons_attendus
    assert len(archive.checkbox) == 0
    assert not any((bouton.key or "").startswith("voir_origine_") for bouton in app.button)

    archive.button(key=f"consulter_calendrier_archive_{fiche.journey_id}").click().run()

    assert not app.exception
    assert app.selectbox(key="calendrier_parcours").value == fiche.journey_id
    assert app.date_input(key="calendrier_mois").value == date(2026, 9, 28)

    app.switch_page("ecrans/page_calendrier.py").run()

    assert not app.exception
    assert app.selectbox(key="calendrier_parcours").value == fiche.journey_id
    assert app.date_input(key="calendrier_mois").value == date(2026, 9, 28)
    assert app.session_state["profil"] == profil


def test_archive_sans_fiche():
    """Vérifie le message affiché dans une archive sans fiche et l’absence de téléchargement."""
    profil = UserProfile().demarrer_parcours(
        "conception",
        date(2026, 9, 1),
    )
    profil = profil.terminer_parcours_actif(date(2026, 9, 28))

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.run()

    assert not app.exception

    archive = next(
        element for element in app.expander
        if element.label.startswith("Parcours 1 :")
    )

    assert "Aucune fiche de rendez-vous pour ce parcours." in [
        element.value for element in archive.caption
    ]
    assert len(archive.get("download_button")) == 0

@pytest.mark.parametrize("origine", ["fichier", "navigateur"])
@pytest.mark.parametrize("nombre_fiches", [0, 2])
def test_apercu_compte_rendez_vous_avant_confirmation(
    origine, nombre_fiches, simuler_stockage_navigateur
):
    """Vérifie que l’aperçu d’import ou de restauration affiche le nombre de fiches avant confirmation."""
    sauvegarde = UserProfile().demarrer_parcours(
        "conception",
        date(2026, 9, 1),
    )

    if nombre_fiches:
        sauvegarde = sauvegarde.ajouter_rendez_vous(
            Appointment(journey_id=sauvegarde.active_journey_id) # type: ignore
        )
        sauvegarde = sauvegarde.changer_parcours(
            "pregnancy",
            date(2026, 9, 28),
        )
        sauvegarde = sauvegarde.ajouter_rendez_vous(
            Appointment(journey_id=sauvegarde.active_journey_id) # type: ignore
        )

    app = app_mon_suivi().run()
    profil_initial = app.session_state["profil"]

    if origine == "fichier":
        app.file_uploader(key="fichier_import").upload(
            "profil.json",
            exporter_profil(sauvegarde).encode("utf-8"),
            "application/json",
        ).run()

        libelle = f"Nombre de rendez-vous : {nombre_fiches}"
        confirmation = "confirmer_import"
        bouton = "appliquer_import"
    else:
        simuler_stockage_navigateur.update(
            lecture="ok",
            texte=exporter_profil(sauvegarde),
        )
        app.run()

        libelle = (
            f"Nombre de rendez-vous sauvegardés : {nombre_fiches}"
        )
        confirmation = "confirmer_restauration_locale"
        bouton = "restaurer_profil_local"

    assert not app.exception
    assert libelle in [
        element.value for element in app.markdown
    ]
    assert app.session_state["profil"] == profil_initial
    assert app.button(key=bouton).disabled

    app.checkbox(key=confirmation).check().run()
    app.button(key=bouton).click().run()

    assert not app.exception
    assert app.session_state["profil"] == sauvegarde

@pytest.mark.parametrize("origine", ["fichier", "navigateur"])
def test_restauration_meme_profil_efface_brouillons_rdv(
    fiche_pour_edition, origine, simuler_stockage_navigateur
):
    """Vérifie que la restauration du même profil efface les brouillons de rendez-vous."""
    profil, fiche = fiche_pour_edition
    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.switch_page("ecrans/mes_rendez_vous.py").run()

    cle_creation = f"notes_rdv_{profil.active_journey_id}"
    cle_edition = f"edition_rdv_{fiche.id}_{fiche.updated_at.isoformat()}"
    cle_suppression = f"confirmer_suppression_rdv_{fiche.id}"

    app.text_area(
        key=cle_creation
    ).set_value("Brouillon de création")
    app.checkbox(key=cle_edition).check().run()
    app.text_area(
        key=f"notes_{cle_edition}"
    ).set_value("Brouillon de modification")
    app.checkbox(key=cle_suppression).check().run()

    if origine == "fichier":
        app.file_uploader(key="fichier_import").upload(
            "profil.json",
            exporter_profil(profil).encode("utf-8"),
            "application/json",
        ).run()

        confirmation = "confirmer_import"
        bouton = "appliquer_import"
    else:
        simuler_stockage_navigateur.update(
            lecture="ok",
            texte=exporter_profil(profil),
        )
        app.run()

        confirmation = "confirmer_restauration_locale"
        bouton = "restaurer_profil_local"

    assert app.text_area(
        key=cle_creation
    ).value == "Brouillon de création"
    assert app.text_area(
        key=f"notes_{cle_edition}"
    ).value == "Brouillon de modification"
    assert app.checkbox(key=cle_suppression).value

    app.checkbox(key=confirmation).check().run()
    app.button(key=bouton).click().run()

    assert not app.exception
    assert app.session_state["profil"] == profil
    assert app.text_area(key=cle_creation).value == ""
    assert not app.checkbox(key=cle_edition).value
    assert not app.checkbox(key=cle_suppression).value
    assert app.button(
        key=f"supprimer_rdv_{fiche.id}"
    ).disabled

    app.checkbox(key=cle_edition).check().run()

    assert app.text_area(
        key=f"notes_{cle_edition}"
    ).value == fiche.notes

def test_navigation_calendrier_conserve_le_profil_et_le_suivi(monkeypatch):
    """Vérifie que consulter le calendrier conserve le profil et l’écran de suivi sélectionné."""
    from nurtureai.stockage import stockage_navigateur

    profil = UserProfile().demarrer_parcours("pregnancy", date(2026, 1, 1))
    profil = profil.renseigner_reperes_actifs(
        PregnancyJourney(
            dating_method="due_date",
            estimated_due_date=date(2026, 10, 20),
        )
    )
    monkeypatch.setattr(
        stockage_navigateur,
        "lire_sauvegarde_initiale",
        lambda: {"lecture": "ok", "texte": exporter_profil(profil)},
    )
    app = app_mon_suivi().run()
    assert not app.exception
    assert ecran_affiche(app) == "Grossesse en cours"

    app.switch_page("ecrans/page_calendrier.py").run()

    assert not app.exception
    assert app.selectbox(key="calendrier_parcours").value == profil.active_journey_id
    app.date_input(key="calendrier_mois").set_value(date(2026, 10, 1)).run()
    assert "20 ; DPA renseignée" in app.table[0].value.to_numpy().flatten()

    app.switch_page("ecrans/mon_suivi.py").run()

    assert not app.exception
    assert ecran_affiche(app) == "Grossesse en cours"
    assert app.session_state["profil"] == profil
    assert "DPA renseignée : 20/10/2026" in [element.value for element in app.markdown]


def test_calendrier_sans_parcours():
    """Vérifie le rendu du calendrier lorsque le profil ne comporte aucun parcours."""
    app = app_mon_suivi().run()
    app.switch_page("ecrans/page_calendrier.py").run()

    assert not app.exception
    assert "Aucun parcours disponible pour le calendrier." in [
        element.value for element in app.info
    ]
    assert all(
        element.key != "calendrier_parcours"
        for element in app.selectbox
    )


def test_calendrier_consulte_archive_sans_changer_actif():
    """Vérifie que consulter le calendrier d’une archive laisse le parcours actif inchangé."""
    profil = UserProfile().demarrer_parcours(
        "conception",
        date(2026, 9, 1),
    )
    ancien_id = profil.active_journey_id
    profil = profil.ajouter_rendez_vous(
        Appointment(
            journey_id=ancien_id, # type: ignore
            date=date(2026, 10, 12),
            appointment_type="follow_up",
        )
    )
    profil = profil.changer_parcours(
        "pregnancy",
        date(2026, 9, 28),
    )
    profil = profil.ajouter_rendez_vous(
        Appointment(
            journey_id=profil.active_journey_id, # type: ignore
            date=date(2026, 10, 16),
            appointment_type="ultrasound",
        )
    )

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.switch_page("ecrans/page_calendrier.py").run()

    assert app.selectbox(
        key="calendrier_parcours"
    ).value == profil.active_journey_id

    app.selectbox(
        key="calendrier_parcours"
    ).set_value(ancien_id)
    app.date_input(
        key="calendrier_mois"
    ).set_value(date(2026, 10, 1)).run()

    assert not app.exception

    fiches = {element.label: element for element in app.expander}
    archive = fiches["12/10/2026 : Consultation de suivi"]
    assert any("lecture seule" in element.value for element in archive.caption)
    assert not archive.button
    assert "16/10/2026 : Échographie" not in fiches
    assert app.session_state["profil"] == profil


@pytest.mark.parametrize("mois", [None, date(2027, 1, 1)])
def test_calendrier_date_absente_ou_mois_vide(mois):
    """Vérifie les messages du calendrier sans date sélectionnée ou sans événement dans le mois."""
    app = app_mon_suivi().run()
    app.button(key="demarrer_parcours").click().run()
    app.switch_page("ecrans/page_calendrier.py").run()
    app.date_input(key="calendrier_mois").set_value(mois).run()

    assert not app.exception

    attendu = (
        "Choisissez une date pour consulter son mois."
        if mois is None
        else "Aucun rendez-vous daté pour ce mois et ce parcours."
    )
    assert attendu in [element.value for element in app.info]


def test_calendrier_ouvre_la_bonne_fiche_quand_les_libelles_coincident():
    """Distingue deux fiches du même type et du même jour jusqu’à la page d’édition."""
    jour = date.today()
    profil = UserProfile().demarrer_parcours("conception", jour)
    fiches = [
        Appointment(journey_id=profil.active_journey_id, date=jour, notes=note)
        for note in ("Première fiche fictive", "Deuxième fiche fictive")
    ]
    for fiche in fiches:
        profil = profil.ajouter_rendez_vous(fiche)
    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.switch_page("ecrans/page_calendrier.py").run()

    panneaux = [bloc for bloc in app.expander if any(
        (bouton.key or "").startswith("calendrier_ouvrir_") for bouton in bloc.button
    )]
    assert panneaux[-2].label.endswith("(1/2)")
    assert panneaux[-1].label.endswith("(2/2)")
    assert any(fiches[1].notes in element.value for element in panneaux[-1].text)

    app.button(key=f"calendrier_ouvrir_{fiches[1].id}").click().run()

    assert not app.exception
    fiche_ouverte = next(bloc for bloc in app.expander if bloc.label.startswith("Fiche "))
    assert fiche_ouverte.label.startswith("Fiche 2")
    assert fiche_ouverte.proto.expanded
    assert fiches[1].notes in [element.value for element in fiche_ouverte.text]
    assert app.session_state["profil"] == profil

@pytest.mark.parametrize(
    "depart, bouton, attendu",
    [
        (date(2026, 12, 31), "calendrier_suivant", date(2027, 1, 1)),
        (date(2027, 1, 31), "calendrier_precedent", date(2026, 12, 1)),
    ],
)
def test_navigation_mois_change_annee(depart, bouton, attendu):
    """Vérifie que les boutons de navigation passent correctement d’une année à l’autre."""
    app = app_mon_suivi().run()
    app.button(key="demarrer_parcours").click().run()
    app.switch_page("ecrans/page_calendrier.py").run()

    profil = app.session_state["profil"]
    fiche = Appointment(
        journey_id=profil.active_journey_id,
        date=attendu,
        appointment_type="follow_up",
    )
    profil = profil.ajouter_rendez_vous(fiche)
    app.session_state["profil"] = profil

    app.date_input(key="calendrier_mois").set_value(depart).run()
    app.button(key=bouton).click().run()

    assert not app.exception
    assert app.date_input(key="calendrier_mois").value == attendu
    assert f"{attendu:%d/%m/%Y} : Consultation de suivi" in [
        element.label for element in app.expander
    ]
    assert app.session_state["profil"] == profil

@pytest.mark.parametrize(
    "limite, bouton",
    [
        (date.min, "calendrier_precedent"),
        (date.max, "calendrier_suivant"),
    ],
)
def test_navigation_mois_limites(limite, bouton):
    """Vérifie le comportement des boutons aux limites des dates représentables."""
    app = app_mon_suivi().run()
    app.button(key="demarrer_parcours").click().run()
    app.switch_page("ecrans/page_calendrier.py").run()
    app.date_input(key="calendrier_mois").set_value(limite).run()

    assert not app.exception
    assert app.button(key=bouton).disabled


def test_navigation_mois_desactivee_sans_date():
    """Vérifie que les boutons mensuels sont désactivés sans date sélectionnée."""
    app = app_mon_suivi().run()
    app.button(key="demarrer_parcours").click().run()
    app.switch_page("ecrans/page_calendrier.py").run()
    app.date_input(key="calendrier_mois").set_value(None).run()

    assert not app.exception
    assert app.button(key="calendrier_precedent").disabled
    assert app.button(key="calendrier_suivant").disabled

@pytest.mark.parametrize("nombre_fiches", [0, 2])
def test_grille_calendrier_affiche_nombre_rendez_vous(nombre_fiches):
    """Vérifie que la grille indique le nombre de rendez-vous qui tombent le même jour."""
    profil = UserProfile().demarrer_parcours(
        "pregnancy",
        date(2026, 9, 28),
    )

    for _ in range(nombre_fiches):
        profil = profil.ajouter_rendez_vous(
            Appointment(
                journey_id=profil.active_journey_id, # type: ignore
                date=date(2026, 10, 12),
            )
        )

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.switch_page("ecrans/page_calendrier.py").run()

    app.date_input(
        key="calendrier_mois"
    ).set_value(date(2026, 10, 1)).run()

    assert not app.exception
    assert len(app.table) == 1

    grille = app.table[0].value

    assert list(grille.columns) == [
        "Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"
    ]
    assert grille.shape == (5, 7)
    assert grille.iloc[0]["Lun"] == ""
    assert grille.iloc[0]["Jeu"] == "1"
    assert grille.iloc[2]["Lun"] == "12 (2 RDV)" if nombre_fiches else "12"
    assert grille.iloc[4]["Sam"] == "31"
    assert grille.iloc[4]["Dim"] == ""
    assert app.session_state["profil"] == profil

def test_calendrier_affiche_un_rendez_vous_cree_depuis_un_suivi_conception():
    """Vérifie qu’un rendez-vous créé dans un suivi conception apparaît dans son calendrier."""
    import json

    date_rdv = date.today() - timedelta(days=9)
    app = AppTest.from_file("../app.py").run()
    app.button(key="accueil_demarrer_conception").click().run()
    app.switch_page("ecrans/mon_suivi.py").run()

    assert not app.exception
    assert "Ouvrir Mes rendez-vous" in [
        element.proto.label for element in app.get("page_link")
    ]
    app.date_input(key="conception_dernieres_regles").set_value(date_rdv)
    next(
        bouton for bouton in app.button if bouton.label == "Calculer mes repères"
    ).click().run()
    app.button(key="enregistrer_reperes_conception").click().run()

    app.switch_page("ecrans/mes_rendez_vous.py").run()
    assert not app.exception
    profil = app.session_state["profil"]
    parcours, = profil.journeys
    assert parcours.type == "conception"
    app.selectbox(key=f"type_rdv_{parcours.id}").set_value("preconception")
    app.date_input(key=f"date_rdv_{parcours.id}").set_value(date_rdv)
    app.button(key="creer_rendez_vous").click().run()

    assert not app.exception
    fiche, = app.session_state["profil"].appointments
    assert fiche.journey_id == parcours.id
    assert fiche.appointment_type == "preconception"
    assert fiche.date == date_rdv

    app.switch_page("ecrans/page_calendrier.py").run()
    app.date_input(key="calendrier_mois").set_value(date_rdv).run()

    assert not app.exception
    graphique, = app.get("plotly_chart")
    trace, jours_selectionnables = json.loads(graphique.proto.spec)["data"]
    assert f"{date_rdv:%d/%m/%Y} · Passé<br>Début des règles déclaré<br>1 rendez-vous" in [
        info for semaine in trace["customdata"] for info in semaine
    ]
    assert jours_selectionnables["customdata"] == [date_rdv.isoformat()]


@pytest.mark.parametrize("archive", [False, True])
def test_calendrier_regles_et_rendez_vous_meme_jour(archive, monkeypatch):
    """Vérifie que la grille présente à la fois un repère de règles et un rendez-vous le même jour."""
    monkeypatch.setattr("nurtureai.interface.calendrier.date_paris", lambda: date(2026, 9, 28))
    import json

    profil = UserProfile().demarrer_parcours(
        "conception",
        date(2026, 9, 1),
    )
    identifiant = profil.active_journey_id

    profil = profil.renseigner_reperes_actifs(
        ConceptionJourney(
            last_period_date=date(2026, 9, 28),
            period_length=5,
        )
    )
    profil = profil.ajouter_rendez_vous(
        Appointment(
            journey_id=identifiant, # type: ignore
            date=date(2026, 9, 28),
        )
    )

    if archive:
        profil = profil.changer_parcours(
            "pregnancy",
            date(2026, 9, 29),
        )

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.switch_page("ecrans/page_calendrier.py").run()

    app.selectbox(
        key="calendrier_parcours"
    ).set_value(identifiant)
    app.date_input(
        key="calendrier_mois"
    ).set_value(date(2026, 9, 1)).run()

    assert not app.exception

    grille = app.table[0].value
    assert grille.iloc[4]["Lun"] == (
        "28 (1 RDV) ; Début des règles déclaré"
    )
    assert grille.iloc[4]["Mar"] == "29 ; Jour de règles estimé"

    graphique, = app.get("plotly_chart")
    trace = json.loads(graphique.proto.spec)["data"][0]
    assert trace["z"][4][0] == 1
    assert trace["z"][4][1] == 2
    assert trace["z"][4][6] is None
    assert trace["text"][4][0] == "28<br>📅 1"
    assert trace["customdata"][4][0] == (
        "28/09/2026 · Aujourd’hui<br>Début des règles déclaré<br>1 rendez-vous"
    )

    app.date_input(
        key="calendrier_mois"
    ).set_value(date(2026, 10, 1)).run()

    assert not app.exception

    grille = app.table[0].value
    assert grille.iloc[0]["Jeu"] == "1 ; Jour de règles estimé"
    assert grille.iloc[0]["Ven"] == "2 ; Jour de règles estimé"
    assert grille.iloc[0]["Sam"] == "3"

    graphique, = app.get("plotly_chart")
    trace = json.loads(graphique.proto.spec)["data"][0]
    assert trace["z"][0][3:6] == [2, 2, 0]
    assert trace["customdata"][0][3] == "01/10/2026 · À venir<br>Jour de règles estimé"
    assert app.session_state["profil"] == profil


def test_calendrier_conception_sans_date_ne_projette_pas_regles():
    """Vérifie qu’un parcours conception sans date de référence ne projette aucun repère de règles."""
    profil = UserProfile().demarrer_parcours(
        "conception",
        date(2026, 9, 1),
    )
    profil = profil.renseigner_reperes_actifs(ConceptionJourney())

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.switch_page("ecrans/page_calendrier.py").run()

    assert not app.exception

    cellules = app.table[0].value.to_numpy().flatten()
    assert all("règles" not in cellule for cellule in cellules)

@pytest.mark.parametrize(
    "methode, terme, jour, libelle",
    [
        ("due_date", None, 20, "DPA renseignée"),
        ("last_period", 280, 8, "DPA estimée"),
        ("last_period", 287, 15, "DPA estimée"),
        ("last_period", None, 20, None),
    ],
)
def test_calendrier_affiche_dpa_sans_modifier_profil(
    methode, terme, jour, libelle
):
    """Vérifie que la DPA figure dans le calendrier sans modification du profil."""
    profil = UserProfile().demarrer_parcours(
        "pregnancy",
        date(2026, 1, 1),
    )
    identifiant = profil.active_journey_id
    assert identifiant is not None

    profil = profil.renseigner_reperes_actifs(
        PregnancyJourney(
            dating_method=methode,
            last_period_date=date(2026, 1, 1),
            estimated_due_date=(
                date(2026, 10, 20)
                if methode == "due_date"
                else None
            ),
            term_reference_days=terme,
            dating_rule_version=(
                "sa-reference-v1" if terme is not None else None
            ),
        )
    )
    profil = profil.ajouter_rendez_vous(
        Appointment(
            journey_id=identifiant,
            date=date(2026, 10, jour),
        )
    )

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.switch_page("ecrans/page_calendrier.py").run()

    app.date_input(
        key="calendrier_mois"
    ).set_value(date(2026, 10, 1)).run()

    assert not app.exception

    cellules = app.table[0].value.to_numpy().flatten()
    attendu = f"{jour} (1 RDV)"

    if libelle is not None:
        attendu += f" ; {libelle}"
    else:
        assert all("DPA" not in cellule for cellule in cellules)

    assert attendu in cellules
    assert app.session_state["profil"] == profil

@pytest.mark.parametrize(
    "mois, mois_vide",
    [(9, True), (10, False)],
)
def test_calendrier_message_mois_vide_tient_compte_dpa(
    mois, mois_vide
):
    """Vérifie qu’une DPA affichée empêche le mois d’être présenté comme vide."""
    profil = UserProfile().demarrer_parcours(
        "pregnancy",
        date(2026, 1, 1),
    )
    profil = profil.renseigner_reperes_actifs(
        PregnancyJourney(
            dating_method="due_date",
            estimated_due_date=date(2026, 10, 20),
        )
    )

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.switch_page("ecrans/page_calendrier.py").run()

    app.date_input(
        key="calendrier_mois"
    ).set_value(date(2026, mois, 1)).run()

    assert not app.exception

    messages = [element.value for element in app.info]

    assert (
        "Aucun événement pour ce mois et ce parcours." in messages
    ) == mois_vide

    if not mois_vide:
        cellules = app.table[0].value.to_numpy().flatten()
        assert "20 ; DPA renseignée" in cellules

    assert app.session_state["profil"] == profil

@pytest.mark.parametrize("avec_rendez_vous", [False, True])
def test_calendrier_prochaines_regles_et_rendez_vous(
    avec_rendez_vous,
):
    """Vérifie que les prochaines règles estimées et les rendez-vous figurent dans le mois attendu."""
    profil = UserProfile().demarrer_parcours(
        "conception",
        date(2026, 9, 1),
    )
    identifiant = profil.active_journey_id
    assert identifiant is not None

    profil = profil.renseigner_reperes_actifs(
        ConceptionJourney(
            last_period_date=date(2026, 9, 12),
            average_cycle_length=28,
        )
    )

    if avec_rendez_vous:
        profil = profil.ajouter_rendez_vous(
            Appointment(
                journey_id=identifiant,
                date=date(2026, 10, 10),
            )
        )

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.switch_page("ecrans/page_calendrier.py").run()

    app.date_input(
        key="calendrier_mois"
    ).set_value(date(2026, 10, 1)).run()

    assert not app.exception

    cellules = app.table[0].value.to_numpy().flatten()
    debut = "10 (1 RDV)" if avec_rendez_vous else "10"

    assert (
        f"{debut} ; Début des prochaines règles estimé"
    ) in cellules

    assert "Aucun événement pour ce mois et ce parcours." not in [
        element.value for element in app.info
    ]

    app.date_input(
        key="calendrier_mois"
    ).set_value(date(2026, 11, 1)).run()

    assert not app.exception

    cellules = app.table[0].value.to_numpy().flatten()
    assert all(
        "prochaines règles" not in cellule
        for cellule in cellules
    )
    assert app.session_state["profil"] == profil

@pytest.mark.parametrize("cas", ["vide", "erreur", "fiche"])
def test_affichage_timeline_grossesse(monkeypatch, cas):
    """Vérifie le rendu d’une timeline contenant une étape, vide ou indisponible."""
    from nurtureai.suivi import timeline

    profil = UserProfile().demarrer_parcours(
        "pregnancy",
        date(2026, 1, 1),
    )
    reperes = PregnancyJourney(
        dating_method="due_date",
        estimated_due_date=date(2026, 10, 22),
    )
    profil = profil.renseigner_reperes_actifs(reperes)
    appels = []

    def fausse_timeline(reperes_recus, date_reference):
        """Capture les repères transmis et simule la timeline, son absence ou une erreur."""
        assert type(date_reference) is date
        appels.append(reperes_recus)

        if cas == "erreur":
            raise ValueError("Erreur simulée")

        if cas == "vide":
            return ()

        return (
            {
                "position": "unknown",
                "etape": {
                    "id": "etape_fictive",
                    "title": "Étape fictive de test",
                    "window": {"start": 77, "end": 97},
                    "when": "Période de test.",
                    "why": "Objectif de test.",
                    "how": "Description de test.",
                    "questions": ["Question de test ?"],
                    "source": {
                        "name": "Source fictive",
                        "title": "Document fictif de test",
                        "retrieved_at": "2026-10-02",
                        "url": "https://example.org/",
                    },
                },
            },
        )

    monkeypatch.setattr(
        timeline,
        "construire_timeline",
        fausse_timeline,
    )

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil

    choisir_ecran_de_test(app, "Grossesse en cours")

    assert not app.exception
    assert appels == [reperes]
    assert app.session_state["profil"] == profil
    assert "Mes données" in [
        element.value for element in app.subheader
    ]

    resume, onglet_timeline = app.tabs
    assert (resume.label, onglet_timeline.label) == ("Résumé", "Timeline")
    assert [element.value for element in resume.subheader] == [
        "Ma fiche de la semaine"
    ]
    assert [element.value for element in onglet_timeline.subheader] == [
        "Les étapes de mon suivi grossesse"
    ]

    if cas == "vide":
        assert (
            "Aucune fiche de suivi disponible pour le moment."
        ) in [element.value for element in onglet_timeline.info]

    elif cas == "erreur":
        assert any(
            "Les étapes de suivi sont indisponibles." in element.value
            for element in onglet_timeline.warning
        )

    else:
        fiche = next(
            element for element in onglet_timeline.expander
            if element.label == "Étape fictive de test"
        )

        assert "Position indéterminée" in [
            element.value for element in fiche.caption
        ]
        assert "1. Question de test ?" in [
            element.value for element in fiche.text
        ]

@pytest.mark.parametrize(
    "jours_sa, libelle",
    [
        (77, "Période en cours"),
        (98, "Période passée"),
    ],
)
def test_timeline_reelle_affiche_sources_et_position(
    jours_sa, libelle
):
    """Vérifie les sources et la position des étapes dans la timeline livrée."""
    from nurtureai.suivi.timeline import charger_timeline

    etape = next(
        etape for etape in charger_timeline()["etapes"]
        if etape["id"] == "echographie_premier_trimestre"
    )

    origine = date.today() - timedelta(days=jours_sa)

    profil = UserProfile().demarrer_parcours(
        "pregnancy",
        origine,
    )
    profil = profil.renseigner_reperes_actifs(
        PregnancyJourney(
            dating_method="last_period",
            last_period_date=origine,
        )
    )

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil

    choisir_ecran_de_test(app, "Grossesse en cours")

    assert not app.exception

    fiche = next(
        element for element in app.expander
        if element.label == etape["title"]
    )

    assert libelle in [
        element.value for element in fiche.caption
    ]

    textes = [element.value for element in fiche.text]
    assert etape["source"]["title"] in textes

    secondaire = etape["secondary_sources"][0]
    assert secondaire["title"] in textes

    liens = {
        element.proto.label: element.proto.url
        for element in fiche.get("link_button")
    }

    assert liens["Consulter la source"] == (
        etape["source"]["url"]
    )
    assert liens["Consulter la référence secondaire"] == (
        secondaire["url"]
    )
    assert liens["Conditions de réutilisation"] == (
        secondaire["terms_url"]
    )

    assert any(
        "Référence de recoupement" in element.value
        for element in fiche.caption
    )

    assert app.session_state["profil"] == profil

@pytest.mark.parametrize(
    "jours_sa, type_element, attendu",
    [
        (76, "markdown", "**Prochaine période disponible**"),
        (77, "markdown", "**Repère actuel**"),
        (98, "markdown", "**Prochaine période disponible**"),
        (139, "markdown", "**Prochaine période disponible**"),
        (140, "markdown", "**Repère actuel**"),
        (174, "markdown", "**Repère actuel**"),
        (175, "markdown", "**Prochaine période disponible**"),
        (209, "markdown", "**Prochaine période disponible**"),
        (210, "markdown", "**Repère actuel**"),
        (244, "markdown", "**Repère actuel**"),
        (
            245,
            "info",
            "Aucune prochaine période dans les fiches disponibles. Cela ne signifie pas que le suivi est terminé.",
        ),
        (
            None,
            "info",
            "Complétez les repères de datation enregistrés pour situer les étapes de suivi.",
        ),
    ],
)
def test_timeline_repere_mis_en_avant(
    jours_sa, type_element, attendu
):
    """Vérifie que l’interface met en avant le repère approprié."""
    origine = date.today() - timedelta(days=jours_sa or 0)

    profil = UserProfile().demarrer_parcours(
        "pregnancy",
        origine,
    )

    if jours_sa is not None:
        profil = profil.renseigner_reperes_actifs(
            PregnancyJourney(
                dating_method="last_period",
                last_period_date=origine,
            )
        )

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil

    choisir_ecran_de_test(app, "Grossesse en cours")

    assert not app.exception

    assert attendu in [
        element.value for element in app.get(type_element) # type: ignore
    ]

    if jours_sa is None or jours_sa == 245:
        assert not any(
            element.value in (
                "**Repère actuel**",
                "**Prochaine période disponible**",
            )
            for element in app.markdown
        )

    assert app.session_state["profil"] == profil

@pytest.mark.parametrize(
    "cas",
    ["sans_parcours", "sans_reperes", "vide", "erreur", "fiche", "licence", "reference",],
)
def test_affichage_fiche_hebdomadaire(monkeypatch, cas):
    """Vérifie le rendu des fiches hebdomadaires avec leurs attributions et leurs états de repli."""
    from nurtureai.suivi import fiches_hebdomadaires

    appels = []

    def faux_chargement():
        """Compte les chargements et retourne la fiche, le résultat vide ou l’erreur simulée."""
        appels.append(True)

        if cas == "erreur":
            raise ValueError("Erreur simulée")

        if cas == "vide":
            return ()

        fiche = {
            "week_sa": 9,
            "title": "Fiche hebdomadaire fictive",
            "body": "Texte réservé au test.",
            "source": {
                "name": "Source fictive",
                "title": "Document fictif",
                "url": "https://example.org/semaine",
                "retrieved_at": "2026-10-04",
            },
        }

        if cas == "licence":
            fiche["attribution"] = {
                "mode": "licence",
                "text": "Mention de licence fictive.",
                "url": "https://example.org/licence",
            }

        if cas == "reference":
            fiche["attribution"] = {
                "mode": "reference",
                "text": "Reference: example.org",
                "url": "https://example.org/",
            }

        return (fiche,)

    monkeypatch.setattr(
        fiches_hebdomadaires,
        "charger_fiches_hebdomadaires",
        faux_chargement,
    )

    profil = UserProfile()
    origine = date.today() - timedelta(days=65)

    if cas != "sans_parcours":
        profil = profil.demarrer_parcours("pregnancy", origine)

        if cas != "sans_reperes":
            profil = profil.renseigner_reperes_actifs(
                PregnancyJourney(
                    dating_method="last_period",
                    last_period_date=origine,
                )
            )

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil

    choisir_ecran_de_test(app, "Grossesse en cours")

    assert not app.exception
    assert app.session_state["profil"] == profil
    assert bool(appels) == (
        cas not in ("sans_parcours", "sans_reperes")
    )

    attendus = {
        "sans_parcours": (
            "info",
            "Le guide est réservé aux parcours grossesse actifs.",
        ),
        "sans_reperes": (
            "info",
            "Complétez les repères enregistrés pour déterminer la semaine SA.",
        ),
        "vide": (
            "caption",
            "Le guide utilise les repères enregistrés du parcours actif.",
        ),
        "erreur": (
            "warning",
            "La fiche hebdomadaire est indisponible : les repères ou le contenu doivent être vérifiés.",
        ),
        "fiche": (
            "text",
            "Texte réservé au test.",
        ),
        "licence": (
            "text",
            "Mention de licence fictive.",
        ),
        "reference": (
            "text",
            "Texte réservé au test.",
        ),
    }

    type_element, texte = attendus[cas]
    assert texte in [
        element.value for element in app.get(type_element) # type: ignore
    ]

    if cas in ("fiche", "reference"):
        liens = {
            element.proto.label: element.proto.url
            for element in app.get("link_button")
        }
        assert liens["Source de la fiche hebdomadaire"] == (
            "https://example.org/semaine"
        )

    if cas == "reference":
        liens = {
            element.proto.label: element.proto.url
            for element in app.get("link_button")
        }

        assert liens["Reference: example.org"] == (
            "https://example.org/"
        )
        assert "Licence de la fiche hebdomadaire" not in liens

        assert "Document fictif" in [
            element.value for element in app.text
        ]
        assert (
            "Source : Source fictive ; consultée le 2026-10-04."
        ) in [
            element.value for element in app.caption
        ]

    if cas == "licence":
        liens = {
            element.proto.label: element.proto.url
            for element in app.get("link_button")
        }

        assert liens["Licence de la fiche hebdomadaire"] == (
            "https://example.org/licence"
        )
        assert "Source de la fiche hebdomadaire" not in liens

        assert "Document fictif" not in [
            element.value for element in app.text
        ]
        assert not any(
            "Source fictive" in element.value
            for element in app.caption
        )

@pytest.mark.parametrize(
    "methode, duree_reference",
    [
        ("last_period", None),
        ("due_date", 280),
        ("due_date", 287),
    ],
)
def test_affichage_fiche_reelle_9_sa(methode, duree_reference):
    """Vérifie que la fiche livrée à 9 SA s’affiche avec les deux méthodes de datation testées."""
    aujourd_hui = date.today()
    origine = aujourd_hui - timedelta(days=65)

    profil = UserProfile().demarrer_parcours(
        "pregnancy",
        origine,
    )

    if methode == "last_period":
        reperes = PregnancyJourney(
            dating_method="last_period",
            last_period_date=origine,
        )
    else:
        assert duree_reference is not None

        reperes = PregnancyJourney(
            dating_method="due_date",
            estimated_due_date=(
                aujourd_hui
                + timedelta(days=duree_reference - 65)
            ),
            term_reference_days=duree_reference,
            dating_rule_version="sa-reference-v1",
        )

    profil = profil.renseigner_reperes_actifs(reperes)

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil

    choisir_ecran_de_test(app, "Grossesse en cours")

    assert not app.exception

    textes = [element.value for element in app.text]

    assert "Autour de 9 SA : visage et premiers mouvements" in textes
    assert any("Des mouvements précoces" in texte for texte in textes)

    liens = {
        element.proto.label: element.proto.url
        for element in app.get("link_button")
    }

    assert liens["Source de la fiche hebdomadaire"] == (
        "https://www.betterhealth.vic.gov.au/"
        "health/HealthyLiving/pregnancy-week-by-week"
    )
    assert liens["Reference: www.betterhealth.vic.gov.au"] == (
        "https://www.betterhealth.vic.gov.au/"
    )
    assert "Licence de la fiche hebdomadaire" not in liens

    assert "Références complémentaires" in [
        element.label for element in app.expander
    ]

    assert liens["Consulter : Pregnancy at week 9"] == (
        "https://www.pregnancybirthbaby.org.au/"
        "pregnancy/pregnancy-stages/pregnancy-at-week-9"
    )
    assert liens["Consulter : Your baby's movements"] == (
        "https://www.nhs.uk/pregnancy/keeping-well/"
        "your-babys-movements/"
    )

    assert app.session_state["profil"] == profil

def test_aide_urgence_accessible_pendant_lecture_profil(monkeypatch):
    """Vérifie que l’aide d’urgence reste accessible pendant la lecture initiale du profil."""
    from nurtureai.stockage import stockage_navigateur
    from nurtureai.assistant.intentions import MESSAGE_URGENCE

    monkeypatch.setattr(
        stockage_navigateur,
        "lire_sauvegarde_initiale",
        lambda: None,
    )

    app = AppTest.from_file("../app.py").run()

    assert not app.exception
    assert "À propos de NurtureAI" in [
        element.label for element in app.expander
    ]

    assert "Lecture de votre sauvegarde locale…" in [
        element.value for element in app.info
    ]

    assert "Besoin d’aide en urgence ?" in [
        element.label for element in app.expander
    ]

    assert MESSAGE_URGENCE in [
        element.value for element in app.warning
    ]

    assert len(app.radio) == 0

def bouton_envoi_assistant(app):
    """Repère le bouton d’autorisation et d’envoi dans le chat."""
    return next(
        bouton for bouton in app.button
        if bouton.label == "Autoriser et envoyer à Groq (GroqCloud)"
    )


def test_assistant_integre_conserve_et_efface_reponse(monkeypatch, fiche_pour_edition):
    """Vérifie que le chat intégré conserve sa réponse pendant la navigation et la retire après effacement."""
    import json
    from nurtureai.assistant import assistant_groq
    from nurtureai.assistant.intentions import MESSAGE_URGENCE

    appels = []
    reponse = "Réponse fictive."
    reponse_affichee = "Réponse fictive. ［1］"

    def faux_appel(messages, *, cle_api, modele):
        """Enregistre les requêtes et produit une classification puis une réponse citée simulées."""
        assert cle_api == "cle-fictive"
        appels.append(messages)

        if len(appels) == 1:
            return "GENERAL_INFORMATION"

        if len(appels) == 2:
            return json.dumps({"faits": [{"texte": reponse, "phrases": ["P1"]}], "manques": []})
        assert len(appels) == 3
        return json.dumps({"verdicts": {"A1": "etayee"}, "couverture": "complete", "manques": []})

    monkeypatch.setattr(
        assistant_groq,
        "generer_reponse_groq",
        faux_appel,
    )

    app = app_mon_suivi()
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()
    assert not app.exception
    profil_initial, fiche_fictive = fiche_pour_edition
    app.session_state["profil"] = profil_initial
    app.switch_page("ecrans/page_assistant.py").run()
    assert not app.exception

    elements_page = list(app.main)
    saisie = app.chat_input(key="assistant_saisie_chat")
    aide = next(element for element in app.main.expander if element.label == "Besoin d’aide en urgence ?")
    assert elements_page.index(saisie) < elements_page.index(aide)
    assert "Mes données" in [element.value for element in app.sidebar.subheader]

    modele = "qwen/qwen3.8-27b"
    app.selectbox(key="assistant_modele").set_value(modele).run()
    question = "À quoi sert une consultation avant une grossesse ?"
    app.chat_input(key="assistant_saisie_chat").set_value(question).run()

    assert not app.exception
    assert len(app.json) == 1
    apercu = json.loads(app.json[0].value)

    assert appels == []

    bouton_envoi_assistant(app).click().run()

    assert not app.exception
    assert len(appels) == 3
    assert json.loads(appels[0][1]["content"]) == {"question": question}
    assert list(appels[1]) == apercu

    contenu = json.loads(appels[1][1]["content"])
    assert set(contenu) == {"question", "documents"}
    assert contenu["question"] == question

    messages_transmis = json.dumps(appels, ensure_ascii=False)
    for valeur in (
        profil_initial.id,
        fiche_fictive.id,
        fiche_fictive.notes,
        *fiche_fictive.questions,
        "cle-fictive",
    ):
        assert valeur not in messages_transmis
    assert reponse_affichee in [element.value for element in app.markdown]

    app.switch_page("ecrans/mon_suivi.py").run()
    assert not app.exception
    assert not app.chat_input

    app.switch_page("ecrans/page_assistant.py").run()

    assert not app.exception
    assert len(appels) == 3
    assert app.chat_message[0].name == "user"
    assert app.chat_message[0].text[0].value == question
    assert app.selectbox(key="assistant_modele").value == modele
    assert reponse_affichee in [element.value for element in app.markdown]

    # La conversation conserve la réponse pendant la préparation de la question suivante.
    app.chat_input(key="assistant_saisie_chat").set_value(
        "Quels sujets préparer avant une grossesse ?"
    ).run()

    assert not app.exception
    assert "assistant_resultat" not in app.session_state
    assert reponse_affichee in [
        element.value for element in app.markdown
    ]

    assert len(app.json) == 1

    # Le traitement local d’urgence laisse la page accessible.
    app.chat_input(key="assistant_saisie_chat").set_value(
        "C’est une urgence médicale pour moi."
    ).run()

    assert not app.exception
    assert len(appels) == 3
    assert MESSAGE_URGENCE in [
        element.value for element in app.warning
    ]
    assert "Mes données" in [
        element.value for element in app.subheader
    ]
    assert app.session_state["profil"] == profil_initial

def test_quota_rendez_vous_preserve_edition_manuelle(
    monkeypatch, fiche_pour_edition
):
    """Vérifie qu’une erreur de quota Groq laisse la fiche modifiable manuellement."""
    from types import SimpleNamespace

    import httpx
    from nurtureai.assistant import generation_groq

    appels = []
    requete = httpx.Request("POST", "https://example.org/generation")

    class FauxClientGroq:
        def __init__(self, **options):
            """Branche la complétion de test utilisée pour simuler l’erreur de quota."""
            self.chat = SimpleNamespace(
                completions=SimpleNamespace(create=self.creer)
            )

        def __enter__(self):
            """Renvoie le client simulé à l’entrée du gestionnaire de contexte."""
            return self

        def __exit__(self, *args):
            """Laisse l’erreur de quota se propager à la sortie du gestionnaire de contexte."""
            return False

        def creer(self, **parametres):
            """Enregistre les paramètres et lève une réponse simulée de statut HTTP 429."""
            appels.append(parametres)
            raise generation_groq.APIStatusError(
                "DETAIL_TECHNIQUE_NON_PUBLIC",
                response=httpx.Response(429, request=requete),
                body=None,
            )

    monkeypatch.setattr(generation_groq, "Groq", FauxClientGroq)

    profil, fiche = fiche_pour_edition
    app = app_mon_suivi()
    app.secrets["GROQ_ALLOW_SERVER_KEY"] = True
    app.secrets["GROQ_API_KEY"] = "cle-fictive"
    app.run()
    app.session_state["profil"] = profil
    app.switch_page("ecrans/mes_rendez_vous.py").run()

    app.checkbox(key=f"preparation_rdv_notes_{fiche.id}").check().run()
    app.button(key=f"preparation_rdv_preparer_{fiche.id}").click().run()
    app.checkbox(key=f"preparation_rdv_autorisation_{fiche.id}").check().run()
    assert appels == []

    app.button(key=f"preparation_rdv_proposer_{fiche.id}").click().run()

    assert not app.exception
    assert len(appels) == 1
    assert app.session_state["profil"] == profil
    assert "Statut : controle_indisponible" in [
        element.value for element in app.caption
    ]
    assert any(
        "Aucune reformulation n’a été effectuée" in element.value
        for element in app.info
    )
    assert all(
        not (champ.key or "").startswith("preparation_rdv_relecture_")
        for champ in app.text_area
    )

    cle = f"edition_rdv_{fiche.id}_{fiche.updated_at.isoformat()}"
    app.checkbox(key=cle).check().run()
    app.text_area(key=f"questions_{cle}").set_value(
        "Question initiale ?\nQuestion ajoutée manuellement ?"
    )
    app.button(key=f"enregistrer_{cle}").click().run()

    assert not app.exception
    modifiee = app.session_state["profil"].appointments[0]
    assert modifiee.id == fiche.id
    assert modifiee.notes == fiche.notes
    assert modifiee.questions == (
        "Question initiale ?",
        "Question ajoutée manuellement ?",
    )
    assert len(appels) == 1

def test_transition_refusee_preserve_profil_actif(simuler_stockage_navigateur):
    """Vérifie qu’un refus d’écriture conserve le profil et le parcours actif précédents."""
    app = app_mon_suivi().run()
    choisir_ecran_de_test(app, "Projet de conception")
    app.button(key="demarrer_parcours").click().run()

    profil_avant = app.session_state["profil"]
    simuler_stockage_navigateur["texte"] = exporter_profil(profil_avant)
    app.run()

    app.checkbox(key="confirmer_changement_parcours").check().run()
    erreur = "Le profil proposé n’a pas pu être enregistré."
    simuler_stockage_navigateur["erreur_operation"] = erreur
    app.button(key="changer_parcours_actif").click().run()

    assert not app.exception
    assert erreur in [element.value for element in app.error]
    assert app.session_state["profil"] == profil_avant

def test_simulateur_cycle_fictif_independant_du_profil():
    """Vérifie que l’exemple fictif du simulateur ne modifie pas le profil."""
    import json

    app = AppTest.from_file("../app.py").switch_page("ecrans/outils_simulation.py").run()
    app.radio(key="outil_simulation").set_value("Ovulation et fenêtre fertile").run()
    profil_initial = app.session_state["profil"]
    simulateur = app.main

    assert any("du 20/09/2026 au 25/09/2026 inclus" in m.value for m in simulateur.markdown)
    assert any("méthode contraceptive" in w.value for w in simulateur.warning)
    assert any("has-sante.fr" in m.value and "doi.org" in m.value for m in simulateur.markdown)
    graphique, = app.get("plotly_chart")
    traces = json.loads(graphique.proto.spec)["data"]
    assert traces[-2]["name"] == "Fenêtre fertile simulée"
    assert traces[-1]["marker"]["symbol"] == "star"
    assert all("Jour actuel" not in trace["name"] for trace in traces)

    app.selectbox(key="simulateur_duree_cycle_fictif").set_value(30).run()
    assert not app.exception
    assert any("du 22/09/2026 au 27/09/2026 inclus" in m.value for m in app.markdown)
    assert app.session_state["profil"] == profil_initial


def test_outils_de_reperes_independants_du_profil():
    """Calcule des repères ponctuels sans inscrire de données dans le parcours."""
    app = AppTest.from_file("../app.py").switch_page("ecrans/outils_simulation.py").run()
    profil = UserProfile().demarrer_parcours("conception", date.today())
    app.session_state["profil"] = profil
    app.date_input(key="outil_cycle_date").set_value(date.today() - timedelta(days=9)).run()
    assert app.metric[0].value == "10"

    app.radio(key="outil_simulation").set_value("Repères de grossesse").run()
    app.date_input(key="outil_grossesse_regles").set_value(date.today() - timedelta(days=70)).run()

    assert not app.exception
    assert app.metric[0].value == "10 SA + 0 jours"
    assert app.session_state["profil"] == profil


def test_simulateur_saisie_libre_et_cycle_trop_court():
    """Vérifie le calcul en saisie libre et le repli pour un cycle trop court."""
    app = AppTest.from_file("../app.py").switch_page("ecrans/outils_simulation.py").run()
    app.radio(key="outil_simulation").set_value("Ovulation et fenêtre fertile").run()
    profil_initial = app.session_state["profil"]
    app.radio(key="simulateur_mode").set_value("Saisie libre").run()
    assert not any("Ovulation simulée" in m.value for m in app.markdown)

    app.date_input(key="simulateur_date_regles").set_value(date(2024, 2, 20))
    app.number_input(key="simulateur_duree_cycle").set_value(30).run()
    assert not app.exception
    assert any("du 01/03/2024 au 06/03/2024 inclus" in m.value for m in app.markdown)
    assert app.session_state["profil"] == profil_initial

    app.number_input(key="simulateur_duree_cycle").set_value(19).run()
    assert not any("Ovulation simulée" in m.value for m in app.markdown)
    assert any("Aucune date" in info.value for info in app.info)


@pytest.mark.parametrize("type_actif", ["conception", "pregnancy"])
def test_metriques_actives_visibles_depuis_autre_ecran(type_actif):
    """Vérifie que les métriques du parcours actif restent visibles depuis l’autre écran de suivi."""
    origine = date.today() - timedelta(days=11)
    if type_actif == "conception":
        reperes = ConceptionJourney(last_period_date=origine)
        ecran = "Grossesse en cours"
        attendu = {"Jour du cycle (suivi actif)": "12"}
    else:
        reperes = PregnancyJourney(
            dating_method="last_period",
            last_period_date=origine,
            term_reference_days=280,
            dating_rule_version="sa-reference-v1",
        )
        ecran = "Projet de conception"
        attendu = {
            "Âge estimé (suivi actif)": "1 SA + 4 jours",
            "DPA (suivi actif)": (origine + timedelta(days=280)).strftime("%d/%m/%Y"),
        }

    app = app_mon_suivi().run()
    profil = UserProfile().demarrer_parcours(type_actif, date.today())
    app.session_state["profil"] = profil.renseigner_reperes_actifs(reperes)
    choisir_ecran_de_test(app, ecran)

    assert not app.exception
    mesures = {mesure.label: mesure.value for mesure in app.metric}
    assert attendu.items() <= mesures.items()
    if type_actif == "pregnancy":
        assert app.get("progress")[0].proto.text.endswith("4%")


@pytest.mark.parametrize("jour_cycle", [None, 10, 29])
def test_diagramme_cycle_affiche_les_reperes_enregistres(jour_cycle):
    """Vérifie les repères enregistrés et le placement du jour courant dans le diagramme du cycle."""
    import json

    aujourd_hui = date.today()
    debut = (
        aujourd_hui - timedelta(days=jour_cycle - 1)
        if jour_cycle is not None
        else None
    )
    profil = UserProfile().demarrer_parcours("conception", aujourd_hui)
    profil = profil.renseigner_reperes_actifs(
        ConceptionJourney(last_period_date=debut)
    )
    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.run()

    assert not app.exception
    graphiques = app.get("plotly_chart")
    if jour_cycle is None:
        assert not graphiques
        assert any("Renseignez le début des dernières règles" in info.value for info in app.info)
        return

    graphique, = graphiques
    traces = json.loads(graphique.proto.spec)["data"]
    assert [trace["name"] for trace in traces[:3]] == [
        "Début des règles déclaré (J1)",
        "Jours de règles estimés",
        "Reste du cycle de référence",
    ]
    prochaine_date = debut + timedelta(days=28)
    assert traces[-1]["name"] == f"Prochaines règles estimées le {prochaine_date:%d/%m/%Y}"
    assert traces[-1]["marker"]["symbol"] == "diamond"
    if jour_cycle == 10:
        assert traces[3]["name"] == "Jour actuel (J10)"
        assert traces[3]["marker"]["symbol"] == "circle"
    else:
        assert len(traces) == 4
        assert any("Actualisez les repères" in caption.value for caption in app.caption)
    assert app.session_state["profil"] == profil


@pytest.mark.parametrize("duree_cycle", [19, 28])
def test_diagramme_cycle_affiche_la_fertilite_sur_demande(duree_cycle):
    """Vérifie l’affichage sur demande de l’ovulation et de la fenêtre fertile simulées."""
    import json

    aujourd_hui = date.today()
    debut = aujourd_hui - timedelta(days=9)
    profil = UserProfile().demarrer_parcours("conception", aujourd_hui)
    profil = profil.renseigner_reperes_actifs(
        ConceptionJourney(last_period_date=debut, average_cycle_length=duree_cycle)
    )
    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.run()

    graphique, = app.get("plotly_chart")
    traces = json.loads(graphique.proto.spec)["data"]
    assert all("simulée" not in trace["name"] for trace in traces)

    app.toggle(key="conception_diagramme_simulation").set_value(True).run()

    assert not app.exception
    graphique, = app.get("plotly_chart")
    traces = json.loads(graphique.proto.spec)["data"]
    if duree_cycle == 19:
        assert all("simulée" not in trace["name"] for trace in traces)
        assert any("six jours" in info.value for info in app.info)
    else:
        arc, ovulation = traces[-2:]
        assert arc["name"] == "Fenêtre fertile simulée"
        assert arc["width"] == pytest.approx([6 / 28 * 360])
        assert ovulation["name"] == "Ovulation simulée"
        assert ovulation["marker"]["symbol"] == "star"
        assert ovulation["theta"] == pytest.approx([13.5 / 28 * 360])
        assert "J9 à J14 inclus." in " ".join(
            element.value for element in app.markdown
        )
    assert app.session_state["profil"] == profil


@pytest.mark.parametrize("datation_disponible", [False, True])
def test_graphique_timeline_reutilise_les_fenetres_editoriales(datation_disponible):
    """Vérifie que le graphique reprend les fenêtres éditoriales et gère une datation absente."""
    import json

    aujourd_hui = date.today()
    profil = UserProfile().demarrer_parcours("pregnancy", aujourd_hui)
    reperes = PregnancyJourney(
        dating_method="due_date",
        estimated_due_date=aujourd_hui + timedelta(days=199),
        term_reference_days=280 if datation_disponible else None,
        dating_rule_version="sa-reference-v1" if datation_disponible else None,
    )
    app = app_mon_suivi().run()
    app.session_state["profil"] = profil.renseigner_reperes_actifs(reperes)
    choisir_ecran_de_test(app, "Grossesse en cours")

    assert not app.exception
    _, onglet_timeline = app.tabs
    graphique, = onglet_timeline.get("plotly_chart")
    specification = json.loads(graphique.proto.spec)
    trace, = specification["data"]
    assert trace["base"] == [77, 140, 210]
    assert trace["x"] == [21, 35, 35]
    if datation_disponible:
        assert trace["customdata"][0][2] == "Période en cours"
        assert specification["layout"]["shapes"][0]["x0"] == 81
    else:
        assert all(fiche[2] == "Position indéterminée" for fiche in trace["customdata"])
        assert "shapes" not in specification["layout"]


@pytest.mark.parametrize("sauvegarde_acceptee", [True, False])
def test_reprise_archive_attend_la_sauvegarde(
    simuler_stockage_navigateur, sauvegarde_acceptee
):
    """Vérifie que la reprise attend la confirmation du navigateur et qu’un refus conserve le profil initial."""
    jour = date.today() - timedelta(days=1)
    profil = UserProfile().demarrer_parcours("conception", jour)
    origine = profil.active_journey_id
    profil = profil.renseigner_reperes_actifs(
        ConceptionJourney(last_period_date=jour)
    )
    fiche = Appointment(journey_id=origine, date=jour)
    profil = profil.ajouter_rendez_vous(fiche).terminer_parcours_actif(jour)
    archive, = profil.journeys

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.run()
    app.text_area(key=f"commentaire_reprise_{archive.id}").set_value("Suivi fictif repris")
    app.button(key=f"reprendre_archive_{archive.id}").click().run()

    assert not app.exception
    assert app.session_state["profil"] == profil
    candidat, _ = app.session_state["transition_en_attente"]
    reprise = candidat.journeys[-1]
    app.run()
    assert app.session_state["transition_en_attente"][0] == candidat

    if sauvegarde_acceptee:
        confirmer_ecriture_transition(app, simuler_stockage_navigateur)

        assert app.session_state["profil"] == candidat
        assert candidat.active_journey_id == reprise.id
        assert candidat.journeys[0] == archive
        assert candidat.appointments == (fiche,)
        assert reprise.details is None
        assert reprise.resumed_from_id == archive.id
        assert "La reprise a été enregistrée." in [message.value for message in app.success]
        assert "Suivi fictif repris" in [element.value for element in app.text]
        assert not any(bouton.key == f"reprendre_archive_{archive.id}" for bouton in app.button)
        lien_origine = app.button(key=f"voir_origine_{reprise.id}")
        assert lien_origine.label == "Repris depuis le parcours 1"
        lien_origine.click().run()

        assert not app.exception
        assert "Archive en lecture seule." in [element.value for element in app.caption]
        assert "**Parcours 1 · Projet de conception**" in [element.value for element in app.markdown]
        assert app.session_state["profil"] == candidat
    else:
        simuler_stockage_navigateur["erreur_operation"] = "Écriture refusée pour le test."
        app.run()

        assert not app.exception
        assert app.session_state["profil"] == profil
        assert "transition_en_attente" not in app.session_state
        assert "Écriture refusée pour le test." in [message.value for message in app.error]
        assert app.button(key=f"reprendre_archive_{archive.id}")


def test_copie_fiche_archivee_vers_le_suivi_repris():
    """Vérifie que la copie conserve les données de la fiche archivée dans le suivi repris, sans date."""
    jour = date.today() - timedelta(days=1)
    profil = UserProfile().demarrer_parcours("conception", jour)
    origine = profil.active_journey_id
    source = Appointment(
        journey_id=origine,
        appointment_type="preconception",
        date=jour,
        notes="Note fictive",
        questions=("Question fictive ?",),
        topics=("nutrition",),
    )
    profil = profil.ajouter_rendez_vous(source).terminer_parcours_actif(jour)
    profil = profil.reprendre_parcours(origine, date.today())

    app = app_mon_suivi().run()
    app.session_state["profil"] = profil
    app.run()
    cle = f"copier_fiche_archivee_{source.id}"
    app.button(key=cle).click().run()

    assert not app.exception
    nouveau = app.session_state["profil"]
    originale, copie = nouveau.appointments
    assert originale == source
    assert copie.date is None
    assert copie.id != source.id
    assert copie.journey_id == profil.active_journey_id
    assert copie.copied_from_id == source.id
    assert (copie.appointment_type, copie.notes, copie.questions, copie.topics) == (
        source.appointment_type, source.notes, source.questions, source.topics
    )
    assert nouveau.copier_fiche_archivee(source.id) == nouveau
    assert importer_profil(exporter_profil(nouveau)) == nouveau
    assert not any(bouton.key == cle for bouton in app.button)

    app.switch_page("ecrans/mes_rendez_vous.py").run()
    assert not app.exception
    assert "Fiche 1 : Consultation préconceptionnelle (Date à définir)" in [
        element.label for element in app.expander
    ]
    assert "Fiche copiée depuis le parcours d’origine." in [
        element.value for element in app.caption
    ]


def test_reperes_sur_deux_annees():
    from nurtureai.interface.calendrier import reperes_temporels

    grille = ((None, date(2026, 12, 31), date(2027, 1, 1), date(2027, 1, 2)),)
    passe, present = reperes_temporels(grille, date(2027, 1, 1))
    assert passe["type"] == "line" and passe["x0"] < 1 < passe["x1"]
    assert present["type"] == "rect" and present["x0"] < 2 < present["x1"]
    assert not list(reperes_temporels(grille, date(2026, 12, 30)))
    assert [s["type"] for s in reperes_temporels(grille, date(2027, 1, 3))] == ["line"] * 3


def test_guide_et_acces_console():
    app = AppTest.from_file("../app.py").run(timeout=10)
    assert not app.exception
    assert "Guide utilisateur" in [e.label for e in app.sidebar.expander]
    assert any("console.groq.com/keys" in m.value and "sans chiffrement" in m.value
               for m in app.sidebar.markdown)


def test_retour_aujourdhui_calendrier(monkeypatch):
    import json
    jour = date(2027, 1, 1)
    monkeypatch.setattr("nurtureai.interface.calendrier.date_paris", lambda: jour)
    app = app_mon_suivi().run()
    app.button(key="demarrer_parcours").click().run()
    app.switch_page("ecrans/page_calendrier.py").run()
    profil = app.session_state["profil"]
    app.button(key="calendrier_precedent").click().run()
    assert app.date_input(key="calendrier_mois").value == date(2026, 12, 1)
    app.button(key="calendrier_aujourdhui").click().run()
    assert not app.exception and app.session_state["profil"] == profil
    assert app.date_input(key="calendrier_mois").value == jour
    spec = json.loads(app.get("plotly_chart")[0].proto.spec)
    assert [s["type"] for s in spec["layout"]["shapes"]] == ["rect"]
    assert spec["data"][0]["customdata"][0][4] == "01/01/2027 · Aujourd’hui"


def test_rubriques_guide_et_cle_sans_envoi(monkeypatch):
    from nurtureai.interface.guide import RUBRIQUE_GROQ, rubriques_guide

    monkeypatch.setattr("nurtureai.interface.cle_fournisseur.verifier_cle_groq",
                        lambda *args: pytest.fail("Vérification non demandée"))
    app = AppTest.from_file("../app.py").run()
    choix = app.selectbox(key="guide_rubrique")
    assert choix.options == list(rubriques_guide())
    choix.set_value(RUBRIQUE_GROQ).run()
    assert not app.exception
    texte = rubriques_guide()[RUBRIQUE_GROQ]
    assert sum(m.value == texte for m in app.sidebar.markdown) == 2
    assert "Create API Key" in texte and "révoquer" in texte
    assert not app.checkbox(key="groq_memoriser_cle").value
