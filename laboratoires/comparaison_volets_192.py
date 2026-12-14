"""Comparer les trois ajouts au découpage précédent, hors ligne."""

import argparse
from itertools import product

from laboratoires.comparaison_volets import CONFIGS
from laboratoires.decoupage_volets import decouper
from laboratoires.essai_decoupage import DOUBLES, exemples
from laboratoires.validation_independante_volets import annotations as independantes
from laboratoires.validation_volets import annotations
from laboratoires.variantes_volets import variante

OPTIONS = ("action", "nominal", "oral")


def jeu():
    # Sur les 122 premiers cas, vérifier aussi la stabilité du texte du témoin.
    groupes = {}
    for ident, question in exemples().items():
        attendu = list(decouper(question).values())
        if len(attendu) != (2 if ident in DOUBLES else 1):
            raise ValueError(f"Témoin inattendu pour {ident}")
        groupes[ident] = (0, question, attendu)
    for groupe, source in enumerate((annotations(), independantes()), 1):
        for ident, (question, *attendu) in source.items():
            groupes[ident] = (groupe, question, attendu)
    return groupes


def essais(cas):
    yield "Témoin", {k: list(decouper(q).values()) for k, (_, q, _) in cas.items()}
    for valeurs in product((False, True), repeat=3):
        options = dict(zip(OPTIONS, valeurs))
        nom = " + ".join(k for k in OPTIONS if options[k]) or "Précédente"
        yield nom, {k: list(variante(q, **CONFIGS["Ensemble"], **options).values())
                    for k, (_, q, _) in cas.items()}


def succes(cas, sorties):
    return {k for k, (_, _, attendu) in cas.items() if sorties[k] == attendu}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cas = jeu()
    parser.add_argument("--cas", choices=cas)
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    if args.cas:
        print("Attendu ·", " | ".join(cas[args.cas][2]))
        for nom, sorties in essais({args.cas: cas[args.cas]}):
            print(f"{nom:<26}", " | ".join(sorties[args.cas]))
        return
    lignes = list(essais(cas))
    precedent = succes(cas, lignes[1][1])
    print("Gains et pertes par rapport à la variante précédente")
    print("Découpage                    /122   /30   /40   /192   Gains   Pertes")
    for nom, sorties in lignes:
        ok = succes(cas, sorties)
        a, b, c = (sum(cas[k][0] == i for k in ok) for i in range(3))
        print(f"{nom:<27}{a:>6}{b:>6}{c:>6}{len(ok):>7}{len(ok-precedent):>8}{len(precedent-ok):>9}")
        if args.details:
            for titre, ids in (("Gains", ok-precedent), ("Pertes", precedent-ok)):
                if ids:
                    print("  ", titre, "·", ", ".join(sorted(ids)))
    for k in sorted(cas.keys()-ok):
        print(f"\n{k} · attendu ·", " | ".join(cas[k][2]))
        print("       obtenu  ·", " | ".join(sorties[k]))


if __name__ == "__main__":
    main()
