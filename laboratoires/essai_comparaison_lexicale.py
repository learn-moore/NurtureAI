"""Compare les rangs documentaires sur un jeu de questions sans appel à Groq."""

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
    """Affiche les rangs et les premiers passages des deux classements pour chaque cas."""
    corpus = charger_corpus(DOSSIER_DONNEES / "application" / "corpus_medical.json")
    chemin_cas = DOSSIER_DONNEES / "essais" / "cas_comparaison_lexicale.json"
    cas = json.loads(chemin_cas.read_text(encoding="utf-8"))

    couverts = 0
    hors_couverture = 0
    premiers = [0, 0]
    dans_les_trois = [0, 0]
    hors_avec_passages = [0, 0]
    passages_hors_couverture = [0, 0]
    print("Cas                       Actuel     Pondéré    Premier passage actuel → pondéré")
    for entree in cas:
        attendue = entree["attendu"]
        if attendue is None:
            hors_couverture += 1
        else:
            couverts += 1

        candidats = rechercher_corpus(entree["question"], corpus, limite=max(1, len(corpus)))
        classements = candidats[:LIMITE], ponderer_resultats_lexicaux(candidats, question=entree["question"])[:LIMITE]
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

        print(f"{entree['id']:<25} {colonnes[0]:<12} {colonnes[1]:<12} {tetes[0]} → {tetes[1]}")

    print()
    print(f"Cas documentés ({couverts}) · rang 1 : {premiers[0]} → {premiers[1]}")
    print(f"Cas documentés ({couverts}) · dans les 3 : {dans_les_trois[0]} → {dans_les_trois[1]}")
    print(f"Cas hors couverture ({hors_couverture}) · avec des extraits : {hors_avec_passages[0]} → {hors_avec_passages[1]}")
    print(f"Extraits retournés hors couverture : {passages_hors_couverture[0]} → {passages_hors_couverture[1]}")


if __name__ == "__main__":
    main()
