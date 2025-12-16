"""
Module d'intégration pour la détection du CSSV (Cocoa Swollen Shoot Virus).

Ce module connecte l'analyseur temporel et le visualiseur de résultats à l'application
Flask principale. Il fournit les points d'entrée et les fonctions nécessaires pour
intégrer la détection du CSSV dans le flux de travail de l'application.
"""

import os
import sys
import json
import datetime
import numpy as np
import pandas as pd
from flask import render_template, url_for, send_file, jsonify
import logging

# Ajouter le répertoire parent au path pour pouvoir importer les modules existants
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(parent_dir)

# Importer nos modules de détection CSSV
from ml_model.scripts.cssv_temporal_analyzer import CSSVTemporalAnalyzer
from ml_model.scripts.cssv_result_visualizer import CSSVResultVisualizer

# Configuration des chemins
OUTPUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'outputs'))
REPORT_DIR = os.path.join(OUTPUT_DIR, 'reports')
VISUALIZATION_DIR = os.path.join(OUTPUT_DIR, 'visualization')
RISK_MAPS_DIR = os.path.join(OUTPUT_DIR, 'risk_maps')

# S'assurer que les répertoires existent
os.makedirs(REPORT_DIR, exist_ok=True)
os.makedirs(VISUALIZATION_DIR, exist_ok=True)
os.makedirs(RISK_MAPS_DIR, exist_ok=True)

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    filename=os.path.join(OUTPUT_DIR, 'cssv_integration.log')
)
logger = logging.getLogger('cssv_integration')

class CSSVIntegration:
    """
    Classe pour intégrer la détection du CSSV dans l'application Flask.
    Fournit les fonctions nécessaires pour analyser les parcelles et
    présenter les résultats aux utilisateurs.
    """
    
    def __init__(self, app=None, db=None):
        """
        Initialise l'intégration CSSV.
        
        Args:
            app: Instance de l'application Flask
            db: Instance de la base de données SQLAlchemy
        """
        self.app = app
        self.db = db
        self.analyzer = CSSVTemporalAnalyzer()
        self.visualizer = CSSVResultVisualizer()
        logger.info("Intégration CSSV initialisée")
        
        # Enregistrer les routes si l'app est fournie
        if app:
            self.register_routes()
    
    def register_routes(self):
        """Enregistre les routes CSSV dans l'application Flask."""
        
        @self.app.route('/api/parcels/<int:parcel_id>/cssv_analysis')
        def analyze_parcel_cssv(parcel_id):
            """API pour analyser une parcelle et retourner les résultats."""
            try:
                # Exécuter l'analyse
                result = self.analyze_parcel(parcel_id)
                
                if not result:
                    return jsonify({
                        'success': False,
                        'message': 'Échec de l\'analyse pour cette parcelle'
                    }), 500
                
                # Créer les rapports
                report_path = self.visualizer.create_parcel_report(result)
                farmer_report_path = self.visualizer.create_farmer_friendly_report(result)
                
                # Convertir les chemins en URLs
                report_url = url_for('static', filename=os.path.relpath(report_path, parent_dir))
                farmer_report_url = url_for('static', filename=os.path.relpath(farmer_report_path, parent_dir))
                
                # Retourner les résultats et les URLs des rapports
                return jsonify({
                    'success': True,
                    'result': result,
                    'report_url': report_url,
                    'farmer_report_url': farmer_report_url
                })
                
            except Exception as e:
                logger.error(f"Erreur lors de l'analyse de la parcelle {parcel_id}: {str(e)}")
                import traceback
                logger.error(traceback.format_exc())
                
                return jsonify({
                    'success': False,
                    'message': f'Erreur lors de l\'analyse: {str(e)}'
                }), 500
        
        @self.app.route('/api/parcels/cssv_summary')
        def get_cssv_summary():
            """API pour obtenir un résumé de l'analyse CSSV pour toutes les parcelles."""
            try:
                # Exécuter l'analyse sur toutes les parcelles (limité pour performance)
                results_df = self.analyze_all_parcels(max_parcels=50)
                
                if results_df is None or len(results_df) == 0:
                    return jsonify({
                        'success': False,
                        'message': 'Aucun résultat d\'analyse disponible'
                    }), 404
                
                # Créer le résumé
                summary_path = self.visualizer.create_multi_parcel_summary(results_df)
                
                # Convertir le chemin en URL
                summary_url = url_for('static', filename=os.path.relpath(summary_path, parent_dir))
                
                # Statistiques
                stats = {
                    'total_parcels': len(results_df),
                    'high_risk_count': len(results_df[results_df['status'] == 'high_risk']),
                    'medium_risk_count': len(results_df[results_df['status'] == 'medium_risk']),
                    'low_risk_count': len(results_df[results_df['status'] == 'low_risk']),
                    'average_risk_score': float(results_df['risk_score'].mean())
                }
                
                return jsonify({
                    'success': True,
                    'summary_url': summary_url,
                    'stats': stats,
                    'top_risk_parcels': results_df.sort_values('risk_score', ascending=False)
                                             .head(5)
                                             .to_dict('records')
                })
                
            except Exception as e:
                logger.error(f"Erreur lors de la génération du résumé CSSV: {str(e)}")
                import traceback
                logger.error(traceback.format_exc())
                
                return jsonify({
                    'success': False,
                    'message': f'Erreur lors de la génération du résumé: {str(e)}'
                }), 500
    
    def analyze_parcel(self, parcel_id, force_refresh=False):
        """
        Analyse une parcelle pour la détection du CSSV.
        
        Args:
            parcel_id: ID de la parcelle à analyser
            force_refresh: Si True, force une nouvelle analyse même si des résultats récents existent
            
        Returns:
            Dictionnaire contenant les résultats d'analyse
        """
        try:
            # Vérifier si des résultats récents existent déjà
            recent_result = self._get_recent_analysis(parcel_id)
            
            if recent_result and not force_refresh:
                logger.info(f"Utilisation des résultats récents pour la parcelle {parcel_id}")
                return recent_result
            
            # Exécuter une nouvelle analyse
            logger.info(f"Exécution d'une nouvelle analyse pour la parcelle {parcel_id}")
            result = self.analyzer.analyze_parcel(parcel_id)
            
            if result:
                # Sauvegarder les résultats dans la base de données
                self._save_analysis_result(result)
            
            return result
            
        except Exception as e:
            logger.error(f"Erreur lors de l'analyse de la parcelle {parcel_id}: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    def analyze_all_parcels(self, parcel_ids=None, max_parcels=None):
        """
        Analyse multiple parcelles pour la détection du CSSV.
        
        Args:
            parcel_ids: Liste d'IDs de parcelles à analyser, ou None pour toutes
            max_parcels: Nombre maximum de parcelles à analyser
            
        Returns:
            DataFrame contenant les résultats pour toutes les parcelles
        """
        try:
            # Utiliser l'analyseur pour traiter les parcelles
            logger.info(f"Exécution de l'analyse sur {max_parcels if max_parcels else 'toutes les'} parcelles")
            results_df = self.analyzer.analyze_all_parcels(parcel_ids, max_parcels)
            
            if results_df is not None and len(results_df) > 0:
                # Sauvegarder les résultats dans la base de données
                self._save_multiple_analysis_results(results_df)
            
            return results_df
            
        except Exception as e:
            logger.error(f"Erreur lors de l'analyse multiple: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    def _get_recent_analysis(self, parcel_id, max_age_hours=24):
        """
        Récupère les résultats d'analyse récents pour une parcelle.
        
        Args:
            parcel_id: ID de la parcelle
            max_age_hours: Âge maximum des résultats en heures (défaut: 24)
            
        Returns:
            Dictionnaire des résultats récents ou None
        """
        try:
            if self.db is None:
                return None
                
            # Importer les modèles nécessaires
            from src.app import CSSVAnalysis, db
            
            # Calculer la date limite
            cutoff_date = datetime.datetime.now() - datetime.timedelta(hours=max_age_hours)
            
            # Récupérer l'analyse la plus récente
            recent_analysis = db.session.query(CSSVAnalysis).filter(
                CSSVAnalysis.parcel_id == parcel_id,
                CSSVAnalysis.analysis_date >= cutoff_date
            ).order_by(CSSVAnalysis.analysis_date.desc()).first()
            
            if not recent_analysis:
                return None
            
            # Convertir en dictionnaire
            result = {
                'parcel_id': recent_analysis.parcel_id,
                'date': recent_analysis.analysis_date,
                'status': recent_analysis.status,
                'message': recent_analysis.message,
                'risk_score': recent_analysis.risk_score,
                'confidence': recent_analysis.confidence,
                'ndvi_short_change': recent_analysis.ndvi_short_change,
                'ndwi_short_change': recent_analysis.ndwi_short_change,
                'ndvi_long_trend': recent_analysis.ndvi_long_trend,
                'ndwi_long_trend': recent_analysis.ndwi_long_trend,
                'drought_factor': recent_analysis.drought_factor,
                'harvest_factor': recent_analysis.harvest_factor,
                'visualization_path': recent_analysis.visualization_path
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Erreur lors de la récupération de l'analyse récente: {str(e)}")
            return None
    
    def _save_analysis_result(self, result):
        """
        Sauvegarde les résultats d'analyse dans la base de données.
        
        Args:
            result: Dictionnaire contenant les résultats d'analyse
            
        Returns:
            Booléen indiquant si la sauvegarde a réussi
        """
        try:
            if self.db is None:
                logger.warning("Aucune connexion à la base de données disponible pour sauvegarder les résultats")
                return False
                
            # Importer les modèles nécessaires
            from src.app import CSSVAnalysis, db
            
            # Créer une nouvelle entrée
            new_analysis = CSSVAnalysis(
                parcel_id=result['parcel_id'],
                analysis_date=result['date'] if 'date' in result else datetime.datetime.now(),
                status=result['status'],
                message=result['message'],
                risk_score=result['risk_score'],
                confidence=result['confidence'],
                ndvi_short_change=result.get('ndvi_short_change', 0),
                ndwi_short_change=result.get('ndwi_short_change', 0),
                ndvi_long_trend=result.get('ndvi_long_trend', 0),
                ndwi_long_trend=result.get('ndwi_long_trend', 0),
                drought_factor=result.get('drought_factor', 0),
                harvest_factor=result.get('harvest_factor', 0),
                visualization_path=result.get('visualization_path', '')
            )
            
            # Ajouter et valider
            db.session.add(new_analysis)
            db.session.commit()
            
            logger.info(f"Résultats d'analyse sauvegardés pour la parcelle {result['parcel_id']}")
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors de la sauvegarde des résultats: {str(e)}")
            if self.db:
                self.db.session.rollback()
            return False
    
    def _save_multiple_analysis_results(self, results_df):
        """
        Sauvegarde plusieurs résultats d'analyse dans la base de données.
        
        Args:
            results_df: DataFrame contenant les résultats d'analyse
            
        Returns:
            Nombre d'enregistrements sauvegardés avec succès
        """
        if self.db is None:
            logger.warning("Aucune connexion à la base de données disponible pour sauvegarder les résultats")
            return 0
        
        saved_count = 0
        for _, row in results_df.iterrows():
            try:
                # Convertir la ligne en dictionnaire et sauvegarder
                result = row.to_dict()
                success = self._save_analysis_result(result)
                if success:
                    saved_count += 1
            except:
                continue
        
        logger.info(f"Sauvegarde de {saved_count}/{len(results_df)} résultats d'analyse")
        return saved_count

def initialize_cssv_integration(app, db):
    """
    Fonction d'initialisation pour intégrer la détection CSSV à l'application Flask.
    
    Args:
        app: Instance de l'application Flask
        db: Instance de la base de données SQLAlchemy
        
    Returns:
        Instance de CSSVIntegration
    """
    # Créer la table CSSVAnalysis si elle n'existe pas
    try:
        # Définir le modèle si nécessaire
        if not hasattr(sys.modules['src.app'], 'CSSVAnalysis'):
            from src.app import db
            from sqlalchemy import Column, Integer, String, Float, DateTime, Text
            
            class CSSVAnalysis(db.Model):
                """Modèle pour stocker les résultats d'analyse CSSV."""
                
                __tablename__ = 'cssv_analysis'
                
                id = Column(Integer, primary_key=True)
                parcel_id = Column(Integer, db.ForeignKey('parcels.id'), nullable=False)
                analysis_date = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)
                status = Column(String(20), nullable=False)
                message = Column(String(200), nullable=False)
                risk_score = Column(Float, nullable=False)
                confidence = Column(Float, nullable=False)
                ndvi_short_change = Column(Float, nullable=True)
                ndwi_short_change = Column(Float, nullable=True)
                ndvi_long_trend = Column(Float, nullable=True)
                ndwi_long_trend = Column(Float, nullable=True)
                drought_factor = Column(Float, nullable=True)
                harvest_factor = Column(Float, nullable=True)
                visualization_path = Column(Text, nullable=True)
                
                def __repr__(self):
                    return f"<CSSVAnalysis {self.id} for parcel {self.parcel_id}>"
            
            # Ajouter le modèle au module app
            setattr(sys.modules['src.app'], 'CSSVAnalysis', CSSVAnalysis)
        
        # Créer la table
        from src.app import db
        db.create_all()
        logger.info("Table CSSVAnalysis vérifiée/créée avec succès")
        
    except Exception as e:
        logger.error(f"Erreur lors de la création de la table CSSVAnalysis: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
    
    # Créer et retourner l'instance d'intégration
    integration = CSSVIntegration(app, db)
    logger.info("Intégration CSSV initialisée et prête")
    return integration

def main():
    """
    Fonction principale pour tester l'intégration indépendamment
    de l'application Flask.
    """
    print("Module d'intégration CSSV")
    print("Ce module est conçu pour être importé par l'application Flask principale.")
    print("Pour tester les fonctionnalités de détection du CSSV indépendamment:")
    print("1. Exécutez cssv_temporal_analyzer.py pour tester l'analyseur")
    print("2. Exécutez cssv_result_visualizer.py pour tester le visualiseur")

if __name__ == "__main__":
    main()
