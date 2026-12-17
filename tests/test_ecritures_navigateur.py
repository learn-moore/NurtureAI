"""Rejoue le JS du composant Streamlit avec deux rendus et une mémoire locale fictive."""
import ast
import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.mark.skipif(not shutil.which("node"), reason="Node requis pour le composant navigateur")
def test_ecritures_concurrentes_du_profil_et_du_journal_lh():
    source = Path(__file__).parents[1] / "nurtureai/stockage/stockage_navigateur.py"
    arbre = ast.parse(source.read_text(encoding="utf-8"))
    appel = next(n.value for n in arbre.body if isinstance(n, ast.Assign)
                 and n.targets[0].id == "_composant_stockage")
    js = ast.literal_eval(next(k.value for k in appel.keywords if k.arg == "js"))
    script = """
import assert from "node:assert/strict";
let file = Promise.resolve();
const navigator = {locks: {request(nom, action) {
    file = file.then(() => action({name: nom}));
    return file;
}}};
let contenu = "", ecritures = 0;
const localStorage = {
    getItem: () => contenu,
    setItem(cle, valeur) { contenu = valeur; ecritures++; }
};
const etat = {};
function rendu(reference, cible) {
    composant({
        parentElement: {querySelector: () => ({})},
        data: {cle_stockage: "profil", lecture_reussie: true, sauvegarde_auto: true,
               texte_reference: reference, json_exemple: cible},
        setStateValue: (cle, valeur) => { etat[cle] = valeur; }
    });
}
function profil(date, tests) {
    return JSON.stringify({schema_version: tests ? 5 : 4, exported_at: date,
                           profil: {id: "fictif", journal_lh: tests}});
}
rendu("", profil("1"));
rendu("", profil("2"));
await file;
assert.equal(ecritures, 1);
assert.equal(etat.erreur_operation, null);
assert.equal(etat.texte, contenu);
const initial = contenu;
rendu(initial, profil("3", ["Positif"]));
rendu(initial, profil("4", ["Positif"]));
await file;
assert.equal(ecritures, 2);
assert.equal(etat.erreur_operation, null);
assert.equal(etat.texte, profil("3", ["Positif"]));
contenu = profil("5", ["Incertain"]);
rendu(etat.texte, profil("6", ["Négatif"]));
await file;
assert.match(etat.erreur_operation, /autre onglet/);
assert.equal(contenu, profil("5", ["Incertain"]));
assert.equal(ecritures, 2);
"""
    subprocess.run(
        ["node", "--input-type=module"],
        input=js.replace("export default function(", "function composant(") + script,
        text=True, timeout=10, check=True,
    )
