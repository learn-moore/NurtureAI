"""Chaîne expérimentale sur des questions générales déjà orientées."""

from time import perf_counter

from laboratoires.essai_variantes_lexicales import MULTI, classer
from laboratoires.reponse_structuree import formater, traiter
from laboratoires.verification_semantique import auditer, auditer_groupe
from nurtureai.assistant.assistant_documentaire import GenerationIndisponible, ReponseInvalide
from nurtureai.assistant.generation_groq import (
    GenerationGroqInterrompue, ReponseGroqVide, RequeteGroqRefusee,
)

INCIDENTS = (GenerationIndisponible, GenerationGroqInterrompue, ReponseGroqVide,
             RequeteGroqRefusee, TimeoutError, ReponseInvalide)


def restituer(avant, volets, controles):
    """Retenir uniquement les volets dont toutes les affirmations ont été validées."""
    verdicts = {(c["volet"], c["position"]): c["verdict"] for c in controles}
    blocs, sources = [], {}
    retenus = 0
    for cle, titre in volets.items():
        faits = avant["volets"][cle]
        if not faits:
            contenu = "Précision absente des extraits."
        elif all(verdicts.get((cle, i)) == "etayee" for i in range(1, len(faits) + 1)):
            retenus += 1
            contenu = "\n".join(formater(f) for f in faits)
            for fait in faits:
                for preuve in fait["preuves"]:
                    sources[preuve["source"]] = None
        else:
            contenu = "Ce volet n’a pas pu être confirmé."
        blocs.append(titre + "\n" + contenu)
    if not retenus:
        return dict(statut="rejetee", reponse="Aucun volet n’a pu être confirmé.", sources=())
    return dict(statut="complete" if retenus == len(volets) else "partielle",
                reponse="\n\n".join(blocs),
                sources=tuple(s for s in avant["sources"] if s["id"] in sources))


def executer(question, volets, base, generer, verifier, *, avant_appel=None, groupe=False):
    """Séparer le diagnostic interne du seul résultat destiné à la restitution."""
    debut = perf_counter()
    mesures = {"generation": [], "verification": []}

    pauses = 0.0

    def mesurer(etape, appel):
        def chronometrer(messages):
            nonlocal pauses
            if avant_appel:
                attente = perf_counter()
                avant_appel()
                pauses += perf_counter() - attente
            depart = perf_counter()
            try:
                return appel(messages)
            finally:
                mesures[etape].append(perf_counter() - depart)
        return chronometrer

    rangs = classer(question, base, MULTI)
    recherche = perf_counter() - debut
    controles = []
    avant = None
    incident = None
    try:
        avant = traiter(question, volets, rangs, mesurer("generation", generer), phrases=True)
        if avant["statut"] in {"complete", "partielle"}:
            audit = auditer_groupe if groupe else auditer
            controles = audit(avant, mesurer("verification", verifier))["controles"]
            apres = restituer(avant, volets, controles)
        else:
            apres = {k: avant[k] for k in ("statut", "reponse", "sources")}
    except INCIDENTS as erreur:
        etape = "verification" if avant is not None else "generation"
        incident = getattr(erreur, "raison", type(erreur).__name__)
        apres = dict(statut=etape + "_indisponible",
                     reponse="La réponse n’a pas pu être contrôlée.", sources=())
    return dict(avant=avant, apres=apres, controles=controles, incident=incident,
                recherche=recherche, mesures=mesures, pauses=pauses, duree=perf_counter() - debut - pauses)
