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


def grossesse_active_du_profil(profil):
    """La datation est facultative, seul le parcours actif donne accès au guide."""
    return next((p for p in profil.journeys
                 if p.id == profil.active_journey_id and p.type == "pregnancy"), None)
