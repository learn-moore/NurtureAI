import json
from pathlib import Path
import subprocess
import sys


RACINE = Path(__file__).resolve().parents[1]
SCRIPT = RACINE / "extraire_document_corpus.py"
EXEMPLES = Path(__file__).parent / "fixtures"


def test_extraction_word_conserve_les_sections_et_la_position_du_tableau():
    """Vérifie les sections Word et l’ordre du tableau parmi les blocs extraits."""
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
    """Vérifie que la commande d’extraction commune conserve la structure JSON des pages PDF."""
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
    """Vérifie qu’un fichier Word invalide produit une erreur contrôlée."""
    chemin = tmp_path / "invalide.docx"
    chemin.write_text("Document fictif sans structure Word.")

    resultat = subprocess.run(
        [sys.executable, SCRIPT, chemin],
        capture_output=True, text=True,
    )

    assert resultat.returncode == 1
    assert resultat.stdout == ""
    assert "Extraction impossible" in resultat.stderr


def test_extraction_excel_conserve_feuilles_cellules_et_formule():
    """Vérifie que l’extraction Excel conserve les feuilles, les coordonnées, les valeurs et la formule."""
    url = "https://example.org/classeur-fictif.xlsx"
    resultat = subprocess.run(
        [sys.executable, SCRIPT, EXEMPLES / "exemple_extraction.xlsx", "--url-source", url],
        check=True, capture_output=True, text=True,
    )
    extraction = json.loads(resultat.stdout)

    assert extraction["document"] == "exemple_extraction.xlsx"
    assert extraction["url_source"] == url
    reperes, controles = extraction["feuilles"]
    assert [reperes["feuille"], controles["feuille"]] == ["Repères fictifs", "Contrôles"]
    cellules = {cellule["cellule"]: cellule for cellule in reperes["cellules"]}
    assert cellules["B3"]["valeur"] == 0
    assert cellules["B4"] == {
        "cellule": "B4", "valeur": 3, "formule": "=SUM(B2:B3)"
    }
    assert cellules["B5"]["valeur"] == "2026-11-01T00:00:00"
    cellules_controle = {cellule["cellule"]: cellule for cellule in controles["cellules"]}
    assert cellules_controle["B2"]["valeur"] is False


def test_extraction_excel_ne_recalcule_pas_une_formule_sans_valeur_enregistree(tmp_path):
    """Vérifie qu’une formule Excel sans résultat enregistré ne reçoit aucune valeur calculée."""
    from xml.etree import ElementTree
    from zipfile import ZipFile

    source = EXEMPLES / "exemple_extraction.xlsx"
    sans_cache = tmp_path / "sans_cache.xlsx"
    with ZipFile(source) as original, ZipFile(sans_cache, "w") as copie:
        for fichier in original.namelist():
            contenu = original.read(fichier)
            if fichier == "xl/worksheets/sheet1.xml":
                feuille = ElementTree.fromstring(contenu)
                cellule = feuille.find(".//{*}c[@r='B4']")
                cellule.remove(cellule.find("{*}v"))
                contenu = ElementTree.tostring(feuille)
            copie.writestr(fichier, contenu)

    resultat = subprocess.run(
        [sys.executable, SCRIPT, sans_cache],
        check=True, capture_output=True, text=True,
    )
    reperes = json.loads(resultat.stdout)["feuilles"][0]
    total = next(cellule for cellule in reperes["cellules"] if cellule["cellule"] == "B4")
    assert total == {"cellule": "B4", "valeur": None, "formule": "=SUM(B2:B3)"}


def test_extraction_powerpoint_conserve_les_diapos_et_les_tableaux():
    """Vérifie que les blocs et tableaux PowerPoint restent rattachés à leurs diapositives."""
    url = "https://example.org/presentation-fictive.pptx"
    resultat = subprocess.run(
        [sys.executable, SCRIPT, EXEMPLES / "exemple_extraction.pptx", "--url-source", url],
        check=True, capture_output=True, text=True,
    )
    extraction = json.loads(resultat.stdout)

    assert extraction["document"] == "exemple_extraction.pptx"
    assert extraction["url_source"] == url
    introduction, donnees = extraction["diapositives"]
    assert introduction["diapositive"] == 1
    assert donnees["diapositive"] == 2
    assert introduction["blocs"][1]["texte"] == "Une première diapositive avec du texte accentué."
    avant, tableau, apres = donnees["blocs"]
    assert avant["texte"] == "Tableau de repères fictifs"
    assert tableau["type"] == "tableau"
    assert tableau["lignes"] == [["Repère", "Valeur"], ["Exemple fictif", "28 jours"]]
    assert apres["texte"] == "Texte placé après le tableau."
    assert len({bloc["forme"] for bloc in donnees["blocs"]}) == 3


def test_extraction_powerpoint_refuse_un_fichier_invalide(tmp_path):
    """Vérifie qu’un fichier PowerPoint invalide produit une erreur contrôlée."""
    chemin = tmp_path / "invalide.pptx"
    chemin.write_text("Document fictif sans structure PowerPoint.")

    resultat = subprocess.run(
        [sys.executable, SCRIPT, chemin],
        capture_output=True, text=True,
    )

    assert resultat.returncode == 1
    assert resultat.stdout == ""
    assert "Extraction impossible" in resultat.stderr
