import argparse
import json
import re
from contextlib import closing
from datetime import date, time, timedelta
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile

import xlrd
from markdown_it import MarkdownIt
from markdown_it.tree import SyntaxTreeNode
from openpyxl.utils import get_column_letter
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


Source = Path | bytes


def ouvrir(source: Source):
    return source.open("rb") if isinstance(source, Path) else BytesIO(source)


def extraire_pages(path: Source) -> list[dict]:
    """Conserve le numéro physique de chaque page, y compris sans texte."""
    with ouvrir(path) as fichier:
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


def extraire_blocs_word(path: Source) -> list[dict]:
    """Conserve les paragraphes et tableaux du corps dans leur ordre d’origine."""
    with ouvrir(path) as fichier:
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


def extraire_feuilles_excel(path: Source) -> list[dict]:
    """Conserve les coordonnées et distingue les formules de leur valeur enregistrée."""
    # Une lecture conserve les formules, l’autre récupère leurs résultats enregistrés.
    with (
        ouvrir(path) as original, ouvrir(path) as cache,
        closing(load_workbook(original, read_only=True, keep_links=False)) as classeur,
        closing(load_workbook(cache, read_only=True, data_only=True, keep_links=False)) as valeurs,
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
                                "parametres": dict(formule), # type: ignore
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


def extraire_diapos_powerpoint(path: Source) -> list[dict]:
    """Conserve les blocs de texte et tableaux avec leur diapositive."""
    with ouvrir(path) as fichier:
        presentation = Presentation(fichier)

    return [
        {
            "diapositive": numero,
            "blocs": list(extraire_formes_powerpoint(diapositive.shapes)),
        }
        for numero, diapositive in enumerate(presentation.slides, start=1)
    ]


def extraire_feuilles_xls(path: Source) -> list[dict]:
    """Lire les valeurs enregistrées des classeurs historiques, sans recalcul."""
    donnees = path.read_bytes() if isinstance(path, Path) else path
    feuilles = []
    with xlrd.open_workbook(file_contents=donnees, on_demand=True, ragged_rows=True) as livre:
        for feuille in livre.sheets():
            cellules = []
            for n in range(feuille.nrows):
                for col, cellule in enumerate(feuille.row(n), 1):
                    nature = cellule.ctype
                    if nature in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
                        continue
                    valeur = cellule.value
                    if nature == xlrd.XL_CELL_DATE:
                        valeur = xlrd.xldate_as_datetime(valeur, livre.datemode) # type: ignore
                        if cellule.value < 1: # type: ignore
                            valeur = valeur.time()
                    elif nature == xlrd.XL_CELL_BOOLEAN:
                        valeur = bool(valeur)
                    elif nature == xlrd.XL_CELL_ERROR:
                        valeur = xlrd.error_text_from_code.get(valeur, "#ERREUR") # type: ignore
                    entree = {"cellule": f"{get_column_letter(col)}{n + 1}",
                              "valeur": serialiser_valeur_excel(valeur)}
                    if nature == xlrd.XL_CELL_ERROR:
                        entree["erreur_excel"] = True
                    cellules.append(entree)
            feuilles.append({"feuille": feuille.name, "cellules": cellules,
                             "visibilite": ("visible", "hidden", "veryHidden")[feuille.visibility]})
    return feuilles


def texte_markdown(noeud: SyntaxTreeNode) -> str:
    """Lire le texte et les libellés des liens, sans charger leurs destinations."""
    if noeud.type in ("text", "code_inline"):
        return noeud.content
    if noeud.type in ("softbreak", "hardbreak"):
        return "\n"
    if noeud.type in ("html_inline", "image"):
        return ""
    return "".join(texte_markdown(enfant) for enfant in noeud.children)


def extraire_blocs_markdown(path: Source) -> list[dict]:
    """Découper le Markdown UTF-8 en blocs avec section et lignes physiques."""
    with ouvrir(path) as fichier:
        contenu = fichier.read().decode("utf-8-sig")
    if "\x00" in contenu:
        raise ValueError("Le Markdown doit être un fichier texte UTF-8.")
    arbre = SyntaxTreeNode(MarkdownIt("commonmark").enable("table").parse(contenu))
    titres = {}
    blocs = []

    def parcourir(noeud, listes=()):
        for enfant in noeud.children:
            genre = enfant.type
            if genre in ("bullet_list", "ordered_list"):
                debut = int(enfant.attrs.get("start", 1))
                for i, element in enumerate(enfant.children, debut):
                    parcourir(element, (*listes, i if genre == "ordered_list" else None))
                continue
            if genre == "blockquote":
                parcourir(enfant, listes)
                continue
            if genre not in ("heading", "paragraph", "table", "fence", "code_block"):
                continue
            debut, fin = enfant.map
            bloc = {"bloc": len(blocs) + 1, "ligne_debut": debut + 1, "ligne_fin": fin}
            if listes:
                bloc["liste"] = list(listes)
            if genre == "heading":
                niveau = int(enfant.tag[1:])
                titre = texte_markdown(enfant).strip()
                for n in list(titres):
                    if n >= niveau:
                        del titres[n]
                titres[niveau] = titre
                bloc.update(type="titre", niveau=niveau, texte=titre)
            elif genre == "table":
                lignes = [[texte_markdown(c).strip() for c in ligne.children]
                          for groupe in enfant.children for ligne in groupe.children]
                bloc.update(type="tableau", lignes=lignes)
            elif genre in ("fence", "code_block"):
                bloc.update(type="code", langage=enfant.info.strip(), texte=enfant.content)
            else:
                bloc.update(type="element_liste" if listes else "paragraphe",
                            texte=texte_markdown(enfant).strip())
            bloc["section"] = list(titres.values())
            blocs.append(bloc)

    parcourir(arbre)
    return blocs


EXTRACTEURS = {
    ".pdf": ("pages", extraire_pages),
    ".docx": ("blocs", extraire_blocs_word),
    ".xlsx": ("feuilles", extraire_feuilles_excel),
    ".xls": ("feuilles", extraire_feuilles_xls),
    ".pptx": ("diapositives", extraire_diapos_powerpoint),
    ".md": ("blocs", extraire_blocs_markdown),
}


def main() -> None:
    """Lit les arguments, choisit l’extracteur et écrit le résultat JSON sur la sortie standard.

    Le suffixe du fichier détermine le format à extraire.
    """
    arguments = argparse.ArgumentParser(
        description="Extraire un document en JSON pour une revue documentaire."
    )
    arguments.add_argument("document", type=Path, help="Fichier PDF, DOCX, XLSX, XLS, PPTX ou MD local.")
    arguments.add_argument("--url-source", help="URL à conserver avec la provenance.")
    options = arguments.parse_args()

    extension = options.document.suffix.lower()
    if extension not in EXTRACTEURS:
        arguments.error("Le document doit être au format PDF, DOCX, XLSX, XLS, PPTX ou MD.")

    cle, extraire = EXTRACTEURS[extension]
    try:
        contenu = extraire(options.document)
    except (
        OSError, PdfReadError, PackageNotFoundError, InvalidFileException,
        xlrd.XLRDError, PresentationIntrouvable, BadZipFile, XMLSyntaxError, ValueError, # type: ignore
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
