"""Identité de l’application. Les images du kit restent locales."""
from base64 import b64encode
from html import escape
from pathlib import Path

import streamlit as st

ICONE_OUTILS = ":material/calculate:"
ICONE_SEMAINES = ":material/child_care:"
ICONES_NATIVES = {"outils": ICONE_OUTILS, "semaines": ICONE_SEMAINES}
KIT = Path(__file__).resolve().parents[2] / "donnees/candidats/identite_v2_2"


def image_svg(chemin: str) -> str:
    try:
        contenu = (KIT / chemin).read_bytes()
    except OSError:
        return ""
    return "data:image/svg+xml;base64," + b64encode(contenu).decode("ascii")


def configurer_identite(titre: str) -> None:
    favicon = KIT / "icones-application/favicon-32.png"
    logo = KIT / "logos/nurtureai-horizontal.svg"
    symbole = KIT / "logos/nurtureai-symbole.svg"
    st.set_page_config(
        page_title=f"{titre} · NurtureAI",
        page_icon=str(favicon) if favicon.is_file() else "🌱",
    )
    if logo.is_file():
        st.logo(str(logo), size="large", icon_image=str(symbole) if symbole.is_file() else None)
    else:
        st.sidebar.markdown("**NurtureAI**")

    icones = {
        "mon_suivi": "suivi", "calendrier": "calendrier",
        "assistant": "assistant", "mes_rendez_vous": "rendez-vous",
    }
    # Les liens et leurs libellés restent natifs, avec les icônes Material en repli.
    navigation = ""
    for route, nom in icones.items():
        image = image_svg(f"icones-interface/vert/{nom}.svg")
        if image:
            navigation += (
                f'[data-testid="stSidebarNavLink"][href$="/{route}"] [data-testid="stIconMaterial"]'
                '{width:1.25rem;height:1.25rem;font-size:0;'
                f'background:center/contain no-repeat url("{image}");}}'
            )
    st.html("<style>" + navigation + """
    [data-testid="stSidebarNav"] a {border-radius: .75rem; min-height: 2.6rem}
    [data-testid="stSidebarNav"] a[aria-current="page"] {background: #FBF6EF; color: #1F3D33}
    [data-testid="stSidebarNav"] a[aria-current="page"] span {font-weight: 600}
    [data-testid="stSidebarHeader"] img {max-width: 100%; object-fit: contain}
    [data-testid="stSidebarLogo"] {height: 3.2rem; max-height: 3.2rem}
    [data-testid="stSidebarHeader"] {padding-top: .6rem; padding-bottom: .6rem}
    </style>
    """)


def style_accueil() -> None:
    motif = image_svg("motif/motif-bandeau.svg")
    st.html("""<style>
    .st-key-bienvenue, .st-key-parcours {
        border-radius: 1.4rem; padding: clamp(1.25rem,4vw,2.1rem);
        color: #FBF6EF; background-color: #1F3D33;
        background-image: linear-gradient(95deg,#1F3D33 12%,#1F3D33F7 49%,#1F3D3322 100%),url('MOTIF');
        background-position: right center; background-size: cover;
    }
    :is(.st-key-bienvenue,.st-key-parcours) :is(h1,h2,h3,p) {color: #FBF6EF}
    :is(.st-key-bienvenue,.st-key-parcours) h2 {
        font: 600 .78rem/1.3 sans-serif; letter-spacing: .14em;
        text-transform: uppercase; color: #DCEBE3; padding: 0;
    }
    :is(.st-key-bienvenue,.st-key-parcours) h3 {
        font: 500 clamp(2rem,4vw,2.8rem)/1.12 Georgia,serif;
        padding: 0; letter-spacing: -.025em;
    }
    :is(.st-key-bienvenue,.st-key-parcours) p {max-width: 32rem}
    .st-key-parcours a {background: #FBF6EF; border-radius: .7rem; width: fit-content; max-width: 100%}
    .st-key-parcours a :is(span,div,p) {white-space: normal; min-width: 0; overflow-wrap: anywhere}
    .st-key-parcours a:focus-visible {outline: 3px solid #F2A488}
    .st-key-parcours a :is(p,span), .st-key-parcours button p {color: #1F3D33}
    .st-key-parcours button {background: #F2A488; border-color: #F2A488; color: #1F3D33}
    .st-key-parcours button:hover {background: #FFD0BB; color: #1F3D33}
    .st-key-parcours button:focus-visible {outline: 3px solid #FBF6EF}
    :is(.st-key-choix_conception,.st-key-choix_grossesse,.st-key-prochain) {
        background: #FFFCF8; padding: 1.25rem; border-radius: 1.15rem; border: 1px solid #DFE2D9;
    }
    .na-titre {display:flex; align-items:center; gap:.75rem; color:#1F3D33;
               font: 600 1.32rem/1.2 Georgia,serif}
    .na-titre img {flex-shrink:0; height:2.7rem; width:2.7rem; background:#DCEBE3; padding:.53rem; border-radius:50%}
    .st-key-choix_grossesse .na-titre img {background:#FCE1D2}
    .na-repere {font-size:1.12rem; font-weight:600; color:#FBC6AE}
    @media (max-width: 620px) {
        .na-titre {font-size: 1.12rem}
        .st-key-bienvenue, .st-key-parcours {
            background-image: linear-gradient(95deg,#1F3D33 10%,#1F3D33CB 90%),url('MOTIF')
        }
    }
    </style>""".replace("MOTIF", motif))


def titre_carte(icone: str, titre: str) -> None:
    image = image_svg(f"icones-interface/vert/{icone}.svg")
    pictogramme = f'<img alt="" src="{image}">' if image else ""
    st.html(f'<div class="na-titre" role="heading" aria-level="3">{pictogramme}{escape(titre)}</div>')


def titre_page(titre: str, icone: str, niveau: str = "subheader") -> None:
    """Conserve les titres natifs et leur niveau dans un bandeau commun."""
    with st.container(key=f"bandeau_{icone}"):
        if icone in ICONES_NATIVES:
            titre = f"{ICONES_NATIVES[icone]} {titre}"
        getattr(st, niveau)(titre, anchor=False)


def avatar_assistant():
    avatar = KIT / "icones-application/avatar-assistant-128.png"
    return str(avatar) if avatar.is_file() else None


def styles_ecrans() -> None:
    """Les styles spécifiques sont limités aux conteneurs nommés de l’application."""
    styles = (Path(__file__).with_name("identite.css")).read_text(encoding="utf-8")
    styles = styles.replace("MOTIF", image_svg("motif/motif-bandeau.svg"))
    for icone in ("suivi", "assistant", "calendrier", "rendez-vous", "sources",
                  "donnees", "export", "alerte", "sauvegarde", "import", "effacer"):
        for couleur in ("creme", "vert"):
            jeton = f"IMAGE_{couleur}_{icone}"
            if jeton in styles:
                styles = styles.replace(jeton, image_svg(f"icones-interface/{couleur}/{icone}.svg"))
    st.html(f"<style>{styles}</style>")
