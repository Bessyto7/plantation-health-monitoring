"""
Modèle CNN pour la détection de l'anthracnose sur les feuilles d'anacardier
Utilise une architecture légère (MobileNetV2) avec transfer learning
"""
import tensorflow as tf
from tensorflow.keras import layers, models
from tensorflow.keras.applications import MobileNetV2, EfficientNetB0
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class AnthracnoseDetector:
    """Classe implémentant le modèle de détection d'anthracnose"""
    
    def __init__(self, 
                 img_size=(224, 224),
                 base_model_type='mobilenetv2',
                 num_classes=2):
        """
        Initialise le modèle de détection
        
        Args:
            img_size: Taille des images d'entrée (hauteur, largeur)
            base_model_type: Type de modèle de base ('mobilenetv2' ou 'efficientnet')
            num_classes: Nombre de classes (2 pour binary: sain vs anthracnose)
        """
        self.img_size = img_size
        self.base_model_type = base_model_type.lower()
        self.num_classes = num_classes
        self.model = None
    
    def build_model(self):
        """
        Construction du modèle CNN avec transfer learning
        
        Returns:
            Le modèle compilé
        """
        # Définir la forme d'entrée
        input_shape = self.img_size + (3,)  # (hauteur, largeur, canaux)
        
        # Sélectionner le modèle de base préentraîné
        if self.base_model_type == 'mobilenetv2':
            logging.info("Utilisation de MobileNetV2 comme modèle de base")
            base_model = MobileNetV2(
                input_shape=input_shape,
                include_top=False,
                weights='imagenet'
            )
        elif self.base_model_type == 'efficientnet':
            logging.info("Utilisation de EfficientNetB0 comme modèle de base")
            base_model = EfficientNetB0(
                input_shape=input_shape,
                include_top=False,
                weights='imagenet'
            )
        else:
            raise ValueError(f"Type de modèle inconnu: {self.base_model_type}")
        
        # Geler les couches du modèle de base (pour le transfer learning)
        base_model.trainable = False
        
        # Construire le modèle complet
        inputs = tf.keras.Input(shape=input_shape)
        x = inputs
        
        # Prétraitement spécifique au modèle
        if self.base_model_type == 'mobilenetv2':
            x = tf.keras.applications.mobilenet_v2.preprocess_input(x)
        elif self.base_model_type == 'efficientnet':
            x = tf.keras.applications.efficientnet.preprocess_input(x)
        
        # Passer à travers le modèle de base
        x = base_model(x, training=False)
        
        # Ajouter des couches personnalisées pour la classification
        x = layers.GlobalAveragePooling2D()(x)
        x = layers.Dropout(0.2)(x)
        x = layers.Dense(128, activation='relu')(x)
        
        # Couche de sortie
        if self.num_classes == 2:
            # Classification binaire
            outputs = layers.Dense(1, activation='sigmoid')(x)
            loss = tf.keras.losses.BinaryCrossentropy()
        else:
            # Classification multi-classes
            outputs = layers.Dense(self.num_classes, activation='softmax')(x)
            loss = tf.keras.losses.CategoricalCrossentropy()
        
        # Créer le modèle
        self.model = models.Model(inputs, outputs)
        
        # Compiler le modèle
        self.model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
            loss=loss,
            metrics=['accuracy', tf.keras.metrics.Precision(), tf.keras.metrics.Recall()]
        )
        
        logging.info(f"Modèle construit: {self.base_model_type} avec {self.num_classes} classes")
        return self.model
    
    def unfreeze_layers(self, num_layers=10):
        """
        Dégèle les dernières couches du modèle de base pour le fine-tuning
        
        Args:
            num_layers: Nombre de dernières couches à dégeler
        """
        if self.model is None:
            raise ValueError("Le modèle doit être construit avant de dégeler des couches")
        
        # Trouver le modèle de base
        if self.base_model_type == 'mobilenetv2':
            base_model_name = 'mobilenetv2'
        elif self.base_model_type == 'efficientnet':
            base_model_name = 'efficientnet'
        
        # Trouver le modèle de base dans le modèle complet
        for layer in self.model.layers:
            if base_model_name in layer.name.lower():
                base_model = layer
                break
        else:
            logging.warning(f"Modèle de base {base_model_name} non trouvé dans le modèle")
            return
        
        # Dégeler les dernières couches du modèle de base
        base_model.trainable = True
        
        # Geler toutes les couches sauf les dernières
        for layer in base_model.layers[:-num_layers]:
            layer.trainable = False
        
        # Recompiler avec un taux d'apprentissage plus faible pour le fine-tuning
        self.model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=0.0001),  # Taux d'apprentissage plus faible
            loss='binary_crossentropy' if self.num_classes == 2 else 'categorical_crossentropy',
            metrics=['accuracy', tf.keras.metrics.Precision(), tf.keras.metrics.Recall()]
        )
        
        logging.info(f"Fine-tuning activé: {num_layers} dernières couches dégelées")
    
    def save_model(self, model_path):
        """
        Sauvegarde le modèle entraîné
        
        Args:
            model_path: Chemin où sauvegarder le modèle
        """
        if self.model is None:
            raise ValueError("Aucun modèle à sauvegarder")
        
        self.model.save(model_path)
        logging.info(f"Modèle sauvegardé à {model_path}")
    
    def load_model(self, model_path):
        """
        Charge un modèle préentraîné
        
        Args:
            model_path: Chemin du modèle à charger
        """
        self.model = tf.keras.models.load_model(model_path)
        logging.info(f"Modèle chargé depuis {model_path}")
        return self.model

# Exemple d'utilisation du module
if __name__ == "__main__":
    # Construire un détecteur d'anthracnose
    detector = AnthracnoseDetector(
        img_size=(224, 224),
        base_model_type='mobilenetv2',
        num_classes=2
    )
    
    # Créer le modèle
    model = detector.build_model()
    model.summary()
