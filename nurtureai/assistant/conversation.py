"""Relances locales limitées à des thèmes publics prédéfinis."""
import re

THEMES = {
    "la datation en SA et SG": r"\b(?:sa|sg|semaines? d.aménorrhée|semaines? de grossesse)\b",
    "la conservation des restes": r"\brestes\b",
    "la listériose": r"\blistériose\b",
    "la toxoplasmose": r"\btoxoplasmose\b",
    "le tabac": r"\b(?:tabac|cigarette|tabagisme)\b",
    "la fenêtre fertile": r"\b(?:ovulation|fenêtre fertile)\b",
    "les acides foliques": r"\b(?:acide folique|folates|vitamine b9)\b",
}


def resoudre(question, historique):
    """Ne reprendre ni texte libre antérieur ni réponse générée."""
    if not re.match(r"^(?:et\b|pourquoi\s*\?|combien de temps\s*\?|ça veut dire quoi|et ensuite|peux-tu préciser)", question, re.I):
        return question
    if not historique:
        return None
    precedente, resultat = historique[-1]
    if resultat.get("contexte_prive") or resultat["statut"] != "references_controlees":
        return None
    themes = [t for t, motif in THEMES.items() if re.search(motif, precedente, re.I)]
    if len(themes) != 1:
        return None
    sujet = themes[0]
    if re.fullmatch(r"et (?:en |les )?(sa|sg)\s*\??", question, re.I):
        if sujet != "la datation en SA et SG":
            return None
        unite = "SG" if "sg" in question.lower() else "SA"
        return f"Que signifient les {unite} et quelle est la différence entre SA et SG ?"
    return f"Concernant {sujet}, {question}"
