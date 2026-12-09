from collections import Counter
from datetime import date

import plotly.graph_objects as go
import streamlit as st

from nurtureai.suivi.calendrier import (
    EvenementCalendrier,
    construire_grille_mois,
    dpa_du_mois,
    prochaines_regles_du_mois,
    regles_du_mois,
    rendez_vous_du_mois,
)
from nurtureai.interface.etat_session import changer_mois_calendrier
from nurtureai.rendez_vous.fiches_rendez_vous import (
    LIBELLES_TYPES as types_rdv,
    exporter_fiche_texte,
)
from nurtureai.modeles import ConceptionJourney, PregnancyJourney, UserProfile


def afficher_grille_graphique(
    grille: tuple[tuple[date | None, ...], ...],
    jours_semaine: tuple[str, ...],
    evenements_par_jour: dict[date, EvenementCalendrier],
    rendez_vous_par_jour: dict[date, int],
) -> None:
    """Trace le mois avec une couleur par nature de repère et un compteur de rendez-vous par jour."""
    couleurs = []
    libelles = []
    details = []
    for semaine in grille:
        couleurs_semaine = []
        libelles_semaine = []
        details_semaine = []
        for jour in semaine:
            if jour is None:
                couleurs_semaine.append(None)
                libelles_semaine.append("")
                details_semaine.append("")
                continue

            evenement = evenements_par_jour.get(jour)
            nombre = rendez_vous_par_jour.get(jour, 0)
            code_couleur = 0
            info = [f"{jour:%d/%m/%Y}"]
            if evenement is not None:
                code_couleur = 1 if evenement.nature == "declared" else 2
                info.append(evenement.libelle)
            if nombre:
                info.append(f"{nombre} rendez-vous")
            couleurs_semaine.append(code_couleur)
            libelles_semaine.append(f"{jour.day}<br>📅 {nombre}" if nombre else str(jour.day))
            details_semaine.append("<br>".join(info))

        couleurs.append(couleurs_semaine)
        libelles.append(libelles_semaine)
        details.append(details_semaine)

    figure = go.Figure(
        go.Heatmap(
            x=list(range(len(jours_semaine))),
            y=list(range(len(grille))),
            z=couleurs,
            zmin=0,
            zmax=2,
            colorscale=[(0, "#EAF0F7"), (0.5, "#DBC9F3"), (1, "#FFD8BA")],
            text=libelles,
            texttemplate="%{text}",
            textfont=dict(color="#17273B", size=13),
            customdata=details,
            hovertemplate="%{customdata}<extra></extra>",
            hoverongaps=False,
            showscale=False,
            xgap=3,
            ygap=3,
        )
    )
    figure.update_xaxes(
        side="top",
        tickmode="array",
        tickvals=list(range(len(jours_semaine))),
        ticktext=list(jours_semaine),
        fixedrange=True,
        showgrid=False,
        zeroline=False,
    )
    figure.update_yaxes(
        autorange="reversed",
        visible=False,
        fixedrange=True,
    )
    figure.update_layout(
        height=42 + 47 * len(grille),
        margin=dict(t=32, r=4, b=4, l=4),
        plot_bgcolor="rgba(0,0,0,0)",
    )
    st.caption("🟣 Repère déclaré · 🟠 Repère estimé · 📅 Rendez-vous saisis")
    st.plotly_chart(
        figure,
        config={"displayModeBar": False},
        key="grille_calendrier_mensuel",
    )


def afficher_calendrier(
    profil_calendrier: UserProfile,
    libelles_parcours: dict[str, str],
) -> None:
    """Affiche les sélecteurs de parcours et de mois, puis les événements filtrés.

    Une demande issue de l’historique présélectionne l’archive et son mois de fin.
    """
    st.subheader("Calendrier du parcours")
    archive_demandee = st.session_state.pop("calendrier_archive_demandee", None)

    if not profil_calendrier.journeys:
        st.info("Aucun parcours disponible pour le calendrier.")
    else:
        parcours_calendrier = {
            journey.id: journey
            for journey in profil_calendrier.journeys
        }
        ids_calendrier = list(parcours_calendrier)

        choix_initial = (
            ids_calendrier.index(profil_calendrier.active_journey_id)
            if profil_calendrier.active_journey_id is not None
            else len(ids_calendrier) - 1
        )

        mois_initial = date.today()
        if archive_demandee in parcours_calendrier:
            archive = parcours_calendrier[archive_demandee]
            choix_initial = ids_calendrier.index(archive.id)
            mois_initial = archive.end_date or mois_initial

        id_consulte = st.selectbox(
            "Parcours à consulter",
            options=ids_calendrier,
            index=choix_initial,
            format_func=lambda identifiant: (
                f"{libelles_parcours[parcours_calendrier[identifiant].type]} "
                f"du {parcours_calendrier[identifiant].start_date:%d/%m/%Y} "
                f"({'En cours' if parcours_calendrier[identifiant].status == 'active' else 'Terminé'})"
            ),
            key="calendrier_parcours",
        )

        mois_consulte = st.date_input(
            "Date du mois à consulter",
            value=mois_initial,
            min_value=date.min,
            max_value=date.max,
            format="DD/MM/YYYY",
            help="Tous les rendez-vous du mois choisi sont affichés.",
            key="calendrier_mois",
        )

        precedent, suivant = st.columns(2)

        with precedent:
            st.button(
                "Mois précédent",
                key="calendrier_precedent",
                disabled=(
                    mois_consulte is None
                    or (mois_consulte.year, mois_consulte.month) == (1, 1)
                ),
                on_click=changer_mois_calendrier,
                args=(-1,),
            )

        with suivant:
            st.button(
                "Mois suivant",
                key="calendrier_suivant",
                disabled=(
                    mois_consulte is None
                    or (mois_consulte.year, mois_consulte.month) == (9999, 12)
                ),
                on_click=changer_mois_calendrier,
                args=(1,),
            )

        st.caption(
            "Rendez-vous saisis et repères de conception et de grossesse. Les fiches sans date restent dans Mes rendez-vous ou dans l’historique. "
            "Consulter un parcours ne le réactive pas."
        )

        if mois_consulte is None:
            st.info("Choisissez une date pour consulter son mois.")
        else:
            fiches_mois = rendez_vous_du_mois(
                profil_calendrier,
                id_consulte, # type: ignore
                annee=mois_consulte.year,
                mois=mois_consulte.month,
            )

            parcours_consulte = parcours_calendrier[id_consulte]
            evenements_suivi = ()

            if isinstance(parcours_consulte.details, ConceptionJourney):
                evenements_suivi = regles_du_mois(
                    parcours_consulte.details,
                    annee=mois_consulte.year,
                    mois=mois_consulte.month,
                ) + prochaines_regles_du_mois(
                    parcours_consulte.details,
                    annee=mois_consulte.year,
                    mois=mois_consulte.month,
                )
            elif isinstance(parcours_consulte.details, PregnancyJourney):
                evenements_suivi = dpa_du_mois(
                    parcours_consulte.details,
                    annee=mois_consulte.year,
                    mois=mois_consulte.month,
                )

            evenements_par_jour = {
                evenement.jour: evenement
                for evenement in evenements_suivi
            }

            if not fiches_mois and not evenements_suivi:
                st.info("Aucun événement pour ce mois et ce parcours.")

            noms_mois = (
                "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
                "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre",
            )

            st.write(
                f"**{noms_mois[mois_consulte.month - 1]} "
                f"{mois_consulte.year}**"
            )

            rendez_vous_par_jour = {}

            for fiche_mois in fiches_mois:
                jour = fiche_mois.date
                rendez_vous_par_jour[jour] = (
                    rendez_vous_par_jour.get(jour, 0) + 1
                )

            jours_semaine = (
                "Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"
            )
            grille = construire_grille_mois(
                mois_consulte.year,
                mois_consulte.month,
            )
            afficher_grille_graphique(
                grille, jours_semaine, evenements_par_jour, rendez_vous_par_jour
            )

            lignes_grille = []
            for semaine in grille:
                ligne = {}

                for libelle, jour in zip(jours_semaine, semaine):
                    if jour is None:
                        ligne[libelle] = ""
                    else:
                        nombre = rendez_vous_par_jour.get(jour, 0)
                        ligne[libelle] = (
                            f"{jour.day} ({nombre} RDV)"
                            if nombre
                            else str(jour.day)
                        )

                        evenement = evenements_par_jour.get(jour)
                        if evenement is not None:
                            ligne[libelle] += f" ; {evenement.libelle}"

                lignes_grille.append(ligne)

            with st.expander("Calendrier en texte"):
                st.table(lignes_grille)

            st.caption("RDV : rendez-vous saisis. Le nombre entre parenthèses indique combien de rendez-vous sont prévus ce jour-là.")
            if isinstance(parcours_consulte.details, ConceptionJourney):
                st.caption(
                    "Seul le début des dernières règles est déclaré. Les jours suivants et le début des prochaines règles sont estimés à partir des durées renseignées. "
                    "Ces estimations ne constituent pas des observations. Les dates réelles peuvent différer, notamment si les cycles sont irréguliers ou leur régularité inconnue."
                )
            elif isinstance(parcours_consulte.details, PregnancyJourney):
                st.caption(
                    "DPA renseignée : date saisie dans le parcours. DPA estimée : date calculée à partir des dernières règles et du terme de référence choisi. "
                    "Ces repères ne constituent pas une date de naissance certaine."
                )
            st.write("Détail des rendez-vous du mois")

            if not fiches_mois:
                st.info("Aucun rendez-vous daté pour ce mois et ce parcours.")

            libelles = [
                (
                    f"{fiche_mois.date:%d/%m/%Y} : "
                    f"{types_rdv[fiche_mois.appointment_type]}"
                )
                for fiche_mois in fiches_mois
            ]
            frequences = Counter(libelles)
            occurrences: Counter[str] = Counter()
            for fiche_mois, libelle in zip(fiches_mois, libelles):
                occurrences[libelle] += 1
                titre = libelle
                if frequences[libelle] > 1:
                    titre = f"{libelle} ({occurrences[libelle]}/{frequences[libelle]})"
                with st.expander(titre):
                    if parcours_consulte.status == "completed":
                        st.caption("Fiche archivée en lecture seule.")
                    st.text(exporter_fiche_texte(fiche_mois))
                    if parcours_consulte.id == profil_calendrier.active_journey_id:
                        if st.button("Ouvrir dans Mes rendez-vous", key=f"calendrier_ouvrir_{fiche_mois.id}"):
                            st.session_state["fiche_rdv_demandee"] = fiche_mois.id
                            st.switch_page("ecrans/mes_rendez_vous.py")
