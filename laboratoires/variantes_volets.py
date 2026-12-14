"""Variantes locales superposées au découpage témoin, sans dépendance au jeu d’essai."""

import re

from laboratoires.decoupage_volets import INTERROGATION, decouper

CITATION = re.compile(r'«[^»]*»|“[^”]*”|"[^"]*"')
INTRO = re.compile(
    r"^(?:je parle de|je parle du|à propos de|concernant|pour info|dans mon cas|pour préciser)\b[^?;\n]*;",
    re.I,
)
LISTE = re.compile(r"^([^?;\n]+:)\s*\n\s*[•*-]\s+(?=[^\n]+\n\s*[•*-]\s)")
COORDINATION = re.compile(r"\s+et\s+", re.I)
RELATION = re.compile(r"\bentre\b[^,;?\n]*$", re.I)
SUBORDONNEE = re.compile(
    r"\b(?:indique|explique|précise|décrit|indiquent|expliquent|précisent|décrivent)\s+"
    r"(?:quand|comment|où|pourquoi)$", re.I,
)
ARTICLE = r"(?:(?:le|la|les|un|une|des|son|sa|ses|leur|leurs|mon|ma|mes)\s+|l[’'])"
INFORMATION = re.compile(
    rf"\b{ARTICLE}(?:numéros?|coordonnées|adresses?|tarifs?|prix|coûts?|durées?|délais?|dates?|"
    r"lieux?|heures?|horaires?|endroits?|définitions?|exemples?|résumés?|liens?|conversions?|"
    r"modalités|conditions|fréquences?|documents?|étapes?|signes?|symptômes?)\b", re.I,
)
JONCTION = re.compile(r",?\s+\b(?:et|puis|ainsi que)\s+|,\s*", re.I)
EMPLACEMENT_COMMUN = re.compile(
    r"\b(?:où|(?:dans|sur|à) quel(?:le)?s? [\w-]+)\s+"
    r"(?:(?:dois-je|faut-il|peut-on|puis-je)\s+)?"
    r"(?:noter|écrire|indiquer|renseigner|inscrire|enregistrer|saisir|reporter)\b", re.I,
)
ORAL = re.compile(r"\b(?:quand|où|combien|comment|quoi|pourquoi)$", re.I)


def implicites(texte, prudence):
    """Repérer les compléments nominaux et les interrogations orales coordonnées."""
    debut = 0
    for lien in JONCTION.finditer(texte):
        gauche = texte[debut:lien.start()].strip()
        droite = texte[lien.end():]
        if not gauche or not droite:
            continue
        if prudence and EMPLACEMENT_COMMUN.search(gauche) and re.match(ARTICLE, droite, re.I):
            continue
        if ORAL.search(gauche) and ORAL.search(droite):
            separer = True
        elif lien.group().strip() == ",":
            separer = INFORMATION.search(gauche) and INFORMATION.match(droite)
        else:
            separer = re.match(ARTICLE, droite, re.I)
            if prudence:
                separer = separer and INFORMATION.match(droite) and not RELATION.search(gauche)
        if separer:
            yield gauche
            debut = lien.end()
    yield texte[debut:].strip()


def variante(question, *, contexte=False, implicite=False, enumeration=False):
    """Masquer temporairement les segments protégés puis restaurer leurs caractères."""
    if not any((contexte, implicite, enumeration)):
        return decouper(question)
    reserves = {}
    prefixe = "§"
    while prefixe in question:
        prefixe += "§"

    def masquer(m):
        cle = f"{prefixe}{len(reserves)}§"
        reserves[cle] = m.group()
        return cle

    texte = question.strip()
    if contexte:
        texte = CITATION.sub(masquer, texte)
        texte = INTRO.sub(masquer, texte)
        texte = LISTE.sub(r"\1 ", texte)
    if enumeration:
        def proteger(m):
            gauche = texte[:m.start()]
            droite = texte[m.end():]
            if (RELATION.search(gauche) or SUBORDONNEE.search(gauche)) and re.match(INTERROGATION, droite, re.I):
                return masquer(m)
            return m.group()

        texte = COORDINATION.sub(proteger, texte)
    morceaux = list(decouper(texte).values())
    if implicite:
        morceaux = [part for t in morceaux for part in implicites(t, enumeration)]
    for cle, valeur in reversed(reserves.items()):
        morceaux = [t.replace(cle, valeur) for t in morceaux]
    return {f"V{i}": t.replace("[", "［").replace("]", "］") for i, t in enumerate(morceaux, 1)}
