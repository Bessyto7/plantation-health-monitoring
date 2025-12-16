"""
Routes API pour les fonctionnalités d'analyse de l'anthracnose sur anacardier.
Ce module définit les points d'entrée API qui seront intégrés à l'application Flask existante.
"""

from flask import Blueprint, jsonify, request, current_app
import json
import os
from datetime import datetime
import traceback

# Import du module d'analyse d'anacarde
from anacarde.utils.analyzer import AnacardeAnalyzer
from anacarde.utils.satellite_imagery import AnacardeSatelliteProcessor
from anacarde.utils.weather_data import WeatherDataManager

# Création du Blueprint pour les routes d'anacarde
anacarde_bp = Blueprint('anacarde', __name__, url_prefix='/api/anacarde')

# Initialisation de l'analyseur
analyzer = AnacardeAnalyzer()

@anacarde_bp.route('/health', methods=['GET'])
def health_check():
    """Point d'entrée simple pour vérifier que le module est fonctionnel."""
    return jsonify({
        'status': 'ok',
        'module': 'anacarde_api',
        'timestamp': datetime.now().isoformat()
    })

@anacarde_bp.route('/analyze_parcel/<int:parcel_id>', methods=['POST'])
def analyze_parcel(parcel_id):
    """
    Analyse une parcelle d'anacarde pour détecter le risque d'anthracnose.
    
    Params JSON attendus:
    - geometry: GeoJSON de la parcelle
    - start_date: (optionnel) Date de début au format YYYY-MM-DD
    - end_date: (optionnel) Date de fin au format YYYY-MM-DD
    
    Returns:
        Résultats de l'analyse
    """
    try:
        # Extraire les données de la requête
        data = request.json
        if not data or 'geometry' not in data:
            return jsonify({'error': 'La géométrie de la parcelle est obligatoire'}), 400
            
        geometry = data['geometry']
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        
        # Effectuer l'analyse
        results = analyzer.analyze_parcel(parcel_id, geometry, start_date, end_date)
        
        # Si une erreur est survenue
        if 'error' in results:
            return jsonify({
                'status': 'error',
                'error': results['error'],
                'parcel_id': parcel_id
            }), 500
            
        # Reformater les résultats pour l'API
        api_results = {
            'status': 'success',
            'parcel_id': parcel_id,
            'analysis_date': results['metadata']['analysis_date'],
            'anthracnose_risk': {
                'score': results['anthracnose_risk']['score'],
                'level': results['anthracnose_risk']['level'],
                'satellite_contribution': results['anthracnose_risk']['satellite_contribution'],
                'weather_contribution': results['anthracnose_risk']['weather_contribution']
            },
            'recommendations': results['recommendations'],
            'satellite_data': results['satellite_data'],
            'weather_summary': results['weather_data'],
            'weather_chart_url': f"/static/anacarde/charts/{os.path.basename(results['weather_chart_path'])}" if 'weather_chart_path' in results else None
        }
        
        # Stocker les résultats dans la base de données (à implémenter)
        # TODO: Implémenter _save_analysis_results
        
        return jsonify(api_results)
        
    except Exception as e:
        current_app.logger.error(f"Erreur lors de l'analyse de la parcelle: {str(e)}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({
            'status': 'error',
            'error': f"Une erreur inattendue est survenue: {str(e)}",
            'parcel_id': parcel_id
        }), 500

@anacarde_bp.route('/weather/<float:lat>/<float:lon>', methods=['GET'])
def get_weather_data(lat, lon):
    """
    Récupère les données météorologiques pour un point géographique.
    
    Args:
        lat: Latitude
        lon: Longitude
        
    Query params:
        start_date: (optionnel) Date de début au format YYYYMMDD
        end_date: (optionnel) Date de fin au format YYYYMMDD
        
    Returns:
        Données météorologiques
    """
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Initialiser le gestionnaire météo
        weather_manager = WeatherDataManager()
        
        # Récupérer les données
        weather_data = weather_manager.get_nasa_power_data(lat, lon, start_date, end_date)
        
        if not weather_data:
            return jsonify({
                'status': 'error',
                'error': 'Impossible de récupérer les données météorologiques'
            }), 500
            
        # Générer un graphique pour les conditions favorables
        chart_filename = f"weather_chart_{lat}_{lon}_{datetime.now().strftime('%Y%m%d%H%M%S')}.png"
        chart_path = os.path.join(current_app.static_folder, 'anacarde', 'charts', chart_filename)
        
        # S'assurer que le dossier existe
        os.makedirs(os.path.dirname(chart_path), exist_ok=True)
        
        weather_manager.generate_weather_risk_chart(weather_data, chart_path)
        
        # Ajouter l'URL du graphique à la réponse
        weather_data['chart_url'] = f"/static/anacarde/charts/{chart_filename}"
        
        return jsonify({
            'status': 'success',
            'data': weather_data
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur lors de la récupération des données météo: {str(e)}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({
            'status': 'error',
            'error': f"Une erreur inattendue est survenue: {str(e)}"
        }), 500

@anacarde_bp.route('/process_leaf_image', methods=['POST'])
def process_leaf_image():
    """
    Point d'entrée pour le traitement des images de feuilles d'anacardier.
    Cette fonctionnalité sera implémentée dans la Phase 3.
    
    Returns:
        Message d'erreur indiquant que la fonctionnalité n'est pas encore implémentée
    """
    return jsonify({
        'status': 'error',
        'error': 'Cette fonctionnalité sera disponible dans une version ultérieure (Phase 3)'
    }), 501

def register_anacarde_routes(app):
    """
    Enregistre les routes d'anacarde dans l'application Flask.
    
    Args:
        app: Instance de l'application Flask
    """
    # Créer le dossier statique pour les graphiques
    charts_dir = os.path.join(app.static_folder, 'anacarde', 'charts')
    os.makedirs(charts_dir, exist_ok=True)
    
    # Enregistrer le blueprint
    app.register_blueprint(anacarde_bp)
    
    # Ajouter les routes à la liste des routes disponibles
    @app.route('/api/routes', methods=['GET'])
    def list_routes():
        routes = []
        for rule in app.url_map.iter_rules():
            routes.append({
                'endpoint': rule.endpoint,
                'methods': list(rule.methods),
                'path': str(rule)
            })
        return jsonify(routes)
    
    print("Routes d'anacarde enregistrées avec succès.")
