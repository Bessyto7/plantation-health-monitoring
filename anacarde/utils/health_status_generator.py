"""
Module pour générer un statut de santé descriptif pour les parcelles d'anacarde
basé sur les valeurs NDVI et NDWI
"""

# Seuils pour les différents états de santé basés sur NDVI
NDVI_THRESHOLDS = {
    'EXCELLENT': 0.7,    # NDVI >= 0.7
    'BON': 0.5,          # 0.5 <= NDVI < 0.7
    'MOYEN': 0.3,        # 0.3 <= NDVI < 0.5
    'FAIBLE': 0.1,       # 0.1 <= NDVI < 0.3
    'CRITIQUE': -0.1     # NDVI < 0.1
}

# Seuils pour NDWI (indication de stress hydrique)
NDWI_THRESHOLDS = {
    'NORMAL': -0.3,      # NDWI >= -0.3 (peu de stress hydrique)
    'STRESS_MODERE': -0.5, # -0.5 <= NDWI < -0.3 (stress modéré)
    'STRESS_SEVERE': -1.0  # NDWI < -0.5 (stress sévère)
}

def get_health_status_text(ndvi, ndwi):
    """
    Convertit les valeurs NDVI et NDWI en description textuelle de l'état général
    
    Args:
        ndvi (float): Indice de végétation NDVI
        ndwi (float): Indice d'eau NDWI
        
    Returns:
        dict: Dictionnaire contenant le texte descriptif et la couleur associée
    """
    # Vérifier que les valeurs sont des nombres
    try:
        ndvi = float(ndvi)
        ndwi = float(ndwi)
    except (TypeError, ValueError):
        return {"text": "Données insuffisantes", "color": "#999"}
    
    # Déterminer l'état de végétation basé sur NDVI
    vegetation_status = ""
    status_color = ""
    stress_hydrique = ""
    
    # Évaluer l'état de végétation
    if ndvi >= NDVI_THRESHOLDS['EXCELLENT']:
        vegetation_status = "Excellente"
        status_color = "#006400"  # Vert foncé
    elif ndvi >= NDVI_THRESHOLDS['BON']:
        vegetation_status = "Bonne"
        status_color = "#32CD32"  # Vert lime
    elif ndvi >= NDVI_THRESHOLDS['MOYEN']:
        vegetation_status = "Moyenne"
        status_color = "#FFA500"  # Orange
    elif ndvi >= NDVI_THRESHOLDS['FAIBLE']:
        vegetation_status = "Faible"
        status_color = "#FF4500"  # Rouge-orangé
    else:
        vegetation_status = "Critique"
        status_color = "#FF0000"  # Rouge
    
    # Évaluer le stress hydrique
    if ndwi >= NDWI_THRESHOLDS['NORMAL']:
        stress_hydrique = "sans stress hydrique"
    elif ndwi >= NDWI_THRESHOLDS['STRESS_MODERE']:
        stress_hydrique = "stress hydrique modéré"
        # Dégrader légèrement l'état si stress modéré
        if vegetation_status == "Excellente":
            vegetation_status = "Bonne"
            status_color = "#32CD32"
    else:
        stress_hydrique = "stress hydrique élevé"
        # Dégrader davantage l'état si stress sévère
        if vegetation_status in ["Excellente", "Bonne"]:
            vegetation_status = "Moyenne"
            status_color = "#FFA500"
    
    # Générer le texte descriptif complet
    descriptive_text = f"Végétation {vegetation_status.lower()}, {stress_hydrique}"
    
    return {
        "text": descriptive_text,
        "color": status_color
    }
