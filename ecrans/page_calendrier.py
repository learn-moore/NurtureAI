import streamlit as st

from ecrans import LIBELLES_PARCOURS
from nurtureai.interface.calendrier import afficher_calendrier


afficher_calendrier(st.session_state["profil"], LIBELLES_PARCOURS)
