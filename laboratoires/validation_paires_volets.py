"""Comparer trois versions figées sur des paires contrastées, sans génération."""

import argparse
from collections import Counter

from laboratoires.decoupage_volets import decouper
from laboratoires.essai_variantes_lexicales import lire
from laboratoires.validation_volets import comparer
from laboratoires.variantes_volets import variante

VERSIONS = ("Témoin", "Trois règles", "Six règles")


def paires():
    return lire("essais/paires_volets.json")


def evaluer(jeu):
    options = dict(contexte=True, implicite=True, enumeration=True)
    for ident, paire in jeu.items():
        for lettre, (question, *attendus) in zip("AB", paire, strict=True):
            sorties = [
                decouper(question),
                variante(question, **options),
                variante(question, **options, action=True, nominal=True, oral=True),
            ]
            fragments = [list(v.values()) for v in sorties]
            yield ident + lettre, attendus, fragments, [comparer(attendus, v) for v in fragments]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    jeu = paires()
    parser.add_argument("--paire", choices=jeu)
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    if args.paire:
        jeu = {args.paire: jeu[args.paire]}
    bilans = [Counter() for _ in VERSIONS]
    succes = [set() for _ in VERSIONS]
    for cle, attendus, fragments, verdicts in evaluer(jeu):
        afficher = args.details or args.paire or verdicts[-1] != "exact"
        if afficher:
            print(f"\n{cle} ·", jeu[cle[:-1]][int(cle.endswith("B"))][0])
            print("  Attendu                   ", " | ".join(attendus))
        for i, verdict in enumerate(verdicts):
            bilans[i][verdict] += 1
            if verdict == "exact":
                succes[i].add(cle)
            if afficher:
                print(f"  {VERSIONS[i]:<14}{verdict:<12}", " | ".join(fragments[i]))
    print("\nVersion          Questions   Paires   Fusions   Scissions   Frontières")
    for nom, b, ok in zip(VERSIONS, bilans, succes, strict=True):
        doubles = sum({k+'A', k+'B'} <= ok for k in jeu)
        print(f"{nom:<16}{len(ok):>5}/{b.total():<5}{doubles:>4}/{len(jeu):<4}"
              f"{b['fusion']:>7}{b['scission']:>12}{b['frontière']:>13}")
    for nom, ok in zip(VERSIONS[:-1], succes[:-1], strict=True):
        print(f"\nSix règles face à « {nom} »")
        for titre, ids in (("Gains", succes[-1]-ok), ("Pertes", ok-succes[-1])):
            print(f"  {titre} ({len(ids)}) ·", ", ".join(sorted(ids)) or "aucune")


if __name__ == "__main__":
    main()
