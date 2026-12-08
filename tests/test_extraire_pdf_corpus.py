import json
from pathlib import Path
import subprocess
import sys

from pypdf import PdfWriter


RACINE = Path(__file__).resolve().parents[1]
SCRIPT = RACINE / "extraire_pdf_corpus.py"
EXEMPLE = Path(__file__).parent / "fixtures" / "exemple_extraction.pdf"


def test_extraction_pdf_conserve_le_texte_et_les_numeros_de_page():
    """Vérifie que l’extraction conserve le texte et les numéros physiques, y compris les pages sans texte."""
    url = "https://example.org/document-fictif.pdf"
    resultat = subprocess.run(
        [sys.executable, SCRIPT, EXEMPLE, "--url-source", url],
        check=True,
        capture_output=True,
        text=True,
    )
    extraction = json.loads(resultat.stdout)

    assert extraction["document"] == EXEMPLE.name
    assert extraction["url_source"] == url
    premiere, deuxieme, troisieme = extraction["pages"]
    assert premiere["page"] == 1
    assert "été, février, déjà" in premiere["texte"]
    assert deuxieme["page"] == 2
    assert "Deuxième page" in deuxieme["texte"]
    assert troisieme == {"page": 3, "texte": None}


def test_extraction_pdf_refuse_un_document_chiffre(tmp_path):
    """Vérifie que l’extracteur signale un PDF chiffré sans en produire de contenu."""
    chemin = tmp_path / "chiffre.pdf"
    pdf = PdfWriter()
    pdf.add_blank_page(width=100, height=100)
    pdf.encrypt("mot-de-passe-fictif")
    pdf.write(chemin)

    resultat = subprocess.run(
        [sys.executable, SCRIPT, chemin],
        capture_output=True,
        text=True,
    )

    assert resultat.returncode == 1
    assert resultat.stdout == ""
    assert "Le PDF est chiffré" in resultat.stderr


def test_extraction_pdf_refuse_un_fichier_invalide(tmp_path):
    """Vérifie qu’un fichier PDF invalide est refusé avec un message contrôlé."""
    chemin = tmp_path / "invalide.pdf"
    chemin.write_text("Document fictif sans structure PDF.")

    resultat = subprocess.run(
        [sys.executable, SCRIPT, chemin],
        capture_output=True,
        text=True,
    )

    assert resultat.returncode == 1
    assert resultat.stdout == ""
    assert "Extraction impossible" in resultat.stderr
