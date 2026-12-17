"""Centre de notifications. Aucun réglage externe n'est importé avec le profil."""
from datetime import datetime, time, timezone
from sqlite3 import Error
from zoneinfo import ZoneInfo, available_timezones

import streamlit as st

from nurtureai.rappels import courriel
from nurtureai.rappels.calendrier import conseil, planifier, silence
from nurtureai.rendez_vous.fiches_rendez_vous import LIBELLES_TYPES


def oublier():
    ok = True
    jeton = st.session_state.get("notif_jeton")
    if jeton:
        try:
            courriel.supprimer(jeton)
        except (Error, OSError, ValueError):
            ok = False
    for cle in list(st.session_state):
        if cle.startswith("notif_"): # type: ignore
            st.session_state.pop(cle, None)
    return ok


def courriels(plan):
    if not courriel.configuration():
        st.caption("Courriels indisponibles sur cette instance. Aucun envoi programmé ici.")
        return
    st.caption("Réservé aux échéances futures des 366 prochains jours. Seuls une adresse, des références "
               "opaques et les horaires sont conservés. Le message ne contient aucun détail du rendez-vous.")
    try:
        jeton = st.session_state.get("notif_jeton")
        if not jeton:
            st.info("Pour programmer ou vous désabonner même après une actualisation, vérifiez votre adresse. "
                    "La validation du code annule toute programmation précédente pour cette adresse.")
            with st.form("notif_verifier"):
                mail = st.text_input("Adresse de courriel", key="notif_mail").strip()
                demander = st.form_submit_button("Recevoir un code")
            if demander:
                courriel.demander(mail)
                st.session_state["notif_destination"] = mail
                st.success("Code confié au serveur de messagerie. Validité de dix minutes.")
            if destination := st.session_state.get("notif_destination"):
                with st.form("notif_code_form", clear_on_submit=True):
                    code = st.text_input("Code reçu", type="password", key="notif_code")
                    if st.form_submit_button("Vérifier et annuler les anciens rappels"):
                        jeton = courriel.verifier(destination, code.strip())
                        if not jeton:
                            st.error("Code invalide ou expiré.")
                        else:
                            st.session_state.pop("notif_incident", None)
                            st.session_state["notif_jeton"] = jeton
                            st.rerun()
            return
        st.caption("Adresse vérifiée. Après fermeture, les échéances programmées restent actives. "
                   "Après rechargement, vérifiez à nouveau votre adresse pour les modifier ou les supprimer.")
        if st.button("Me désabonner et supprimer mon adresse"):
            courriel.supprimer(jeton)
            for cle in ("notif_jeton", "notif_plan", "notif_destination", "notif_mail"):
                st.session_state.pop(cle, None)
            st.rerun()
        actif = "notif_plan" in st.session_state
        if not actif:
            st.info("Aucun courriel de rappel programmé.")
        maintenant = datetime.now(timezone.utc).timestamp()
        futur = any(maintenant < date <= maintenant + 366 * 86400 for _, date in plan)
        if not actif and not futur:
            st.caption("Ajoutez une échéance future pour programmer un courriel.")
        if st.button("Programmer les rappels par courriel", disabled=not futur or actif):
            courriel.programmer(jeton, plan)
            st.session_state["notif_plan"] = plan
        etat = courriel.bilan(jeton)
        if etat is None:
            st.session_state.pop("notif_jeton", None)
            st.session_state.pop("notif_plan", None)
            st.rerun()
        recent, comptes = etat
        if not recent:
            st.warning("Aucun passage récent du service planifié. Envoi non garanti.")
        if "notif_plan" in st.session_state:
            st.caption("Synchronisation active dans cette session. " +
                       " · ".join(f"{etat} × {n}" for etat,n in comptes))
    except (Error, OSError, ValueError):
        st.error("Opération non confirmée. Vérifiez l’adresse, le délai de deux minutes entre codes et la configuration.")


@st.fragment(run_every="60s")
def afficher_notifications():
    profil = st.session_state["profil"]
    maintenant = datetime.now(timezone.utc)
    if st.session_state.get("notif_incident"):
        st.warning("Suppression des courriels non confirmée. Vérifiez votre adresse dans Notifications pour les annuler.")
    with st.popover("Notifications", icon=":material/notifications:", width="stretch"):
        st.caption("Réglages de session · Les rappels intégrés nécessitent de garder l’application ouverte.")
        actif = st.toggle("Rappels intégrés", key="notif_actif")
        delai = st.selectbox("Me rappeler", [1, 0, 2, 3, 7], key="notif_delai",
                             format_func=lambda j: "Le jour même" if not j else ("La veille" if j == 1 else f"{j} jours avant"))
        heure = st.time_input("Heure du rappel", time(9), key="notif_heure")
        suggestions = st.toggle("Suggestions de préparation", key="notif_conseils")
        with st.expander("Fuseau et heures de silence"):
            fuseaux = ["Europe/Paris"] + sorted(available_timezones() - {"Europe/Paris"})
            fuseau = st.selectbox("Fuseau horaire", fuseaux, key="notif_zone")
            debut = st.time_input("Silence à partir de", time(21), key="notif_debut")
            fin = st.time_input("Reprise à", time(8), key="notif_fin")
            st.caption("Deux heures identiques désactivent le silence. Un rappel décalé après la date de la fiche est ignoré.")
        liste = list(planifier(profil, maintenant, fuseau, delai, heure, debut, fin))
        zone = ZoneInfo(fuseau)
        pause = silence(maintenant.astimezone(zone).time(), debut, fin)
        st.markdown("**Rendez-vous à venir**")
        if not liste:
            st.caption("Aucune fiche datée à venir dans le parcours actif.")
        if pause:
            st.caption("Heures de silence en cours.")
        plan = []
        dus = 0
        for fiche, instant in liste:
            st.markdown(f"**{fiche.date:%d/%m/%Y}** · {LIBELLES_TYPES[fiche.appointment_type]}")
            if instant:
                ref = courriel.empreinte(fiche.id + instant.isoformat())
                plan.append((ref, int(instant.timestamp())))
                st.caption(f"Échéance · {instant.astimezone(zone):%d/%m à %H:%M} · {fuseau}")
                if actif and instant <= maintenant and not pause and ref not in st.session_state.get("notif_lus", set()):
                    dus += 1
                    if st.button("Marquer comme lu", key="notif_lu_" + ref):
                        st.session_state.setdefault("notif_lus", set()).add(ref)
                        st.rerun()
            else:
                st.caption("Aucun créneau avant la fin de la journée du rendez-vous.")
            if suggestions and not pause:
                st.info(conseil(fiche))
            if st.button("Consulter ce rendez-vous", key="notif_fiche_" + fiche.id):
                st.session_state["fiche_rdv_demandee"] = fiche.id
                st.switch_page("ecrans/mes_rendez_vous.py")
        if "notif_plan" in st.session_state and plan != st.session_state["notif_plan"]:
            try:
                courriel.programmer(st.session_state["notif_jeton"], plan)
                st.session_state["notif_plan"] = plan
            except (Error, OSError, ValueError):
                st.error("Synchronisation impossible. Les précédents courriels peuvent encore partir.")
        with st.expander("Courriels"):
            courriels(plan)
    if st.session_state.get("notif_plan") != plan and "notif_plan" in st.session_state:
        st.warning("Courriels non synchronisés. Consultez Notifications.")
    if dus:
        nouveaux = {ref for ref, date in plan if date <= maintenant.timestamp()} - st.session_state.get("notif_lus", set())
        annonces = st.session_state.setdefault("notif_annonces", set())
        if nouveaux - annonces:
            st.toast("Vous avez un rappel dans votre espace.", icon=":material/notifications:")
            annonces.update(nouveaux)
        st.info(f"🔔 {dus} rappel{'s' if dus > 1 else ''} à consulter dans Notifications.")
