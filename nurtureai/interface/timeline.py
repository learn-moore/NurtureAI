from textwrap import wrap

import plotly.graph_objects as go
import streamlit as st


LIBELLES_POSITIONS = {
    "upcoming": "Période à venir",
    "current": "Période en cours",
    "past": "Période passée",
    "unknown": "Position indéterminée",
}

COULEURS_POSITIONS = {
    "upcoming": "#5457A6",
    "current": "#167669",
    "past": "#64748B",
    "unknown": "#64748B",
}


def afficher_graphique_timeline(
    elements: tuple[dict, ...], jours_sa: int | None
) -> None:
    """Affiche les fenêtres des étapes et situe le repère actuel s’il est connu.

    Les positions sont tracées en jours SA et l’axe affiche des semaines SA.
    """
    if not elements:
        return

    etapes = [element["etape"] for element in elements]
    fenetres = [etape["window"] for etape in etapes]
    positions = [element["position"] for element in elements]
    fin_affichage = ((max(fenetre["end"] for fenetre in fenetres) + 35) // 35) * 35
    graduations = list(range(0, fin_affichage + 1, 35))

    figure = go.Figure(
        go.Bar(
            orientation="h",
            y=[etape["id"] for etape in etapes],
            base=[fenetre["start"] for fenetre in fenetres],
            # Les deux jours aux bornes font partie de la fenêtre graphique.
            x=[fenetre["end"] - fenetre["start"] + 1 for fenetre in fenetres],
            marker_color=[COULEURS_POSITIONS[position] for position in positions],
            customdata=[
                [etape["title"], etape["when"], LIBELLES_POSITIONS[position]]
                for etape, position in zip(etapes, positions)
            ],
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>%{customdata[1]}"
                "<br>%{customdata[2]}<extra></extra>"
            ),
        )
    )
    figure.update_yaxes(
        autorange="reversed",
        tickmode="array",
        tickvals=[etape["id"] for etape in etapes],
        ticktext=["<br>".join(wrap(etape["title"], width=19)) for etape in etapes],
        automargin=True,
        fixedrange=True,
    )
    figure.update_xaxes(
        range=[0, fin_affichage],
        tickmode="array",
        tickvals=graduations,
        ticktext=[f"{jour // 7} SA" for jour in graduations],
        fixedrange=True,
    )
    figure.update_layout(
        height=110 + 58 * len(etapes),
        margin=dict(t=16, r=20, b=36, l=12),
        showlegend=False,
    )

    if jours_sa is not None:
        semaines, jours = divmod(jours_sa, 7)
        if jours_sa < fin_affichage:
            figure.add_vline(x=jours_sa, line_color="#D65F32", line_width=2)
            st.caption(f"Trait orange · Repère actuel à {semaines} SA + {jours} jours.")
        else:
            st.caption(f"Repère actuel à {semaines} SA + {jours} jours, au-delà de l’échelle affichée.")

    st.plotly_chart(
        figure,
        config={"displayModeBar": False},
        key="graphique_timeline_grossesse",
    )
