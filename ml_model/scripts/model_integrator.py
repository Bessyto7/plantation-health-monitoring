"""
Script pour l'intégration du modèle de détection CSSVD dans l'application de surveillance.
Ce script fournit une interface entre le modèle de deep learning entraîné et l'application web,
permettant d'analyser les parcelles et de générer des prédictions.
"""

import os
import sys
import json
import numpy as np
import tensorflow as tf
from tensorflow.keras.models import load_model
from datetime import datetime
import cv2

# Ajouter le répertoire parent au path
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(parent_dir)

# Importer les modules nécessaires
from src.satellite_imagery import SatelliteImageProcessor, initialize_earth_engine
from ml_model.scripts.data_preprocessor import ImagePreprocessor

# Configuration
MODELS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'models'))
DB_URI = 'postgresql://postgres:postgis663@localhost:5001/cacao_surveillance'

class CSVDPredictor:
    """Classe pour l'intégration du modèle de détection CSSVD dans l'application."""
    
    def __init__(self, model_path, db_uri=DB_URI):
        """
        Initialise le prédicteur CSSVD.
        
        Args:
            model_path: Chemin vers le modèle entraîné
            db_uri: URI de connexion à la base de données
        """
        self.model_path = model_path
        self.db_uri = db_uri
        
        # Charger le modèle
        try:
            self.model = load_model(model_path)
            print(f"Modèle chargé depuis {model_path}")
        except Exception as e:
            print(f"Erreur lors du chargement du modèle: {str(e)}")
            self.model = None
        
        # Charger les métadonnées du modèle
        metadata_path = os.path.splitext(model_path)[0] + "_metadata.json"
        if os.path.exists(metadata_path):
            with open(metadata_path, 'r') as f:
                self.metadata = json.load(f)
            print(f"Métadonnées chargées: {self.metadata}")
        else:
            print("Métadonnées non trouvées, utilisation des valeurs par défaut")
            self.metadata = {
                'input_shape': (224, 224, 3),
                'num_classes': 3
            }
        
        # Initialiser le préprocesseur
        self.preprocessor = ImagePreprocessor(target_size=self.metadata.get('input_shape', (224, 224))[:2])
        
        # Initialiser le processeur d'images satellites
        self.satellite_processor = SatelliteImageProcessor(db_uri)
        initialize_earth_engine()
        
        # Définir les classes
        self.classes = ['healthy', 'infected_early', 'infected_advanced']
        
        print("Prédicteur CSSVD initialisé")
    
    def preprocess_satellite_image(self, image_array):
        """
        Prétraite une image satellite pour l'inférence.
        
        Args:
            image_array: Array numpy de l'image satellite
            
        Returns:
            Image prétraitée prête pour le modèle
        """
        # Redimensionner
        input_shape = self.metadata.get('input_shape', (224, 224, 3))
        image = cv2.resize(image_array, (input_shape[1], input_shape[0]))
        
        # Normaliser
        image = image.astype(np.float32) / 255.0
        
        # Ajouter la dimension du batch
        image = np.expand_dims(image, axis=0)
        
        return image
    
    def predict_parcel(self, parcel_id):
        """
        Analyse une parcelle et prédit son état de santé concernant le CSSVD.
        
        Args:
            parcel_id: ID de la parcelle à analyser
            
        Returns:
            Dictionnaire contenant les résultats de l'analyse
        """
        try:
            # Vérifier que le modèle est chargé
            if self.model is None:
                return {'error': 'Modèle non chargé'}
            
            # Importer les modèles depuis app.py
            from src.app import Parcel, Analysis, db
            
            # Récupérer la parcelle
            parcel = db.session.query(Parcel).filter_by(id=parcel_id).first()
            if not parcel:
                return {'error': 'Parcelle non trouvée'}
            
            # Récupérer la dernière analyse
            analysis = db.session.query(Analysis).filter_by(parcel_id=parcel_id).order_by(Analysis.analysis_date.desc()).first()
            
            # Si pas d'analyse existante, en faire une nouvelle
            if not analysis:
                # Convertir la géométrie PostGIS en format GeoJSON
                from geoalchemy2.shape import to_shape
                geom = to_shape(parcel.geometry)
                coords = [[[p[0], p[1]] for p in geom.exterior.coords]]
                
                # Analyser la parcelle avec le processeur satellite
                analysis_results = self.satellite_processor.analyze_parcel(parcel_id, coords)
                
                # Récupérer la nouvelle analyse créée
                analysis = db.session.query(Analysis).filter_by(parcel_id=parcel_id).order_by(Analysis.analysis_date.desc()).first()
            
            # Télécharger l'image RGB
            import tempfile
            import requests
            from PIL import Image
            
            # Créer un fichier temporaire pour l'image
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as temp_file:
                temp_path = temp_file.name
            
            # Télécharger l'image
            response = requests.get(analysis.image_path, stream=True)
            if response.status_code == 200:
                with open(temp_path, 'wb') as f:
                    for chunk in response.iter_content(1024):
                        f.write(chunk)
            else:
                return {'error': f"Impossible de télécharger l'image: {response.status_code}"}
            
            # Charger l'image
            try:
                image = cv2.imread(temp_path)
                image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            finally:
                # Supprimer le fichier temporaire
                os.unlink(temp_path)
            
            # Prétraiter l'image
            preprocessed_image = self.preprocess_satellite_image(image)
            
            # Faire la prédiction
            prediction = self.model.predict(preprocessed_image)[0]
            
            # Obtenir la classe prédite
            predicted_class_idx = np.argmax(prediction)
            predicted_class = self.classes[predicted_class_idx]
            confidence = float(prediction[predicted_class_idx])
            
            # Préparer les résultats
            results = {
                'parcel_id': parcel_id,
                'analysis_date': datetime.now().isoformat(),
                'prediction': predicted_class,
                'confidence': confidence,
                'probabilities': {
                    self.classes[i]: float(prediction[i])
                    for i in range(len(self.classes))
                },
                'health_metrics': {
                    'ndvi': analysis.ndvi_mean,
                    'ndwi': analysis.ndwi_mean
                }
            }
            
            # Déterminer l'état de santé et les recommandations
            if predicted_class == 'healthy':
                results['health_status'] = 'Sain'
                results['recommendation'] = 'Continuer les pratiques agricoles normales.'
            elif predicted_class == 'infected_early':
                results['health_status'] = 'Infection précoce possible'
                results['recommendation'] = 'Inspecter visuellement la parcelle pour confirmer. Isoler les plants suspects.'
            else:  # infected_advanced
                results['health_status'] = 'Infection avancée probable'
                results['recommendation'] = 'Action immédiate requise: inspecter, isoler, et contacter un expert agricole.'
            
            return results
            
        except Exception as e:
            print(f"Erreur lors de la prédiction: {str(e)}")
            import traceback
            traceback.print_exc()
            return {'error': str(e)}
    
    def batch_predict_parcels(self, parcel_ids=None, max_parcels=10):
        """
        Analyse plusieurs parcelles en batch.
        
        Args:
            parcel_ids: Liste d'IDs de parcelles, ou None pour toutes
            max_parcels: Nombre maximum de parcelles à analyser
            
        Returns:
            Liste des résultats d'analyse
        """
        try:
            # Importer les modèles depuis app.py
            from src.app import Parcel, db
            
            # Récupérer les parcelles
            query = db.session.query(Parcel)
            if parcel_ids:
                query = query.filter(Parcel.id.in_(parcel_ids))
            parcels = query.limit(max_parcels).all()
            
            results = []
            for parcel in parcels:
                result = self.predict_parcel(parcel.id)
                results.append(result)
            
            return results
            
        except Exception as e:
            print(f"Erreur lors de la prédiction par lots: {str(e)}")
            return [{'error': str(e)}]
    
    def get_risk_map_data(self, parcel_ids=None):
        """
        Génère les données pour une carte de risque.
        
        Args:
            parcel_ids: Liste d'IDs de parcelles, ou None pour toutes
            
        Returns:
            Données GeoJSON pour la carte de risque
        """
        try:
            # Importer les modèles depuis app.py
            from src.app import Parcel, db
            from geoalchemy2.shape import to_shape
            import geojson
            
            # Récupérer les parcelles
            query = db.session.query(Parcel)
            if parcel_ids:
                query = query.filter(Parcel.id.in_(parcel_ids))
            parcels = query.all()
            
            # Prédire pour chaque parcelle
            features = []
            for parcel in parcels:
                # Prédire
                prediction = self.predict_parcel(parcel.id)
                
                # Créer la géométrie GeoJSON
                geom = to_shape(parcel.geometry)
                geometry = geojson.Polygon(coordinates=[[[p[0], p[1]] for p in geom.exterior.coords]])
                
                # Déterminer la couleur selon la prédiction
                if 'prediction' in prediction:
                    if prediction['prediction'] == 'healthy':
                        color = '#4CAF50'  # Vert
                    elif prediction['prediction'] == 'infected_early':
                        color = '#FFC107'  # Jaune/orange
                    else:  # infected_advanced
                        color = '#F44336'  # Rouge
                else:
                    color = '#9E9E9E'  # Gris (erreur)
                
                # Créer la feature
                feature = geojson.Feature(
                    id=parcel.id,
                    geometry=geometry,
                    properties={
                        'name': parcel.name,
                        'status': prediction.get('health_status', 'Inconnu'),
                        'confidence': prediction.get('confidence', 0),
                        'ndvi': prediction.get('health_metrics', {}).get('ndvi', 0),
                        'color': color
                    }
                )
                features.append(feature)
            
            # Créer la collection de features
            feature_collection = geojson.FeatureCollection(features)
            
            return feature_collection
            
        except Exception as e:
            print(f"Erreur lors de la génération de la carte de risque: {str(e)}")
            return {'error': str(e)}

# Fonction principale
def main():
    # Exemple d'utilisation
    latest_model = max(
        [f for f in os.listdir(MODELS_DIR) if f.endswith('.h5')],
        key=lambda f: os.path.getmtime(os.path.join(MODELS_DIR, f)),
        default=None
    )
    
    if latest_model:
        model_path = os.path.join(MODELS_DIR, latest_model)
        predictor = CSVDPredictor(model_path)
        
        # Tester la prédiction sur une parcelle (si elle existe)
        from src.app import Parcel, db
        parcels = db.session.query(Parcel).limit(1).all()
        if parcels:
            result = predictor.predict_parcel(parcels[0].id)
            print(f"Résultat de la prédiction: {json.dumps(result, indent=2)}")
    else:
        print("Aucun modèle trouvé dans le répertoire des modèles")

if __name__ == "__main__":
    main()
