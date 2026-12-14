"""Revoir les exemples localement ou mesurer les verdicts de Groq sur demande."""

import argparse
import tomllib
from collections import Counter
from statistics import median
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


def afficher_bilan(mesures):
    """Les appels sans verdict restent visibles et ne valent jamais acceptation."""
    comptes = Counter((attendu, obtenu) for _, attendu, obtenu, _ in mesures)
    durees = [delai for _, _, _, delai in mesures]
    accords = sum(comptes[v, v] for v in VERDICTS)
    echecs = sum(comptes[v, None] for v in VERDICTS)
    risques = [ident for ident, a, o, _ in mesures if a != "etayee" and o == "etayee"]
    negatifs = sum(a != "etayee" for _, a, _, _ in mesures)
    print(f"\nAccords {accords}/{len(mesures)} · Acceptations à tort {len(risques)} · Sans verdict {echecs}")
    print("Matrice de confusion · lignes attendues, colonnes obtenues")
    print(f"{'Attendu':<26}{'Étayée':>8}{'Contr.':>9}{'Insuff.':>9}{'Part.':>8}{'Sans':>8}")
    for attendu in VERDICTS:
        ligne = "".join(f"{comptes[attendu, v]:>{n}}" for v, n in zip((*VERDICTS, None), (8, 9, 9, 8, 8)))
        print(f"{LIBELLES[attendu]:<26}{ligne}")
    if negatifs:
        print(f"Acceptations injustifiées · {len(risques)} sur {negatifs}", *risques)
    print(f"Temps cumulé hors pauses · {sum(durees):.2f} s")
    print(f"Par appel · médiane {median(durees):.2f} s · min {min(durees):.2f} s · max {max(durees):.2f} s")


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

    mesures = []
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
            obtenu = None
            print("  Sans verdict ·", type(erreur).__name__)
        else:
            obtenu = resultat["verdict"]
            print("  Groq ·", LIBELLES[obtenu], "·", "accord" if obtenu == attendu else "écart")
            if args.details:
                print("  Motif ·", resultat["motif"])
        finally:
            delai = perf_counter() - debut
            mesures.append((ident, attendu, obtenu, delai))
            print(f"  Durée hors pause · {delai:.2f} s", flush=True)
    if args.envoyer:
        afficher_bilan(mesures)


if __name__ == "__main__":
    main()
