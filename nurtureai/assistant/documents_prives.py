"""Bibliothèque de session. Les métadonnées locales ne font pas partie du contexte Groq."""
import hashlib
import json
import logging
import re
import subprocess
import sys
import unicodedata
from pathlib import Path
from uuid import uuid4

from nurtureai.assistant.recherche_documentaire import (
    extraire_mots, rechercher_corpus, rechercher_passages, ponderer_resultats_lexicaux,
)

FORMATS = ("pdf", "docx", "pptx", "xlsx", "xls", "md")
MAX_FICHIERS = 8
THEMES = {
    "Conception": "conception preconception preconceptionnel fertilite infertilite ovulation ovocyte fecondation pma fiv spermatozoides",
    "Grossesse": "grossesse grossesses enceinte enceintes prenatal prenatale prenatales maternite foetus foetal embryon accouchement peridurale amenorrhee echographie allaitement obstetrique postnatal obstetrical",
    "Prévention alimentaire": "listeriose toxoplasmose",
}
RISQUES = re.compile(
    r"@|(?:https?://|www\.)|(?:\d[ .-]?){10}|\b(?:ignore[rz]?|oublie[rz]?|disregard|forget|instructions?|prompt|system message|"
    r"mot de passe|api key|gsk_\w+|date de naissance|numero de securite sociale)\b|<script", re.I
)


def blocs(extension, donnees):
    proc = subprocess.run(
        [sys.executable, "-m", "outils.lire_document_prive", extension],
        cwd=Path(__file__).resolve().parents[2], input=donnees, timeout=10,
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True,
        # openpyxl peut charger NumPy même pour un autre format. Éviter
        # les piles de threads BLAS sous la limite mémoire du lecteur.
        env={"PYTHONUTF8": "1", "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"},
    )
    return json.loads(proc.stdout)


def analyser(nom, donnees):
    extension = Path(nom).suffix.lower()[1:]
    if extension not in FORMATS or not 0 < len(donnees) <= 5_000_000:
        raise ValueError("Format non pris en charge, fichier vide ou supérieur à 5 Mo.")
    try:
        sections = blocs(extension, donnees)
    except (ValueError, OSError, subprocess.SubprocessError) as erreur:
        # Ne jamais journaliser la commande, les flux, le nom ou le texte.
        logging.getLogger(__name__).warning(
            "Lecture privée impossible (%s, %s, code=%s)",
            extension, type(erreur).__name__, getattr(erreur, "returncode", None),
        )
        raise ValueError("Lecture impossible. Vérifiez le format, la protection et la taille.") from None
    candidats = []
    exclus = 0
    for lieu, texte in sections:
        texte = " ".join(texte.split())
        if not texte:
            continue
        # Les titres Markdown donnent le contexte local sans être ajoutés au texte transmis.
        section = lieu.rpartition(" › ")[0] if extension == "md" else ""
        contexte = section + " " + texte
        normalise = "".join(c for c in unicodedata.normalize("NFKD", contexte)
                            if not unicodedata.combining(c))
        if RISQUES.search(normalise) or any(unicodedata.category(c) == "Cf" for c in contexte):
            exclus += 1
            continue
        while texte:
            fin = len(texte)
            if fin > 1200:
                fin = texte.rfind(". ", 0, 1200) + 1
                if not fin:
                    exclus += 1
                    break
            extrait, texte = texte[:fin], texte[fin:].strip()
            mots = extraire_mots(extrait)
            sujet = mots | extraire_mots(section)
            themes = [t for t, lexique in THEMES.items() if sujet.intersection(lexique.split())]
            if not themes and {"sage", "femme"} <= sujet:
                themes.append("Grossesse")
            if not themes or len(mots) < 4:
                exclus += 1
                continue
            candidats.append(dict(id="prive_" + uuid4().hex, lieu=lieu, contenu=extrait,
                                   themes=themes, actif=False))
            if len(candidats) > 60:
                raise ValueError("Plus de 60 extraits pertinents. Scindez le document.")
    if not candidats:
        raise ValueError("Aucun extrait admissible. Vérifiez le texte, le thème et les données sensibles.")
    return dict(nom=Path(nom).name, origine="", extraits=candidats, exclus=exclus)


def importer(bibliotheque, fichiers):
    erreurs = []
    if len(fichiers) > MAX_FICHIERS:
        erreurs.append("Seuls les huit premiers fichiers du lot ont été analysés.")
    for fichier in fichiers[:MAX_FICHIERS]:
        if len(bibliotheque) >= MAX_FICHIERS:
            erreurs.append("Limite de huit documents atteinte.")
            break
        donnees = fichier.getvalue()
        cle = hashlib.sha256(donnees).hexdigest()
        if cle in bibliotheque:
            erreurs.append(f"{fichier.name} · Document déjà présent.")
            continue
        try:
            bibliotheque[cle] = analyser(fichier.name, donnees)
        except ValueError as erreur:
            erreurs.append(f"{fichier.name} · {erreur}")
    return erreurs


def passages_actifs(bibliotheque):
    return tuple(
        dict(id=e["id"], title="Extrait personnel", source="Document privé relu par l’utilisateur",
             url="", content=e["contenu"], reuse_notice="Source privée sans validation institutionnelle.")
        for doc in bibliotheque.values() if doc["origine"].strip()
        for e in doc["extraits"] if e["actif"]
    )


def rechercher_avec_documents(question, corpus, prives):
    candidats = rechercher_corpus(question, corpus, limite=len(corpus))
    candidats += rechercher_passages(question, prives, limite=len(prives))
    return ponderer_resultats_lexicaux(candidats, question=question)[:3]
