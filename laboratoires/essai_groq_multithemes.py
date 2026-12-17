"""Comparer les contextes de six questions fictives. Aperçu local par défaut."""

import argparse
import json
import tomllib
from time import sleep

from laboratoires.essai_variantes_lexicales import DONNEES, MULTI, classer, lire, preparer
from nurtureai.assistant.assistant_documentaire import GenerationIndisponible, ReponseInvalide, preparer_reponse
from nurtureai.assistant.citations_documentaires import CitationInconnue
from nurtureai.assistant.generation_groq import generer_reponse_groq
from nurtureai.assistant.messages_assistant import preparer_messages

MODELE = "openai/gpt-oss-20b"


VERIFICATION = """
Avant de rédiger, identifie seulement les demandes explicites de la question. Un sujet cité pour situer une demande ne constitue pas un volet autonome. Si la seule précision demandée manque, retourne uniquement {"type":"information_insuffisante"}, sans proposer une information voisine ou une autre modalité. L’absence de mention ne prouve pas une réponse négative.

Pour plusieurs demandes, traite séparément celles qui sont documentées et signale brièvement les précisions manquantes. Conserve une explication naturelle et proportionnée. Pour chaque notion, rattache explicitement son nom, son sigle, son repère de départ et ses limites au bon passage. Ne permute pas les définitions et ne transforme pas une approximation en certitude.

Relis silencieusement les phrases ensemble. Corrige toute contradiction ou attribution ambiguë avant de répondre. Place chaque identifiant exact dans ses propres crochets après l’affirmation correspondante. Ne montre pas ces vérifications et conserve le format JSON demandé.
""".strip()


def renforcer(messages):
    systeme, contexte = messages
    return ({**systeme, "content": systeme["content"] + "\n\n" + VERIFICATION}, contexte)


def comparer_consignes(question, base):
    rangs = classer(question, base, MULTI)
    messages = preparer_messages(question, rangs, mode="medical_souple")
    if not messages:
        raise ValueError("Aucun contexte disponible")
    yield "Souple", rangs, messages
    yield "Renforcée", rangs, renforcer(messages)


def questions():
    ctx = {c["id"]: c["question"] for c in lire("essais/cas_validation_contexte.json")}
    return {
        **{k: ctx[k] for k in ("CTX-20", "CTX-21", "CTX-28", "CTX-29")},
        "PART-1": "Quelle différence entre SA et SG, et à quelle date cette convention a-t-elle été adoptée en France ?",
        "PART-2": "Quel numéro appeler pour joindre Tabac info service et quels sont ses horaires le dimanche ?",
    }


def paire(question, base):
    consigne = None
    for nom, regles in (("Actuel", set()), ("Volets", MULTI)):
        rangs = classer(question, base, regles)
        messages = preparer_messages(question, rangs, mode="medical_souple")
        if not messages:
            raise ValueError("Aucun contexte disponible")
        if consigne is not None and messages[0] != consigne:
            raise ValueError("Consignes différentes")
        consigne = messages[0]
        yield nom, rangs, messages


CAS_STABILITE = ("CTX-21", "CTX-29", "PART-1", "PART-2")


def programme(selection, stabilite):
    """Alterner la première consigne entre questions et entre tours."""
    for tour in range(3 if stabilite else 1):
        for index, ident in enumerate(selection):
            yield tour + 1, ident, stabilite and (tour + index) % 2 == 1


def main():
    cas = questions()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cas", choices=cas, action="append")
    parser.add_argument("--stabilite", action="store_true", help="Trois tours alternés des deux consignes sur les quatre cas sensibles")
    parser.add_argument("--consignes", action="store_true", help="Comparer les consignes sur les mêmes extraits par volets")
    parser.add_argument("--envoyer", action="store_true", help="Transmettre les essais sélectionnés à Groq")
    args = parser.parse_args()
    if args.stabilite:
        if args.cas and not set(args.cas).issubset(CAS_STABILITE):
            parser.error("Cas de stabilité disponibles " + ", ".join(CAS_STABILITE))
        args.consignes = True
    base, _ = preparer(lire("essais/cas_enrichissement_corpus.json")["COR-06"], "Titres adaptés")
    if args.envoyer:
        with (DONNEES.parent / ".streamlit/secrets.toml").open("rb") as fichier:
            cle = tomllib.load(fichier)["GROQ_API_KEY"]
    comparer = comparer_consignes if args.consignes else paire
    if args.consignes and not args.envoyer:
        print("Ajout à la consigne souple", VERIFICATION, sep="\n")
    premier = True
    selection = args.cas or (CAS_STABILITE if args.stabilite else cas)
    for tour, ident, inverser in programme(selection, args.stabilite):
        if args.stabilite:
            print(f"Tour {tour}/3", end=" · ")
        question = cas[ident]
        print(ident, question)
        essais = list(comparer(question, base))
        if inverser:
            essais.reverse()
        for nom, rangs, messages in essais:
            documents = json.loads(messages[1]["content"])["documents"]
            print(nom, ", ".join(d["id"] for d in documents), flush=True)
            if not args.envoyer:
                for d in documents:
                    print(d["content"])
                continue

            def generer(envoi):
                if nom == "Renforcée":
                    envoi = renforcer(envoi)
                if envoi != messages:
                    raise ValueError("L’envoi diffère de l’aperçu")
                return generer_reponse_groq(envoi, cle_api=cle, modele=MODELE) # type: ignore

            if not premier:
                sleep(16)
            premier = False
            for tentative in range(2):
                try:
                    resultat = preparer_reponse(question, rangs, generer=generer, mode="medical_souple")
                except CitationInconnue:
                    print("Citation non reconnue, réponse écartée.")
                    break
                except ReponseInvalide:
                    print("Format de réponse invalide.")
                    break
                except GenerationIndisponible:
                    if tentative:
                        print("Groq indisponible après deux tentatives.")
                        break
                    print("Groq indisponible, nouvelle tentative dans une minute.", flush=True)
                    sleep(60)
                else:
                    print(resultat["statut"], resultat["reponse"], flush=True)
                    break



if __name__ == "__main__":
    main()
