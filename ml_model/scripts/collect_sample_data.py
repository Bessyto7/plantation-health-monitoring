"""
Script simplifié pour collecter des échantillons d'images satellites pour l'entraînement.
Ce script récupère les images des parcelles existantes sur une période récente de 3 jours.
"""

import os
import sys
import json
import datetime
import requests
from PIL import Image
import io

# Ajouter les répertoires au path pour les importations
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
src_dir = os.path.join(parent_dir, 'src')
sys.path.append(parent_dir)
sys.path.append(src_dir)

# Import après avoir ajouté les chemins
import satellite_imagery
from satellite_imagery import SatelliteImageProcessor, initialize_earth_engine

# Configuration
DATA_RAW_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'raw'))
DB_URI = 'postgresql://postgres:postgis663@localhost:5001/cacao_surveillance'

def ensure_dirs():
    """Crée les répertoires nécessaires s'ils n'existent pas."""
    os.makedirs(DATA_RAW_DIR, exist_ok=True)
    os.makedirs(os.path.join(DATA_RAW_DIR, 'healthy'), exist_ok=True)
    os.makedirs(os.path.join(DATA_RAW_DIR, 'infected_early'), exist_ok=True)
    os.makedirs(os.path.join(DATA_RAW_DIR, 'infected_advanced'), exist_ok=True)

def collect_parcel_images(parcel_id=None, max_parcels=5):
    """
    Collecte les images des parcelles existantes.
    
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
        
        print(f"Collecte d'images pour {len(parcels)} parcelles...")
        
        for parcel in parcels:
            print(f"Traitement de la parcelle {parcel.id} - {parcel.name}")
            
            # Récupérer la dernière analyse (toujours dans le contexte d'application)
            with app.app_context():
                analysis = db.session.query(Analysis).filter_by(parcel_id=parcel.id).order_by(Analysis.analysis_date.desc()).first()
            
            if not analysis:
                print(f"  Aucune analyse trouvée pour la parcelle {parcel.id}")
                continue
            
            # Créer un répertoire pour cette parcelle
            parcel_dir = os.path.join(DATA_RAW_DIR, f"parcel_{parcel.id}")
            os.makedirs(parcel_dir, exist_ok=True)
            
            # Télécharger l'image RGB
            if analysis.image_path and analysis.image_path.startswith('http'):
                print(f"  Téléchargement de l'image RGB...")
                try:
                    rgb_response = requests.get(analysis.image_path, timeout=30)
                    if rgb_response.status_code == 200:
                        rgb_img = Image.open(io.BytesIO(rgb_response.content))
                        rgb_path = os.path.join(parcel_dir, f"rgb_{parcel.id}.png")
                        rgb_img.save(rgb_path)
                        print(f"  Image RGB sauvegardée dans {rgb_path}")
                    else:
                        print(f"  Erreur lors du téléchargement de l'image RGB: {rgb_response.status_code}")
                except Exception as e:
                    print(f"  Erreur lors du téléchargement de l'image RGB: {str(e)}")
            
            # Télécharger l'image NDVI si disponible
            if hasattr(analysis, 'ndvi_image_path') and analysis.ndvi_image_path and analysis.ndvi_image_path.startswith('http'):
                print(f"  Téléchargement de l'image NDVI...")
                try:
                    ndvi_response = requests.get(analysis.ndvi_image_path, timeout=30)
                    if ndvi_response.status_code == 200:
                        ndvi_img = Image.open(io.BytesIO(ndvi_response.content))
                        ndvi_path = os.path.join(parcel_dir, f"ndvi_{parcel.id}.png")
                        ndvi_img.save(ndvi_path)
                        print(f"  Image NDVI sauvegardée dans {ndvi_path}")
                    else:
                        print(f"  Erreur lors du téléchargement de l'image NDVI: {ndvi_response.status_code}")
                except Exception as e:
                    print(f"  Erreur lors du téléchargement de l'image NDVI: {str(e)}")
            
            # Créer un fichier de métadonnées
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
                'label': None  # À remplir manuellement pour l'entraînement
            }
            
            with open(os.path.join(parcel_dir, 'metadata.json'), 'w') as f:
                json.dump(metadata, f, indent=2)
                
            print(f"  Métadonnées sauvegardées pour la parcelle {parcel.id}")
        
        print("Collecte d'images terminée!")
            
    except Exception as e:
        print(f"Erreur lors de la collecte des images: {str(e)}")
        import traceback
        traceback.print_exc()

def main():
    # Créer les répertoires nécessaires
    ensure_dirs()
    
    # Collecter les images
    collect_parcel_images()
    
    print("\nUtilisation des données collectées :")
    print("1. Les images sont sauvegardées dans les sous-répertoires de ml_model/data/raw/")
    print("2. Pour chaque parcelle, vous avez les images RGB et NDVI, ainsi que les métadonnées")
    print("3. Pour préparer les données d'entraînement, vous devez maintenant MANUELLEMENT :")
    print("   a. Examiner les images et métadonnées dans ml_model/data/raw/")
    print("   b. Décider pour chaque image si elle est 'healthy', 'infected_early' ou 'infected_advanced'")
    print("   c. Modifier le champ 'label' dans le fichier metadata.json correspondant")
    print("   d. Ou alternativement, copier les images dans les répertoires correspondants")
    print("      (ml_model/data/raw/healthy/, .../infected_early/, .../infected_advanced/)")

if __name__ == "__main__":
    main()
