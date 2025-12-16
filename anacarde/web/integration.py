"""
Intégration des composants web pour le système d'alerte d'anthracnose.
Ce module s'assure que tous les fichiers statiques nécessaires sont disponibles
pour l'interface utilisateur sans perturber le fonctionnement existant.
"""

import os
import shutil
import logging
from flask import Blueprint, current_app
import traceback

def integrate_web_components(app):
    """
    Intègre les composants web du système d'alerte d'anthracnose.
    
    Args:
        app: Application Flask
        
    Returns:
        bool: True si l'intégration a réussi, False sinon
    """
    try:
        # Configurer le logger
        logger = logging.getLogger('anacarde.web_integration')
        logger.setLevel(logging.INFO)
        
        # Configuration des chemins
        anacarde_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        static_dir = os.path.join(os.path.dirname(anacarde_dir), 'static')
        
        # S'assurer que les répertoires existent
        os.makedirs(os.path.join(static_dir, 'js', 'anacarde'), exist_ok=True)
        os.makedirs(os.path.join(static_dir, 'css'), exist_ok=True)
        
        # Copier le connecteur JavaScript
        src_js = os.path.join(anacarde_dir, 'web', 'risk_display_connector.js')
        dst_js = os.path.join(static_dir, 'js', 'anacarde', 'risk_display_connector.js')
        shutil.copy2(src_js, dst_js)
        logger.info(f"Fichier JavaScript copié: {dst_js}")
        
        # Copier le fichier CSS
        src_css = os.path.join(static_dir, 'css', 'anthracnose_risk.css')
        if os.path.exists(src_css):
            dst_css = os.path.join(static_dir, 'css', 'anthracnose_risk.css')
            # Pas besoin de copier si c'est déjà au bon endroit
            logger.info(f"Fichier CSS déjà en place: {src_css}")
        
        # Créer un Blueprint pour servir les fichiers statiques spécifiques à l'anacarde
        anacarde_static_bp = Blueprint(
            'anacarde_static',
            __name__,
            static_folder=os.path.join(anacarde_dir, 'web', 'static'),
            static_url_path='/static/anacarde/web'
        )
        
        # Enregistrer le Blueprint
        app.register_blueprint(anacarde_static_bp)
        logger.info("Blueprint pour fichiers statiques d'anacarde enregistré")
        
        # Modifier le template HTML pour inclure nos scripts
        include_scripts_in_template(app)
        
        logger.info("Intégration des composants web terminée avec succès")
        return True
        
    except Exception as e:
        current_app.logger.error(f"Erreur lors de l'intégration des composants web: {str(e)}")
        traceback.print_exc()
        return False


def include_scripts_in_template(app):
    """
    Ajoute nos scripts et styles aux templates de manière non-invasive.
    Utilise le mécanisme de contexte de Jinja2 pour injecter des variables.
    
    Args:
        app: Application Flask
    """
    try:
        # Utiliser le hook before_request pour injecter nos scripts
        @app.context_processor
        def inject_anacarde_scripts():
            """Injecte les scripts d'anacarde dans tous les templates"""
            return {
                'anacarde_scripts': [
                    '/static/css/anthracnose_risk.css',
                    '/static/js/anacarde/risk_display_connector.js'
                ]
            }
        
        # Modifier le template existant serait invasif, donc nous utilisons 
        # un hook after_request pour insérer nos scripts dans la réponse HTML
        @app.after_request
        def insert_scripts(response):
            """Insère les scripts dans la réponse HTML de manière non-invasive"""
            # Ne traiter que les réponses HTML
            if response.content_type and 'text/html' in response.content_type:
                # Convertir les données en chaîne de caractères
                html = response.get_data(as_text=True)
                
                # Vérifier si nos scripts sont déjà présents
                if 'anthracnose_risk.css' not in html and 'risk_display_connector.js' not in html:
                    # Insérer les liens CSS avant la balise </head>
                    css_link = '<link rel="stylesheet" href="/static/css/anthracnose_risk.css">'
                    html = html.replace('</head>', f'{css_link}\n</head>')
                    
                    # Insérer les scripts JS avant la balise </body>
                    js_script = '<script src="/static/js/anacarde/risk_display_connector.js"></script>'
                    html = html.replace('</body>', f'{js_script}\n</body>')
                    
                    # Mettre à jour la réponse
                    response.set_data(html)
            
            return response
        
    except Exception as e:
        current_app.logger.error(f"Erreur lors de l'inclusion des scripts dans les templates: {str(e)}")
        traceback.print_exc()
