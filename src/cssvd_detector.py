"""
Module d'intégration du modèle de détection CSSVD dans l'application Flask.
Ce module charge le modèle entraîné et fournit des fonctions pour analyser les parcelles.
"""

import os
import sys
import json
import pickle
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import traceback

# Ajouter les répertoires au path pour les importations
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(parent_dir)

# Configuration des chemins
ML_DIR = os.path.join(parent_dir, 'ml_model')
MODELS_DIR = os.path.join(ML_DIR, 'models')
DATA_DIR = os.path.join(ML_DIR, 'data')
MODEL_FILE = os.path.join(MODELS_DIR, 'production_model.pkl')

# Temps écoulé maximum pour considérer une analyse comme récente (en jours)
RECENT_ANALYSIS_DAYS = 5  # Analyse considérée comme récente si moins de 5 jours

class CSVDDetector:
    """Classe pour la détection du Cocoa Swollen Shoot Virus Disease (CSSVD)."""
    
    def __init__(self):
        """Initialise le détecteur en chargeant le modèle."""
        self.model = None
        self.feature_names = None
        self.load_model()
    
    def load_model(self):
        """Charge le modèle entraîné."""
        try:
            if os.path.exists(MODEL_FILE):
                with open(MODEL_FILE, 'rb') as f:
                    model_data = pickle.load(f)
                    self.model = model_data['model']
                    self.feature_names = model_data['feature_names']
                print(f"Modèle CSSVD chargé avec succès: {MODEL_FILE}")
                print(f"Caractéristiques utilisées: {self.feature_names}")
            else:
                print(f"ERREUR: Modèle non trouvé: {MODEL_FILE}")
        except Exception as e:
            print(f"ERREUR lors du chargement du modèle: {str(e)}")
            traceback.print_exc()
    
    def collect_environmental_data(self, parcel_geometry):
        """
        Collecte les données environnementales pour une parcelle.
        
        Args:
            parcel_geometry: Géométrie de la parcelle (polygon)
            
        Returns:
            dict: Données environnementales
        """
        try:
            # Pour l'instant, récupérons les données environnementales depuis les fichiers existants
            # Dans une version future, on pourrait les calculer directement à partir de la géométrie
            
            # Conversion de la géométrie en centroïde pour identifier la parcelle la plus proche
            centroid = parcel_geometry.centroid
            lat, lon = centroid.y, centroid.x
            
            # Recherche dans les données existantes pour trouver la parcelle la plus proche
            # Pour l'instant, on simule en assignant la parcelle avec les données environnementales les plus récentes
            env_data = self._get_latest_environmental_data()
            
            return env_data
        except Exception as e:
            print(f"ERREUR lors de la collecte des données environnementales: {str(e)}")
            traceback.print_exc()
            return None
    
    def _get_latest_environmental_data(self):
        """
        Obtient les données environnementales les plus récentes.
        Pour l'instant, simule la récupération des données.
        
        Returns:
            dict: Données environnementales
        """
        # Parcelles existantes avec des risques différents pour la démonstration
        env_samples = [
            # Parcelle à faible risque
            {
                'elevation_mean': 300.9, 
                'aspect_mean': 171.8, 
                'temp_mean': 26.4, 
                'precipitation_sum': 113.0, 
                'forest_distance': 430.0, 
                'forest_cover_pct': 10.9
            },
            # Parcelle à risque moyen
            {
                'elevation_mean': 215.9, 
                'aspect_mean': 133.6, 
                'temp_mean': 25.7, 
                'precipitation_sum': 131.0, 
                'forest_distance': 230.0, 
                'forest_cover_pct': 34.9
            },
            # Parcelle à risque élevé
            {
                'elevation_mean': 110.4, 
                'aspect_mean': 166.9, 
                'temp_mean': 24.1, 
                'precipitation_sum': 153.0, 
                'forest_distance': 45.0, 
                'forest_cover_pct': 69.6
            }
        ]
        
        # Retourner un échantillon aléatoire pour la démonstration
        import random
        return random.choice(env_samples)
    
    def predict_risk(self, env_data):
        """
        Prédit le risque CSSVD pour une parcelle.
        
        Args:
            env_data: Données environnementales
            
        Returns:
            dict: Résultats de prédiction
        """
        if self.model is None or self.feature_names is None:
            print("ERREUR: Modèle non chargé")
            return None
        
        try:
            # Extraire les caractéristiques dans l'ordre attendu
            features = []
            for feature in self.feature_names:
                if feature in env_data:
                    features.append(env_data[feature])
                else:
                    print(f"ATTENTION: Caractéristique manquante: {feature}")
                    features.append(0.0)  # Valeur par défaut
            
            # Prédiction
            features_array = np.array(features).reshape(1, -1)
            prediction = self.model.predict(features_array)[0]
            probas = self.model.predict_proba(features_array)[0]
            
            # Classes
            classes = self.model.classes_
            
            # Construire le résultat
            result = {
                'prediction': prediction,
                'probabilities': {class_name: float(prob) for class_name, prob in zip(classes, probas)},
            }
            
            # Calculer le score de risque (somme des probabilités des classes infectées)
            infection_classes = [c for c in classes if 'infected' in c]
            if infection_classes:
                infection_probs = [result['probabilities'][cls] for cls in infection_classes]
                result['risk_score'] = sum(infection_probs)
            else:
                result['risk_score'] = 0.0
            
            # Déterminer le niveau de risque
            if result['risk_score'] > 0.7:
                result['risk_level'] = "ÉLEVÉ"
            elif result['risk_score'] > 0.3:
                result['risk_level'] = "MOYEN"
            else:
                result['risk_level'] = "FAIBLE"
            
            # Générer une recommandation
            result['recommendation'] = self._generate_recommendation(
                result['prediction'], 
                result['risk_score'],
                result['risk_level']
            )
            
            return result
            
        except Exception as e:
            print(f"ERREUR lors de la prédiction: {str(e)}")
            traceback.print_exc()
            return None
    
    def _generate_recommendation(self, prediction, risk_score, risk_level):
        """
        Génère une recommandation basée sur la prédiction.
        
        Args:
            prediction: Classe prédite
            risk_score: Score de risque
            risk_level: Niveau de risque
            
        Returns:
            str: Recommandation
        """
        if risk_level == "ÉLEVÉ":
            if 'advanced' in prediction:
                return ("ALERTE CRITIQUE: Signes d'infection CSSVD avancée détectés. "
                        "Une inspection immédiate est nécessaire. Envisagez la mise en quarantaine "
                        "de cette parcelle pour éviter la propagation vers d'autres zones.")
            else:
                return ("ALERTE IMPORTANTE: Signes d'infection CSSVD précoce détectés. "
                        "Une inspection dans les 48 heures est recommandée. Préparez-vous à "
                        "des mesures de contrôle si l'infection est confirmée.")
        
        elif risk_level == "MOYEN":
            return ("SURVEILLANCE ACCRUE RECOMMANDÉE: Cette parcelle présente un risque modéré "
                    "de CSSVD. Augmentez la fréquence de surveillance et prévoyez une nouvelle "
                    "analyse dans 3-5 jours. Recherchez visuellement des signes de gonflement "
                    "des pousses ou de rougissement des feuilles.")
        
        else:  # FAIBLE
            return ("RISQUE FAIBLE: Cette parcelle ne présente pas de signes d'infection CSSVD "
                    "pour le moment. Maintenez votre calendrier habituel d'inspection et de "
                    "bonnes pratiques agricoles.")
    
    def analyze_parcel(self, parcel, db_session=None):
        """
        Analyse complète d'une parcelle pour la détection CSSVD.
        
        Args:
            parcel: Objet Parcel (de SQLAlchemy)
            db_session: Session SQLAlchemy (optionnel)
            
        Returns:
            dict: Résultats de l'analyse
        """
        try:
            # Vérifier si une analyse récente existe
            if db_session:
                from datetime import datetime, timedelta
                recent_cutoff = datetime.now() - timedelta(days=RECENT_ANALYSIS_DAYS)
                
                # Importer la classe Analysis localement pour éviter les problèmes circulaires
                from app import Analysis
                
                recent_analysis = db_session.query(Analysis).filter(
                    Analysis.parcel_id == parcel.id,
                    Analysis.analysis_date > recent_cutoff,
                    Analysis.cssvd_risk_score.isnot(None)  # S'assurer que l'analyse a des données CSSVD
                ).order_by(Analysis.analysis_date.desc()).first()
                
                if recent_analysis:
                    print(f"Analyse CSSVD récente trouvée pour la parcelle {parcel.id} ({parcel.name})")
                    return {
                        'parcel_id': parcel.id,
                        'parcel_name': parcel.name,
                        'analysis_id': recent_analysis.id,
                        'analysis_date': recent_analysis.analysis_date.isoformat(),
                        'prediction': recent_analysis.cssvd_prediction,
                        'risk_score': recent_analysis.cssvd_risk_score,
                        'risk_level': recent_analysis.cssvd_risk_level,
                        'recommendation': recent_analysis.cssvd_recommendation,
                        'is_recent': True
                    }
            
            # Si aucune analyse récente n'est trouvée, effectuer une nouvelle analyse
            print(f"Effectuant une nouvelle analyse CSSVD pour la parcelle {parcel.id} ({parcel.name})")
            
            # Convertir la géométrie PostGIS en objet Shapely
            from geoalchemy2.shape import to_shape
            parcel_shape = to_shape(parcel.geometry)
            
            # Collecter les données environnementales
            env_data = self.collect_environmental_data(parcel_shape)
            if not env_data:
                return {
                    'error': 'Données environnementales non disponibles',
                    'parcel_id': parcel.id,
                    'parcel_name': parcel.name,
                }
            
            # Prédire le risque
            prediction_result = self.predict_risk(env_data)
            if not prediction_result:
                return {
                    'error': 'Erreur lors de la prédiction',
                    'parcel_id': parcel.id,
                    'parcel_name': parcel.name,
                }
            
            # Préparer le résultat
            result = {
                'parcel_id': parcel.id,
                'parcel_name': parcel.name,
                'prediction': prediction_result['prediction'],
                'probabilities': prediction_result['probabilities'],
                'risk_score': prediction_result['risk_score'],
                'risk_level': prediction_result['risk_level'],
                'recommendation': prediction_result['recommendation'],
                'is_new': True,
                'environmental_data': env_data
            }
            
            # Si une session DB est fournie, enregistrer les résultats
            if db_session:
                from app import Analysis
                
                # Créer ou mettre à jour l'analyse
                analysis = Analysis(
                    parcel_id=parcel.id,
                    analysis_date=datetime.now(),
                    cssvd_prediction=prediction_result['prediction'],
                    cssvd_risk_score=prediction_result['risk_score'],
                    cssvd_risk_level=prediction_result['risk_level'],
                    cssvd_recommendation=prediction_result['recommendation']
                )
                
                db_session.add(analysis)
                db_session.commit()
                
                result['analysis_id'] = analysis.id
                result['analysis_date'] = analysis.analysis_date.isoformat()
            
            return result
            
        except Exception as e:
            print(f"ERREUR lors de l'analyse de la parcelle: {str(e)}")
            traceback.print_exc()
            return {
                'error': str(e),
                'parcel_id': parcel.id if parcel else None,
                'parcel_name': parcel.name if parcel else None,
            }


# Singleton detector
_detector = None

def get_detector():
    """
    Obtient l'instance du détecteur CSSVD.
    
    Returns:
        CSVDDetector: Instance du détecteur
    """
    global _detector
    if _detector is None:
        _detector = CSVDDetector()
    return _detector


# Test stand-alone
if __name__ == "__main__":
    detector = get_detector()
    # Test avec des données environnementales simulées
    test_data = {
        'elevation_mean': 110.4, 
        'aspect_mean': 166.9, 
        'temp_mean': 24.1, 
        'precipitation_sum': 153.0, 
        'forest_distance': 45.0, 
        'forest_cover_pct': 69.6
    }
    result = detector.predict_risk(test_data)
    print("\nRésultat de prédiction:")
    for key, value in result.items():
        print(f"{key}: {value}")
