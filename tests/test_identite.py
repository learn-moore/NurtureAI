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
    information = next(c for c in app.main.caption if c.value.startswith("NurtureAI fournit"))
    apropos = next(e for e in app.main.expander if e.label == "À propos de NurtureAI")
    assert list(app.main).index(information) < list(app.main).index(apropos)
    debut = date_paris() - timedelta(days=12)
    profil = UserProfile().demarrer_parcours("conception", debut)
    app.session_state["profil"] = profil.renseigner_reperes_actifs(ConceptionJourney(debut))
    app.run()
    assert not app.exception
    assert any("Jour 13 du cycle" in h.proto.body for h in app.get("html"))
    assert app.button(key="accueil_reprendre_suivi")
    assert any(l.proto.label == "Voir les repères du mois" for l in app.get("page_link"))


def test_styles_ecrans_et_avatar(monkeypatch, tmp_path):
    html = []
    monkeypatch.setattr(identite.st, "html", html.append)
    identite.styles_ecrans()
    assert "IMAGE_" not in html[0] and "MOTIF" not in html[0]
    assert "data:image/svg+xml;base64," in html[0]
    assert identite.avatar_assistant().endswith("avatar-assistant-128.png")
    monkeypatch.setattr(identite, "KIT", tmp_path)
    assert identite.avatar_assistant() is None
    identite.styles_ecrans()
    assert "data:image/" not in html[-1]


def test_bandeaux_conservent_titres_et_navigation(monkeypatch):
    from nurtureai.stockage import stockage_navigateur

    def vide(*args, **kwargs):
        return {"lecture": "ok", "texte": "", "erreur_operation": None}

    monkeypatch.setattr(stockage_navigateur, "afficher_stockage_navigateur", vide)
    monkeypatch.setattr(stockage_navigateur, "lire_sauvegarde_initiale", vide)
    app = AppTest.from_file("../app.py", default_timeout=10).run()
    profil = UserProfile().demarrer_parcours("pregnancy", date_paris())
    app.session_state["profil"] = profil
    for route, titre in (
        ("mon_suivi", "Mon parcours actif"),
        ("page_calendrier", "Calendrier du parcours"),
        ("mes_rendez_vous", "Mes rendez-vous"),
        ("outils_simulation", ":material/calculate: Outils de simulation"),
        ("page_assistant", "Assistant documentaire"),
        ("evolution", ":material/child_care: Bébé semaine par semaine"),
    ):
        app.switch_page(f"ecrans/{route}.py").run()
        assert not app.exception
        assert titre in [e.value for e in (*app.title, *app.header, *app.subheader)]
        assert app.session_state["profil"] == profil


def test_pictogrammes_donnees():
    from nurtureai.interface.identite import KIT
    from xml.etree import ElementTree

    for nom in ("sauvegarde", "export", "import", "effacer"):
        for couleur in ("vert", "creme"):
            svg = KIT / "icones-interface" / couleur / f"{nom}.svg"
            assert ElementTree.parse(svg).getroot().get("viewBox") == "0 0 24 24"
        for taille in (128, 256):
            fichier = KIT / "icones-interface/vert" / f"{nom}-{taille}.png"
            assert fichier.is_file()
