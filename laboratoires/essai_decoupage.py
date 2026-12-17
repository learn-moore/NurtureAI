"""Examiner le découpage sans clé, envoi ni génération."""

import argparse

from laboratoires.decoupage_volets import decouper
from laboratoires.essai_groq_multithemes import questions
from laboratoires.essai_variantes_lexicales import jeu_independant, lire, preparer

# Annotation par demande exprimée, indépendamment du nombre de sources attendues.
DOUBLES = {
    "RES-7", "REF-10", "REF-11", "VAL-11", "IND-23", "IND-24",
    "CTX-17", "CTX-18", "CTX-19", "CTX-20", "CTX-21", "CTX-22", "CTX-23", "CTX-24",
    "PART-1", "PART-2",
}


def exemples():
    base, cas = preparer(lire("essais/cas_enrichissement_corpus.json")["COR-06"], "Titres adaptés")
    cas += jeu_independant(base, cas)
    cas += jeu_independant(base, cas, "essais/cas_validation_contexte.json")
    jeu = {c["id"]: c["question"] for c in cas}
    jeu.update(questions())
    return jeu


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choix = parser.add_mutually_exclusive_group()
    choix.add_argument("--question", help="Question libre analysée uniquement en local")
    choix.add_argument("--cas")
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    if args.question is not None:
        try:
            for cle, texte in decouper(args.question).items():
                print(cle, "·", texte)
        except ValueError as erreur:
            parser.error(str(erreur))
        return
    jeu = exemples()
    if args.cas and args.cas not in jeu:
        parser.error("Cas inconnu")
    totaux = {1: 0, 2: 0}
    accords = totaux.copy()
    for ident, question in jeu.items():
        if args.cas and args.cas != ident:
            continue
        attendu = 2 if ident in DOUBLES else 1
        volets = decouper(question)
        totaux[attendu] += 1
        accords[attendu] += len(volets) == attendu
        if args.details or args.cas or len(volets) != attendu:
            print(f"\n{ident} · attendu {attendu} · obtenu {len(volets)}")
            for cle, texte in volets.items():
                print(" ", cle, "·", texte)
    print("\nNombre de volets conforme à l’annotation")
    for n, total in totaux.items():
        if total:
            print(f"{n} volet(s) · {accords[n]}/{total}")


if __name__ == "__main__":
    main()
