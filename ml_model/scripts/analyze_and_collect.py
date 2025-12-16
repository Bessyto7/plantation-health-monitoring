"""
Script pour analyser les parcelles et collecter immédiatement les images pour l'entraînement.
Ce script utilise la période de 3 jours pour récupérer les images les plus récentes,
conformément aux préférences de l'utilisateur.
"""

import os
import sys
import json
import datetime
import requests
from PIL import Image
import io
import time
import traceback

# Ajouter les répertoires au path pour les importations
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
src_dir = os.path.join(parent_dir, 'src')
sys.path.append(parent_dir)
sys.path.append(src_dir)

# Import après avoir ajouté les chemins
import satellite_imagery
from satellite_imagery import SatelliteImageProcessor, initialize_earth_engine, check_satellite_availability
from geoalchemy2.shape import to_shape

# Configuration
DATA_RAW_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'raw'))
DB_URI = 'postgresql://postgres:postgis663@localhost:5001/cacao_surveillance'

def ensure_dirs():
    """Crée les répertoires nécessaires s'ils n'existent pas."""
    os.makedirs(DATA_RAW_DIR, exist_ok=True)
    os.makedirs(os.path.join(DATA_RAW_DIR, 'healthy'), exist_ok=True)
    os.makedirs(os.path.join(DATA_RAW_DIR, 'infected_early'), exist_ok=True)
    os.makedirs(os.path.join(DATA_RAW_DIR, 'infected_advanced'), exist_ok=True)

def analyze_and_collect(parcel_id=None, max_parcels=5):
    """
    Analyse les parcelles et collecte les images immédiatement.
    
    Args:
        parcel_id: ID d'une parcelle spécifique ou None pour toutes
        max_parcels: Nombre maximum de parcelles à traiter
    """
    try:
        # Initialiser Earth Engine et le processeur satellite
        initialize_earth_engine()
        processor = SatelliteImageProcessor(DB_URI)
        
        # Importer les modèles et l'application Flask
        from src.app import Parcel, db, Analysis, app
        
        # Créer un contexte d'application Flask
        with app.app_context():
            # Récupérer les parcelles
            query = db.session.query(Parcel)
            if parcel_id is not None:
                query = query.filter(Parcel.id == parcel_id)
            parcels = query.limit(max_parcels).all()
        
        print(f"Analyse et collecte d'images pour {len(parcels)} parcelles...")
        
        for parcel in parcels:
            print(f"\n=== Traitement de la parcelle {parcel.id} - {parcel.name} ===")
            
            # Convertir la géométrie PostGIS en format exploitable
            with app.app_context():
                geom = to_shape(parcel.geometry)
                coords = [[[p[0], p[1]] for p in geom.exterior.coords]]
            
            # Vérifier la disponibilité des images satellites
            print(f"Vérification de la disponibilité des images satellites...")
            availability = check_satellite_availability(coords)
            if not availability.get('available', False):
                print(f"  [!] Aucune image satellite disponible pour cette parcelle!")
                print(f"  Dates disponibles: {availability.get('dates', [])}")
                continue
            
            print(f"  [OK] Images disponibles: {availability.get('count', 0)} images trouvées")
            
            # Analyser la parcelle pour obtenir des URLs fraîches
            print(f"Analyse de la parcelle pour obtenir des images récentes (période: 3 jours)...")
            analysis_results = processor.analyze_parcel(parcel.id, coords)
            
            if 'error' in analysis_results:
                print(f"  [!] Erreur lors de l'analyse: {analysis_results['error']}")
                continue
                
            print(f"  [OK] Analyse réussie!")
            
            # Récupérer les URLs des images
            rgb_url = analysis_results['images']['rgb']
            ndvi_url = analysis_results['images']['ndvi']
            
            # Créer un répertoire pour cette parcelle
            parcel_dir = os.path.join(DATA_RAW_DIR, f"parcel_{parcel.id}")
            os.makedirs(parcel_dir, exist_ok=True)
            
            # Télécharger l'image RGB immédiatement
            if rgb_url:
                print(f"  Téléchargement de l'image naturelle (RGB)...")
                try:
                    rgb_response = requests.get(rgb_url, timeout=30)
                    if rgb_response.status_code == 200:
                        rgb_img = Image.open(io.BytesIO(rgb_response.content))
                        rgb_path = os.path.join(parcel_dir, f"rgb_{parcel.id}.png")
                        rgb_img.save(rgb_path)
                        print(f"  [OK] Image RGB sauvegardée: {rgb_path}")
                    else:
                        print(f"  [!] Erreur HTTP lors du téléchargement de l'image RGB: {rgb_response.status_code}")
                except Exception as e:
                    print(f"  [!] Erreur lors du téléchargement de l'image RGB: {str(e)}")
            
            # Télécharger l'image NDVI immédiatement
            if ndvi_url:
                print(f"  Téléchargement de l'image d'indice NDVI...")
                try:
                    ndvi_response = requests.get(ndvi_url, timeout=30)
                    if ndvi_response.status_code == 200:
                        ndvi_img = Image.open(io.BytesIO(ndvi_response.content))
                        ndvi_path = os.path.join(parcel_dir, f"ndvi_{parcel.id}.png")
                        ndvi_img.save(ndvi_path)
                        print(f"  [OK] Image NDVI sauvegardée: {ndvi_path}")
                    else:
                        print(f"  [!] Erreur HTTP lors du téléchargement de l'image NDVI: {ndvi_response.status_code}")
                except Exception as e:
                    print(f"  [!] Erreur lors du téléchargement de l'image NDVI: {str(e)}")
            
            # Créer un fichier de métadonnées
            with app.app_context():
                # Récupérer les dernières données d'analyse
                analysis = db.session.query(Analysis).filter_by(parcel_id=parcel.id).order_by(Analysis.analysis_date.desc()).first()
                
                # Créer les métadonnées
                metadata = {
                    'parcel_id': parcel.id,
                    'parcel_name': parcel.name,
                    'analysis_id': analysis.id,
                    'analysis_date': analysis.analysis_date.isoformat(),
                    'ndvi_mean': analysis.ndvi_mean,
                    'ndvi_min': analysis.ndvi_min,
                    'ndvi_max': analysis.ndvi_max,
                    'ndwi_mean': analysis.ndwi_mean,
                    'ndwi_min': analysis.ndwi_min,
                    'ndwi_max': analysis.ndwi_max,
                    'health_status': analysis.health_status,
                    'label': None,  # À remplir manuellement pour l'entraînement
                    'rgb_image': f"rgb_{parcel.id}.png",
                    'ndvi_image': f"ndvi_{parcel.id}.png"
                }
                
                # Sauvegarder les métadonnées
                metadata_path = os.path.join(parcel_dir, 'metadata.json')
                with open(metadata_path, 'w') as f:
                    json.dump(metadata, f, indent=2)
                
                print(f"  [OK] Métadonnées sauvegardées: {metadata_path}")
            
            # Pause pour éviter de surcharger l'API
            print("  Pause de 5 secondes avant la parcelle suivante...")
            time.sleep(5)
        
        print("\n[TERMINE] Analyse et collecte d'images terminées!")
            
    except Exception as e:
        print(f"Erreur lors de l'analyse et de la collecte d'images:")
        print(str(e))
        traceback.print_exc()

def main():
    # Créer les répertoires nécessaires
    ensure_dirs()
    
    # Analyser et collecter les images
    analyze_and_collect()
    
    print("\n[INSTRUCTIONS] Etapes suivantes:")
    print("1. Les images sont sauvegardées dans ml_model/data/raw/parcel_X/")
    print("2. Pour préparer l'entraînement du modèle de classification CSSVD:")
    print("   a. Examinez les images RGB et NDVI dans chaque répertoire de parcelle")
    print("   b. Dans chaque fichier metadata.json, ajoutez une étiquette appropriée:")
    print("      - 'healthy': pour les parcelles en bonne santé")
    print("      - 'infected_early': pour les infections précoces du CSSVD")
    print("      - 'infected_advanced': pour les infections avancées du CSSVD")
    print("3. Alternativement, vous pouvez copier les images dans les répertoires correspondants:")
    print("   ml_model/data/raw/healthy/, infected_early/, infected_advanced/")

if __name__ == "__main__":
    main()
