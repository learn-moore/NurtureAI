LIBELLES_PARCOURS = {
    "conception": "Projet de conception",
    "pregnancy": "Grossesse",
}


def ecran_du_parcours(parcours):
    """Renvoie le libellé de suivi correspondant au parcours actif."""
    if parcours is None:
        return None
    if parcours.type == "pregnancy":
        return "Grossesse en cours"
    return "Projet de conception"
