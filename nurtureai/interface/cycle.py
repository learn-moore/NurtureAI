import plotly.graph_objects as go
import streamlit as st

from nurtureai.suivi.calculs import ReperesDiagrammeCycle, simuler_fenetre_fertile


def afficher_diagramme_cycle(
    reperes: ReperesDiagrammeCycle, *, simulation: bool = False, tests_lh=None
) -> None:
    """Affiche les repères du cycle dans une figure polaire.

    Le simulateur affiche directement la fenêtre fertile, sans marqueur du jour actuel.
    """
    st.markdown("**Cycle simulé**" if simulation else "**Cycle de référence**")
    st.caption(
        f"Durée moyenne saisie de {reperes.duree_cycle} jours. "
        f"Début des règles le {reperes.debut_regles_declare:%d/%m/%Y} (J1)."
    )

    dernier_jour_regles = reperes.jours_regles_estimes.stop - 1
    figure = go.Figure()
    # Les bornes des secteurs sont des décalages depuis J1, convertis en degrés.
    segments = (
        (0, 1, "Début des règles simulé (J1)" if simulation else "Début des règles déclaré (J1)", "#95405A"),
        (1, dernier_jour_regles, "Jours de règles estimés", "#F2A488"),
        (dernier_jour_regles, reperes.duree_cycle, "Reste du cycle de référence", "#B9D7C8"),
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

    jour = None if simulation else reperes.jour_dans_cycle_de_reference
    if jour is not None:
        figure.add_scatterpolar(
            r=[0.78],
            theta=[(jour - 0.5) / reperes.duree_cycle * 360],
            mode="markers",
            name=f"Jour actuel (J{jour})",
            marker=dict(
                symbol="circle", size=13, color="#1F3D33",
                line=dict(color="white", width=2),
            ),
            hovertemplate="%{fullData.name}<extra></extra>",
        )

    if reperes.prochaines_regles_estimees is not None:
        figure.add_scatterpolar(
            r=[1.18],
            theta=[0],
            mode="markers",
            name=f"Prochaines règles estimées le {reperes.prochaines_regles_estimees:%d/%m/%Y}",
            marker=dict(
                symbol="diamond", size=12, color="#95405A",
                line=dict(color="white", width=2),
            ),
            hovertemplate="%{fullData.name}<extra></extra>",
        )

    if jour is not None:
        st.caption(f"Le point indique le jour actuel, J{jour}.")
    if reperes.prochaines_regles_estimees is not None:
        st.caption("Le losange indique le début estimé des prochaines règles.")

    if simulation or st.toggle(
        "Afficher la simulation d’ovulation et de fenêtre fertile",
        key="conception_diagramme_simulation",
    ):
        if not simulation:
            st.caption(
                "Simulation pédagogique à partir de la durée moyenne saisie. "
                "Les dates peuvent varier d’un cycle à l’autre."
            )
            st.warning(
                "Les estimations calendaires sont trop incertaines pour guider les "
                "rapports sexuels ou servir de méthode contraceptive."
            )
            st.markdown(
                "[HAS, limites des méthodes de prédiction (R28)]"
                "(https://www.has-sante.fr/jcms/p_3632767/fr/sante-sexuelle-et-reproductive-volet-1-fertilite-et-sante-globale-volet-2-infertilite-exploration-en-1ere-intention)"
            )
        try:
            fenetre = simuler_fenetre_fertile(
                reperes.debut_regles_declare, reperes.duree_cycle
            )
        except OverflowError:
            st.info("La durée saisie dépasse la plage de dates du simulateur.")
        else:
            if fenetre is None:
                st.info("La convention ne peut pas placer ses six jours dans ce cycle.")
            else:
                if not simulation:
                    st.write(
                        f"**Arc vert · Fenêtre fertile simulée** du {fenetre.debut:%d/%m/%Y} "
                        f"au {fenetre.ovulation:%d/%m/%Y}, de J{fenetre.premier_jour} "
                        f"à J{fenetre.jour_ovulation} inclus."
                    )
                    st.write(
                        f"**Étoile · Ovulation simulée** le {fenetre.ovulation:%d/%m/%Y} "
                        f"(J{fenetre.jour_ovulation})."
                    )
                figure.add_barpolar(
                    r=[0.13],
                    base=[0.98],
                    theta=[(fenetre.jour_ovulation - 3) / reperes.duree_cycle * 360],
                    width=[6 / reperes.duree_cycle * 360],
                    name="Fenêtre fertile simulée",
                    marker_color="#258879",
                    hovertemplate=(
                        f"Fenêtre fertile simulée du {fenetre.debut:%d/%m/%Y} "
                        f"au {fenetre.ovulation:%d/%m/%Y}<extra></extra>"
                    ),
                )
                figure.add_scatterpolar(
                    r=[1.05],
                    theta=[(fenetre.jour_ovulation - 0.5) / reperes.duree_cycle * 360],
                    mode="markers",
                    name="Ovulation simulée",
                    marker=dict(
                        symbol="star", size=16, color="#10564E",
                        line=dict(color="white", width=2),
                    ),
                    hovertemplate=(
                        f"Ovulation simulée le {fenetre.ovulation:%d/%m/%Y} "
                        f"(J{fenetre.jour_ovulation})<extra></extra>"
                    ),
                )

    points = []
    for date_test, resultats in (tests_lh or {}).items():
        decalage = (date_test - reperes.debut_regles_declare).days
        if not simulation and 0 <= decalage < reperes.duree_cycle:
            points.append(((decalage + 0.5) * 360 / reperes.duree_cycle,
                           f"J{decalage + 1} · {date_test:%d/%m} · " + " / ".join(resultats)))
    if points:
        st.caption("Carré bleu · Tests LH déclarés")
        figure.add_scatterpolar(
            r=[0.49] * len(points), theta=[angle for angle, _ in points],
            text=[texte for _, texte in points], mode="markers", name="Tests LH",
            marker=dict(symbol="square", size=11, color="#154A82", line=dict(color="white", width=1)),
            hovertemplate="%{text}<extra></extra>",
        )
        with st.expander("Tests LH du diagramme"):
            for _, texte in points:
                st.write(texte)

    graduations = sorted({reperes.duree_cycle * quart // 4 for quart in range(4)})
    figure.update_layout(
        barmode="overlay",
        height=330,
        margin=dict(t=24, r=32, b=24, l=32),
        showlegend=False,
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(range=[0, 1.28], visible=False),
            angularaxis=dict(
                rotation=90,
                direction="clockwise",
                tickmode="array",
                tickvals=[(jour + 0.5) / reperes.duree_cycle * 360 for jour in graduations],
                ticktext=[f"J{jour + 1}" for jour in graduations],
                showgrid=False,
                showline=False,
                ticks="",
            ),
        ),
    )
    st.plotly_chart(
        figure,
        config={"displayModeBar": False},
        key="diagramme_cycle_simule" if simulation else "diagramme_cycle_actif",
    )
