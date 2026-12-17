"""Horaires locaux des rappels de fiches datées du parcours actif."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def silence(heure, debut, fin):
    if debut > fin:
        return heure >= debut or heure < fin
    return debut <= heure < fin


def echeance(jour, delai, heure, zone, debut, fin):
    # Premier instant réel autorisé, même lors d'un saut d'heure ou d'un doublon.
    cible = datetime.combine(jour - timedelta(days=delai), heure)
    for _ in range(2 * 1440):
        instant = cible.replace(tzinfo=zone, fold=0).astimezone(timezone.utc)
        if instant.astimezone(zone).replace(tzinfo=None) == cible and not silence(cible.time(), debut, fin):
            return instant if cible.date() <= jour else None
        cible += timedelta(minutes=1)
    return None


def planifier(profil, maintenant, fuseau, delai, heure, debut, fin):
    zone = ZoneInfo(fuseau)
    aujourd_hui = maintenant.astimezone(zone).date()
    fiches = [f for f in profil.appointments if f.journey_id == profil.active_journey_id
              and f.date and f.date >= aujourd_hui]
    for fiche in sorted(fiches, key=lambda f: f.date):
        yield fiche, echeance(fiche.date, delai, heure, zone, debut, fin)


def conseil(fiche):
    if not fiche.questions:
        return "Notez les questions que vous aimeriez poser."
    if not fiche.notes:
        return "Complétez vos questions avec les points à ne pas oublier."
    return "Relisez vos notes et vos questions avant le rendez-vous."
