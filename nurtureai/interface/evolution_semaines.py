"""Composant de lecture des semaines. Guide intégré et aperçu indépendant."""
from base64 import b64encode

import streamlit as st

from nurtureai.interface.identite import KIT
from nurtureai.suivi.evolution_semaines import ILLUSTRATIONS, charger_serie_candidate, situer_semaine

IDENTITE = {
    "sources": KIT / "icones-interface/vert/sources.svg",
    "suivi": KIT / "icones-interface/vert/suivi.svg",
    "motif-bandeau": KIT / "motif/motif-bandeau.svg",
    "nurtureai-horizontal-fond-sombre": KIT / "logos/nurtureai-horizontal-fond-sombre.svg",
}


def _svg(nom):
    contenu = IDENTITE[nom].read_bytes()
    return "data:image/svg+xml;base64," + b64encode(contenu).decode("ascii")


def bandeau_apercu():
    """Identité limitée à la prévisualisation, sans modifier le thème Streamlit."""
    st.html(f"""
        <div style="background:#357960 url('{_svg("motif-bandeau")}') center/cover;
                    border-radius:16px; padding:10px 16px">
            <img src="{_svg("nurtureai-horizontal-fond-sombre")}" alt="NurtureAI"
                 style="display:block;width:min(204px,100%);background:#357960;border-radius:12px">
        </div>""")


def repere_visuel(icone, libelle):
    st.html(f"""<div style="display:flex;align-items:center;gap:8px;
            width:fit-content;padding:5px 12px;border-radius:16px;
            background:#DCEBE3;color:#1F3D33;font-size:0.9rem;font-weight:600">
            <img src="{_svg(icone)}" alt="" width="20" height="20">{libelle}</div>""")


def dimension(mm):
    valeur, unite = (mm, "mm") if mm < 100 else (mm / 10, "cm")
    return f"{valeur:g}".replace(".", ",") + " " + unite


def _choisir(cle, semaine):
    st.session_state[cle] = semaine


def navigation(serie, semaine, jours_sa):
    options = list(range(len(serie["fiches"])))
    cle = f"evolution_sa_{jours_sa}"
    sa = st.selectbox("Semaines d’aménorrhée révolues", options,
                      index=semaine, format_func=lambda n: f"{n} SA", key=cle)
    position = options.index(sa)
    with st.container(horizontal=True, vertical_alignment="center"):
        st.button("Précédente", disabled=position == 0,
                  on_click=_choisir, args=(cle, options[max(0, position - 1)]))
        st.button("Suivante",
                  disabled=position == len(options) - 1,
                  on_click=_choisir, args=(cle, options[min(len(options) - 1, position + 1)]))
    return sa


def afficher_evolution(serie, jours_sa=None):
    st.html("""<style>
        .st-key-comparatif_semaine {
            padding: 1rem; border-radius: 16px; background: #DCEBE3; color: #1F3D33;
        }
        .st-key-comparatif_semaine :is(p, strong, label, [data-testid="stMetricValue"]) {
            color: #1F3D33;
        }
    </style>""")
    actuelle = situer_semaine(serie, jours_sa)
    semaine = actuelle["week_sa"] if actuelle else 0
    if jours_sa is not None and actuelle is None:
        st.info("Le repère enregistré dépasse la fin du guide. Exploration libre.")
    elif actuelle:
        st.caption(f"Repère estimé du parcours · {semaine} SA + {jours_sa % 7} j") # type: ignore
    sa = navigation(serie, semaine, jours_sa)
    if actuelle and sa != semaine:
        st.button(f"Revenir à ma semaine · {semaine} SA", icon=":material/today:",
                  on_click=_choisir, args=(f"evolution_sa_{jours_sa}", semaine))
    fiche = serie["fiches"][sa]
    with st.container(border=True):
        periode = "Borne du guide" if sa == 42 else f"Du jour {sa * 7} au jour {sa * 7 + 6}"
        repere_visuel("suivi", f"{sa} SA · {periode}")
        st.subheader(fiche["title"])
        visuel = fiche["illustration"]
        st.image(str(ILLUSTRATIONS / visuel["file"]), width="stretch")
        st.caption(visuel["caption"])
        st.write(fiche["body"])
        mesure = fiche["measure"]
        refs = [fiche["reference"]]
        if sa == 40:
            refs.append("dpa")
        if mesure:
            refs.append(mesure["reference"])
            if sa in (8, 9):
                refs.append("pieces")
            axe = "tête-fesses" if mesure["axis"] == "tete_fesses" else "tête-talons"
            objet = mesure["comparison"]
            with st.container(key="comparatif_semaine"):
                gauche, droite = st.columns(2, vertical_alignment="center")
            gauche.metric(f"Longueur {axe} estimative", "≈ " + dimension(mesure["length_mm"]))
            droite.markdown(f"**{objet['object']}**")
            droite.write(f"{objet['dimension'].capitalize()} · {dimension(objet['mm'])}")
            if sa in (19, 20):
                st.info("À 20 SA, la mesure inclut les jambes. La différence avec 19 SA ne représente pas la croissance en sept jours.")
            if sa in (24, 25):
                st.info("L’écart entre 24 et 25 SA figure dans la source. Il ne permet pas de déduire la croissance de votre bébé en une semaine.")
            st.caption("Les dessins ne sont pas à la même échelle. Seules les dimensions indiquées sont comparées.")
        elif sa < 6:
            st.caption("Pas de comparaison de taille retenue à ce stade.")
        st.caption("Ces repères décrivent une période approximative. Ils ne permettent pas d’interpréter une échographie individuelle.")
        with st.expander("Sources et méthode"):
            repere_visuel("sources", "Références de la fiche")
            for ref in refs:
                titre, url = serie["sources"][ref]
                st.link_button(titre, url)
            if mesure:
                st.text(mesure["section"])
                st.caption("Valeurs documentaires arrondies. Les points hebdomadaires ne constituent pas une courbe de croissance.")


if __name__ == "__main__":
    st.set_page_config(page_title="NurtureAI · Relecture des semaines")
    bandeau_apercu()
    st.title("Le développement semaine par semaine")
    st.caption("Aperçu éditorial · Version de travail du lot D")
    afficher_evolution(charger_serie_candidate())
