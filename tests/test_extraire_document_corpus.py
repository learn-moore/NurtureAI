import json
from pathlib import Path
import subprocess
import sys


RACINE = Path(__file__).resolve().parents[1]
SCRIPT = RACINE / "extraire_document_corpus.py"
EXEMPLES = Path(__file__).parent / "fixtures"


def test_extraction_word_conserve_les_sections_et_la_position_du_tableau():
    url = "https://example.org/document-fictif.docx"
    resultat = subprocess.run(
        [sys.executable, SCRIPT, EXEMPLES / "exemple_extraction.docx", "--url-source", url],
        check=True,
        capture_output=True,
        text=True,
    )
    extraction = json.loads(resultat.stdout)

    assert extraction["document"] == "exemple_extraction.docx"
    assert extraction["url_source"] == url
    blocs = extraction["blocs"]
    assert [bloc["type"] for bloc in blocs] == [
        "paragraphe", "titre", "paragraphe", "titre", "tableau",
        "paragraphe", "titre", "paragraphe",
    ]
    assert blocs[4] == {
        "bloc": 5,
        "section": ["Repères du document", "Valeurs de l’exemple"],
        "type": "tableau",
        "lignes": [["Repère", "Valeur"], ["Cycle fictif", "28 jours"]],
    }
    assert blocs[5]["texte"] == "Phrase après le tableau."
    assert blocs[5]["section"] == blocs[4]["section"]
    assert blocs[-1]["section"] == ["Résumé"]


def test_commande_documentaire_conserve_le_json_pdf():
    pdf = EXEMPLES / "exemple_extraction.pdf"
    resultat = subprocess.run(
        [sys.executable, SCRIPT, pdf],
        check=True, capture_output=True, text=True,
    )
    historique = subprocess.run(
        [sys.executable, RACINE / "extraire_pdf_corpus.py", pdf],
        check=True, capture_output=True, text=True,
    )

    assert json.loads(resultat.stdout) == json.loads(historique.stdout)


def test_extraction_word_refuse_un_fichier_invalide(tmp_path):
    chemin = tmp_path / "invalide.docx"
    chemin.write_text("Document fictif sans structure Word.")

    resultat = subprocess.run(
        [sys.executable, SCRIPT, chemin],
        capture_output=True, text=True,
    )

    assert resultat.returncode == 1
    assert resultat.stdout == ""
    assert "Extraction impossible" in resultat.stderr
