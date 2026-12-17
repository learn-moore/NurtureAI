import re
import unicodedata
from collections import Counter
from math import log1p

from nurtureai.assistant.corpus_documentaire import THEMES_CORPUS, valider_corpus

MOTS_IGNORES = frozenset({
    "a", "au", "aux",
    "d", "de", "des", "du",
    "l", "la", "le", "les",
    "un", "une",
    "et",
})

MOTS_LIAISON_PONDERATION = frozenset({
    "avant", "avec", "cette", "ce", "ces", "dans", "depuis", "elle", "elles",
    "en", "entre", "est", "ete", "il", "ils", "mes", "mon", "par", "pour",
    "que", "quel", "quelle", "quelles", "quels", "qui", "se", "sur", "t", "tu",
})

def extraire_mots(texte: str) -> set[str]:
    """Extrait les mots alphanumériques distincts après normalisation de la casse et des accents."""
    if not isinstance(texte, str):
        raise ValueError("Le texte doit être une chaîne de caractères.")

    texte = texte.casefold()
    texte = texte.replace("œ", "oe").replace("æ", "ae")

    caracteres = unicodedata.normalize("NFD", texte)
    sans_accents = "".join(
        caractere
        for caractere in caracteres
        if not unicodedata.combining(caractere)
    )

    return set(re.findall(r"[a-z0-9]+", sans_accents))

def extraire_mots_recherche(texte: str) -> set[str]:
    """Écarte les mots courants ignorés par le classement lexical."""
    return extraire_mots(texte) - MOTS_IGNORES

def calculer_score_lexical(question: str, passage: str) -> int:
    """Compte les mots de recherche distincts communs à la question et au passage."""
    mots_question = extraire_mots_recherche(question)
    mots_passage = extraire_mots_recherche(passage)

    mots_communs = mots_question & mots_passage

    return len(mots_communs)

def rechercher_passages(
    question: str,
    passages: tuple[dict, ...],
    limite: int = 3,
) -> tuple[dict, ...]:
    """Classe des passages déjà validés selon leurs mots communs."""
    if type(limite) is not int or limite < 1:
        raise ValueError("La limite doit être un entier strictement positif.")

    mots_question = extraire_mots_recherche(question)

    if not mots_question:
        return ()

    resultats = []

    for passage in passages:
        texte_recherche = (
            f"{passage.get('title', '')}\n{passage['content']}"
        )
        mots_commun = mots_question & extraire_mots_recherche(texte_recherche)
        score = len(mots_commun)

        if score > 0:
            resultats.append({
                "passage": passage,
                "score": score,
                "mots_communs": tuple(sorted(mots_commun)),
            })

    resultats.sort(key=lambda resultat: resultat["score"], reverse=True)

    return tuple(resultats[:limite])

def rechercher_corpus(
    question: str,
    corpus: tuple[dict, ...],
    limite: int = 3,
    *,
    theme: str | None = None,
) -> tuple[dict, ...]:
    """Valide le corpus et recherche parmi les passages autorisés."""
    if theme is not None:
        if not isinstance(theme, str) or theme not in THEMES_CORPUS:
            raise ValueError("Thème de recherche non pris en charge.")

    if not isinstance(corpus, tuple):
        raise ValueError("Le corpus de recherche doit être un tuple.")

    corpus = valider_corpus(list(corpus))

    # Un passage valide doit aussi être approuvé pour la réutilisation et destiné au RAG.
    mots = extraire_mots(question)
    passages_autorises = tuple(
        passage
        for passage in corpus
        if passage["editorial_status"] == "approved"
        and passage["reuse_status"] == "approved"
        and passage["usage"] == "rag"
        and all(not mots.isdisjoint(groupe) for groupe in passage.get("scope_terms", ()))
        and (theme is None or passage["topic"] == theme)
    )

    return rechercher_passages(
        question,
        passages_autorises,
        limite=limite,
    )


TERMES_INSTITUTIONNELS = frozenset({
    "officiel", "officielle", "officiels", "officielles",
    "institutionnel", "institutionnelle", "institutionnels", "institutionnelles",
})


def ponderer_resultats_lexicaux(
    resultats: tuple[dict, ...], *, question: str, seuil_relatif: float = 0.25,
) -> tuple[dict, ...]:
    """Favorise les termes distinctifs et filtre les correspondances faibles du laboratoire."""
    recherche_institutionnelle = bool(extraire_mots_recherche(question) & TERMES_INSTITUTIONNELS)
    candidats = []
    for resultat in resultats:
        passage = resultat["passage"]
        titre = extraire_mots_recherche(passage.get("title", ""))
        mots = set(resultat["mots_communs"]) - MOTS_LIAISON_PONDERATION
        if recherche_institutionnelle:
            mots -= TERMES_INSTITUTIONNELS
            if titre & TERMES_INSTITUTIONNELS:
                titre.add("institutionnel")
                mots.add("institutionnel")
            elif extraire_mots_recherche(passage["content"]) & TERMES_INSTITUTIONNELS:
                mots.add("institutionnel")
        candidats.append((resultat, titre, tuple(sorted(mots))))

    frequences = Counter(mot for _, _, mots in candidats for mot in mots)
    poids = {
        mot: log1p((len(resultats) - frequence + 0.5) / (frequence + 0.5))
        for mot, frequence in frequences.items()
    }
    reclassement = []
    for resultat, titre, mots in candidats:
        if not mots:
            continue
        score = sum(
            poids[mot] * (1.3 if mot in titre else 1)
            for mot in mots
        )
        reclassement.append({**resultat, "score": score, "mots_communs": mots})

    if not reclassement:
        return ()
    seuil = seuil_relatif * max(resultat["score"] for resultat in reclassement)
    retenus = (resultat for resultat in reclassement if resultat["score"] >= seuil)
    return tuple(sorted(retenus, key=lambda resultat: resultat["score"], reverse=True))


def rechercher_classement_filtre(question: str, corpus: tuple[dict, ...]) -> tuple[dict, ...]:
    """Sélectionne les trois premiers passages admissibles du classement filtré."""
    candidats = rechercher_corpus(question, corpus, limite=max(1, len(corpus)))
    return ponderer_resultats_lexicaux(candidats, question=question)[:3]
