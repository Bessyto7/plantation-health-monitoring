"""
Script d'initialisation du nouveau système de détection du CSSV basé sur l'analyse temporelle.
Ce script connecte notre système avancé d'analyse temporelle à l'application Flask existante.
"""

import os
import sys
import logging
from datetime import datetime

# Ajouter les répertoires au path pour les importations
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(parent_dir)
ml_dir = os.path.join(parent_dir, 'ml_model')
sys.path.append(ml_dir)

# L'import est déplacé à l'intérieur de la fonction pour éviter l'importation circulaire

# Configurer le logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    filename=os.path.join(parent_dir, 'logs', 'cssv_detection.log')
)
logger = logging.getLogger('cssv_detection')

# S'assurer que le répertoire de logs existe
os.makedirs(os.path.join(parent_dir, 'logs'), exist_ok=True)

def initialize_cssv_detection(app, db):
    """
    Initialise le système de détection du CSSV et l'intègre à l'application Flask.
    
    Args:
        app: Instance de l'application Flask
        db: Instance de la base de données SQLAlchemy
        
    Returns:
        Object: Instance du système d'intégration CSSV
    """
    try:
        # Importation locale des modèles pour éviter l'importation circulaire
        from app import Parcel, Analysis
        
        # S'assurer que le contexte de l'application Flask est actif
        with app.app_context():
            # Importer notre système d'analyse temporelle
            from ml_model.scripts.cssv_temporal_analyzer import CSSVTemporalAnalyzer
            from ml_model.scripts.cssv_result_visualizer import CSSVResultVisualizer
            
            # Initialiser les modules d'analyse
            logger.info("Initialisation du système d'analyse temporelle pour la détection du CSSV...")
            analyzer = CSSVTemporalAnalyzer()
            visualizer = CSSVResultVisualizer()
            logger.info("Système de détection du CSSV initialisé avec succès!")
            
            # Pour assurer la compatibilité avec le code existant qui utilise get_detector()
            # Nous allons créer un adaptateur qui expose la même interface
            class DetectorAdapter:
                def __init__(self, analyzer, visualizer):
                    self.analyzer = analyzer
                    self.visualizer = visualizer
                
            def analyze_parcel(self, parcel, db_session=None):
                """
                Méthode compatible avec l'ancien détecteur mais utilisant notre nouveau système.
                
                Args:
                    parcel: Objet Parcel (de SQLAlchemy)
                    db_session: Session SQLAlchemy (optionnel)
                    
                Returns:
                    dict: Résultats de l'analyse
                """
                try:
                    # Utiliser notre nouveau système d'analyse temporelle
                    result = self.analyzer.analyze_parcel(parcel.id)
                    
                    if not result:
                        return {
                            'error': 'Erreur lors de l\'analyse temporelle',
                            'parcel_id': parcel.id,
                            'parcel_name': getattr(parcel, 'name', f'Parcelle {parcel.id}')
                        }
                    
                    # Adapter les résultats au format attendu par l'application existante
                    adapted_result = {
                        'parcel_id': parcel.id,
                        'parcel_name': getattr(parcel, 'name', f'Parcelle {parcel.id}'),
                        'prediction': 'healthy' if result['status'] == 'low_risk' else 
                                     ('infected_early' if result['status'] == 'medium_risk' else 'infected_advanced'),
                        'risk_score': result['risk_score'] / 100,  # Normaliser à [0-1]
                        'risk_level': 'FAIBLE' if result['status'] == 'low_risk' else 
                                     ('MOYEN' if result['status'] == 'medium_risk' else 'ÉLEVÉ'),
                        'recommendation': result['message'],
                        'is_new': True,
                        'analysis_date': datetime.now().isoformat(),
                        'confidence': result.get('confidence', 70) / 100  # Normaliser à [0-1]
                    }
                    
                    # Si une session DB est fournie, enregistrer les résultats
                    if db_session:
                        # Utiliser le modèle Analysis importé du module database.py
                        
                        # Créer ou mettre à jour l'analyse
                        analysis = Analysis(
                            parcel_id=parcel.id,
                            analysis_date=datetime.now(),
                            cssvd_prediction=adapted_result['prediction'],
                            cssvd_risk_score=adapted_result['risk_score'],
                            cssvd_risk_level=adapted_result['risk_level'],
                            cssvd_recommendation=adapted_result['recommendation']
                        )
                        
                        db.session.add(analysis)
                        db.session.commit()
                        
                        adapted_result['analysis_id'] = analysis.id
                    
                    return adapted_result
                    
                except Exception as e:
                    logger.error(f"Erreur lors de l'analyse de la parcelle {parcel.id}: {str(e)}")
                    import traceback
                    logger.error(traceback.format_exc())
                    
                    return {
                        'error': str(e),
                        'parcel_id': parcel.id,
                        'parcel_name': getattr(parcel, 'name', f'Parcelle {parcel.id}')
                    }
        
        # Créer un adaptateur pour le système
        detector_adapter = DetectorAdapter(analyzer, visualizer)
        
        # Remplacer la fonction get_detector() pour retourner notre adaptateur
        try:
            import cssvd_detector
            cssvd_detector._detector = detector_adapter
        except ImportError:
            logger.warning("Module cssvd_detector non trouvé, l'adaptateur ne sera pas installé.")
        except Exception as e:
            logger.warning(f"Erreur lors de l'installation de l'adaptateur: {str(e)}")
        
        print("Système de détection CSSV initialisé avec succès dans le contexte Flask")
        
        # Retourner le système initialisé pour une utilisation future
        return {
            'analyzer': analyzer,
            'visualizer': visualizer
        }
        
    except Exception as e:
        logger.error(f"ERREUR lors de l'initialisation du système CSSV: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        
        # En cas d'erreur, continuer à utiliser l'ancien détecteur si disponible
        try:
            from cssvd_detector import get_detector
            logger.warning("Utilisation du détecteur CSSV original suite à une erreur.")
            return get_detector()
        except Exception:
            logger.error("Impossible d'initialiser le détecteur CSSV de secours.")
            return None
        logger.warning("Utilisation du détecteur CSSV original suite à une erreur.")
        return get_detector()

# Si le script est exécuté directement, afficher un message d'aide
if __name__ == "__main__":
    print("Ce script est conçu pour être importé par l'application principale (app.py)")
    print("Utilisez: from initialize_cssv_detection import initialize_cssv_detection")
    print("Puis:     cssv_integration = initialize_cssv_detection(app, db)")
