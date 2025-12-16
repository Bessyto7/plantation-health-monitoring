"""
API pour l'analyse temporelle des parcelles d'anacardier pour la détection de l'anthracnose.
"""
from flask import Blueprint, jsonify, request, current_app
from werkzeug.exceptions import BadRequest

from anacarde.utils.temporal_analysis import TemporalAnalysisProcessor

def create_temporal_analysis_blueprint(db):
    """
    Crée un Blueprint Flask pour l'API d'analyse temporelle.
    
    Args:
        db: Instance de base de données SQLAlchemy
    
    Returns:
        Blueprint Flask configuré
    """
    print("##########################################")
    print("# Enregistrement de l'API d'analyse temporelle #")
    print("##########################################")
    temporal_analysis_bp = Blueprint('temporal_analysis', __name__)
    
    @temporal_analysis_bp.route('/api/temporal-analysis', methods=['POST'])
    def analyze_temporal():
        """
        Endpoint pour l'analyse temporelle d'une parcelle sur une période définie.
        
        Requête JSON attendue:
        {
            "parcel_id": 123,
            "start_date": "2023-01-01",
            "end_date": "2023-02-15"
        }
        
        Returns:
            Résultat de l'analyse temporelle au format JSON
        """
        try:
            # Extraire les données de la requête
            data = request.get_json()
            if not data:
                return jsonify({
                    'success': False,
                    'error': 'Données JSON manquantes'
                }), 400
            
            # Valider les paramètres requis
            required_params = ['parcel_id', 'start_date', 'end_date']
            missing_params = [param for param in required_params if param not in data]
            
            if missing_params:
                return jsonify({
                    'success': False,
                    'error': f'Paramètres manquants: {", ".join(missing_params)}'
                }), 400
            
            parcel_id = data['parcel_id']
            start_date = data['start_date']
            end_date = data['end_date']
            
            # Utiliser un polygone de démonstration pour le test
            # Cela évite d'avoir besoin d'accéder à la base de données
            print(f"Analyse temporelle demandée pour la parcelle {parcel_id} du {start_date} au {end_date}")
            
            # Utiliser un polygone de démo pour les tests (carré en Côte d'Ivoire)
            parcel_geometry = {
                'type': 'Polygon',
                'coordinates': [
                    [
                        [-5.5, 7.5],
                        [-5.5, 7.6],
                        [-5.4, 7.6],
                        [-5.4, 7.5],
                        [-5.5, 7.5]
                    ]
                ]
            }
            
            # Initialiser le processeur d'analyse temporelle
            processor = TemporalAnalysisProcessor()
            
            # Lancer l'analyse temporelle
            result = processor.analyze_temporal_sequence(
                parcel_id=parcel_id,
                parcel_geometry=parcel_geometry,
                start_date=start_date,
                end_date=end_date
            )
            
            print(f"Résultat de l'analyse temporelle: {result['success']}")
            return jsonify(result)
            
        except Exception as e:
            current_app.logger.error(f"Erreur lors de l'analyse temporelle: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'Erreur interne: {str(e)}'
            }), 500
    
    return temporal_analysis_bp
