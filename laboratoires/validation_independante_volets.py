"""Comparer les deux découpages sur des annotations inédites, en local."""

import argparse
from collections import Counter

from laboratoires.decoupage_volets import decouper
from laboratoires.essai_variantes_lexicales import lire
from laboratoires.validation_volets import comparer
from laboratoires.variantes_volets import variante

FAMILLES = {"CON": "Conversation", "ELL": "Implicites", "PIE": "Pièges", "MUL": "Complexes"}


def annotations():
    return lire("essais/cas_independants_volets.json")


def evaluer(question, attendus):
    temoin = list(decouper(question).values())
    candidat = list(variante(question, contexte=True, implicite=True, enumeration=True).values())
    avant, apres = (comparer(attendus, v) for v in (temoin, candidat))
    if avant == apres == "exact":
        statut = "stable"
    elif apres == "exact":
        statut = "gain"
    elif avant == "exact":
        statut = "régression"
    else:
        statut = "échec commun"
    return statut, avant, apres, temoin, candidat


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    jeu = annotations()
    parser.add_argument("--cas", choices=jeu)
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    bilans = {k: Counter() for k in FAMILLES}
    for ident, (question, *attendus) in jeu.items():
        if args.cas and args.cas != ident:
            continue
        statut, avant, apres, temoin, candidat = evaluer(question, attendus)
        bilan = bilans[ident.split("-")[0]]
        bilan[statut] += 1
        if args.cas or args.details or apres != "exact":
            print(f"\n{ident} · {statut} · {question}")
            for nom, fragments, verdict in (("Attendu", attendus, ""), ("Témoin", temoin, avant),
                                            ("Variante", candidat, apres)):
                print(f"  {nom:<10}{verdict:<12}", " | ".join(fragments))
    print("\nFragments exacts dans l’ordre attendu")
    print("Famille          Cas   Témoin   Variante   Gains   Pertes   Échecs communs")
    for cle, b in [*bilans.items(), ("Total", sum(bilans.values(), Counter()))]:
        if b:
            print(f"{FAMILLES.get(cle, cle):<16}{b.total():>4}{b['stable']+b['régression']:>9}"
                  f"{b['stable']+b['gain']:>11}{b['gain']:>8}{b['régression']:>9}{b['échec commun']:>17}")


if __name__ == "__main__":
    main()
