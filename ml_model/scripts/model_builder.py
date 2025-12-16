"""
Script pour la construction et l'entraînement du modèle de détection du CSSVD.
Ce script définit l'architecture du modèle de deep learning, les fonctions d'entraînement,
et sauvegarde le modèle entraîné.
"""

import os
import sys
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import tensorflow as tf
from tensorflow.keras.applications import ResNet50, VGG16, MobileNetV2
from tensorflow.keras.models import Model, load_model
from tensorflow.keras.layers import Dense, GlobalAveragePooling2D, Dropout, Input
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, ReduceLROnPlateau, TensorBoard
from datetime import datetime

# Ajouter le répertoire parent au path
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(parent_dir)

# Importer le préprocesseur
from ml_model.scripts.data_preprocessor import ImagePreprocessor

# Configuration
DATA_PROCESSED_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'processed'))
MODELS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'models'))
LOGS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'logs'))

# Créer les répertoires s'ils n'existent pas
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(LOGS_DIR, exist_ok=True)

class CSVDModelBuilder:
    """Classe pour construire et entraîner le modèle de détection du CSSVD."""
    
    def __init__(self, input_shape=(224, 224, 3), num_classes=3, base_model_name='resnet50'):
        """
        Initialise le constructeur de modèle.
        
        Args:
            input_shape: Forme des images d'entrée (hauteur, largeur, canaux)
            num_classes: Nombre de classes (par exemple: sain, infection précoce, infection avancée)
            base_model_name: Nom du modèle de base pour le transfer learning
                             ('resnet50', 'vgg16', 'mobilenetv2')
        """
        self.input_shape = input_shape
        self.num_classes = num_classes
        self.base_model_name = base_model_name.lower()
        
        # Créer un identifiant unique pour ce modèle
        self.model_id = f"{self.base_model_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        print(f"Constructeur de modèle initialisé avec {base_model_name}, {num_classes} classes")
    
    def build_model(self):
        """
        Construit l'architecture du modèle en utilisant le transfer learning.
        
        Returns:
            Modèle Keras compilé
        """
        # Créer l'entrée
        inputs = Input(shape=self.input_shape)
        
        # Sélectionner le modèle de base préentraîné
        if self.base_model_name == 'resnet50':
            base_model = ResNet50(weights='imagenet', include_top=False, input_tensor=inputs)
        elif self.base_model_name == 'vgg16':
            base_model = VGG16(weights='imagenet', include_top=False, input_tensor=inputs)
        elif self.base_model_name == 'mobilenetv2':
            base_model = MobileNetV2(weights='imagenet', include_top=False, input_tensor=inputs)
        else:
            raise ValueError(f"Modèle de base non reconnu: {self.base_model_name}")
        
        # Geler les couches du modèle de base
        for layer in base_model.layers:
            layer.trainable = False
        
        # Ajouter les couches de classification personnalisées
        x = base_model.output
        x = GlobalAveragePooling2D()(x)
        x = Dense(512, activation='relu')(x)
        x = Dropout(0.3)(x)
        x = Dense(256, activation='relu')(x)
        x = Dropout(0.3)(x)
        predictions = Dense(self.num_classes, activation='softmax')(x)
        
        # Créer le modèle final
        model = Model(inputs=inputs, outputs=predictions)
        
        # Compiler le modèle
        model.compile(
            optimizer=Adam(learning_rate=0.001),
            loss='categorical_crossentropy',
            metrics=['accuracy', tf.keras.metrics.Precision(), tf.keras.metrics.Recall()]
        )
        
        self.model = model
        return model
    
    def unfreeze_layers(self, num_layers=10):
        """
        Dégèle les dernières couches du modèle de base pour le fine-tuning.
        
        Args:
            num_layers: Nombre de dernières couches à dégeler
        """
        # Récupérer le modèle de base
        if self.base_model_name == 'resnet50':
            base_layers = [layer for layer in self.model.layers if 'resnet' in layer.name.lower()]
        elif self.base_model_name == 'vgg16':
            base_layers = [layer for layer in self.model.layers if 'vgg' in layer.name.lower()]
        elif self.base_model_name == 'mobilenetv2':
            base_layers = [layer for layer in self.model.layers if 'mobilenet' in layer.name.lower()]
        
        # Dégeler les dernières couches
        for layer in base_layers[-num_layers:]:
            layer.trainable = True
        
        # Recompiler avec un taux d'apprentissage plus faible
        self.model.compile(
            optimizer=Adam(learning_rate=0.0001),
            loss='categorical_crossentropy',
            metrics=['accuracy', tf.keras.metrics.Precision(), tf.keras.metrics.Recall()]
        )
        
        print(f"Dégelé les {num_layers} dernières couches du modèle de base")
    
    def train(self, train_dataset, val_dataset, epochs=20, callbacks=None):
        """
        Entraîne le modèle sur les données fournies.
        
        Args:
            train_dataset: Dataset TensorFlow pour l'entraînement
            val_dataset: Dataset TensorFlow pour la validation
            epochs: Nombre d'époques d'entraînement
            callbacks: Liste de callbacks Keras ou None
            
        Returns:
            Historique d'entraînement
        """
        if callbacks is None:
            # Créer les callbacks par défaut
            model_checkpoint = ModelCheckpoint(
                os.path.join(MODELS_DIR, f"{self.model_id}_best.h5"),
                monitor='val_accuracy',
                save_best_only=True,
                verbose=1
            )
            
            early_stopping = EarlyStopping(
                monitor='val_loss',
                patience=10,
                restore_best_weights=True,
                verbose=1
            )
            
            reduce_lr = ReduceLROnPlateau(
                monitor='val_loss',
                factor=0.2,
                patience=5,
                min_lr=1e-6,
                verbose=1
            )
            
            tensorboard = TensorBoard(
                log_dir=os.path.join(LOGS_DIR, self.model_id),
                histogram_freq=1
            )
            
            callbacks = [model_checkpoint, early_stopping, reduce_lr, tensorboard]
        
        # Entraîner le modèle
        history = self.model.fit(
            train_dataset,
            validation_data=val_dataset,
            epochs=epochs,
            callbacks=callbacks
        )
        
        return history
    
    def fine_tune(self, train_dataset, val_dataset, epochs=10, callbacks=None):
        """
        Fine-tune le modèle en dégelant certaines couches.
        
        Args:
            train_dataset: Dataset TensorFlow pour l'entraînement
            val_dataset: Dataset TensorFlow pour la validation
            epochs: Nombre d'époques de fine-tuning
            callbacks: Liste de callbacks Keras ou None
            
        Returns:
            Historique d'entraînement
        """
        # Dégeler les couches
        self.unfreeze_layers(num_layers=10)
        
        # Définir les callbacks
        if callbacks is None:
            # Créer les callbacks par défaut
            model_checkpoint = ModelCheckpoint(
                os.path.join(MODELS_DIR, f"{self.model_id}_finetuned.h5"),
                monitor='val_accuracy',
                save_best_only=True,
                verbose=1
            )
            
            early_stopping = EarlyStopping(
                monitor='val_loss',
                patience=5,
                restore_best_weights=True,
                verbose=1
            )
            
            reduce_lr = ReduceLROnPlateau(
                monitor='val_loss',
                factor=0.1,
                patience=3,
                min_lr=1e-7,
                verbose=1
            )
            
            tensorboard = TensorBoard(
                log_dir=os.path.join(LOGS_DIR, f"{self.model_id}_finetuned"),
                histogram_freq=1
            )
            
            callbacks = [model_checkpoint, early_stopping, reduce_lr, tensorboard]
        
        # Fine-tuner le modèle
        history = self.model.fit(
            train_dataset,
            validation_data=val_dataset,
            epochs=epochs,
            callbacks=callbacks
        )
        
        return history
    
    def evaluate(self, test_dataset):
        """
        Évalue le modèle sur l'ensemble de test.
        
        Args:
            test_dataset: Dataset TensorFlow pour l'évaluation
            
        Returns:
            Métriques d'évaluation
        """
        return self.model.evaluate(test_dataset)
    
    def save_model(self, filepath=None):
        """
        Sauvegarde le modèle.
        
        Args:
            filepath: Chemin où sauvegarder le modèle, ou None pour utiliser le nom par défaut
            
        Returns:
            Chemin où le modèle a été sauvegardé
        """
        if filepath is None:
            filepath = os.path.join(MODELS_DIR, f"{self.model_id}_final.h5")
        
        self.model.save(filepath)
        
        # Sauvegarder les métadonnées du modèle
        metadata = {
            'model_id': self.model_id,
            'base_model': self.base_model_name,
            'input_shape': self.input_shape,
            'num_classes': self.num_classes,
            'date_created': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        metadata_path = os.path.join(MODELS_DIR, f"{self.model_id}_metadata.json")
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        print(f"Modèle sauvegardé dans {filepath}")
        return filepath
    
    def load_model(self, filepath):
        """
        Charge un modèle sauvegardé.
        
        Args:
            filepath: Chemin vers le modèle à charger
            
        Returns:
            Modèle chargé
        """
        self.model = load_model(filepath)
        return self.model
    
    def plot_training_history(self, history, save_path=None):
        """
        Trace les courbes d'apprentissage.
        
        Args:
            history: Historique d'entraînement retourné par model.fit()
            save_path: Chemin où sauvegarder l'image, ou None pour afficher
            
        Returns:
            Figure matplotlib
        """
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5))
        
        # Tracer l'accuracy
        ax1.plot(history.history['accuracy'])
        ax1.plot(history.history['val_accuracy'])
        ax1.set_title('Précision du modèle')
        ax1.set_ylabel('Précision')
        ax1.set_xlabel('Époque')
        ax1.legend(['Entraînement', 'Validation'], loc='lower right')
        
        # Tracer la loss
        ax2.plot(history.history['loss'])
        ax2.plot(history.history['val_loss'])
        ax2.set_title('Perte du modèle')
        ax2.set_ylabel('Perte')
        ax2.set_xlabel('Époque')
        ax2.legend(['Entraînement', 'Validation'], loc='upper right')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path)
            print(f"Courbes d'apprentissage sauvegardées dans {save_path}")
        
        return fig

# Fonction principale
def main():
    # Exemple d'utilisation
    model_builder = CSVDModelBuilder(
        input_shape=(224, 224, 3),
        num_classes=3,
        base_model_name='resnet50'
    )
    
    model = model_builder.build_model()
    model.summary()
    
    # Ici, dans un cas réel, on chargerait les données et on entraînerait le modèle
    # preprocessor = ImagePreprocessor()
    # datasets = preprocessor.prepare_dataset()
    # train_dataset = preprocessor.create_tf_dataset(datasets['train']['paths'], datasets['train']['labels'])
    # val_dataset = preprocessor.create_tf_dataset(datasets['val']['paths'], datasets['val']['labels'])
    # test_dataset = preprocessor.create_tf_dataset(datasets['test']['paths'], datasets['test']['labels'])
    # history = model_builder.train(train_dataset, val_dataset)
    # model_builder.save_model()

if __name__ == "__main__":
    main()
