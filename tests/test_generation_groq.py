import pytest
import httpx
from types import SimpleNamespace

from nurtureai.assistant import generation_groq
from nurtureai.assistant.assistant_documentaire import GenerationIndisponible


def test_generation_groq_transmet_parametres_et_ferme_client(monkeypatch):
    """Vérifie les paramètres de l’appel Groq, l’extraction du texte et la fermeture du client."""
    configuration = {}
    appels = []
    fermetures = []

    messages = (
        {"role": "system", "content": "Utilise les documents fournis."},
        {"role": "user", "content": "Question et documents fictifs."},
    )

    class FauxClient:
        def __init__(self, **options):
            """Capture la configuration du client et branche l’appel de complétion simulé."""
            configuration.update(options)
            self.chat = SimpleNamespace(
                completions=SimpleNamespace(create=self.creer)
            )

        def __enter__(self):
            """Renvoie le client simulé à l’entrée du gestionnaire de contexte."""
            return self

        def __exit__(self, type_erreur, erreur, trace):
            """Enregistre la fermeture du client après l’appel."""
            fermetures.append(True)

        def creer(self, **parametres):
            """Capture les paramètres de complétion et retourne une réponse complète fictive."""
            appels.append(parametres)
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        finish_reason="stop",
                        message=SimpleNamespace(
                            content="Réponse fictive [calendrier]."
                        ),
                    )
                ]
            )

    monkeypatch.setattr(generation_groq, "Groq", FauxClient)

    reponse = generation_groq.generer_reponse_groq(
        messages,
        cle_api="cle-fictive",
        modele="modele-fictif",
    )

    assert reponse == "Réponse fictive [calendrier]."
    assert configuration == {
        "api_key": "cle-fictive",
        "timeout": 20.0,
        "max_retries": 0,
    }
    assert appels == [
        {
            "model": "modele-fictif",
            "messages": list(messages),
            "max_completion_tokens": 1024,
            "stream": False,
        }
    ]
    assert fermetures == [True]

@pytest.mark.parametrize(
    "raison, texte, exception_attendue, erreur_attendue",
    [
        (
            None,
            None,
            generation_groq.ReponseGroqVide,
            "aucune réponse",
        ),
        (
            "length",
            "Texte interrompu [calendrier]",
            generation_groq.GenerationGroqInterrompue,
            "normalement",
        ),
        (
            "tool_calls",
            None,
            generation_groq.GenerationGroqInterrompue,
            "normalement",
        ),
        (
            "stop",
            None,
            generation_groq.ReponseGroqVide,
            "texte exploitable",
        ),
        (
            "stop",
            "",
            generation_groq.ReponseGroqVide,
            "texte exploitable",
        ),
        (
            "stop",
            "   ",
            generation_groq.ReponseGroqVide,
            "texte exploitable",
        ),
    ],
)
def test_generation_groq_refuse_reponse_inexploitable(
    monkeypatch,
    raison,
    texte,
    exception_attendue,
    erreur_attendue,
):
    """Vérifie que les sorties vides ou interrompues ne livrent aucun texte exploitable."""
    choix = []

    if raison is not None:
        choix.append(
            SimpleNamespace(
                finish_reason=raison,
                message=SimpleNamespace(content=texte),
            )
        )

    class FauxClient:
        def __init__(self, **options):
            """Configure une complétion qui renvoie les choix invalides préparés pour le test."""
            self.chat = SimpleNamespace(
                completions=SimpleNamespace(
                    create=lambda **parametres: SimpleNamespace(
                        choices=choix
                    )
                )
            )

        def __enter__(self):
            """Renvoie le client qui sert la réponse non exploitable."""
            return self

        def __exit__(self, type_erreur, erreur, trace):
            """Laisse remonter l’erreur éventuelle sans la supprimer."""
            return False

    monkeypatch.setattr(generation_groq, "Groq", FauxClient)

    with pytest.raises(exception_attendue, match=erreur_attendue):
        generation_groq.generer_reponse_groq(
            (
                {"role": "user", "content": "Question fictive"},
            ),
            cle_api="cle-fictive",
            modele="modele-fictif",
        )

@pytest.mark.parametrize(
    "statut, exception_attendue, message_attendu",
    [
        (
            None,
            GenerationIndisponible,
            "Connexion à Groq indisponible.",
        ),
        (
            408,
            GenerationIndisponible,
            "Service Groq temporairement indisponible.",
        ),
        (
            429,
            GenerationIndisponible,
            "Service Groq temporairement indisponible.",
        ),
        (
            503,
            GenerationIndisponible,
            "Service Groq temporairement indisponible.",
        ),
        (
            401,
            generation_groq.CleGroqRefusee,
            "La requête Groq a été refusée. Vérifier la configuration de la clé et du modèle.",
        ),
        (
            400,
            generation_groq.RequeteGroqRefusee,
            "La requête Groq a été refusée. Vérifier la configuration de la clé et du modèle.",
        ),
    ],
)
def test_generation_groq_traduit_erreurs(
    monkeypatch,
    statut,
    exception_attendue,
    message_attendu,
):
    """Vérifie la traduction des erreurs réseau et HTTP et la fermeture du client en échec."""
    requete = httpx.Request("POST", "https://example.org/generation")
    fermetures = []

    if statut is None:
        erreur_fournisseur = generation_groq.APIConnectionError(
            request=requete,
        )
    else:
        erreur_fournisseur = generation_groq.APIStatusError(
            "Détail technique fictif",
            response=httpx.Response(statut, request=requete),
            body={"detail": "Détail technique fictif"},
        )

    class FauxClient:
        def __init__(self, **options):
            """Branche une complétion simulée qui lèvera l’erreur du fournisseur."""
            self.chat = SimpleNamespace(
                completions=SimpleNamespace(create=self.creer)
            )

        def __enter__(self):
            """Renvoie le client simulant un échec."""
            return self

        def __exit__(self, type_erreur, erreur, trace):
            """Enregistre la fermeture et laisse l’exception se propager."""
            fermetures.append(True)
            return False

        def creer(self, **parametres):
            """Lève l’erreur réseau ou HTTP préparée pour le cas."""
            raise erreur_fournisseur

    monkeypatch.setattr(generation_groq, "Groq", FauxClient)

    with pytest.raises(exception_attendue) as erreur_capturee:
        generation_groq.generer_reponse_groq(
            ({"role": "user", "content": "Question fictive"},),
            cle_api="cle-fictive",
            modele="modele-fictif",
        )

    assert str(erreur_capturee.value) == message_attendu
    assert fermetures == [True]

@pytest.mark.parametrize(
    "messages, cle_api, modele, erreur_attendue",
    [
        ((), "cle-fictive", "modele-fictif", "messages"),
        (
            ({"role": "user", "content": "Question fictive"},),
            "",
            "modele-fictif",
            "clé API",
        ),
        (
            ({"role": "user", "content": "Question fictive"},),
            "   ",
            "modele-fictif",
            "clé API",
        ),
        (
            ({"role": "user", "content": "Question fictive"},),
            None,
            "modele-fictif",
            "clé API",
        ),
        (
            ({"role": "user", "content": "Question fictive"},),
            "cle-fictive",
            "",
            "modèle",
        ),
        (
            ({"role": "user", "content": "Question fictive"},),
            "cle-fictive",
            "   ",
            "modèle",
        ),
        (
            ({"role": "user", "content": "Question fictive"},),
            "cle-fictive",
            None,
            "modèle",
        ),
    ],
)
def test_generation_groq_refuse_configuration_avant_client(
    monkeypatch,
    messages,
    cle_api,
    modele,
    erreur_attendue,
):
    """Vérifie qu’une configuration invalide est refusée avant la création du client."""
    def creation_interdite(**options):
        """Fait échouer le test si un client est créé malgré une configuration invalide."""
        pytest.fail("Le client Groq ne devait pas être créé.")

    monkeypatch.setattr(generation_groq, "Groq", creation_interdite)

    with pytest.raises(ValueError, match=erreur_attendue):
        generation_groq.generer_reponse_groq(
            messages,
            cle_api=cle_api,
            modele=modele,
        )

def test_appel_rendez_vous_differe_et_transmet_messages(monkeypatch):
    """Vérifie que l’adaptateur de rendez-vous diffère l’appel et transmet les messages et la configuration reçus."""
    appels = []
    messages = ({"role": "user", "content": "Notes fictives."},)

    def faux_appel(messages, *, cle_api, modele):
        """Capture les messages, la clé et le modèle au moment de l’appel différé."""
        appels.append((messages, cle_api, modele))
        return "PREPARATION_AUTORISEE"

    monkeypatch.setattr(generation_groq, "generer_reponse_groq", faux_appel)

    appeler = generation_groq.creer_appel_groq_rendez_vous(
        cle_api="cle-fictive",
        modele="modele-fictif",
    )

    assert appels == []
    assert appeler(messages) == "PREPARATION_AUTORISEE"
    assert appels == [(messages, "cle-fictive", "modele-fictif")]


@pytest.mark.parametrize(
    "type_erreur",
    [
        generation_groq.RequeteGroqRefusee,
        generation_groq.GenerationGroqInterrompue,
        generation_groq.ReponseGroqVide,
    ],
)
def test_appel_rendez_vous_masque_erreur_fournisseur(monkeypatch, type_erreur):
    """Vérifie que les erreurs fournisseur sont remplacées par une indisponibilité sans détail technique."""
    def faux_appel(*args, **kwargs):
        """Lève l’erreur fournisseur paramétrée sans effectuer d’appel réseau."""
        raise type_erreur("DETAIL_TECHNIQUE_NON_PUBLIC")

    monkeypatch.setattr(generation_groq, "generer_reponse_groq", faux_appel)

    appeler = generation_groq.creer_appel_groq_rendez_vous(
        cle_api="cle-fictive",
        modele="modele-fictif",
    )

    with pytest.raises(GenerationIndisponible) as erreur:
        appeler(({"role": "user", "content": "Notes fictives."},))

    assert "DETAIL_TECHNIQUE_NON_PUBLIC" not in str(erreur.value)


@pytest.mark.parametrize(
    "statut, exception_attendue",
    [(200, None), (401, generation_groq.CleGroqRefusee), (403, generation_groq.CleGroqRefusee),
     (429, GenerationIndisponible), (503, GenerationIndisponible), (None, GenerationIndisponible)],
)
def test_verification_cle_lit_les_modeles_sans_generation(monkeypatch, statut, exception_attendue):
    """La vérification ne transmet que la clé, et distingue refus et indisponibilité."""
    from contextlib import nullcontext

    appels = []
    requete = httpx.Request("GET", "https://example.org/models")

    def lister():
        """Simule la lecture du catalogue des modèles ou une erreur du fournisseur."""
        appels.append("models.list")
        if statut is None:
            raise generation_groq.APIConnectionError(request=requete)
        if statut != 200:
            raise generation_groq.APIStatusError(
                "Détail fictif", response=httpx.Response(statut, request=requete), body=None,
            )

    def creer_client(**options):
        """Expose uniquement le catalogue des modèles au vérificateur."""
        assert options == {"api_key": "cle-fictive", "timeout": 5.0, "max_retries": 0}
        return nullcontext(SimpleNamespace(models=SimpleNamespace(list=lister)))

    monkeypatch.setattr(generation_groq, "Groq", creer_client)
    if exception_attendue is None:
        generation_groq.verifier_cle_groq("cle-fictive")
    else:
        with pytest.raises(exception_attendue):
            generation_groq.verifier_cle_groq("cle-fictive")
    assert appels == ["models.list"]
