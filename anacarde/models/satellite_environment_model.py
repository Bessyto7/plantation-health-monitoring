"""
Module d'analyse satellitaire et environnementale pour la détection de l'anthracnose sur l'anacarde.

Ce module implémente des modèles pour analyser les séries temporelles de NDVI/NDWI
et les données météorologiques afin de détecter les conditions favorables à l'anthracnose.
"""

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
import os
import datetime
import joblib
import logging

# Version simplifiée sans dépendance à TensorFlow
# Commenté pour éviter l'erreur d'importation
# from tensorflow.keras.models import Sequential
# from tensorflow.keras.layers import Dense, LSTM, Conv1D, MaxPooling1D, Flatten
# from tensorflow.keras.optimizers import Adam

class SatelliteEnvironmentModel:
    """
    Modèle d'analyse des données satellitaires et environnementales pour la détection 
    des conditions favorables à l'anthracnose.
    """
    
    def __init__(self, model_type='lstm', window_size=14, model_path=None):
        """
        Initialise le modèle d'analyse satellite-environnement.
        
        Args:
            model_type (str): Type de modèle ('lstm' ou 'cnn1d')
            window_size (int): Taille de la fenêtre pour les séries temporelles
            model_path (str): Chemin vers un modèle pré-entraîné
        """
        self.model_type = model_type
        self.window_size = window_size
        self.model = None
        self.scaler = MinMaxScaler()
        
        # Charger un modèle existant si spécifié
        if model_path and os.path.exists(model_path):
            try:
                self.model = self.load_model(model_path)
            except Exception as e:
                print(f"Erreur lors du chargement du modèle: {str(e)}")
    
    def build_model(self, input_shape):
        """
        Construit l'architecture du modèle.
        
        Args:
            input_shape (tuple): Forme des données d'entrée
            
        Returns:
            model: Modèle compilé
        """
        if self.model_type == 'lstm':
            model = Sequential()
            model.add(LSTM(50, return_sequences=True, input_shape=input_shape))
            model.add(Dropout(0.2))
            model.add(LSTM(50, return_sequences=False))
            model.add(Dropout(0.2))
            model.add(Dense(25))
            model.add(Dense(1, activation='sigmoid'))
            model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])
            
        elif self.model_type == 'cnn1d':
            model = Sequential()
            model.add(Conv1D(filters=64, kernel_size=3, activation='relu', input_shape=input_shape))
            model.add(MaxPooling1D(pool_size=2))
            model.add(Dropout(0.2))
            model.add(Conv1D(filters=32, kernel_size=3, activation='relu'))
            model.add(MaxPooling1D(pool_size=2))
            model.add(Flatten())
            model.add(Dense(50, activation='relu'))
            model.add(Dropout(0.2))
            model.add(Dense(1, activation='sigmoid'))
            model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])
            
        else:
            raise ValueError(f"Type de modèle non supporté: {self.model_type}")
            
        return model
    
    def prepare_data(self, data):
        """
        Prépare les données pour le modèle.
        
        Args:
            data (DataFrame): DataFrame avec colonnes pour NDVI, NDWI, 
                             température, humidité, précipitations et dates
                             
        Returns:
            X: Données d'entrée formatées pour le modèle
            scaler: Scaler utilisé pour normaliser les données
        """
        # Assurez-vous que les données sont triées par date
        if 'date' in data.columns:
            data = data.sort_values('date')
        
        # Sélectionner les caractéristiques pertinentes
        features = ['ndvi_mean', 'ndwi_mean', 'temperature', 'humidity', 'precipitation']
        available_features = [f for f in features if f in data.columns]
        
        if not available_features:
            raise ValueError("Aucune caractéristique requise trouvée dans les données")
        
        # Normaliser les données
        X = data[available_features].values
        X = self.scaler.fit_transform(X)
        
        # Créer des séquences de taille window_size
        X_sequences = []
        for i in range(len(X) - self.window_size + 1):
            X_sequences.append(X[i:i+self.window_size])
        
        return np.array(X_sequences)
    
    def train(self, train_data, labels, epochs=50, batch_size=32, validation_split=0.2):
        """
        Entraîne le modèle sur les données fournies.
        
        Args:
            train_data (DataFrame): Données d'entraînement
            labels (array): Étiquettes (0: conditions non favorables, 1: conditions favorables)
            epochs (int): Nombre d'époques d'entraînement
            batch_size (int): Taille du batch
            validation_split (float): Proportion de données pour la validation
            
        Returns:
            history: Historique d'entraînement
        """
        # Préparation des données
        X = self.prepare_data(train_data)
        
        # Construire le modèle si ce n'est pas déjà fait
        if self.model is None:
            input_shape = (X.shape[1], X.shape[2])
            self.model = self.build_model(input_shape)
        
        # Entraînement
        history = self.model.fit(
            X, labels, 
            epochs=epochs, 
            batch_size=batch_size,
            validation_split=validation_split
        )
        
        return history
    
    def predict(self, data):
        """
        Prédit les conditions favorables à l'anthracnose.
        
        Args:
            data (DataFrame): Données pour la prédiction
            
        Returns:
            predictions: Probabilités de conditions favorables
        """
        if self.model is None:
            raise ValueError("Le modèle n'a pas été entraîné ou chargé")
        
        X = self.prepare_data(data)
        return self.model.predict(X)
    
    def save_model(self, model_path):
        """
        Enregistre le modèle.
        
        Args:
            model_path (str): Chemin où enregistrer le modèle
        """
        if self.model is None:
            raise ValueError("Aucun modèle à enregistrer")
        
        # Créer le répertoire si nécessaire
        os.makedirs(os.path.dirname(model_path), exist_ok=True)


class AnthracnoseRiskDetector:
    """
    Détecteur de risque d'anthracnose basé sur les données environnementales et satellitaires.
    
    Cette classe évalue le risque d'anthracnose en combinant l'analyse des images satellites
    et des données météorologiques.
    
    Version simplifiée qui ne dépend pas de TensorFlow
    """
    
    def __init__(self, use_ml_model=False, model_path=None):
        """
        Initialise le détecteur de risque d'anthracnose.
        
        Args:
            use_ml_model (bool): Utiliser un modèle ML ou une approche basée sur des règles
            model_path (str): Chemin vers un modèle pré-entraîné
        """
        # Force l'utilisation de l'approche basée sur des règles (pas de ML)
        self.use_ml_model = False  # Désactivé dans cette version simplifiée
        self.model_path = model_path
        self.model = None
        self.logger = logging.getLogger('anacarde.risk_detector')
        
        # Définir les seuils de détection de l'anthracnose
        self.temp_lower_threshold = 22.0  # °C
        self.temp_upper_threshold = 32.0  # °C
        self.humidity_threshold = 90.0    # %
        self.ndvi_threshold = 0.4         # indice NDVI (négatif = déclin)
    
    def calculate_risk_rule_based(self, ndvi_mean, ndvi_trend, temperature, humidity, precipitation):
        """
        Calcule le risque d'anthracnose basé sur des règles prédéfinies.
        
        Args:
            ndvi_mean (float): Valeur moyenne de NDVI
            ndvi_trend (float): Tendance du NDVI (négatif = déclin)
            temperature (float): Température moyenne (°C)
            humidity (float): Humidité relative moyenne (%)
            precipitation (float): Précipitations cumulées (mm)
            
        Returns:
            dict: Niveau de risque et score
        """
        # Initialiser les scores pour chaque facteur
        ndvi_score = 0
        temp_score = 0
        humidity_score = 0
        precip_score = 0
        
        # Évaluer NDVI (la santé de la végétation)
        if ndvi_mean < 0.3:
            ndvi_score = 3  # Végétation en mauvais état, risque élevé
        elif ndvi_mean < 0.5:
            ndvi_score = 2  # Végétation en état moyen
        else:
            ndvi_score = 1  # Végétation en bon état, risque faible
            
        # Appliquer un modificateur basé sur la tendance
        if ndvi_trend < -0.05:
            ndvi_score += 1  # Tendance à la baisse = augmentation du risque
            
        # Évaluer la température
        if 22 <= temperature <= 32:
            temp_score = 3  # Plage optimale pour l'anthracnose
        elif temperature < 18 or temperature > 35:
            temp_score = 1  # Hors de la plage favorable
        else:
            temp_score = 2  # Plage marginale
            
        # Évaluer l'humidité
        if humidity >= 90:
            humidity_score = 3  # Très favorable à l'anthracnose
        elif humidity >= 80:
            humidity_score = 2  # Modérément favorable
        else:
            humidity_score = 1  # Peu favorable
            
        # Évaluer les précipitations
        if precipitation > 100:
            precip_score = 3  # Fortes précipitations, risque élevé
        elif precipitation > 50:
            precip_score = 2  # Précipitations modérées
        else:
            precip_score = 1  # Faibles précipitations
        
        # Calculer le score global pondéré
        # Poids: Humidité (40%), Température (30%), NDVI (20%), Précipitations (10%)
        risk_score = (humidity_score * 0.4 + temp_score * 0.3 + 
                      ndvi_score * 0.2 + precip_score * 0.1) * 100 / 3
        
        # Déterminer le niveau de risque
        if risk_score >= 75:
            risk_level = "ÉLEVÉ"
        elif risk_score >= 45:
            risk_level = "MOYEN"
        else:
            risk_level = "FAIBLE"
        
        return {
            "risk_level": risk_level,
            "risk_percentage": round(risk_score),
            "factors": {
                "ndvi": ndvi_score,
                "temperature": temp_score,
                "humidity": humidity_score,
                "precipitation": precip_score
            }
        }
    
    def predict_risk(self, vegetation_data, weather_data):
        """
        Prédit le risque d'anthracnose en utilisant l'approche basée sur des règles.
        Version simplifiée sans dépendance à TensorFlow.
        
        Args:
            vegetation_data (dict): Données de végétation
            weather_data (dict): Données météorologiques
            
        Returns:
            dict: Résultat de l'analyse avec niveau et pourcentage de risque
        """
        # Extraire les valeurs nécessaires pour l'analyse basée sur des règles
        ndvi_data = vegetation_data.get('ndvi', {}) 
        ndvi_mean = ndvi_data.get('mean', 0.5) if isinstance(ndvi_data, dict) else 0.5
        
        # Calculer la tendance du NDVI (en baisse = mauvais signe)
        ndvi_time_series = vegetation_data.get('time_series', [])
        if ndvi_time_series and len(ndvi_time_series) >= 2:
            # Calculer la pente de la régression linéaire sur les 10 derniers jours
            recent_values = [item.get('ndvi', ndvi_mean) for item in ndvi_time_series[-10:]]
            if len(recent_values) >= 2:
                x = np.array(range(len(recent_values)))
                slope = np.polyfit(x, recent_values, 1)[0]
                ndvi_trend = slope * 100  # Convertir en pourcentage de changement
            else:
                ndvi_trend = 0
        else:
            ndvi_trend = 0
            
        # Extraire les données météo
        temp = weather_data.get('temperature', {}).get('mean', 25) if isinstance(weather_data.get('temperature'), dict) else 25
        humidity = weather_data.get('humidity', {}).get('mean', 70) if isinstance(weather_data.get('humidity'), dict) else 70
        precip = weather_data.get('precipitation', {}).get('daily_sum', 0) if isinstance(weather_data.get('precipitation'), dict) else 0
        
        # Calcul basé sur des règles
        rule_based_result = self.calculate_risk_rule_based(
            ndvi_mean, ndvi_trend, temp, humidity, precip
        )
        
        # Version simplifiée: utiliser uniquement l'approche basée sur des règles
        return rule_based_result
        
    def _load_model(self, model_path):
        """
        Charge un modèle d'apprentissage automatique pré-entraîné.
        Version simplifiée qui ne fait rien.
        
        Args:
            model_path (str): Chemin vers le modèle
            
        Returns:
            None: Cette version ne charge pas de modèle
        """
        self.logger.warning("Chargement de modèle ML désactivé dans la version simplifiée")
        return None

    
    def get_recommendation(self, risk_level, risk_factors):
        """
        Génère une recommandation basée sur le niveau de risque.
        
        Args:
            risk_level (str): Niveau de risque (FAIBLE, MOYEN, ÉLEVÉ)
            risk_factors (dict): Facteurs de risque
            
        Returns:
            str: Recommandation
        """
        if risk_level == "ÉLEVÉ":
            return ("ALERTE: Risque élevé d'anthracnose détecté. Inspectez immédiatement vos arbres "
                   "et envisagez un traitement préventif. Les conditions actuelles sont très favorables "
                   "au développement de la maladie.")
        elif risk_level == "MOYEN":
            return ("SURVEILLANCE REQUISE: Risque modéré d'anthracnose. Surveillez attentivement "
                   "vos arbres, en particulier si l'humidité reste élevée. Envisagez des mesures "
                   "préventives si vous constatez des symptômes.")
        else:
            return ("RISQUE FAIBLE: Les conditions actuelles ne sont pas favorables au développement "
                   "de l'anthracnose. Continuez la surveillance habituelle de vos parcelles.")
