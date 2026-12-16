"""Repères documentaires de développement, indépendants du calendrier des soins."""
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from nurtureai.suivi.fiches_hebdomadaires import selectionner_fiche_semaine

CANDIDATS = Path(__file__).resolve().parents[2] / "donnees/candidats/evolution_semaines.json"
ILLUSTRATIONS = CANDIDATS.parent / "illustrations"
BORNE_JOURS = 42 * 7
CHANGEMENT_MESURE = 20


def _texte(valeur):
    return isinstance(valeur, str) and bool(valeur.strip())


def _valider_mesure(sa, mesure):
    if sa < 6 or sa == 42:
        if mesure is not None:
            raise ValueError(f"Comparaison inattendue à {sa} SA.")
        return
    axe = "tete_fesses" if sa < CHANGEMENT_MESURE else "tete_talons"
    section = "Ultrasound CRL" if sa < 8 else "Fetal Development - Length - Weight"
    if (not isinstance(mesure, dict) or mesure.get("axis") != axe
            or mesure.get("reference") != "longueur" or mesure.get("section") != section):
        raise ValueError(f"Méthode ou source de mesure invalide à {sa} SA.")
    longueur = mesure.get("length_mm")
    objet = mesure.get("comparison")
    if (type(longueur) is not int or longueur <= 0 or not isinstance(objet, dict)
            or not _texte(objet.get("object")) or not _texte(objet.get("dimension"))):
        raise ValueError(f"Comparaison incomplète à {sa} SA.")
    taille = objet.get("mm")
    # Tolérance éditoriale de l'analogie, sans signification clinique.
    if type(taille) not in (int, float) or not 0.95 * longueur <= taille <= 1.05 * longueur:
        raise ValueError(f"Dimension de l’objet incohérente à {sa} SA.")


def charger_serie_candidate(chemin=CANDIDATS):
    serie = json.loads(chemin.read_text(encoding="utf-8"))
    if (not isinstance(serie, dict) or serie.get("schema_version") != 1
            or serie.get("editorial_status") != "draft"):
        raise ValueError("Série candidate attendue.")
    date.fromisoformat(serie.get("review_date", ""))
    sources = serie.get("sources")
    if not isinstance(sources, dict) or not {"ameli", "developpement", "terme", "longueur", "pieces", "dpa"} <= sources.keys():
        raise ValueError("Références manquantes.")
    for ref in sources.values():
        if not isinstance(ref, list) or len(ref) != 2 or not all(map(_texte, ref)):
            raise ValueError("Référence incomplète.")
        url = urlsplit(ref[1])
        if url.scheme != "https" or not url.hostname or url.username is not None:
            raise ValueError("Lien de source invalide.")
    fiches = serie.get("fiches")
    if not isinstance(fiches, list) or len(fiches) != 43:
        raise ValueError("Série attendue de 0 à 42 SA incluses.")
    for sa, fiche in enumerate(fiches):
        if (not isinstance(fiche, dict) or type(fiche.get("week_sa")) is not int
                or fiche["week_sa"] != sa or fiche.get("reference") not in sources
                or not all(_texte(fiche.get(c)) for c in ("title", "body")) or "measure" not in fiche):
            raise ValueError(f"Fiche absente ou invalide à {sa} SA.")
        _valider_mesure(sa, fiche["measure"])
        image = fiche.get("illustration")
        if (not isinstance(image, dict) or image.get("file") != f"sa-{sa}.svg"
                or not _texte(image.get("caption")) or not (ILLUSTRATIONS / image["file"]).is_file()):
            raise ValueError(f"Illustration invalide à {sa} SA.")
    return serie


def situer_semaine(serie, jours_sa):
    """La dernière entrée marque 42 SA + 0 jour, sans extrapolation au-delà."""
    if type(jours_sa) is int and jours_sa > BORNE_JOURS:
        return None
    return selectionner_fiche_semaine(tuple(serie["fiches"]), jours_sa)
