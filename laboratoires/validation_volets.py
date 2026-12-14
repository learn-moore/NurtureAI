"""Comparer les fragments ordonnés aux annotations indépendantes, sans génération."""

import argparse
from collections import Counter

from laboratoires.decoupage_volets import decouper
from laboratoires.essai_variantes_lexicales import lire

FAMILLES = {"NAT": "Naturelles", "IMP": "Implicites", "AMB": "Ambiguës", "TRI": "Trois volets"}


def annotations():
    # Chaque ligne contient la question originale puis un fragment par demande.
    return lire("essais/cas_validation_volets.json")


def comparer(attendus, obtenus):
    if len(obtenus) < len(attendus):
        return "fusion"
    if len(obtenus) > len(attendus):
        return "scission"
    if obtenus != attendus:
        return "frontière"
    return "exact"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    jeu = annotations()
    parser.add_argument("--cas", choices=jeu)
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    bilans = {nom: Counter() for nom in FAMILLES}
    for ident, (question, *attendus) in jeu.items():
        if args.cas and args.cas != ident:
            continue
        obtenus = list(decouper(question).values())
        bilan = comparer(attendus, obtenus)
        bilans[ident.split("-")[0]][bilan] += 1
        if args.details or args.cas or bilan != "exact":
            print(f"\n{ident} · {bilan} · {question}")
            print("  Attendu  ", " | ".join(attendus))
            print("  Obtenu   ", " | ".join(obtenus))
    print("\nFamille           Nombre correct   Texte exact   Fusions   Scissions")
    for nom, stats in [*((FAMILLES[k], v) for k, v in bilans.items()), ("Total", sum(bilans.values(), Counter()))]:
        if stats:
            nombre = stats["exact"] + stats["frontière"]
            print(f"{nom:<18}{nombre:>5}/{stats.total():<5}{stats['exact']:>10}/{stats.total():<4}"
                  f"{stats['fusion']:>7}{stats['scission']:>12}")


if __name__ == "__main__":
    main()
