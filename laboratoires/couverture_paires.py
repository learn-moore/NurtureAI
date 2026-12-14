"""Préparer localement les messages et confronter les extraits à la revue documentaire."""

import argparse
import hashlib
import json
from collections import Counter

from laboratoires.essai_variantes_lexicales import MULTI, classer, lire, preparer
from laboratoires.reponse_structuree import traiter
from laboratoires.validation_paires_volets import paires
from laboratoires.variantes_volets import variante

# Relecture des 17 passages, indépendamment de leur score lexical.
EMPREINTE = "fa87a2be7e998b212ef2d36ae93d55c5584177399865c4ee7c7a59477fe82cc8"
ABSENCES = {
    "P05": "Aucun prix, condition ou renvoi de page pour ce test non identifié.",
    "P07": "Aucun formulaire, liste de pièces ou mode d’envoi pour cette démarche.",
    "P09": "Aucun tableau, durée ou coût des consultations.",
    "P10": "La rubrique du carnet et les limites des listes ne précisent ni le chapitre commun ni les signes demandés.",
    "P12": "Aucun contact ou procédé pour déplacer cette visite.",
    "P13": "Aucune localisation ou permanence du bureau.",
    "P14": "Aucune durée ni règle de réservation du cours.",
    "P18": "Aucun dépliant, lieu ou délai de dépôt pour cette demande.",
    "P20": "Aucun motif d’annulation ni date de remplacement.",
    "P23": "Aucune fiche avec ces modalités, signature ou destination.",
}
TABAC = "habitudes_tabac_aide_distance"
CARNET = "alerte_carnet_maternite_ressource"
# Chaque contrôle indique les preuves attendues par demande, jamais dans le message.
CONTROLES = {
    "T01": ("Tabac info service, on appelle quel numéro", "on paie combien pour le service",
            TABAC, ("39 89", "service est gratuit")),
    "T02": ("Tabac info service, on appelle quel numéro", "ça ouvre à quelle heure le dimanche",
            TABAC, ("39 89", None)),
    "T03": ("Le carnet de maternité, c’est quel modèle", "on trouve les signes d’alerte à quelle page",
            CARNET, ("Cerfa 17595*01", "page imprimée 28")),
    "T04": ("Le carnet de maternité, c’est quel modèle", "on le commande à quel prix",
            CARNET, ("Cerfa 17595*01", None)),
}


def corpus():
    base, _ = preparer(lire("essais/cas_enrichissement_corpus.json")["COR-06"], "Titres adaptés")
    contenu = sorted((p["id"], p["content"]) for p in base)
    if hashlib.sha256(json.dumps(contenu).encode()).hexdigest() != EMPREINTE:
        raise ValueError("Corpus modifié, refaire la revue documentaire.")
    return base


def questions():
    jeu = paires()
    for ident, motif in ABSENCES.items():
        for lettre, (question, *attendus) in zip("AB", jeu[ident], strict=True):
            yield ident + lettre, question, attendus, motif
    for ident, (a, b, _, _) in CONTROLES.items():
        yield ident, f"{a} et {b} ?", [a, b], "Contrôle supplémentaire"


def preparer_essai(base, ident, question, attendus):
    rangs = classer(question, base, MULTI)
    manuel = {f"V{i}": t for i, t in enumerate(attendus, 1)}
    auto = variante(question, contexte=True, implicite=True, enumeration=True,
                    action=True, nominal=True, oral=True)
    messages = []

    def capturer(requete):
        messages.append(requete)
        return json.dumps({cle: [] for cle in json.loads(requete[1]["content"])["volets"]})

    for decoupage in (manuel, auto):
        traiter(question, decoupage, rangs, capturer, phrases=True)
    documents = []
    if messages:
        a, b = messages
        gauche, droite = (json.loads(m[1]["content"]) for m in messages)
        if (gauche.pop("volets") != manuel or droite.pop("volets") != auto
                or gauche != droite or a[0] != b[0]):
            raise ValueError("Comparaison impossible, contexte ou consigne différents.")
        documents = gauche["documents"]
    preuves = [None] * len(manuel)
    if ident in CONTROLES:
        _, _, source, reperes = CONTROLES[ident]
        phrases = next((d["phrases"] for d in documents if d["id"] == source), {})
        for i, repere in enumerate(reperes):
            if repere:
                preuves[i] = next((k for k, texte in phrases.items() if repere in texte), None)
                if not preuves[i]:
                    raise ValueError(f"{ident} · preuve attendue absente du contexte")
    statut = ("sans contexte" if not documents else "complète" if all(preuves)
              else "partielle" if any(preuves) else "abstention")
    return manuel, auto, documents, preuves, statut, messages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cas", choices=[k for k, *_ in questions()])
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    base = corpus()
    compte = Counter()
    print("Revue locale · aucune génération réelle · A = annoté, B = automatique")
    print("Cas     Volets A/B   Extraits   Attendu         Comparaison")
    for ident, q, attendus, motif in questions():
        if args.cas and args.cas != ident:
            continue
        if ident == "T01":
            print("\nContrôles supplémentaires hors des dix paires")
        a, b, docs, preuves, statut, _ = preparer_essai(base, ident, q, attendus)
        comparaison = "aucun envoi" if not docs else "identique" if a == b else "distincte"
        compte[comparaison] += 1
        print(f"{ident:<8}{len(a):>4}/{len(b):<5}{len(docs):>6}     {statut:<16}{comparaison}")
        if args.details or args.cas:
            print("  Question ·", q)
            print("  Annoté   ·", " | ".join(a.values()))
            print("  Auto     ·", " | ".join(b.values()))
            print("  Revue    ·", motif)
            print("  Preuves par demande annotée ·", " | ".join(p or "absente" for p in preuves))
            for doc in docs:
                print("  ", doc["id"])
                for cle, texte in doc["phrases"].items():
                    print("    ", cle, texte)
            print()
    print("\nComparaisons distinctes avec extraits ·", compte["distincte"])


if __name__ == "__main__":
    main()
