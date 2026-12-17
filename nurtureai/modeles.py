from nurtureai.suivi.lh import JournalLH
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timezone
from typing import Literal
from uuid import uuid4, UUID

from nurtureai.suivi.calculs import valider_durees_cycle

@dataclass(frozen=True)
class ConceptionJourney:
    last_period_date: date | None = None
    average_cycle_length: int = 28
    period_length: int = 5
    cycle_regularity: Literal["regular", "irregular", "unknown"] = "unknown"

    def __post_init__(self):
        """Valide les durées du cycle et la régularité déclarée."""
        valider_durees_cycle(
            self.average_cycle_length,
            self.period_length,
        )

        if self.cycle_regularity not in (
            "regular",
            "irregular",
            "unknown",
        ):
            raise ValueError("Régularité du cycle inconnue.")

@dataclass(frozen=True)
class PregnancyJourney:
    dating_method: Literal["last_period", "due_date"]
    last_period_date: date | None = None
    estimated_due_date: date | None = None
    term_reference_days: int | None = None
    dating_rule_version: str | None = None

    def __post_init__(self):
        """Vérifie la référence requise par la méthode de datation et la convention de terme éventuelle."""
        if self.dating_method not in ("last_period", "due_date"):
            raise ValueError("Méthode de datation inconnue.")

        if (
            self.dating_method == "last_period"
            and self.last_period_date is None
        ):
            raise ValueError(
                "La date des dernières règles est requise."
            )

        if (
            self.dating_method == "due_date"
            and self.estimated_due_date is None
        ):
            raise ValueError(
                "La date prévue d’accouchement est requise."
            )

        if self.term_reference_days is None:
            if self.dating_rule_version is not None:
                raise ValueError("Une version de règle nécessite une durée de référence.")
        else:
            if (
                type(self.term_reference_days) is not int
                or self.term_reference_days not in (280, 287)
            ):
                raise ValueError("La durée de référence doit être 280 ou 287 jours.")

            if self.dating_rule_version != "sa-reference-v1":
                raise ValueError(
                    "Version de convention de datation non prise en charge."
                )

@dataclass(frozen=True)
class Journey:
    type: Literal["conception", "pregnancy"]
    start_date: date
    id: str = field(default_factory=lambda: str(uuid4()))
    status: Literal["active", "completed"] = "active"
    end_date: date | None = None
    details: ConceptionJourney | PregnancyJourney | None = None
    resumed_from_id: str | None = None
    resume_note: str | None = None
    journal_lh: JournalLH = field(default_factory=JournalLH)

    def __post_init__(self):
        """Valide la cohérence du statut, des dates, des repères et des champs de reprise."""
        if self.journal_lh != JournalLH():
            if self.type != "conception":
                raise ValueError("Le journal LH est réservé à la conception.")
            debut = self.details.last_period_date if isinstance(self.details, ConceptionJourney) else None
            cycles = self.journal_lh.cycles
            if (cycles[-1].debut if cycles else None) != debut:
                raise ValueError("Les repères et le cycle LH ne correspondent pas.")

        if self.resumed_from_id is not None and (
            not isinstance(self.resumed_from_id, str)
            or not self.resumed_from_id.strip()
            or self.resumed_from_id == self.id
        ):
            raise ValueError("Le parcours d’origine est invalide.")

        if self.resume_note is not None and (
            self.resumed_from_id is None
            or not isinstance(self.resume_note, str)
            or not self.resume_note.strip()
            or len(self.resume_note) > 500
        ):
            raise ValueError("Le commentaire de reprise doit contenir de 1 à 500 caractères.")

        if self.type not in ("conception", "pregnancy"):
            raise ValueError("Type de parcours inconnu.")

        if self.status not in ("active", "completed"):
            raise ValueError("Statut de parcours inconnu.")

        if self.status == "active" and self.end_date is not None:
            raise ValueError(
                "Un parcours actif ne peut pas avoir de date de fin."
            )

        if self.status == "completed" and self.end_date is None:
            raise ValueError(
                "Un parcours terminé doit avoir une date de fin."
            )

        if self.end_date is not None and self.end_date < self.start_date:
            raise ValueError(
                "La date de fin ne peut pas précéder la date de début."
            )

        if self.details is not None:
            if self.type == "conception":
                if not isinstance(self.details, ConceptionJourney):
                    raise ValueError(
                        "Un parcours conception nécessite des repères conception."
                    )
            else:
                if not isinstance(self.details, PregnancyJourney):
                    raise ValueError(
                        "Un parcours grossesse nécessite des repères grossesse."
                    )

    def terminer(self, end_date: date) -> "Journey":
        """Renvoie une copie clôturée du parcours actif à la date indiquée."""
        if self.status != "active":
            raise ValueError("Ce parcours est déjà terminé.")

        return replace(
            self,
            status="completed",
            end_date=end_date,
        )

    def renseigner_reperes(self, details: ConceptionJourney | PregnancyJourney, *, nouveau_cycle=False) -> "Journey":
        """Renvoie une copie du parcours actif avec les repères fournis."""
        if self.status != "active":
            raise ValueError(
                "Les repères d’un parcours terminé ne sont pas modifiables."
            )

        if details is None:
            raise ValueError("Les repères sont requis.")

        journal = self.journal_lh
        if isinstance(details, ConceptionJourney) and journal != JournalLH():
            if details.last_period_date is None:
                raise ValueError("Conservez le début du cycle pour le journal LH.")
            journal = journal.definir_debut(details.last_period_date, nouveau_cycle)
        return replace(self, details=details, journal_lh=journal)

@dataclass(frozen=True)
class UserProfile:
    id: str = field(default_factory=lambda: str(uuid4()))
    journeys: tuple[Journey, ...] = ()
    active_journey_id: str | None = None
    appointments: "tuple[Appointment, ...]" = ()

    def __post_init__(self):
        """Vérifie l’unicité du parcours actif et l’intégrité des liens entre parcours et fiches."""
        identifiants = [parcours.id for parcours in self.journeys]

        if len(identifiants) != len(set(identifiants)):
            raise ValueError("Les identifiants des parcours doivent être uniques.")

        self._verifier_reprises()

        actifs = [parcours for parcours in self.journeys if parcours.status == "active"]

        if len(actifs) > 1:
            raise ValueError("Un seul parcours peut être actif.")

        if not actifs:
            if self.active_journey_id is not None:
                raise ValueError(
                    "Aucun parcours actif ne correspond à l'identifiant indiqué."
                )
        elif self.active_journey_id != actifs[0].id:
            raise ValueError(
                "L'identifiant actif doit désigner le parcours actif."
            )
        
        if not isinstance(self.appointments, tuple) or any(
            not isinstance(fiche, Appointment)
            for fiche in self.appointments
        ):
            raise ValueError(
                "Les rendez-vous doivent être un tuple de fiches."
            )

        ids_rendez_vous = [fiche.id for fiche in self.appointments]

        if len(ids_rendez_vous) != len(set(ids_rendez_vous)):
            raise ValueError(
                "Les identifiants des rendez-vous doivent être uniques."
            )

        if any(
            fiche.journey_id not in identifiants
            for fiche in self.appointments
        ):
            raise ValueError(
                "Chaque rendez-vous doit référencer un parcours existant."
            )

        self._verifier_copies_rendez_vous()

    def _verifier_copies_rendez_vous(self) -> None:
        """Vérifie que chaque copie désigne une fiche du parcours d’origine et reste unique dans le suivi repris."""
        parcours_par_id = {parcours.id: parcours for parcours in self.journeys}
        fiches_par_id = {fiche.id: fiche for fiche in self.appointments}
        copies = set()
        for fiche in self.appointments:
            if fiche.copied_from_id is None:
                continue
            source = fiches_par_id.get(fiche.copied_from_id)
            origine = parcours_par_id[fiche.journey_id].resumed_from_id
            cle = (fiche.journey_id, fiche.copied_from_id)
            if source is None or source.journey_id != origine or cle in copies:
                raise ValueError("La copie doit désigner une fiche unique du parcours d’origine.")
            copies.add(cle)

    def _verifier_reprises(self) -> None:
        """Contrôle que chaque reprise suit une archive du même type et que la filiation ne forme aucune boucle."""
        parcours_par_id = {parcours.id: parcours for parcours in self.journeys}
        reprises = {
            parcours.id: parcours.resumed_from_id
            for parcours in self.journeys
            if parcours.resumed_from_id is not None
        }
        for identifiant, origine in reprises.items():
            source = parcours_par_id.get(origine)
            parcours = parcours_par_id[identifiant]
            if (
                source is None
                or source.status != "completed"
                or source.type != parcours.type
                or source.end_date is None
                or source.end_date > parcours.start_date
            ):
                raise ValueError("La reprise doit référencer un parcours terminé du même type.")

        # Les chaînes déjà vérifiées peuvent être partagées par plusieurs branches.
        verifies = set()
        for identifiant in reprises:
            chemin = set()
            while identifiant in reprises and identifiant not in verifies:
                if identifiant in chemin:
                    raise ValueError("Les liens de reprise forment une boucle.")
                chemin.add(identifiant)
                identifiant = reprises[identifiant]
            verifies.update(chemin)

    def _verifier_parcours_modifiable(self, journey_id: str) -> None:
        """Lève une erreur si le parcours est introuvable ou si son archive est en lecture seule."""
        parcours = next(
            (
                journey for journey in self.journeys
                if journey.id == journey_id
            ),
            None,
        )

        if parcours is None:
            raise ValueError("Parcours introuvable.")

        if parcours.status != "active":
            raise ValueError("Les fiches d’un parcours archivé sont en lecture seule.")

    def ajouter_rendez_vous(self, fiche: "Appointment") -> "UserProfile":
        """Renvoie un profil auquel est ajoutée la fiche d’un parcours modifiable."""
        if not isinstance(fiche, Appointment):
            raise ValueError("Une fiche de rendez-vous est requise.")

        self._verifier_parcours_modifiable(fiche.journey_id)

        return replace(
            self,
            appointments=self.appointments + (fiche,),
        )

    def copier_fiche_archivee(self, origine_id: str) -> "UserProfile":
        """Copie sans date une fiche de l’archive à l’origine du suivi actif.

        Si cette fiche a déjà été copiée dans le suivi actif, renvoie le profil courant.
        """
        actif = next(
            (parcours for parcours in self.journeys if parcours.id == self.active_journey_id),
            None,
        )
        source = next((fiche for fiche in self.appointments if fiche.id == origine_id), None)
        if actif is None or source is None or source.journey_id != actif.resumed_from_id:
            raise ValueError("Choisissez une fiche du parcours d’origine du suivi actif.")

        # Un deuxième clic sur la même fiche laisse le profil tel quel.
        if any(
            fiche.journey_id == actif.id and fiche.copied_from_id == source.id
            for fiche in self.appointments
        ):
            return self

        # La copie apparaît au calendrier du nouveau suivi après la saisie d’une date.
        return self.ajouter_rendez_vous(Appointment(
            journey_id=actif.id,
            appointment_type=source.appointment_type,
            notes=source.notes,
            questions=source.questions,
            topics=source.topics,
            copied_from_id=source.id,
        ))

    def supprimer_rendez_vous(self, identifiant: str) -> "UserProfile":
        """Renvoie un profil privé de la fiche identifiée, si son parcours est modifiable."""
        fiche_cible = next(
            (
                fiche for fiche in self.appointments
                if fiche.id == identifiant
            ),
            None,
        )

        if fiche_cible is None:
            raise ValueError("Rendez-vous introuvable.")

        self._verifier_parcours_modifiable(fiche_cible.journey_id)

        return replace(
            self,
            appointments=tuple(
                fiche for fiche in self.appointments
                if fiche.id != identifiant
            ),
        )

    def modifier_rendez_vous(
        self,
        identifiant: str,
        *,
        appointment_type: str,
        date: "date | None",
        notes: str,
        questions: tuple[str, ...],
        topics: tuple[str, ...],
        modifie_le: datetime,
    ) -> "UserProfile":
        """Renvoie un profil avec la fiche mise à jour en conservant son identité et sa provenance.

        L’horodatage fourni doit inclure un fuseau et respecter la chronologie de la fiche.
        """
        ancienne = next(
            (
                fiche for fiche in self.appointments
                if fiche.id == identifiant
            ),
            None,
        )

        if ancienne is None:
            raise ValueError("Rendez-vous introuvable.")

        self._verifier_parcours_modifiable(ancienne.journey_id)

        if (
            not isinstance(modifie_le, datetime)
            or modifie_le.utcoffset() is None
        ):
            raise ValueError("La modification doit préciser un horodatage avec fuseau.")

        if modifie_le < ancienne.updated_at: # type: ignore
            raise ValueError(
                "La modification ne peut pas précéder la précédente."
            )

        nouvelle = replace(
            ancienne,
            appointment_type=appointment_type,
            date=date,
            notes=notes,
            questions=questions,
            topics=topics,
            updated_at=modifie_le,
        )

        return replace(
            self,
            appointments=tuple(
                nouvelle if fiche.id == identifiant else fiche
                for fiche in self.appointments
            ),
        )

    def demarrer_parcours(self, type_parcours: Literal["conception", "pregnancy"], start_date: date,) -> "UserProfile":
        """Crée un parcours sans repères si le profil ne comporte aucun parcours actif."""
        if self.active_journey_id is not None:
            raise ValueError("Un parcours est déjà actif.")

        parcours = Journey(
            type=type_parcours,
            start_date=start_date,
        )

        return replace(
            self,
            journeys=self.journeys + (parcours,),
            active_journey_id=parcours.id,
        )

    def reprendre_parcours(
        self, origine_id: str, start_date: date, *, commentaire: str | None = None
    ) -> "UserProfile":
        """Crée un suivi actif du même type à partir d’une archive terminée.

        Le nouveau parcours référence l’archive et accepte un commentaire facultatif.
        """
        if self.active_journey_id is not None:
            raise ValueError("Terminez le parcours actif avant de reprendre une archive.")

        origine = next((parcours for parcours in self.journeys if parcours.id == origine_id), None)
        if origine is None or origine.status != "completed":
            raise ValueError("Choisissez un parcours terminé à reprendre.")

        if commentaire is not None:
            if not isinstance(commentaire, str):
                raise ValueError("Le commentaire de reprise doit être du texte.")
            commentaire = commentaire.strip() or None

        # Le nouveau suivi hérite du type et conserve un lien vers l’archive.
        # Ses repères seront saisis dans le nouveau parcours.
        parcours = Journey(
            type=origine.type,
            start_date=start_date,
            resumed_from_id=origine.id,
            resume_note=commentaire,
        )
        return replace(
            self,
            journeys=self.journeys + (parcours,),
            active_journey_id=parcours.id,
        )

    def terminer_parcours_actif(self, end_date: date) -> "UserProfile":
        """Renvoie un profil dont le parcours actif est clôturé et figure dans l’historique."""
        if self.active_journey_id is None:
            raise ValueError("Aucun parcours actif à terminer.")

        parcours_mis_a_jour = tuple(
            parcours.terminer(end_date)
            if parcours.id == self.active_journey_id
            else parcours
            for parcours in self.journeys
        )

        return replace(
            self,
            journeys=parcours_mis_a_jour,
            active_journey_id=None,
        )

    def changer_parcours(self, nouveau_type: Literal["conception", "pregnancy"], date_transition: date,) -> "UserProfile":
        """Clôt le suivi en cours et en ouvre un autre à la même date."""
        profil_sans_parcours_actif = self.terminer_parcours_actif(date_transition)

        return profil_sans_parcours_actif.demarrer_parcours(
            nouveau_type,
            date_transition,
        )

    def renseigner_reperes_actifs(self, details: ConceptionJourney | PregnancyJourney, *, nouveau_cycle=False) -> "UserProfile":
        """Renvoie un profil avec les repères mis à jour sur son seul parcours actif."""
        if self.active_journey_id is None:
            raise ValueError("Aucun parcours actif à renseigner.")

        parcours_mis_a_jour = tuple(
            parcours.renseigner_reperes(details, nouveau_cycle=nouveau_cycle)
            if parcours.id == self.active_journey_id
            else parcours
            for parcours in self.journeys
        )

        return replace(
            self,
            journeys=parcours_mis_a_jour,
        )

THEMES_RENDEZ_VOUS = (
    "nutrition",
    "physical_activity",
    "symptoms",
    "medications",
    "tests",
    "work",
    "travel",
    "childbirth",
    "other",
)

@dataclass(frozen=True)
class Appointment:
    journey_id: str
    appointment_type: Literal[
        "preconception",
        "follow_up",
        "ultrasound",
        "birth_preparation",
        "other",
    ] = "other"
    date: "date | None" = None
    id: str = field(default_factory=lambda: str(uuid4()))
    notes: str = ""
    questions: tuple[str, ...] = ()
    topics: tuple[str, ...] = ()
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime | None = None
    copied_from_id: str | None = None

    def __post_init__(self):
        """Valide le contenu et les identifiants de la fiche.

        À la création, la date de modification prend par défaut la valeur de l’horodatage de création.
        """
        if self.appointment_type not in (
            "preconception",
            "follow_up",
            "ultrasound",
            "birth_preparation",
            "other",
        ):
            raise ValueError("Type de rendez-vous inconnu.")

        if self.date is not None and type(self.date) is not date:
            raise ValueError("La date du rendez-vous doit être une date ou None.")

        identifiants = (self.id, self.journey_id)
        if self.copied_from_id is not None:
            identifiants += (self.copied_from_id,)
        for identifiant in identifiants:
            if not isinstance(identifiant, str):
                raise ValueError("Les identifiants doivent être des UUID textuels.")

            try:
                valide = str(UUID(identifiant)) == identifiant
            except ValueError:
                valide = False

            if not valide:
                raise ValueError("Les identifiants doivent être des UUID canoniques.")

        if not isinstance(self.notes, str) or len(self.notes) > 5000:
            raise ValueError(
                "Les notes doivent être un texte de 5 000 caractères maximum."
            )

        if not isinstance(self.questions, tuple) or len(self.questions) > 30:
            raise ValueError(
                "Les questions doivent être un tuple de 30 éléments maximum."
            )

        for question in self.questions:
            if (
                not isinstance(question, str)
                or not question.strip()
                or len(question) > 500
            ):
                raise ValueError(
                    "Chaque question doit être un texte non vide de 500 caractères maximum."
                )

        if not isinstance(self.topics, tuple):
            raise ValueError("Les thèmes doivent être un tuple.")

        if any(
            not isinstance(theme, str) or theme not in THEMES_RENDEZ_VOUS
            for theme in self.topics
        ):
            raise ValueError("Thème de rendez-vous inconnu.")

        if len(set(self.topics)) != len(self.topics):
            raise ValueError("Un thème ne peut être sélectionné qu’une seule fois.")

        if self.updated_at is None:
            object.__setattr__(self, "updated_at", self.created_at)

        for instant in (self.created_at, self.updated_at):
            if not isinstance(instant, datetime) or instant.utcoffset() is None:
                raise ValueError(
                    "Les horodatages doivent inclure un fuseau horaire."
                )

        if self.updated_at < self.created_at: # type: ignore
            raise ValueError(
                "La modification ne peut pas précéder la création."
            )

        