"""Composant de lecture des semaines. Prévisualisation indépendante avant publication."""
import streamlit as st

from nurtureai.suivi.evolution_semaines import charger_serie_candidate, situer_semaine


def dimension(mm):
    valeur, unite = (mm, "mm") if mm < 100 else (mm / 10, "cm")
    return f"{valeur:g}".replace(".", ",") + " " + unite


def afficher_evolution(serie, jours_sa=None):
    actuelle = situer_semaine(serie, jours_sa)
    semaine = actuelle["week_sa"] if actuelle else 0
    cle = f"evolution_sa_{jours_sa}"
    if jours_sa is not None and actuelle is None:
        st.info("Le repère enregistré dépasse la fin du guide. Exploration libre.")
    elif actuelle:
        st.caption(f"Repère estimé du parcours · {semaine} SA + {jours_sa % 7} j")
    sa = st.selectbox("Semaines d’aménorrhée révolues", range(43), index=semaine,
                      format_func=lambda n: f"{n} SA", key=cle)
    fiche = serie["fiches"][sa]
    with st.container(border=True):
        st.caption(f"{sa} SA · " + ("Borne du guide" if sa == 42 else f"Du jour {sa * 7} au jour {sa * 7 + 6}"))
        st.subheader(fiche["title"])
        st.write(fiche["body"])
        mesure = fiche["measure"]
        refs = [fiche["reference"]]
        if mesure:
            refs.append(mesure["reference"])
            if sa in (8, 9):
                refs.append("pieces")
            axe = "tête-fesses" if mesure["axis"] == "tete_fesses" else "tête-talons"
            objet = mesure["comparison"]
            gauche, droite = st.columns(2)
            gauche.metric(f"Longueur {axe} estimative", "≈ " + dimension(mesure["length_mm"]))
            droite.markdown(f"**{objet['object']}**")
            droite.write(f"{objet['dimension'].capitalize()} · {dimension(objet['mm'])}")
            if sa in (19, 20):
                st.info("À 20 SA, la mesure inclut les jambes. La différence avec 19 SA ne représente pas la croissance en sept jours.")
            st.caption("Seule la longueur est comparée. Les objets courants peuvent avoir d’autres dimensions.")
        elif sa < 6:
            st.caption("Pas de comparaison de taille retenue à ce stade.")
        st.caption("Ces repères décrivent une période approximative. Ils ne permettent pas d’interpréter une échographie individuelle.")
        with st.expander("Sources et méthode"):
            for ref in refs:
                titre, url = serie["sources"][ref]
                st.link_button(titre, url)
            if mesure:
                st.text(mesure["section"])
                st.caption("Valeurs documentaires arrondies. Les points hebdomadaires ne constituent pas une courbe de croissance.")


if __name__ == "__main__":
    st.set_page_config(page_title="NurtureAI · Relecture des semaines")
    st.title("Le développement semaine par semaine")
    st.caption("Aperçu éditorial · Version de travail du lot D")
    afficher_evolution(charger_serie_candidate())
