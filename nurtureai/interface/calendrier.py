from collections import Counter
from datetime import date, datetime
from zoneinfo import ZoneInfo

import plotly.graph_objects as go
import streamlit as st
from nurtureai.interface.identite import titre_page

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


def date_paris():
    return datetime.now(ZoneInfo("Europe/Paris")).date()


def revenir_aujourdhui():
    st.session_state["calendrier_mois"] = date_paris()


def periode(jour, aujourd_hui):
    if jour == aujourd_hui:
        return "Aujourd’hui"
    return "Passé" if jour < aujourd_hui else "À venir"


def reperes_temporels(grille, aujourd_hui):
    """Superposer les repères sans modifier les couleurs des événements ni les points cliquables."""
    for y, semaine in enumerate(grille):
        for x, jour in enumerate(semaine):
            if jour is None or jour > aujourd_hui:
                continue
            if jour == aujourd_hui:
                yield dict(type="rect", x0=x-.44, x1=x+.44, y0=y-.43, y1=y+.43,
                           line=dict(color="#00695C", width=3))
            else:
                yield dict(type="line", x0=x-.19, x1=x+.19, y0=y-.36, y1=y-.36,
                           line=dict(color="#58687D", width=2))


def afficher_grille_graphique(
    grille: tuple[tuple[date | None, ...], ...],
    jours_semaine: tuple[str, ...],
    evenements_par_jour: dict[date, EvenementCalendrier],
    rendez_vous_par_jour: dict[date, int],
    *,
    cle: str,
    aujourd_hui: date,
    tests_lh=None,
) -> date | None:
    """Trace le mois et renvoie la date sélectionnée si elle contient des rendez-vous."""
    couleurs = []
    libelles = []
    details = []
    cellules_rdv = []
    for ligne, semaine in enumerate(grille):
        couleurs_semaine = []
        libelles_semaine = []
        details_semaine = []
        for colonne, jour in enumerate(semaine):
            if jour is None:
                couleurs_semaine.append(None)
                libelles_semaine.append("")
                details_semaine.append("")
                continue

            evenement = evenements_par_jour.get(jour)
            nombre = rendez_vous_par_jour.get(jour, 0)
            code_couleur = 0
            info = [f"{jour:%d/%m/%Y} · {periode(jour, aujourd_hui)}"]
            if evenement is not None:
                code_couleur = 1 if evenement.nature == "declared" else 2
                info.append(evenement.libelle)
            observations = (tests_lh or {}).get(jour)
            if observations:
                info.append("LH · " + " / ".join(observations))
            if nombre:
                info.append(f"{nombre} rendez-vous")
                cellules_rdv.append((colonne, ligne, jour, "<br>".join(info)))
            couleurs_semaine.append(code_couleur)
            libelles_semaine.append(f"{jour.day}<br>📅 {nombre}" if nombre else str(jour.day))
            if observations:
                libelles_semaine[-1] += f"<br>LH {len(observations)}"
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
            colorscale=[(0, "#F1EFE9"), (0.5, "#B8DBCB"), (1, "#F9CBB8")],
            text=libelles,
            texttemplate="%{text}",
            textfont=dict(color="#1F3D33", size=13),
            customdata=details,
            hovertemplate="%{customdata}<extra></extra>",
            hoverongaps=False,
            showscale=False,
            xgap=3,
            ygap=3,
        )
    )
    if cellules_rdv:
        # La sélection de points Plotly s’appuie sur une trace de marqueurs.
        colonnes, lignes, dates, infobulles = zip(*cellules_rdv)
        figure.add_scatter(
            x=colonnes,
            y=lignes,
            customdata=[jour.isoformat() for jour in dates],
            text=infobulles,
            hovertemplate="%{text}<extra></extra>",
            mode="markers",
            marker=dict(symbol="square", size=36, color="rgba(21, 65, 110, 0.02)"),
            selected=dict(marker=dict(color="rgba(21, 65, 110, 0.22)")),
            showlegend=False,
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
        shapes=list(reperes_temporels(grille, aujourd_hui)),
        clickmode="event+select",
        height=42 + (65 if tests_lh else 47) * len(grille),
        margin=dict(t=32, r=4, b=4, l=4),
        plot_bgcolor="rgba(0,0,0,0)",
    )
    st.html(f"""
        <div style="display:flex;flex-wrap:wrap;align-items:center;gap:6px 16px;font-size:.9rem">
          <span><span aria-hidden="true" style="color:#58687D">━</span> Passé</span>
          <strong style="border:2px solid #00695C;border-radius:6px;padding:2px 6px">
            Aujourd’hui · {aujourd_hui:%d/%m/%Y} (Paris)</strong>
          <span>À venir · sans marque</span>
        </div>""")
    st.html("""
        <div class="na-legende">
          <span><i style="background:#B8DBCB"></i>Repère déclaré</span>
          <span><i style="background:#F9CBB8"></i>Repère estimé</span>
          <span>📅 Rendez-vous saisis</span>
        </div>""")
    if cellules_rdv:
        st.caption("Sélectionnez un jour marqué 📅 pour afficher ses fiches.")
    selection = st.plotly_chart(
        figure,
        config={"displayModeBar": False},
        key=cle,
        on_select="rerun",
        selection_mode="points",
    )
    points = selection.selection.points
    if not points:
        return None
    identifiant = points[-1].get("customdata")
    return next((jour for jour in rendez_vous_par_jour if jour.isoformat() == identifiant), None)


def afficher_calendrier(
    profil_calendrier: UserProfile,
    libelles_parcours: dict[str, str],
) -> None:
    """Affiche les sélecteurs de parcours et de mois, puis les événements filtrés.

    Une demande issue de l’historique présélectionne l’archive et son mois de fin.
    """
    titre_page("Calendrier du parcours", "calendrier")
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

        aujourd_hui = date_paris()
        mois_initial = aujourd_hui
        if archive_demandee in parcours_calendrier:
            archive = parcours_calendrier[archive_demandee]
            choix_initial = ids_calendrier.index(archive.id)
            mois_initial = archive.end_date or mois_initial

        with st.container(key="filtres_calendrier"):
            parcours_col, mois_col = st.columns([3, 2], vertical_alignment="bottom")
            id_consulte = parcours_col.selectbox(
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

            mois_consulte = mois_col.date_input(
                "Date du mois à consulter",
                value=mois_initial,
                min_value=date.min,
                max_value=date.max,
                format="DD/MM/YYYY",
                help="Tous les rendez-vous du mois choisi sont affichés.",
                key="calendrier_mois",
            )

            with st.container(horizontal=True, vertical_alignment="center", key="nav_mois"):
                st.button("Mois précédent", wrap=True, width="stretch", key="calendrier_precedent",
                          disabled=mois_consulte is None or (mois_consulte.year, mois_consulte.month) == (1, 1),
                          on_click=changer_mois_calendrier, args=(-1,))
                st.button("Aujourd’hui", wrap=True, width="stretch", type="primary", key="calendrier_aujourdhui", on_click=revenir_aujourdhui)
                st.button("Mois suivant", wrap=True, width="stretch", key="calendrier_suivant",
                          disabled=mois_consulte is None or (mois_consulte.year, mois_consulte.month) == (9999, 12),
                          on_click=changer_mois_calendrier, args=(1,))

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

            tests_lh = {
                jour: valeurs for jour, valeurs in parcours_consulte.journal_lh.par_jour().items()
                if (jour.year, jour.month) == (mois_consulte.year, mois_consulte.month)
            }
            if not fiches_mois and not evenements_suivi and not tests_lh:
                st.info("Aucun événement pour ce mois et ce parcours.")

            noms_mois = (
                "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
                "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre",
            )

            with st.container(key="mois"):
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
            vue = f"{id_consulte}_{mois_consulte:%Y-%m}"
            version_selection = st.session_state.get("calendrier_version_selection", 0)
            jour_selectionne = afficher_grille_graphique(
                grille, jours_semaine, evenements_par_jour, rendez_vous_par_jour,
                aujourd_hui=aujourd_hui, tests_lh=tests_lh,
                cle=f"grille_calendrier_{vue}_{version_selection}",
            )
            emplacement_fiches = st.container() if jour_selectionne else None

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

                        if jour in tests_lh:
                            ligne[libelle] += " · LH " + " / ".join(tests_lh[jour])
                        evenement = evenements_par_jour.get(jour)
                        if evenement is not None:
                            ligne[libelle] += f" ; {evenement.libelle}"

                lignes_grille.append(ligne)

            if tests_lh:
                with st.expander("LH · Tests d’ovulation du mois"):
                    for jour, valeurs in tests_lh.items():
                        st.write(f"{jour:%d/%m/%Y} · " + " / ".join(valeurs))
            with st.expander("Calendrier en texte"):
                st.caption(f"Aujourd’hui à Paris · {aujourd_hui:%d/%m/%Y}. Les dates antérieures sont passées, les suivantes sont à venir.")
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
            with emplacement_fiches if emplacement_fiches is not None else st.container():
                fiches_affichees = fiches_mois
                if jour_selectionne is None:
                    st.write("Détail des rendez-vous du mois")
                else:
                    st.write(f"Rendez-vous du {jour_selectionne:%d/%m/%Y}")
                    fiches_affichees = tuple(
                        fiche for fiche in fiches_mois if fiche.date == jour_selectionne
                    )
                    if st.button("Afficher tous les rendez-vous du mois", key="calendrier_tout_afficher"):
                        st.session_state["calendrier_version_selection"] = version_selection + 1
                        st.rerun()


                if not fiches_mois:
                    st.info("Aucun rendez-vous daté pour ce mois et ce parcours.")

                libelles = [
                    (
                        f"{fiche_mois.date:%d/%m/%Y} : "
                        f"{types_rdv[fiche_mois.appointment_type]}"
                    )
                    for fiche_mois in fiches_affichees
                ]
                frequences = Counter(libelles)
                occurrences: Counter[str] = Counter()
                for fiche_mois, libelle in zip(fiches_affichees, libelles):
                    occurrences[libelle] += 1
                    titre = libelle
                    if frequences[libelle] > 1:
                        titre = f"{libelle} ({occurrences[libelle]}/{frequences[libelle]})"
                    with st.expander(titre, expanded=jour_selectionne is not None and len(fiches_affichees) == 1):
                        if parcours_consulte.status == "completed":
                            st.caption("Fiche archivée en lecture seule.")
                        st.text(exporter_fiche_texte(fiche_mois))
                        if parcours_consulte.id == profil_calendrier.active_journey_id:
                            if st.button("Ouvrir dans Mes rendez-vous", key=f"calendrier_ouvrir_{fiche_mois.id}"):
                                st.session_state["fiche_rdv_demandee"] = fiche_mois.id
                                st.switch_page("ecrans/mes_rendez_vous.py")
