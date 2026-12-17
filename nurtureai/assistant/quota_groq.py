"""Relevés Groq limités à la session et au modèle utilisés par l’interface."""

from contextlib import contextmanager
from contextvars import ContextVar
from math import ceil
from time import time

_releves = ContextVar("releves_groq", default=None)


@contextmanager
def suivre_quota(releves):
    """Limiter l’observation à l’action distante en cours."""
    jeton = _releves.set(releves)
    try:
        yield
    finally:
        _releves.reset(jeton)


def suivi_actif():
    return _releves.get() is not None


def enregistrer(modele, entetes, *, limite=False):
    releves = _releves.get()
    if releves is None:
        return
    maintenant = time()
    releve = {"date": maintenant}
    for unite in ("requests", "tokens"):
        for champ in ("limit", "remaining"):
            valeur = entetes.get(f"x-ratelimit-{champ}-{unite}", "")
            if not valeur:
                valeur = entetes.get(f"anthropic-ratelimit-{unite}-{champ}", "")
            if isinstance(valeur, str) and valeur.isdecimal() and len(valeur) <= 15:
                releve[f"{champ}_{unite}"] = int(valeur)
    if limite:
        valeur = entetes.get("retry-after", "")
        try:
            secondes = float(valeur)
            if not 0 <= secondes < 10**10:
                raise ValueError
        except (ValueError, TypeError):
            secondes = 60
            releve["estimation"] = True
        releve["reprise"] = maintenant + max(1, ceil(secondes))
    if len(releve) > 1:
        releves[modele] = releve
    else:
        releves.pop(modele, None)


def attente(releves, *modeles):
    """Le dernier délai applicable prime pour une chaîne à plusieurs modèles."""
    fin = max((releves.get(m, {}).get("reprise", 0) for m in modeles), default=0)
    return max(0, ceil(fin - time()))


def en_pause(modele):
    return attente(_releves.get() or {}, modele) > 0


def reprise_audit_possible(modele):
    """Consulter le dernier relevé du modèle dans cette action, sans appel réseau."""
    releve = (_releves.get() or {}).get(modele, {})
    return (not en_pause(modele) and releve.get("remaining_requests") != 0
            and releve.get("remaining_tokens") != 0)
