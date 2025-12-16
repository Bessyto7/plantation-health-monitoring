"""
API pour le système d'alerte précoce de détection de l'anthracnose sur l'anacarde.
Expose des endpoints pour l'analyse des risques et la gestion des alertes.
"""

from flask import Blueprint, jsonify, request, current_app
from datetime import datetime, timedelta
import os
import json
import traceback

# Import du système d'alerte précoce
from anacarde.utils.early_warning_system import EarlyWarningSystem


def create_early_warning_blueprint(db):
    """
    Crée un Blueprint Flask pour le système d'alerte précoce.
    
    Args:
        db: Objet base de données SQLAlchemy
        
    Returns:
        Blueprint: Blueprint Flask configuré avec les routes pour le système d'alerte
    """
    early_warning_bp = Blueprint('early_warning', __name__)
    
    # Initialiser le système d'alerte précoce
    # Par défaut, nous n'utilisons pas de modèle ML pour commencer
    early_warning_system = EarlyWarningSystem(db_session=db.session, use_ml_model=False)
    
    @early_warning_bp.route('/api/anacarde/parcels/<int:parcel_id>/risk_analysis', methods=['POST'])
    def analyze_parcel_risk(parcel_id):
        """
        Analyse le risque d'anthracnose pour une parcelle spécifique.
        Utilise les dernières données satellites et météorologiques disponibles.
        """
        try:
            # Récupérer les données facultatives de la requête
            data = request.json or {}
            
            # Vérifier si l'utilisateur a fourni ses propres données de végétation/météo
            vegetation_data = data.get('vegetation_data')
            weather_data = data.get('weather_data')
            
            # Effectuer l'analyse
            result = early_warning_system.analyze_parcel(
                parcel_id, 
                vegetation_data=vegetation_data,
                weather_data=weather_data
            )
            
            # Ajouter la date d'analyse
            result['analysis_date'] = datetime.now().isoformat()
            
            # Si l'analyse a réussi, enregistrer les résultats dans la base de données
            if 'risk_level' in result and db.session:
                try:
                    # Récupérer ou créer une entrée d'analyse pour cette parcelle
                    from anacarde.models.database import AnacardeAnalysis
                    analysis = AnacardeAnalysis.query.filter_by(parcel_id=parcel_id).first()
                    
                    if not analysis:
                        analysis = AnacardeAnalysis(parcel_id=parcel_id)
                        db.session.add(analysis)
                    
                    # Mettre à jour avec les nouveaux résultats de risque
                    analysis.analysis_date = datetime.now()
                    analysis.anthracnose_risk_level = result['risk_level']
                    analysis.anthracnose_risk_score = result['risk_percentage'] / 100.0
                    analysis.recommendation = result.get('recommendation', '')
                    
                    # Commit des modifications
                    db.session.commit()
                except Exception as e:
                    current_app.logger.error(f"Erreur lors de l'enregistrement des résultats de risque: {str(e)}")
                    traceback.print_exc()
            
            return jsonify({
                'status': 'success',
                'parcel_id': parcel_id,
                'risk_analysis': result
            })
            
        except Exception as e:
            current_app.logger.error(f"Erreur lors de l'analyse du risque pour la parcelle {parcel_id}: {str(e)}")
            traceback.print_exc()
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500
    
    @early_warning_bp.route('/api/anacarde/user/<int:user_id>/risk_summary', methods=['GET'])
    def get_risk_summary(user_id):
        """
        Retourne un résumé du risque pour toutes les parcelles d'un utilisateur.
        """
        try:
            # Analyser toutes les parcelles de l'utilisateur
            results = early_warning_system.analyze_all_parcels(user_id=user_id)
            
            return jsonify({
                'status': 'success',
                'user_id': user_id,
                'summary': results,
                'generation_date': datetime.now().isoformat()
            })
            
        except Exception as e:
            current_app.logger.error(f"Erreur lors de la génération du résumé de risque pour l'utilisateur {user_id}: {str(e)}")
            traceback.print_exc()
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500
    
    @early_warning_bp.route('/api/anacarde/user/<int:user_id>/alerts', methods=['GET'])
    def get_user_alerts(user_id):
        """
        Récupère les alertes actives pour un utilisateur.
        """
        try:
            # Récupérer les alertes de la base de données
            from sqlalchemy import text
            
            # Récupérer les alertes des 7 derniers jours
            alerts_query = text("""
                SELECT a.id, a.parcel_id, p.name as parcel_name, a.alert_date, 
                       a.risk_level, a.risk_percentage, a.message, a.is_read
                FROM anacarde_alerts a
                JOIN parcels p ON a.parcel_id = p.id
                WHERE p.user_id = :user_id
                  AND a.alert_date >= :start_date
                ORDER BY a.alert_date DESC
            """)
            
            start_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
            alerts_result = db.session.execute(
                alerts_query, 
                {"user_id": user_id, "start_date": start_date}
            ).fetchall()
            
            # Convertir en liste de dictionnaires
            alerts = []
            for alert in alerts_result:
                alerts.append({
                    'id': alert.id,
                    'parcel_id': alert.parcel_id,
                    'parcel_name': alert.parcel_name,
                    'alert_date': alert.alert_date.isoformat() if alert.alert_date else None,
                    'risk_level': alert.risk_level,
                    'risk_percentage': alert.risk_percentage,
                    'message': alert.message,
                    'is_read': bool(alert.is_read)
                })
            
            return jsonify({
                'status': 'success',
                'user_id': user_id,
                'alerts_count': len(alerts),
                'alerts': alerts
            })
            
        except Exception as e:
            current_app.logger.error(f"Erreur lors de la récupération des alertes pour l'utilisateur {user_id}: {str(e)}")
            traceback.print_exc()
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500
    
    @early_warning_bp.route('/api/anacarde/alerts/<int:alert_id>/mark_read', methods=['POST'])
    def mark_alert_read(alert_id):
        """
        Marque une alerte comme lue.
        """
        try:
            # Mettre à jour le statut de l'alerte
            from sqlalchemy import text
            
            update_query = text("""
                UPDATE anacarde_alerts
                SET is_read = TRUE
                WHERE id = :alert_id
            """)
            
            db.session.execute(update_query, {"alert_id": alert_id})
            db.session.commit()
            
            return jsonify({
                'status': 'success',
                'message': 'Alerte marquée comme lue'
            })
            
        except Exception as e:
            current_app.logger.error(f"Erreur lors du marquage de l'alerte {alert_id} comme lue: {str(e)}")
            traceback.print_exc()
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500
    
    @early_warning_bp.route('/api/anacarde/parcels/batch_analyze', methods=['POST'])
    def batch_analyze_parcels():
        """
        Analyse par lot plusieurs parcelles.
        """
        try:
            # Récupérer les IDs des parcelles à analyser
            data = request.json or {}
            parcel_ids = data.get('parcel_ids', [])
            
            if not parcel_ids:
                return jsonify({
                    'status': 'error',
                    'message': 'Aucune parcelle spécifiée'
                }), 400
            
            results = {}
            for parcel_id in parcel_ids:
                try:
                    # Analyser chaque parcelle
                    parcel_result = early_warning_system.analyze_parcel(parcel_id)
                    results[str(parcel_id)] = parcel_result
                except Exception as e:
                    results[str(parcel_id)] = {
                        'status': 'error',
                        'message': str(e)
                    }
            
            return jsonify({
                'status': 'success',
                'results': results,
                'parcels_count': len(results),
                'analysis_date': datetime.now().isoformat()
            })
            
        except Exception as e:
            current_app.logger.error(f"Erreur lors de l'analyse par lot des parcelles: {str(e)}")
            traceback.print_exc()
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500
    
    return early_warning_bp
