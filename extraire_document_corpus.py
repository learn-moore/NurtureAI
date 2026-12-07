import argparse
import json
import re
from pathlib import Path
from zipfile import BadZipFile

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from docx.text.paragraph import Paragraph
from lxml.etree import XMLSyntaxError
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


def main(format_impose: str | None = None) -> None:
    arguments = argparse.ArgumentParser(
        description="Extraire un PDF ou un DOCX en JSON pour une revue documentaire."
    )
    arguments.add_argument("document", type=Path, help="Fichier PDF ou DOCX local.")
    arguments.add_argument("--url-source", help="URL à conserver avec la provenance.")
    options = arguments.parse_args()

    extension = format_impose or options.document.suffix.lower()
    try:
        if extension == ".pdf":
            contenu = {"pages": extraire_pages(options.document)}
        elif extension == ".docx":
            contenu = {"blocs": extraire_blocs_word(options.document)}
        else:
            arguments.error("Le document doit être au format PDF ou DOCX.")
    except (OSError, PdfReadError, PackageNotFoundError, BadZipFile, XMLSyntaxError, ValueError) as erreur:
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
