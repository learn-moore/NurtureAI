"""Rejouer les essais documentaires locaux sans clé ni appel distant."""
import argparse
from pathlib import Path


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m laboratoires", description=__doc__)
    commandes = parser.add_subparsers(dest="commande", required=True)
    for nom, aide in (("assistant", "Simuler la chaîne expérimentale avec audit groupé"),
                      ("corpus", "Comparer la couverture avant et après le lot E de la V2.2")):
        commande = commandes.add_parser(nom, help=aide)
        options = commande.add_mutually_exclusive_group()
        options.add_argument("--cas", help="Identifiant d’une question")
        options.add_argument("--details", action="store_true", help="Afficher tous les détails")
    relecture = commandes.add_parser("relecture", help="Relire une session de paires existante")
    relecture.add_argument("--session", required=True, type=Path, help="Répertoire des résultats conservés")
    args = parser.parse_args(argv)

    if args.commande == "relecture":
        from laboratoires import essai_paires_reel

        if not args.session.is_dir():
            parser.error("Répertoire de session introuvable. Aucun envoi.")
        return essai_paires_reel.main([f"--session={args.session}"])

    options = [f"--cas={args.cas}"] if args.cas is not None else []
    if args.details:
        options.append("--details")
    if args.commande == "corpus":
        from laboratoires import essai_enrichissement_corpus

        return essai_enrichissement_corpus.main(["--lot", "E", *options])

    from laboratoires import essai_chaine_documentaire

    return essai_chaine_documentaire.main(["--groupe", *options])


if __name__ == "__main__":
    main()
