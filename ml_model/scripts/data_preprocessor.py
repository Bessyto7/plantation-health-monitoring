"""
Script pour le prétraitement des images satellites pour l'entraînement du modèle CSSVD.
Ce script prend les images brutes collectées et les transforme en données prêtes pour l'entraînement,
incluant la normalisation, l'augmentation et la création de tenseurs d'entraînement.
"""

import os
import sys
import json
import numpy as np
import pandas as pd
from PIL import Image
import matplotlib.pyplot as plt
import cv2
import rasterio
import albumentations as A
from sklearn.model_selection import train_test_split
import tensorflow as tf

# Ajouter le répertoire parent au path
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(parent_dir)

# Configuration
DATA_RAW_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'raw'))
DATA_ANNOTATED_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'annotated'))
DATA_PROCESSED_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'processed'))

# Création du répertoire de données traitées s'il n'existe pas
os.makedirs(DATA_PROCESSED_DIR, exist_ok=True)

class ImagePreprocessor:
    """Classe pour le prétraitement des images satellites pour le ML."""
    
    def __init__(self, target_size=(224, 224)):
        """
        Initialise le préprocesseur d'images.
        
        Args:
            target_size: Taille cible des images (hauteur, largeur)
        """
        self.target_size = target_size
        
        # Définir les transformations d'augmentation de données
        self.augmentation = A.Compose([
            A.HorizontalFlip(p=0.5),
            A.VerticalFlip(p=0.5),
            A.RandomRotate90(p=0.5),
            A.RandomBrightnessContrast(p=0.2),
            A.GaussNoise(p=0.2)
        ])
        
        print(f"Préprocesseur initialisé avec taille cible {target_size}")
    
    def load_and_preprocess_image(self, image_path, apply_augmentation=False):
        """
        Charge et prétraite une image.
        
        Args:
            image_path: Chemin vers l'image
            apply_augmentation: Si True, applique l'augmentation de données
            
        Returns:
            Image prétraitée comme array numpy
        """
        try:
            # Charger l'image
            if image_path.endswith(('.tif', '.tiff')):
                with rasterio.open(image_path) as src:
                    image = src.read()
                    # Réorganiser pour avoir les canaux en dernier (height, width, channels)
                    image = np.transpose(image, (1, 2, 0))
            else:
                image = cv2.imread(image_path)
                image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            
            # Redimensionner
            image = cv2.resize(image, self.target_size)
            
            # Normaliser (0-1)
            image = image.astype(np.float32) / 255.0
            
            # Appliquer l'augmentation si demandé
            if apply_augmentation:
                image = self.augmentation(image=image)['image']
            
            return image
            
        except Exception as e:
            print(f"Erreur lors du prétraitement de l'image {image_path}: {str(e)}")
            return None
    
    def create_composite_image(self, rgb_path, ndvi_path, ndwi_path=None):
        """
        Crée une image composite à partir de l'image RGB et des indices.
        
        Args:
            rgb_path: Chemin vers l'image RGB
            ndvi_path: Chemin vers l'image NDVI
            ndwi_path: Chemin vers l'image NDWI (optionnel)
            
        Returns:
            Image composite comme array numpy
        """
        try:
            # Charger les images
            rgb = self.load_and_preprocess_image(rgb_path, apply_augmentation=False)
            ndvi = self.load_and_preprocess_image(ndvi_path, apply_augmentation=False)
            
            # Créer l'image composite
            if ndwi_path:
                ndwi = self.load_and_preprocess_image(ndwi_path, apply_augmentation=False)
                # Combiner RGB (3 canaux) + NDVI (1 canal) + NDWI (1 canal)
                composite = np.concatenate([rgb, ndvi[..., np.newaxis], ndwi[..., np.newaxis]], axis=-1)
            else:
                # Combiner RGB (3 canaux) + NDVI (1 canal)
                composite = np.concatenate([rgb, ndvi[..., np.newaxis]], axis=-1)
            
            return composite
            
        except Exception as e:
            print(f"Erreur lors de la création de l'image composite: {str(e)}")
            return None
    
    def prepare_dataset(self, annotations_file=None, test_size=0.2, val_size=0.15):
        """
        Prépare le jeu de données pour l'entraînement, la validation et le test.
        
        Args:
            annotations_file: Chemin vers le fichier d'annotations ou None pour utiliser 
                             la structure des dossiers
            test_size: Proportion des données pour le test
            val_size: Proportion des données pour la validation
            
        Returns:
            Dictionnaire contenant les ensembles de données et leurs étiquettes
        """
        if annotations_file:
            # Charger les annotations depuis un fichier CSV/JSON
            annotations = pd.read_csv(annotations_file) if annotations_file.endswith('.csv') else pd.read_json(annotations_file)
            image_paths = annotations['image_path'].tolist()
            labels = annotations['label'].tolist()
        else:
            # Utiliser la structure des dossiers pour les annotations
            image_paths = []
            labels = []
            
            # Classes (dossiers)
            classes = ['healthy', 'infected_early', 'infected_advanced']
            for idx, class_name in enumerate(classes):
                class_dir = os.path.join(DATA_ANNOTATED_DIR, class_name)
                if not os.path.exists(class_dir):
                    continue
                
                for image_name in os.listdir(class_dir):
                    if image_name.endswith(('.jpg', '.png', '.tif', '.tiff')):
                        image_paths.append(os.path.join(class_dir, image_name))
                        labels.append(idx)  # Utiliser l'index comme étiquette numérique
        
        # Encodage one-hot des étiquettes
        num_classes = len(set(labels))
        labels_onehot = tf.keras.utils.to_categorical(labels, num_classes=num_classes)
        
        # Division en ensembles d'entraînement, validation et test
        X_train_val, X_test, y_train_val, y_test = train_test_split(
            image_paths, labels_onehot, test_size=test_size, stratify=labels_onehot, random_state=42
        )
        
        X_train, X_val, y_train, y_val = train_test_split(
            X_train_val, y_train_val, test_size=val_size/(1-test_size), stratify=y_train_val, random_state=42
        )
        
        return {
            'train': {'paths': X_train, 'labels': y_train},
            'val': {'paths': X_val, 'labels': y_val},
            'test': {'paths': X_test, 'labels': y_test}
        }
    
    def create_tf_dataset(self, image_paths, labels, batch_size=32, augment=False, shuffle=True):
        """
        Crée un tf.data.Dataset pour l'entraînement efficace.
        
        Args:
            image_paths: Liste des chemins d'images
            labels: Étiquettes correspondantes
            batch_size: Taille des lots
            augment: Si True, applique l'augmentation de données
            shuffle: Si True, mélange les données
            
        Returns:
            tf.data.Dataset préparé
        """
        def _parse_function(path, label):
            image = self.load_and_preprocess_image(path.numpy().decode(), apply_augmentation=augment)
            return image, label
        
        def tf_parse(path, label):
            image, label = tf.py_function(_parse_function, [path, label], [tf.float32, tf.float32])
            image.set_shape([self.target_size[0], self.target_size[1], 3])
            label.set_shape([len(labels[0])])
            return image, label
        
        # Créer le dataset
        dataset = tf.data.Dataset.from_tensor_slices((image_paths, labels))
        
        if shuffle:
            dataset = dataset.shuffle(buffer_size=len(image_paths))
        
        dataset = dataset.map(tf_parse, num_parallel_calls=tf.data.experimental.AUTOTUNE)
        dataset = dataset.batch(batch_size)
        dataset = dataset.prefetch(tf.data.experimental.AUTOTUNE)
        
        return dataset

# Fonction principale
def main():
    preprocessor = ImagePreprocessor(target_size=(224, 224))
    
    # Exemple: préparation du dataset
    datasets = preprocessor.prepare_dataset()
    print(f"Ensemble d'entraînement: {len(datasets['train']['paths'])} images")
    print(f"Ensemble de validation: {len(datasets['val']['paths'])} images")
    print(f"Ensemble de test: {len(datasets['test']['paths'])} images")

if __name__ == "__main__":
    main()
