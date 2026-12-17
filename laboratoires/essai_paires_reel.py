"""Comparer cinq questions fictives avec les mêmes extraits et un audit groupé."""

import argparse
import tomllib
from pathlib import Path

from laboratoires.couverture_paires import corpus, preparer_essai, questions
from laboratoires.essai_comparatif_reel import INCIDENTS, MODELE, session
from laboratoires.essai_variantes_lexicales import DONNEES, MULTI, classer
from laboratoires.chaine_documentaire import restituer
from laboratoires.reponse_structuree import traiter
from laboratoires.verification_semantique import auditer_groupe
from nurtureai.assistant.generation_groq import generer_reponse_groq

CAS = ("T01", "T02", "T03", "T04", "P10A")


def comparer(appeler):
    base = corpus()
    jeu = {k: (q, a) for k, q, a, _ in questions()}
    bilans = {}
    for i, ident in enumerate(CAS):
        question, attendus = jeu[ident]
        a, b, docs, _, statut, _ = preparer_essai(base, ident, question, attendus)
        if not docs or a == b:
            raise ValueError(f"{ident} · comparaison à revoir")
        rangs = classer(question, base, MULTI)
        print(ident, question, "· couverture", statut, flush=True)
        modes = [("annoté", a), ("automatique", b)]
        for nom, volets in (reversed(modes) if i % 2 else modes):
            print(ident, nom, flush=True)
            avant = traiter(question, volets, rangs, appeler, phrases=True)
            print("Brouillon", avant["statut"], avant["reponse"], avant["erreurs"], flush=True)
            controles = []
            apres = avant
            if avant["statut"] in {"complete", "partielle"}:
                controles = auditer_groupe(avant, appeler)["controles"]
                apres = restituer(avant, volets, controles)
                print("Contrôles", controles, flush=True)
            bilans[ident, nom] = (avant, controles, apres)
            print("Résultat", apres["statut"], apres["reponse"], flush=True)
    print("\nCas    Découpage       Statut après audit       Faits validés   Générations")
    for (ident, nom), (avant, controles, apres) in bilans.items():
        valides = sum(c["verdict"] == "etayee" for c in controles)
        print(f"{ident:<7}{nom:<16}{apres['statut']:<27}{valides}/{len(controles)}"
              f"{avant['appels']:>13}")
    print("Statuts par volet produit. Vérifier séparément chaque demande annotée.")
    return bilans


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--envoyer", action="store_true", help="Autoriser les appels absents de la session")
    parser.add_argument("--session", type=Path, required=True)
    args = parser.parse_args(argv)
    if not args.envoyer:
        def absent(messages):
            raise SystemExit("Session incomplète. Aucun envoi en mode local.")

        comparer(session(args.session, absent, pause=lambda secondes: None))
        return
    args.session.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (DONNEES.parent / ".streamlit/secrets.toml").open("rb") as fichier:
        cle = tomllib.load(fichier)["GROQ_API_KEY"]

    def fournisseur(messages):
        return generer_reponse_groq(messages, cle_api=cle, modele=MODELE)

    try:
        comparer(session(args.session, fournisseur))
    except INCIDENTS as erreur:
        cause = erreur.__context__
        if getattr(cause, "status_code", None) == 429:
            attente = cause.response.headers.get("retry-after", "")
            print("Quota Groq atteint.", f"Attendre au moins {attente} s." if attente.isdecimal() else "")
        else:
            print("Interruption ·", type(erreur).__name__)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
