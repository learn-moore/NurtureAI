"""Évaluer hors ligne les alertes de couverture après un audit simulé."""

import argparse
from collections import Counter

from laboratoires.chaine_documentaire import restituer
from laboratoires.controle_couverture import controler
from laboratoires.essai_variantes_lexicales import lire

FAMILLES = {"DOC": "Documentées", "OMI": "Omissions", "PAR": "Partielles", "LEU": "Trompeuses"}


def exemples():
    return lire("essais/validation_couverture.json")


def simuler(question, reponse, extrait, absence):
    """Le texte et la preuve sont acceptés par hypothèse, sans accès à l’annotation."""
    preuve = dict(source="fictif", extrait=extrait)
    faits = {"V1": [dict(texte=reponse, preuves=[preuve])]}
    volets = {"V1": question}
    if absence:
        volets["V1"] = question.partition(" et ")[0]
        volets["V2"] = absence
        if question.startswith(absence.rstrip(" ?")):
            volets["V1"] = question.partition(" et ")[2]
        faits["V2"] = []
    avant = dict(volets=faits, sources=({"id": "fictif"},))
    audit = [dict(volet="V1", position=1, verdict="etayee")]
    apres = restituer(avant, volets, audit)
    return controler(question, volets, avant, audit, apres)


def evaluer(jeu):
    for ident, cas in jeu.items():
        diagnostic, resultat = simuler(cas["question"], cas["reponse"], cas["extrait"], cas["absence"])
        alerte = any(v in {"omise", "relation non établie"} for v in diagnostic.values())
        classe = ("V" if alerte == cas["alerte"] else "F") + ("P" if alerte else "N")
        yield ident, classe, diagnostic, resultat


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    jeu = exemples()
    parser.add_argument("--cas", choices=jeu)
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    bilans = {k: Counter() for k in FAMILLES}
    for ident, classe, diagnostic, resultat in evaluer(jeu):
        if args.cas and args.cas != ident:
            continue
        cas = jeu[ident]
        bilan = bilans[ident.split("-")[0]]
        bilan[classe] += 1
        bilan["vide"] += not diagnostic
        if args.cas or args.details or classe.startswith("F"):
            print(f"\n{ident} · {classe} · {cas['question']}")
            print("  Réponse après contrôle ·", resultat["reponse"])
            print("  Extrait ·", cas["extrait"])
            print("  Attendu ·", cas["motif"] or "Aucune alerte")
            print("  Diagnostic ·", " · ".join(f"{k} ({v})" for k, v in diagnostic.items())
                  or "Aucune demande reconnue")
    print("\nPositif = alerte de couverture. Les diagnostics vides sont inclus dans les négatifs.")
    print("Famille             VP    FP    VN    FN    Vides")
    cumul = sum(bilans.values(), Counter())
    for cle, b in [*bilans.items(), ("Total", cumul)]:
        if b:
            print(f"{FAMILLES.get(cle, cle):<16}", *(f"{b[k]:5}" for k in ("VP", "FP", "VN", "FN", "vide")))
    for nom, erreurs, corrects in (("Faux positifs", "FP", "VN"), ("Faux négatifs", "FN", "VP")):
        total = cumul[erreurs] + cumul[corrects]
        if total:
            print(f"{nom} · {cumul[erreurs]}/{total} ({cumul[erreurs]/total:.0%})")


if __name__ == "__main__":
    main()
