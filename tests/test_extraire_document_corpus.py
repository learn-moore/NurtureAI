import json
from pathlib import Path
import subprocess
import sys

from pypdf import PdfWriter


RACINE = Path(__file__).resolve().parents[1]
COMMANDE = (sys.executable, "-m", "outils.extraire_document_corpus")
EXEMPLES = Path(__file__).parent / "fixtures"


def test_extraction_pdf_conserve_le_texte_et_les_numeros_de_page():
    """Vérifie que l’extraction conserve le texte et les numéros physiques, y compris les pages sans texte."""
    pdf = EXEMPLES / "exemple_extraction.pdf"
    url = "https://example.org/document-fictif.pdf"
    resultat = subprocess.run(
        [*COMMANDE, pdf, "--url-source", url],
        cwd=RACINE,
        check=True,
        capture_output=True,
        text=True,
    )
    extraction = json.loads(resultat.stdout)

    assert extraction["document"] == pdf.name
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
        [*COMMANDE, chemin],
        cwd=RACINE,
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
        [*COMMANDE, chemin],
        cwd=RACINE,
        capture_output=True,
        text=True,
    )

    assert resultat.returncode == 1
    assert resultat.stdout == ""
    assert "Extraction impossible" in resultat.stderr


def test_extraction_word_conserve_les_sections_et_la_position_du_tableau():
    """Vérifie les sections Word et l’ordre du tableau parmi les blocs extraits."""
    url = "https://example.org/document-fictif.docx"
    resultat = subprocess.run(
        [*COMMANDE, EXEMPLES / "exemple_extraction.docx", "--url-source", url],
        cwd=RACINE,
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


def test_extraction_word_refuse_un_fichier_invalide(tmp_path):
    """Vérifie qu’un fichier Word invalide produit une erreur contrôlée."""
    chemin = tmp_path / "invalide.docx"
    chemin.write_text("Document fictif sans structure Word.")

    resultat = subprocess.run(
        [*COMMANDE, chemin],
        cwd=RACINE,
        capture_output=True, text=True,
    )

    assert resultat.returncode == 1
    assert resultat.stdout == ""
    assert "Extraction impossible" in resultat.stderr


def test_extraction_excel_conserve_feuilles_cellules_et_formule():
    """Vérifie que l’extraction Excel conserve les feuilles, les coordonnées, les valeurs et la formule."""
    url = "https://example.org/classeur-fictif.xlsx"
    resultat = subprocess.run(
        [*COMMANDE, EXEMPLES / "exemple_extraction.xlsx", "--url-source", url],
        cwd=RACINE,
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
        [*COMMANDE, sans_cache],
        cwd=RACINE,
        check=True, capture_output=True, text=True,
    )
    reperes = json.loads(resultat.stdout)["feuilles"][0]
    total = next(cellule for cellule in reperes["cellules"] if cellule["cellule"] == "B4")
    assert total == {"cellule": "B4", "valeur": None, "formule": "=SUM(B2:B3)"}


def test_extraction_powerpoint_conserve_les_diapos_et_les_tableaux():
    """Vérifie que les blocs et tableaux PowerPoint restent rattachés à leurs diapositives."""
    url = "https://example.org/presentation-fictive.pptx"
    resultat = subprocess.run(
        [*COMMANDE, EXEMPLES / "exemple_extraction.pptx", "--url-source", url],
        cwd=RACINE,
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
        [*COMMANDE, chemin],
        cwd=RACINE,
        capture_output=True, text=True,
    )

    assert resultat.returncode == 1
    assert resultat.stdout == ""
    assert "Extraction impossible" in resultat.stderr


def test_markdown_structure_et_provenance(tmp_path):
    from outils.extraire_document_corpus import extraire_blocs_markdown

    chemin = tmp_path / "livret.MD"
    chemin.write_text("""# Grossesse
## Début
3. Premier élément
   - **Suivi** du [livret](https://example.org)

| Atelier | Lieu |
| --- | --- |
| Azur | Magnolia |

~~~python
print('test')
~~~

## Suite
Nouveau paragraphe
sur deux lignes.
""", encoding="utf-8-sig")
    url = "https://example.org/livret"
    resultat = subprocess.run([*COMMANDE, chemin, "--url-source", url], cwd=RACINE,
                              capture_output=True, check=True, text=True)
    document = json.loads(resultat.stdout)
    assert document["url_source"] == url
    blocs = document["blocs"]
    assert blocs == extraire_blocs_markdown(chemin.read_bytes())
    assert blocs[3]["section"] == ["Grossesse", "Début"]
    assert blocs[3]["liste"] == [3, None] and blocs[3]["texte"] == "Suivi du livret"
    assert blocs[4]["lignes"] == [["Atelier", "Lieu"], ["Azur", "Magnolia"]]
    assert blocs[5]["type"] == "code" and blocs[5]["langage"] == "python"
    assert blocs[-1]["section"] == ["Grossesse", "Suite"]
    assert (blocs[-1]["ligne_debut"], blocs[-1]["ligne_fin"]) == (15, 16)


def test_xls_meme_schema_que_xlsx():
    from outils.extraire_document_corpus import extraire_feuilles_xls

    chemin = EXEMPLES / "document_prive.xls"
    resultat = subprocess.run([*COMMANDE, chemin], cwd=RACINE, check=True,
                              capture_output=True, text=True)
    feuilles = json.loads(resultat.stdout)["feuilles"]
    assert feuilles == extraire_feuilles_xls(chemin.read_bytes())
    assert feuilles == [{"feuille": "Suivi", "visibilite": "visible", "cellules": [
        {"cellule": "A1", "valeur": "Le livret de grossesse présente les ateliers Azur."}]}]
