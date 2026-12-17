"""Compare les rangs documentaires sur un jeu de questions sans appel à Groq."""

import argparse
import json
from pathlib import Path

from nurtureai.assistant.corpus_documentaire import charger_corpus
from nurtureai.assistant.recherche_documentaire import (
    ponderer_resultats_lexicaux,
    rechercher_corpus,
)


DOSSIER_DONNEES = Path(__file__).resolve().parents[1] / "donnees"
LIMITE = 3


def main() -> None:
    """Affiche les rangs avec et sans filtre sur le jeu sélectionné."""
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--validation", action="store_true", help="Utiliser le second jeu, sans ajuster le seuil.")
    options = analyseur.parse_args()
    corpus = charger_corpus(DOSSIER_DONNEES / "application" / "corpus_medical.json")
    nom_cas = "cas_validation_lexicale.json" if options.validation else "cas_comparaison_lexicale.json"
    chemin_cas = DOSSIER_DONNEES / "essais" / nom_cas
    cas = json.loads(chemin_cas.read_text(encoding="utf-8"))

    couverts = 0
    hors_couverture = 0
    premiers = [0, 0, 0]
    dans_les_trois = [0, 0, 0]
    hors_avec_passages = [0, 0, 0]
    passages_hors_couverture = [0, 0, 0]
    print(f"Jeu : {nom_cas}")
    print("Cas                       Actuel       Pondéré       Filtré        Premier passage actuel → pondéré → filtré")
    for entree in cas:
        attendue = entree["attendu"]
        if attendue is None:
            hors_couverture += 1
        else:
            couverts += 1

        candidats = rechercher_corpus(entree["question"], corpus, limite=max(1, len(corpus)))
        question = entree["question"]
        classements = (
            candidats[:LIMITE],
            ponderer_resultats_lexicaux(candidats, question=question, seuil_relatif=0)[:LIMITE],
            ponderer_resultats_lexicaux(candidats, question=question)[:LIMITE],
        )
        colonnes = []
        tetes = []
        for index, resultats in enumerate(classements):
            ids = [resultat["passage"]["id"] for resultat in resultats]
            tetes.append(ids[0] if ids else "aucun")
            if attendue is None:
                hors_avec_passages[index] += bool(ids)
                passages_hors_couverture[index] += len(ids)
                colonnes.append(f"{len(ids)} extrait(s)")
            elif attendue in ids:
                rang = ids.index(attendue) + 1
                premiers[index] += rang == 1
                dans_les_trois[index] += 1
                colonnes.append(f"rang {rang}")
            else:
                colonnes.append("hors top 3")

        rangs = " ".join(f"{colonne:<13}" for colonne in colonnes)
        print(f"{entree['id']:<25} {rangs} {' → '.join(tetes)}")

    print()
    print(f"Cas documentés ({couverts}) · rang 1 : {premiers[0]} → {premiers[1]} → {premiers[2]}")
    print(f"Cas documentés ({couverts}) · dans les 3 : {dans_les_trois[0]} → {dans_les_trois[1]} → {dans_les_trois[2]}")
    print(f"Cas hors couverture ({hors_couverture}) · avec des extraits : {hors_avec_passages[0]} → {hors_avec_passages[1]} → {hors_avec_passages[2]}")
    print(f"Extraits retournés hors couverture : {passages_hors_couverture[0]} → {passages_hors_couverture[1]} → {passages_hors_couverture[2]}")


if __name__ == "__main__":
    main()
