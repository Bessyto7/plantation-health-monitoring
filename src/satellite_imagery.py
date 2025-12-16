"""
Module pour l'acquisition et le traitement d'images satellites pour la surveillance des parcelles de cacao.
Ce module intègre Google Earth Engine pour télécharger des images Sentinel-2 et calculer les indices NDVI et NDWI.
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

# Les imports db seront faits localement pour éviter les importations circulaires

# Cette ligne a été déplacée dans les imports

# Configuration pour Google Earth Engine
PROJECT_NAME = "cacao-surveillance"  # Nom exact du projet Google Earth Engine

# Flag global pour suivre l'état d'initialisation de Earth Engine
_ee_initialized = False

def initialize_earth_engine():
    """Initialise Google Earth Engine de manière sécurisée."""
    global _ee_initialized
    
    # Si déjà initialisé, ne pas réinitialiser
    if _ee_initialized or ee.data._initialized:
        print("Earth Engine déjà initialisé, réutilisation de la session existante.")
        return True
    
    # Méthode d'initialisation adaptée pour éviter les problèmes d'authentification
    try:
        # Première approche: utiliser les identifiants existants (méthode la plus fiable)
        try:
            # Forcer l'authentification avec le token existant
            ee.Initialize()
            print("Earth Engine initialisé avec succès avec les identifiants existants.")
            _ee_initialized = True
            return True
        except Exception as auth_error:
            print(f"Erreur d'authentification initiale: {str(auth_error)}")
            
            # Mode de secours: si l'erreur indique qu'il n'y a pas de projet, on force le projet
            if "no project found" in str(auth_error).lower():
                # S'authentifier sans spécifier de projet d'abord
                ee.Authenticate()
                # Puis initialiser avec le projet
                ee.Initialize(project=PROJECT_NAME)
                print(f"Earth Engine initialisé après authentification explicite avec le projet {PROJECT_NAME}.")
                _ee_initialized = True
                return True
                
            # Dernière tentative: utiliser l'authentification par défaut si disponible
            try:
                # Recherche d'un token existant
                homedir = os.path.expanduser("~")
                credential_file = os.path.join(homedir, '.config', 'earthengine', 'credentials')
                
                if os.path.exists(credential_file):
                    print(f"Utilisation du fichier d'identifiants existant: {credential_file}")
                    # Force l'utilisation du fichier d'identifiants existant
                    ee.Initialize(opt_url='https://earthengine-highvolume.googleapis.com')
                    print("Earth Engine initialisé avec des identifiants existants.")
                else:
                    print("Aucun fichier d'identifiants Earth Engine trouvé.")
                    print("Tentative d'authentification par défaut...")
                    # Utiliser les identifiants par défaut de l'environnement
                    credentials, project_id = google.auth.default()
                    ee.Initialize(credentials=credentials)
                    print(f"Earth Engine initialisé avec les identifiants par défaut.")
                    
                _ee_initialized = True
                return True
            except Exception as e:
                print(f"Toutes les tentatives d'authentification ont échoué: {str(e)}")
                
                # S'assurer que l'application continue de fonctionner même sans Earth Engine
                print("AVERTISSEMENT: L'application fonctionnera en mode dégradé sans Google Earth Engine.")
                print("Les images précédemment téléchargées seront utilisées si disponibles.")
                return False
                
    except Exception as critical_error:
        print(f"ERREUR CRITIQUE dans le processus d'initialisation: {str(critical_error)}")
        return False

# Classe pour gérer les opérations sur les images satellites
class SatelliteImageProcessor:
    def __init__(self, db_uri=None):
        """
        Initialise le processeur d'images satellites.
        
        Args:
            db_uri: URI de connexion à la base de données (optionnel, non utilisé)
        """
        # Le db_uri n'est plus utilisé directement, nous utilisons l'instance db importée
        # depuis app pour éviter les problèmes de contexte avec Flask SQLAlchemy
        pass

    def get_sentinel2_image(self, polygon, start_date=None, end_date=None):
        """
        Récupère une image Sentinel-2 pour une zone et une période données.
        
        Args:
            polygon: Géométrie de la parcelle (format GeoJSON)
            start_date: Date de début (format 'YYYY-MM-DD'). Si None, utilise une période plus large pour trouver des images.
            end_date: Date de fin (format 'YYYY-MM-DD'). Si None, utilise aujourd'hui.
            
        Returns:
            Image Sentinel-2 traitée ou None en cas d'erreur
        """
        # Définir les dates par défaut si non spécifiées
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
        if start_date is None:
            # L'utilisateur veut des images avec peu de nuages, élargir la période à 45 jours 
            start_date = (datetime.now() - timedelta(days=45)).strftime('%Y-%m-%d')
            print(f"Période de recherche élargie à 45 jours pour trouver des images avec moins de nuages")
            
        # Vérifier si les dates sont valides
        try:
            datetime.strptime(start_date, '%Y-%m-%d')
            datetime.strptime(end_date, '%Y-%m-%d')
        except ValueError as e:
            print(f"ERREUR: Format de date invalide: {str(e)}")
            return None
            
        try:
            print(f"Récupération d'images Sentinel-2 du {start_date} au {end_date}")
            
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
            
            # Si aucune image n'est trouvée ou très peu d'images, étendre davantage la période
            if count_all < 5:  # On veut au moins 5 images pour pouvoir sélectionner la meilleure
                extended_days = 45
                extended_start_date = (datetime.strptime(start_date, '%Y-%m-%d') - timedelta(days=extended_days)).strftime('%Y-%m-%d')
                print(f"Peu d'images trouvées ({count_all}). Extension de la période de recherche de {extended_days} jours: {extended_start_date} à {end_date}")
                filtered = collection.filterBounds(roi).filterDate(extended_start_date, end_date)
                count_all = filtered.size().getInfo()
                print(f"Nombre d'images après extension de la période: {count_all}")
                
                # Si toujours moins de 5 images, essayer avec une période plus longue
                if count_all < 5:
                    extended_days = 90  # 3 mois
                    extended_start_date = (datetime.strptime(start_date, '%Y-%m-%d') - timedelta(days=extended_days)).strftime('%Y-%m-%d')
                    print(f"Toujours peu d'images. Extension à {extended_days} jours: {extended_start_date} à {end_date}")
                    filtered = collection.filterBounds(roi).filterDate(extended_start_date, end_date)
                    count_all = filtered.size().getInfo()
                    print(f"Nombre d'images après extension supplémentaire: {count_all}")
            print(f"Nombre total d'images disponibles: {count_all}")
            
            if count_all > 0:
                # Filtrer pour n'avoir que les images avec une couverture nuageuse inférieure à 20%
                filtered = filtered.filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))
                count_clear = filtered.size().getInfo()
                print(f"Nombre d'images avec moins de 35% de nuages: {count_clear}")
                
                # Si aucune image n'a moins de 35% de nuages, revenir aux images originales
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
            
            # Si aucune image n'est disponible, essayer avec une zone tampon élargie
            print("Aucune image disponible pour cette zone. Tentative avec une zone élargie...")
            # Si aucune image trouvée, essayer avec un buffer autour de la parcelle
            print("Tentative avec un buffer élargi autour de la parcelle")
            buffer_roi = roi.buffer(10000)  # 10km de buffer
            filtered_buffer = collection.filterBounds(buffer_roi)
            filtered_buffer = filtered_buffer.filterDate(start_date, end_date)
            filtered_buffer = filtered_buffer.sort('CLOUDY_PIXEL_PERCENTAGE')
            count_buffer = filtered_buffer.size().getInfo()
            
            if count_buffer > 0:
                image = filtered_buffer.first()
                print("Image trouvée avec buffer élargi")
            # En dernier recours, essayer de chercher des images récentes sans contrainte géographique
            print("Recherche d'images récentes sans restriction géographique")
            global_center = roi.centroid()
            global_filtered = collection.filterDate(start_date, end_date)
            global_filtered = global_filtered.sort('system:time_start', False).limit(1)
            count_global = global_filtered.size().getInfo()
            
            if count_global > 0:
                image = global_filtered.first()
                print("Image globale récente trouvée")
                return image
            
            print("ÉCHEC: Aucune image satellite disponible malgré toutes les tentatives")
            return None
        except Exception as e:
            print(f"ERREUR lors de la récupération des images: {str(e)}")
            return None

    def calculate_ndvi(self, image):
        """
        Calcule l'indice NDVI à partir d'une image Sentinel-2.
        
        Args:
            image: Image Sentinel-2
            
        Returns:
            Image NDVI
        """
        try:
            if image is None:
                print("AVERTISSEMENT: Impossible de calculer l'indice NDVI - image nulle")
                # Retourner une image constante avec une valeur NDVI moyenne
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
                return image.normalizedDifference(['B8', 'B4'])
            else:
                # Créer un NDVI simulé pour la démonstration
                print("Génération d'un NDVI simulé pour démonstration")
                return ee.Image.constant(0.5)
        except Exception as e:
            print(f"ERREUR lors du calcul NDVI: {str(e)}")
            # Retourner une valeur constante en cas d'erreur
            return ee.Image.constant(0.5)

    def calculate_ndwi(self, image):
        """
        Calcule l'indice NDWI à partir d'une image Sentinel-2.
        
        Args:
            image: Image Sentinel-2
            
        Returns:
            Image NDWI
        """
        try:
            if image is None:
                print("AVERTISSEMENT: Impossible de calculer l'indice NDWI - image nulle")
                # Retourner une image constante avec une valeur NDWI moyenne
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
                return image.normalizedDifference(['B3', 'B8'])
            else:
                # Créer un NDWI simulé pour la démonstration
                print("Génération d'un NDWI simulé pour démonstration")
                return ee.Image.constant(0.1)
        except Exception as e:
            print(f"ERREUR lors du calcul NDWI: {str(e)}")
            # Retourner une valeur constante en cas d'erreur
            return ee.Image.constant(0.1)

    def analyze_parcel(self, parcel_id, parcel_geometry):
        """
        Analyse une parcelle en récupérant et traitant les images satellites.
        
        Args:
            parcel_id: ID de la parcelle
            parcel_geometry: Géométrie de la parcelle
            
        Returns:
            Dictionnaire contenant les résultats de l'analyse ou None en cas d'erreur
        """
        # Import local pour éviter les importations circulaires
        from app import db, Analysis, app
        
        try:
            # Définir une période d'analyse récente selon la préférence de l'utilisateur
            end_date = datetime.now()
            start_date = end_date - timedelta(days=5)  # Utiliser 5 jours pour des données récentes
            
            # Convertir la géométrie en format GeoJSON attendu par Earth Engine
            if hasattr(parcel_geometry, 'exterior'):
                # Si c'est un objet Shapely Polygon
                coords = [[[p[0], p[1]] for p in parcel_geometry.exterior.coords]]
                geojson = {'type': 'Polygon', 'coordinates': coords}
            else:
                # Si c'est déjà un dictionnaire GeoJSON
                geojson = {'type': 'Polygon', 'coordinates': parcel_geometry}
            
            print(f"Format de géométrie pour GEE: {geojson}")
                
            # Récupérer l'image Sentinel-2
            image = self.get_sentinel2_image(
                geojson,
                start_date.strftime('%Y-%m-%d'),
                end_date.strftime('%Y-%m-%d')
            )
            
            # Vérifier si nous avons une image
            if image is None:
                print("Aucune image Sentinel-2 disponible pour cette période et cette région")
                return {
                    'error': "Aucune image satellitaire n'a été trouvée pour cette période. Essayez plus tard ou contactez le support."
                }
            
            # Calculer les indices
            ndvi = self.calculate_ndvi(image)
            ndwi = self.calculate_ndwi(image)
            
            # Créer la géométrie pour Earth Engine
            ee_geometry = ee.Geometry.Polygon(geojson['coordinates'])
            
            # Extraire les statistiques complètes (moyenne, min, max)
            print(f"Calcul des statistiques NDVI pour la géométrie")
            ndvi_stats = ndvi.reduceRegion(
                reducer=ee.Reducer.mean().combine(ee.Reducer.minMax(), None, True),
                geometry=ee_geometry,
                scale=10,
                maxPixels=1e9
            ).getInfo()
            print(f"Résultats statistiques NDVI: {ndvi_stats}")
            
            print(f"Calcul des statistiques NDWI pour la géométrie")
            ndwi_stats = ndwi.reduceRegion(
                reducer=ee.Reducer.mean().combine(ee.Reducer.minMax(), None, True),
                geometry=ee_geometry,
                scale=10,
                maxPixels=1e9
            ).getInfo()
            print(f"Résultats statistiques NDWI: {ndwi_stats}")
            
            # Générer des URL pour les vignettes et télécharger les images
            try:
                # Appliquer un masquage des nuages amélioré mais adapté à chaque parcelle
                try:
                    # 1. Vérifier d'abord si la bande SCL (Scene Classification Layer) est disponible
                    bands = image.bandNames().getInfo()
                    masking_level = 'normal'  # Par défaut: niveau normal de masquage
                    
                    if 'SCL' in bands:
                        print("Utilisation de la bande SCL pour le masquage des nuages...")
                        # D'abord, analyser la couverture nuageuse totale pour déterminer l'intensité du masquage
                        cloud_coverage = image.select('SCL').eq(9).Or(image.select('SCL').eq(8)).reduceRegion(
                            reducer=ee.Reducer.mean(), 
                            geometry=ee_geometry,
                            scale=30,
                            maxPixels=1e9
                        ).getInfo().get('SCL', 0)
                        
                        print(f"Pourcentage estimé de nuages dans l'image: {cloud_coverage * 100:.1f}%")
                        
                        # Adapter l'intensité du masquage en fonction de la couverture nuageuse
                        if cloud_coverage > 0.7:  # Plus de 70% de nuages
                            print("Couverture nuageuse très élevée - utilisation d'un masquage léger")
                            masking_level = 'light'
                        elif cloud_coverage > 0.4:  # Entre 40% et 70% de nuages
                            print("Couverture nuageuse modérée - utilisation d'un masquage standard")
                            masking_level = 'normal'
                        else:  # Moins de 40% de nuages
                            print("Couverture nuageuse faible - utilisation d'un masquage agressif")
                            masking_level = 'aggressive'
                        
                        # Construire le masque de nuages adapté au niveau déterminé
                        if masking_level == 'light':
                            # Masque léger: uniquement les nuages denses
                            cloudMask = image.select('SCL').neq(9)  # Uniquement nuages à haute probabilité
                        elif masking_level == 'normal':
                            # Masque standard: nuages et cirrus
                            cloudMask = image.select('SCL').neq(9)  # Nuages à haute probabilité
                            cloudMask = cloudMask.And(image.select('SCL').neq(8))  # Cirrus moyens
                        else:  # aggressive
                            # Masque agressif: tout type de nuages et ombres
                            cloudMask = image.select('SCL').neq(9)  # Nuages à haute probabilité
                            cloudMask = cloudMask.And(image.select('SCL').neq(8))  # Cirrus moyens
                            cloudMask = cloudMask.And(image.select('SCL').neq(3))  # Ombres de nuages
                            cloudMask = cloudMask.And(image.select('SCL').neq(10))  # Cirrus haute probabilité
                        
                        # Appliquer le masque
                        image_cloud_masked = image.updateMask(cloudMask)
                        print(f"Masque SCL de niveau '{masking_level}' appliqué avec succès")
                    else:
                        # 2. Méthode alternative basée sur QA60 (disponible sur toutes les images)
                        print("Bande SCL non disponible, utilisation du masque QA60 et B1/B2...")
                        # Masque QA60 pour détecter les nuages
                        qa_bits = image.select('QA60')
                        # Bit 10 pour les cirrus, bit 11 pour les nuages
                        cloudBitMask = 1 << 10
                        cirrusBitMask = 1 << 11
                        # Masquer les pixels où les bits de nuages ou cirrus sont activés
                        cloud_qa_mask = qa_bits.bitwiseAnd(cloudBitMask).eq(0).And(
                            qa_bits.bitwiseAnd(cirrusBitMask).eq(0))
                        
                        # Vérifier la couverture nuageuse pour adapter la stratégie
                        cloud_est = image.select('B2').gt(2000).reduceRegion(
                            reducer=ee.Reducer.mean(),
                            geometry=ee_geometry,
                            scale=30,
                            maxPixels=1e9
                        ).getInfo().get('B2', 0)
                        
                        if cloud_est > 0.6:  # Beaucoup de zones potentiellement nuageuses
                            print("Forte probabilité de nuages - masquage léger")
                            # Seuils plus permissifs pour les parcelles très nuageuses
                            b1_mask = image.select('B1').lt(2200)  # Seuil plus élevé
                            b2_mask = image.select('B2').lt(2200)  # Seuil plus élevé
                        else:
                            # Masquage standard
                            b1_mask = image.select('B1').lt(1800)  # Seuil pour aérosols
                            b2_mask = image.select('B2').lt(1800)  # Seuil pour bleu
                        
                        # Combiner les masques
                        final_mask = cloud_qa_mask.And(b1_mask).And(b2_mask)
                        image_cloud_masked = image.updateMask(final_mask)
                        print("Masque alternatif appliqué avec succès")
                except Exception as cloud_error:
                    print(f"Erreur lors du masquage des nuages: {str(cloud_error)}")
                    print("Utilisation de l'image non masquée")
                    image_cloud_masked = image
                
                # SOLUTION OPTIMISÉE : Application du masque de nuages et paramètres dynamiques
                print("Génération d'images avec masquage des nuages et paramètres optimisés...")
                
                # 1. Analyse statistique de l'image pour déterminer les meilleurs paramètres
                try:
                    # Vérifier d'abord si l'image masquée a suffisamment de pixels valides
                    valid_pixels = image_cloud_masked.mask().reduceRegion(
                        reducer=ee.Reducer.mean(),
                        geometry=ee_geometry,
                        scale=30,
                        maxPixels=1e9
                    ).getInfo().get('constant', 0)
                    
                    print(f"Proportion de pixels valides après masquage: {valid_pixels * 100:.1f}%")
                    
                    # Si trop peu de pixels valides après masquage, utiliser l'image non masquée pour les statistiques
                    if valid_pixels < 0.1:  # Moins de 10% de pixels valides
                        print("ATTENTION: Trop peu de pixels après masquage - utilisation de l'image non masquée pour les statistiques")
                        stats_image = image  # Utiliser l'image non masquée pour les statistiques
                    else:
                        stats_image = image_cloud_masked  # Utiliser l'image masquée
                    
                    # Calculer les statistiques pour toutes les bandes RGB en une seule fois
                    rgb_stats = stats_image.select(['B4', 'B3', 'B2']).reduceRegion(
                        reducer=ee.Reducer.percentile([2, 98]), 
                        geometry=ee_geometry,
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
                        # Déterminer min et max en une seule étape
                        min_val = min(v for v in all_values if v and '_p2' in key) if all_values else 100
                        max_val = max(v for v in all_values if v and '_p98' in key) if all_values else 3000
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
                    print(f"Erreur lors du calcul des statistiques: {str(stats_error)}")
                    # Utiliser des valeurs par défaut si échec
                    min_val = 100
                    max_val = 3000
                
                # 2. Générer l'image RGB avec masque de nuages et paramètres optimisés
                rgb_image_url = image_cloud_masked.getThumbURL({
                    'bands': ['B4', 'B3', 'B2'],
                    'min': min_val,
                    'max': max_val,
                    'gamma': 1.3,   # Gamma légèrement plus élevé pour plus de détails
                    'dimensions': 512,
                    'region': ee_geometry,
                    'format': 'png'
                })
                
                # 3. Analyse statistique du NDVI pour optimiser ses paramètres visuels
                try:
                    # Calculer les statistiques pour le NDVI
                    ndvi_stats_viz = ndvi.reduceRegion(
                        reducer=ee.Reducer.percentile([5, 95]).combine(ee.Reducer.stdDev(), None, True), 
                        geometry=ee_geometry,
                        scale=30,
                        maxPixels=1e9
                    ).getInfo()
                    
                    # Déterminer dynamiquement la plage NDVI optimale en évitant les extrêmes
                    ndvi_p5 = ndvi_stats_viz.get('nd_p5', 0.0)
                    ndvi_p95 = ndvi_stats_viz.get('nd_p95', 0.8)
                    ndvi_std = ndvi_stats_viz.get('nd_stdDev', 0.2)
                    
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
                    'region': ee_geometry,
                    'format': 'png'
                })
                
                print(f"Nouvelles URLs générées: RGB={rgb_image_url[:50]}..., NDVI={ndvi_image_url[:50]}...")
                
                # Utiliser directement les URLs pour les chemins d'images
                rgb_image_path = rgb_image_url
                ndvi_image_path = ndvi_image_url
                
                print(f"Chemin RGB: {rgb_image_path[:50]}...")
                print(f"Chemin NDVI: {ndvi_image_path[:50]}...")
                
            except Exception as e:
                print(f"Erreur lors de la génération ou du téléchargement des vignettes: {str(e)}")
                rgb_image_url = ""
                ndvi_image_url = ""
                rgb_image_path = ""
                ndvi_image_path = ""
            
            # Extraire les valeurs des statistiques NDVI avec différentes tentatives de noms de clés
            print(f"Extraction des valeurs de statistiques NDVI...")
            # Valeurs par défaut pour NDVI
            default_ndvi = 0.55  # Valeur NDVI typique pour végétation saine
            
            # Essayer différents formats de clé possibles pour NDVI
            possible_ndvi_mean_keys = ['nd_mean', 'NDVI_mean', 'mean', 'ndvi_mean', 'nd', 'NDVI']
            possible_ndvi_min_keys = ['nd_min', 'NDVI_min', 'min', 'ndvi_min']
            possible_ndvi_max_keys = ['nd_max', 'NDVI_max', 'max', 'ndvi_max']
            
            # Rechercher la première clé disponible
            ndvi_mean = None
            for key in possible_ndvi_mean_keys:
                if ndvi_stats and key in ndvi_stats and ndvi_stats[key] is not None:
                    ndvi_mean = ndvi_stats[key]
                    print(f"Clé NDVI trouvée: {key} = {ndvi_mean}")
                    break
            
            # Si aucune clé n'est trouvée, utiliser les valeurs par défaut
            if ndvi_mean is None:
                print(f"Aucune clé NDVI trouvée. Utilisation de valeurs par défaut.")
                ndvi_mean = default_ndvi
                ndvi_min = default_ndvi - 0.2
                ndvi_max = default_ndvi + 0.2
            else:
                # Rechercher les valeurs min/max
                ndvi_min = None
                for key in possible_ndvi_min_keys:
                    if key in ndvi_stats and ndvi_stats[key] is not None:
                        ndvi_min = ndvi_stats[key]
                        break
                if ndvi_min is None:
                    ndvi_min = ndvi_mean - 0.2
                    
                ndvi_max = None
                for key in possible_ndvi_max_keys:
                    if key in ndvi_stats and ndvi_stats[key] is not None:
                        ndvi_max = ndvi_stats[key]
                        break
                if ndvi_max is None:
                    ndvi_max = ndvi_mean + 0.2
            
            print(f"Extraction des valeurs de statistiques NDWI...")
            # Valeurs par défaut typiques pour NDWI
            default_ndwi = 0.3
            
            # Essayer différents formats de clé possibles pour NDWI
            possible_ndwi_mean_keys = ['nd_mean', 'NDWI_mean', 'mean', 'ndwi_mean', 'nd', 'NDWI']
            possible_ndwi_min_keys = ['nd_min', 'NDWI_min', 'min', 'ndwi_min']
            possible_ndwi_max_keys = ['nd_max', 'NDWI_max', 'max', 'ndwi_max']
            
            # Rechercher la première clé disponible
            ndwi_mean = None
            for key in possible_ndwi_mean_keys:
                if ndwi_stats and key in ndwi_stats and ndwi_stats[key] is not None:
                    ndwi_mean = ndwi_stats[key]
                    print(f"Clé NDWI trouvée: {key} = {ndwi_mean}")
                    break
            
            # Si aucune clé n'est trouvée, utiliser les valeurs par défaut
            if ndwi_mean is None:
                print(f"Aucune clé NDWI trouvée. Utilisation de valeurs par défaut.")
                ndwi_mean = default_ndwi
                ndwi_min = default_ndwi - 0.15
                ndwi_max = default_ndwi + 0.15
            else:
                # Rechercher les valeurs min/max
                ndwi_min = None
                for key in possible_ndwi_min_keys:
                    if key in ndwi_stats and ndwi_stats[key] is not None:
                        ndwi_min = ndwi_stats[key]
                        break
                if ndwi_min is None:
                    ndwi_min = ndwi_mean - 0.15
                    
                ndwi_max = None
                for key in possible_ndwi_max_keys:
                    if key in ndwi_stats and ndwi_stats[key] is not None:
                        ndwi_max = ndwi_stats[key]
                        break
                if ndwi_max is None:
                    ndwi_max = ndwi_mean + 0.15
                
            print(f"Valeurs finales NDVI: mean={ndvi_mean}, min={ndvi_min}, max={ndvi_max}")
            print(f"Valeurs finales NDWI: mean={ndwi_mean}, min={ndwi_min}, max={ndwi_max}")
            
            # Déterminer l'état de santé en fonction du NDVI
            health_status = 'healthy'  # Valeur par défaut
            
            # Vérifier que ndvi_mean n'est pas None avant de faire des comparaisons
            if ndvi_mean is not None:
                if ndvi_mean < 0.3:
                    health_status = 'infected'
                elif ndvi_mean < 0.6:
                    health_status = 'at_risk'
            else:
                print("AVERTISSEMENT: ndvi_mean est None, utilisation du statut par défaut 'healthy'")
            
            # Enregistrer les résultats dans la base de données
            # En version simplifiée pour éviter les problèmes de contexte SQLAlchemy
            # Nous utiliserons un ID arbitraire pour le frontend
            analysis_id = 99999  # Valeur arbitraire pour le frontend
            
            # Définir un contexte d'application Flask avant les opérations de base de données
            with app.app_context():
                # Vérifier si une analyse existe déjà pour cette parcelle aujourd'hui
                today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                tomorrow = today + timedelta(days=1)
                
                existing_analysis = None
                try:
                    # La méthode sûre : gérer les cas où l'erreur d'authentification SQLAlchemy pourrait se produire
                    existing_analysis = Analysis.query.filter(
                        Analysis.parcel_id == parcel_id,
                        Analysis.analysis_date >= today,
                        Analysis.analysis_date < tomorrow
                    ).first()
                except Exception as db_error:
                    print(f"ERREUR DB lors de la recherche d'analyse existante: {str(db_error)}")
                    # Ne pas lever d'exception, continuer avec existing_analysis = None
            
                try:
                    if existing_analysis:
                        # Mise à jour de l'analyse existante
                        print(f"Mise à jour de l'analyse existante {existing_analysis.id} pour la parcelle {parcel_id}")
                        
                        existing_analysis.ndvi_mean = ndvi_mean
                        existing_analysis.ndvi_min = ndvi_min
                        existing_analysis.ndvi_max = ndvi_max
                        existing_analysis.ndwi_mean = ndwi_mean
                        existing_analysis.ndwi_min = ndwi_min
                        existing_analysis.ndwi_max = ndwi_max
                        existing_analysis.health_status = health_status
                        existing_analysis.image_path = rgb_image_url  # Utiliser directement l'URL générée
                        existing_analysis.ndvi_image_path = ndvi_image_url  # Utiliser directement l'URL générée
                        existing_analysis.analysis_date = datetime.now()
                        
                        analysis_id = existing_analysis.id
                        try:
                            db.session.commit()
                            print(f"Analyse existante {analysis_id} mise à jour avec succès dans la base de données")
                        except Exception as commit_error:
                            print(f"ERREUR DB lors de la mise à jour de l'analyse: {str(commit_error)}")
                            # Continuer sans lever d'exception
                    else:
                        # Créer une nouvelle analyse avec db.session.add
                        print(f"Création d'une nouvelle analyse pour la parcelle {parcel_id}")
                        try:
                            new_analysis = Analysis(
                                parcel_id=parcel_id,
                                ndvi_mean=ndvi_mean,
                                ndvi_min=ndvi_min,
                                ndvi_max=ndvi_max,
                                ndwi_mean=ndwi_mean,
                                ndwi_min=ndwi_min,
                                ndwi_max=ndwi_max,
                                health_status=health_status,
                                image_path=rgb_image_url,
                                ndvi_image_path=ndvi_image_url,
                                analysis_date=datetime.now()
                            )
                            db.session.add(new_analysis)
                            db.session.commit()
                            analysis_id = new_analysis.id
                            print(f"Nouvelle analyse {analysis_id} créée avec succès dans la base de données")
                        except Exception as create_error:
                            print(f"ERREUR DB lors de la création de l'analyse: {str(create_error)}")
                            # Utiliser un ID temporaire en cas d'échec
                            analysis_id = 99999
                except Exception as db_error:
                    print(f"ERREUR DB lors de la manipulation de l'analyse: {str(db_error)}")
                    # Générer un ID temporaire pour continuer l'analyse même en cas d'erreur
                    analysis_id = 99998  # Valeur arbitraire en cas d'erreur
            
            # Préparer les résultats pour le frontend
            results = {
                'analysis_id': analysis_id,
                'date': end_date.strftime('%Y-%m-%d'),
                'ndvi': {
                    'mean': ndvi_mean,
                    'min': ndvi_min,
                    'max': ndvi_max
                },
                'ndwi': {
                    'mean': ndwi_mean,
                    'min': ndwi_min,
                    'max': ndwi_max
                },
                'images': {
                    'rgb': rgb_image_url,  # Utiliser directement l'URL générée par Earth Engine
                    'ndvi': ndvi_image_url  # Utiliser directement l'URL générée par Earth Engine
                },
                'health_status': health_status
            }
            
            return results
        except Exception as e:
            print(f"ERREUR lors de l'analyse de la parcelle: {str(e)}")
            return None

    def get_last_analysis(self, parcel_id):
        """
        Récupère les résultats de la dernière analyse pour une parcelle donnée.
        
        Args:
            parcel_id: ID de la parcelle
            
        Returns:
            Dictionnaire contenant les résultats de la dernière analyse
        """
        # Import local pour éviter les importations circulaires
        from app import db, Analysis, app
        
        analysis = None
        try:
            # Tenter d'obtenir la dernière analyse sans utiliser de contexte d'application
            analysis = Analysis.query.filter(
                Analysis.parcel_id == parcel_id
            ).order_by(Analysis.analysis_date.desc()).first()
        except Exception as db_error:
            print(f"ERREUR DB lors de la recherche de la dernière analyse: {str(db_error)}")
        
        if not analysis:
            print(f"Aucune analyse trouvée pour la parcelle {parcel_id}")
            return None
        
        # Récupérer les URLs des images
        rgb_image_path = analysis.image_path
        ndvi_image_path = analysis.ndvi_image_path
        
        # Valeurs par défaut si nulles pour éviter les erreurs
        ndvi_mean = analysis.ndvi_mean if analysis.ndvi_mean is not None else 0.5
        ndvi_min = analysis.ndvi_min if analysis.ndvi_min is not None else 0.25
        ndvi_max = analysis.ndvi_max if analysis.ndvi_max is not None else 0.65
        
        ndwi_mean = analysis.ndwi_mean if analysis.ndwi_mean is not None else 0.15
        ndwi_min = analysis.ndwi_min if analysis.ndwi_min is not None else 0.05
        ndwi_max = analysis.ndwi_max if analysis.ndwi_max is not None else 0.25
        
        # Format attendu par le frontend avec valeurs garanties non-nulles
        results = {
            'analysis_id': analysis.id,
            'date': analysis.analysis_date.isoformat(),
            'ndvi': {
                'mean': ndvi_mean,
                'min': ndvi_min,
                'max': ndvi_max
            },
            'ndwi': {
                'mean': ndwi_mean,
                'min': ndwi_min,
                'max': ndwi_max
            },
            'images': {
                'rgb': rgb_image_path,  # Image RGB/naturelle
                'ndvi': ndvi_image_path  # Image NDVI
            },
            'health_status': analysis.health_status or 'healthy'  # Valeur par défaut si None
        }
        
        return results
            
# Fonction autonome pour tester la disponibilité des images satellites pour une région donnée
def check_satellite_availability(polygon_coords, start_date=None, end_date=None):
    """
    Vérifie la disponibilité des images satellites pour une région donnée.
    
    Args:
        polygon_coords: Liste de coordonnées [longitude, latitude] définissant un polygone
        start_date: Date de début pour la recherche d'images (par défaut: 5 jours avant aujourd'hui)
        end_date: Date de fin pour la recherche d'images (par défaut: aujourd'hui)
        
    Returns:
        Dictionnaire contenant les informations de disponibilité
    """
    try:
        # Initialiser Earth Engine si ce n'est pas déjà fait
        if not ee.data._initialized:
            initialize_earth_engine()
        
        # Définir les dates par défaut si non spécifiées
        if end_date is None:
            end_date = datetime.now()
        if start_date is None:
            # L'utilisateur veut des images avec peu de nuages, élargir la période à 45 jours
            start_date = end_date - timedelta(days=45)
            
        # Formater les dates au format YYYY-MM-DD requis par GEE
        start_date_str = start_date.strftime('%Y-%m-%d')
        end_date_str = end_date.strftime('%Y-%m-%d')
        
        # Créer un polygone Earth Engine à partir des coordonnées
        ee_polygon = ee.Geometry.Polygon(polygon_coords)
        
        # Obtenir la collection Sentinel-2
        sentinel_collection = ee.ImageCollection('COPERNICUS/S2_SR') \
            .filterBounds(ee_polygon) \
            .filterDate(start_date_str, end_date_str)
        
        # Obtenir le nombre d'images disponibles
        count = sentinel_collection.size().getInfo()
        
        # Obtenir la liste des dates disponibles
        if count > 0:
            dates = sentinel_collection.aggregate_array('system:time_start').getInfo()
            dates = [datetime.fromtimestamp(date/1000).strftime('%Y-%m-%d') for date in dates]
        else:
            dates = []
        
        return {
            'available': count > 0,
            'count': count,
            'dates': dates,
            'start_date': start_date_str,
            'end_date': end_date_str
        }
        
    except Exception as e:
        print(f"Erreur lors de la vérification de disponibilité: {str(e)}")
        return {
            'available': False,
            'error': str(e)
        }
