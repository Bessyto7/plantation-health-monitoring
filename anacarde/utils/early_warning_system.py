"""
Système d'alerte précoce pour la détection des conditions favorables à l'anthracnose
dans les plantations d'anacarde basé sur les données satellitaires et météorologiques.
"""

import os
import pandas as pd
import numpy as np
import json
from datetime import datetime, timedelta
import logging

# Chemin relatif pour l'import du modèle d'analyse satellitaire
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models.satellite_environment_model import AnthracnoseRiskDetector


class EarlyWarningSystem:
    """
    Système d'alerte précoce pour la détection de l'anthracnose sur l'anacarde.
    Utilise des données satellitaires et météorologiques pour générer des alertes.
    """
    
    def __init__(self, db_session=None, use_ml_model=False, model_path=None):
        """
        Initialise le système d'alerte précoce.
        
        Args:
            db_session: Session de base de données SQLAlchemy
            use_ml_model (bool): Utiliser un modèle d'apprentissage automatique
            model_path (str): Chemin vers un modèle pré-entraîné
        """
        self.db_session = db_session
        self.risk_detector = AnthracnoseRiskDetector(use_ml_model=use_ml_model, model_path=model_path)
        
        # Configuration du logger
        self.logger = logging.getLogger('anthracnose_early_warning')
        self.logger.setLevel(logging.INFO)
        
        # S'assurer que le répertoire de logs existe
        log_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'output', 'logs')
        os.makedirs(log_dir, exist_ok=True)
        
        # Ajouter un handler pour fichier
        log_file = os.path.join(log_dir, 'early_warning.log')
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.INFO)
        
        # Définir le format
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        
        # Ajouter le handler au logger
        self.logger.addHandler(file_handler)
    
    def analyze_parcel(self, parcel_id, vegetation_data=None, weather_data=None):
        """
        Analyse une parcelle pour détecter les conditions favorables à l'anthracnose.
        
        Args:
            parcel_id (int): ID de la parcelle à analyser
            vegetation_data (dict): Données de végétation pré-calculées
            weather_data (dict): Données météorologiques pré-calculées
            
        Returns:
            dict: Résultat de l'analyse avec niveau de risque
        """
        try:
            # Si les données ne sont pas fournies, les récupérer
            if vegetation_data is None or weather_data is None:
                if self.db_session is None:
                    raise ValueError("Session de base de données requise pour récupérer les données")
                
                # Récupérer les données depuis la base de données
                # Ce code dépend de votre structure de base de données spécifique
                from sqlalchemy import text
                
                # Récupérer les dernières données de végétation
                veg_query = text("""
                    SELECT ndvi_mean, ndvi_min, ndvi_max, ndwi_mean, ndwi_min, ndwi_max
                    FROM anacarde_analyses
                    WHERE parcel_id = :parcel_id
                    ORDER BY analysis_date DESC
                    LIMIT 1
                """)
                veg_result = self.db_session.execute(veg_query, {"parcel_id": parcel_id}).fetchone()
                
                if veg_result:
                    vegetation_data = {
                        "ndvi": {
                            "mean": veg_result.ndvi_mean,
                            "min": veg_result.ndvi_min,
                            "max": veg_result.ndvi_max
                        },
                        "ndwi": {
                            "mean": veg_result.ndwi_mean,
                            "min": veg_result.ndwi_min,
                            "max": veg_result.ndwi_max
                        }
                    }
                else:
                    # Valeurs par défaut si aucune donnée n'est trouvée
                    vegetation_data = {
                        "ndvi": {"mean": 0.6, "min": 0.5, "max": 0.7},
                        "ndwi": {"mean": -0.1, "min": -0.2, "max": 0.0}
                    }
                
                # Récupérer les données météo récentes (45 derniers jours)
                weather_query = text("""
                    SELECT AVG(temperature_avg) as avg_temp, 
                           AVG(humidity_pct) as avg_humidity,
                           SUM(precipitation_mm) as total_precip
                    FROM anacarde_weather_data
                    WHERE 
                        parcel_id = :parcel_id AND
                        date_recorded >= :start_date
                """)
                
                start_date = (datetime.now() - timedelta(days=45)).strftime('%Y-%m-%d')
                weather_result = self.db_session.execute(
                    weather_query, 
                    {"parcel_id": parcel_id, "start_date": start_date}
                ).fetchone()
                
                if weather_result:
                    weather_data = {
                        "summary": {
                            "avg_temperature": weather_result.avg_temp,
                            "avg_humidity": weather_result.avg_humidity,
                            "total_precipitation": weather_result.total_precip
                        }
                    }
                else:
                    # Valeurs par défaut si aucune donnée météo n'est trouvée
                    weather_data = {
                        "summary": {
                            "avg_temperature": 28.0,
                            "avg_humidity": 75.0,
                            "total_precipitation": 50.0
                        }
                    }
            
            # Calculer la tendance NDVI si nous avons des données historiques
            vegetation_data["ndvi_trend"] = 0  # Valeur par défaut = pas de tendance
            
            # Calculer le risque d'anthracnose
            risk_analysis = self.risk_detector.predict_risk(vegetation_data, weather_data)
            
            # Journaliser le résultat
            self.logger.info(f"Parcelle {parcel_id} analysée. Risque: {risk_analysis['risk_level']} ({risk_analysis['risk_percentage']}%)")
            
            # Générer une alerte si le risque est élevé
            if risk_analysis["risk_level"] == "ÉLEVÉ":
                self.generate_alert(parcel_id, risk_analysis)
            
            return risk_analysis
            
        except Exception as e:
            self.logger.error(f"Erreur lors de l'analyse de la parcelle {parcel_id}: {str(e)}")
            return {
                "status": "error",
                "message": f"Erreur lors de l'analyse: {str(e)}"
            }
    
    def generate_alert(self, parcel_id, risk_analysis):
        """
        Génère une alerte pour une parcelle à risque élevé.
        
        Args:
            parcel_id (int): ID de la parcelle
            risk_analysis (dict): Résultat de l'analyse de risque
        """
        try:
            # Si nous avons une session de base de données, enregistrer l'alerte
            if self.db_session:
                # Vérifier si une alerte similaire existe déjà pour éviter les doublons
                # Ce code dépend de votre structure de base de données spécifique
                from sqlalchemy import text
                
                # Vérifier si une alerte existe déjà pour cette parcelle aujourd'hui
                alert_check_query = text("""
                    SELECT id FROM anacarde_alerts
                    WHERE parcel_id = :parcel_id 
                    AND DATE(alert_date) = CURRENT_DATE
                    AND risk_level = :risk_level
                """)
                
                existing_alert = self.db_session.execute(
                    alert_check_query, 
                    {"parcel_id": parcel_id, "risk_level": risk_analysis["risk_level"]}
                ).fetchone()
                
                if not existing_alert:
                    # Insérer une nouvelle alerte
                    insert_alert_query = text("""
                        INSERT INTO anacarde_alerts 
                        (parcel_id, alert_date, risk_level, risk_percentage, message, is_read)
                        VALUES 
                        (:parcel_id, CURRENT_TIMESTAMP, :risk_level, :risk_percentage, :message, FALSE)
                    """)
                    
                    self.db_session.execute(
                        insert_alert_query, 
                        {
                            "parcel_id": parcel_id,
                            "risk_level": risk_analysis["risk_level"],
                            "risk_percentage": risk_analysis["risk_percentage"],
                            "message": risk_analysis["recommendation"]
                        }
                    )
                    
                    self.db_session.commit()
                    self.logger.info(f"Alerte générée pour la parcelle {parcel_id}")
            
            # Journaliser l'alerte dans tous les cas
            alert_log_file = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                'output', 
                'logs', 
                f'alerts_{datetime.now().strftime("%Y%m%d")}.log'
            )
            
            with open(alert_log_file, 'a') as f:
                alert_data = {
                    "timestamp": datetime.now().isoformat(),
                    "parcel_id": parcel_id,
                    "risk_level": risk_analysis["risk_level"],
                    "risk_percentage": risk_analysis["risk_percentage"],
                    "recommendation": risk_analysis["recommendation"]
                }
                f.write(json.dumps(alert_data) + "\n")
            
        except Exception as e:
            self.logger.error(f"Erreur lors de la génération d'alerte pour la parcelle {parcel_id}: {str(e)}")
    
    def analyze_all_parcels(self, user_id=None):
        """
        Analyse toutes les parcelles pour un utilisateur ou toutes les parcelles.
        
        Args:
            user_id (int): ID de l'utilisateur (optionnel)
            
        Returns:
            dict: Résumé des analyses avec nombre de parcelles à risque
        """
        if self.db_session is None:
            raise ValueError("Session de base de données requise pour analyser toutes les parcelles")
        
        try:
            from sqlalchemy import text
            
            # Requête pour récupérer les parcelles à analyser
            if user_id:
                parcels_query = text("""
                    SELECT id FROM parcels 
                    WHERE user_id = :user_id
                """)
                parcels = self.db_session.execute(parcels_query, {"user_id": user_id}).fetchall()
            else:
                parcels_query = text("""
                    SELECT id FROM parcels
                """)
                parcels = self.db_session.execute(parcels_query).fetchall()
            
            results = {
                "total_parcels": len(parcels),
                "high_risk": 0,
                "medium_risk": 0,
                "low_risk": 0,
                "errors": 0,
                "alerts_generated": 0
            }
            
            # Analyser chaque parcelle
            for parcel in parcels:
                parcel_id = parcel.id
                
                try:
                    analysis = self.analyze_parcel(parcel_id)
                    
                    if "risk_level" in analysis:
                        if analysis["risk_level"] == "ÉLEVÉ":
                            results["high_risk"] += 1
                            results["alerts_generated"] += 1
                        elif analysis["risk_level"] == "MOYEN":
                            results["medium_risk"] += 1
                        else:
                            results["low_risk"] += 1
                    else:
                        results["errors"] += 1
                        
                except Exception as e:
                    self.logger.error(f"Erreur lors de l'analyse de la parcelle {parcel_id}: {str(e)}")
                    results["errors"] += 1
            
            self.logger.info(f"Analyse complète: {results['total_parcels']} parcelles analysées. "
                            f"Risque élevé: {results['high_risk']}, "
                            f"Risque moyen: {results['medium_risk']}, "
                            f"Risque faible: {results['low_risk']}, "
                            f"Erreurs: {results['errors']}")
            
            return results
            
        except Exception as e:
            self.logger.error(f"Erreur lors de l'analyse des parcelles: {str(e)}")
            return {
                "status": "error",
                "message": f"Erreur lors de l'analyse des parcelles: {str(e)}"
            }


def create_early_warning_task(app, db, task_interval_minutes=720):
    """
    Crée une tâche planifiée pour le système d'alerte précoce.
    Cette fonction doit être appelée lors de l'initialisation de l'application.
    
    Args:
        app: Application Flask
        db: Objet base de données SQLAlchemy
        task_interval_minutes (int): Intervalle entre les exécutions (défaut: 12h)
    """
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        import atexit
        
        scheduler = BackgroundScheduler()
        early_warning_system = EarlyWarningSystem(db_session=db.session)
        
        def warning_task():
            with app.app_context():
                app.logger.info("Exécution de la tâche d'alerte précoce")
                early_warning_system.analyze_all_parcels()
        
        # Démarrer la tâche immédiatement, puis à intervalles réguliers
        scheduler.add_job(func=warning_task, trigger="interval", minutes=task_interval_minutes, id="early_warning_task")
        scheduler.start()
        
        # Arrêter le scheduler à la sortie de l'application
        atexit.register(lambda: scheduler.shutdown())
        
        app.logger.info(f"Tâche d'alerte précoce configurée (intervalle: {task_interval_minutes} minutes)")
        
    except Exception as e:
        app.logger.error(f"Erreur lors de la configuration de la tâche d'alerte précoce: {str(e)}")


# Fonction pour tester le système d'alerte
def test_early_warning_system():
    """
    Fonction pour tester le système d'alerte précoce avec des données simulées.
    """
    # Créer les données de test
    vegetation_data = {
        "ndvi": {"mean": 0.45, "min": 0.3, "max": 0.6},
        "ndwi": {"mean": -0.2, "min": -0.3, "max": -0.1},
        "ndvi_trend": -0.05  # Tendance négative = déclin de la végétation
    }
    
    # Simuler des conditions favorables à l'anthracnose
    weather_data = {
        "summary": {
            "avg_temperature": 28.5,  # Dans la plage optimale pour l'anthracnose
            "avg_humidity": 92.0,     # Humidité très élevée
            "total_precipitation": 120.0  # Fortes précipitations
        }
    }
    
    # Initialiser le système d'alerte
    early_warning = EarlyWarningSystem()
    
    # Analyser avec les données simulées
    result = early_warning.analyze_parcel(1, vegetation_data, weather_data)
    
    print("=== Résultat de l'analyse ===")
    print(f"Niveau de risque: {result['risk_level']}")
    print(f"Pourcentage de risque: {result['risk_percentage']}%")
    print(f"Recommandation: {result['recommendation']}")
    
    return result


if __name__ == "__main__":
    # Exécuter le test si ce script est exécuté directement
    test_early_warning_system()
