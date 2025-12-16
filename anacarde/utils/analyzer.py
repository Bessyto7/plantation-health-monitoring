"""
Module principal pour l'analyse des parcelles d'anacarde.
Ce module combine les données satellites et météorologiques pour
une analyse complète du risque d'anthracnose.
"""

import os
import sys
import json
import datetime
from shapely.geometry import shape, mapping
import numpy as np
import matplotlib.pyplot as plt
from io import BytesIO
import tempfile

# Import des modules spécifiques à l'anacarde
from anacarde.utils.satellite_imagery import AnacardeSatelliteProcessor
from anacarde.utils.weather_data import WeatherDataManager

class AnacardeAnalyzer:
    """
    Analyseur principal pour les parcelles d'anacarde.
    Combine l'analyse satellite et météorologique pour évaluer le risque d'anthracnose.
    """
    
    def __init__(self):
        """Initialise l'analyseur avec les sous-modules nécessaires."""
        self.satellite_processor = AnacardeSatelliteProcessor()
        self.weather_manager = WeatherDataManager()
        self.output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'output')
        
        # Créer le dossier de sortie s'il n'existe pas
        os.makedirs(self.output_dir, exist_ok=True)
        
    def analyze_parcel(self, parcel_id, parcel_geometry, start_date=None, end_date=None):
        """
        Analyse complète d'une parcelle d'anacarde, combinant l'analyse satellite 
        et météo pour évaluer le risque d'anthracnose.
        
        Args:
            parcel_id: Identifiant de la parcelle
            parcel_geometry: Géométrie GeoJSON ou objet Shapely de la parcelle
            start_date: Date de début de l'analyse (format YYYY-MM-DD, optionnel)
            end_date: Date de fin de l'analyse (format YYYY-MM-DD, optionnel)
            
        Returns:
            Dictionnaire contenant les résultats de l'analyse
        """
        try:
            print(f"Démarrage de l'analyse complète pour la parcelle {parcel_id}")
            
            # Définir la période d'analyse si non spécifiée
            if end_date is None:
                end_date = datetime.datetime.now().strftime('%Y-%m-%d')
            if start_date is None:
                # Utiliser 45 jours comme demandé
                start_date = (datetime.datetime.now() - datetime.timedelta(days=45)).strftime('%Y-%m-%d')
            
            # Convertir la géométrie si nécessaire
            geometry_geojson = self._ensure_geojson(parcel_geometry)
            
            # 1. Obtenir les résultats de l'analyse satellite
            satellite_results = self.satellite_processor.analyze_anacarde_parcel(
                parcel_id, 
                geometry_geojson
            )
            
            if 'error' in satellite_results:
                print(f"ERREUR dans l'analyse satellite: {satellite_results['error']}")
                # On continue quand même pour avoir au moins les données météo
            
            # 2. Obtenir le centroïde de la parcelle pour les données météo
            centroid = self._get_centroid(geometry_geojson)
            
            # 3. Obtenir les données météorologiques
            start_date_fmt = datetime.datetime.strptime(start_date, '%Y-%m-%d').strftime('%Y%m%d')
            end_date_fmt = datetime.datetime.strptime(end_date, '%Y-%m-%d').strftime('%Y%m%d')
            
            weather_data = self.weather_manager.get_nasa_power_data(
                centroid['lat'], 
                centroid['lon'],
                start_date_fmt,
                end_date_fmt
            )
            
            # 4. Générer un graphique météo et sauvegarder
            weather_chart_path = os.path.join(
                self.output_dir, 
                f"weather_chart_parcel_{parcel_id}_{datetime.datetime.now().strftime('%Y%m%d')}.png"
            )
            self.weather_manager.generate_weather_risk_chart(weather_data, weather_chart_path)
            
            # 5. Combiner les analyses pour obtenir un score de risque global
            combined_results = self._combine_analyses(satellite_results, weather_data, parcel_id)
            
            # 6. Générer des recommandations spécifiques
            combined_results['recommendations'] = self._generate_recommendations(
                combined_results, 
                satellite_results, 
                weather_data
            )
            
            # 7. Ajouter les chemins des graphiques
            combined_results['weather_chart_path'] = weather_chart_path
            
            # 8. Ajouter les métadonnées
            combined_results['metadata'] = {
                'analysis_date': datetime.datetime.now().isoformat(),
                'period_start': start_date,
                'period_end': end_date,
                'parcel_id': parcel_id
            }
            
            return combined_results
            
        except Exception as e:
            print(f"ERREUR lors de l'analyse complète: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                'error': f"Erreur lors de l'analyse: {str(e)}",
                'parcel_id': parcel_id,
                'analysis_date': datetime.datetime.now().isoformat()
            }
    
    def _ensure_geojson(self, geometry):
        """
        Assure que la géométrie est au format GeoJSON.
        
        Args:
            geometry: Géométrie (GeoJSON dict ou objet Shapely)
            
        Returns:
            Géométrie au format GeoJSON
        """
        if hasattr(geometry, 'exterior'):  # C'est un objet Shapely
            return json.loads(json.dumps(mapping(geometry)))
        elif isinstance(geometry, dict) and 'type' in geometry and 'coordinates' in geometry:
            # C'est déjà un GeoJSON
            return geometry
        elif isinstance(geometry, (list, tuple)) and all(isinstance(x, (list, tuple)) for x in geometry):
            # C'est une liste de coordonnées, on la convertit en polygone GeoJSON
            return {'type': 'Polygon', 'coordinates': [geometry]}
        else:
            raise ValueError(f"Format de géométrie non pris en charge: {type(geometry)}")
    
    def _get_centroid(self, geometry_geojson):
        """
        Calcule le centroïde d'une géométrie GeoJSON.
        
        Args:
            geometry_geojson: Géométrie au format GeoJSON
            
        Returns:
            Dictionnaire avec lat/lon du centroïde
        """
        try:
            # Convertir en objet Shapely
            geom = shape(geometry_geojson)
            # Obtenir le centroïde
            centroid = geom.centroid
            return {
                'lon': centroid.x,
                'lat': centroid.y
            }
        except Exception as e:
            print(f"ERREUR lors du calcul du centroïde: {str(e)}")
            # Valeur par défaut pour la Côte d'Ivoire (approximative)
            return {'lat': 7.54, 'lon': -5.55}
    
    def _combine_analyses(self, satellite_results, weather_data, parcel_id):
        """
        Combine les résultats des analyses satellite et météo.
        
        Args:
            satellite_results: Résultats de l'analyse satellite
            weather_data: Données météorologiques
            parcel_id: ID de la parcelle
            
        Returns:
            Dictionnaire avec résultats combinés
        """
        # Initialiser les résultats combinés
        combined = {
            'parcel_id': parcel_id,
            'analysis_date': datetime.datetime.now().isoformat(),
            'satellite_data': {},
            'weather_data': {},
            'anthracnose_risk': {}
        }
        
        # Ajouter les données satellite si disponibles
        if satellite_results and 'error' not in satellite_results:
            combined['satellite_data'] = {
                'ndvi_mean': satellite_results.get('ndvi_mean'),
                'ndvi_min': satellite_results.get('ndvi_min'),
                'ndvi_max': satellite_results.get('ndvi_max'),
                'ndwi_mean': satellite_results.get('ndwi_mean'),
                'health_status': satellite_results.get('health_status', 'unknown')
            }
            
            # Ajouter le risque d'anthracnose basé sur satellite
            combined['satellite_risk'] = {
                'score': satellite_results.get('anthracnose_risk_score', 0),
                'level': satellite_results.get('anthracnose_risk_level', 'INCONNU')
            }
        
        # Ajouter les données météo si disponibles
        if weather_data and 'summary' in weather_data:
            combined['weather_data'] = weather_data['summary']
            combined['weather_risk'] = weather_data.get('anthracnose_risk', {})
        
        # Calculer le score de risque global en combinant satellite et météo
        satellite_score = satellite_results.get('anthracnose_risk_score', 0.2) if satellite_results and 'error' not in satellite_results else 0.2
        weather_risk_pct = weather_data.get('anthracnose_risk', {}).get('risk_percentage', 20) if weather_data else 20
        weather_score = weather_risk_pct / 100
        
        # Pondération: 60% satellite (NDVI/NDWI), 40% météo
        # Cette pondération peut être ajustée selon les résultats des tests
        combined_score = (satellite_score * 0.6) + (weather_score * 0.4)
        
        # Déterminer le niveau de risque global
        risk_level = 'FAIBLE'
        if combined_score > 0.7:
            risk_level = 'ÉLEVÉ'
        elif combined_score > 0.4:
            risk_level = 'MOYEN'
        
        combined['anthracnose_risk'] = {
            'score': round(combined_score, 2),
            'level': risk_level,
            'satellite_contribution': round(satellite_score * 0.6 / combined_score * 100 if combined_score > 0 else 60, 1),
            'weather_contribution': round(weather_score * 0.4 / combined_score * 100 if combined_score > 0 else 40, 1)
        }
        
        return combined
    
    def _generate_recommendations(self, combined_results, satellite_results, weather_data):
        """
        Génère des recommandations basées sur les analyses combinées.
        
        Args:
            combined_results: Résultats combinés
            satellite_results: Résultats de l'analyse satellite
            weather_data: Données météorologiques
            
        Returns:
            Dictionnaire avec recommandations
        """
        risk_level = combined_results.get('anthracnose_risk', {}).get('level', 'INCONNU')
        
        # Récupérer les conditions météorologiques
        favorable_days = weather_data.get('anthracnose_risk', {}).get('consecutive_favorable_days', 0) if weather_data else 0
        
        # Récupérer l'état de santé basé sur NDVI/NDWI
        health_status = combined_results.get('satellite_data', {}).get('health_status', 'unknown')
        
        # Générer des recommandations en fonction du niveau de risque
        if risk_level == 'ÉLEVÉ':
            action = ("ALERTE - RISQUE ÉLEVÉ : Inspectez immédiatement votre plantation d'anacarde. "
                     f"Les conditions météorologiques récentes ont été favorables à l'anthracnose pendant {favorable_days} jours consécutifs "
                     "et les indices de végétation montrent des signes de stress. "
                     "\n\nActions recommandées:\n"
                     "1. Appliquez un traitement fongicide préventif dès que possible\n"
                     "2. Améliorez l'aération des arbres en taillant les branches encombrées\n"
                     "3. Enlevez et détruisez toutes les parties infectées (feuilles, fruits)\n"
                     "4. Prenez des photos des feuilles et téléchargez-les dans l'application pour une analyse détaillée")
                     
        elif risk_level == 'MOYEN':
            action = ("VIGILANCE - RISQUE MOYEN : Votre plantation d'anacarde présente un risque modéré d'anthracnose. "
                     f"Les conditions satellitaires et météorologiques indiquent une situation à surveiller de près. "
                     "\n\nActions recommandées:\n"
                     "1. Surveillez l'apparition de taches noires ou brunes sur les feuilles et les fruits\n"
                     "2. Améliorez l'aération des arbres pour réduire l'humidité ambiante\n"
                     "3. Préparez-vous à appliquer un traitement si les conditions météo deviennent plus favorables à la maladie\n"
                     "4. Inspectez votre plantation tous les 2-3 jours")
                     
        else:  # FAIBLE
            action = ("RISQUE FAIBLE : Votre plantation d'anacarde présente actuellement un faible risque d'anthracnose. "
                     "Les conditions ne sont pas particulièrement favorables au développement de la maladie. "
                     "\n\nActions recommandées:\n"
                     "1. Continuez les pratiques agricoles normales\n"
                     "2. Maintenez une surveillance de routine\n"
                     "3. Profitez de cette période à faible risque pour effectuer des travaux préventifs\n"
                     "4. Consultez l'application dans quelques jours pour une mise à jour du risque")
        
        # Recommandations spécifiques basées sur les indicateurs
        specific_recommendations = []
        
        # Recommandations basées sur NDVI
        ndvi_mean = combined_results.get('satellite_data', {}).get('ndvi_mean', 0.5)
        if ndvi_mean < 0.3:
            specific_recommendations.append("ALERTE NDVI TRÈS BAS: Les arbres montrent des signes de stress sévère. Vérifiez immédiatement l'irrigation et la présence de maladies avancées.")
        elif ndvi_mean < 0.5:
            specific_recommendations.append("NDVI BAS: Les arbres présentent des signes de stress modéré. Vérifiez l'irrigation et surveillez l'apparition de maladies.")
        
        # Recommandations basées sur NDWI
        ndwi_mean = combined_results.get('satellite_data', {}).get('ndwi_mean', 0)
        if ndwi_mean > 0.3:
            specific_recommendations.append("NDWI ÉLEVÉ: Humidité excessive détectée, condition favorable au développement de l'anthracnose. Améliorez le drainage et l'aération des arbres.")
        elif ndwi_mean < 0:
            specific_recommendations.append("NDWI BAS: Stress hydrique potentiel détecté. Évaluez les besoins en irrigation.")
        
        # Recommandations basées sur les prévisions météo
        if favorable_days >= 3:
            specific_recommendations.append(f"ALERTE MÉTÉO: {favorable_days} jours consécutifs de conditions favorables à l'anthracnose détectés. Soyez particulièrement vigilant après des périodes de pluie suivies de chaleur.")
        
        return {
            'risk_level': risk_level,
            'main_recommendation': action,
            'specific_recommendations': specific_recommendations,
            'next_steps': "Pour une analyse plus précise, prenez des photos des feuilles et des fruits et téléchargez-les via l'application."
        }
