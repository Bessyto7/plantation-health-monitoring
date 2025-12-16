"""
Script pour construire le modèle hybride de détection du CSSVD.
Ce modèle combine:
1. Un modèle CNN pour l'analyse des images satellite (RGB et NDVI)
2. Un modèle MaxEnt pour l'analyse des variables environnementales
3. Un système de fusion des prédictions pour produire le risque final

Cette approche est basée sur les résultats de recherche scientifique sur la détection du CSSVD.
"""

import os
import sys
import json
import numpy as np
import pickle
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import tensorflow as tf
from tensorflow.keras.models import Model, load_model, Sequential
from tensorflow.keras.layers import Input, Conv2D, MaxPooling2D, Flatten, Dense, Dropout, concatenate
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.applications import ResNet50
from tensorflow.keras.optimizers import Adam
import pandas as pd
import maxentpy  # Note: Ce package devra être installé

# Ajouter les répertoires au path pour les importations
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(parent_dir)

# Configuration des chemins
ML_DIR = os.path.join(parent_dir, 'ml_model')
DATA_DIR = os.path.join(ML_DIR, 'data')
RAW_IMG_DIR = os.path.join(DATA_DIR, 'raw')
ENV_DATA_DIR = os.path.join(DATA_DIR, 'environmental')
PROCESSED_DIR = os.path.join(DATA_DIR, 'processed')
MODELS_DIR = os.path.join(ML_DIR, 'models')

# Assurez-vous que les répertoires existent
for d in [DATA_DIR, PROCESSED_DIR, MODELS_DIR]:
    os.makedirs(d, exist_ok=True)

class CNNImageModel:
    """Modèle CNN pour l'analyse des images satellite."""
    
    def __init__(self, input_shape=(224, 224, 3)):
        self.input_shape = input_shape
        self.model = None
    
    def build_model(self):
        """Construction du modèle CNN basé sur un ResNet50 pré-entraîné."""
        # Utiliser un modèle pré-entraîné comme base
        base_model = ResNet50(weights='imagenet', include_top=False, 
                              input_shape=self.input_shape)
        
        # Geler les couches de base
        for layer in base_model.layers:
            layer.trainable = False
        
        # Ajouter nos propres couches pour la classification
        x = base_model.output
        x = GlobalAveragePooling2D()(x)
        x = Dense(256, activation='relu')(x)
        x = Dropout(0.5)(x)
        predictions = Dense(3, activation='softmax')(x)  # 3 classes: healthy, early, advanced
        
        # Modèle final
        self.model = Model(inputs=base_model.input, outputs=predictions)
        self.model.compile(optimizer=Adam(learning_rate=0.0001),
                          loss='categorical_crossentropy',
                          metrics=['accuracy'])
        
        return self.model
    
    def prepare_data_generators(self, train_dir, valid_dir, batch_size=32):
        """Préparation des générateurs de données pour l'entraînement."""
        # Augmentation des données pour l'entraînement
        train_datagen = ImageDataGenerator(
            rescale=1./255,
            rotation_range=20,
            width_shift_range=0.2,
            height_shift_range=0.2,
            shear_range=0.2,
            zoom_range=0.2,
            horizontal_flip=True,
            fill_mode='nearest'
        )
        
        # Validation sans augmentation
        valid_datagen = ImageDataGenerator(rescale=1./255)
        
        # Flux de données d'entraînement
        train_generator = train_datagen.flow_from_directory(
            train_dir,
            target_size=(self.input_shape[0], self.input_shape[1]),
            batch_size=batch_size,
            class_mode='categorical'
        )
        
        # Flux de données de validation
        valid_generator = valid_datagen.flow_from_directory(
            valid_dir,
            target_size=(self.input_shape[0], self.input_shape[1]),
            batch_size=batch_size,
            class_mode='categorical'
        )
        
        return train_generator, valid_generator
    
    def train(self, train_generator, valid_generator, epochs=20):
        """Entraînement du modèle CNN."""
        if self.model is None:
            self.build_model()
        
        history = self.model.fit(
            train_generator,
            steps_per_epoch=train_generator.samples // train_generator.batch_size,
            validation_data=valid_generator,
            validation_steps=valid_generator.samples // valid_generator.batch_size,
            epochs=epochs
        )
        
        return history
    
    def save(self, model_path):
        """Sauvegarde du modèle entraîné."""
        self.model.save(model_path)
    
    def load(self, model_path):
        """Chargement d'un modèle entraîné."""
        self.model = load_model(model_path)
        return self.model
    
    def predict(self, img):
        """Prédiction pour une image."""
        if self.model is None:
            raise Exception("Le modèle doit être construit ou chargé avant de faire des prédictions.")
        
        # Redimensionner et prétraiter l'image
        img = tf.image.resize(img, (self.input_shape[0], self.input_shape[1]))
        img = img / 255.0  # Normalisation
        img = np.expand_dims(img, axis=0)  # Ajouter la dimension de batch
        
        # Prédiction
        preds = self.model.predict(img)
        return preds[0]  # Retourner les probabilités pour chaque classe

class MaxEntEnvironmentalModel:
    """Modèle MaxEnt pour l'analyse des variables environnementales."""
    
    def __init__(self):
        self.model = None
        self.feature_names = None
    
    def prepare_data(self, env_data_dir, label_file=None):
        """
        Prépare les données environnementales pour le modèle MaxEnt.
        
        Args:
            env_data_dir: Répertoire contenant les données environnementales
            label_file: Fichier contenant les étiquettes des parcelles
            
        Returns:
            Données préparées pour MaxEnt
        """
        # Charger les données environnementales
        features = []
        parcel_ids = []
        
        # Parcourir les répertoires de parcelles
        for item in os.listdir(env_data_dir):
            if item.startswith('parcel_'):
                parcel_dir = os.path.join(env_data_dir, item)
                env_file = os.path.join(parcel_dir, 'environmental_data.json')
                
                if os.path.exists(env_file):
                    with open(env_file, 'r') as f:
                        env_data = json.load(f)
                    
                    # Extraire les caractéristiques importantes
                    feature_dict = {
                        'elevation_mean': env_data['elevation']['elevation_mean'],
                        'aspect_mean': env_data['elevation']['aspect_mean'],
                        'temp_mean': env_data['climate']['temp_mean'],
                        'precipitation_sum': env_data['climate']['precipitation_sum'],
                        'forest_distance': env_data['forest']['forest_distance'],
                        'forest_cover_pct': env_data['forest']['forest_cover_pct']
                    }
                    
                    features.append(feature_dict)
                    parcel_ids.append(env_data['parcel_id'])
        
        # Convertir en DataFrame
        df = pd.DataFrame(features)
        self.feature_names = df.columns.tolist()
        
        # Si un fichier d'étiquettes est fourni, fusionner avec les données
        if label_file and os.path.exists(label_file):
            labels_df = pd.read_csv(label_file)
            # Supposer que labels_df a les colonnes 'parcel_id' et 'label'
            df_with_labels = pd.DataFrame({'parcel_id': parcel_ids})
            df_with_labels = pd.concat([df_with_labels, df], axis=1)
            df_with_labels = df_with_labels.merge(labels_df, on='parcel_id', how='left')
            
            # Séparer les caractéristiques et les étiquettes
            X = df_with_labels[self.feature_names].values
            y = df_with_labels['label'].values
            
            return X, y, parcel_ids
        
        return df.values, None, parcel_ids
    
    def train(self, X, y=None):
        """
        Entraîne le modèle MaxEnt.
        Si y est None, utilise seulement les données de présence (parcelles connues infectées).
        """
        # Pour simplifier, nous utilisons un RandomForestClassifier comme proxy pour MaxEnt
        # Dans une implémentation réelle, vous utiliseriez le vrai package MaxEnt
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        
        if y is not None:
            # Si des étiquettes sont fournies, entraîner un classificateur supervisé
            self.model.fit(X, y)
        else:
            # Sinon, simuler un modèle de présence uniquement comme MaxEnt
            # Ceci est une simplification et devrait être remplacé par le vrai MaxEnt
            # Dans ce cas, nous supposons que toutes les données sont positives (présence)
            y_pseudo = np.ones(X.shape[0])
            self.model.fit(X, y_pseudo)
        
        return self.model
    
    def predict(self, X):
        """Prédiction pour les caractéristiques environnementales."""
        if self.model is None:
            raise Exception("Le modèle doit être entraîné avant de faire des prédictions.")
        
        # Pour un classificateur: probabilités de classe
        probs = self.model.predict_proba(X)
        
        # Pour MaxEnt: score d'habitat favorable
        # Dans une vraie implémentation MaxEnt, vous auriez un score de 0 à 1
        # indiquant la probabilité de présence
        
        return probs
    
    def save(self, model_path):
        """Sauvegarde du modèle entraîné."""
        with open(model_path, 'wb') as f:
            pickle.dump({
                'model': self.model,
                'feature_names': self.feature_names
            }, f)
    
    def load(self, model_path):
        """Chargement d'un modèle entraîné."""
        with open(model_path, 'rb') as f:
            data = pickle.load(f)
            self.model = data['model']
            self.feature_names = data['feature_names']
        return self.model

class HybridCSVDModel:
    """
    Modèle hybride combinant le modèle CNN (images) et le modèle MaxEnt (variables environnementales)
    pour la détection du CSSVD.
    """
    
    def __init__(self):
        self.cnn_model = CNNImageModel()
        self.maxent_model = MaxEntEnvironmentalModel()
        self.weights = {
            'cnn': 0.6,  # Poids du modèle CNN (images)
            'maxent': 0.4  # Poids du modèle MaxEnt (environnement)
        }
    
    def train(self, img_train_dir, img_valid_dir, env_data_dir, label_file=None, 
              cnn_epochs=20, save_dir=None):
        """
        Entraîne les deux composants du modèle hybride.
        
        Args:
            img_train_dir: Répertoire contenant les images d'entraînement
            img_valid_dir: Répertoire contenant les images de validation
            env_data_dir: Répertoire contenant les données environnementales
            label_file: Fichier contenant les étiquettes (optionnel)
            cnn_epochs: Nombre d'époques pour l'entraînement CNN
            save_dir: Répertoire pour sauvegarder les modèles (optionnel)
        """
        # 1. Entraîner le modèle CNN
        print("Entraînement du modèle CNN...")
        train_gen, valid_gen = self.cnn_model.prepare_data_generators(img_train_dir, img_valid_dir)
        cnn_history = self.cnn_model.train(train_gen, valid_gen, epochs=cnn_epochs)
        
        # 2. Entraîner le modèle MaxEnt
        print("Entraînement du modèle MaxEnt...")
        X, y, parcel_ids = self.maxent_model.prepare_data(env_data_dir, label_file)
        self.maxent_model.train(X, y)
        
        # 3. Sauvegarder les modèles si un répertoire est spécifié
        if save_dir:
            os.makedirs(save_dir, exist_ok=True)
            self.cnn_model.save(os.path.join(save_dir, 'cnn_model.h5'))
            self.maxent_model.save(os.path.join(save_dir, 'maxent_model.pkl'))
            
            # Sauvegarder les poids de fusion
            with open(os.path.join(save_dir, 'fusion_weights.json'), 'w') as f:
                json.dump(self.weights, f)
        
        return {
            'cnn_history': cnn_history,
            'maxent_model': self.maxent_model.model
        }
    
    def load_models(self, model_dir):
        """
        Charge les modèles entraînés à partir du répertoire spécifié.
        
        Args:
            model_dir: Répertoire contenant les modèles sauvegardés
        """
        # Charger le modèle CNN
        cnn_path = os.path.join(model_dir, 'cnn_model.h5')
        if os.path.exists(cnn_path):
            self.cnn_model.load(cnn_path)
        
        # Charger le modèle MaxEnt
        maxent_path = os.path.join(model_dir, 'maxent_model.pkl')
        if os.path.exists(maxent_path):
            self.maxent_model.load(maxent_path)
        
        # Charger les poids de fusion
        weights_path = os.path.join(model_dir, 'fusion_weights.json')
        if os.path.exists(weights_path):
            with open(weights_path, 'r') as f:
                self.weights = json.load(f)
        
        return True
    
    def set_fusion_weights(self, cnn_weight=0.6, maxent_weight=0.4):
        """
        Définit les poids pour la fusion des prédictions.
        
        Args:
            cnn_weight: Poids pour le modèle CNN (0 à 1)
            maxent_weight: Poids pour le modèle MaxEnt (0 à 1)
        """
        # Normaliser les poids pour qu'ils somment à 1
        total = cnn_weight + maxent_weight
        self.weights = {
            'cnn': cnn_weight / total,
            'maxent': maxent_weight / total
        }
        return self.weights
    
    def predict(self, img, env_features):
        """
        Fait une prédiction combinée en utilisant l'image et les caractéristiques environnementales.
        
        Args:
            img: Image RGB ou NDVI de la parcelle
            env_features: Caractéristiques environnementales de la parcelle
            
        Returns:
            Prédiction combinée avec les probabilités pour chaque classe
        """
        # 1. Prédiction du modèle CNN
        cnn_pred = self.cnn_model.predict(img)
        
        # 2. Prédiction du modèle MaxEnt
        maxent_pred = self.maxent_model.predict(env_features.reshape(1, -1))[0]
        
        # 3. Fusion des prédictions (moyenne pondérée)
        combined_pred = (
            self.weights['cnn'] * cnn_pred + 
            self.weights['maxent'] * maxent_pred
        )
        
        # Normaliser pour s'assurer que la somme est 1
        combined_pred = combined_pred / np.sum(combined_pred)
        
        return {
            'combined': combined_pred,
            'cnn': cnn_pred,
            'maxent': maxent_pred,
            'class_idx': np.argmax(combined_pred),
            'class_proba': np.max(combined_pred)
        }
    
    def generate_risk_map(self, parcel_geometry, img, env_features, grid_size=10):
        """
        Génère une carte de risque pour une parcelle en divisant en grille.
        
        Args:
            parcel_geometry: Géométrie de la parcelle
            img: Image satellite de la parcelle
            env_features: Caractéristiques environnementales
            grid_size: Taille de la grille (nombre de cellules par côté)
            
        Returns:
            Carte de risque sous forme de matrice grid_size x grid_size
        """
        # Créer une matrice vide pour la carte de risque
        risk_map = np.zeros((grid_size, grid_size, 3))  # 3 classes: healthy, early, advanced
        
        # Diviser l'image en grille
        h, w = img.shape[0], img.shape[1]
        cell_h, cell_w = h // grid_size, w // grid_size
        
        # Pour chaque cellule de la grille
        for i in range(grid_size):
            for j in range(grid_size):
                # Extraire la portion d'image
                y_start, y_end = i * cell_h, (i + 1) * cell_h
                x_start, x_end = j * cell_w, (j + 1) * cell_w
                cell_img = img[y_start:y_end, x_start:x_end, :]
                
                # Faire une prédiction pour cette cellule
                # Note: nous utilisons les mêmes données environnementales pour toute la parcelle
                # Dans une implémentation réelle, vous pourriez avoir des données plus granulaires
                pred = self.predict(cell_img, env_features)
                
                # Stocker les probabilités de classe dans la carte de risque
                risk_map[i, j, :] = pred['combined']
        
        return risk_map
    
    def visualize_risk_map(self, risk_map, output_path=None):
        """
        Visualise la carte de risque générée pour une parcelle.
        
        Args:
            risk_map: Carte de risque (matrice 2D ou 3D)
            output_path: Chemin pour sauvegarder la visualisation (optionnel)
        """
        # Si la carte contient les probabilités pour toutes les classes
        if risk_map.ndim == 3:
            # Créer une carte de la classe majoritaire
            class_map = np.argmax(risk_map, axis=2)
            
            # Créer une carte d'intensité basée sur la probabilité max
            intensity_map = np.max(risk_map, axis=2)
        else:
            class_map = risk_map
            intensity_map = np.ones_like(class_map)
        
        # Définir une colormap: vert (sain), jaune (infection précoce), rouge (infection avancée)
        cmap = plt.cm.colors.ListedColormap(['green', 'yellow', 'red'])
        
        plt.figure(figsize=(10, 8))
        
        # Afficher la carte avec la colormap
        plt.imshow(class_map, cmap=cmap, alpha=intensity_map, interpolation='nearest')
        
        # Ajouter une barre de couleur
        cbar = plt.colorbar(ticks=[0, 1, 2])
        cbar.set_ticklabels(['Sain', 'Infection précoce', 'Infection avancée'])
        
        plt.title('Carte de risque CSSVD')
        plt.axis('off')
        
        # Sauvegarder si un chemin est spécifié
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            plt.close()
        else:
            plt.show()

def main():
    """Point d'entrée principal pour tester le modèle."""
    print("Initialisation du modèle hybride CSSVD...")
    model = HybridCSVDModel()
    
    # Ici, vous pourriez ajouter du code pour entraîner ou tester le modèle
    # avec des données réelles ou simulées
    
    print("Structure du modèle créée avec succès!")
    print("\n[INSTRUCTIONS] Pour entraîner le modèle:")
    print("1. Collectez des images satellites (RGB et NDVI) avec le script collect_sample_data.py")
    print("2. Collectez des données environnementales avec le script environmental_data_collector.py")
    print("3. Organisez les images en classes (healthy, infected_early, infected_advanced)")
    print("4. Utilisez ce script pour entraîner le modèle hybride")
    print("5. Générez des cartes de risque pour de nouvelles parcelles")

if __name__ == "__main__":
    main()
