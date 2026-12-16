"""Lecture bornée dans un processus court, sans fichier de sortie ni nom utilisateur."""
import json
import sys
from io import BytesIO
from zipfile import ZipFile


class Flux:
    def __init__(self, donnees):
        self.donnees = donnees

    def open(self, mode):
        return BytesIO(self.donnees)


def texte(bloc):
    if "lignes" in bloc:
        return "\n".join(" | ".join(ligne) for ligne in bloc["lignes"])
    return bloc.get("texte") or ""


def extraire(extension, donnees):
    from outils.extraire_document_corpus import (
        extraire_pages, extraire_blocs_word, extraire_diapos_powerpoint, extraire_feuilles_excel,
    )
    if extension in ("docx", "pptx", "xlsx"):
        with ZipFile(BytesIO(donnees)) as archive:
            if len(archive.filelist) > 1500 or sum(f.file_size for f in archive.filelist) > 25_000_000:
                raise ValueError
            for f in archive.filelist:
                if f.filename.lower().endswith("vbaproject.bin"):
                    raise ValueError
                if f.filename.endswith((".xml", ".rels")) and b"<!DOCTYPE" in archive.read(f).upper():
                    raise ValueError
    flux = Flux(donnees)
    if extension == "pdf":
        for page in extraire_pages(flux): # type: ignore
            yield f"Page {page['page']}", texte(page)
    elif extension == "docx":
        for bloc in extraire_blocs_word(flux): # type: ignore
            yield f"Bloc {bloc['bloc']}", texte(bloc)
    elif extension == "pptx":
        for diapo in extraire_diapos_powerpoint(flux): # type: ignore
            yield f"Diapositive {diapo['diapositive']}", "\n".join(map(texte, diapo["blocs"]))
    elif extension == "xlsx":
        for feuille in extraire_feuilles_excel(BytesIO(donnees)): # type: ignore
            if feuille["visibilite"] != "visible":
                continue
            lignes = {}
            for c in feuille["cellules"]:
                if "formule" in c or c.get("erreur_excel"):
                    continue
                numero = c["cellule"].lstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
                lignes.setdefault(numero, []).append(str(c["valeur"]))
            for numero, valeurs in lignes.items():
                yield f"{feuille['feuille']} · ligne {numero}", " | ".join(valeurs)
    elif extension == "xls":
        import xlrd
        with xlrd.open_workbook(file_contents=donnees, on_demand=True) as livre:
            for feuille in livre.sheets():
                if feuille.visibility:
                    continue
                for n in range(feuille.nrows):
                    yield f"{feuille.name} · ligne {n + 1}", " | ".join(map(str, feuille.row_values(n)))


if __name__ == "__main__":
    if sys.platform != "win32":
        import resource
        resource.setrlimit(resource.RLIMIT_CPU, (6, 6))
        if sys.platform.startswith("linux"):
            resource.setrlimit(resource.RLIMIT_AS, (768 * 1024**2,) * 2) # type: ignore
    resultat = []
    taille = 0
    for lieu, contenu in extraire(sys.argv[1], sys.stdin.buffer.read()):
        if contenu.strip():
            taille += len(contenu) + len(lieu)
            if taille > 200_000 or len(resultat) >= 3000:
                raise ValueError
            resultat.append((lieu, contenu))
    print(json.dumps(resultat))
