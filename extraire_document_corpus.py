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
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.exc import PackageNotFoundError as PresentationIntrouvable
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
    """Convertit les dates, heures et durées en texte sérialisable en JSON."""
    if isinstance(valeur, (date, time)):
        return valeur.isoformat()
    if isinstance(valeur, timedelta):
        return str(valeur)
    return valeur


def extraire_feuilles_excel(path: Path) -> list[dict]:
    """Conserve les coordonnées et distingue les formules de leur valeur enregistrée."""
    # Une lecture conserve les formules, l’autre récupère leurs résultats enregistrés.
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


def extraire_formes_powerpoint(formes):
    """Parcourt les formes dans leur ordre, y compris les groupes imbriqués.

    Produit un bloc pour chaque tableau ou zone de texte non vide.
    """
    for forme in formes:
        if forme.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from extraire_formes_powerpoint(forme.shapes)
        elif forme.has_table:
            yield {
                "forme": forme.shape_id,
                "type": "tableau",
                "lignes": [[cellule.text for cellule in ligne.cells] for ligne in forme.table.rows],
            }
        elif forme.has_text_frame and (texte := forme.text.strip()):
            yield {"forme": forme.shape_id, "type": "texte", "texte": texte}


def extraire_diapos_powerpoint(path: Path) -> list[dict]:
    """Conserve les blocs de texte et tableaux avec leur diapositive."""
    with path.open("rb") as fichier:
        presentation = Presentation(fichier)

    return [
        {
            "diapositive": numero,
            "blocs": list(extraire_formes_powerpoint(diapositive.shapes)),
        }
        for numero, diapositive in enumerate(presentation.slides, start=1)
    ]


def main(format_impose: str | None = None) -> None:
    """Lit les arguments, choisit l’extracteur et écrit le résultat JSON sur la sortie standard.

    Le format peut être imposé par un point d’entrée spécialisé.
    """
    arguments = argparse.ArgumentParser(
        description="Extraire un document en JSON pour une revue documentaire."
    )
    arguments.add_argument("document", type=Path, help="Fichier PDF, DOCX, XLSX ou PPTX local.")
    arguments.add_argument("--url-source", help="URL à conserver avec la provenance.")
    options = arguments.parse_args()

    extension = format_impose or options.document.suffix.lower()
    extracteurs = {
        ".pdf": ("pages", extraire_pages),
        ".docx": ("blocs", extraire_blocs_word),
        ".xlsx": ("feuilles", extraire_feuilles_excel),
        ".pptx": ("diapositives", extraire_diapos_powerpoint),
    }
    if extension not in extracteurs:
        arguments.error("Le document doit être au format PDF, DOCX, XLSX ou PPTX.")

    cle, extraire = extracteurs[extension]
    try:
        contenu = extraire(options.document)
    except (
        OSError, PdfReadError, PackageNotFoundError, InvalidFileException,
        PresentationIntrouvable, BadZipFile, XMLSyntaxError, ValueError,
    ) as erreur:
        arguments.exit(1, f"Extraction impossible : {erreur}\n")

    print(json.dumps(
        {
            "document": options.document.name,
            "url_source": options.url_source,
            cle: contenu,
        },
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    main()
