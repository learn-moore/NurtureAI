"""Rejouer les six questions et des incidents contrôlés, exclusivement en local."""

import argparse
import json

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


def simulation(base, ident, scenario=None):
    """Injecter des incidents connus. Les verdicts simulés ne mesurent pas un LLM."""
    tentatives = controles = 0
    anomalies = {
        "inversion": ("sg", "Les SG débutent le premier jour des dernières règles.", "contradictoire"),
        "sms": ("sms", "Le service ne répond pas par SMS.", "information_insuffisante"),
        "ajout": ("guide", "Le guide aborde l’alimentation et existe en braille.", "partiellement_etayee"),
    }

    def generer(messages):
        nonlocal tentatives
        tentatives += 1
        sortie = json.loads(simuler(messages))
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
        return json.dumps(sortie)

    def verifier(messages):
        nonlocal controles
        controles += 1
        if scenario == "panne" and controles == 2:
            raise GenerationIndisponible("Panne simulée")
        if scenario == "verdict-invalide":
            return "{}"
        affirmation = json.loads(messages[1]["content"])["affirmation"]
        verdict = "etayee"
        if scenario in anomalies and affirmation == anomalies[scenario][1]:
            verdict = anomalies[scenario][2]
        return json.dumps(dict(verdict=verdict, motif="Verdict simulé"))

    return executer(questions()[ident], VOLETS[ident], base, generer, verifier)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--cas", choices=VOLETS)
    mode.add_argument("--incident", choices=SCENARIOS)
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    base, _ = preparer(lire("essais/cas_enrichissement_corpus.json")["COR-06"], "Titres adaptés")
    essais = [(ident, None) for ident in VOLETS] + [(ident, nom) for nom, ident in SCENARIOS.items()]
    print("Simulation locale · verdicts prédéfinis · aucun appel réseau")
    print("Cas et scénario             Après contrôle            Gén.  Vérif.  Total")
    for ident, scenario in essais:
        if args.cas and (ident != args.cas or scenario):
            continue
        if args.incident and args.incident != scenario:
            continue
        r = simulation(base, ident, scenario)
        g, v = (len(r["mesures"][k]) for k in ("generation", "verification"))
        titre = ident + " · " + (scenario or "normal")
        print(f"{titre:<28}{r['apres']['statut']:<26}{g:>4}{v:>8}{g+v:>7}")
        if args.details or args.cas or args.incident:
            print("\n  Question ·", questions()[ident])
            print("\n  Avant contrôle · brouillon fictif non validé")
            if r["avant"]:
                print(r["avant"]["reponse"])
                for erreur in r["avant"]["erreurs"]:
                    print("  Rejet structurel ·", erreur)
            for c in r["controles"]:
                print(f"  {c['volet']} {c['position']} · {c['verdict']}")
            if r["incident"]:
                print("  Interruption ·", r["incident"])
            print("\n  Après contrôle")
            print(r["apres"]["reponse"])
            print(f"  Durée locale simulée · {1000*r['duree']:.2f} ms\n")


if __name__ == "__main__":
    main()
