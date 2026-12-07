import plotly.graph_objects as go
import streamlit as st

from calculs import ReperesDiagrammeCycle


def afficher_diagramme_cycle(reperes: ReperesDiagrammeCycle) -> None:
    st.markdown("**Cycle de référence**")
    st.caption(
        f"Durée moyenne saisie de {reperes.duree_cycle} jours. "
        f"Début des règles déclaré le {reperes.debut_regles_declare:%d/%m/%Y} (J1)."
    )

    dernier_jour_regles = reperes.jours_regles_estimes.stop - 1
    figure = go.Figure()
    segments = (
        (0, 1, "Début des règles déclaré (J1)", "#9F2B51"),
        (1, dernier_jour_regles, "Jours de règles estimés", "#D98BA2"),
        (dernier_jour_regles, reperes.duree_cycle, "Reste du cycle de référence", "#B8C2D3"),
    )
    for debut, fin, libelle, couleur in segments:
        if debut == fin:
            continue
        largeur = (fin - debut) / reperes.duree_cycle * 360
        figure.add_barpolar(
            r=[0.28],
            base=[0.64],
            theta=[debut / reperes.duree_cycle * 360 + largeur / 2],
            width=[largeur],
            name=libelle,
            marker_color=couleur,
            hovertemplate="%{fullData.name}<extra></extra>",
        )

    if reperes.jours_regles_estimes:
        st.caption(
            "J2 est un jour de règles estimé."
            if dernier_jour_regles == 2
            else f"Les jours de règles estimés vont de J2 à J{dernier_jour_regles}."
        )

    jour = reperes.jour_dans_cycle_de_reference
    if jour is not None:
        figure.add_scatterpolar(
            r=[0.78],
            theta=[(jour - 0.5) / reperes.duree_cycle * 360],
            mode="markers",
            name=f"Jour actuel (J{jour})",
            marker=dict(
                symbol="circle", size=13, color="#17273B",
                line=dict(color="white", width=2),
            ),
            hovertemplate="%{fullData.name}<extra></extra>",
        )

    if reperes.prochaines_regles_estimees is not None:
        figure.add_scatterpolar(
            r=[1.06],
            theta=[0],
            mode="markers",
            name=f"Prochaines règles estimées le {reperes.prochaines_regles_estimees:%d/%m/%Y}",
            marker=dict(
                symbol="diamond", size=12, color="#9F2B51",
                line=dict(color="white", width=2),
            ),
            hovertemplate="%{fullData.name}<extra></extra>",
        )

    if jour is not None:
        st.caption(f"Le point indique le jour actuel, J{jour}.")
    if reperes.prochaines_regles_estimees is not None:
        st.caption("Le losange indique le début estimé des prochaines règles.")

    figure.update_layout(
        barmode="overlay",
        height=330,
        margin=dict(t=16, r=16, b=16, l=16),
        showlegend=False,
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(range=[0, 1.16], visible=False),
            angularaxis=dict(rotation=90, direction="clockwise", visible=False),
        ),
    )
    st.plotly_chart(
        figure,
        config={"displayModeBar": False},
        key="diagramme_cycle_actif",
    )
