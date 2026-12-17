"""Journal du parcours actif. Les données restent dans le profil."""
from dataclasses import replace
from datetime import datetime

import streamlit as st

from nurtureai.stockage.persistance import importer_profil
from nurtureai.suivi.lh import PARIS, RESULTATS, ObservationLH, position


def appliquer(parcours, journal):
    profil = st.session_state["profil"]
    if profil.active_journey_id != parcours.id or parcours not in profil.journeys:
        st.error("Le parcours a changé. Rouvrez le journal.")
        return
    st.session_state["profil"] = replace(profil, journeys=tuple(
        replace(p, journal_lh=journal) if p.id == parcours.id else p
        for p in profil.journeys
    ))
    st.session_state["lh_derniere_action"] = parcours.id
    st.rerun()


def formulaire(parcours, test=None):
    journal = parcours.journal_lh
    debut = parcours.details.last_period_date if parcours.details else None
    if debut and not journal.cycles:
        journal = journal.definir_debut(debut)
    cle = f"lh_{parcours.id}_{test.id if test else len(journal.tests)}"
    maintenant = datetime.now(PARIS)
    with st.form(cle):
        jour = st.date_input("Date du test", value=test.jour if test else maintenant.date(),
                             max_value=maintenant.date(), format="DD/MM/YYYY", key=cle+"_jour")
        heure = st.text_input("Heure facultative (Paris)", value=(test.heure or "") if test else "",
                              placeholder="HH:MM", max_chars=5, key=cle+"_heure")
        resultat = st.radio("Résultat du test LH", RESULTATS, horizontal=True,
                            index=RESULTATS.index(test.resultat) if test else None, key=cle+"_resultat")
        rattacher = True
        if test and journal.cycles:
            rattacher = st.checkbox("Rattacher au cycle correspondant à la date du test",
                                    value=test.cycle_id is not None, key=cle+"_lier")
        if not st.form_submit_button("Modifier le test" if test else "Enregistrer le test", type="primary"):
            return
        if not resultat or not jour:
            st.error("Indiquez la date et le résultat du test.")
            return
        try:
            observation = ObservationLH(jour, resultat, heure.strip() or None,
                                        journal.cycle_du(jour) if rattacher else None)
            if test:
                observation = replace(observation, id=test.id)
            appliquer(parcours, journal.enregistrer(observation))
        except ValueError as erreur:
            st.error(str(erreur))


def afficher_etat_sauvegarde():
    """Confirmer seulement une copie relue et identique au profil en session."""
    etat = st.session_state.get("stockage_profil", st.session_state.get("lecture_initiale_stockage", {}))
    texte = etat.get("texte")
    copie = None
    if texte:
        try:
            copie = importer_profil(texte)
        except (ValueError, RecursionError):
            st.warning("Sauvegarde illisible. Exportez votre profil avant d’actualiser.")
            return
    profil = st.session_state["profil"]
    if etat.get("erreur_operation") or etat.get("lecture") == "erreur":
        st.warning("Sauvegarde non confirmée. Ouvrez Mes données → Sauvegarde dans ce navigateur. "
                   "Exportez votre profil avant d’actualiser.")
    elif etat.get("lecture") == "ok" and copie == profil:
        st.caption("✓ Journal LH sauvegardé dans ce navigateur.")
    elif st.session_state.get("mode_temporaire") or (copie and copie.id != profil.id):
        st.warning("Journal en session uniquement. Enregistrez le profil dans Mes données ou exportez-le avant d’actualiser.")
    else:
        st.info("Sauvegarde du journal en cours… Attendez la confirmation avant d’actualiser.")


def afficher_journal(parcours):
    journal = parcours.journal_lh
    with st.container(key="journal_lh"):
        st.markdown("**Tests d’ovulation · LH**")
        st.caption("Reportez le résultat de votre test urinaire selon sa notice. "
                   "Les tests sont inclus dans la sauvegarde et l’export du profil.")
        with st.popover("Enregistrer un test", icon=":material/add:",
                        key=f"lh_ajout_{parcours.id}_{len(journal.tests)}"):
            formulaire(parcours)
        if journal.tests or st.session_state.get("lh_derniere_action") == parcours.id:
            afficher_etat_sauvegarde()
        if not journal.tests:
            return

        tests = sorted(journal.tests, key=lambda t: (t.jour, t.heure or ""), reverse=True)
        st.write(f"Test du {tests[0].jour:%d/%m/%Y} · {tests[0].libelle}")
        st.caption("Un positif peut signaler une hausse de LH sans confirmer l’ovulation. "
                   "Un négatif n’exclut aucun jour fertile. Ces résultats ne permettent pas "
                   "de guider les rapports ni d’éviter une grossesse.")
        if any(t.cycle_id is None for t in tests):
            st.info("Tests à rattacher · Vérifiez le début du cycle puis modifiez le test dans l’historique.")
        with st.expander(f"Historique des tests ({len(tests)})"):
            cycles = {c.id: c.debut for c in journal.cycles}
            par_id = {t.id: t for t in tests}

            def libelle(uid):
                t = par_id[uid]
                return f"{t.jour:%d/%m/%Y} · {t.libelle}"

            uid = st.selectbox("Test à consulter", list(par_id), format_func=libelle,
                               key="lh_historique_"+parcours.id)
            test = par_id[uid]
            st.caption(f"Cycle du {cycles[test.cycle_id]:%d/%m/%Y}" if test.cycle_id else "À rattacher")
            with st.container(horizontal=True):
                with st.popover("Modifier", key="modifier_lh_"+test.id):
                    formulaire(parcours, test)
                with st.popover("Supprimer", key="retirer_lh_"+test.id):
                    st.write(f"Retirer le test du {test.jour:%d/%m/%Y} · {test.libelle} ?")
                    if st.button("Supprimer ce test", key="supprimer_lh_"+test.id):
                        appliquer(parcours, journal.retirer(test.id))


def comparer(parcours):
    journal = parcours.journal_lh
    if not journal.cycles:
        return
    for test in sorted(journal.tests, key=lambda t: t.jour):
        if test.cycle_id == journal.cycles[-1].id:
            lieu = position(test, parcours.details)
            if lieu:
                st.caption(f"Test positif du {test.jour:%d/%m} · {lieu} la période simulée. "
                           "Les dates de simulation restent inchangées.")
