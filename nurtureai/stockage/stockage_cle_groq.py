"""Persistance volontaire de la clé Groq, séparée du profil navigateur."""

import streamlit as st


CLE_STOCKAGE_GROQ = "nurtureai:groq:v1"

_JS_STOCKAGE = """
        export default function({ data, setStateValue }) {
            function publier(operation) {
                try {
                    if (operation) {
                        if (operation.cle === null) {
                            localStorage.removeItem(data.emplacement);
                        } else {
                            localStorage.setItem(data.emplacement, operation.cle);
                        }
                    }
                    setStateValue("resultat", {
                        cle: localStorage.getItem(data.emplacement),
                        operation: operation?.id ?? null,
                        erreur: false,
                    });
                } catch {
                    setStateValue("resultat", {
                        cle: null,
                        operation: operation?.id ?? null,
                        erreur: true,
                    });
                }
            }

            if (data.operation && data.operation.id !== data.derniere_operation) {
                publier(data.operation);
            } else if (data.demander_lecture) {
                publier(null);
            }

            const changementStockage = (event) => {
                if (event.key === data.emplacement || event.key === null) {
                    publier(null);
                }
            };
            window.addEventListener("storage", changementStockage);
            return () => window.removeEventListener("storage", changementStockage);
        }
"""


def synchroniser_stockage_cle_groq(operation: dict | None) -> dict | None:
    """Retourne la copie du navigateur et l’acquittement d’une éventuelle écriture."""
    cle_composant = "groq_stockage_navigateur"
    precedent = st.session_state.get(cle_composant, {}).get("resultat")
    composant = st.components.v2.component( # type: ignore
        "nurtureai_stockage_cle_groq", js=_JS_STOCKAGE,
    )
    resultat = composant(
        key=cle_composant,
        height=0,
        data={
            "emplacement": CLE_STOCKAGE_GROQ,
            "demander_lecture": precedent is None,
            "derniere_operation": precedent.get("operation") if precedent else None,
            "operation": operation,
        },
        on_resultat_change=lambda: None,
    )
    return resultat.get("resultat")
