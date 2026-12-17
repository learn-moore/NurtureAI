"""Lecture bornée dans un processus court, sans fichier de sortie ni nom utilisateur."""
import json
import sys
from io import BytesIO
from zipfile import ZipFile


def texte(bloc):
    if "lignes" in bloc:
        return "\n".join(" | ".join(ligne) for ligne in bloc["lignes"])
    return bloc.get("texte") or ""


def extraire(extension, donnees):
    try:
        from outils.extraire_document_corpus import EXTRACTEURS
    except (ImportError, MemoryError, OSError, RuntimeError) as erreur:
        # Statuts réservés au démarrage du lecteur, sans exposer de trace.
        raise SystemExit(71 if isinstance(erreur, MemoryError) else 70) from None

    if extension == "md" and len(donnees.decode("utf-8-sig")) > 200_000:
        raise ValueError
    if extension in ("docx", "pptx", "xlsx"):
        with ZipFile(BytesIO(donnees)) as archive:
            if len(archive.filelist) > 1500 or sum(f.file_size for f in archive.filelist) > 25_000_000:
                raise ValueError
            for f in archive.filelist:
                if f.filename.lower().endswith("vbaproject.bin"):
                    raise ValueError
                if f.filename.endswith((".xml", ".rels")) and b"<!DOCTYPE" in archive.read(f).upper():
                    raise ValueError
    _, lecteur = EXTRACTEURS["." + extension]
    elements = lecteur(donnees)
    if extension == "pdf":
        for page in elements:
            yield f"Page {page['page']}", texte(page)
    elif extension == "md":
        for bloc in elements:
            if bloc["type"] in ("titre", "code"):
                continue
            lieu = f"Ligne {bloc['ligne_debut']}"
            if bloc["ligne_fin"] != bloc["ligne_debut"]:
                lieu = f"Lignes {bloc['ligne_debut']} à {bloc['ligne_fin']}"
            yield " › ".join([*bloc["section"], lieu]), texte(bloc)
    elif extension == "docx":
        for bloc in elements:
            yield f"Bloc {bloc['bloc']}", texte(bloc)
    elif extension == "pptx":
        for diapo in elements:
            yield f"Diapositive {diapo['diapositive']}", "\n".join(map(texte, diapo["blocs"]))
    elif extension in ("xlsx", "xls"):
        for feuille in elements:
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
