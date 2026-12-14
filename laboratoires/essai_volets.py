"""Essayer la restitution structurée sur six cas fixes, avec simulation par défaut."""

import argparse
import json
import tomllib
from time import perf_counter, sleep

from laboratoires.essai_groq_multithemes import MODELE, questions
from laboratoires.essai_variantes_lexicales import DONNEES, MULTI, classer, lire, preparer
from laboratoires.reponse_structuree import traiter
from nurtureai.assistant.generation_groq import (
    GenerationGroqInterrompue, ReponseGroqVide, generer_reponse_groq,
)
from nurtureai.assistant.assistant_documentaire import GenerationIndisponible

# Découpage fixé pour isoler la restitution. Les réponses simulées ne sont jamais envoyées.
VOLETS = {
    "CTX-20": {"guide": "Guide sur l’alimentation", "numero": "Numéro d’aide pour le tabac"},
    "CTX-21": {"prevention": "Prévention avant conception", "sg": "Décompte des SG"},
    "CTX-28": {"braille": "Disponibilité du guide en braille"},
    "CTX-29": {"sms": "Réponse par SMS"},
    "PART-1": {"definitions": "Différence entre SA et SG", "date": "Date d’adoption en France"},
    "PART-2": {"numero": "Numéro de Tabac info service", "horaires": "Horaires du dimanche"},
}
SIMULATION = {
    "guide": ("nutrition_guide_institutionnel", (0, 1)),
    "numero": ("habitudes_tabac_aide_distance", (0,)),
    "prevention": ("conception_consultation_objectif", (0,)),
    "sg": ("grossesse_definitions_sa_sg", (1,)),
    "definitions": ("grossesse_definitions_sa_sg", (0, 1)),
}


def simuler(messages, *, cles=None):
    donnees = json.loads(messages[1]["content"])
    docs = {d["id"]: d for d in donnees["documents"]}
    sortie = {}
    for cle in cles or donnees["volets"]:
        source, indices = SIMULATION.get(cle, (None, ()))
        sortie[cle] = []
        if source in docs:
            for i in indices:
                if "phrases" in docs[source]:
                    ref, phrase = list(docs[source]["phrases"].items())[i]
                    sortie[cle].append(dict(texte=phrase, phrases=[ref]))
                    continue
                phrase = docs[source]["content"].split(". ")[i].rstrip(".") + "."
                sortie[cle].append(dict(texte=phrase, source=source, extrait=phrase))
    return json.dumps(sortie)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cas", choices=VOLETS, action="append")
    parser.add_argument("--justificatifs", action="store_true", help="Afficher les extraits validés par affirmation")
    formats = parser.add_mutually_exclusive_group()
    formats.add_argument("--phrases", action="store_true", help="Reconstruire les extraits par identifiant de phrase")
    formats.add_argument("--comparer", action="store_true", help="Comparer les deux formats en alternant leur ordre")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--incident", choices=["corrige", "persistant"], help="Simuler une source inconnue")
    mode.add_argument("--envoyer", action="store_true", help="Appeler Groq, deux appels maximum par question")
    args = parser.parse_args()
    base, _ = preparer(lire("essais/cas_enrichissement_corpus.json")["COR-06"], "Titres adaptés")
    if args.envoyer:
        with (DONNEES.parent / ".streamlit/secrets.toml").open("rb") as fichier:
            cle = tomllib.load(fichier)["GROQ_API_KEY"]
    print("Groq réel" if args.envoyer else "Simulation locale")
    premier = True
    essais = []
    for i, ident in enumerate(args.cas or VOLETS):
        formats_cas = [bool(i % 2), not bool(i % 2)] if args.comparer else [args.phrases]
        essais.extend((ident, format_cas) for format_cas in formats_cas)
    for ident, phrases in essais:
        print("Identifiants de phrases" if phrases else "Recopie exacte")
        question = questions()[ident]
        print(f"\n{ident} · {question}", flush=True)
        rangs = classer(question, base, MULTI)
        appels = 0
        durees = []

        def generer(messages):
            nonlocal appels, premier
            appels += 1
            if args.envoyer:
                if not premier:
                    sleep(16)
                premier = False
                debut = perf_counter()
                try:
                    return generer_reponse_groq(messages, cle_api=cle, modele=MODELE) # type: ignore
                finally:
                    durees.append(perf_counter() - debut)
            sortie = json.loads(simuler(messages))
            if args.incident == "persistant" or (args.incident and appels == 1):
                incident = dict(phrases=["P0"]) if phrases else dict(source="inconnue", extrait="Test")
                sortie[next(iter(sortie))] = [dict(texte="Test", **incident)]
            return json.dumps(sortie)

        try:
            resultat = traiter(question, VOLETS[ident], rangs, generer, phrases=phrases)
        except (GenerationGroqInterrompue, ReponseGroqVide, GenerationIndisponible) as erreur:
            motif = getattr(erreur, "raison", type(erreur).__name__)
            print(f"Essai interrompu · {motif} · Appels {appels} · {sum(durees):.2f} s hors pauses")
            continue
        for erreur in resultat["erreurs"]: # type: ignore
            print("Rejet ·", erreur)
        print(f"{resultat['statut']} · Appels {resultat['appels']}")
        if durees:
            print("Durées Groq hors pauses · " + " + ".join(f"{d:.2f} s" for d in durees))
        print(resultat["reponse"])
        if args.justificatifs and resultat["volets"]:
            for cle_volet, faits in resultat["volets"].items(): # type: ignore
                for indice, fait in enumerate(faits, 1):
                    for preuve in fait.get("preuves", [fait]):
                        repere = f"{preuve['id']} · " if "id" in preuve else ""
                        print(f"  {cle_volet} {indice} · {repere}{preuve['source']} · {preuve['extrait']}")


if __name__ == "__main__":
    main()
