"""
Module pour l'analyse temporelle des images satellites pour la détection de l'anthracnose sur l'anacardier.
Ce module étend les fonctionnalités de satellite_imagery.py pour traiter plusieurs images sur une période.
"""

import os
import ee
import numpy as np
from datetime import datetime, timedelta
import json
import tempfile
import pandas as pd
from pathlib import Path

# Importation de la classe d'acquisition d'images satellites
from anacarde.utils.satellite_imagery import AnacardeSatelliteProcessor

# Constantes pour l'analyse temporelle
DEFAULT_TEMPORAL_PERIOD_DAYS = 45
MIN_TEMPORAL_PERIOD_DAYS = 10
DEFAULT_SAMPLING_INTERVAL = 5  # Nombre de jours entre chaque échantillon

# Seuils d'analyse pour l'anthracnose
NDVI_DECLINE_THRESHOLD = -0.05  # Une baisse de 0.05 ou plus dans le NDVI est considérée significative
NDWI_DECLINE_THRESHOLD = -0.03  # Une baisse de 0.03 ou plus dans le NDWI est considérée significative
FAVORABLE_TEMP_MIN = 22.0       # Température minimale favorable à l'anthracnose
FAVORABLE_TEMP_MAX = 32.0       # Température maximale favorable à l'anthracnose
FAVORABLE_HUMIDITY = 90.0       # Seuil d'humidité favorable à l'anthracnose

class TemporalAnalysisProcessor:
    def __init__(self):
        """
        Initialise le processeur d'analyse temporelle pour la détection de l'anthracnose.
        """
        self.satellite_processor = AnacardeSatelliteProcessor()
        self.data_dir = self._ensure_data_directory()
        print("Processeur d'analyse temporelle initialisé")
        
    def _ensure_data_directory(self):
        """
        S'assure que le répertoire de stockage des données temporelles existe.
        
        Returns:
            Path: Chemin vers le répertoire de données
        """
        # Créer un dossier dans le répertoire static pour stocker les données d'analyse temporelle
        base_dir = Path(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        data_dir = base_dir / 'static' / 'data' / 'temporal'
        
        if not data_dir.exists():
            data_dir.mkdir(parents=True, exist_ok=True)
            print(f"Dossier de données temporelles créé: {data_dir}")
        
        return data_dir
    
    def get_temporal_images(self, polygon, start_date, end_date, interval_days=DEFAULT_SAMPLING_INTERVAL):
        """
        Récupère une série d'images Sentinel-2 sur la période spécifiée.
        
        Args:
            polygon: Géométrie de la parcelle (format GeoJSON)
            start_date: Date de début (format 'YYYY-MM-DD')
            end_date: Date de fin (format 'YYYY-MM-DD')
            interval_days: Intervalle en jours entre les images (défaut: 5 jours)
            
        Returns:
            Liste de tuples (date, image) triés par date
        """
        try:
            # Convertir les dates en objets datetime
            start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            end_dt = datetime.strptime(end_date, '%Y-%m-%d')
            
            # Vérifier que la plage de dates est valide
            if start_dt > end_dt:
                print(f"ERREUR: La date de début ({start_date}) est postérieure à la date de fin ({end_date})")
                return []
            
            # Vérifier que la plage respecte la période minimale
            date_range = (end_dt - start_dt).days
            if date_range < MIN_TEMPORAL_PERIOD_DAYS:
                print(f"AVERTISSEMENT: La période spécifiée ({date_range} jours) est inférieure au minimum recommandé ({MIN_TEMPORAL_PERIOD_DAYS} jours)")
                # Ajuster la date de début pour respecter le minimum
                start_dt = end_dt - timedelta(days=MIN_TEMPORAL_PERIOD_DAYS)
                start_date = start_dt.strftime('%Y-%m-%d')
                print(f"Période ajustée: {start_date} à {end_date}")
            
            print(f"Récupération d'images temporelles du {start_date} au {end_date} avec un intervalle de {interval_days} jours")
            
            # Générer une séquence de dates à intervalles réguliers
            current_date = start_dt
            date_sequence = []
            
            while current_date <= end_dt:
                date_sequence.append(current_date.strftime('%Y-%m-%d'))
                current_date += timedelta(days=interval_days)
            
            # S'assurer que la date de fin est incluse si elle ne l'est pas déjà
            if end_date not in date_sequence:
                date_sequence.append(end_date)
            
            print(f"Séquence de dates générée: {len(date_sequence)} dates")
            
            # Récupérer une image pour chaque fenêtre temporelle
            temporal_images = []
            
            for i in range(len(date_sequence) - 1):
                interval_start = date_sequence[i]
                interval_end = date_sequence[i + 1]
                
                # Utiliser une fenêtre de 2 jours avant et après pour augmenter les chances de trouver des images
                window_start = (datetime.strptime(interval_start, '%Y-%m-%d') - timedelta(days=2)).strftime('%Y-%m-%d')
                window_end = (datetime.strptime(interval_end, '%Y-%m-%d') + timedelta(days=2)).strftime('%Y-%m-%d')
                
                print(f"Recherche d'images pour la fenêtre {interval_start} à {interval_end} (élargie: {window_start} à {window_end})")
                
                # Récupérer l'image pour cette fenêtre temporelle
                image = self.satellite_processor.get_sentinel2_image(
                    polygon=polygon,
                    start_date=window_start,
                    end_date=window_end
                )
                
                if image:
                    # Extraire la date réelle de l'image
                    try:
                        date_millis = image.get('system:time_start').getInfo()
                        image_date = datetime.fromtimestamp(date_millis/1000).strftime('%Y-%m-%d')
                        temporal_images.append((image_date, image))
                        print(f"Image trouvée pour {interval_start}-{interval_end}: date réelle {image_date}")
                    except Exception as e:
                        print(f"ERREUR lors de l'extraction de la date de l'image: {str(e)}")
                else:
                    print(f"Aucune image trouvée pour la fenêtre {interval_start} à {interval_end}")
            
            # Trier les images par date
            temporal_images.sort(key=lambda x: x[0])
            print(f"Total d'images temporelles récupérées: {len(temporal_images)}")
            
            return temporal_images
            
        except Exception as e:
            print(f"ERREUR lors de la récupération des images temporelles: {str(e)}")
            return []
    
    def analyze_temporal_sequence(self, parcel_id, parcel_geometry, start_date, end_date):
        """
        Réalise une analyse temporelle complète pour une parcelle sur la période spécifiée.
        
        Args:
            parcel_id: ID de la parcelle
            parcel_geometry: Géométrie de la parcelle (format GeoJSON)
            start_date: Date de début (format 'YYYY-MM-DD')
            end_date: Date de fin (format 'YYYY-MM-DD')
            
        Returns:
            Dictionnaire avec les résultats d'analyse et le chemin vers les données sauvegardées
        """
        try:
            print(f"Début de l'analyse temporelle pour la parcelle {parcel_id} du {start_date} au {end_date}")
            
            # Récupérer la séquence d'images
            temporal_images = self.get_temporal_images(parcel_geometry, start_date, end_date)
            
            if not temporal_images:
                print(f"ERREUR: Aucune image temporelle disponible pour la parcelle {parcel_id}")
                return {
                    'success': False,
                    'error': 'Aucune image disponible pour cette période',
                    'parcel_id': parcel_id
                }
            
            # Structure pour stocker les résultats
            temporal_data = []
            
            # Traiter chaque image
            for date_str, image in temporal_images:
                # Calculer les indices
                ndvi = self.satellite_processor.calculate_ndvi(image)
                ndwi = self.satellite_processor.calculate_ndwi(image)
                
                # Calculer les statistiques pour la parcelle
                region = ee.Geometry.Polygon(parcel_geometry['coordinates'])
                
                # Statistiques NDVI
                ndvi_mean = ndvi.reduceRegion(
                    reducer=ee.Reducer.mean(),
                    geometry=region,
                    scale=10,
                    maxPixels=1e9
                ).get('NDVI').getInfo()
                
                # Statistiques NDWI
                ndwi_mean = ndwi.reduceRegion(
                    reducer=ee.Reducer.mean(),
                    geometry=region,
                    scale=10,
                    maxPixels=1e9
                ).get('NDWI').getInfo()
                
                # Récupérer les données météo (simulées pour le moment)
                # Dans une version complète, ces données viendraient d'une API météo
                temperature = 25 + np.random.normal(0, 3)  # Température autour de 25°C avec variation
                humidity = 75 + np.random.normal(0, 10)    # Humidité autour de 75% avec variation
                rainfall = max(0, np.random.normal(5, 10)) # Précipitations non négatives
                
                # Stocker les données pour cette date
                temporal_data.append({
                    'date': date_str,
                    'ndvi': ndvi_mean,
                    'ndwi': ndwi_mean,
                    'temperature': temperature,
                    'humidity': humidity,
                    'rainfall': rainfall
                })
                
                print(f"Données calculées pour {date_str}: NDVI={ndvi_mean:.2f}, NDWI={ndwi_mean:.2f}")
            
            # Calculer les tendances et les scores de risque
            risk_scores = self._calculate_risk_scores(temporal_data)
            
            # Créer le jeu de données complet
            analysis_result = {
                'success': True,
                'parcel_id': parcel_id,
                'period': {
                    'start': start_date,
                    'end': end_date
                },
                'data': temporal_data,
                'risk_scores': risk_scores,
                'data_file': self._save_temporal_data(parcel_id, temporal_data, risk_scores)
            }
            
            return analysis_result
            
        except Exception as e:
            print(f"ERREUR lors de l'analyse temporelle: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'error': str(e),
                'parcel_id': parcel_id
            }
    
    def _calculate_risk_scores(self, temporal_data):
        """
        Calcule les scores de risque basés sur l'évolution des indices et les conditions météo.
        
        Args:
            temporal_data: Liste des données temporelles
            
        Returns:
            Dictionnaire avec les scores de risque pour chaque facteur
        """
        if not temporal_data or len(temporal_data) < 2:
            print("AVERTISSEMENT: Données temporelles insuffisantes pour calculer les scores de risque")
            return {
                'ndvi': 0,
                'ndwi': 0,
                'weather': 0,
                'trend': 0,
                'global': 0
            }
        
        # Convertir en DataFrame pour faciliter l'analyse
        df = pd.DataFrame(temporal_data)
        
        # 1. Évaluer la tendance NDVI
        ndvi_trend = (df['ndvi'].iloc[-1] - df['ndvi'].iloc[0]) / len(df)
        ndvi_score = 0
        if ndvi_trend < NDVI_DECLINE_THRESHOLD * 2:
            ndvi_score = 3  # Forte baisse - risque élevé
        elif ndvi_trend < NDVI_DECLINE_THRESHOLD:
            ndvi_score = 2  # Baisse modérée - risque modéré
        elif ndvi_trend < 0:
            ndvi_score = 1  # Légère baisse - risque faible
        
        # 2. Évaluer la tendance NDWI
        ndwi_trend = (df['ndwi'].iloc[-1] - df['ndwi'].iloc[0]) / len(df)
        ndwi_score = 0
        if ndwi_trend < NDWI_DECLINE_THRESHOLD * 2:
            ndwi_score = 3  # Forte baisse - risque élevé
        elif ndwi_trend < NDWI_DECLINE_THRESHOLD:
            ndwi_score = 2  # Baisse modérée - risque modéré
        elif ndwi_trend < 0:
            ndwi_score = 1  # Légère baisse - risque faible
        
        # 3. Évaluer les conditions météo favorables à l'anthracnose
        # Compter le nombre de jours avec des conditions favorables
        favorable_days = df[
            (df['temperature'] >= FAVORABLE_TEMP_MIN) & 
            (df['temperature'] <= FAVORABLE_TEMP_MAX) & 
            (df['humidity'] >= FAVORABLE_HUMIDITY)
        ]
        
        favorable_days_count = len(favorable_days)
        favorable_days_pct = favorable_days_count / len(df)
        
        weather_score = 0
        if favorable_days_pct > 0.5:
            weather_score = 3  # Plus de 50% des jours sont favorables - risque élevé
        elif favorable_days_pct > 0.25:
            weather_score = 2  # 25-50% des jours sont favorables - risque modéré
        elif favorable_days_pct > 0:
            weather_score = 1  # Quelques jours favorables - risque faible
        
        # 4. Évaluer la cohérence des tendances (corrélation entre NDVI et NDWI)
        correlation = df['ndvi'].corr(df['ndwi'])
        trend_score = 0
        if correlation > 0.7:
            trend_score = 3  # Forte corrélation positive - risque élevé
        elif correlation > 0.4:
            trend_score = 2  # Corrélation modérée - risque modéré
        elif correlation > 0.2:
            trend_score = 1  # Faible corrélation - risque faible
        
        # Calculer le score global sur une échelle de 0 à 3
        global_score = (ndvi_score * 0.3 + ndwi_score * 0.2 + weather_score * 0.3 + trend_score * 0.2)
        
        # Scores de facteurs individuels (sur 3)
        return {
            'ndvi': ndvi_score,
            'ndwi': ndwi_score, 
            'weather': weather_score,
            'trend': trend_score,
            'global': global_score,
            'raw': {
                'ndvi_trend': ndvi_trend,
                'ndwi_trend': ndwi_trend,
                'favorable_days': favorable_days_count,
                'favorable_days_pct': favorable_days_pct,
                'ndvi_ndwi_correlation': correlation
            }
        }
    
    def _save_temporal_data(self, parcel_id, temporal_data, risk_scores):
        """
        Sauvegarde les données temporelles dans un fichier JSON.
        
        Args:
            parcel_id: ID de la parcelle
            temporal_data: Liste des données temporelles
            risk_scores: Scores de risque calculés
            
        Returns:
            Chemin relatif vers le fichier de données
        """
        # Créer une structure combinant les données et les scores
        output_data = {
            'parcel_id': parcel_id,
            'timestamp': datetime.now().isoformat(),
            'data': temporal_data,
            'risk_scores': risk_scores
        }
        
        # Créer un nom de fichier basé sur l'ID de la parcelle et la date
        filename = f"temporal_{parcel_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        filepath = self.data_dir / filename
        
        # Sauvegarder en format JSON
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        print(f"Données temporelles sauvegardées dans {filepath}")
        
        # Retourner le chemin relatif (pour l'accès via URL)
        return f"/static/data/temporal/{filename}"
