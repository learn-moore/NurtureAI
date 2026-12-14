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


CONTEXTES = {
    "Précédent": REGLES["Ensemble"],
    "Contexte": REGLES["Ensemble"] | {"contexte"},
    "Thèmes": REGLES["Ensemble"] | {"themes"},
    "Combiné": REGLES["Ensemble"] | {"contexte", "themes"},
}

# Repères lexicaux communs aux questions et aux passages, sans consulter les cibles.
FAMILLES = (
    "tabac tabagique tabagisme fumer cigarette cigarettes",
    "alcool alcoolique alcoolisation",
    "medicament medicaments traitement traitements automedication",
    "alerte alertes symptome symptomes carnet cerfa",
    "sa sg amenorrhee fecondation",
    "aliment aliments alimentaire alimentaires cuisson repas hygiene laver legumes",
    "refrigerateur refrigerer refrigeration frigo dlc restes congelateur decongeler",
    "preconceptionnel preconceptionnelle antecedents concevoir",
)


def contextualiser(question):
    # Ne retirer que le sens explicité localement, pour préserver les questions mixtes.
    question = re.sub(r"\bsoci[eé]t[eé]\s+anonyme\s*\(\s*sa\s*\)", "société anonyme",
                      question, flags=re.I)
    question = re.sub(r"\b(en|vers|aux|des)\s+(sa|sg)\b",
                      lambda m: m[1] + " " + m[2].upper(), question, flags=re.I)
    question = re.sub(r"(\d+\s*)sa\b", r"\1SA", question, flags=re.I)
    question = re.sub(r"\bsa(?=\s+(?:ou|et|en|vers)\s+sg\b)", "SA", question, flags=re.I)
    # Garder le possessif distinct même si SG apparaît ailleurs.
    return re.sub(r"\b(?:sa|Sa)\s+(?=(?:date|grossesse|sage|consultation|carte|durée|santé)\b)", "", question)


MULTI = CONTEXTES["Combiné"] | {"extensions", "volets"}
EXTENSIONS = (
    "fumeur fumeurs fumeuse fumeuses tabagiques",
    "alcools alcooliques",
    "medicamenteux medicamenteuse medicamenteuses",
    "inquietude inquietudes",
    "semaines datation",
    "alimentation nutrition nutritionnel nutritionnelle",
    "refrigeres refrigere refrigerer decongelation",
    "preconceptionnels preconceptionnelles",
)


def volets(question):
    """Séparer uniquement les propositions qui portent des indices thématiques distincts."""
    morceaux = re.split(r"\s+(?:et(?: aussi)?|puis)\s+|[;?]\s*", contextualiser(question), flags=re.I)
    retenus = []
    vus = set()
    for morceau in morceaux:
        indices = familles(normaliser(morceau, {"sigles"}, set()), True)
        if indices - vus:
            retenus.append(morceau)
            vus.update(indices)
    return retenus if len(retenus) > 1 else []


def diversifier(question, base, regles):
    """Conserver la tête globale, puis les meilleurs résultats locaux distincts."""
    simples = regles - {"volets"}
    globaux = classer(question, base, simples)
    choix = {r["passage"]["id"]: r for r in globaux[:1]}
    for volet in volets(question):
        if len(choix) == 3:
            break
        locaux = classer(volet, base, simples)
        if locaux:
            premier = locaux[0]
            choix.setdefault(premier["passage"]["id"], dict(premier, volet=volet))
    for r in globaux:
        choix.setdefault(r["passage"]["id"], r)
    return tuple(choix.values())[:3]


def familles(texte, enrichies=False):
    mots = extraire_mots_recherche(texte)
    groupes = [a + " " + b for a, b in zip(FAMILLES, EXTENSIONS, strict=True)] if enrichies else FAMILLES
    return {i for i, groupe in enumerate(groupes) if mots.intersection(groupe.split())}


def ponderer_themes(question, resultats, enrichies=False):
    reperes = familles(question, enrichies)
    entreprise = re.search(r"\bsoci[eé]t[eé]\s+anonyme\b", question, re.I)
    for r in resultats:
        p = r["passage"]
        if entreprise and set(r["mots_communs"]) <= FAIBLES | {"date", "creation"}:
            r["score"] = 0
            continue
        if not reperes:
            continue
        accords = familles(p["title"] + " " + p["content"], enrichies)
        if p["topic"] == "conception":
            accords.update(familles("concevoir"))
        if not reperes.intersection(accords):
            r["score"] *= 0.20
    return sorted(resultats, key=lambda r: r["score"], reverse=True)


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
    if "volets" in regles:
        return diversifier(question, base, regles)
    if not regles:
        return rechercher_classement_filtre(question, base)
    if "contexte" in regles:
        question = contextualiser(question)
    if "themes" in regles:
        question = re.sub(r"\b(?:tabagiques?|tabagisme)\b", "tabac", question, flags=re.I)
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
    if "themes" in regles:
        resultats = ponderer_themes(q, resultats, "extensions" in regles)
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


def jeu_independant(base, historiques, fichier="essais/cas_independants_lexicaux.json"):
    """Traduire les thèmes admis en exclusions avant toute mesure."""
    cas = lire(fichier)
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
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--validation-contexte", action="store_true", help="Tester les règles figées sur les 30 nouvelles questions CTX")
    mode.add_argument("--multi", action="store_true", help="Comparer la recherche par volet sur 120 questions")
    mode.add_argument("--contexte", action="store_true", help="Comparer les variantes contextuelles sur 90 questions")
    mode.add_argument("--independant", action="store_true", help="Évaluer les 30 questions indépendantes de COR-06")
    parser.add_argument("--cas", help="Détail des mots communs pour une question")
    args = parser.parse_args()
    lot = lots[args.lot]
    variantes = ["Simulation", *lot.get("variantes", {})]
    nom = args.variante or variantes[-1]
    if nom not in variantes:
        parser.error("Configurations disponibles " + ", ".join(variantes))
    base, cas = preparer(lot, nom)
    variantes_test = REGLES
    finale = "Ensemble"
    if args.multi or args.contexte or args.validation_contexte:
        if args.lot != "COR-06":
            parser.error("Le comparatif contextuel utilise le lot COR-06.")
        cas = cas + jeu_independant(base, cas)
        if args.validation_contexte:
            cas = jeu_independant(base, cas, "essais/cas_validation_contexte.json")
            print("Validation indépendante · CTX")
        variantes_test = {"Actuel": set(), **CONTEXTES}
        finale = "Combiné"
        if args.multi:
            cas += jeu_independant(base, cas, "essais/cas_validation_contexte.json")
            combine = CONTEXTES["Combiné"]
            finale = "Volets"
            variantes_test = {"Actuel": set(), "Combiné": combine, "Familles": combine | {"extensions"},
                              finale: MULTI}
            texte("Combiné = référence du laboratoire. Familles élargit le vocabulaire. Volets diversifie la sélection.")
    if args.independant:
        if args.lot != "COR-06":
            parser.error("Le jeu indépendant est associé au lot COR-06.")
        cas = jeu_independant(base, cas)
        print("Jeu indépendant · Les passages hors des thèmes admis sont des intrus.")
    print(f"{args.lot} · {nom} · {len(cas)} questions")
    if args.contexte or args.validation_contexte:
        texte("Précédent = trois règles lexicales. Contexte et Thèmes ajoutent chacun une amélioration à cette référence. Combiné applique les deux.")
    if args.cas:
        cas = [c for c in cas if c["id"] == args.cas]
        if not cas:
            parser.error("Question inconnue")
        texte(cas[0]["question"])
        for label, regles in variantes_test.items():
            print(label)
            resultats = classer(cas[0]["question"], base, regles)
            if not resultats:
                print("  Aucun passage")
            for i, r in enumerate(resultats, 1):
                texte(f"{i}. {r['passage']['title']}", "  ")
                texte(", ".join(r["mots_communs"]), "     ")
                if "volet" in r:
                    texte("Volet · " + r["volet"], "     ")
        return
    rapports = {k: mesurer(cas, base, v) for k, v in variantes_test.items()}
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
    if args.contexte or args.validation_contexte:
        perdus = [k for k, r in rapports["Précédent"].items()
                  if r["trouves"] - rapports[finale][k]["trouves"]]
        texte("Pertes du combiné face au précédent · " + (", ".join(perdus) or "aucune"))
    if args.multi:
        doubles = [c["id"] for c in cas if isinstance(c["attendu"], list) and len(c["attendu"]) > 1]
        for nom, lignes in rapports.items():
            total = sum(lignes[k]["complet"] for k in doubles)
            texte(f"{nom} · Questions à plusieurs cibles complètes {total}/{len(doubles)}")
        pertes = [k for k, r in rapports["Combiné"].items() if r["trouves"] - rapports[finale][k]["trouves"]]
        texte("Pertes face au combiné · " + (", ".join(pertes) or "aucune"))
    if args.validation_contexte:
        print("\nQuestions complètes par groupe     Actuel   Précédent   Combiné")
        for groupe, debut in (("Formulations naturelles", 1), ("Ambiguïtés", 9), ("Deux cibles", 17)):
            ids = [f"CTX-{i:02}" for i in range(debut, debut + 8)]
            nombres = [sum(rapports[nom][k]["complet"] for k in ids)
                       for nom in ("Actuel", "Précédent", finale)]
            print(f"{groupe:<32}{nombres[0]:>6}/8{nombres[1]:>10}/8{nombres[2]:>8}/8")
        for c in cas:
            if isinstance(c["attendu"], list):
                absents = set(c["attendu"]) - rapports[finale][c["id"]]["trouves"]
                for passage in base:
                    if passage["id"] in absents:
                        texte(f"{c['id']} · Passage manquant · {passage['title']}")
        print()
    texte("* Questions hors couverture qui remontent au moins un extrait.")
    texte("Intrus · Questions avec au moins un passage explicitement indésirable.")
    print(f"\n{finale} comparé au classement actuel")
    restants = [k for k, r in rapports[finale].items() if r["intrus"]]
    if restants:
        texte("Intrus restants · " + ", ".join(restants))
    for critere, label in (("complet", "Tous les attendus"), ("premier", "Attendu en tête"),
                           ("intrus", "Intrus"), ("hors", "Extraits hors couverture")):
        for valeur, sens in ((True, "apparition"), (False, "disparition")):
            ids = [k for k, r in rapports[finale].items()
                   if r[critere] == valeur and reference[k][critere] != valeur]
            if ids:
                texte(f"{label} · {sens} · " + ", ".join(ids))


if __name__ == "__main__":
    main()
