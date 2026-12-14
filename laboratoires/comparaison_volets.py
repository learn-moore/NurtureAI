"""Mesurer chaque règle seule et en cumul sur les deux jeux, sans génération."""

import argparse

from laboratoires.essai_decoupage import DOUBLES, exemples
from laboratoires.validation_volets import annotations
from laboratoires.variantes_volets import variante

CONFIGS = {
    "Témoin": {},
    "Contexte": dict(contexte=True),
    "Implicites": dict(implicite=True),
    "Énumérations": dict(enumeration=True),
    "Contexte + implicites": dict(contexte=True, implicite=True),
    "Contexte + énumérations": dict(contexte=True, enumeration=True),
    "Implicites + énumérations": dict(implicite=True, enumeration=True),
    "Ensemble": dict(contexte=True, implicite=True, enumeration=True),
}


def mesurer():
    jeu = {k: (q, 2 if k in DOUBLES else 1) for k, q in exemples().items()}
    jeu.update({k: (q, fragments) for k, (q, *fragments) in annotations().items()})
    for nom, options in CONFIGS.items():
        scores = [set(), set()]
        sorties = {}
        for ident, (question, attendu) in jeu.items():
            fragments = list(variante(question, **options).values())
            sorties[ident] = fragments
            exact = isinstance(attendu, list)
            if (fragments == attendu if exact else len(fragments) == attendu):
                scores[exact].add(ident)
        yield nom, scores, sorties


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cas")
    args = parser.parse_args()
    resultats = list(mesurer())
    if args.cas:
        if args.cas not in resultats[0][2]:
            parser.error("Cas inconnu")
        for nom, _, sorties in resultats:
            print(f"{nom:<24} {' | '.join(sorties[args.cas])}")
        return
    print("Variante                 Nombre /122   Exact /30    Total /152")
    reference = set.union(*resultats[0][1])
    precedent = reference
    for nom, scores, sorties in resultats:
        succes = set.union(*scores)
        print(f"{nom:<27}{len(scores[0]):>8}{len(scores[1]):>12}{len(succes):>14}")
        if nom != "Témoin":
            for label, base in [("au témoin", reference), ("à l’étape précédente", precedent)]:
                if label != "au témoin" and nom not in ("Contexte + implicites", "Ensemble"):
                    continue
                print(f"  face {label} · +{len(succes-base)} / -{len(base-succes)}")
                for titre, ids in [("Gains", succes-base), ("Pertes", base-succes)]:
                    if ids:
                        print("   ", titre, "·", ", ".join(sorted(ids)))
        if nom in ("Contexte", "Contexte + implicites"):
            precedent = succes
    changes = [k for k in exemples() if sorties[k] != resultats[0][2][k]]
    print("Fragments modifiés sur le jeu initial ·", ", ".join(sorted(changes)) or "aucun")
    print("Échecs restants ·", ", ".join(sorted(set(sorties)-succes)) or "aucun")


if __name__ == "__main__":
    main()
