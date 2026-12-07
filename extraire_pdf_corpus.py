import argparse
import json
from pathlib import Path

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


def main() -> None:
    arguments = argparse.ArgumentParser(
        description="Extraire le texte d’un PDF en JSON pour une revue documentaire."
    )
    arguments.add_argument("pdf", type=Path, help="Fichier PDF local.")
    arguments.add_argument("--url-source", help="URL à conserver avec la provenance.")
    options = arguments.parse_args()

    try:
        pages = extraire_pages(options.pdf)
    except (OSError, PdfReadError, ValueError) as erreur:
        arguments.exit(1, f"Extraction impossible : {erreur}\n")

    print(json.dumps(
        {
            "document": options.pdf.name,
            "url_source": options.url_source,
            "pages": pages,
        },
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    main()
