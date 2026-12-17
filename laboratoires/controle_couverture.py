"""Diagnostic local après audit, limité aux demandes reconnues par ces motifs."""

import argparse
import io
import re
from contextlib import redirect_stdout
from pathlib import Path

from laboratoires.couverture_paires import questions
from laboratoires.essai_comparatif_reel import session
from laboratoires.essai_paires_reel import comparer
from laboratoires.variantes_volets import variante

# Indices de demande dans la question et valeurs à rapprocher dans le fait et sa preuve.
MOTIFS = {
    "numéro": (r"\bnuméro\b", r"\b\d{2}(?:[\s.-]\d{2}){1,4}\b"),
    "prix": (r"\b(?:prix|tarif|coût|paie combien|coûte combien)\b",
             r"\bgratuit(?:e)?\b|\b\d+(?:[,.]\d+)?\s*(?:€|euros?\b)"),
    "horaires": (r"\b(?:horaires?|à quelle heure)\b", r"\b\d{1,2}\s*h(?:\s*\d{2})?\b|\bfermé(?:e)?\b"),
    "modèle": (r"\bmodèle\b", r"\bcerfa\s*\d+\s*\*\s*\d+\b"),
    "page": (r"\bpage\b", r"\bpage\s+(?:imprimée\s+)?(\d+)\b"),
    "chapitre commun": (r"\bmême chapitre\b", r"\bmême chapitre\b"),
}


def demandes(texte):
    return [nom for nom, (motif, _) in MOTIFS.items() if re.search(motif, texte, re.I)]


def valeurs(nom, texte):
    separateur = r"[\s.-]+" if nom == "numéro" else r"\s+"
    return {re.sub(separateur, "", valeur) for valeur in re.findall(MOTIFS[nom][1], texte.lower())}


def controler(question, volets, avant, controles, apres):
    """Les titres servent à localiser les absences, jamais à prouver une réponse."""
    valides = {(c["volet"], c["position"]) for c in controles if c["verdict"] == "etayee"}
    faits, signales = [], set()
    for cle, liste in (avant.get("volets") or {}).items():
        if not liste:
            signales.update(demandes(volets[cle]))
        elif all((cle, i) in valides for i in range(1, len(liste) + 1)):
            faits.extend(liste)

    diagnostic = {}
    for nom in demandes(question):
        present = any(valeurs(nom, fait["texte"]) & valeurs(nom, preuve["extrait"])
                      for fait in faits for preuve in fait["preuves"])
        diagnostic[nom] = "traitée" if present else "absence signalée" if nom in signales else "omise"

    resultat = dict(apres)
    if diagnostic.get("chapitre commun") == "omise":
        diagnostic["chapitre commun"] = "relation non établie"
        resultat = dict(statut="information_insuffisante", sources=(),
                        reponse="Les extraits ne permettent pas de déterminer si les éléments "
                                "figurent dans le même chapitre.")
    elif apres["statut"] in {"complete", "partielle"}:
        oublis = [nom for nom, etat in diagnostic.items() if etat == "omise"]
        if oublis:
            resultat["statut"] = "partielle" if "traitée" in diagnostic.values() else "a_revoir"
            resultat["reponse"] += "\n\nInformation à vérifier · " + ", ".join(oublis)
    return diagnostic, resultat


def rejouer(dossier):
    def absent(messages):
        raise SystemExit("Session incomplète. Aucun envoi effectué.")

    with redirect_stdout(io.StringIO()):
        bilans = comparer(session(dossier, absent, pause=lambda secondes: None))
    jeu = {k: (q, a) for k, q, a, _ in questions()}
    for (ident, mode), bilan in bilans.items():
        q, a = jeu[ident]
        volets = ({f"V{i}": t for i, t in enumerate(a, 1)} if mode == "annoté" else
                  variante(q, contexte=True, implicite=True, enumeration=True,
                           action=True, nominal=True, oral=True))
        diagnostic, apres = controler(q, volets, *bilan)
        yield ident, mode, bilan[2]["statut"], diagnostic, apres


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", required=True, type=Path)
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    print("Relecture locale · couverture des demandes reconnues")
    for ident, mode, avant, diagnostic, apres in rejouer(args.session):
        print(f"{ident:<6}{mode:<14}{avant:<12} → {apres['statut']}")
        print("  ", " · ".join(f"{k} ({v})" for k, v in diagnostic.items()) or "Hors périmètre")
        if args.details:
            print(apres["reponse"], "\n")


if __name__ == "__main__":
    main()
