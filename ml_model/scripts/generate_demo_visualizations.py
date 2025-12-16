"""
Script de génération d'exemples de visualisations pour le système de détection du CSSV.
Ce script crée des visualisations de démonstration pour illustrer les capacités du système
sans nécessiter de données réelles complètes.
"""

import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.colors as mcolors
from datetime import datetime, timedelta
from PIL import Image, ImageDraw, ImageFont
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')

# Ajouter le répertoire parent au path pour pouvoir importer les modules existants
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(parent_dir)

# Importer notre visualiseur de résultats
from ml_model.scripts.cssv_result_visualizer import CSSVResultVisualizer

# Configuration des chemins
OUTPUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'outputs'))
DEMO_DIR = os.path.join(OUTPUT_DIR, 'demo')
VISUALIZATION_DIR = os.path.join(DEMO_DIR, 'visualization')
REPORT_DIR = os.path.join(DEMO_DIR, 'reports')
RISK_MAPS_DIR = os.path.join(DEMO_DIR, 'risk_maps')

# S'assurer que les répertoires existent
os.makedirs(DEMO_DIR, exist_ok=True)
os.makedirs(VISUALIZATION_DIR, exist_ok=True)
os.makedirs(REPORT_DIR, exist_ok=True)
os.makedirs(RISK_MAPS_DIR, exist_ok=True)

def generate_time_series_data(num_days=60, seed=None):
    """
    Génère des données temporelles simulées pour les indices NDVI et NDWI.
    
    Args:
        num_days: Nombre de jours à simuler
        seed: Graine pour la reproductibilité
        
    Returns:
        DataFrame avec dates, NDVI et NDWI
    """
    if seed is not None:
        np.random.seed(seed)
    
    # Dates (de il y a num_days jours jusqu'à aujourd'hui)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=num_days)
    dates = pd.date_range(start=start_date, end=end_date, freq='D')
    
    # Valeurs de base pour le NDVI et le NDWI
    base_ndvi = 0.75
    base_ndwi = 0.45
    
    # Générer des valeurs avec des tendances et du bruit
    ndvi_values = []
    ndwi_values = []
    
    for i in range(len(dates)):
        # Ajouter une tendance (décroissante pour le NDVI, moins pour le NDWI)
        day_factor = i / len(dates)
        ndvi_trend = -0.25 * day_factor  # Déclin progressif jusqu'à -0.25
        ndwi_trend = -0.10 * day_factor  # Déclin plus léger
        
        # Ajouter du bruit
        ndvi_noise = np.random.normal(0, 0.02)
        ndwi_noise = np.random.normal(0, 0.015)
        
        # Calculer les valeurs finales
        ndvi = base_ndvi + ndvi_trend + ndvi_noise
        ndwi = base_ndwi + ndwi_trend + ndwi_noise
        
        # S'assurer que les valeurs restent dans des plages réalistes
        ndvi = max(0.0, min(1.0, ndvi))
        ndwi = max(-0.2, min(0.8, ndwi))
        
        ndvi_values.append(ndvi)
        ndwi_values.append(ndwi)
    
    # Créer le DataFrame
    df = pd.DataFrame({
        'date': dates,
        'ndvi': ndvi_values,
        'ndwi': ndwi_values
    })
    
    return df

def generate_time_series_plot(parcel_id, time_series_data, output_dir):
    """
    Génère un graphique d'évolution temporelle des indices NDVI et NDWI.
    
    Args:
        parcel_id: ID de la parcelle
        time_series_data: DataFrame avec les données temporelles
        output_dir: Répertoire de sortie
        
    Returns:
        Chemin vers l'image générée
    """
    plt.figure(figsize=(12, 6))
    
    # Sous-graphique pour NDVI
    plt.subplot(2, 1, 1)
    plt.plot(time_series_data['date'], time_series_data['ndvi'], 'g-', marker='o', markersize=4)
    plt.title(f'Évolution du NDVI - Parcelle {parcel_id}')
    plt.ylabel('NDVI')
    plt.grid(True, linestyle='--', alpha=0.6)
    
    # Ligne horizontale pour le seuil critique du NDVI
    plt.axhline(y=0.6, color='r', linestyle='--', alpha=0.5)
    plt.text(time_series_data['date'].iloc[5], 0.61, 'Seuil critique pour le CSSV', 
             color='r', fontsize=9, va='bottom')
    
    # Sous-graphique pour NDWI
    plt.subplot(2, 1, 2)
    plt.plot(time_series_data['date'], time_series_data['ndwi'], 'b-', marker='o', markersize=4)
    plt.title(f'Évolution du NDWI - Parcelle {parcel_id}')
    plt.ylabel('NDWI')
    plt.grid(True, linestyle='--', alpha=0.6)
    
    # Ajouter une annotation pour expliquer le pattern du CSSV
    if parcel_id == 1:  # Premier exemple: expliquer le pattern du CSSV
        plt.figtext(0.5, 0.01, 
                   "Signature caractéristique du CSSV: baisse marquée du NDVI avec déclin plus modéré du NDWI", 
                   ha="center", fontsize=10, bbox={"facecolor":"orange", "alpha":0.2, "pad":5})
    
    plt.tight_layout()
    
    # Sauvegarder le graphique
    output_path = os.path.join(output_dir, f'parcel_{parcel_id}_time_series.png')
    plt.savefig(output_path, dpi=150)
    plt.close()
    
    print(f"Graphique temporel généré: {output_path}")
    return output_path

def generate_risk_map(num_parcels=15, output_dir=RISK_MAPS_DIR):
    """
    Génère une carte de risque pour plusieurs parcelles.
    
    Args:
        num_parcels: Nombre de parcelles à inclure
        output_dir: Répertoire de sortie
        
    Returns:
        Chemin vers l'image générée
    """
    # Simuler des données de parcelles avec différents niveaux de risque
    np.random.seed(42)  # Pour la reproductibilité
    
    # Générer des coordonnées aléatoires pour un groupe de parcelles
    base_lat, base_lon = 7.5, -5.2  # Coordonnées approximatives de la Côte d'Ivoire
    
    parcels_data = []
    for i in range(1, num_parcels + 1):
        # Simuler un score de risque
        risk_score = np.random.uniform(0, 100)
        
        # Déterminer le statut en fonction du score
        if risk_score >= 70:
            status = 'high_risk'
            label = 'Présence de CSSV suspectée'
        elif risk_score >= 40:
            status = 'medium_risk'
            label = 'Signes à surveiller'
        else:
            status = 'low_risk'
            label = 'Parcelle probablement saine'
        
        # Coordonnées avec un peu de dispersion autour du point de base
        lat = base_lat + np.random.normal(0, 0.05)
        lon = base_lon + np.random.normal(0, 0.05)
        
        # Créer un simple polygone pour la parcelle
        size = np.random.uniform(0.005, 0.015)
        polygon = [
            [lon, lat],
            [lon + size, lat],
            [lon + size, lat + size],
            [lon, lat + size],
            [lon, lat]
        ]
        
        parcels_data.append({
            'parcel_id': i,
            'risk_score': risk_score,
            'status': status,
            'label': label,
            'polygon': polygon
        })
    
    # Créer la figure
    plt.figure(figsize=(12, 10))
    
    # Définir les couleurs pour les différents niveaux de risque
    colors = {
        'high_risk': '#d9534f',   # Rouge
        'medium_risk': '#f0ad4e', # Orange
        'low_risk': '#5cb85c'     # Vert
    }
    
    # Tracer chaque parcelle
    for parcel in parcels_data:
        polygon = np.array(parcel['polygon'])
        plt.fill(polygon[:, 0], polygon[:, 1], 
                 color=colors[parcel['status']], 
                 alpha=0.7, 
                 edgecolor='black',
                 linewidth=1)
        
        # Ajouter l'ID de la parcelle
        centroid_x = np.mean(polygon[:, 0])
        centroid_y = np.mean(polygon[:, 1])
        plt.text(centroid_x, centroid_y, str(parcel['parcel_id']), 
                 fontsize=10, ha='center', va='center')
    
    # Ajouter une légende
    legend_patches = [
        mpatches.Patch(color=colors['low_risk'], label='Parcelle probablement saine'),
        mpatches.Patch(color=colors['medium_risk'], label='Signes à surveiller'),
        mpatches.Patch(color=colors['high_risk'], label='Présence de CSSV suspectée')
    ]
    plt.legend(handles=legend_patches, loc='upper right')
    
    # Ajouter des axes et des titres
    plt.xlabel('Longitude')
    plt.ylabel('Latitude')
    plt.title('Carte de Risque CSSV - Vue d\'ensemble des parcelles')
    
    # Ajouter une échelle approximative
    plt.figtext(0.15, 0.05, "Note: Cette carte est générée à titre d'exemple et ne représente pas de données réelles.",
               fontsize=9, style='italic')
    
    # Sauvegarder la carte
    output_path = os.path.join(output_dir, 'carte_risque_cssv.png')
    plt.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close()
    
    print(f"Carte de risque générée: {output_path}")
    return output_path

def generate_sample_analysis_results(num_parcels=5):
    """
    Génère des résultats d'analyse simulés pour plusieurs parcelles.
    
    Args:
        num_parcels: Nombre de parcelles à simuler
        
    Returns:
        Liste de dictionnaires avec les résultats d'analyse
    """
    results = []
    
    for i in range(1, num_parcels + 1):
        # Définir différentes situations pour les exemples
        if i == 1:
            # Parcelle 1: Risque élevé (pour démonstration d'alerte)
            risk_score = 85.0
            status = 'high_risk'
            message = 'Présence de CSSV fortement suspectée'
            confidence = 78.0
            ndvi_short_change = -0.15
            ndwi_short_change = -0.05
            ndvi_long_trend = -0.003
            ndwi_long_trend = -0.001
            drought_factor = 0.1
            harvest_factor = 0.2
        elif i == 2:
            # Parcelle 2: Risque moyen (pour démonstration de surveillance)
            risk_score = 55.0
            status = 'medium_risk'
            message = 'Signes potentiels de CSSV - À surveiller'
            confidence = 65.0
            ndvi_short_change = -0.08
            ndwi_short_change = -0.04
            ndvi_long_trend = -0.002
            ndwi_long_trend = -0.001
            drought_factor = 0.3
            harvest_factor = 0.4
        else:
            # Autres parcelles: Risque faible (pour démonstration de parcelle saine)
            risk_score = np.random.uniform(10, 35)
            status = 'low_risk'
            message = 'Aucun signe suspect de CSSV détecté'
            confidence = np.random.uniform(70, 90)
            ndvi_short_change = np.random.uniform(-0.05, 0)
            ndwi_short_change = np.random.uniform(-0.03, 0)
            ndvi_long_trend = np.random.uniform(-0.001, 0)
            ndwi_long_trend = np.random.uniform(-0.0005, 0)
            drought_factor = np.random.uniform(0.1, 0.4)
            harvest_factor = np.random.uniform(0.1, 0.5)
        
        # Créer le résultat d'analyse
        result = {
            'parcel_id': i,
            'date': datetime.now(),
            'status': status,
            'message': message,
            'risk_score': risk_score,
            'confidence': confidence,
            'ndvi_short_change': ndvi_short_change,
            'ndwi_short_change': ndwi_short_change,
            'ndvi_long_trend': ndvi_long_trend,
            'ndwi_long_trend': ndwi_long_trend,
            'drought_factor': drought_factor,
            'harvest_factor': harvest_factor,
            'visualization_path': os.path.join(VISUALIZATION_DIR, f'parcel_{i}_time_series.png')
        }
        
        results.append(result)
    
    return results

def main():
    """Fonction principale pour générer les visualisations de démonstration."""
    
    print("\n=== Génération de visualisations de démonstration pour le système de détection du CSSV ===\n")
    
    # 1. Générer des séries temporelles pour plusieurs parcelles
    print("1. Génération des graphiques d'évolution temporelle NDVI/NDWI...\n")
    for i in range(1, 4):  # 3 parcelles différentes
        # Générer des données avec des caractéristiques différentes selon la parcelle
        if i == 1:
            # Parcelle 1: Montre clairement le pattern du CSSV (forte baisse NDVI, baisse légère NDWI)
            time_series_data = generate_time_series_data(seed=i)
        elif i == 2:
            # Parcelle 2: Montre un début de pattern suspect (baisse modérée NDVI et NDWI)
            time_series_data = generate_time_series_data(seed=i+10)
            # Ajuster pour montrer un pattern moins prononcé
            time_series_data['ndvi'] = time_series_data['ndvi'] * 0.9 + 0.1
        else:
            # Parcelle 3: Parcelle saine (variations minimales)
            time_series_data = generate_time_series_data(seed=i+20)
            # Ajuster pour montrer une parcelle saine
            time_series_data['ndvi'] = time_series_data['ndvi'] * 0.3 + 0.7
            time_series_data['ndwi'] = time_series_data['ndwi'] * 0.3 + 0.5
            
        generate_time_series_plot(i, time_series_data, VISUALIZATION_DIR)
    
    # 2. Générer une carte de risque
    print("\n2. Génération de la carte de risque CSSV...\n")
    risk_map_path = generate_risk_map()
    
    # 3. Générer des rapports pour les agriculteurs
    print("\n3. Génération des rapports adaptés aux agriculteurs...\n")
    
    # Initialiser le visualiseur
    visualizer = CSSVResultVisualizer()
    
    # Générer des résultats d'analyse simulés
    analysis_results = generate_sample_analysis_results()
    
    # Créer les rapports pour chaque résultat
    for result in analysis_results:
        # Rapport détaillé
        report_path = visualizer.create_parcel_report(result)
        print(f"Rapport détaillé généré: {report_path}")
        
        # Rapport simplifié pour agriculteurs
        farmer_report_path = visualizer.create_farmer_friendly_report(result)
        print(f"Rapport agriculteur généré: {farmer_report_path}")
    
    # 4. Créer un résumé global
    print("\n4. Génération du résumé global des parcelles...\n")
    df_results = pd.DataFrame(analysis_results)
    summary_path = visualizer.create_multi_parcel_summary(df_results)
    print(f"Résumé global généré: {summary_path}")
    
    print("\n=== Génération des visualisations terminée ===")
    print(f"Tous les fichiers ont été sauvegardés dans: {DEMO_DIR}")
    print("Ces exemples peuvent être utilisés pour démonstration.")

if __name__ == "__main__":
    main()
