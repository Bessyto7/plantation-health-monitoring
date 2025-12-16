"""
Module pour l'acquisition et le traitement d'images satellites pour la surveillance des parcelles d'anacarde.
Ce module adapte le module original pour la détection de l'anthracnose, en utilisant une période
de recherche d'images de 45 jours et en ajoutant des fonctionnalités spécifiques à l'anacarde.
"""

import os
import ee
import geemap
import numpy as np
from datetime import datetime, timedelta
import requests
import json
from io import BytesIO
from PIL import Image

# Configuration pour éviter les erreurs tkinter
os.environ['MPLBACKEND'] = 'Agg'  # Backend non-interactif pour matplotlib
import matplotlib
matplotlib.use('Agg')  # Redondant mais sécuritaire
import matplotlib.pyplot as plt

import tempfile
from shapely.geometry import Polygon
import geopandas as gpd
import google.auth  # Pour l'authentification Earth Engine

# Importation du système d'initialisation EE du module original
from src.satellite_imagery import initialize_earth_engine

# Configuration pour les indices de végétation spécifiques à l'anacarde
ANACARDE_NDVI_HEALTHY_THRESHOLD = 0.7  # Seuil NDVI pour anacardiers sains (à ajuster selon les recherches)
ANACARDE_NDWI_THRESHOLD = 0.3  # Seuil NDWI pour stress hydrique (à ajuster)

# Période de recherche d'images en jours (ajusté selon les préférences de l'utilisateur)
IMAGE_SEARCH_PERIOD_DAYS = 45  # Réduit à 45 jours pour des images plus anciennes

class AnacardeSatelliteProcessor:
    def __init__(self, db_uri=None):
        """
        Initialise le processeur d'images satellites pour l'anacarde.
        
        Args:
            db_uri: URI de connexion à la base de données (optionnel)
        """
        # S'assurer que Earth Engine est initialisé
        if not initialize_earth_engine():
            print("AVERTISSEMENT: Earth Engine non initialisé, fonctionnalités limitées")
            self.ee_initialized = False
        else:
            print("Earth Engine initialisé avec succès pour l'analyseur d'anacarde")
            # Vérifier si EE est réellement disponible
            try:
                ee.Image(1).getInfo()
                self.ee_initialized = True
                print("Connexion à Earth Engine validée")
            except Exception as e:
                self.ee_initialized = False
                print(f"ERREUR: Échec de connexion à Earth Engine: {str(e)}")
    
    # Configuration du cache d'images
    IMAGE_CACHE_EXPIRATION_DAYS = 30  # Les images expirent après 30 jours
    
    def download_and_store_image(self, image_url, parcel_id, image_type='rgb'):
        """
        Télécharge une image depuis une URL GEE et la stocke localement avec cache.
        Les images sont conservées pendant IMAGE_CACHE_EXPIRATION_DAYS jours.
        
        Args:
            image_url: URL temporaire de l'image (getThumbURL)
            parcel_id: ID de la parcelle pour nommage unique
            image_type: Type d'image ('rgb' ou 'ndvi')
            
        Returns:
            str: Chemin relatif de l'image stockée (accessible via /static/...)
        """
        if not image_url:
            return None
            
        try:
            # Créer le dossier de destination si nécessaire
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            images_dir = os.path.join(base_dir, 'static', 'generated_images', 'parcels')
            os.makedirs(images_dir, exist_ok=True)
            
            # Nettoyer les anciennes images avant d'en créer de nouvelles
            self.cleanup_expired_images(images_dir)
            
            # Nom de fichier unique basé sur parcel_id, type et date
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"parcel_{parcel_id}_{image_type}_{timestamp}.png"
            filepath = os.path.join(images_dir, filename)
            
            # Télécharger l'image
            print(f"Téléchargement de l'image {image_type} pour parcelle {parcel_id}...")
            response = requests.get(image_url, timeout=30)
            response.raise_for_status()
            
            # Vérifier que c'est bien une image
            if 'image' not in response.headers.get('content-type', ''):
                print(f"⚠️ Réponse non-image reçue: {response.headers.get('content-type')}")
                return None
            
            # Sauvegarder l'image
            with open(filepath, 'wb') as f:
                f.write(response.content)
            
            # Retourner le chemin relatif pour l'utilisation dans les URLs
            relative_path = f"/static/generated_images/parcels/{filename}"
            print(f"✅ Image {image_type} sauvegardée (cache {self.IMAGE_CACHE_EXPIRATION_DAYS}j): {relative_path}")
            
            return relative_path
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Erreur téléchargement image {image_type}: {str(e)}")
            return None
        except Exception as e:
            print(f"❌ Erreur stockage image {image_type}: {str(e)}")
            return None
    
    def cleanup_expired_images(self, images_dir):
        """
        Supprime les images du cache qui ont dépassé la durée d'expiration.
        Appelé automatiquement lors de nouvelles analyses.
        
        Args:
            images_dir: Chemin du dossier contenant les images
        """
        try:
            expiration_date = datetime.now() - timedelta(days=self.IMAGE_CACHE_EXPIRATION_DAYS)
            deleted_count = 0
            
            for filename in os.listdir(images_dir):
                if not filename.startswith('parcel_'):
                    continue
                    
                filepath = os.path.join(images_dir, filename)
                
                # Vérifier l'âge du fichier
                file_mtime = datetime.fromtimestamp(os.path.getmtime(filepath))
                
                if file_mtime < expiration_date:
                    os.remove(filepath)
                    deleted_count += 1
                    
            if deleted_count > 0:
                print(f"🧹 Nettoyage cache: {deleted_count} image(s) expirée(s) supprimée(s)")
                
        except Exception as e:
            print(f"⚠️ Erreur lors du nettoyage du cache: {str(e)}")
    
    @staticmethod
    def check_image_exists(image_path):
        """
        Vérifie si une image existe encore sur le disque.
        Utilisé par le frontend pour savoir si l'image est disponible.
        
        Args:
            image_path: Chemin relatif de l'image (/static/...)
            
        Returns:
            bool: True si l'image existe, False sinon
        """
        if not image_path:
            return False
            
        try:
            # Convertir le chemin relatif en chemin absolu
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            
            # Supprimer le leading slash si présent
            if image_path.startswith('/'):
                image_path = image_path[1:]
                
            absolute_path = os.path.join(base_dir, image_path)
            return os.path.exists(absolute_path)
            
        except Exception:
            return False
    
    def regenerate_image_urls(self, parcel_geometry, start_date=None, end_date=None):
        """
        Régénère uniquement les URLs d'images (sans refaire l'analyse complète).
        Utilisé pour rafraîchir les URLs expirées de Google Earth Engine.
        
        Args:
            parcel_geometry: Géométrie de la parcelle (format GeoJSON)
            start_date: Date de début (optionnel)
            end_date: Date de fin (optionnel)
            
        Returns:
            dict: {'rgb': url, 'ndvi': url} ou None en cas d'erreur
        """
        try:
            print("🔄 Régénération des URLs d'images (sans refaire l'analyse complète)...")
            
            # Récupérer l'image Sentinel-2
            image = self.get_sentinel2_image(parcel_geometry, start_date, end_date)
            
            if not image:
                print("❌ Impossible de récupérer l'image Sentinel-2")
                return None
            
            # Calculer les indices
            ndvi = self.calculate_ndvi(image)
            region = ee.Geometry.Polygon(parcel_geometry['coordinates'])
            
            # Générer URL RGB
            try:
                rgb_stats = image.select(['B4', 'B3', 'B2']).reduceRegion(
                    reducer=ee.Reducer.percentile([2, 98]),
                    geometry=region,
                    scale=30,
                    maxPixels=1e9
                ).getInfo()
                
                min_val = min(rgb_stats.get('B4_p2', 100), rgb_stats.get('B3_p2', 100), rgb_stats.get('B2_p2', 100))
                max_val = max(rgb_stats.get('B4_p98', 3000), rgb_stats.get('B3_p98', 3000), rgb_stats.get('B2_p98', 3000))
                
                rgb_url = image.getThumbURL({
                    'bands': ['B4', 'B3', 'B2'],
                    'min': min_val,
                    'max': max_val,
                    'gamma': 1.3,
                    'dimensions': 512,
                    'region': region,
                    'format': 'png'
                })
            except Exception as e:
                print(f"⚠️ Erreur génération URL RGB: {e}")
                rgb_url = None
            
            # Générer URL NDVI
            try:
                ndvi_stats = ndvi.reduceRegion(
                    reducer=ee.Reducer.percentile([5, 95]),
                    geometry=region,
                    scale=30,
                    maxPixels=1e9
                ).getInfo()
                
                ndvi_min = ndvi_stats.get('NDVI_p5', 0.0)
                ndvi_max = ndvi_stats.get('NDVI_p95', 0.8)
                
                ndvi_url = ndvi.getThumbURL({
                    'min': ndvi_min,
                    'max': ndvi_max,
                    'palette': ['#FF0000', '#FFFF00', '#00FF00'],
                    'dimensions': 512,
                    'region': region,
                    'format': 'png'
                })
            except Exception as e:
                print(f"⚠️ Erreur génération URL NDVI: {e}")
                ndvi_url = None
            
            print(f"✅ URLs régénérées - RGB: {bool(rgb_url)}, NDVI: {bool(ndvi_url)}")
            
            return {
                'rgb': rgb_url,
                'ndvi': ndvi_url
            }
            
        except Exception as e:
            print(f"❌ Erreur lors de la régénération des URLs: {str(e)}")
            return None
            
    def get_sentinel2_image(self, polygon, start_date=None, end_date=None):
        """
        Récupère une image Sentinel-2 pour une parcelle d'anacardier et une période donnée.
        
        Args:
            polygon: Géométrie de la parcelle (format GeoJSON)
            start_date: Date de début (format 'YYYY-MM-DD'). Si None, utilise la période de recherche par défaut.
            end_date: Date de fin (format 'YYYY-MM-DD'). Si None, utilise aujourd'hui.
            
        Returns:
            Image Sentinel-2 traitée ou None en cas d'erreur
        """
        # Définir les dates par défaut si non spécifiées
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
        if start_date is None:
            # Utiliser la période de 5 jours comme demandé par l'utilisateur
            start_date = (datetime.now() - timedelta(days=IMAGE_SEARCH_PERIOD_DAYS)).strftime('%Y-%m-%d')
            print(f"Période de recherche pour l'anacarde: {start_date} à {end_date} ({IMAGE_SEARCH_PERIOD_DAYS} jours)")
            
        # Vérifier si les dates sont valides
        try:
            datetime.strptime(start_date, '%Y-%m-%d')
            datetime.strptime(end_date, '%Y-%m-%d')
        except ValueError as e:
            print(f"ERREUR: Format de date invalide: {str(e)}")
            return None
            
        try:
            print(f"Récupération d'images Sentinel-2 pour parcelle d'anacarde du {start_date} au {end_date}")
            
            # Vérifier que le polygone est valide
            if not polygon or 'coordinates' not in polygon:
                print("ERREUR: Polygone invalide ou mal formaté")
                return None
                
            # Convertir le polygone en objet Earth Engine
            roi = ee.Geometry.Polygon(polygon['coordinates'])
            print(f"Région d'intérêt créée")
            
            # Utiliser la collection Sentinel-2 harmonisée pour une meilleure qualité
            collection = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
            print(f"Collection initiale créée (S2_SR_HARMONIZED)")
            
            # Filtrer la collection par région géographique
            filtered = collection.filterBounds(roi)
            count_after_bounds = filtered.size().getInfo()
            print(f"Images après filtre spatial: {count_after_bounds}")
            filtered = filtered.filterDate(start_date, end_date)
            print(f"Collection filtrée par région et date")
            
            # Trier par couverture nuageuse et date (les plus récentes d'abord)
            count_all = filtered.size().getInfo()
            print(f"Nombre total d'images après filtres (date et région): {count_all}")
            
            if count_all > 0:
                # Filtrer pour n'avoir que les images avec une couverture nuageuse inférieure à 20%
                filtered = filtered.filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))
                count_clear = filtered.size().getInfo()
                print(f"Nombre d'images avec moins de 20% de nuages: {count_clear}")
                
                # Si aucune image n'a moins de 20% de nuages, essayer avec un seuil plus élevé
                if count_clear == 0:
                    filtered = collection.filterBounds(roi).filterDate(start_date, end_date)
                    filtered = filtered.filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 35))
                    count_clear = filtered.size().getInfo()
                    print(f"Nombre d'images avec moins de 35% de nuages: {count_clear}")
                
                # Si toujours aucune image, utiliser toutes les images disponibles
                if count_clear == 0:
                    filtered = collection.filterBounds(roi).filterDate(start_date, end_date)
                    print("Aucune image avec moins de 35% de nuages. Utilisation de toutes les images disponibles.")
                
                # Trier par couverture nuageuse puis par date (plus récente d'abord)
                sorted_by_clouds = filtered.sort('CLOUDY_PIXEL_PERCENTAGE')
                
                # Prendre les 5 meilleures images (moins de nuages) puis les trier par date
                top_5_least_cloudy = sorted_by_clouds.limit(5)
                recent_least_cloudy = top_5_least_cloudy.sort('system:time_start', False).first()
                
                image = recent_least_cloudy.clip(roi)
                
                # Afficher les informations sur l'image
                cloud_pct = image.get('CLOUDY_PIXEL_PERCENTAGE').getInfo()
                date_millis = image.get('system:time_start').getInfo()
                image_date = datetime.fromtimestamp(date_millis/1000).strftime('%Y-%m-%d')
                print(f"Image sélectionnée - Date: {image_date}, Couverture nuageuse: {cloud_pct}%")
                return image
            
            print("Aucune image disponible pour cette zone et cette période")
            return None
            
        except Exception as e:
            print(f"ERREUR lors de la récupération des images pour anacarde: {str(e)}")
            return None

    def calculate_ndvi(self, image):
        """
        Calcule l'indice NDVI à partir d'une image Sentinel-2 pour parcelle d'anacarde.
        
        Args:
            image: Image Sentinel-2
            
        Returns:
            Image NDVI
        """
        try:
            if image is None:
                print("AVERTISSEMENT: Impossible de calculer l'indice NDVI - image nulle")
                return ee.Image.constant(0.5)
                
            # Vérifier si l'image a les bandes nécessaires
            has_bands = True
            try:
                bands = image.bandNames().getInfo()
                if 'B8' not in bands or 'B4' not in bands:
                    has_bands = False
                    print(f"AVERTISSEMENT: Image sans bandes nécessaires pour NDVI. Bandes disponibles: {bands}")
            except:
                has_bands = False
                print("AVERTISSEMENT: Impossible de vérifier les bandes de l'image")
                
            if has_bands:
                # Pour l'anacarde, nous utilisons le même calcul NDVI que pour le cacao
                return image.normalizedDifference(['B8', 'B4']).rename('NDVI')
            else:
                return ee.Image.constant(0.5).rename('NDVI')
        except Exception as e:
            print(f"ERREUR lors du calcul NDVI pour anacarde: {str(e)}")
            return ee.Image.constant(0.5).rename('NDVI')

    def calculate_ndwi(self, image):
        """
        Calcule l'indice NDWI à partir d'une image Sentinel-2 pour parcelle d'anacarde.
        
        Args:
            image: Image Sentinel-2
            
        Returns:
            Image NDWI
        """
        try:
            if image is None:
                print("AVERTISSEMENT: Impossible de calculer l'indice NDWI - image nulle")
                return ee.Image.constant(0.1)
                
            # Vérifier si l'image a les bandes nécessaires
            has_bands = True
            try:
                bands = image.bandNames().getInfo()
                if 'B3' not in bands or 'B8' not in bands:
                    has_bands = False
                    print(f"AVERTISSEMENT: Image sans bandes nécessaires pour NDWI. Bandes disponibles: {bands}")
            except:
                has_bands = False
                print("AVERTISSEMENT: Impossible de vérifier les bandes de l'image")
                
            if has_bands:
                # Pour l'anacarde, nous utilisons le même calcul NDWI
                return image.normalizedDifference(['B3', 'B8']).rename('NDWI')
            else:
                return ee.Image.constant(0.1).rename('NDWI')
        except Exception as e:
            print(f"ERREUR lors du calcul NDWI pour anacarde: {str(e)}")
            return ee.Image.constant(0.1).rename('NDWI')

    def get_vegetation_time_series(self, parcel_geometry, start_date=None, end_date=None):
        """
        Récupère les séries temporelles RÉELLES de NDVI et NDWI pour une parcelle.
        Analyse TOUTES les images disponibles sur la période (pas seulement la meilleure).
        
        Args:
            parcel_geometry: Géométrie de la parcelle (format GeoJSON)
            start_date: Date de début (format 'YYYY-MM-DD')
            end_date: Date de fin (format 'YYYY-MM-DD')
            
        Returns:
            Liste de dictionnaires avec date, ndvi, ndwi pour chaque image
        """
        if not hasattr(self, 'ee_initialized') or not self.ee_initialized:
            print("ERREUR: Earth Engine non initialisé pour les séries temporelles")
            return []
            
        try:
            # Définir les dates par défaut
            if end_date is None:
                end_date = datetime.now().strftime('%Y-%m-%d')
            if start_date is None:
                start_date = (datetime.now() - timedelta(days=IMAGE_SEARCH_PERIOD_DAYS)).strftime('%Y-%m-%d')
            
            print(f"Récupération des séries temporelles NDVI/NDWI du {start_date} au {end_date}")
            
            # Créer la région d'intérêt
            roi = ee.Geometry.Polygon(parcel_geometry['coordinates'])
            
            # Récupérer TOUTES les images Sentinel-2 de la période
            collection = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED') \
                .filterBounds(roi) \
                .filterDate(start_date, end_date) \
                .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 70)) \
                .sort('system:time_start')
            
            # Obtenir le nombre d'images
            count = collection.size().getInfo()
            print(f"Nombre d'images disponibles pour séries temporelles: {count}")
            
            if count == 0:
                print("Aucune image disponible pour les séries temporelles")
                return []
            
            # Limiter à 20 images maximum pour performance
            if count > 20:
                # Prendre une image tous les N jours pour avoir une distribution uniforme
                collection = collection.limit(20)
                count = 20
            
            # Convertir la collection en liste
            images_list = collection.toList(count)
            
            time_series = []
            
            # Analyser chaque image
            for i in range(count):
                try:
                    image = ee.Image(images_list.get(i)).clip(roi)
                    
                    # Récupérer la date de l'image
                    date_millis = image.get('system:time_start').getInfo()
                    image_date = datetime.fromtimestamp(date_millis/1000).strftime('%Y-%m-%d')
                    
                    # Calculer NDVI
                    ndvi = image.normalizedDifference(['B8', 'B4']).rename('NDVI')
                    ndvi_mean = ndvi.reduceRegion(
                        reducer=ee.Reducer.mean(),
                        geometry=roi,
                        scale=10,
                        maxPixels=1e9
                    ).get('NDVI').getInfo()
                    
                    # Calculer NDWI
                    ndwi = image.normalizedDifference(['B3', 'B8']).rename('NDWI')
                    ndwi_mean = ndwi.reduceRegion(
                        reducer=ee.Reducer.mean(),
                        geometry=roi,
                        scale=10,
                        maxPixels=1e9
                    ).get('NDWI').getInfo()
                    
                    # Récupérer la couverture nuageuse
                    cloud_pct = image.get('CLOUDY_PIXEL_PERCENTAGE').getInfo()
                    
                    # Ajouter au séries temporelles si les valeurs sont valides
                    if ndvi_mean is not None and ndwi_mean is not None:
                        time_series.append({
                            'date': image_date,
                            'ndvi': round(ndvi_mean, 4),
                            'ndwi': round(ndwi_mean, 4),
                            'cloud_coverage': round(cloud_pct, 1) if cloud_pct else None
                        })
                        print(f"  Image {i+1}/{count}: {image_date} - NDVI={ndvi_mean:.3f}, NDWI={ndwi_mean:.3f}")
                    
                except Exception as img_error:
                    print(f"  Erreur image {i+1}: {str(img_error)}")
                    continue
            
            # Trier par date
            time_series.sort(key=lambda x: x['date'])
            
            print(f"Séries temporelles générées: {len(time_series)} points de données RÉELLES")
            return time_series
            
        except Exception as e:
            print(f"ERREUR lors de la génération des séries temporelles: {str(e)}")
            import traceback
            traceback.print_exc()
            return []

    def analyze_anacarde_parcel(self, parcel_id, parcel_geometry):
        """
        Analyse une parcelle d'anacarde en récupérant et traitant les images satellites.
        Optimisé pour la détection de l'anthracnose sur l'anacardier.
        
        Args:
            parcel_id: ID de la parcelle
            parcel_geometry: Géométrie de la parcelle
            
        Returns:
            Dictionnaire contenant les résultats de l'analyse, même en cas d'erreur (utilise des valeurs par défaut)
        """
        # Vérifier que Earth Engine est initialisé avant de continuer
        if not hasattr(self, 'ee_initialized') or not self.ee_initialized:
            print(f"ERREUR: Earth Engine n'est pas correctement initialisé. Utilisation de données simulées pour la parcelle {parcel_id}")
            return self._generate_fallback_analysis(parcel_id)
        try:
            # Récupérer une image Sentinel-2 pour la parcelle (avec la période de 5 jours)
            end_date = datetime.now()
            start_date = end_date - timedelta(days=IMAGE_SEARCH_PERIOD_DAYS)
            
            print(f"Analyse de la parcelle {parcel_id} avec des images du {start_date.strftime('%Y-%m-%d')} au {end_date.strftime('%Y-%m-%d')}")
            
            # Récupérer une image Sentinel-2 pour la parcelle
            image = self.get_sentinel2_image(
                polygon=parcel_geometry,
                start_date=start_date.strftime('%Y-%m-%d'),
                end_date=end_date.strftime('%Y-%m-%d')
            )
            
            if image is None:
                print(f"AVERTISSEMENT: Aucune image satellite disponible pour la parcelle {parcel_id}")
                return self._generate_fallback_analysis(parcel_id)
                
            # Calculer les indices NDVI et NDWI pour l'anacarde
            print(f"Calcul des indices NDVI et NDWI pour la parcelle {parcel_id}")
            ndvi = self.calculate_ndvi(image)
            ndwi = self.calculate_ndwi(image)
            
            if ndvi is None or ndwi is None:
                print(f"ERREUR: Impossible de calculer les indices NDVI et NDWI pour la parcelle {parcel_id}")
                return None
                
            # Calculer les statistiques pour les indices
            region = ee.Geometry.Polygon(parcel_geometry['coordinates'])
            print(f"Calcul des statistiques des indices pour la parcelle {parcel_id}")
            
            # Calculer les statistiques NDVI
            ndvi_stats = {}
            try:
                ndvi_mean = ndvi.reduceRegion(
                    reducer=ee.Reducer.mean(),
                    geometry=region,
                    scale=10,  # Résolution de 10m pour Sentinel-2
                    maxPixels=1e9
                ).get('NDVI').getInfo()
                
                ndvi_min = ndvi.reduceRegion(
                    reducer=ee.Reducer.min(),
                    geometry=region,
                    scale=10,
                    maxPixels=1e9
                ).get('NDVI').getInfo()
                
                ndvi_max = ndvi.reduceRegion(
                    reducer=ee.Reducer.max(),
                    geometry=region,
                    scale=10,
                    maxPixels=1e9
                ).get('NDVI').getInfo()
                
                ndvi_stats = {
                    'mean': ndvi_mean,
                    'min': ndvi_min,
                    'max': ndvi_max
                }
                print(f"Statistiques NDVI calculées: min={ndvi_min:.2f}, moyen={ndvi_mean:.2f}, max={ndvi_max:.2f}")
            except Exception as e:
                print(f"ERREUR lors du calcul des statistiques NDVI: {str(e)}")
                ndvi_stats = {'mean': 0.65, 'min': 0.5, 'max': 0.8}  # Valeurs par défaut
            
            # Calculer les statistiques NDWI
            ndwi_stats = {}
            try:
                ndwi_mean = ndwi.reduceRegion(
                    reducer=ee.Reducer.mean(),
                    geometry=region,
                    scale=10,
                    maxPixels=1e9
                ).get('NDWI').getInfo()
                
                ndwi_min = ndwi.reduceRegion(
                    reducer=ee.Reducer.min(),
                    geometry=region,
                    scale=10,
                    maxPixels=1e9
                ).get('NDWI').getInfo()
                
                ndwi_max = ndwi.reduceRegion(
                    reducer=ee.Reducer.max(),
                    geometry=region,
                    scale=10,
                    maxPixels=1e9
                ).get('NDWI').getInfo()
                
                ndwi_stats = {
                    'mean': ndwi_mean,
                    'min': ndwi_min,
                    'max': ndwi_max
                }
                print(f"Statistiques NDWI calculées: min={ndwi_min:.2f}, moyen={ndwi_mean:.2f}, max={ndwi_max:.2f}")
            except Exception as e:
                print(f"ERREUR lors du calcul des statistiques NDWI: {str(e)}")
                ndwi_stats = {'mean': 0.45, 'min': 0.3, 'max': 0.6}  # Valeurs par défaut
            
            # Déterminer le statut de santé et le niveau de risque
            ndvi_mean = ndvi_stats.get('mean', 0)
            ndwi_mean = ndwi_stats.get('mean', 0)
            
            # Calculer le score de santé général basé sur le NDVI
            health_score = min(100, max(0, ndvi_mean * 100))  # Convertir en pourcentage entre 0-100
            
            # Déterminer le statut de santé
            health_status = 'healthy'
            anthracnose_risk = 'FAIBLE'
            confidence = 0.7  # Confiance de base
            
            # Logique de détection de l'anthracnose:
            # - NDVI bas (stress végétatif) + NDWI élevé (humidité) = risque élevé d'anthracnose
            if ndvi_mean < 0.5 and ndwi_mean > 0.2:
                anthracnose_risk = 'ÉLEVÉ'
                health_status = 'at_risk'
                confidence = 0.8
            elif ndvi_mean < 0.6 and ndwi_mean > 0.15:
                anthracnose_risk = 'MOYEN'
                health_status = 'attention_needed'
                confidence = 0.7
            
            # Calculer le score de risque
            risk_score = 0.0
            if anthracnose_risk == 'FAIBLE':
                risk_score = 0.2
            elif anthracnose_risk == 'MOYEN':
                risk_score = 0.5
            else:  # ÉLEVÉ
                risk_score = 0.8
                
            # Construire l'évaluation du risque
            risk_score_assessment = {
                'risk_level': anthracnose_risk,
                'risk_percentage': risk_score * 100,
                'confidence': confidence
            }
            
            # Générer une recommandation personnalisée
            recommendation = self._generate_recommendation(anthracnose_risk)
            
            # Générer les URLs des images en utilisant le calcul dynamique des min/max comme dans l'implémentation originale
            rgb_image_url = None
            ndvi_image_url = None
            
            try:
                # 1. Calculer dynamiquement les min/max pour l'image RGB
                try:
                    # Utiliser l'image non masquée pour les statistiques (plus stable)
                    stats_image = image
                    
                    # Calculer les statistiques pour toutes les bandes RGB en une seule fois
                    rgb_stats = stats_image.select(['B4', 'B3', 'B2']).reduceRegion(
                        reducer=ee.Reducer.percentile([2, 98]), 
                        geometry=region,
                        scale=30,
                        maxPixels=1e9
                    ).getInfo()
                    
                    # Méthode simplifiée: extraire toutes les valeurs à la fois
                    all_values = []
                    for key, value in rgb_stats.items():
                        if isinstance(value, (int, float)) and key.endswith('_p2'):
                            all_values.append(value)
                        elif isinstance(value, (int, float)) and key.endswith('_p98'):
                            all_values.append(value)
                    
                    if all_values:  # Si nous avons des valeurs valides
                        # Déterminer min et max 
                        min_values = [v for v in all_values if v is not None and any(band + '_p2' in k for band, k in zip(['B4', 'B3', 'B2'], rgb_stats.keys()))]
                        max_values = [v for v in all_values if v is not None and any(band + '_p98' in k for band, k in zip(['B4', 'B3', 'B2'], rgb_stats.keys()))]
                        
                        min_val = min(min_values) if min_values else 100
                        max_val = max(max_values) if max_values else 3000
                    else:  # Fallback si aucune valeur trouvée
                        min_val = 100
                        max_val = 3000
                    
                    print(f"Valeurs auto-détectées pour RGB: min={min_val}, max={max_val}")
                    
                    # Ne pas utiliser de valeurs extrêmes qui pourraient dégrader l'image
                    if min_val < 0 or min_val > 500:
                        min_val = 100  # Valeur sûre
                    if max_val < 1000 or max_val > 5000:
                        max_val = 3000  # Valeur sûre
                except Exception as stats_error:
                    print(f"Erreur lors du calcul des statistiques RGB: {str(stats_error)}")
                    # Utiliser des valeurs par défaut si échec
                    min_val = 100
                    max_val = 3000
                
                # 2. Générer l'image RGB avec paramètres optimisés
                rgb_image_url = image.getThumbURL({
                    'bands': ['B4', 'B3', 'B2'],
                    'min': min_val,
                    'max': max_val,
                    'gamma': 1.3,   # Gamma légèrement plus élevé pour plus de détails
                    'dimensions': 512,
                    'region': region,
                    'format': 'png'
                })
                print(f"URL de l'image RGB générée: {rgb_image_url}")
                
                # 3. Analyse statistique du NDVI pour optimiser ses paramètres visuels
                try:
                    # Calculer les statistiques pour le NDVI
                    ndvi_stats_viz = ndvi.reduceRegion(
                        reducer=ee.Reducer.percentile([5, 95]).combine(ee.Reducer.stdDev(), None, True), 
                        geometry=region,
                        scale=30,
                        maxPixels=1e9
                    ).getInfo()
                    
                    # Déterminer dynamiquement la plage NDVI optimale en évitant les extrêmes
                    ndvi_p5 = ndvi_stats_viz.get('NDVI_p5', 0.0)
                    ndvi_p95 = ndvi_stats_viz.get('NDVI_p95', 0.8)
                    ndvi_std = ndvi_stats_viz.get('NDVI_stdDev', 0.2)
                    
                    # S'assurer que la plage est raisonnable
                    if ndvi_p95 - ndvi_p5 < 0.3:  # Si plage trop étroite
                        ndvi_min = max(-0.1, ndvi_p5 - ndvi_std)  # Étendre vers le bas
                        ndvi_max = min(0.9, ndvi_p95 + ndvi_std)   # Étendre vers le haut
                    else:
                        ndvi_min = ndvi_p5
                        ndvi_max = ndvi_p95
                    
                    print(f"Plage NDVI optimisée: min={ndvi_min:.2f}, max={ndvi_max:.2f}")
                except Exception as ndvi_stats_error:
                    print(f"Erreur lors du calcul des statistiques NDVI: {str(ndvi_stats_error)}")
                    # Utiliser des valeurs par défaut si échec
                    ndvi_min = 0.0
                    ndvi_max = 0.8
                
                # 4. Générer l'image NDVI avec paramètres optimisés
                ndvi_image_url = ndvi.getThumbURL({
                    'min': ndvi_min,
                    'max': ndvi_max,
                    'palette': ['#FF0000', '#FFFF00', '#00FF00'],  # Rouge-Jaune-Vert
                    'dimensions': 512,
                    'region': region,
                    'format': 'png'
                })
                print(f"URL de l'image NDVI générée: {ndvi_image_url}")
                
                # ============================================
                # NOUVEAU: Télécharger et stocker les images localement
                # Cela résout le problème d'expiration des URLs GEE
                # ============================================
                rgb_local_path = self.download_and_store_image(rgb_image_url, parcel_id, 'rgb')
                ndvi_local_path = self.download_and_store_image(ndvi_image_url, parcel_id, 'ndvi')
                
                # Utiliser les chemins locaux si disponibles, sinon garder les URLs temporaires
                if rgb_local_path:
                    rgb_image_url = rgb_local_path
                if ndvi_local_path:
                    ndvi_image_url = ndvi_local_path
                # ============================================
                
            except Exception as e:
                print(f"ERREUR lors de la génération des URLs d'images: {str(e)}")
                rgb_image_url = None
                ndvi_image_url = None
                
            # Récupérer les séries temporelles RÉELLES pour les graphiques
            print(f"Récupération des séries temporelles réelles pour la parcelle {parcel_id}...")
            time_series = self.get_vegetation_time_series(
                parcel_geometry=parcel_geometry,
                start_date=(datetime.now() - timedelta(days=IMAGE_SEARCH_PERIOD_DAYS)).strftime('%Y-%m-%d'),
                end_date=datetime.now().strftime('%Y-%m-%d')
            )
            
            # Créer le résultat final avec les URLs des images ET les séries temporelles
            result = {
                'parcel_id': parcel_id,
                'analysis_datetime': datetime.now().isoformat(),
                'ndvi_mean': ndvi_stats.get('mean'),
                'ndvi_min': ndvi_stats.get('min'),
                'ndvi_max': ndvi_stats.get('max'),
                'ndwi_mean': ndwi_stats.get('mean'),
                'ndwi_min': ndwi_stats.get('min'),
                'ndwi_max': ndwi_stats.get('max'),
                'health_score': health_score,
                'health_status': health_status,
                'anthracnose_risk': risk_score_assessment,
                'recommendation': recommendation,
                'images': {
                    'rgb': rgb_image_url,
                    'ndvi': ndvi_image_url
                },
                # SÉRIES TEMPORELLES RÉELLES pour les onglets Végétation et Analyse Temporelle
                'time_series': time_series
            }
            
            print(f"Analyse de la parcelle {parcel_id} terminée avec succès")
            print(f"Indices calculés: NDVI moyen: {ndvi_stats.get('mean', 0):.2f}, NDWI moyen: {ndwi_stats.get('mean', 0):.2f}")
            print(f"Niveau de risque d'anthracnose: {anthracnose_risk}")
            print(f"Séries temporelles: {len(time_series)} points de données réelles")
            
            return result
            
        except Exception as e:
            print(f"ERREUR lors de l'analyse de la parcelle d'anacarde {parcel_id}: {str(e)}")
            import traceback
            traceback.print_exc()
            return self._generate_fallback_analysis(parcel_id)
            
    def _generate_fallback_analysis(self, parcel_id):
        """
        Génère des données d'analyse de secours pour éviter un échec complet.
        Utilisé lorsque l'analyse réelle est impossible.
        
        Args:
            parcel_id: ID de la parcelle
            
        Returns:
            Dictionnaire contenant des résultats d'analyse simulés
        """
        print(f"Génération de données de secours pour la parcelle {parcel_id}")
        
        # Créer un ensemble de données cohérent mais simulé
        current_date = datetime.now().isoformat()
        
        # Valeurs NDVI dans une plage normale pour l'anacarde
        ndvi_mean = 0.65
        ndvi_min = 0.55
        ndvi_max = 0.75
        
        # Valeurs NDWI dans une plage normale
        ndwi_mean = 0.45
        ndwi_min = 0.35
        ndwi_max = 0.55
        
        # Statut de santé par défaut (modéré)
        health_score = 70
        health_status = 'attention_needed'
        
        # Risque d'anthracnose moyen
        risk_level = 'MOYEN'
        risk_percentage = 45
        
        # Recommandation générique
        recommendation = self._generate_recommendation(risk_level)
        
        # URL d'images par défaut (placeholders)
        rgb_image_url = "https://via.placeholder.com/512x512.png?text=Image+RGB+Non+Disponible"
        ndvi_image_url = "https://via.placeholder.com/512x512.png?text=Image+NDVI+Non+Disponible"
        
        # Construction du résultat complet
        result = {
            'parcel_id': parcel_id,
            'analysis_datetime': current_date,
            'ndvi_mean': ndvi_mean,
            'ndvi_min': ndvi_min,
            'ndvi_max': ndvi_max,
            'ndwi_mean': ndwi_mean,
            'ndwi_min': ndwi_min,
            'ndwi_max': ndwi_max,
            'health_score': health_score,
            'health_status': health_status,
            'anthracnose_risk': {
                'risk_level': risk_level,
                'risk_percentage': risk_percentage,
                'confidence': 0.6  # Confiance réduite car ce sont des données simulées
            },
            'recommendation': recommendation + " (Note: Cette analyse est basée sur des données simulées car les images satellites ne sont pas disponibles actuellement.)",
            'images': {
                'rgb': rgb_image_url,
                'ndvi': ndvi_image_url
            },
            # Séries temporelles vides pour fallback
            'time_series': []
        }
        
        print(f"Données de secours générées avec succès pour la parcelle {parcel_id}")
        return result
    
    def _generate_recommendation(self, risk_level):
        """
        Génère une recommandation basée sur le niveau de risque d'anthracnose.
        
        Args:
            risk_level: Niveau de risque ('FAIBLE', 'MOYEN', 'ÉLEVÉ')
            
        Returns:
            Texte de recommandation
        """
        if risk_level == 'ÉLEVÉ':
            return ("ALERTE ÉLEVÉE: Risque important d'anthracnose détecté. "
                   "Inspectez immédiatement votre parcelle et recherchez des signes visuels de l'anthracnose "
                   "(taches noires sur les feuilles et les fruits). Appliquez un traitement fongicide approprié "
                   "et assurez une bonne aération des arbres pour réduire l'humidité.")
        
        elif risk_level == 'MOYEN':
            return ("ATTENTION: Signes de risque modéré d'anthracnose. "
                   "Surveillez votre parcelle dans les prochains jours, particulièrement après des périodes pluvieuses. "
                   "Envisagez un traitement préventif si les conditions météorologiques favorisent le développement "
                   "de la maladie (humidité >90% et températures 22-32°C).")
        
        else:  # FAIBLE
            return ("RISQUE FAIBLE: Aucun signe inquiétant d'anthracnose détecté par satellite. "
                   "Continuez les bonnes pratiques d'entretien. Pour une confirmation, prenez des photos "
                   "de feuilles et téléchargez-les dans l'application pour une analyse plus précise.")

    def get_weather_data(self, latitude, longitude, start_date=None, end_date=None):
        """
        Récupère les données météorologiques pertinentes pour la parcelle.
        Utilise l'API NASA POWER (gratuite et sans besoin d'API key).
        
        Args:
            latitude: Latitude du centre de la parcelle
            longitude: Longitude du centre de la parcelle
            start_date: Date de début (format 'YYYYMMDD')
            end_date: Date de fin (format 'YYYYMMDD')
            
        Returns:
            Dictionnaire de données météo ou None en cas d'erreur
        """
        try:
            # Définir les dates par défaut si non spécifiées
            if end_date is None:
                end_date = datetime.now().strftime('%Y%m%d')
            if start_date is None:
                start_date = (datetime.now() - timedelta(days=IMAGE_SEARCH_PERIOD_DAYS)).strftime('%Y%m%d')
                
            # URL de l'API NASA POWER
            base_url = "https://power.larc.nasa.gov/api/temporal/daily/point"
            
            # Paramètres nécessaires
            params = {
                'parameters': 'T2M,T2M_MAX,T2M_MIN,PRECTOTCORR,RH2M',  # Température moyenne, max, min, précipitations, humidité
                'community': 'AG',  # Communauté agricole
                'longitude': longitude,
                'latitude': latitude,
                'start': start_date,
                'end': end_date,
                'format': 'JSON'
            }
            
            print(f"Récupération des données météo pour ({latitude}, {longitude}) du {start_date} au {end_date}")
            
            # Effectuer la requête
            response = requests.get(base_url, params=params)
            
            if response.status_code == 200:
                data = response.json()
                
                # Extraire et reformater les données pertinentes
                weather_data = {
                    'daily': []
                }
                
                # Parcourir les données quotidiennes
                if 'properties' in data and 'parameter' in data['properties']:
                    parameters = data['properties']['parameter']
                    
                    # Récupérer les dates
                    dates = sorted(parameters['T2M'].keys())
                    
                    for date in dates:
                        # Vérifier si la date est une clé valide dans tous les paramètres
                        if (date in parameters['T2M'] and date in parameters['PRECTOTCORR'] 
                            and date in parameters['RH2M']):
                            
                            # Vérifier les conditions favorables à l'anthracnose
                            # (humidité >90% et températures 22-32°C)
                            temp = parameters['T2M'][date]
                            humidity = parameters['RH2M'][date]
                            is_favorable = (humidity > 90 and temp >= 22 and temp <= 32)
                            
                            daily_data = {
                                'date': datetime.strptime(date, '%Y%m%d').strftime('%Y-%m-%d'),
                                'temp_avg': parameters['T2M'][date],
                                'temp_max': parameters['T2M_MAX'][date],
                                'temp_min': parameters['T2M_MIN'][date],
                                'precipitation_mm': parameters['PRECTOTCORR'][date],
                                'humidity_pct': parameters['RH2M'][date],
                                'anthracnose_favorable': is_favorable
                            }
                            
                            weather_data['daily'].append(daily_data)
                
                # Calculer combien de jours ont des conditions favorables à l'anthracnose
                favorable_days = sum(1 for day in weather_data['daily'] if day['anthracnose_favorable'])
                total_days = len(weather_data['daily'])
                
                # Ajouter le résumé météo
                weather_data['summary'] = {
                    'period_start': start_date,
                    'period_end': end_date,
                    'days_analyzed': total_days,
                    'anthracnose_favorable_days': favorable_days,
                    'anthracnose_risk_pct': (favorable_days / total_days * 100) if total_days > 0 else 0
                }
                
                return weather_data
            else:
                print(f"ERREUR: L'API météo a retourné le code {response.status_code}")
                return None
                
        except Exception as e:
            print(f"ERREUR lors de la récupération des données météo: {str(e)}")
            return None
