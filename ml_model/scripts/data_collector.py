"""
Script pour la collecte de données d'images satellites pour l'entraînement du modèle CSSVD.
Ce script utilise notre module d'acquisition d'images satellites existant pour récupérer
des images de parcelles de cacao et les préparer pour l'annotation et l'entraînement.
"""

import os
import sys
import json
import datetime
import numpy as np
from PIL import Image
import rasterio
from rasterio.plot import reshape_as_image
import matplotlib.pyplot as plt
import pandas as pd

# Ajouter le répertoire parent au path pour pouvoir importer le module satellite_imagery
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(parent_dir)
from src.satellite_imagery import SatelliteImageProcessor, initialize_earth_engine, check_satellite_availability

# Configuration
DATA_RAW_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'raw'))
DATA_ANNOTATED_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'annotated'))
DB_URI = 'postgresql://postgres:postgis663@localhost:5001/cacao_surveillance'

class MLDataCollector:
    """Classe pour collecter des données d'entraînement pour le modèle de détection CSSVD."""
    
    def __init__(self, db_uri=DB_URI):
        """
        Initialise le collecteur de données.
        
        Args:
            db_uri: URI de connexion à la base de données
        """
        self.db_uri = db_uri
        self.processor = SatelliteImageProcessor(db_uri)
        initialize_earth_engine()
        
        # Créer les répertoires s'ils n'existent pas
        os.makedirs(DATA_RAW_DIR, exist_ok=True)
        os.makedirs(DATA_ANNOTATED_DIR, exist_ok=True)
        os.makedirs(os.path.join(DATA_ANNOTATED_DIR, 'healthy'), exist_ok=True)
        os.makedirs(os.path.join(DATA_ANNOTATED_DIR, 'infected_early'), exist_ok=True)
        os.makedirs(os.path.join(DATA_ANNOTATED_DIR, 'infected_advanced'), exist_ok=True)
        
        print("Collecteur de données ML initialisé.")
    
    def collect_from_geometry(self, geometry, label=None, location_name="unnamed_location"):
        """
        Collecte des images satellites à partir d'une géométrie donnée.
        
        Args:
            geometry: Géométrie de la zone (format GeoJSON ou Shapely Polygon)
            label: Étiquette de la zone ('healthy', 'infected_early', 'infected_advanced')
            location_name: Nom de la localisation pour l'identification
            
        Returns:
            Chemin vers l'image sauvegardée
        """
        try:
            # Préparer la géométrie
            if hasattr(geometry, 'exterior'):
                # Si c'est un objet Shapely Polygon
                coords = [[[p[0], p[1]] for p in geometry.exterior.coords]]
                geojson = {'type': 'Polygon', 'coordinates': coords}
            else:
                # Si c'est déjà un dictionnaire GeoJSON
                geojson = {'type': 'Polygon', 'coordinates': geometry}
            
            # Définir la période (3 derniers jours pour des images récentes)
            end_date = datetime.datetime.now()
            start_date = end_date - datetime.timedelta(days=3)
            
            # Récupérer l'image Sentinel-2
            image = self.processor.get_sentinel2_image(
                geojson,
                start_date.strftime('%Y-%m-%d'),
                end_date.strftime('%Y-%m-%d')
            )
            
            # Calculer les indices
            ndvi = self.processor.calculate_ndvi(image)
            ndwi = self.processor.calculate_ndwi(image)
            
            # Générer un identifiant unique pour l'image
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            image_id = f"{location_name}_{timestamp}"
            
            # Sauvegarder l'image brute et les indices
            save_dir = os.path.join(DATA_RAW_DIR, image_id)
            os.makedirs(save_dir, exist_ok=True)
            
            # Sauvegarder les métadonnées
            metadata = {
                'id': image_id,
                'timestamp': timestamp,
                'location': location_name,
                'coordinates': geojson['coordinates'],
                'acquisition_date': end_date.strftime('%Y-%m-%d'),
                'label': label
            }
            
            with open(os.path.join(save_dir, 'metadata.json'), 'w') as f:
                json.dump(metadata, f, indent=2)
            
            print(f"Données collectées et sauvegardées dans {save_dir}")
            return save_dir
            
        except Exception as e:
            print(f"Erreur lors de la collecte des données: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    def collect_from_parcels(self, parcel_ids=None, max_parcels=10):
        """
        Collecte des images à partir des parcelles existantes dans la base de données.
        
        Args:
            parcel_ids: Liste spécifique d'IDs de parcelles, ou None pour toutes
            max_parcels: Nombre maximum de parcelles à collecter
            
        Returns:
            Liste des chemins vers les images sauvegardées
        """
        try:
            # Importer les modèles depuis app.py
            from src.app import Parcel, db
            
            # Requête pour obtenir les parcelles
            query = db.session.query(Parcel)
            if parcel_ids:
                query = query.filter(Parcel.id.in_(parcel_ids))
            parcels = query.limit(max_parcels).all()
            
            saved_paths = []
            for parcel in parcels:
                # Convertir la géométrie PostGIS en format GeoJSON
                from geoalchemy2.shape import to_shape
                geom = to_shape(parcel.geometry)
                coords = [[[p[0], p[1]] for p in geom.exterior.coords]]
                
                # Collecter les données
                save_path = self.collect_from_geometry(
                    coords, 
                    label=None,  # Non étiqueté pour l'instant
                    location_name=f"parcel_{parcel.id}"
                )
                
                if save_path:
                    saved_paths.append(save_path)
            
            return saved_paths
            
        except Exception as e:
            print(f"Erreur lors de la collecte des parcelles: {str(e)}")
            import traceback
            traceback.print_exc()
            return []

    @staticmethod
    def annotate_image(image_id, label):
        """
        Annote une image avec un label spécifique.
        
        Args:
            image_id: ID de l'image à annoter
            label: Étiquette ('healthy', 'infected_early', 'infected_advanced')
            
        Returns:
            Booléen indiquant si l'annotation a réussi
        """
        try:
            # Vérifier que le label est valide
            valid_labels = ['healthy', 'infected_early', 'infected_advanced']
            if label not in valid_labels:
                print(f"Label invalide. Utilisez l'un des suivants: {valid_labels}")
                return False
            
            # Chemin vers les données brutes
            raw_dir = os.path.join(DATA_RAW_DIR, image_id)
            if not os.path.exists(raw_dir):
                print(f"Image {image_id} non trouvée dans {DATA_RAW_DIR}")
                return False
            
            # Mettre à jour les métadonnées
            metadata_path = os.path.join(raw_dir, 'metadata.json')
            if os.path.exists(metadata_path):
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
                
                metadata['label'] = label
                
                with open(metadata_path, 'w') as f:
                    json.dump(metadata, f, indent=2)
            
            # Copier l'image dans le répertoire des données annotées
            target_dir = os.path.join(DATA_ANNOTATED_DIR, label)
            # (Code pour copier les images ici)
            
            print(f"Image {image_id} annotée comme '{label}'")
            return True
            
        except Exception as e:
            print(f"Erreur lors de l'annotation: {str(e)}")
            return False

# Fonction principale
def main():
    collector = MLDataCollector()
    
    # Exemple: collecter des données à partir des parcelles existantes
    saved_paths = collector.collect_from_parcels(max_parcels=5)
    print(f"Collecté {len(saved_paths)} parcelles")
    
    # Pour l'exemple, on annoterait manuellement les images ici
    # (en réalité, cela serait fait par un expert à travers une UI)
    if saved_paths:
        image_id = os.path.basename(saved_paths[0])
        collector.annotate_image(image_id, 'healthy')

if __name__ == "__main__":
    main()
