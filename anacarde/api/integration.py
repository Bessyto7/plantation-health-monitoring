"""
Intégration du système d'alerte précoce d'anthracnose dans l'application principale.
Ce module fournit les fonctions nécessaires pour intégrer les nouvelles fonctionnalités
dans l'application existante tout en respectant le principe d'isolation.
"""

import os
import sys
from flask import Blueprint, current_app
import logging

# Imports pour les fonctionnalités d'alerte précoce
from anacarde.api.early_warning_api import create_early_warning_blueprint
from anacarde.utils.early_warning_system import create_early_warning_task, EarlyWarningSystem


def integrate_early_warning_system(app, db):
    """
    Intègre le système d'alerte précoce dans l'application principale.
    
    Args:
        app: Application Flask
        db: Objet base de données SQLAlchemy
    """
    try:
        # Configurer le logger
        logger = logging.getLogger('anacarde.early_warning')
        logger.setLevel(logging.INFO)
        
        # S'assurer que le répertoire de logs existe
        log_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'output', 'logs')
        os.makedirs(log_dir, exist_ok=True)
        
        # Ajouter un handler pour fichier
        log_file = os.path.join(log_dir, 'early_warning_integration.log')
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.INFO)
        
        # Définir le format
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        
        # Ajouter le handler au logger
        logger.addHandler(file_handler)
        
        logger.info("Démarrage de l'intégration du système d'alerte précoce")
        
        # Créer le blueprint pour l'API d'alerte précoce
        early_warning_bp = create_early_warning_blueprint(db)
        
        # Enregistrer le blueprint dans l'application
        app.register_blueprint(early_warning_bp)
        logger.info("Blueprint d'alerte précoce enregistré")
        
        # Ajouter le système d'alerte précoce à l'application pour qu'il soit accessible
        app.early_warning_system = EarlyWarningSystem(db_session=db.session)
        logger.info("Système d'alerte précoce initialisé")
        
        # Créer la tâche planifiée pour l'analyse périodique (toutes les 12 heures par défaut)
        # Ne pas activer la tâche en mode développement ou test pour éviter les interférences
        if not app.debug and not app.testing:
            create_early_warning_task(app, db, task_interval_minutes=720)  # 12 heures
            logger.info("Tâche planifiée d'alerte précoce créée")
        else:
            logger.info("Application en mode debug/test, tâche planifiée désactivée")
        
        # Vérifier la configuration de la base de données
        ensure_database_tables(db)
        logger.info("Tables de base de données vérifiées")
        
        logger.info("Intégration du système d'alerte précoce terminée avec succès")
        return True
        
    except Exception as e:
        logger.error(f"Erreur lors de l'intégration du système d'alerte précoce: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def ensure_database_tables(db):
    """
    S'assure que les tables nécessaires pour le système d'alerte précoce existent.
    Crée les tables si elles n'existent pas déjà.
    
    Args:
        db: Objet base de données SQLAlchemy
    """
    try:
        # Vérifier si les tables existent déjà
        from sqlalchemy import inspect, text
        inspector = inspect(db.engine)
        
        # Vérifier si la table des alertes existe
        if 'anacarde_alerts' not in inspector.get_table_names():
            # Créer la table des alertes
            create_alerts_table = text("""
                CREATE TABLE IF NOT EXISTS anacarde_alerts (
                    id SERIAL PRIMARY KEY,
                    parcel_id INTEGER REFERENCES parcels(id),
                    alert_date TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                    risk_level VARCHAR(20) NOT NULL,
                    risk_percentage INTEGER NOT NULL,
                    message TEXT,
                    is_read BOOLEAN DEFAULT FALSE
                );
                
                CREATE INDEX IF NOT EXISTS anacarde_alerts_parcel_idx ON anacarde_alerts (parcel_id);
                CREATE INDEX IF NOT EXISTS anacarde_alerts_date_idx ON anacarde_alerts (alert_date);
            """)
            
            db.session.execute(create_alerts_table)
            db.session.commit()
            
        # S'assurer que la table des analyses existe et contient les colonnes nécessaires
        if 'anacarde_analyses' in inspector.get_table_names():
            columns = {c['name'] for c in inspector.get_columns('anacarde_analyses')}
            missing_columns = []
            
            # Vérifier les colonnes nécessaires
            if 'anthracnose_risk_level' not in columns:
                missing_columns.append("ADD COLUMN anthracnose_risk_level VARCHAR(20)")
                
            if 'anthracnose_risk_score' not in columns:
                missing_columns.append("ADD COLUMN anthracnose_risk_score NUMERIC")
                
            if 'recommendation' not in columns:
                missing_columns.append("ADD COLUMN recommendation TEXT")
            
            # Ajouter les colonnes manquantes si nécessaire
            if missing_columns:
                for column_def in missing_columns:
                    alter_table = text(f"""
                        ALTER TABLE anacarde_analyses {column_def};
                    """)
                    db.session.execute(alter_table)
                
                db.session.commit()
        
    except Exception as e:
        current_app.logger.error(f"Erreur lors de la vérification/création des tables: {str(e)}")
        import traceback
        traceback.print_exc()
        # Ne pas planter l'application si la création des tables échoue
        # L'application fonctionnera, mais sans les fonctionnalités d'alerte
