import pytest
from datetime import date, timedelta
from nurtureai.suivi.calculs import estimer_prochaines_regles, calculer_jour_cycle, valider_durees_cycle
from nurtureai.suivi.calculs import preparer_reperes_diagramme_cycle, simuler_fenetre_fertile
from nurtureai.suivi.calculs import calculer_age_depuis_dernieres_regles, estimer_semaines_grossesse, calculer_age_depuis_dpa
from nurtureai.suivi.calculs import determiner_trimestre, calculer_progression_grossesse, estimer_dpa

def test_prochaines_regles_changement_annee():
    """Vérifie que l’estimation des prochaines règles traverse correctement le changement d’année."""
    resultat = estimer_prochaines_regles(
        date(2026, 12, 20),
        28,
    )

    assert resultat == date(2027, 1, 17)

def test_premier_jour_cycle():
    """Vérifie que la date des dernières règles correspond à J1."""
    resultat = calculer_jour_cycle(
        date(2026, 9, 12),
        date(2026, 9, 12),
    )

    assert resultat == 1


def test_jour_cycle_apres_plusieurs_jours():
    """Vérifie le décompte des jours écoulés depuis le début du cycle."""
    resultat = calculer_jour_cycle(
        date(2026, 9, 12),
        date(2026, 9, 23),
    )

    assert resultat == 12

def test_jour_cycle_refuse_une_date_future():
    """Rejette un début de cycle postérieur à la date de référence."""
    with pytest.raises(ValueError):
        calculer_jour_cycle(
            date(2026, 9, 24),
            date(2026, 9, 23),
        )

@pytest.mark.parametrize("duree_cycle", [0, -1, -28])
def test_prochaines_regles_refuse_duree_non_positive(duree_cycle):
    """Rejette une estimation fondée sur une durée de cycle nulle ou négative."""
    with pytest.raises(ValueError):
        estimer_prochaines_regles(
            date(2026, 9, 12),
            duree_cycle,
        )

@pytest.mark.parametrize(
    "duree_cycle, duree_regles",
    [(0, 5), (28, 0), (28, -1), (28, 29)],
)
def test_durees_invalides(duree_cycle, duree_regles):
    """Rejette les durées non positives ou les règles plus longues que le cycle."""
    with pytest.raises(ValueError):
        valider_durees_cycle(duree_cycle, duree_regles)


def test_durees_valides():
    """Vérifie que des durées positives cohérentes sont acceptées."""
    valider_durees_cycle(28, 5)


def test_duree_regles_egale_au_cycle():
    """Vérifie que les règles peuvent occuper toute la durée du cycle de référence."""
    valider_durees_cycle(5, 5)

def test_prochaines_regles_annee_bissextile():
    """Vérifie que l’estimation compte le 29 février en année bissextile."""
    resultat = estimer_prochaines_regles(
        date(2028, 2, 1),
        28,
    )

    assert resultat == date(2028, 2, 29)

def test_prochaines_regles_annee_non_bissextile():
    """Vérifie le passage de février à mars quand février compte 28 jours."""
    resultat = estimer_prochaines_regles(
        date(2027, 2, 1),
        28,
    )

    assert resultat == date(2027, 3, 1)

def test_jour_cycle_avec_29_fevrier():
    """Vérifie que le 29 février est compté dans le jour du cycle."""
    resultat = calculer_jour_cycle(
        date(2028, 2, 28),
        date(2028, 3, 1),
    )

    assert resultat == 3

@pytest.mark.parametrize(
    "date_reference, resultat_attendu",
    [
        (date(2026, 7, 20), (0, 0)),
        (date(2026, 7, 26), (0, 6)),
        (date(2026, 7, 27), (1, 0)),
        (date(2026, 9, 23), (9, 2)),
    ],
)
def test_age_depuis_dernieres_regles(date_reference, resultat_attendu):
    """Vérifie le calcul des semaines SA et des jours restants depuis les dernières règles."""
    resultat = calculer_age_depuis_dernieres_regles(
        date(2026, 7, 20),
        date_reference,
    )

    assert resultat == resultat_attendu


def test_age_depuis_dernieres_regles_refuse_date_future():
    """Rejette des dernières règles postérieures à la date de référence du calcul SA."""
    with pytest.raises(ValueError):
        calculer_age_depuis_dernieres_regles(
            date(2026, 9, 24),
            date(2026, 9, 23),
        )

@pytest.mark.parametrize(
    "jours_ecoules, attendu",
    [
        (0, None),
        (13, None),
        (14, (0, 0)),
        (20, (0, 6)),
        (21, (1, 0)),
        (65, (7, 2)),
    ],
)
def test_estimation_semaines_grossesse(jours_ecoules, attendu):
    """Vérifie que les SG restent indéfinies avant J14 puis suivent le décalage conventionnel."""
    dernieres_regles = date(2026, 7, 20)
    date_reference = dernieres_regles + timedelta(
        days=jours_ecoules
    )

    resultat = estimer_semaines_grossesse(
        dernieres_regles,
        date_reference,
    )

    assert resultat == attendu


def test_estimation_sg_refuse_date_future():
    """Rejette une date des dernières règles future pour l’estimation en SG."""
    with pytest.raises(ValueError):
        estimer_semaines_grossesse(
            date(2026, 9, 24),
            date(2026, 9, 23),
        )

@pytest.mark.parametrize(
    "jours_avant_dpa, attendu",
    [
        (287, (0, 0)),
        (286, (0, 1)),
        (222, (9, 2)),
        (0, (41, 0)),
        (-1, (41, 1)),
    ],
)
def test_age_depuis_dpa(jours_avant_dpa, attendu):
    """Vérifie l’âge SA calculé depuis la DPA, du début de référence jusqu’après le terme."""
    dpa = date(2027, 4, 1)
    date_reference = dpa - timedelta(days=jours_avant_dpa)

    resultat = calculer_age_depuis_dpa(
        dpa,
        date_reference,
        terme_reference_jours=287,
    )

    assert resultat == attendu


def test_age_depuis_dpa_respecte_la_convention():
    """Vérifie que les conventions de 40 et 41 SA donnent des résultats distincts pour une même DPA."""
    dpa = date(2027, 4, 1)

    assert calculer_age_depuis_dpa(
        dpa,
        dpa,
        terme_reference_jours=280,
    ) == (40, 0)


def test_age_depuis_dpa_refuse_age_negatif():
    """Rejette une date de référence située avant le début conventionnel déduit de la DPA."""
    dpa = date(2027, 4, 1)

    with pytest.raises(ValueError):
        calculer_age_depuis_dpa(
            dpa,
            dpa - timedelta(days=288),
            terme_reference_jours=287,
        )


@pytest.mark.parametrize("duree", [0, -1, True, 280.0])
def test_age_depuis_dpa_refuse_duree_invalide(duree):
    """Rejette les durées hors convention pour la datation à partir de la DPA."""
    with pytest.raises(ValueError):
        calculer_age_depuis_dpa(
            date(2027, 4, 1),
            date(2027, 4, 1),
            terme_reference_jours=duree,
        )

@pytest.mark.parametrize(
    "jours_sa, attendu",
    [
        (0, 1),
        (97, 1),    # 13 SA + 6 jours
        (98, 2),    # 14 SA
        (195, 2),   # 27 SA + 6 jours
        (196, 3),   # 28 SA
        (287, 3),   # Aucun quatrième trimestre automatique
    ],
)
def test_trimestre_limites(jours_sa, attendu):
    """Vérifie le passage de trimestre aux seuils exacts de 14 et 28 SA et le maintien du troisième au terme."""
    resultat = determiner_trimestre(
        jours_sa,
        debut_deuxieme=14 * 7,
        debut_troisieme=28 * 7,
    )

    assert resultat == attendu


@pytest.mark.parametrize(
    "age, deuxieme, troisieme",
    [
        (-1, 98, 196),
        (True, 98, 196),
        (98.0, 98, 196),
        (0, 0, 196),
        (0, 196, 98),
        (0, 98, 98),
        (0, "98", 196),
    ],
)
def test_trimestre_refuse_entrees_invalides(age, deuxieme, troisieme):
    """Rejette les âges invalides et les seuils de trimestre mal typés ou mal ordonnés."""
    with pytest.raises(ValueError):
        determiner_trimestre(
            age,
            debut_deuxieme=deuxieme,
            debut_troisieme=troisieme,
        )

@pytest.mark.parametrize(
    "jours_sa, terme, attendu",
    [
        (0, 280, 0.0),
        (140, 280, 0.5),
        (280, 280, 1.0),
        (290, 280, 1.0),
        (140, 287, 140 / 287),
    ],
)
def test_progression_grossesse_bornee(jours_sa, terme, attendu):
    """Vérifie la progression selon le terme choisi et son plafonnement à 100 %."""
    resultat = calculer_progression_grossesse(
        jours_sa,
        terme_reference_jours=terme,
    )

    assert resultat == pytest.approx(attendu)


@pytest.mark.parametrize(
    "jours_sa, terme",
    [
        (-1, 280),
        (10, 0),
        (10, -280),
        (True, 280),
        (10, True),
        (10.5, 280),
        (10, "280"),
    ],
)
def test_progression_grossesse_refuse_entrees_invalides(jours_sa, terme):
    """Rejette les valeurs d’âge ou de terme incompatibles avec le calcul de progression."""
    with pytest.raises(ValueError):
        calculer_progression_grossesse(
            jours_sa,
            terme_reference_jours=terme,
        )

@pytest.mark.parametrize(
    "dernieres_regles, terme, attendu",
    [
        (date(2026, 1, 1), 280, date(2026, 10, 8)),
        (date(2026, 1, 1), 287, date(2026, 10, 15)),
        (date(2027, 12, 1), 280, date(2028, 9, 6)),
    ],
)
def test_estimation_dpa(dernieres_regles, terme, attendu):
    """Vérifie que la DPA estimée dépend de la date des dernières règles et du terme retenu."""
    resultat = estimer_dpa(
        dernieres_regles,
        terme_reference_jours=terme,
    )

    assert resultat == attendu


@pytest.mark.parametrize("terme", [0, -1, True, 280.0, "280"])
def test_estimation_dpa_refuse_duree_invalide(terme):
    """Rejette une durée non prise en charge lors de l’estimation de la DPA."""
    with pytest.raises(ValueError):
        estimer_dpa(
            date(2026, 1, 1),
            terme_reference_jours=terme,
        )


@pytest.mark.parametrize("terme", [280, 287])
def test_dpa_estimee_et_age_sa_coherents(terme):
    """Vérifie l’accord entre la DPA estimée et le calcul inverse de l’âge SA pour une même convention."""
    dernieres_regles = date(2026, 1, 1)

    dpa = estimer_dpa(
        dernieres_regles,
        terme_reference_jours=terme,
    )

    age_sa = calculer_age_depuis_dpa(
        dpa,
        date(2026, 3, 7),
        terme_reference_jours=terme,
    )

    assert age_sa == (9, 2)



@pytest.mark.parametrize(
    "jour, jour_dans_cycle",
    [(1, 1), (10, 10), (28, 28), (29, None), (30, None)],
)
def test_reperes_diagramme_cycle_sans_reboucler(jour, jour_dans_cycle):
    """Vérifie les repères du diagramme et l’absence de retour à J1 après le cycle de référence."""
    reperes = preparer_reperes_diagramme_cycle(
        date(2026, 11, 1),
        date(2026, 11, jour),
        duree_cycle=28,
        duree_regles=5,
    )

    assert reperes is not None
    assert reperes.debut_regles_declare == date(2026, 11, 1)
    assert list(reperes.jours_regles_estimes) == [2, 3, 4, 5]
    assert reperes.duree_cycle == 28
    assert reperes.jour_cycle == jour
    assert reperes.jour_dans_cycle_de_reference == jour_dans_cycle
    assert reperes.prochaines_regles_estimees == date(2026, 11, 29)


@pytest.mark.parametrize("dernieres_regles", [None, date(2026, 11, 11)])
def test_reperes_diagramme_cycle_sans_date_de_depart_utilisable(dernieres_regles):
    """Vérifie qu’un début de règles absent ou futur ne produit aucun diagramme."""
    assert preparer_reperes_diagramme_cycle(
        dernieres_regles,
        date(2026, 11, 10),
        duree_cycle=28,
        duree_regles=5,
    ) is None


def test_reperes_diagramme_cycle_en_bordure_des_dates():
    """Vérifie que J1 reste disponible si la date estimée des prochaines règles dépasse la plage de dates."""
    reperes = preparer_reperes_diagramme_cycle(
        date.max, date.max, duree_cycle=1, duree_regles=1
    )

    assert reperes is not None
    assert not reperes.jours_regles_estimes
    assert reperes.jour_dans_cycle_de_reference == 1
    assert reperes.prochaines_regles_estimees is None


@pytest.mark.parametrize("duree, jours", [(19, None), (20, (1, 6)), (28, (9, 14))])
def test_simuler_fenetre_fertile(duree, jours):
    """Vérifie les six jours simulés et l’absence de fenêtre quand elle commencerait avant J1."""
    debut = date(2026, 11, 1)
    fenetre = simuler_fenetre_fertile(debut, duree)

    if jours is None:
        assert fenetre is None
        return

    assert fenetre is not None
    premier, dernier = jours
    assert (fenetre.premier_jour, fenetre.jour_ovulation) == jours
    assert fenetre.debut == date(2026, 11, premier)
    assert fenetre.ovulation == date(2026, 11, dernier)
