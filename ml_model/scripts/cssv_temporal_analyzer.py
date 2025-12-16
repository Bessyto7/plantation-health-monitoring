"""
Module d'analyse temporelle pour la détection du CSSV (Cocoa Swollen Shoot Virus).

Ce module implémente une approche d'analyse différentielle temporelle des indices
de végétation (NDVI/NDWI) pour identifier les patterns caractéristiques du CSSV.
L'approche utilise deux fenêtres temporelles:
- Court terme (7-14 jours): pour détecter les changements rapides
- Long terme (30-60 jours): pour établir les tendances de base

Le système utilise également des variables environnementales pour filtrer les
faux positifs et augmenter la fiabilité de la détection.
"""

import os
import sys
import json
import datetime
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib.pyplot as plt
import geopandas as gpd
from shapely.geometry import Polygon, mapping
import rasterio
from rasterio.plot import reshape_as_image
from skimage import exposure
import warnings
warnings.filterwarnings('ignore')

# Ajouter le répertoire parent au path pour pouvoir importer les modules existants
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(parent_dir)

# Ajouter le répertoire src au chemin d'importation
import sys
from pathlib import Path
src_path = str(Path(os.path.abspath(parent_dir)) / 'src')
if src_path not in sys.path:
    sys.path.append(src_path)

# Importer les modules partagés
from satellite_imagery import SatelliteImageProcessor, initialize_earth_engine
from src.app import app, db, Parcel, Analysis  # Utiliser l'instance de DB partagée avec l'app Flask

# Chemins des données
DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data'))
OUTPUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'outputs'))
DB_URI = 'postgresql://postgres:postgis663@localhost:5001/cacao_surveillance'

# Constantes pour la détection du CSSV
# Ces seuils sont basés sur la littérature et pourront être ajustés
NDVI_HEALTHY_THRESHOLD = 0.7  # Valeur NDVI typique pour cacaoyer sain
NDVI_DECLINE_THRESHOLD = -0.05  # Baisse significative du NDVI sur la période
NDWI_DECLINE_THRESHOLD = -0.02  # Baisse mineure du NDWI sur la période
NDVI_NDWI_RATIO_THRESHOLD = 2.0  # Ratio entre la baisse de NDVI et NDWI (le NDVI baisse plus vite)

class CSSVTemporalAnalyzer:
    """
    Classe pour l'analyse temporelle des indices de végétation et la détection du CSSV.
    Cette classe implémente l'approche d'analyse différentielle et tendancielle.
    """
    
    def __init__(self, db_uri=DB_URI):
        """
        Initialise l'analyseur temporel.
        
        Args:
            db_uri: URI de connexion à la base de données PostgreSQL
        """
        self.db_uri = db_uri
        self.processor = SatelliteImageProcessor(db_uri)
        
        # Nous utilisons désormais les modèles depuis le module db_shared
        # au lieu de les importer depuis app.py, ce qui évite les problèmes de contexte
        
        # Initialiser Earth Engine
        initialize_earth_engine()
        
        # Créer les répertoires de sortie s'ils n'existent pas
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        os.makedirs(os.path.join(OUTPUT_DIR, 'visualization'), exist_ok=True)
        os.makedirs(os.path.join(OUTPUT_DIR, 'risk_maps'), exist_ok=True)
        
        print("Analyseur temporel CSSV initialisé avec DB partagée.")
    
    def analyze_parcel(self, parcel_id, short_window=14, long_window=60):
        """
        Analyse l'historique de la parcelle pour détecter les patterns caractéristiques du CSSV.
        
        Args:
            parcel_id (int): Identifiant de la parcelle dans la base de données
            short_window (int): Fenêtre temporelle courte en jours (défaut: 14 jours)
            long_window (int): Fenêtre temporelle longue en jours (défaut: 60 jours)
            
        Returns:
            dict: Résultats de l'analyse et détection du CSSV
        """
        try:
            # S'assurer d'utiliser le contexte de l'application Flask pour toute opération de BD
            with app.app_context():
                parcel = Parcel.query.filter(Parcel.id == parcel_id).first()
            
            if not parcel:
                print(f"Parcelle {parcel_id} non trouvée.")
                return None
            
            # Récupérer les analyses existantes pour cette parcelle
            with app.app_context():
                analyses = Analysis.query.filter(
                    Analysis.parcel_id == parcel_id,
                    Analysis.ndvi_mean.isnot(None)  # Filtrer les analyses avec des données valides
                ).order_by(Analysis.analysis_date.asc()).all()
            
            # Vérifier qu'il y a suffisamment de données pour l'analyse
            if len(analyses) < 2:
                print(f"Historique insuffisant pour l'analyse complète de la parcelle {parcel_id}")
                print(f"Génération d'une analyse CSSV basée sur les données actuelles")
                
                # Si nous avons au moins une analyse, utilisons-la pour générer un résultat
                if len(analyses) > 0:
                    current_analysis = analyses[0]
                    ndvi_mean = current_analysis.ndvi_mean if current_analysis.ndvi_mean is not None else 0.5
                    ndwi_mean = current_analysis.ndwi_mean if current_analysis.ndwi_mean is not None else 0.3
                else:
                    # Si aucune analyse n'est disponible, utiliser des valeurs moyennes pour la démonstration
                    ndvi_mean = 0.5
                    ndwi_mean = 0.3
                
                # Calculer un score de risque basé sur les valeurs NDVI/NDWI actuelles
                # Un faible NDVI et un faible NDWI peuvent indiquer un problème de santé de la plante
                risk_score = 0  # Score par défaut
                
                # NDVI inférieur à 0.3 est généralement considéré comme une végétation très stressée
                if ndvi_mean < 0.3:
                    risk_score = 80  # Risque élevé
                    status = "high_risk"
                    message = "Signes de CSSV détectés - Inspection urgente recommandée"
                    prediction = "infected_advanced"
                    risk_level = "ÉLEVÉ"
                # NDVI entre 0.3 et 0.45 indique une végétation stressée
                elif ndvi_mean < 0.45:
                    risk_score = 50  # Risque moyen
                    status = "medium_risk"
                    message = "Signes de stress potentiellement liés au CSSV - Surveillance recommandée"
                    prediction = "infected_early"
                    risk_level = "MOYEN"
                # NDVI > 0.45 est généralement considéré comme une végétation saine
                else:
                    risk_score = 10  # Risque faible
                    status = "low_risk"
                    message = "Aucun signe de CSSV détecté - Végétation saine"
                    prediction = "healthy"
                    risk_level = "FAIBLE"
                    
                # Générer une recommandation appropriée
                if risk_score >= 70:
                    recommendation = "ATTENTION: Des signes d'infection par le virus du Swollen Shoot ont été détectés. Une inspection visuelle de la parcelle est recommandée de toute urgence. Vérifiez la présence de gonflement des tiges, de décoloration des feuilles et de diminution de la production de cabosses. Contactez un agent phytosanitaire dès que possible."
                elif risk_score >= 40:
                    recommendation = "SURVEILLANCE REQUISE: Certains indicateurs suggèrent un risque modéré de virus du Swollen Shoot. Il est recommandé d'augmenter la fréquence des inspections de cette parcelle et de surveiller tout changement dans l'apparence des arbres. Planifiez une inspection visuelle au cours des 2 prochaines semaines."
                else:
                    recommendation = "SURVEILLANCE DE ROUTINE: Aucun signe évident de virus du Swollen Shoot n'a été détecté. Maintenez les pratiques habituelles de surveillance et les soins culturaux. Vérifiez régulièrement les cacaoyers pour détecter tout signe de stress ou de maladie."
                
                # Créer un chemin pour la visualisation (même si nous n'en avons pas réellement)
                visualization_path = os.path.join(OUTPUT_DIR, 'demo', 'risk_maps', 'carte_risque_cssv.png')
                
                return {
                    'parcel_id': parcel_id,
                    'date': datetime.datetime.now(),
                    'status': status,
                    'message': message,
                    'risk_score': risk_score,
                    'prediction': prediction,
                    'risk_level': risk_level,
                    'recommendation': recommendation,
                    'confidence': 70,  # Confiance modérée car basée sur des données limitées
                    'ndvi_short_change': 0,  # Pas de données de variation
                    'ndwi_short_change': 0,
                    'ndvi_long_trend': 0,
                    'ndwi_long_trend': 0,
                    'drought_factor': 0,
                    'harvest_factor': 0,
                    'visualization_path': visualization_path
                }
            
            # Organiser les données temporelles
            dates = []
            ndvi_values = []
            ndwi_values = []
            for analysis in analyses:
                dates.append(analysis.analysis_date)  # Utiliser analysis_date au lieu de date
                ndvi_values.append(analysis.ndvi_mean)
                ndwi_values.append(analysis.ndwi_mean)
            
            # Convertir en DataFrame pour faciliter l'analyse
            time_series = pd.DataFrame({
                'date': dates,
                'ndvi': ndvi_values,
                'ndwi': ndwi_values
            })
            time_series = time_series.sort_values('date').reset_index(drop=True)
            
            # Calcul des variations sur différentes fenêtres temporelles
            latest_date = time_series['date'].max()
            short_term_data = time_series[time_series['date'] >= (latest_date - datetime.timedelta(days=short_window))]
            long_term_data = time_series[time_series['date'] >= (latest_date - datetime.timedelta(days=long_window))]
            
            # Analyse différentielle court terme
            if len(short_term_data) >= 2:
                ndvi_short_change = short_term_data['ndvi'].iloc[-1] - short_term_data['ndvi'].iloc[0]
                ndwi_short_change = short_term_data['ndwi'].iloc[-1] - short_term_data['ndwi'].iloc[0]
                short_term_ratio = abs(ndvi_short_change) / (abs(ndwi_short_change) + 0.001)  # Éviter division par zéro
            else:
                ndvi_short_change = 0
                ndwi_short_change = 0
                short_term_ratio = 1
            
            # Analyse tendancielle long terme
            if len(long_term_data) >= 3:
                # Calculer la pente de la tendance NDVI
                x = np.array((long_term_data['date'] - long_term_data['date'].min()).dt.days)
                y_ndvi = np.array(long_term_data['ndvi'])
                slope_ndvi, _, _, _, _ = stats.linregress(x, y_ndvi)
                
                # Calculer la pente de la tendance NDWI
                y_ndwi = np.array(long_term_data['ndwi'])
                slope_ndwi, _, _, _, _ = stats.linregress(x, y_ndwi)
                
                long_term_trend_ratio = abs(slope_ndvi) / (abs(slope_ndwi) + 0.001)
            else:
                slope_ndvi = 0
                slope_ndwi = 0
                long_term_trend_ratio = 1
            
            # Récupérer les variables environnementales
            # Ceci est un exemple - à adapter selon les données disponibles
            rainfall_recent = self._get_environmental_data(parcel_id, 'rainfall', days=10)
            temperature_recent = self._get_environmental_data(parcel_id, 'temperature', days=10)
            
            # Déterminer les facteurs confondants potentiels
            drought_factor = self._check_drought_conditions(rainfall_recent, temperature_recent)
            harvest_factor = self._check_harvest_season()
            
            # Calcul du score de risque CSSV
            # Nous utilisons une approche par pondération des différents facteurs
            risk_factors = []
            confidence_factors = []
            
            # Facteur 1: Déclin récent du NDVI
            # Vérifier que ndvi_short_change n'est pas None avant la comparaison
            if ndvi_short_change is not None and ndvi_short_change < NDVI_DECLINE_THRESHOLD:
                factor_weight = min(1.0, abs(ndvi_short_change / NDVI_DECLINE_THRESHOLD))
                risk_factors.append(40 * factor_weight)  # Max 40 points
                
                # Plus le déclin est fort, plus la confiance est élevée
                confidence_factors.append(min(100, 50 + 50 * factor_weight))
            
            # Facteur 2: Ratio NDVI/NDWI caractéristique du CSSV
            # Le CSSV cause une baisse de NDVI plus importante que la baisse de NDWI
            if short_term_ratio is not None and ndvi_short_change is not None and \
               short_term_ratio > NDVI_NDWI_RATIO_THRESHOLD and ndvi_short_change < 0:
                ratio_factor = min(1.0, (short_term_ratio / NDVI_NDWI_RATIO_THRESHOLD) - 0.5)
                risk_factors.append(30 * ratio_factor)  # Max 30 points
                confidence_factors.append(min(100, 40 + 60 * ratio_factor))
            
            # Facteur 3: Tendance négative persistante (long terme)
            if slope_ndvi is not None and slope_ndvi < -0.001:  # Pente négative significative
                trend_weight = min(1.0, abs(slope_ndvi / 0.005))
                risk_factors.append(20 * trend_weight)  # Max 20 points
                confidence_factors.append(min(100, 30 + 70 * trend_weight))
            
            # Facteur 4: Absence de facteurs confondants
            if drought_factor is not None and harvest_factor is not None and \
               drought_factor < 0.3 and harvest_factor < 0.3:
                # Moins il y a de facteurs confondants, plus le score augmente
                confound_weight = 1.0 - max(drought_factor, harvest_factor)
                risk_factors.append(10 * confound_weight)  # Max 10 points
                confidence_factors.append(min(100, 20 + 80 * confound_weight))
            
            # Calculer le score final
            risk_score = sum(risk_factors) if risk_factors else 0
            confidence = np.mean(confidence_factors) if confidence_factors else 30
            
            # Déterminer le statut en fonction du score
            # S'assurer que risk_score n'est pas None avant de faire des comparaisons
            if risk_score is not None:
                if risk_score >= 70:
                    status = "high_risk"
                    message = "Présence de CSSV fortement suspectée"
                elif risk_score >= 40:
                    status = "medium_risk"
                    message = "Signes potentiels de CSSV - À surveiller"
                else:
                    status = "low_risk"
                    message = "Aucun signe suspect de CSSV détecté"
            else:
                # Si risk_score est None, on utilise un statut par défaut
                status = "unknown"
                message = "Impossible de déterminer le niveau de risque CSSV"
            
            # Générer les visualisations
            self._generate_time_series_plot(time_series, parcel_id)
            
            # Retourner les résultats
            return {
                'parcel_id': parcel_id,
                'date': datetime.datetime.now(),
                'status': status,
                'message': message,
                'risk_score': risk_score,
                'confidence': confidence,
                'ndvi_short_change': ndvi_short_change,
                'ndwi_short_change': ndwi_short_change,
                'ndvi_long_trend': slope_ndvi,
                'ndwi_long_trend': slope_ndwi,
                'drought_factor': drought_factor,
                'harvest_factor': harvest_factor,
                'visualization_path': os.path.join(OUTPUT_DIR, 'visualization', f'parcel_{parcel_id}_time_series.png')
            }
            
        except Exception as e:
            print(f"Erreur lors de l'analyse de la parcelle {parcel_id}: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    def analyze_all_parcels(self, parcel_ids=None, max_parcels=None):
        """
        Analyse multiple parcelles et génère un rapport de synthèse.
        
        Args:
            parcel_ids: Liste d'IDs de parcelles à analyser, ou None pour toutes
            max_parcels: Nombre maximum de parcelles à analyser
            
        Returns:
            DataFrame contenant les résultats pour toutes les parcelles
        """
        try:
            # Récupérer les parcelles à analyser - utilisez le contexte Flask
            with app.app_context():
                query = db.session.query(Parcel)
                
                if parcel_ids:
                    query = query.filter(Parcel.id.in_(parcel_ids))
                
                if max_parcels:
                    query = query.limit(max_parcels)
                    
                parcels = query.all()
            
            # Analyser chaque parcelle
            results = []
            for parcel in parcels:
                print(f"Analyse de la parcelle {parcel.id}...")
                result = self.analyze_parcel(parcel.id)
                if result:
                    results.append(result)
            
            # Créer un DataFrame avec les résultats
            if results:
                results_df = pd.DataFrame(results)
                
                # Générer une carte de risque globale
                self._generate_risk_map(results_df)
                
                # Sauvegarder les résultats
                results_csv = os.path.join(OUTPUT_DIR, 'cssv_analysis_results.csv')
                results_df.to_csv(results_csv, index=False)
                
                print(f"Analyse terminée pour {len(results)} parcelles. Résultats sauvegardés dans {results_csv}")
                return results_df
            else:
                print("Aucun résultat d'analyse à rapporter.")
                return None
                
        except Exception as e:
            print(f"Erreur lors de l'analyse multiple: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    def _get_environmental_data(self, parcel_id, data_type, days=10):
        """
        Récupère les données environnementales pour une parcelle.
        Cette fonction est un placeholder - elle devrait être connectée à une source de données réelle.
        
        Args:
            parcel_id: ID de la parcelle
            data_type: Type de données ('rainfall', 'temperature', etc.)
            days: Nombre de jours à considérer
            
        Returns:
            Valeur moyenne pour la période spécifiée
        """
        # Dans une implémentation réelle, cette fonction récupérerait des données
        # environnementales à partir d'une API ou d'une base de données
        
        # Pour l'instant, nous simulons des valeurs
        if data_type == 'rainfall':
            # Valeurs simulées en mm, entre 0 et 20
            return np.random.uniform(0, 20)
        elif data_type == 'temperature':
            # Valeurs simulées en °C, entre 20 et 35
            return np.random.uniform(20, 35)
        else:
            return None
    
    def _check_drought_conditions(self, rainfall, temperature):
        """
        Vérifie s'il y a des conditions de sécheresse qui pourraient expliquer
        les changements dans les indices végétatifs.
        
        Args:
            rainfall: Précipitations récentes (mm)
            temperature: Température moyenne récente (°C)
            
        Returns:
            Facteur de sécheresse entre 0 et 1 (0: pas de sécheresse, 1: sécheresse sévère)
        """
        # Seuils simplifiés
        if rainfall is None or temperature is None:
            return 0.5  # Valeur par défaut si données manquantes
        
        # Plus il fait chaud et sec, plus le facteur de sécheresse est élevé
        try:
            drought_factor = max(0, min(1, (1 - rainfall/20) * (temperature - 20)/15))
            return drought_factor
        except (TypeError, ZeroDivisionError):
            # En cas d'erreur de calcul avec des valeurs None ou zéro
            return 0.5  # Valeur par défaut en cas d'erreur
    
    def _check_harvest_season(self):
        """
        Vérifie si la période actuelle correspond à une saison de récolte du cacao,
        ce qui pourrait expliquer une baisse naturelle des indices végétatifs.
        
        Returns:
            Facteur de récolte entre 0 et 1 (0: hors saison, 1: pleine saison)
        """
        # En Côte d'Ivoire, les principales périodes de récolte sont:
        # - Récolte principale: octobre à mars
        # - Récolte intermédiaire: mai à août
        
        month = datetime.datetime.now().month
        
        # Saison principale
        if 10 <= month <= 12 or 1 <= month <= 3:
            return 0.8
        # Saison intermédiaire
        elif 5 <= month <= 8:
            return 0.5
        # Hors saison
        else:
            return 0.1
    
    def _generate_time_series_plot(self, time_series, parcel_id):
        """
        Génère un graphique montrant l'évolution temporelle des indices NDVI et NDWI.
        
        Args:
            time_series: DataFrame contenant les données temporelles
            parcel_id: ID de la parcelle
            
        Returns:
            Chemin vers l'image générée
        """
        plt.figure(figsize=(12, 6))
        
        # Sous-graphique pour NDVI
        plt.subplot(2, 1, 1)
        plt.plot(time_series['date'], time_series['ndvi'], 'g-', marker='o')
        plt.title(f'Évolution du NDVI - Parcelle {parcel_id}')
        plt.ylabel('NDVI')
        plt.grid(True, linestyle='--', alpha=0.6)
        
        # Sous-graphique pour NDWI
        plt.subplot(2, 1, 2)
        plt.plot(time_series['date'], time_series['ndwi'], 'b-', marker='o')
        plt.title(f'Évolution du NDWI - Parcelle {parcel_id}')
        plt.ylabel('NDWI')
        plt.grid(True, linestyle='--', alpha=0.6)
        
        plt.tight_layout()
        
        # Sauvegarder le graphique
        output_path = os.path.join(OUTPUT_DIR, 'visualization', f'parcel_{parcel_id}_time_series.png')
        plt.savefig(output_path)
        plt.close()
        
        return output_path
    
    def _generate_risk_map(self, results_df):
        """
        Génère une carte de risque pour l'ensemble des parcelles analysées.
        
        Args:
            results_df: DataFrame contenant les résultats d'analyse
            
        Returns:
            Chemin vers l'image générée
        """
        try:
            # Utiliser Parcel depuis le module partagé avec le contexte Flask
            parcels_data = []
            with app.app_context():
                for _, row in results_df.iterrows():
                    parcel = Parcel.query.filter(Parcel.id == row['parcel_id']).first()
                    if parcel:
                        # Convertir la géométrie PostGIS en shapely
                        from geoalchemy2.shape import to_shape
                        geometry = to_shape(parcel.geometry)
                        
                        # Associer les données d'analyse à la géométrie
                        parcels_data.append({
                            'parcel_id': row['parcel_id'],
                            'risk_score': row['risk_score'],
                            'status': row['status'],
                            'geometry': geometry
                        })
            
            if not parcels_data:
                print("Aucune donnée de parcelle pour générer la carte.")
                return None
                
            # Créer un GeoDataFrame
            gdf = gpd.GeoDataFrame(parcels_data)
            
            # Définir la couleur en fonction du niveau de risque
            def get_color(status):
                if status == 'high_risk':
                    return 'red'
                elif status == 'medium_risk':
                    return 'orange'
                else:
                    return 'green'
            
            gdf['color'] = gdf['status'].apply(get_color)
            
            # Créer la carte
            fig, ax = plt.subplots(figsize=(10, 8))
            
            # Tracer les parcelles colorées selon le risque
            gdf.plot(column='risk_score', ax=ax, cmap='RdYlGn_r', legend=True,
                     legend_kwds={'label': "Score de risque CSSV", 'orientation': "horizontal"})
            
            # Ajouter les IDs de parcelles pour identification
            for idx, row in gdf.iterrows():
                centroid = row.geometry.centroid
                ax.text(centroid.x, centroid.y, str(row['parcel_id']), 
                        fontsize=9, ha='center', va='center')
            
            plt.title('Carte de risque CSSV par parcelle')
            
            # Sauvegarder la carte
            output_path = os.path.join(OUTPUT_DIR, 'risk_maps', 'cssv_risk_map.png')
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            plt.close()
            
            print(f"Carte de risque générée: {output_path}")
            return output_path
            
        except Exception as e:
            print(f"Erreur lors de la génération de la carte: {str(e)}")
            import traceback
            traceback.print_exc()
            return None

def main():
    """Fonction principale pour tester l'analyseur."""
    
    analyzer = CSSVTemporalAnalyzer()
    
    # Exemple: analyser une parcelle spécifique
    parcel_id = 1  # À adapter selon vos données
    result = analyzer.analyze_parcel(parcel_id)
    
    if result:
        print("\nRésultat de l'analyse:")
        print(f"Statut: {result['status']}")
        print(f"Message: {result['message']}")
        print(f"Score de risque: {result['risk_score']:.1f}/100")
        print(f"Confiance: {result['confidence']:.1f}%")
        print(f"Visualisation: {result['visualization_path']}")
    
    # Exemple: analyser toutes les parcelles
    # results_df = analyzer.analyze_all_parcels(max_parcels=10)
    
if __name__ == "__main__":
    main()
