import streamlit as st

from datetime import date

from nurtureai.interface.etat_session import finaliser_effacement_global
from nurtureai.modeles import UserProfile
from nurtureai.stockage.persistance import exporter_profil, importer_profil
from nurtureai.stockage.stockage_navigateur import afficher_stockage_navigateur

st.title("Essai de sauvegarde locale")
st.caption("Utilise uniquement un texte fictif pour cet exercice.")

if "json_exemple" not in st.session_state:
    profil_exemple = UserProfile().demarrer_parcours(
        "conception",
        date.today(),
    )
    st.session_state["json_exemple"] = exporter_profil(profil_exemple)

st.subheader("Profil fictif proposé par Python")
st.code(st.session_state["json_exemple"], language="json")

resultat = afficher_stockage_navigateur(
    st.session_state["json_exemple"],
    cle_stockage="nurtureai:essai:v1",
    key="essai_stockage",
    on_effacement=finaliser_effacement_global,
)

lecture = resultat.get("lecture")
texte = resultat.get("texte")
erreur_operation = resultat.get("erreur_operation")

if erreur_operation:
    st.error(erreur_operation)

st.subheader("Profil reconstruit par Python")

if lecture == "erreur":
    st.error(
        "La lecture du stockage du navigateur a échoué. "
        "Aucun profil n’a été restauré. "
        "Après avoir rétabli l’accès, recharge la page."
    )
elif lecture is None or texte is None:
    st.info("En attente de la lecture du stockage du navigateur.")
elif texte == "":
    st.info("Aucun profil enregistré dans cet essai.")
else:
    try:
        profil_restaure = importer_profil(texte)
    except (ValueError, RecursionError) as erreur:
        st.error(f"Impossible de restaurer le profil : {erreur}")
    else:
        st.success("Le profil a été reconstruit et validé.")
        st.text(f"Identifiant : {profil_restaure.id}")
        st.text(f"Nombre de parcours : {len(profil_restaure.journeys)}")

        for parcours in profil_restaure.journeys:
            st.text(
                f"Parcours : {parcours.type}, "
                f"début : {parcours.start_date:%d/%m/%Y}"
            )