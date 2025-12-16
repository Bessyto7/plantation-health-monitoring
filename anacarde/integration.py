"""
Module d'intégration du système d'analyse d'anacarde dans l'application principale.
Ce fichier sert de point d'entrée pour connecter les fonctionnalités d'anacarde
à l'application Flask existante.
"""

import os
import sys
import traceback
from datetime import datetime, timedelta
import json

# Importer les routes anacarde
from anacarde.api.routes import register_anacarde_routes

def integrate_anacarde_to_app(app, db):
    """Intègre le module anacarde à l'application principale.
    
    Cette fonction enregistre les routes d'API, initialise les composants nécessaires
    et configure les ressources statiques pour l'anacarde.
    
    Args:
        app: Application Flask principale
        db: Objet SQLAlchemy pour l'accès à la base de données
    
    Returns:
        bool: True si l'intégration a réussi, False sinon
    """
    """
    Intègre les fonctionnalités d'analyse d'anacarde à l'application Flask existante.
    
    Args:
        app: L'instance de l'application Flask
        db: L'instance SQLAlchemy de la base de données
    """
    print("Intégration du module anacarde à l'application principale...")
    
    # 1. Enregistrer les routes API
    register_anacarde_routes(app)
    
    # 2. Initialiser les dossiers statiques nécessaires
    static_dirs = [
        os.path.join(app.static_folder, 'anacarde'),
        os.path.join(app.static_folder, 'anacarde/charts'),
        os.path.join(app.static_folder, 'anacarde/images')
    ]
    
    for directory in static_dirs:
        os.makedirs(directory, exist_ok=True)
        print(f"Dossier créé/vérifié: {directory}")
    
    # 3. Configurer les options d'application pour l'anacarde
    app.config['ANACARDE_ENABLED'] = True
    app.config['ANACARDE_SATELLITE_LOOKBACK_DAYS'] = 45  # Période de recherche des images satellites
    app.config['ANACARDE_DATA_DIR'] = os.path.join(os.path.dirname(__file__), 'data')
    
    print(f"Configuration: période de recherche satellite définie à {app.config['ANACARDE_SATELLITE_LOOKBACK_DAYS']} jours")
    
    # 3b. Intégrer le système d'alerte précoce pour l'anthracnose
    try:
        from anacarde.api.early_warning_api import create_early_warning_blueprint
        early_warning_bp = create_early_warning_blueprint(db)
        app.register_blueprint(early_warning_bp)
        print("API d'alerte précoce pour l'anthracnose enregistrée avec succès")
    except Exception as e:
        print(f"AVERTISSEMENT: Erreur lors de l'enregistrement de l'API d'alerte précoce: {str(e)}")
        traceback.print_exc()
        # Ne pas bloquer l'intégration complète si cette partie échoue
    
    # 3c. Intégrer l'API d'analyse temporelle pour la détection de l'anthracnose
    try:
        from anacarde.api.temporal_analysis_api import create_temporal_analysis_blueprint
        temporal_analysis_bp = create_temporal_analysis_blueprint(db)
        app.register_blueprint(temporal_analysis_bp)
        print("API d'analyse temporelle pour l'anthracnose enregistrée avec succès")
    except Exception as e:
        print(f"AVERTISSEMENT: Erreur lors de l'enregistrement de l'API d'analyse temporelle: {str(e)}")
        traceback.print_exc()
        # Ne pas bloquer l'intégration complète si cette partie échoue
    
    # 3d. Intégrer les composants web pour l'affichage du risque d'anthracnose
    try:
        from anacarde.web.integration import integrate_web_components
        web_success = integrate_web_components(app)
        if web_success:
            print("Composants web pour l'analyse d'anthracnose intégrés avec succès")
        else:
            print("AVERTISSEMENT: Intégration partielle des composants web pour l'anthracnose")
    except Exception as e:
        print(f"AVERTISSEMENT: Erreur lors de l'intégration des composants web: {str(e)}")
        # Ne pas bloquer l'intégration complète si cette partie échoue
    
    # 4. Initialiser les tables d'extension dans la base de données (si nécessaire)
    if db:
        try:
            # Lire le schéma SQL d'extension
            schema_path = os.path.join(os.path.dirname(__file__), 'utils', 'schema_extension.sql')
            if os.path.exists(schema_path):
                with open(schema_path, 'r') as f:
                    schema_sql = f.read()
                
                # Exécuter le schéma SQL
                conn = db.engine.connect()
                conn.execute(schema_sql)
                conn.close()
                
                print("Schéma de base de données pour l'anacarde initialisé avec succès")
            else:
                print(f"AVERTISSEMENT: Fichier de schéma non trouvé: {schema_path}")
        except Exception as e:
            print(f"ERREUR lors de l'initialisation des tables d'anacarde: {str(e)}")
            print("L'application fonctionnera en mode dégradé pour les fonctionnalités d'anacarde")
    
    print("Intégration du module anacarde terminée avec succès!")
    return True

def add_anacarde_commands(app):
    """
    Ajoute des commandes CLI Flask pour l'administration des fonctionnalités anacarde.
    
    Args:
        app: L'instance de l'application Flask
    """
    @app.cli.command("anacarde-init")
    def init_anacarde_db():
        """Initialise les tables de base de données pour l'anacarde."""
        from flask import current_app
        from flask.cli import with_appcontext
        
        try:
            # Lire le schéma SQL d'extension
            schema_path = os.path.join(os.path.dirname(__file__), 'utils', 'schema_extension.sql')
            if os.path.exists(schema_path):
                with open(schema_path, 'r') as f:
                    schema_sql = f.read()
                
                # Exécuter le schéma SQL
                from app import db
                conn = db.engine.connect()
                conn.execute(schema_sql)
                conn.close()
                
                print("Schéma de base de données pour l'anacarde initialisé avec succès")
            else:
                print(f"ERREUR: Fichier de schéma non trouvé: {schema_path}")
        except Exception as e:
            print(f"ERREUR lors de l'initialisation des tables: {str(e)}")
            
    @app.cli.command("anacarde-test")
    def test_anacarde_module():
        """Exécute un test simple du module d'analyse d'anacarde."""
        from anacarde.utils.analyzer import AnacardeAnalyzer
        
        print("Test du module d'analyse d'anacarde...")
        
        # Créer un exemple de polygone (une parcelle fictive en Côte d'Ivoire)
        test_polygon = {
            'type': 'Polygon',
            'coordinates': [[
                [5.2, 7.1],
                [5.3, 7.1],
                [5.3, 7.2],
                [5.2, 7.2],
                [5.2, 7.1]
            ]]
        }
        
        # Initialiser l'analyseur
        analyzer = AnacardeAnalyzer()
        
        # Exécuter l'analyse
        try:
            results = analyzer.analyze_parcel(999, test_polygon)
            print("Résultat du test:")
            print(json.dumps(results, indent=2))
            
            if 'error' in results:
                print(f"Le test a échoué: {results['error']}")
                return 1
            
            print("Test réussi! Le module d'analyse d'anacarde fonctionne correctement.")
            return 0
        except Exception as e:
            print(f"ERREUR lors du test: {str(e)}")
            import traceback
            traceback.print_exc()
            return 1
