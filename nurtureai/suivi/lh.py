"""Observations LH déclarées, indépendantes de la simulation calendaire."""
from dataclasses import dataclass, field, replace
from datetime import date, datetime, time
from uuid import uuid4, UUID
from zoneinfo import ZoneInfo

from nurtureai.suivi.calculs import simuler_fenetre_fertile

PARIS = ZoneInfo("Europe/Paris")
RESULTATS = ("Positif", "Négatif", "Invalide", "Incertain")


def identifiant():
    return str(uuid4())


def verifier_id(valeur):
    if not isinstance(valeur, str) or str(UUID(valeur)) != valeur:
        raise ValueError("Identifiant LH invalide.")


@dataclass(frozen=True)
class CycleLH:
    debut: date
    id: str = field(default_factory=identifiant)

    def __post_init__(self):
        verifier_id(self.id)
        if type(self.debut) is not date or self.debut > datetime.now(PARIS).date():
            raise ValueError("Début de cycle invalide.")


@dataclass(frozen=True)
class ObservationLH:
    jour: date
    resultat: str
    heure: str | None = None
    cycle_id: str | None = None
    id: str = field(default_factory=identifiant)

    def __post_init__(self):
        verifier_id(self.id)
        if self.cycle_id is not None:
            verifier_id(self.cycle_id)
        if type(self.jour) is not date or self.resultat not in RESULTATS:
            raise ValueError("Date ou résultat LH invalide.")
        if self.heure is not None:
            if not isinstance(self.heure, str) or len(self.heure) != 5:
                raise ValueError("Heure attendue au format HH:MM.")
            try:
                valeur = time.fromisoformat(self.heure)
            except ValueError:
                raise ValueError("Heure attendue au format HH:MM.") from None
            if valeur.isoformat(timespec="minutes") != self.heure:
                raise ValueError("Heure attendue au format HH:MM.")
        maintenant = datetime.now(PARIS)
        if self.jour > maintenant.date() or (
            self.jour == maintenant.date() and (self.heure or "") > maintenant.strftime("%H:%M")
        ):
            raise ValueError("Le test ne peut pas être daté dans le futur (heure de Paris).")

    @property
    def libelle(self):
        return f"{self.heure} · {self.resultat}" if self.heure else self.resultat


@dataclass(frozen=True)
class JournalLH:
    cycles: tuple[CycleLH, ...] = ()
    tests: tuple[ObservationLH, ...] = ()

    def __post_init__(self):
        for elements in (self.cycles, self.tests):
            if len({x.id for x in elements}) != len(elements):
                raise ValueError("Identifiant LH en double.")
        if any(a.debut >= b.debut for a, b in zip(self.cycles, self.cycles[1:])):
            raise ValueError("Le nouveau cycle doit commencer après le précédent.")
        if any(t.cycle_id is not None and t.cycle_id != self.cycle_du(t.jour) for t in self.tests):
            raise ValueError("Le test ne correspond pas au cycle indiqué.")

    def cycle_du(self, jour):
        return next((c.id for c in reversed(self.cycles) if c.debut <= jour), None)

    def definir_debut(self, debut, nouveau=False):
        if not self.cycles or nouveau:
            cycles = (*self.cycles, CycleLH(debut))
        else:
            cycles = (*self.cycles[:-1], replace(self.cycles[-1], debut=debut))
        journal = JournalLH(cycles)
        # Une correction de J1 ne doit jamais transférer un test à un autre cycle.
        return replace(journal, tests=tuple(
            t if t.cycle_id == journal.cycle_du(t.jour) else replace(t, cycle_id=None)
            for t in self.tests
        ))

    def retirer(self, uid):
        return replace(self, tests=tuple(t for t in self.tests if t.id != uid))

    def enregistrer(self, test):
        return replace(self, tests=(*self.retirer(test.id).tests, test))

    def par_jour(self, actif=False):
        groupes = {}
        for t in sorted(self.tests, key=lambda x: (x.jour, x.heure or "")):
            if actif and (not self.cycles or t.cycle_id != self.cycles[-1].id):
                continue
            groupes.setdefault(t.jour, []).append(t.libelle)
        return groupes


def position(test, reperes):
    """Situer le test, jamais déplacer une borne ni déduire une ovulation."""
    if test.resultat != "Positif" or reperes.cycle_regularity != "regular":
        return None
    debut = reperes.last_period_date
    if not debut or not 0 <= (test.jour - debut).days < reperes.average_cycle_length:
        return None
    try:
        fenetre = simuler_fenetre_fertile(debut, reperes.average_cycle_length)
    except OverflowError:
        return None
    if fenetre is None:
        return None
    if test.jour < fenetre.debut:
        return "avant"
    return "après" if test.jour > fenetre.ovulation else "pendant"
