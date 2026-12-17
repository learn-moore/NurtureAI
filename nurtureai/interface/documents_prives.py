"""Relecture locale et gestion des documents de la session Streamlit."""
import streamlit as st

from nurtureai.assistant.documents_prives import FORMATS, importer, passages_actifs


def bibliotheque():
    return st.session_state.setdefault("assistant_documents", {})


def actualiser_recherche():
    for cle in ("assistant_apercu", "assistant_question_soumise", "assistant_resultat",
                "assistant_envoi_termine", "assistant_autorisation"):
        st.session_state.pop(cle, None)
    if "assistant_historique" in st.session_state:
        st.session_state["assistant_historique"] = [
            (q, r) for q, r in st.session_state["assistant_historique"]
            if not r.get("contexte_prive")
        ]


def afficher_provenance(identifiant):
    for doc in bibliotheque().values():
        for extrait in doc["extraits"]:
            if extrait["id"] == identifiant and extrait["actif"]:
                st.text(f"{doc['nom']} · {extrait['lieu']}\n{doc['origine']}")
                st.text(extrait["contenu"])
                return
    st.caption("Document retiré de la session.")


def afficher_document(cle, doc):
    extraits = doc["extraits"]
    nb = sum(e["actif"] for e in extraits)
    with st.container(border=True):
        st.text(doc["nom"])
        st.caption(f"{nb} en recherche · {len(extraits)} proposés · {doc['exclus']} blocs écartés")
        with st.form(f"assistant_revue_{cle}"):
            origine = st.text_input("Provenance · auteur, organisme ou référence et date",
                                    value=doc["origine"], max_chars=180, key=f"assistant_origine_{cle}")
            choix = []
            for n, extrait in enumerate(extraits, 1):
                choix.append(st.checkbox(f"Extrait {n} · {', '.join(extrait['themes'])}",
                                         value=extrait["actif"], key="assistant_" + extrait["id"]))
                st.caption("Emplacement dans le fichier")
                st.text(extrait["lieu"])
                st.text(extrait["contenu"])
            st.caption("Cochez les extraits relus dont vous connaissez la provenance et le droit "
                       "d’utilisation. Décochez ceux à retirer de la recherche, puis enregistrez.")
            if st.form_submit_button("Valider la sélection", icon=":material/check:"):
                if any(choix) and not origine.strip(): # type: ignore
                    st.error("Indiquez la provenance avant de valider les extraits.")
                else:
                    if origine.strip() == doc["origine"] and choix == [e["actif"] for e in extraits]: # type: ignore
                        st.info("Aucune modification de la sélection.")
                    else:
                        doc["origine"] = origine.strip() # type: ignore
                        for extrait, actif in zip(extraits, choix, strict=True):
                            extrait["actif"] = actif
                        actualiser_recherche()
                        st.rerun()
        if st.button("Retirer le document", key=f"assistant_retrait_{cle}", icon=":material/delete:"):
            del bibliotheque()[cle]
            if nb:
                actualiser_recherche()
            st.rerun()


def afficher_bibliotheque():
    docs = bibliotheque()
    actifs = passages_actifs(docs)
    with st.expander("Mes documents", icon=":material/folder_open:", key="assistant_dossier"):
        st.caption(f"Documents en session · {len(docs)}/8     Extraits actifs · {len(actifs)}")
        st.caption("Bibliothèque privée de cette session, exclue des sauvegardes. Une actualisation "
                   "du navigateur peut la vider. Le serveur Streamlit extrait le texte sans appel au fournisseur IA. "
                   "Utilisez des documents généraux sans données personnelles ou médicales individuelles.")
        st.caption("PDF texte, Word DOCX, PowerPoint PPTX, Excel XLSX ou XLS et Markdown UTF-8. "
                   "8 documents, 5 Mo chacun. La sélection par mots-clés ne garantit ni la fiabilité "
                   "ni l’anonymat du contenu. Vérifiez le contexte et les chiffres avant validation.")
        version = st.session_state.get("assistant_lot", 0)
        fichiers = st.file_uploader("Ajouter des documents", type=list(FORMATS), max_upload_size=5,
                                    accept_multiple_files=True, key=f"assistant_fichiers_{version}")
        if fichiers:
            with st.spinner("Analyse des documents…"):
                erreurs = importer(docs, fichiers)
            st.session_state["assistant_erreurs_documents"] = erreurs
            st.session_state["assistant_lot"] = version + 1
            st.rerun()
        for erreur in st.session_state.pop("assistant_erreurs_documents", []):
            st.warning("Document écarté")
            st.text(erreur)
        if docs:
            st.caption("Les passages validés rejoignent la recherche de cette session uniquement. "
                       "Modifier la sélection efface la question en cours et les échanges utilisant "
                       "des extraits privés. Un retrait ne rappelle pas un envoi déjà effectué.")
        for cle, doc in list(docs.items()):
            afficher_document(cle, doc)
