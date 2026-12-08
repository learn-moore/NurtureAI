from dataclasses import dataclass
from datetime import date, timedelta

def estimer_prochaines_regles(
        dernieres_regles: date, duree_cycle: int,
) -> date:
    """Estime le prochain début des règles en ajoutant une durée de cycle positive."""
    if duree_cycle <= 0:
        raise ValueError(
            "La durée du cycle doit être strictement positive."
        )
    return dernieres_regles + timedelta(days=duree_cycle)

def calculer_jour_cycle(
        dernieres_regles: date,
        date_reference: date,
) -> int:
    """Compte les jours écoulés depuis le début déclaré, qui correspond à J1."""
    if dernieres_regles > date_reference:
        raise ValueError(
            "La date des dernières règles ne peut pas être postérieur à la date de référence."
        )
    return (date_reference - dernieres_regles).days + 1

def valider_durees_cycle(
    duree_cycle: int,
    duree_regles: int,
) -> None:
    """Exige des durées positives et des règles d’une durée au plus égale au cycle."""
    if duree_cycle <= 0:
        raise ValueError("La durée du cycle doit être strictement positive.")

    if duree_regles <= 0:
        raise ValueError("La durée des règles doit être strictement positive.")

    if duree_regles > duree_cycle:
        raise ValueError(
            "La durée des règles ne peut pas dépasser la durée du cycle."
        )

@dataclass(frozen=True)
class FenetreFertileSimulee:
    jour_ovulation: int
    debut: date
    ovulation: date

    @property
    def premier_jour(self) -> int:
        """Renvoie le jour d’ouverture de la fenêtre simulée, cinq jours avant l’ovulation."""
        return self.jour_ovulation - 5


def simuler_fenetre_fertile(
    debut_cycle: date, duree_cycle: int
) -> FenetreFertileSimulee | None:
    """Simule l’ovulation au jour égal à la durée du cycle moins 14.

    La fenêtre couvre les cinq jours précédents et le jour simulé.
    Renvoie None si la fenêtre commencerait avant J1.
    """
    # La fenêtre simulée doit tenir entièrement dans le cycle, à partir de J1.
    jour_ovulation = duree_cycle - 14
    if jour_ovulation < 6:
        return None

    ovulation = debut_cycle + timedelta(days=jour_ovulation - 1)
    return FenetreFertileSimulee(
        jour_ovulation=jour_ovulation,
        debut=ovulation - timedelta(days=5),
        ovulation=ovulation,
    )


@dataclass(frozen=True)
class ReperesDiagrammeCycle:
    debut_regles_declare: date
    jours_regles_estimes: range
    duree_cycle: int
    jour_cycle: int
    prochaines_regles_estimees: date | None

    @property
    def jour_dans_cycle_de_reference(self) -> int | None:
        """Renvoie le jour courant s’il est encore dans le cycle de référence."""
        if self.jour_cycle <= self.duree_cycle:
            return self.jour_cycle
        return None


def preparer_reperes_diagramme_cycle(
    dernieres_regles: date | None,
    date_reference: date,
    *,
    duree_cycle: int,
    duree_regles: int,
) -> ReperesDiagrammeCycle | None:
    """Prépare les repères personnels à dessiner à partir d’un début de règles déclaré.

    Renvoie None si la date manque ou est future. Si l’estimation des prochaines
    règles dépasse la plage de dates, conserve les autres repères.
    """
    if dernieres_regles is None or dernieres_regles > date_reference:
        return None

    valider_durees_cycle(duree_cycle, duree_regles)
    try:
        prochaines_regles = estimer_prochaines_regles(dernieres_regles, duree_cycle)
    except OverflowError:
        prochaines_regles = None

    return ReperesDiagrammeCycle(
        debut_regles_declare=dernieres_regles,
        # J1 est déclaré. Seuls les jours suivants sont estimés.
        jours_regles_estimes=range(2, duree_regles + 1),
        duree_cycle=duree_cycle,
        jour_cycle=calculer_jour_cycle(dernieres_regles, date_reference),
        prochaines_regles_estimees=prochaines_regles,
    )


def calculer_age_depuis_dernieres_regles(
    dernieres_regles: date,
    date_reference: date,
) -> tuple[int, int]:
    """Renvoie les semaines et jours SA écoulés depuis les dernières règles."""
    if dernieres_regles > date_reference:
        raise ValueError(
            "La date des dernières règles ne peut pas être postérieure à la date de référence."
        )

    jours_ecoules = (date_reference - dernieres_regles).days

    return divmod(jours_ecoules, 7)

def estimer_semaines_grossesse(dernieres_regles: date, date_reference: date,) -> tuple[int, int] | None:
    """Estime les SG conventionnelles depuis les dernières règles."""
    semaines_sa, jours_sa = calculer_age_depuis_dernieres_regles(
        dernieres_regles,
        date_reference,
    )

    return convertir_sa_en_sg(semaines_sa, jours_sa)

def calculer_age_depuis_dpa(
    dpa: date,
    date_reference: date,
    *,
    terme_reference_jours: int,
) -> tuple[int, int]:
    """Calcule les SA selon une durée de référence explicite."""
    if (
        type(terme_reference_jours) is not int
        or terme_reference_jours <= 0
    ):
        raise ValueError("La durée de référence doit être un entier strictement positif.")

    jours_sa = terme_reference_jours + (date_reference - dpa).days

    if jours_sa < 0:
        raise ValueError("La DPA est trop éloignée pour la convention de calcul choisie.")

    return divmod(jours_sa, 7)

def convertir_sa_en_sg(semaines_sa: int,jours_sa: int,) -> tuple[int, int] | None:
    """Convertit les SA en SG conventionnelles, avec 14 jours d’écart."""
    if (
        type(semaines_sa) is not int
        or type(jours_sa) is not int
        or semaines_sa < 0
        or not 0 <= jours_sa <= 6
    ):
        raise ValueError("L’âge en SA doit avoir des semaines positives ou nulles et de 0 à 6 jours.")

    jours_sg = semaines_sa * 7 + jours_sa - 14

    if jours_sg < 0:
        return None

    return divmod(jours_sg, 7)

def determiner_trimestre(
    jours_sa: int,
    *,
    debut_deuxieme: int,
    debut_troisieme: int,
) -> int:
    """Classe un âge en jours SA selon deux seuils explicites."""
    valeurs = (jours_sa, debut_deuxieme, debut_troisieme)

    if any(type(valeur) is not int for valeur in valeurs):
        raise ValueError("Les durées doivent être des entiers.")

    if jours_sa < 0:
        raise ValueError("L’âge en jours SA ne peut pas être négatif.")

    if not 0 < debut_deuxieme < debut_troisieme:
        raise ValueError("Les seuils doivent être positifs et croissants.")

    if jours_sa < debut_deuxieme:
        return 1

    if jours_sa < debut_troisieme:
        return 2

    return 3

def calculer_progression_grossesse(
    jours_sa: int,
    *,
    terme_reference_jours: int,
) -> float:
    """Renvoie une proportion chronologique comprise entre 0 et 1."""
    if type(jours_sa) is not int or type(terme_reference_jours) is not int:
        raise ValueError("Les durées doivent être des entiers.")

    if jours_sa < 0:
        raise ValueError("L’âge en jours SA ne peut pas être négatif.")

    if terme_reference_jours <= 0:
        raise ValueError("La durée de référence doit être strictement positive.")

    return min(jours_sa / terme_reference_jours, 1.0)

def estimer_dpa(
    dernieres_regles: date,
    *,
    terme_reference_jours: int,
) -> date:
    """Estime une DPA selon la durée de référence explicitement fournie."""
    if type(terme_reference_jours) is not int or terme_reference_jours <= 0:
        raise ValueError("La durée de référence doit être un entier strictement positif.")

    return dernieres_regles + timedelta(days=terme_reference_jours)

