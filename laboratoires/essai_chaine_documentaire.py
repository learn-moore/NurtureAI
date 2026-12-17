"""Rejouer les six questions et des incidents contrôlés, en local par défaut."""

import argparse
import json
import tomllib
from time import sleep

from laboratoires.essai_groq_multithemes import MODELE
from laboratoires.essai_variantes_lexicales import DONNEES
from nurtureai.assistant.generation_groq import generer_reponse_groq

from laboratoires.decoupage_volets import decouper
from laboratoires.chaine_documentaire import executer
from laboratoires.essai_variantes_lexicales import lire, preparer
from laboratoires.essai_volets import VOLETS, questions, simuler
from nurtureai.assistant.assistant_documentaire import GenerationIndisponible

SCENARIOS = {
    "inversion": "CTX-21",
    "sms": "CTX-29",
    "ajout": "CTX-20",
    "correction": "PART-2",
    "citation": "PART-2",
    "panne": "CTX-20",
    "verdict-invalide": "PART-1",
}


def simulation(base, ident, scenario=None, *, groupe=False, automatique=False):
    """Injecter des incidents connus. Les verdicts simulés ne mesurent pas un LLM."""
    question = questions()[ident]
    volets = decouper(question) if automatique else VOLETS[ident]
    tentatives = controles = 0
    anomalies = {
        "inversion": ("sg", "Les SG débutent le premier jour des dernières règles.", "contradictoire"),
        "sms": ("sms", "Le service ne répond pas par SMS.", "information_insuffisante"),
        "ajout": ("guide", "Le guide aborde l’alimentation et existe en braille.", "partiellement_etayee"),
    }

    def generer(messages):
        nonlocal tentatives
        tentatives += 1
        sortie = json.loads(simuler(messages, cles=VOLETS[ident] if automatique else None))
        if scenario in anomalies:
            cle, texte, _ = anomalies[scenario]
            if scenario == "sms":
                sortie[cle] = [dict(texte=texte, phrases=["P1"])]
            else:
                sortie[cle][-1]["texte"] = texte
                if scenario == "inversion":
                    sortie[cle][-1]["phrases"] = ["P1", "P2"]
        if scenario == "citation" or (scenario == "correction" and tentatives == 1):
            sortie["numero"][0]["phrases"] = ["P0"]
        if not automatique:
            return json.dumps(sortie)
        # Les réponses fictives suivent l’ordre des demandes dans chaque question.
        cles = json.loads(messages[1]["content"])["volets"]
        return json.dumps(dict(zip(cles, sortie.values(), strict=True)))

    def juger(entree):
        verdict = "etayee"
        if scenario in anomalies and entree["affirmation"] == anomalies[scenario][1]:
            verdict = anomalies[scenario][2]
        return dict(verdict=verdict, motif="Verdict simulé")

    def verifier(messages):
        nonlocal controles
        controles += 1
        if scenario == "panne" and (groupe or controles == 2):
            raise GenerationIndisponible("Panne simulée")
        if scenario == "verdict-invalide":
            return "{}"
        donnees = json.loads(messages[1]["content"])
        if groupe:
            return json.dumps({k: juger(v) for k, v in reversed(donnees.items())})
        return json.dumps(juger(donnees))

    return executer(question, volets, base, generer, verifier, groupe=groupe)


def comparer(base, essais, *, automatique=False):
    print("Simulation locale · mêmes brouillons · verdicts prédéfinis")
    print("Cas et scénario             Individuel   Groupé   Restitution identique")
    totaux = [0, 0]
    for ident, scenario in essais:
        paire = [simulation(base, ident, scenario, groupe=g, automatique=automatique) for g in (False, True)]
        if paire[0]["avant"] != paire[1]["avant"]:
            raise ValueError("Brouillons différents, comparaison impossible.")
        nombres = [sum(map(len, r["mesures"].values())) for r in paire] # type: ignore
        meme = paire[0]["apres"] == paire[1]["apres"]
        titre = ident + " · " + (scenario or "normal")
        print(f"{titre:<28}{nombres[0]:>10}{nombres[1]:>9}   {'oui' if meme else 'NON'}")
        if not scenario:
            for i, n in enumerate(nombres):
                totaux[i] += n
    if totaux[0]:
        print(f"Appels hors incidents       {totaux[0]:>10}{totaux[1]:>9}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--cas", choices=VOLETS, action="append")
    mode.add_argument("--incident", choices=SCENARIOS)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--groupe", action="store_true", help="Un seul contrôle par réponse non vide")
    modes.add_argument("--comparer", action="store_true", help="Comparer les deux modes en simulation locale")
    parser.add_argument("--automatique", action="store_true", help="Déduire les volets du texte")
    parser.add_argument("--details", action="store_true")
    parser.add_argument("--envoyer", action="store_true", help="Groq réel, génération puis vérification")
    args = parser.parse_args(argv)
    if args.envoyer and args.incident:
        parser.error("Les incidents sont réservés aux simulations locales.")
    base, _ = preparer(lire("essais/cas_enrichissement_corpus.json")["COR-06"], "Titres adaptés")
    essais = [(ident, None) for ident in VOLETS] + [(ident, nom) for nom, ident in SCENARIOS.items()]
    if args.comparer:
        if args.envoyer:
            parser.error("Le comparatif des brouillons simulés reste local.")
        selection = [(i, s) for i, s in essais if (not args.cas or (i in args.cas and not s))
                     and (not args.incident or args.incident == s)]
        return comparer(base, selection, automatique=args.automatique)
    print("Vérification groupée" if args.groupe else "Vérification individuelle")
    quota = None
    if args.envoyer:
        essais = [(ident, None) for ident in VOLETS]
        with (DONNEES.parent / ".streamlit/secrets.toml").open("rb") as fichier:
            cle = tomllib.load(fichier)["GROQ_API_KEY"]
        print("Groq réel ·", MODELE)
        premier = True

        def espacer():
            nonlocal premier
            if not premier:
                sleep(16)
            premier = False

        def appeler(messages):
            nonlocal quota
            try:
                return generer_reponse_groq(messages, cle_api=cle, modele=MODELE)
            except GenerationIndisponible as erreur:
                cause = erreur.__context__
                if getattr(cause, "status_code", None) == 429:
                    quota = "Limite Groq atteinte (HTTP 429). Série interrompue."
                    entetes = getattr(getattr(cause, "response", None), "headers", {})
                    attente = entetes.get("retry-after", "")
                    if attente.isdecimal():
                        quota += f" Prochaine tentative dans {attente} s au minimum."
                raise
    else:
        print("Simulation locale · verdicts prédéfinis · aucun appel réseau")
    bilans = []
    print("Cas et scénario             Après contrôle            Gén.  Vérif.  Total")
    for ident, scenario in essais:
        if args.cas and (ident not in args.cas or scenario):
            continue
        if args.incident and args.incident != scenario:
            continue
        if args.envoyer:
            question = questions()[ident]
            volets = decouper(question) if args.automatique else VOLETS[ident]
            r = executer(question, volets, base, appeler, appeler, avant_appel=espacer, groupe=args.groupe) # type: ignore
            bilans.append(r)
        else:
            r = simulation(base, ident, scenario, groupe=args.groupe, automatique=args.automatique)
        g, v = (len(r["mesures"][k]) for k in ("generation", "verification")) # type: ignore
        titre = ident + " · " + (scenario or "normal")
        print(f"{titre:<28}{r['apres']['statut']:<26}{g:>4}{v:>8}{g+v:>7}") # type: ignore
        if args.envoyer:
            print(f"  Hors pauses · génération {sum(r['mesures']['generation']):.2f} s · " # type: ignore
                  f"vérification {sum(r['mesures']['verification']):.2f} s · total {r['duree']:.2f} s", flush=True) # type: ignore
        if args.details or args.cas or args.incident:
            print("\n  Question ·", questions()[ident])
            print("\n  Avant contrôle · brouillon fictif non validé")
            if r["avant"]:
                print(r["avant"]["reponse"]) # type: ignore
                for erreur in r["avant"]["erreurs"]: # type: ignore
                    print("  Rejet structurel ·", erreur)
                if args.envoyer:
                    for volet, faits in (r["avant"]["volets"] or {}).items(): # type: ignore
                        for i, fait in enumerate(faits, 1):
                            print(f"  {volet} {i} ·", *(p["extrait"] for p in fait["preuves"]))
            for c in r["controles"]: # type: ignore
                print(f"  {c['volet']} {c['position']} · {c['verdict']}") # type: ignore
                if args.envoyer:
                    print("   ", c["motif"]) # type: ignore
            if r["incident"]:
                print("  Interruption ·", r["incident"])
            print("\n  Après contrôle")
            print(r["apres"]["reponse"]) # type: ignore
            if not args.envoyer:
                print(f"  Durée locale simulée · {1000*r['duree']:.2f} ms\n") # type: ignore
        if quota:
            print(quota)
            break
    if bilans:
        for etape in ("generation", "verification"):
            appels = [d for bilan in bilans for d in bilan["mesures"][etape]]
            print(f"{etape} · {len(appels)} appels · {sum(appels):.2f} s hors pauses")
        print(f"Durée cumulée hors pauses · {sum(b['duree'] for b in bilans):.2f} s")


if __name__ == "__main__":
    main()
