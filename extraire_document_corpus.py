import argparse
import json
import re
from contextlib import closing
from datetime import date, time, timedelta
from pathlib import Path
from zipfile import BadZipFile

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from docx.text.paragraph import Paragraph
from lxml.etree import XMLSyntaxError
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from pypdf import PdfReader
from pypdf.errors import PdfReadError


def extraire_pages(path: Path) -> list[dict]:
    """Conserve le numéro physique de chaque page, y compris sans texte."""
    with path.open("rb") as fichier:
        document = PdfReader(fichier)
        if document.is_encrypted:
            raise ValueError("Le PDF est chiffré.")

        return [
            {
                "page": numero,
                "texte": page.extract_text().strip() or None,
            }
            for numero, page in enumerate(document.pages, start=1)
        ]


def extraire_blocs_word(path: Path) -> list[dict]:
    """Conserve les paragraphes et tableaux du corps dans leur ordre d’origine."""
    with path.open("rb") as fichier:
        document = Document(fichier)

    titres = {}
    blocs = []
    for numero, bloc in enumerate(document.iter_inner_content(), start=1):
        if isinstance(bloc, Paragraph):
            texte = bloc.text.strip()
            if not texte:
                continue
            style = getattr(bloc.style, "style_id", "")
            niveau = re.fullmatch(r"Heading([1-9])", style)
            type_bloc = "paragraphe"
            if niveau is not None:
                niveau_titre = int(niveau[1])
                titres = {n: titre for n, titre in titres.items() if n < niveau_titre}
                titres[niveau_titre] = texte
                type_bloc = "titre"
            contenu = {"type": type_bloc, "texte": texte}
        else:
            contenu = {
                "type": "tableau",
                "lignes": [[cellule.text for cellule in ligne.cells] for ligne in bloc.rows],
            }

        blocs.append({"bloc": numero, "section": list(titres.values()), **contenu})

    return blocs


def serialiser_valeur_excel(valeur):
    if isinstance(valeur, (date, time)):
        return valeur.isoformat()
    if isinstance(valeur, timedelta):
        return str(valeur)
    return valeur


def extraire_feuilles_excel(path: Path) -> list[dict]:
    """Conserve les coordonnées et distingue les formules de leur valeur enregistrée."""
    with (
        closing(load_workbook(path, read_only=True, keep_links=False)) as classeur,
        closing(load_workbook(path, read_only=True, data_only=True, keep_links=False)) as valeurs,
    ):
        feuilles = []
        for feuille in classeur.worksheets:
            cellules = []
            lignes_valeurs = valeurs[feuille.title].iter_rows()
            for ligne, ligne_valeurs in zip(feuille.iter_rows(), lignes_valeurs, strict=True):
                for cellule, cellule_valeur in zip(ligne, ligne_valeurs, strict=True):
                    if cellule.value is None:
                        continue
                    entree = {
                        "cellule": cellule.coordinate,
                        "valeur": serialiser_valeur_excel(cellule_valeur.value),
                    }
                    if cellule.data_type == "f":
                        formule = cellule.value
                        entree["formule"] = (
                            formule if isinstance(formule, str) else {
                                "expression": getattr(formule, "text", None),
                                "parametres": dict(formule),
                            }
                        )
                    if cellule_valeur.data_type == "e":
                        entree["erreur_excel"] = True
                    cellules.append(entree)

            feuilles.append({
                "feuille": feuille.title,
                "visibilite": feuille.sheet_state,
                "cellules": cellules,
            })

    return feuilles


def main(format_impose: str | None = None) -> None:
    arguments = argparse.ArgumentParser(
        description="Extraire un PDF, un DOCX ou un XLSX en JSON pour une revue documentaire."
    )
    arguments.add_argument("document", type=Path, help="Fichier PDF, DOCX ou XLSX local.")
    arguments.add_argument("--url-source", help="URL à conserver avec la provenance.")
    options = arguments.parse_args()

    extension = format_impose or options.document.suffix.lower()
    try:
        if extension == ".pdf":
            contenu = {"pages": extraire_pages(options.document)}
        elif extension == ".docx":
            contenu = {"blocs": extraire_blocs_word(options.document)}
        elif extension == ".xlsx":
            contenu = {"feuilles": extraire_feuilles_excel(options.document)}
        else:
            arguments.error("Le document doit être au format PDF, DOCX ou XLSX.")
    except (
        OSError, PdfReadError, PackageNotFoundError, InvalidFileException,
        BadZipFile, XMLSyntaxError, ValueError,
    ) as erreur:
        arguments.exit(1, f"Extraction impossible : {erreur}\n")

    print(json.dumps(
        {
            "document": options.document.name,
            "url_source": options.url_source,
            **contenu,
        },
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    main()
