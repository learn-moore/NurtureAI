from itertools import zip_longest
from pathlib import Path

import streamlit as st

from nurtureai.assistant.corpus_documentaire import THEMES_CORPUS, charger_corpus
from nurtureai.assistant.recherche_documentaire import ponderer_resultats_lexicaux, rechercher_corpus
from nurtureai.assistant.rapport_recherche import construire_rapport_recherche
from nurtureai.assistant.contexte_documentaire import construire_contexte
from nurtureai.assistant.messages_assistant import preparer_messages
from nurtureai.assistant.citations_documentaires import retrouver_sources_citees
from nurtureai.assistant.assistant_documentaire import preparer_reponse_simulee, GenerationIndisponible


DOSSIER_DONNEES = Path(__file__).resolve().parents[1] / "donnees"
CORPUS_DISPONIBLES = {
    "Démonstration fictive": DOSSIER_DONNEES / "essais" / "corpus_fictif.json",
    "Conception et suivi de grossesse": DOSSIER_DONNEES / "application" / "corpus_medical.json",
}

st.title("Laboratoire de recherche documentaire")
st.caption("La recherche et la comparaison s’exécutent localement.")


with st.form("Recherche"):
    question = st.text_input("Question", key="question_recherche")
    choix = st.selectbox("Thème", ["Tous les thèmes", *sorted(THEMES_CORPUS)])
    nom_corpus = st.selectbox("Corpus", list(CORPUS_DISPONIBLES), key="corpus_recherche")
    comparer = st.checkbox("Comparer les classements", key="comparer_recherche")
    limite = st.number_input("Nombre de résultats", min_value=1, max_value=10, value=3)
    reponse_fictive = st.text_area(
        "Réponse fictive à contrôler (facultatif)",
        key="reponse_fictive",
        help="Exemple : Les rendez-vous sont affichés [calendrier].",
    )
    soumettre = st.form_submit_button("Rechercher")

if soumettre:
    if not question.strip():
        st.warning("Saisissez une question non vide.")
    else:
        theme = None if choix == "Tous les thèmes" else choix
        try:
            corpus = charger_corpus(CORPUS_DISPONIBLES[nom_corpus])
            candidats = rechercher_corpus(
                question, corpus, max(1, len(corpus)) if comparer else int(limite), theme=theme,
            )
            resultats = candidats[:int(limite)]
        except ValueError as erreur:
            st.error(str(erreur))
        else:
            corpus_fictif = nom_corpus == "Démonstration fictive"
            if comparer and resultats:
                ponderes = ponderer_resultats_lexicaux(candidats, question=question)[:int(limite)]
                st.markdown("**Comparaison des classements**")
                st.caption(
                    "La variante écarte les mots de liaison, favorise les mots rares parmi les passages retrouvés "
                    "et augmente de 30 % le poids d’un mot présent dans le titre. Elle rapproche « officiel » et "
                    "« institutionnel » et écarte les scores inférieurs à un quart du meilleur score de la question. "
                    "Les deux scores utilisent des échelles différentes."
                )
                st.table([
                    {
                        "Rang": rang,
                        "Actuel": actuel["passage"]["id"] if actuel else "",
                        "Score actuel": actuel["score"] if actuel else None,
                        "Pondéré": pondere["passage"]["id"] if pondere else "",
                        "Score pondéré": round(pondere["score"], 3) if pondere else None,
                    }
                    for rang, (actuel, pondere) in enumerate(zip_longest(resultats, ponderes), start=1)
                ])
                st.caption("Le détail et les aperçus ci-dessous suivent le classement actuel.")
            if not resultats:
                st.info("Aucun passage correspondant dans ce périmètre.")
            for numero, resultat in enumerate(resultats, start=1):
                passage = resultat["passage"]
                st.subheader(f"{numero}. {passage['title']}")
                st.caption(f"Score lexical : {resultat['score']}")
                st.text("Mots communs : " + ", ".join(resultat["mots_communs"]))
                st.text(passage["content"])
                st.caption(f"Source : {passage['source']}")
                st.text(passage["url"])

            contexte = construire_contexte(resultats)

            with st.expander("Voir le contexte documentaire"):
                st.caption(
                    f"{len(contexte)} caractères sur un maximum de 6 000."
                )
                st.code(contexte, language="json")
                st.caption("Ce contexte contient les passages retenus et leurs sources. Aucun appel à un modèle IA n’est effectué.")

            messages = preparer_messages(question, resultats, mode="laboratoire" if corpus_fictif else "medical")

            with st.expander("Voir les messages préparés"):
                if not messages:
                    st.info("Aucun document disponible dans le contexte. Aucun message à envoyer au modèle.")
                else:
                    for message in messages:
                        st.text(f"Rôle : {message['role']}")
                        st.code(
                            message["content"],
                            language=(
                                "json"
                                if message["role"] == "user"
                                else "text"
                            ),
                        )

                    st.caption("Aperçu uniquement : aucun appel API.")

            if reponse_fictive.strip():
                with st.expander(
                    "Contrôle des références de la réponse fictive",
                    expanded=True,
                ):
                    try:
                        sources = retrouver_sources_citees(
                            reponse_fictive,
                            contexte,
                        )
                    except ValueError as erreur:
                        st.error(str(erreur))
                    else:
                        if not sources:
                            st.warning(
                                "Aucune citation détectée. Ce contrôle ne permet pas de conclure que la réponse est suffisamment sourcée."
                            )
                        else:
                            st.success(
                                "Toutes les références détectées figurent dans le contexte."
                            )
                            for source in sources:
                                st.text(
                                    f"[{source['id']}] {source['title']}"
                                )
                                st.caption(source["source"])
                                st.text(source["url"])

                            st.caption(
                                "La présence des références ne garantit pas que les passages soutiennent les affirmations."
                            )

            if corpus_fictif:
                with st.expander("Réponse simulée", expanded=True):
                    st.caption(
                        "Simulation déterministe : reprise du premier passage. Aucun modèle IA ni service externe n’est appelé."
                    )

                    try:
                        simulation = preparer_reponse_simulee(
                            question,
                            resultats,
                        )
                    except GenerationIndisponible:
                        st.error("La génération est temporairement indisponible. Les passages documentaires restent consultables.")
                    except ValueError as erreur:
                        st.error(f"La simulation n’a pas pu aboutir : {erreur}")
                    else:
                        if simulation["statut"] == "sans_contexte":
                            st.info(simulation["reponse"])
                        elif simulation["statut"] == "sans_citation":
                            st.warning("Aucune citation détectée. La réponse n’est pas validée comme sourcée.")
                            st.text(simulation["reponse"])
                        else:
                            st.text(simulation["reponse"])

                            for source in simulation["sources"]:
                                st.text(
                                    f"[{source['id']}] {source['title']}"
                                )
                                st.caption(source["source"])
                                st.text(source["url"])

                            st.caption("Les références appartiennent au contexte. Ce contrôle ne valide pas le sens de la réponse.")

            st.download_button(
                "Télécharger le rapport",
                construire_rapport_recherche(question, resultats),
                file_name="rapport_recherche.txt",
                mime="text/plain",
                on_click="ignore",
            )
