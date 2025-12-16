"""
Module de préparation et d'augmentation des données pour la détection de l'anthracnose
"""
import os
import cv2
import numpy as np
import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from sklearn.model_selection import train_test_split
import shutil
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class DataPreprocessor:
    """Classe pour le prétraitement des images d'anacardier"""
    
    def __init__(self, 
                 data_dir='D:/Downloads/new-aug-data/new cashew data', 
                 processed_data_dir=None,
                 img_size=(224, 224),
                 validation_split=0.2):
        """
        Initialise le préprocesseur de données
        
        Args:
            data_dir: Répertoire principal du dataset new-aug-data
            processed_data_dir: Répertoire de sortie pour les données traitées (optionnel)
            img_size: Dimensions cibles des images (hauteur, largeur)
            validation_split: Proportion des données d'entraînement à utiliser pour la validation
        """
        self.data_dir = data_dir
        self.img_size = img_size
        self.validation_split = validation_split
        
        # Utiliser directement les dossiers du dataset qui est déjà organisé
        self.train_dir = os.path.join(data_dir, 'training')
        self.test_dir = os.path.join(data_dir, 'testing')
        
        # Créer un dossier validation seulement si processed_data_dir est spécifié
        self.processed_data_dir = processed_data_dir
        if processed_data_dir:
            self.val_dir = os.path.join(processed_data_dir, 'validation')
            # Créer les dossiers pour la validation
            self._create_validation_dirs()
    
    def _create_validation_dirs(self):
        """Crée la structure de dossiers pour les données de validation"""
        os.makedirs(self.val_dir, exist_ok=True)
        # Créer des sous-dossiers pour chaque classe
        os.makedirs(os.path.join(self.val_dir, 'healthy'), exist_ok=True)
        os.makedirs(os.path.join(self.val_dir, 'anthracnose'), exist_ok=True)
    
    def prepare_validation_set(self):
        """
        Crée un ensemble de validation à partir de l'ensemble d'entraînement
        Cette méthode n'est nécessaire que si vous voulez créer un ensemble de validation séparé
        """
        if not self.processed_data_dir:
            logging.warning("Aucun répertoire de sortie spécifié pour la validation. Opération annulée.")
            return
            
        logging.info("Création d'un ensemble de validation à partir des données d'entraînement...")
        
        # Parcourir les dossiers des classes dans l'ensemble d'entraînement
        for class_name in ['healthy', 'anthracnose']:
            train_class_dir = os.path.join(self.train_dir, class_name)
            if not os.path.exists(train_class_dir):
                logging.warning(f"Dossier {train_class_dir} introuvable, passage au suivant...")
                continue
                
            # Lister toutes les images dans ce dossier de classe
            images = [img for img in os.listdir(train_class_dir) 
                      if img.lower().endswith(('.png', '.jpg', '.jpeg'))]
            
            logging.info(f"Trouvé {len(images)} images dans la classe {class_name} pour l'entraînement")
            
            # Diviser les images pour créer un ensemble de validation
            train_imgs, val_imgs = train_test_split(
                images, test_size=self.validation_split, random_state=42
            )
            
            # Copier et prétraiter chaque image pour la validation
            val_class_dir = os.path.join(self.val_dir, class_name)
            for img_name in val_imgs:
                src_path = os.path.join(train_class_dir, img_name)
                dst_path = os.path.join(val_class_dir, img_name)
                
                # Copier l'image (optionnellement prétraiter)
                try:
                    img = cv2.imread(src_path)
                    if img is None:
                        logging.warning(f"Impossible de charger l'image {src_path}")
                        continue
                        
                    # Redimensionner si nécessaire
                    img = cv2.resize(img, self.img_size)
                    cv2.imwrite(dst_path, img)
                except Exception as e:
                    logging.error(f"Erreur lors de la copie de {src_path}: {str(e)}")
        
        logging.info("Création de l'ensemble de validation terminée.")
    
    def analyze_dataset(self):
        """
        Analyse le dataset et affiche des informations sur sa structure
        """
        logging.info("Analyse du dataset new-aug-data...")
        
        # Compteur pour chaque classe et ensemble
        counts = {
            'training': {'healthy': 0, 'anthracnose': 0},
            'testing': {'healthy': 0, 'anthracnose': 0}
        }
        
        # Vérifier l'existence des répertoires
        for split in ['training', 'testing']:
            split_dir = os.path.join(self.data_dir, split)
            if not os.path.exists(split_dir):
                logging.warning(f"Répertoire {split_dir} introuvable!")
                continue
                
            for class_name in ['healthy', 'anthracnose']:
                class_dir = os.path.join(split_dir, class_name)
                if not os.path.exists(class_dir):
                    logging.warning(f"Répertoire {class_dir} introuvable!")
                    continue
                    
                # Compter les images
                image_files = [f for f in os.listdir(class_dir) 
                             if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
                counts[split][class_name] = len(image_files)
                
                # Vérifier quelques images pour leurs dimensions
                if image_files:
                    sample_path = os.path.join(class_dir, image_files[0])
                    try:
                        img = cv2.imread(sample_path)
                        logging.info(f"Exemple d'image {sample_path}: dimensions {img.shape}")
                    except Exception as e:
                        logging.error(f"Erreur lors de la lecture de {sample_path}: {str(e)}")
        
        # Afficher les résultats
        logging.info("Structure du dataset:")
        for split, classes in counts.items():
            logging.info(f"  {split.capitalize()}: {classes['healthy']} images saines, {classes['anthracnose']} images avec anthracnose")
            
        return counts
    
    def create_data_generators(self, batch_size=32):
        """
        Crée des générateurs de données avec augmentation pour l'entraînement
        
        Args:
            batch_size: Taille des batchs pour l'entraînement
            
        Returns:
            Tuple de (train_generator, validation_generator, test_generator)
        """
        # Générateur avec augmentation pour les données d'entraînement
        train_datagen = ImageDataGenerator(
            rescale=1./255,
            rotation_range=20,
            width_shift_range=0.2,
            height_shift_range=0.2,
            shear_range=0.2,
            zoom_range=0.2,
            horizontal_flip=True,
            fill_mode='nearest',
            validation_split=self.validation_split if not self.processed_data_dir else 0.0  # Utiliser une partie pour validation si pas de dossier spécifique
        )
        
        # Pas d'augmentation pour validation et test, seulement rescale
        test_datagen = ImageDataGenerator(rescale=1./255)
        
        # Créer le générateur d'entraînement
        train_gen = train_datagen.flow_from_directory(
            self.train_dir,
            target_size=self.img_size,
            batch_size=batch_size,
            class_mode='binary',  # 'binary' pour classification binaire sain/malade
            shuffle=True,
            subset='training' if not self.processed_data_dir else None  # Utiliser subset uniquement si pas de dossier de validation
        )
        
        # Créer le générateur de validation
        if self.processed_data_dir:
            # Utiliser un dossier de validation séparé
            val_datagen = ImageDataGenerator(rescale=1./255)
            val_gen = val_datagen.flow_from_directory(
                self.val_dir,
                target_size=self.img_size,
                batch_size=batch_size,
                class_mode='binary',
                shuffle=False
            )
        else:
            # Utiliser une partie de l'ensemble d'entraînement pour la validation
            val_gen = train_datagen.flow_from_directory(
                self.train_dir,
                target_size=self.img_size,
                batch_size=batch_size,
                class_mode='binary',
                shuffle=False,
                subset='validation'
            )
        
        # Créer le générateur de test
        test_gen = test_datagen.flow_from_directory(
            self.test_dir,
            target_size=self.img_size,
            batch_size=batch_size,
            class_mode='binary',
            shuffle=False
        )
        
        return train_gen, val_gen, test_gen

# Exemple d'utilisation du module
if __name__ == "__main__":
    # Initialiser le préprocesseur avec le chemin vers le dataset new-aug-data
    preprocessor = DataPreprocessor(data_dir='D:/Downloads/new-aug-data/new cashew data')
    
    # Analyser la structure du dataset
    preprocessor.analyze_dataset()
    
    # Créer les générateurs de données
    train_gen, val_gen, test_gen = preprocessor.create_data_generators(batch_size=32)
    
    logging.info(f"Classes dans le générateur d'entraînement: {train_gen.class_indices}")
    logging.info(f"Nombre d'échantillons d'entraînement: {train_gen.samples}")
    logging.info(f"Nombre d'échantillons de validation: {val_gen.samples}")
    logging.info(f"Nombre d'échantillons de test: {test_gen.samples}")
