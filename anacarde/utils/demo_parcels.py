"""
Module pour gérer les parcelles de démonstration d'anacarde.
Fournit des fonctions pour charger et utiliser des parcelles prédéfinies
dans les principales zones de production d'anacarde en Côte d'Ivoire.
"""

import os
import json
import random
from shapely.geometry import shape, mapping
import geopandas as gpd
from datetime import datetime

class AnacardeDemoParcelManager:
    """Gestionnaire de parcelles de démonstration pour l'anacarde."""
    
    def __init__(self):
        """Initialise le gestionnaire de parcelles de démonstration."""
        self.data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')
        self.parcels_file = os.path.join(self.data_dir, 'parcelles_demo.json')
        self.zones_file = os.path.join(self.data_dir, 'zones_anacarde_ci.geojson')
        self.parcels_data = None
        self.zones_data = None
        
        # Charger les données
        self._load_data()
    
    def _load_data(self):
        """Charge les données de parcelles et zones depuis les fichiers."""
        try:
            if os.path.exists(self.parcels_file):
                with open(self.parcels_file, 'r') as f:
                    self.parcels_data = json.load(f)
                print(f"Chargé {len(self.parcels_data.get('parcelles', []))} parcelles de démonstration")
            else:
                print(f"AVERTISSEMENT: Fichier de parcelles non trouvé: {self.parcels_file}")
                self.parcels_data = {"parcelles": []}
                
            if os.path.exists(self.zones_file):
                # Charger avec geopandas pour faciliter les opérations spatiales
                self.zones_data = gpd.read_file(self.zones_file)
                print(f"Chargé {len(self.zones_data)} zones de production d'anacarde")
            else:
                print(f"AVERTISSEMENT: Fichier de zones non trouvé: {self.zones_file}")
                self.zones_data = None
                
        except Exception as e:
            print(f"ERREUR lors du chargement des données de démonstration: {str(e)}")
            self.parcels_data = {"parcelles": []}
            self.zones_data = None
    
    def get_all_demo_parcels(self):
        """
        Récupère toutes les parcelles de démonstration.
        
        Returns:
            Liste de parcelles au format attendu par l'application
        """
        if not self.parcels_data or 'parcelles' not in self.parcels_data:
            return []
            
        # Convertir au format attendu par l'application
        app_parcels = []
        for p in self.parcels_data['parcelles']:
            app_parcels.append({
                'id': p.get('id', 0),
                'name': p.get('nom', 'Parcelle sans nom'),
                'region': p.get('region', ''),
                'area_hectares': p.get('surface_ha', 0),
                'description': p.get('description', ''),
                'geometry': p.get('geometry', None)
            })
            
        return app_parcels
    
    def get_demo_parcel_by_id(self, parcel_id):
        """
        Récupère une parcelle de démonstration par son ID.
        
        Args:
            parcel_id: ID de la parcelle
            
        Returns:
            Parcelle ou None si non trouvée
        """
        if not self.parcels_data or 'parcelles' not in self.parcels_data:
            return None
            
        for p in self.parcels_data['parcelles']:
            if p.get('id') == parcel_id:
                return {
                    'id': p.get('id', 0),
                    'name': p.get('nom', 'Parcelle sans nom'),
                    'region': p.get('region', ''),
                    'area_hectares': p.get('surface_ha', 0),
                    'description': p.get('description', ''),
                    'geometry': p.get('geometry', None)
                }
                
        return None
    
    def get_random_demo_parcel(self):
        """
        Récupère une parcelle de démonstration au hasard.
        
        Returns:
            Parcelle aléatoire ou None si aucune disponible
        """
        if not self.parcels_data or 'parcelles' not in self.parcels_data or not self.parcels_data['parcelles']:
            return None
            
        parcel = random.choice(self.parcels_data['parcelles'])
        return {
            'id': parcel.get('id', 0),
            'name': parcel.get('nom', 'Parcelle sans nom'),
            'region': parcel.get('region', ''),
            'area_hectares': parcel.get('surface_ha', 0),
            'description': parcel.get('description', ''),
            'geometry': parcel.get('geometry', None)
        }
    
    def get_zones_geojson(self):
        """
        Récupère les zones de production d'anacarde au format GeoJSON.
        
        Returns:
            GeoJSON des zones ou None si non disponible
        """
        if os.path.exists(self.zones_file):
            with open(self.zones_file, 'r') as f:
                return json.load(f)
        return None
    
    def generate_parcel_in_zone(self, zone_id=None, size_ha=None):
        """
        Génère une nouvelle parcelle aléatoire dans une zone de production.
        
        Args:
            zone_id: ID de la zone (optionnel, aléatoire si non spécifié)
            size_ha: Taille en hectares (optionnel, entre 2 et 10 si non spécifié)
            
        Returns:
            Nouvelle parcelle ou None si erreur
        """
        try:
            if self.zones_data is None or len(self.zones_data) == 0:
                print("ERREUR: Données de zones non disponibles")
                return None
                
            # Sélectionner une zone
            if zone_id is not None:
                zone = self.zones_data[self.zones_data['id'] == zone_id]
                if len(zone) == 0:
                    zone = self.zones_data.iloc[random.randint(0, len(self.zones_data) - 1)]
            else:
                zone = self.zones_data.iloc[random.randint(0, len(self.zones_data) - 1)]
                
            # Définir la taille
            if size_ha is None:
                size_ha = random.uniform(2.0, 10.0)
                size_ha = round(size_ha, 1)
                
            # Obtenir la géométrie de la zone
            zone_geometry = shape(json.loads(zone.geometry.to_json()))
            
            # Obtenir un point aléatoire dans la zone
            minx, miny, maxx, maxy = zone_geometry.bounds
            
            # Générer des coordonnées aléatoires dans la zone
            center_x = minx + (maxx - minx) * random.random()
            center_y = miny + (maxy - miny) * random.random()
            
            # Créer un petit carré autour du point (approximation simpliste d'une parcelle)
            # Une parcelle de 1 ha correspond approximativement à un carré de 100m de côté
            # soit environ 0.001 degré de latitude/longitude
            side_length = 0.001 * (size_ha ** 0.5)  # Approximation
            
            parcel_geometry = {
                "type": "Polygon",
                "coordinates": [[[
                    center_x - side_length/2, center_y - side_length/2
                ], [
                    center_x + side_length/2, center_y - side_length/2
                ], [
                    center_x + side_length/2, center_y + side_length/2
                ], [
                    center_x - side_length/2, center_y + side_length/2
                ], [
                    center_x - side_length/2, center_y - side_length/2
                ]]]
            }
            
            # Générer un ID unique
            new_id = 2000 + random.randint(1, 999)
            
            # Créer la nouvelle parcelle
            new_parcel = {
                'id': new_id,
                'name': f"Nouvelle plantation {zone['name'].values[0]}",
                'region': zone['region'].values[0],
                'area_hectares': size_ha,
                'description': f"Parcelle générée automatiquement dans la zone {zone['name'].values[0]}",
                'geometry': parcel_geometry,
                'created_at': datetime.now().isoformat()
            }
            
            return new_parcel
            
        except Exception as e:
            print(f"ERREUR lors de la génération de parcelle: {str(e)}")
            return None
            
    def save_parcel_to_db(self, parcel, db_connection=None):
        """
        Sauvegarde une parcelle de démonstration dans la base de données.
        Cette fonction est un exemple d'intégration avec la base de données
        existante et devra être adaptée au modèle de données réel.
        
        Args:
            parcel: Parcelle à sauvegarder
            db_connection: Connexion à la base de données (optionnel)
            
        Returns:
            ID de la parcelle ou None si erreur
        """
        try:
            if db_connection is None:
                print("AVERTISSEMENT: Pas de connexion à la base de données")
                return None
                
            # Cette partie doit être adaptée au schéma réel de la base de données
            # C'est juste un exemple
            sql = """
            INSERT INTO parcels (user_id, name, geometry, area_hectares, created_at, updated_at)
            VALUES (%s, %s, ST_GeomFromGeoJSON(%s), %s, %s, %s)
            RETURNING id;
            """
            
            # Paramètres pour l'insertion
            params = (
                1,  # user_id par défaut
                parcel['name'],
                json.dumps(parcel['geometry']),
                parcel['area_hectares'],
                datetime.now(),
                datetime.now()
            )
            
            # Exécuter la requête
            cursor = db_connection.cursor()
            cursor.execute(sql, params)
            result = cursor.fetchone()
            db_connection.commit()
            
            if result and len(result) > 0:
                return result[0]  # ID de la parcelle
            return None
            
        except Exception as e:
            print(f"ERREUR lors de la sauvegarde de la parcelle: {str(e)}")
            if db_connection:
                db_connection.rollback()
            return None
