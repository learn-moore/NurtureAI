"""Revoir les exemples localement ou mesurer les verdicts de Groq sur demande."""

import argparse
import tomllib
from time import perf_counter, sleep

from laboratoires.essai_groq_multithemes import MODELE
from laboratoires.essai_variantes_lexicales import DONNEES, lire
from laboratoires.reponse_structuree import indexer, reconstruire
from laboratoires.verification_semantique import VERDICTS, verifier
from nurtureai.assistant.assistant_documentaire import GenerationIndisponible, ReponseInvalide
from nurtureai.assistant.corpus_documentaire import charger_corpus
from nurtureai.assistant.generation_groq import (
    GenerationGroqInterrompue, ReponseGroqVide, generer_reponse_groq,
)


LIBELLES = {
    "etayee": "Étayée",
    "partiellement_etayee": "Partiellement étayée",
    "information_insuffisante": "Information insuffisante",
    "contradictoire": "Contradictoire",
}


def exemples():
    corpus = charger_corpus(DONNEES / "application/corpus_medical.json")
    passages = {p["id"]: p for p in corpus if p["editorial_status"] == "approved"
                and p["reuse_status"] == "approved" and p["usage"] == "rag"}
    jeu = {}
    for cas in lire("essais/cas_verification_semantique.json"):
        if cas["id"] in jeu or cas["attendu"] not in VERDICTS:
            raise ValueError("Identifiant répété ou verdict inconnu.")
        _, index = indexer([passages[cas["passage"]]])
        fait = reconstruire({"texte": cas["texte"], "phrases": [f"P{i}" for i in cas["phrases"]]}, index)
        jeu[cas["id"]] = (cas, fait)
    return jeu


def main():
    jeu = exemples()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cas", choices=jeu, action="append")
    parser.add_argument("--details", action="store_true", help="Afficher les phrases justificatives et les motifs")
    parser.add_argument("--envoyer", action="store_true", help="Un appel Groq par cas sélectionné")
    args = parser.parse_args()
    selection = args.cas or list(jeu)
    print("Groq réel" if args.envoyer else "Revue locale des verdicts attendus · aucune évaluation LLM")
    if args.envoyer:
        with (DONNEES.parent / ".streamlit/secrets.toml").open("rb") as fichier:
            cle = tomllib.load(fichier)["GROQ_API_KEY"]

        def generer(messages):
            return generer_reponse_groq(messages, cle_api=cle, modele=MODELE)

    accords = faux_positifs = echecs = 0
    duree = 0.0
    for i, ident in enumerate(selection):
        cas, fait = jeu[ident]
        attendu = cas["attendu"]
        print(f"\n{ident} · Attendu · {LIBELLES[attendu]}")
        print(fait["texte"])
        if args.details:
            for p in fait["preuves"]:
                print(f"  {p['id']} · {p['extrait']}")
            print("  Attendu ·", cas["motif"])
        if not args.envoyer:
            continue
        if i:
            sleep(16)
        debut = perf_counter()
        try:
            resultat = verifier(fait, generer)
        except (ReponseInvalide, GenerationIndisponible, GenerationGroqInterrompue, ReponseGroqVide) as erreur:
            echecs += 1
            print("  Sans verdict ·", type(erreur).__name__)
        else:
            obtenu = resultat["verdict"]
            accords += obtenu == attendu
            faux_positifs += obtenu == "etayee" and attendu != "etayee"
            print("  Groq ·", LIBELLES[obtenu], "·", "accord" if obtenu == attendu else "écart")
            if args.details:
                print("  Motif ·", resultat["motif"])
        finally:
            delai = perf_counter() - debut
            duree += delai
            print(f"  Durée hors pause · {delai:.2f} s", flush=True)
    if args.envoyer:
        print(f"\nAccords {accords}/{len(selection)} · Acceptations à tort {faux_positifs} · Sans verdict {echecs}")
        print(f"Temps cumulé hors pauses · {duree:.2f} s")


if __name__ == "__main__":
    main()
