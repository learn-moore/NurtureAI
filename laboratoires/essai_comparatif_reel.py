"""Comparer les audits de PART-1 et PART-2 sans régénérer les brouillons."""

import argparse
import hashlib
import json
import tomllib
from pathlib import Path
from time import perf_counter, sleep

from laboratoires.chaine_documentaire import INCIDENTS, restituer
from laboratoires.essai_groq_multithemes import MODELE
from laboratoires.essai_variantes_lexicales import DONNEES, MULTI, classer, lire, preparer
from laboratoires.essai_volets import VOLETS, questions
from laboratoires.reponse_structuree import traiter
from laboratoires.verification_semantique import auditer, auditer_groupe
from nurtureai.assistant.generation_groq import generer_reponse_groq

CAS = ("PART-1", "PART-2")


def session(dossier, fournisseur, pause=sleep):
    """Réutiliser uniquement les sorties terminées pour des messages identiques."""
    premier = True

    def appeler(messages):
        nonlocal premier
        entree = json.dumps([MODELE, messages], ensure_ascii=False).encode()
        fichier = dossier / (hashlib.sha256(entree).hexdigest() + ".json")
        if fichier.exists():
            mesure = json.loads(fichier.read_text(encoding="utf-8"))
            print(f"  Reprise locale · {mesure['duree']:.2f} s à l’origine")
            return mesure["sortie"]
        if not premier:
            pause(16)
        premier = False
        debut = perf_counter()
        sortie = fournisseur(messages)
        duree = perf_counter() - debut
        temporaire = fichier.with_suffix(".tmp")
        temporaire.write_text(json.dumps(dict(sortie=sortie, duree=duree)), encoding="utf-8")
        temporaire.replace(fichier)
        print(f"  Groq · {duree:.2f} s hors pause", flush=True)
        return sortie

    return appeler


def comparer(base, appeler):
    brouillons = {}
    individuels = {}
    for ident in CAS:
        question = questions()[ident]
        print(ident, "· Génération", flush=True)
        avant = traiter(question, VOLETS[ident], classer(question, base, MULTI), appeler, phrases=True)
        print(avant["statut"], avant["reponse"], flush=True)
        if avant["statut"] not in {"complete", "partielle"}:
            continue
        brouillons[ident] = avant
        for faits in avant["volets"].values(): # type: ignore
            for fait in faits:
                print("  Preuves ·", *(p["extrait"] for p in fait["preuves"]))
        print(ident, "· Individuel", flush=True)
        controles = auditer(avant, appeler)["controles"]
        individuels[ident] = controles
        print(controles, restituer(avant, VOLETS[ident], controles)["statut"], flush=True)
    for ident, avant in brouillons.items():
        print(ident, "· Groupé", flush=True)
        controles = auditer_groupe(avant, appeler)["controles"]
        print(controles, restituer(avant, VOLETS[ident], controles)["statut"])
        accords = sum(a["verdict"] == b["verdict"] for a, b in zip(individuels[ident], controles, strict=True))
        print(f"  Verdicts identiques · {accords}/{len(controles)}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--envoyer", action="store_true", required=True)
    parser.add_argument("--session", type=Path, required=True, help="Dossier local réservé à ce comparatif")
    args = parser.parse_args()
    args.session.mkdir(mode=0o700, parents=True, exist_ok=True)
    base, _ = preparer(lire("essais/cas_enrichissement_corpus.json")["COR-06"], "Titres adaptés")
    with (DONNEES.parent / ".streamlit/secrets.toml").open("rb") as fichier:
        cle = tomllib.load(fichier)["GROQ_API_KEY"]

    def fournisseur(messages):
        return generer_reponse_groq(messages, cle_api=cle, modele=MODELE)

    try:
        comparer(base, session(args.session, fournisseur))
    except INCIDENTS as erreur:
        cause = erreur.__context__
        if getattr(cause, "status_code", None) == 429:
            attente = cause.response.headers.get("retry-after", "") # type: ignore
            print("Quota Groq épuisé (429).", f"Attendre au moins {attente} s." if attente.isdecimal() else "")
        else:
            print("Comparatif interrompu ·", type(erreur).__name__)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
