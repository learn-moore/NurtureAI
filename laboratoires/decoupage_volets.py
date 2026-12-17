"""Repérer localement les demandes explicites sans inférer leur couverture."""

import re

INTERROGATION = (
    r"(?:(?:à|a|avec|de|dans|depuis|pour|par|sur|au|vers)\s+)?"
    r"(?:en combien|en quel(?:le)?s?|quel(?:le)?s?|quand|comment|pourquoi|combien|où|qui|quoi|qu[’']est|"
    r"est-ce|faut-il|peut-on|doit-on|y a-t-il|[a-zà-ÿ]+-(?:t-)?(?:il|elle|on|ils|elles))\b"
)
SEPARATEUR = re.compile(
    r"[?;]+\s*(?:(?:et|puis)\s+)?"
    rf"|(?:(?:,\s*|(?<!\S))(?:et(?:\s+aussi)?|puis|mais|ainsi que)\s+)(?={INTERROGATION})"
    r"|\n\s*(?=[•*-]\s)",
    re.IGNORECASE,
)


def decouper(question: str) -> dict[str, str]:
    """Conserver les fragments dans leur ordre. Le message garde aussi la question entière."""
    if not isinstance(question, str):
        raise ValueError("Question textuelle attendue.")
    morceaux = []
    for morceau in SEPARATEUR.split(question):
        texte = re.sub(r"^[•*-]\s+", "", morceau.strip()).strip()
        # Une virgule peut également introduire une demande après une première question.
        if re.match(INTERROGATION, texte, re.I) and not re.match(
            r"quand\s+(?:on|je|tu|il|elle|nous|vous|ils|elles)\b", texte, re.I
        ):
            morceaux.extend(re.split(rf",\s*(?={INTERROGATION})", texte, flags=re.I))
        elif texte:
            morceaux.append(texte)
    if not morceaux:
        raise ValueError("Question vide.")
    return {f"V{i}": texte.strip().replace("[", "［").replace("]", "］") for i, texte in enumerate(morceaux, 1)}
