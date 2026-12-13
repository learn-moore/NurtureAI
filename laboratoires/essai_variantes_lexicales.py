"""Comparer des règles lexicales sur une même base documentaire simulée."""

import argparse
import re
from collections import Counter
from math import log1p

from laboratoires.essai_enrichissement_corpus import DONNEES, configurations, lire, texte
from nurtureai.assistant.corpus_documentaire import charger_corpus, valider_corpus
from nurtureai.assistant.recherche_documentaire import (
    extraire_mots_recherche, ponderer_resultats_lexicaux, rechercher_classement_filtre, rechercher_corpus,
)

REGLES = {
    "Actuel": set(),
    "Formes": {"formes"},
    "Sigles": {"sigles"},
    "Poids": {"poids"},
    "Ensemble": {"formes", "sigles", "poids"},
}
FAIBLES = set("temps combien quel quelle comment quand pendant peut peuvent permet deux son ses il elle".split())


def normaliser(texte, regles, vocabulaire):
    if "sigles" in regles:
        # Conserver le sigle isolé, en majuscules ou accompagné d’un indice de datation.
        contexte = re.search(r"\b(?:sg|semaines?|aménorrhée|sigle)\b|\d+\s*sa\b", texte, re.I)
        if not contexte and texte.strip(" .?!").lower() != "sa":
            texte = re.sub(r"\b(?:sa|Sa)\b", " ", texte)
        texte = re.sub(r"(\d)(sa|sg)\b", r"\1 \2", texte, flags=re.I)
    if "formes" in regles:
        # Approximation limitée aux infinitifs et participes réguliers du premier groupe.
        def infinitif(match):
            verbe = match[1] + "er"
            return verbe if verbe.casefold() in vocabulaire else match[0]

        texte = re.sub(r"\b([a-zà-ÿ]{4,})ée?s?\b", infinitif, texte, flags=re.I)
    return texte


def classer(question, base, regles):
    if not regles:
        return rechercher_classement_filtre(question, base)
    vocabulaire = set()
    if "formes" in regles:
        # Exiger un infinitif attesté et limiter le vocabulaire aux passages admissibles.
        for p in ({"title": "", "content": question}, *base):
            if p.get("id") and (p["editorial_status"], p["reuse_status"], p["usage"]) != ("approved", "approved", "rag"):
                continue
            vocabulaire.update(re.findall(r"\b\w+er\b", (p["title"] + " " + p["content"]).casefold()))
    q = normaliser(question, regles, vocabulaire)
    corpus = tuple(dict(p, title=normaliser(p["title"], regles, vocabulaire),
                        content=normaliser(p["content"], regles, vocabulaire)) for p in base)
    bruts = rechercher_corpus(q, corpus, limite=len(corpus))
    resultats = ponderer_resultats_lexicaux(bruts, question=q, seuil_relatif=0)
    if "poids" in regles:
        frequences = Counter(m for r in resultats for m in r["mots_communs"])
        for r in resultats:
            titre = extraire_mots_recherche(r["passage"]["title"])
            # Retirer 85 % de la seule contribution des mots faibles.
            faibles = FAIBLES.intersection(r["mots_communs"])
            if len(faibles) == len(r["mots_communs"]):
                r["score"] = 0
                continue
            for mot in sorted(faibles):
                freq = frequences[mot]
                poids = log1p((len(bruts) - freq + 0.5) / (freq + 0.5))
                r["score"] -= 0.85 * poids * (1.3 if mot in titre else 1)
        resultats = sorted(resultats, key=lambda r: r["score"], reverse=True)
    seuil = 0.25 * resultats[0]["score"] if resultats else 0
    originaux = {p["id"]: p for p in base}
    return tuple(dict(r, passage=originaux[r["passage"]["id"]]) for r in resultats
                 if r["score"] and r["score"] >= seuil)[:3]


def preparer(lot, variante):
    actif = charger_corpus(DONNEES / "application/corpus_medical.json")
    candidats = valider_corpus(lire("candidats/passages_candidats.json"))
    bases = configurations(actif, {p["id"]: p for p in candidats}, lot)
    cas = list(lot["cas"])
    for c in lot.get("validation", []):
        cas.append(dict(c, indesirables=lot.get("indesirables_validation", []) + c.get("indesirables", [])))
    for jeu in ("comparaison", "validation"):
        for c in lire(f"essais/cas_{jeu}_lexicale.json"):
            cible = lot.get("transitions", {}).get(c["id"], c["attendu"])
            cas.append(dict(c, attendu=cible))
    return bases[variante], cas


def mesurer(cas, base, regles):
    lignes = {}
    for c in cas:
        cible = c["attendu"]
        attendus = set(cible if isinstance(cible, list) else [cible]) if cible else set()
        resultats = classer(c["question"], base, regles)
        ids = [r["passage"]["id"] for r in resultats]
        lignes[c["id"]] = dict(
            trouves=attendus.intersection(ids), complet=bool(attendus) and attendus.issubset(ids),
            premier=bool(ids and ids[0] in attendus), intrus=bool(set(c.get("indesirables", [])) & set(ids)),
            hors=not attendus and bool(ids), resultats=resultats,
        )
    return lignes


def jeu_independant(base, historiques):
    """Traduire les thèmes admis en exclusions avant toute mesure."""
    cas = lire("essais/cas_independants_lexicaux.json")
    questions = {c["question"].strip().casefold() for c in historiques}
    identifiants = {c["id"] for c in historiques}
    themes = {p["topic"] for p in base}
    jeu = []
    for c in cas:
        question = c["question"].strip().casefold()
        if question in questions or c["id"] in identifiants:
            raise ValueError(f"Doublon dans le jeu indépendant {c['id']}")
        questions.add(question)
        identifiants.add(c["id"])
        admis = {p["id"] for p in base if p["topic"] in c["themes"]}
        cible = c["attendu"]
        attendus = set(cible if isinstance(cible, list) else [cible]) if cible else set()
        if set(c["themes"]) - themes or attendus - admis:
            raise ValueError(f"Thème ou cible incompatible avec la base pour {c['id']}")
        jeu.append(dict(c, indesirables=[p["id"] for p in base if p["id"] not in admis]))
    return jeu


def main():
    lots = lire("essais/cas_enrichissement_corpus.json")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lot", choices=lots, default="COR-06")
    parser.add_argument("--variante", help="Configuration simulée à comparer")
    parser.add_argument("--independant", action="store_true", help="Évaluer les 30 questions indépendantes de COR-06")
    parser.add_argument("--cas", help="Détail des mots communs pour une question")
    args = parser.parse_args()
    lot = lots[args.lot]
    variantes = ["Simulation", *lot.get("variantes", {})]
    nom = args.variante or variantes[-1]
    if nom not in variantes:
        parser.error("Configurations disponibles " + ", ".join(variantes))
    base, cas = preparer(lot, nom)
    if args.independant:
        if args.lot != "COR-06":
            parser.error("Le jeu indépendant est associé au lot COR-06.")
        cas = jeu_independant(base, cas)
        print("Jeu indépendant · Les passages hors des thèmes admis sont des intrus.")
    print(f"{args.lot} · {nom} · {len(cas)} questions")
    if args.cas:
        cas = [c for c in cas if c["id"] == args.cas]
        if not cas:
            parser.error("Question inconnue")
        texte(cas[0]["question"])
        for label, regles in REGLES.items():
            print(label)
            resultats = classer(cas[0]["question"], base, regles)
            if not resultats:
                print("  Aucun passage")
            for i, r in enumerate(resultats, 1):
                texte(f"{i}. {r['passage']['title']}", "  ")
                texte(", ".join(r["mots_communs"]), "     ")
        return
    rapports = {k: mesurer(cas, base, v) for k, v in REGLES.items()}
    reference = rapports["Actuel"]
    n = sum(bool(c["attendu"]) for c in cas)
    print(f"{n} questions avec cible · {len(cas)-n} hors couverture")
    print("Règle       Complets   Rang 1   Intrus   Hors couverture*   Pertes")
    for label, lignes in rapports.items():
        totaux = [sum(r[k] for r in lignes.values()) for k in ("complet", "premier", "intrus", "hors")]
        pertes = [k for k, r in lignes.items() if reference[k]["trouves"] - r["trouves"]]
        print(f"{label:<12}{totaux[0]:>7}{totaux[1]:>9}{totaux[2]:>9}{totaux[3]:>19}{len(pertes):>9}")
        if pertes:
            texte("Passage attendu perdu · " + ", ".join(pertes), "  ")
    texte("* Questions hors couverture qui remontent au moins un extrait.")
    texte("Intrus · Questions avec au moins un passage explicitement indésirable.")
    print("\nEnsemble comparé au classement actuel")
    restants = [k for k, r in rapports["Ensemble"].items() if r["intrus"]]
    if restants:
        texte("Intrus restants · " + ", ".join(restants))
    for critere, label in (("complet", "Tous les attendus"), ("premier", "Attendu en tête"),
                           ("intrus", "Intrus"), ("hors", "Extraits hors couverture")):
        for valeur, sens in ((True, "apparition"), (False, "disparition")):
            ids = [k for k, r in rapports["Ensemble"].items()
                   if r[critere] == valeur and reference[k][critere] != valeur]
            if ids:
                texte(f"{label} · {sens} · " + ", ".join(ids))


if __name__ == "__main__":
    main()
