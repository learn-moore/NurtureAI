import tomllib
from datetime import timedelta

from streamlit.testing.v1 import AppTest

from nurtureai.interface import identite
from nurtureai.interface.calendrier import date_paris
from nurtureai.modeles import ConceptionJourney, UserProfile


def test_theme_et_ressources():
    kit = identite.KIT
    theme = kit.parents[2] / ".streamlit/config.toml"
    assert tomllib.loads(theme.read_text()) == tomllib.loads(
        (kit / "streamlit/.streamlit/config.toml").read_text()
    )
    assert (kit / "icones-application/favicon-32.png").is_file()
    for nom in ("logos/nurtureai-horizontal", "logos/nurtureai-symbole",
                "motif/motif-bandeau", "icones-interface/vert/calendrier",
                "icones-interface/vert/suivi", "icones-interface/vert/assistant",
                "icones-interface/vert/rendez-vous"):
        assert identite.image_svg(nom + ".svg").startswith("data:image/svg+xml;base64,")


def test_accueil_conception_et_repli_sans_kit(monkeypatch, tmp_path):
    from nurtureai.stockage import stockage_navigateur

    def vide(*args, **kwargs):
        return {"lecture": "ok", "texte": "", "erreur_operation": None}

    monkeypatch.setattr(stockage_navigateur, "afficher_stockage_navigateur", vide)
    monkeypatch.setattr(stockage_navigateur, "lire_sauvegarde_initiale", vide)
    monkeypatch.setattr(identite, "KIT", tmp_path)
    app = AppTest.from_file("../app.py").run()
    assert not app.exception
    assert app.button(key="accueil_demarrer_conception")
    debut = date_paris() - timedelta(days=12)
    profil = UserProfile().demarrer_parcours("conception", debut)
    app.session_state["profil"] = profil.renseigner_reperes_actifs(ConceptionJourney(debut))
    app.run()
    assert not app.exception
    assert any("Jour 13 du cycle" in h.proto.body for h in app.get("html"))
    assert app.button(key="accueil_reprendre_suivi")
    assert any(l.proto.label == "Voir les repères du mois" for l in app.get("page_link"))
