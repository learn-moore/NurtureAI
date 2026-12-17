"""Comparer des brouillons en mémoire avec le classement filtré de l’application."""

import argparse
import json
from pathlib import Path
from shutil import get_terminal_size
from textwrap import fill

from nurtureai.assistant.contexte_documentaire import construire_contexte
from nurtureai.assistant.corpus_documentaire import charger_corpus, valider_corpus
from nurtureai.assistant.recherche_documentaire import rechercher_classement_filtre

DONNEES = Path(__file__).resolve().parents[1] / "donnees"


def lire(nom):
    return json.loads((DONNEES / nom).read_text(encoding="utf-8"))


def configurations(actif, candidats, lot):
    """Simuler l’admission des seuls brouillons sélectionnés, sans les enregistrer."""
    selection = lot["candidats"]
    ajouts = []
    for identifiant in selection:
        p = candidats[identifiant]
        if (p["editorial_status"], p["reuse_status"], p["usage"]) != ("draft", "to_review", "rag"):
            raise ValueError(f"Brouillon non admissible pour la simulation {identifiant}")
        ajouts.append(dict(p, editorial_status="approved", reuse_status="approved",
                           reviewed_at=p["reviewed_at"] or p["retrieved_at"]))
    base = valider_corpus([*actif, *ajouts])
    bases = {"Actif": actif, "Simulation": base}
    for nom, changements in lot.get("variantes", {}).items():
        if nom in bases or changements.keys() - {p["id"] for p in base}:
            raise ValueError(f"Variante invalide {nom}")
        if any(set(champs) - {"title", "content"} for champs in changements.values()):
            raise ValueError("Seuls les titres et contenus peuvent varier.")
        bases[nom] = valider_corpus([{**p, **changements.get(p["id"], {})} for p in base])
    return bases


def classer(question, base):
    return [r["passage"]["id"] for r in rechercher_classement_filtre(question, base)]


def comparer(cas, bases, transitions):
    """Regrouper les résultats par question et conserver les rangs de chaque base."""
    connus = {p["id"] for p in bases["Simulation"]}
    if transitions.keys() - {c["id"] for c in cas if c["attendu"] is None}:
        raise ValueError("Transition hors couverture inconnue.")
    lignes = []
    for c in cas:
        resultats = {}
        origine = classer(c["question"], bases["Actif"])
        for nom, base in bases.items():
            cible = c["attendu"]
            if nom != "Actif":
                cible = transitions.get(c["id"], cible)
            attendus = set(cible if isinstance(cible, list) else [cible]) if cible else set()
            interdits = set(c.get("indesirables", []))
            if (attendus | interdits) - connus or attendus & interdits or cible == []:
                raise ValueError(f"Attentes invalides pour {c['id']}")
            ids = origine if nom == "Actif" else classer(c["question"], base)
            resultats[nom] = dict(ids=ids, attendus=attendus, absents=attendus.difference(ids),
                                  pertes=attendus.intersection(origine).difference(ids),
                                  intrus=interdits.intersection(ids))
        lignes.append((c, resultats))
    return lignes


def bilan(resultats):
    cibles = [r for r in resultats if r["attendus"]]
    hors = [r for r in resultats if not r["attendus"]]
    valeurs = {}
    if cibles:
        complets = sum(not r["absents"] for r in cibles)
        premiers = sum(bool(r["ids"] and r["ids"][0] in r["attendus"]) for r in cibles)
        valeurs["Tous les passages attendus"] = f"{complets}/{len(cibles)}"
        valeurs["Passage attendu au rang 1"] = f"{premiers}/{len(cibles)}"
        valeurs["Cas avec perte"] = sum(bool(r["pertes"]) for r in cibles)
    valeurs["Cas avec intrus"] = sum(bool(r["intrus"]) for r in resultats)
    if hors:
        valeurs["Hors couverture avec extraits"] = f"{sum(bool(r['ids']) for r in hors)}/{len(hors)}"
    return valeurs


def texte(message, retrait=""):
    print(fill(message, width=min(96, get_terminal_size().columns),
               initial_indent=retrait, subsequent_indent=retrait))


def synthese(titre, lignes, bases, transitions):
    print(f"\n{titre} ({len(lignes)})")
    colonnes = {nom: bilan([rs[nom] for _, rs in lignes]) for nom in bases}
    indicateurs = list(dict.fromkeys(k for col in colonnes.values() for k in col))
    largeur = max(29, max(map(len, indicateurs)))
    tailles = [max(7, len(nom)) + 2 for nom in bases]
    if largeur + sum(tailles) <= get_terminal_size().columns:
        print(" " * largeur + "".join(n.rjust(t) for n, t in zip(bases, tailles)))
        print("─" * (largeur + sum(tailles)))
        for cle in indicateurs:
            print(cle.ljust(largeur) + "".join(
                str(col.get(cle, "·")).rjust(t) for col, t in zip(colonnes.values(), tailles)))
    else:
        for nom, col in colonnes.items():
            texte(nom)
            for cle, valeur in col.items():
                texte(f"{cle}   {valeur}", "  ")
    if transitions:
        print()
    for c, rs in lignes:
        if c["id"] in transitions:
            ok = [nom for nom, r in rs.items() if r["attendus"] and not r["absents"]]
            texte(f"{c['id']} · Nouvelle cible retrouvée dans {', '.join(ok) or 'aucune variante'}.")
            texte(c["question"], "  ")
        if any(r["pertes"] for r in rs.values()):
            texte(f"Perte à examiner · {c['id']} · {c['question']}")


def detail(c, resultats, bases):
    texte(f"{c['id']} · {c['question']}")
    for nom, r in resultats.items():
        titres = {p["id"]: p["title"] for p in bases[nom]}
        etat = "hors couverture" if not r["attendus"] else (
            "incomplet" if r["absents"] else "complet")
        texte(f"{nom} · {etat}", "  ")
        mots = {item["passage"]["id"]: item["mots_communs"]
                for item in rechercher_classement_filtre(c["question"], bases[nom])}
        for rang, ident in enumerate(r["ids"], 1):
            statut = "attendu" if ident in r["attendus"] else (
                "intrus" if ident in r["intrus"] else "autre")
            texte(f"{rang}. [{statut}] {titres[ident]}", "    ")
            texte("Mots communs · " + ", ".join(mots[ident]), "       ")
        if not r["ids"]:
            texte("Aucun extrait", "    ")
        for ident in sorted(r["absents"]):
            statut = "Perdu" if ident in r["pertes"] else "Absent"
            texte(f"{statut} · {titres.get(ident, ident)}", "    ")
    print()


def cas_lot_b():
    lot = lire("essais/cas_enrichissement_corpus.json")["COR-06"]
    historiques = lot["cas"] + lot["validation"]
    for jeu in ("comparaison_lexicale", "validation_lexicale", "independants_lexicaux",
                "validation_contexte"):
        historiques.extend(lire(f"essais/cas_{jeu}.json"))
    transitions = {**lot["transitions"], "REF-14": "nutrition_temperature_froid",
                   "VAL-H02": "suivi_declaration_papier"}
    for cas in historiques:
        cible = transitions.get(cas["id"], cas["attendu"])
        yield "Historique", cas["id"], cas["question"], [cible] if isinstance(cible, str) else cible
    for cible, questions in lire("essais/recette_lot_b.json").items():
        for i, question in enumerate(questions, 1):
            attendu = [] if cible == "sans_preuve" else [cible]
            yield "Ajouts" if attendu else "Sans preuve", f"{cible}-{i}", question, attendu


def cas_lot_e():
    yield from cas_lot_b()
    for cible, questions in lire("essais/recette_lot_e.json").items():
        for i, question in enumerate(questions, 1):
            attendu = [] if cible == "sans_preuve" else [cible]
            yield "Ameli" if attendu else "Sans preuve", f"E-{cible}-{i}", question, attendu


def mesurer_lot_b(avant, apres, cas=cas_lot_b):
    """Mesurer la présence des preuves dans le contexte réellement sérialisable."""
    for groupe, ident, question, cibles in cas():
        rangs = []
        for base in (avant, apres):
            contexte = construire_contexte(rechercher_classement_filtre(question, base))
            rangs.append([p["id"] for p in json.loads(contexte)])
        attendus = set(cibles or [])
        yield dict(groupe=groupe, id=ident, question=question, cibles=attendus,
                   avant=rangs[0], apres=rangs[1], pertes=attendus.intersection(rangs[0]) - set(rangs[1]))


def afficher_lot_b(options, avant):
    lot_e = options.lot == ["E"]
    apres = charger_corpus(DONNEES / ("application/corpus_medical.json" if lot_e else "essais/corpus_avant_lot_e.json"))
    lignes = [r for r in mesurer_lot_b(avant, apres, cas_lot_e if lot_e else cas_lot_b) if not options.cas or options.cas == r["id"]]
    if not lignes:
        raise SystemExit(f"Cas inconnu dans le lot {options.lot[0]}")
    print(f"Lot {options.lot[0]} · Contexte documentaire · {len(avant)} puis {len(apres)} passages")
    for groupe in ("Historique", "Ajouts", "Ameli", "Sans preuve"):
        cas = [r for r in lignes if r["groupe"] == groupe]
        if not cas:
            continue
        print(f"\n{groupe} · {len(cas)} question{'s' if len(cas) > 1 else ''}")
        cibles = [r for r in cas if r["cibles"]]
        for phase in ("avant", "apres"):
            complets = sum(r["cibles"].issubset(r[phase]) for r in cibles)
            premier = sum(bool(r["cibles"].intersection(r[phase][:1])) for r in cibles)
            voisins = sum(bool(r[phase]) for r in cas if not r["cibles"])
            mesures = ["Avant" if phase == "avant" else "Après"]
            if cibles:
                mesures.extend([f"Toutes les cibles {complets}/{len(cibles)}",
                                f"Cible en tête {premier}/{len(cibles)}"])
            if len(cas) > len(cibles):
                mesures.append(f"Extraits sans cible {voisins}/{len(cas) - len(cibles)}")
            texte("  ·  ".join(mesures), "  ")
        if cibles:
            print(f"  Passages attendus perdus {sum(len(r['pertes']) for r in cas)}")
        for r in cas:
            if options.details or options.cas or r["pertes"] or not r["cibles"].issubset(r["apres"]):
                print()
                texte(f"{r['id']}  {r['question']}", "  ")
                texte("Attendus  " + (", ".join(sorted(r["cibles"])) or "aucune cible annotée"), "    ")
                for phase in ("avant", "apres"):
                    libelle = "Avant" if phase == "avant" else "Après"
                    texte(f"{libelle:10}" + (" > ".join(r[phase]) or "aucun extrait"), "    ")
    print("\nLa présence d’extraits sans cible ne prouve ni réponse ni abstention.")


def main(argv=None):
    lots = lire("essais/cas_enrichissement_corpus.json")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lot", choices=[*lots, 'B', 'E'], action="append", help="B ou E pour les recettes consolidées, simulations historiques par défaut")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--details", action="store_true", help="Afficher tous les classements par question")
    mode.add_argument("--cas", help="Examiner une seule question par son identifiant")
    options = parser.parse_args(argv)
    historique = charger_corpus(DONNEES / "essais/corpus_avant_lot_b.json")
    if options.lot and "E" in options.lot:
        if len(options.lot) != 1:
            parser.error("Exécuter le lot E séparément.")
        return afficher_lot_b(options, charger_corpus(DONNEES / "essais/corpus_avant_lot_e.json"))
    if options.lot and "B" in options.lot:
        if len(options.lot) != 1:
            parser.error("Exécuter le lot B séparément des simulations.")
        return afficher_lot_b(options, historique)
    candidats = valider_corpus(lire("candidats/passages_candidats.json"))
    regression = lire("essais/cas_comparaison_lexicale.json") + lire("essais/cas_validation_lexicale.json")
    trouve = False
    for nom in options.lot or lots:
        lot = lots[nom]
        actif = historique if nom == "COR-06" else charger_corpus(DONNEES / "application/corpus_medical.json")
        bases = configurations(actif, {p["id"]: p for p in candidats}, lot)
        transitions = lot.get("transitions", {})
        groupes = [("Questions ciblées", lot["cas"], {})]
        if lot.get("validation"):
            communs = lot.get("indesirables_validation", [])
            validation = [dict(c, indesirables=communs + c.get("indesirables", []))
                          for c in lot["validation"]]
            groupes.append(("Reformulations inédites", validation, {}))
        groupes.append(("Non-régression", regression, transitions))
        if options.cas:
            groupes = [(titre, [c for c in cas if c["id"] == options.cas], changements)
                       for titre, cas, changements in groupes]
            if not any(cas for _, cas, _ in groupes):
                continue
        trouve = True
        texte(f"{nom}  /  Recherche documentaire  ·  3 premiers passages")
        if nom == "COR-06":
            texte("Actif = référence historique du lot A. Simulation = ajout du brouillon en mémoire.")
        elif not options.cas:
            texte("Actif = corpus actuel. Simulation = ajout des brouillons en mémoire.")
        details = []
        for titre, cas, changements in groupes:
            if not cas:
                continue
            if options.cas:
                changements = {k: v for k, v in changements.items() if k == options.cas}
            lignes = comparer(cas, bases, changements)
            if not options.cas:
                synthese(titre, lignes, bases, changements)
            details.extend(lignes)
        print()
        if options.details or options.cas:
            for c, rs in details:
                detail(c, rs, bases)
        else:
            texte("Un intrus est un passage explicitement signalé comme indésirable.")
            texte("Une perte indique qu’un passage attendu présent dans l’actif a disparu.")
            texte("Un extrait hors couverture ne suffit pas à justifier une réponse.")
            print()
            premiere = True
            for c, rs in details:
                if rs["Actif"]["attendus"] or c["id"] in transitions:
                    alertes = []
                    for n, r in rs.items():
                        motifs = []
                        if r["absents"]:
                            motifs.append("passage manquant")
                        if r["intrus"]:
                            motifs.append("intrus")
                        if n != "Actif" and motifs:
                            alertes.append(f"{n} ({', '.join(motifs)})")
                    if alertes:
                        if premiere:
                            print("À RELIRE")
                            premiere = False
                        texte(f"{c['id']} · {c['question']}")
                        texte(" · ".join(alertes), "  ")
            print()
            if details:
                texte(f"Détail avec --cas {details[0][0]['id']} | Tout voir avec --details")
        print()
    if options.cas and not trouve:
        parser.error(f"Cas inconnu dans les lots sélectionnés ({options.cas})")


if __name__ == "__main__":
    main()
