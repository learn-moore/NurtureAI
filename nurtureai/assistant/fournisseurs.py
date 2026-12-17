"""Contrat de transport des messages déjà autorisés, sans bascule ni relance HTTP."""
from dataclasses import dataclass

import httpx

from . import quota_groq as quota
from .generation_groq import (
    CleGroqRefusee, GenerationGroqInterrompue, ReponseGroqVide,
    generer_reponse_groq, verifier_cle_groq,
)


@dataclass(frozen=True)
class Service:
    modeles: dict[str, str]
    console: str
    conditions: str
    api: str = ""

    @property
    def principal(self):
        return next(iter(self.modeles))


LIBELLES = {"Groq": "Groq (GroqCloud)", "OpenAI": "OpenAI (ChatGPT)",
            "Anthropic": "Anthropic (Claude)", "Gemini": "Google (Gemini)"}

SERVICES = {
    "Groq": Service({"openai/gpt-oss-20b": "GPT-OSS 20B", "openai/gpt-oss-120b": "GPT-OSS 120B",
                     "qwen/qwen3.8-27b": "Qwen 3.8 27B (préversion)"},
                    "https://console.groq.com/keys", "https://console.groq.com/docs/your-data"),
    "OpenAI": Service({"gpt-5.4-mini": "GPT-5.4 mini", "gpt-5.5": "GPT-5.5"}, "https://platform.openai.com/api-keys",
                      "https://developers.openai.com/api/docs/guides/your-data", "https://api.openai.com/v1"),
    "Anthropic": Service({"claude-haiku-4-5-20251001": "Claude Haiku 4.5", "claude-sonnet-4-6": "Claude Sonnet 4.6"}, "https://platform.claude.com/settings/keys",
                         "https://privacy.anthropic.com/", "https://api.anthropic.com/v1"),
    "Gemini": Service({"gemini-3.1-flash-lite": "Gemini 3.1 Flash-Lite", "gemini-3.5-flash-lite": "Gemini 3.5 Flash-Lite"}, "https://aistudio.google.com/apikey",
                      "https://ai.google.dev/gemini-api/terms", "https://generativelanguage.googleapis.com/v1beta"),
}


class ErreurService(RuntimeError):
    """Seuls des messages locaux peuvent être présentés à l’utilisateur."""


def _requete(nom, cle, modele, chemin, corps=None):
    if not cle or not cle.isascii() or not cle.isprintable() or ' ' in cle:
        raise CleGroqRefusee("Format de clé invalide.")
    if modele not in SERVICES[nom].modeles:
        raise ErreurService("Modèle incompatible.")
    if quota.en_pause(modele):
        raise ErreurService("Quota atteint. Patientez avant de réessayer.")
    entetes = {"Authorization": f"Bearer {cle}"}
    if nom == "Anthropic":
        entetes = {"x-api-key": cle, "anthropic-version": "2023-06-01"}
    elif nom == "Gemini":
        entetes = {"x-goog-api-key": cle}
    try:
        reponse = httpx.request(
            "GET" if corps is None else "POST", SERVICES[nom].api + chemin,
            headers=entetes, json=corps, timeout=5 if corps is None else 20,
            follow_redirects=False, trust_env=False,
        )
    except httpx.TimeoutException:
        raise ErreurService("Délai de réponse dépassé.") from None
    except httpx.HTTPError:
        raise ErreurService("Connexion indisponible.") from None
    code = reponse.status_code
    if code in (401, 403) or (nom == "Gemini" and code == 400 and "API_KEY_INVALID" in reponse.text):
        raise CleGroqRefusee("Clé refusée ou droits insuffisants.")
    if code == 429:
        quota.enregistrer(modele, reponse.headers, limite=True)
        raise ErreurService("Quota atteint. Patientez avant de réessayer.")
    if code in (408, 504):
        raise ErreurService("Délai de réponse dépassé.")
    if code >= 500:
        raise ErreurService("Service temporairement indisponible.")
    if code != 200:
        raise ErreurService("Modèle inaccessible ou requête incompatible.")
    quota.enregistrer(modele, reponse.headers)
    try:
        donnees = reponse.json()
    except ValueError:
        donnees = None
    if not isinstance(donnees, dict):
        raise ErreurService("Réponse du fournisseur illisible.")
    return donnees


def verifier_cle(nom, cle):
    if nom == "Groq":
        return verifier_cle_groq(cle)
    modele = SERVICES[nom].principal
    info = _requete(nom, cle, modele, "/models/" + modele)
    if nom == "Gemini":
        if info.get("name") != "models/" + modele or "generateContent" not in (info.get("supportedGenerationMethods") or []):
            raise ErreurService("Modèle incompatible avec la génération.")
    elif not info.get("id"):
        raise ErreurService("Modèle non identifié.")


def _texte(blocs):
    textes = [b["text"] for b in blocs if isinstance(b.get("text"), str) and not b.get("thought")]
    texte = "\n".join(textes).strip()
    if not texte:
        raise ReponseGroqVide("Réponse vide.")
    return texte


def generer(nom, messages, *, cle_api, modele):
    if modele not in SERVICES[nom].modeles or not messages:
        raise ErreurService("Modèle ou messages incompatibles.")
    if nom == "Groq":
        return generer_reponse_groq(messages, cle_api=cle_api, modele=modele)
    systeme = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
    dialogue = [m for m in messages if m["role"] != "system"]
    try:
        if nom == "OpenAI":
            # Prototype 7a60624, adapté à la chaîne auditée de la V2.1.
            rep = _requete(nom, cle_api, modele, "/responses", {
                "model": modele, "input": list(messages), "max_output_tokens": 1024, "store": False,
            })
            if rep["status"] == "completed":
                return _texte(b for item in rep["output"] if item["type"] == "message"
                              for b in item["content"] if b["type"] == "output_text")
        elif nom == "Anthropic":
            rep = _requete(nom, cle_api, modele, "/messages", {
                "model": modele, "system": systeme, "messages": dialogue, "max_tokens": 1024,
            })
            if rep["stop_reason"] == "end_turn":
                return _texte(b for b in rep["content"] if b["type"] == "text")
        else:
            rep = _requete(nom, cle_api, modele, f"/models/{modele}:generateContent", {
                "systemInstruction": {"parts": [{"text": systeme}]},
                "contents": [{"role": "model" if m["role"] == "assistant" else "user",
                              "parts": [{"text": m["content"]}]} for m in dialogue],
                "generationConfig": {"maxOutputTokens": 1024},
            })
            choix = rep["candidates"][0]
            if choix["finishReason"] == "STOP":
                return _texte(choix["content"]["parts"])
    except (KeyError, IndexError, TypeError, AttributeError):
        raise ErreurService("Réponse du fournisseur illisible.") from None
    raise GenerationGroqInterrompue("Réponse interrompue.")
