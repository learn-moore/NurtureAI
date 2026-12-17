from nurtureai.suivi.lh import CycleLH, JournalLH, ObservationLH
import json
from dataclasses import asdict
from datetime import date, datetime, timezone
from uuid import UUID

from nurtureai.modeles import UserProfile, ConceptionJourney, PregnancyJourney, Journey, Appointment

def convertir_date(valeur):
    """Convertit une date en texte ISO pour le JSON et refuse les autres types non sérialisables."""
    if isinstance(valeur, date):
        return valeur.isoformat()

    raise TypeError(f"Type non pris en charge pour l'export : {type(valeur).__name__}")

def exporter_profil(profil: UserProfile) -> str:
    """Sérialise le profil en JSON au schéma 5 si un journal LH existe, sinon 4."""
    donnees = {
        "schema_version": 4,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "profil": asdict(profil),
    }

    if any(j.journal_lh != JournalLH() for j in profil.journeys):
        donnees["schema_version"] = 5
    else:
        for parcours in donnees["profil"]["journeys"]:
            del parcours["journal_lh"]

    for fiche in donnees["profil"]["appointments"]:
        if fiche["copied_from_id"] is None:
            del fiche["copied_from_id"]

    return json.dumps(
        donnees,
        default=convertir_date,
        ensure_ascii=False,
        indent=2,
    )

def importer_profil(texte: str) -> UserProfile:
    """Reconstruit et valide un profil issu d’un export pris en charge.

    Les versions antérieures à l’ajout des rendez-vous produisent une collection de fiches vide.
    """
    export = lire_export(texte)
    donnees = export["profil"]

    champs_attendus = {"id", "journeys", "active_journey_id"}

    if export["schema_version"] >= 3:
        champs_attendus.add("appointments")

    if set(donnees) != champs_attendus:
        raise ValueError(
            "Les champs du profil sont incomplets ou inconnus."
        )

    if not isinstance(donnees["journeys"], list):
        raise ValueError("Les parcours doivent être une liste.")

    fiches = donnees.get("appointments", [])

    if not isinstance(fiches, list):
        raise ValueError("Les rendez-vous doivent être une liste.")

    identifiant_actif = donnees["active_journey_id"]

    if identifiant_actif is not None:
        identifiant_actif = lire_identifiant(
            identifiant_actif,
            "active_journey_id",
        )

    # Le modèle vérifie les liens entre les objets après validation de leurs champs.
    return UserProfile(
        id=lire_identifiant(donnees["id"], "id"),
        journeys=tuple(
            lire_parcours(element, version=export["schema_version"])
            for element in donnees["journeys"]
        ),
        active_journey_id=identifiant_actif,
        appointments=tuple(
            lire_rendez_vous(element, version=export["schema_version"])
            for element in fiches
        ),
    )

def lire_export(texte: str) -> dict:
    """Décode le JSON et valide son enveloppe, sa version et son horodatage éventuel."""
    try:
        donnees = json.loads(texte)
    except json.JSONDecodeError as erreur:
        raise ValueError("Le fichier ne contient pas un JSON valide.") from erreur

    if not isinstance(donnees, dict):
        raise ValueError("L’export doit contenir un objet JSON.")

    version = donnees.get("schema_version")

    if type(version) is not int or version not in (1, 2, 3, 4, 5):
        raise ValueError("Version d’export non prise en charge.")

    if not isinstance(donnees.get("profil"), dict):
        raise ValueError("Le profil est absent ou invalide.")

    if "exported_at" in donnees:
        horodatage = donnees["exported_at"]

        if not isinstance(horodatage, str):
            raise ValueError("La date d’export doit être du texte.")

        try:
            date_export = datetime.fromisoformat(horodatage)
        except ValueError as erreur:
            raise ValueError("La date d’export est invalide.") from erreur

        if date_export.tzinfo is None:
            raise ValueError("La date d’export doit préciser son fuseau horaire.")

    return donnees

def lire_date(valeur: object, nom_champ: str, obligatoire: bool = True,) -> date | None:
    """Lit une date au format strict AAAA-MM-JJ et accepte une valeur nulle si elle est facultative."""
    if valeur is None:
        if obligatoire:
            raise ValueError(f"Le champ {nom_champ} est obligatoire.")
        return None

    if not isinstance(valeur, str):
        raise ValueError(
            f"Le champ {nom_champ} doit être une date au format YYYY-MM-DD."
        )

    try:
        resultat = date.fromisoformat(valeur)
    except ValueError as erreur:
        raise ValueError(
            f"Le champ {nom_champ} contient une date invalide."
        ) from erreur

    if resultat.isoformat() != valeur:
        raise ValueError(
            f"Le champ {nom_champ} doit respecter le format YYYY-MM-DD."
        )

    return resultat

def lire_reperes_conception(donnees: object) -> ConceptionJourney:
    """Reconstruit les repères conception après validation des champs et de leurs types."""
    if not isinstance(donnees, dict):
        raise ValueError("Les repères conception doivent être un objet JSON.")

    champs_attendus = {
        "last_period_date",
        "average_cycle_length",
        "period_length",
        "cycle_regularity",
    }

    if set(donnees) != champs_attendus:
        raise ValueError(
            "Les champs des repères conception sont incomplets ou inconnus."
        )

    for champ in ("average_cycle_length", "period_length"):
        if type(donnees[champ]) is not int:
            raise ValueError(f"Le champ {champ} doit être un entier.")

    if not isinstance(donnees["cycle_regularity"], str):
        raise ValueError("La régularité du cycle doit être du texte.")

    return ConceptionJourney(
        last_period_date=lire_date(
            donnees["last_period_date"],
            "last_period_date",
            obligatoire=False,
        ),
        average_cycle_length=donnees["average_cycle_length"],
        period_length=donnees["period_length"],
        cycle_regularity=donnees["cycle_regularity"], # type: ignore
    )

def lire_reperes_grossesse(donnees: object) -> PregnancyJourney:
    """Reconstruit les repères grossesse en acceptant les anciens exports sans convention de terme."""
    if not isinstance(donnees, dict):
        raise ValueError("Les repères grossesse doivent être un objet JSON.")

    champs_attendus = {
        "dating_method",
        "last_period_date",
        "estimated_due_date",
    }

    champs_optionnels = {
        "term_reference_days",
        "dating_rule_version",
    }
    champs_presents = set(donnees)

    if (
        not champs_attendus.issubset(champs_presents)
        or not champs_presents.issubset(
            champs_attendus | champs_optionnels
        )
    ):
        raise ValueError(
            "Les champs des repères grossesse sont incomplets ou inconnus."
        )

    if not isinstance(donnees["dating_method"], str):
        raise ValueError("La méthode de datation doit être du texte.")

    return PregnancyJourney(
        dating_method=donnees["dating_method"], # type: ignore
        last_period_date=lire_date(
            donnees["last_period_date"],
            "last_period_date",
            obligatoire=False,
        ),
        estimated_due_date=lire_date(
            donnees["estimated_due_date"],
            "estimated_due_date",
            obligatoire=False,
        ),
        term_reference_days=donnees.get("term_reference_days"),
        dating_rule_version=donnees.get("dating_rule_version"),
    )

def lire_identifiant(valeur: object, nom_champ: str) -> str:
    """Valide un UUID canonique et retourne sa représentation textuelle."""
    if not isinstance(valeur, str):
        raise ValueError(f"Le champ {nom_champ} doit être un UUID.")

    try:
        identifiant = UUID(valeur)
    except ValueError as erreur:
        raise ValueError(
            f"Le champ {nom_champ} contient un UUID invalide."
        ) from erreur

    if str(identifiant) != valeur:
        raise ValueError(
            f"Le champ {nom_champ} doit utiliser le format UUID standard."
        )

    return valeur


def lire_journal_lh(objet):
    if not isinstance(objet, dict) or set(objet) != {"cycles", "tests"}:
        raise ValueError("Journal LH invalide.")
    for nom, champs in (("cycles", {"debut", "id"}), ("tests", {"id", "jour", "resultat", "heure", "cycle_id"})):
        if not isinstance(objet[nom], list) or any(
            not isinstance(item, dict) or set(item) != champs for item in objet[nom]
        ):
            raise ValueError("Structure du journal LH invalide.")
    return JournalLH(
        cycles=tuple(CycleLH(lire_date(c["debut"], "debut"), c["id"]) for c in objet["cycles"]),
        tests=tuple(ObservationLH(**{**t, "jour": lire_date(t["jour"], "jour")}) for t in objet["tests"]),
    )


def lire_parcours(donnees: object, *, version: int = 4) -> Journey:
    """Reconstruit un parcours en interprétant les champs de filiation selon le schéma de l’export."""
    if not isinstance(donnees, dict):
        raise ValueError("Un parcours doit être un objet JSON.")

    champs_attendus = {
        "id",
        "type",
        "status",
        "start_date",
        "end_date",
        "details",
    }

    if version >= 5:
        champs_attendus.add("journal_lh")

    # Le schéma 4 ajoute la filiation. Les versions antérieures laissent ces champs absents.
    if version >= 4:
        champs_attendus.update(("resumed_from_id", "resume_note"))

    if set(donnees) != champs_attendus:
        raise ValueError("Les champs du parcours sont incomplets ou inconnus.")

    if donnees["type"] not in ("conception", "pregnancy"):
        raise ValueError("Type de parcours inconnu.")

    if donnees["status"] not in ("active", "completed"):
        raise ValueError("Statut de parcours inconnu.")

    details = None

    if donnees["details"] is not None:
        if donnees["type"] == "conception":
            details = lire_reperes_conception(donnees["details"])
        else:
            details = lire_reperes_grossesse(donnees["details"])

    origine = donnees.get("resumed_from_id")
    if origine is not None:
        origine = lire_identifiant(origine, "resumed_from_id")

    return Journey(
        id=lire_identifiant(donnees["id"], "id"),
        type=donnees["type"],
        status=donnees["status"],
        start_date=lire_date(donnees["start_date"], "start_date"), # type: ignore
        end_date=lire_date(
            donnees["end_date"],
            "end_date",
            obligatoire=False,
        ),
        details=details,
        journal_lh=lire_journal_lh(donnees["journal_lh"]) if version >= 5 else JournalLH(),
        resumed_from_id=origine,
        resume_note=donnees.get("resume_note"),
    )

def etat_ecriture_transition(
    export_candidat: str,
    resultat_stockage: dict,
) -> str:
    """Interprète le retour du navigateur pour une transition en attente."""
    lecture = resultat_stockage.get("lecture")
    if resultat_stockage.get("erreur_operation") or lecture == "erreur":
        return "refusee"

    # Une lecture réussie confirme la transition seulement si elle renvoie le candidat exact.
    if lecture == "ok" and resultat_stockage.get("texte") == export_candidat:
        return "confirmee"

    return "en_attente"

def sauvegarde_automatique_necessaire(
    profil: UserProfile,
    etat_stockage: dict,
    *,
    mode_temporaire: bool = False,
) -> bool:
    """Détermine si une sauvegarde automatique peut être demandée."""
    if mode_temporaire:
        return False

    if etat_stockage.get("lecture") != "ok":
        return False

    if etat_stockage.get("erreur_operation"):
        return False

    texte = etat_stockage.get("texte")

    if not isinstance(texte, str):
        return False

    # Ne pas sauvegarder automatiquement un profil initial vide.
    if texte == "":
        return bool(profil.journeys)

    try:
        profil_sauvegarde = importer_profil(texte)
    except (ValueError, RecursionError):
        return False

    # Le remplacement par un autre profil reste volontaire.
    if profil_sauvegarde.id != profil.id:
        return False

    return profil_sauvegarde != profil


def lire_horodatage(valeur: object, nom_champ: str) -> datetime:
    """Lit un horodatage ISO et exige un fuseau horaire explicite."""
    if not isinstance(valeur, str):
        raise ValueError(
            f"Le champ {nom_champ} doit être un horodatage textuel."
        )

    try:
        instant = datetime.fromisoformat(valeur)
    except ValueError as erreur:
        raise ValueError(
            f"Horodatage invalide : {nom_champ}."
        ) from erreur

    if instant.utcoffset() is None:
        raise ValueError(
            f"Le champ {nom_champ} doit inclure un fuseau horaire."
        )

    return instant


def lire_rendez_vous(donnees: object, *, version: int = 4) -> Appointment:
    """Reconstruit une fiche et lit sa provenance facultative à partir du schéma 4."""
    if not isinstance(donnees, dict):
        raise ValueError("Un rendez-vous doit être un objet JSON.")

    champs = {
        "id",
        "journey_id",
        "appointment_type",
        "date",
        "notes",
        "questions",
        "topics",
        "created_at",
        "updated_at",
    }

    optionnels = {"copied_from_id"} if version >= 4 else set()
    if not champs <= set(donnees) <= champs | optionnels:
        raise ValueError(
            "Les champs du rendez-vous sont incomplets ou inconnus."
        )

    for champ in ("questions", "topics"):
        if not isinstance(donnees[champ], list):
            raise ValueError(f"Le champ {champ} doit être une liste.")

    origine = donnees.get("copied_from_id")
    if origine is not None:
        origine = lire_identifiant(origine, "copied_from_id")

    return Appointment(
        id=lire_identifiant(donnees["id"], "id"),
        journey_id=lire_identifiant(donnees["journey_id"], "journey_id"),
        appointment_type=donnees["appointment_type"],
        date=lire_date(donnees["date"], "date", obligatoire=False),
        notes=donnees["notes"],
        questions=tuple(donnees["questions"]),
        topics=tuple(donnees["topics"]),
        created_at=lire_horodatage(donnees["created_at"], "created_at"),
        updated_at=lire_horodatage(donnees["updated_at"], "updated_at"),
        copied_from_id=origine,
    )
