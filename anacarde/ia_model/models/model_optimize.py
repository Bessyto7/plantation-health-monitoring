"""
Module d'optimisation des modèles pour le déploiement mobile/web
Implémente des techniques de compression, quantification et export de modèles
"""
import os
import tensorflow as tf
import tensorflow.lite as tflite
import numpy as np
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class ModelOptimizer:
    """Classe pour optimiser les modèles pour le déploiement"""
    
    def __init__(self, model=None, model_path=None):
        """
        Initialise l'optimiseur de modèle
        
        Args:
            model: Modèle Keras déjà chargé (optionnel)
            model_path: Chemin vers un modèle sauvegardé (optionnel)
        """
        if model is not None:
            self.model = model
        elif model_path is not None:
            self.model = tf.keras.models.load_model(model_path)
        else:
            self.model = None
            logging.warning("Aucun modèle fourni. Utilisez load_model() pour charger un modèle.")
    
    def load_model(self, model_path):
        """
        Charge un modèle préentraîné
        
        Args:
            model_path: Chemin du modèle à charger
        """
        self.model = tf.keras.models.load_model(model_path)
        logging.info(f"Modèle chargé depuis {model_path}")
        return self.model
    
    def _representative_dataset_generator(self, data_generator, num_samples=100):
        """
        Générateur de données représentatives pour la quantification
        
        Args:
            data_generator: Générateur de données pour la calibration
            num_samples: Nombre d'échantillons à utiliser
        """
        for _ in range(num_samples):
            images, _ = next(data_generator)
            # Prendre seulement quelques images du batch
            for img in images[:1]:
                img = np.expand_dims(img, axis=0)
                yield [img.astype(np.float32)]
    
    def optimize_for_tflite(self, 
                           output_path,
                           quantize=True,
                           dynamic_range=False,
                           representative_data=None,
                           num_calibration_samples=100):
        """
        Optimise et convertit le modèle en format TFLite
        
        Args:
            output_path: Chemin de sortie pour le modèle TFLite
            quantize: Si True, applique la quantification
            dynamic_range: Si True, utilise la quantification à plage dynamique
            representative_data: Générateur de données représentatives pour la quantification
            num_calibration_samples: Nombre d'échantillons pour la calibration
        
        Returns:
            Chemin vers le modèle TFLite généré
        """
        if self.model is None:
            raise ValueError("Aucun modèle à optimiser. Utilisez load_model() d'abord.")
        
        # Créer le répertoire de sortie si nécessaire
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # Convertisseur TFLite
        converter = tf.lite.TFLiteConverter.from_keras_model(self.model)
        
        # Configuration de la quantification
        if quantize:
            if dynamic_range:
                # Quantification à plage dynamique (post-entraînement)
                logging.info("Application de la quantification à plage dynamique")
                converter.optimizations = [tf.lite.Optimize.DEFAULT]
            elif representative_data is not None:
                # Quantification complète (INT8) avec données de calibration
                logging.info("Application de la quantification complète INT8")
                converter.optimizations = [tf.lite.Optimize.DEFAULT]
                converter.representative_dataset = lambda: self._representative_dataset_generator(
                    representative_data, num_calibration_samples
                )
                converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
                converter.inference_input_type = tf.uint8
                converter.inference_output_type = tf.uint8
            else:
                # Quantification hybride float16 (pour les GPU mobiles)
                logging.info("Application de la quantification float16")
                converter.optimizations = [tf.lite.Optimize.DEFAULT]
                converter.target_spec.supported_types = [tf.float16]
        
        # Conversion
        try:
            tflite_model = converter.convert()
            
            # Sauvegarder le modèle
            with open(output_path, 'wb') as f:
                f.write(tflite_model)
            
            model_size_mb = os.path.getsize(output_path) / (1024 * 1024)
            logging.info(f"Modèle TFLite sauvegardé à {output_path} (taille: {model_size_mb:.2f} MB)")
            
            return output_path
        except Exception as e:
            logging.error(f"Erreur lors de la conversion du modèle: {str(e)}")
            raise
    
    def optimize_for_web(self, output_dir, model_name="model"):
        """
        Optimise et convertit le modèle pour déploiement web avec TensorFlow.js
        
        Args:
            output_dir: Répertoire de sortie pour les fichiers du modèle
            model_name: Nom du modèle
        
        Returns:
            Chemin vers le répertoire contenant le modèle TensorFlow.js
        """
        if self.model is None:
            raise ValueError("Aucun modèle à optimiser. Utilisez load_model() d'abord.")
        
        try:
            # Vérifier si tfjs-converter est installé
            import tensorflowjs as tfjs
        except ImportError:
            logging.error("Le package tensorflowjs n'est pas installé. Installez-le avec 'pip install tensorflowjs'")
            raise
        
        # Créer le répertoire de sortie
        os.makedirs(output_dir, exist_ok=True)
        
        # Chemin pour sauvegarder le modèle Keras temporairement
        temp_keras_path = os.path.join(output_dir, f"{model_name}_temp")
        self.model.save(temp_keras_path)
        
        try:
            # Convertir le modèle en format TensorFlow.js
            tfjs_path = os.path.join(output_dir, f"{model_name}_web")
            tfjs.converters.save_keras_model(self.model, tfjs_path)
            
            # Nettoyer le modèle temporaire
            tf.io.gfile.rmtree(temp_keras_path)
            
            logging.info(f"Modèle TensorFlow.js sauvegardé à {tfjs_path}")
            return tfjs_path
        except Exception as e:
            logging.error(f"Erreur lors de la conversion vers TensorFlow.js: {str(e)}")
            # Nettoyer en cas d'erreur
            if os.path.exists(temp_keras_path):
                tf.io.gfile.rmtree(temp_keras_path)
            raise
    
    def prune_model(self, validation_data=None, target_sparsity=0.5):
        """
        Applique le pruning (élagage) au modèle pour réduire sa taille
        
        Args:
            validation_data: Données de validation pour fine-tuning après pruning
            target_sparsity: Niveau de sparsité cible (0.0 à 1.0)
        
        Returns:
            Modèle élagué
        """
        if self.model is None:
            raise ValueError("Aucun modèle à optimiser. Utilisez load_model() d'abord.")
        
        try:
            # Vérifier si tensorflow-model-optimization est installé
            import tensorflow_model_optimization as tfmot
        except ImportError:
            logging.error("Le package tensorflow-model-optimization n'est pas installé. "
                         "Installez-le avec 'pip install -q tensorflow-model-optimization'")
            raise
        
        logging.info(f"Application du pruning avec une sparsité cible de {target_sparsity}")
        
        # Appliquer le pruning avec des poids masqués
        pruning_params = {
            'pruning_schedule': tfmot.sparsity.keras.PolynomialDecay(
                initial_sparsity=0.0,
                final_sparsity=target_sparsity,
                begin_step=0,
                end_step=1000  # Nombre d'étapes pour atteindre la sparsité cible
            )
        }
        
        # Appliquer le pruning à toutes les couches éligibles
        model_for_pruning = tfmot.sparsity.keras.prune_low_magnitude(
            self.model, **pruning_params
        )
        
        # Recompiler le modèle
        model_for_pruning.compile(
            optimizer=self.model.optimizer,
            loss=self.model.loss,
            metrics=self.model.metrics
        )
        
        # Si des données de validation sont fournies, faire un fine-tuning
        if validation_data is not None:
            callbacks = [
                tfmot.sparsity.keras.UpdatePruningStep(),
                tfmot.sparsity.keras.PruningSummaries(),
            ]
            
            model_for_pruning.fit(
                validation_data,
                epochs=5,  # Quelques époques pour fine-tuning
                callbacks=callbacks
            )
        
        # Finaliser le modèle pour supprimer les masques de pruning
        final_model = tfmot.sparsity.keras.strip_pruning(model_for_pruning)
        
        # Remplacer le modèle actuel par le modèle élagué
        self.model = final_model
        
        logging.info("Pruning appliqué avec succès")
        return self.model
    
    def analyze_model(self, sample_input=None):
        """
        Analyse et affiche des informations sur le modèle
        
        Args:
            sample_input: Exemple d'entrée pour analyser les performances
        """
        if self.model is None:
            raise ValueError("Aucun modèle à analyser. Utilisez load_model() d'abord.")
        
        # Afficher le résumé du modèle
        self.model.summary()
        
        # Obtenir des informations sur la taille du modèle
        model_size_bytes = 0
        for weight in self.model.weights:
            model_size_bytes += tf.size(weight).numpy() * weight.dtype.size
        
        model_size_mb = model_size_bytes / (1024 * 1024)
        logging.info(f"Taille approximative du modèle: {model_size_mb:.2f} MB")
        
        # Si un exemple d'entrée est fourni, estimer le temps d'inférence
        if sample_input is not None:
            # Mesurer le temps d'inférence
            import time
            
            # Préparation (pour réchauffer le modèle)
            _ = self.model.predict(sample_input)
            
            # Mesure du temps
            num_runs = 10
            start_time = time.time()
            for _ in range(num_runs):
                _ = self.model.predict(sample_input)
            end_time = time.time()
            
            avg_inference_time = (end_time - start_time) / num_runs * 1000  # en ms
            
            logging.info(f"Temps d'inférence moyen: {avg_inference_time:.2f} ms")

# Exemple d'utilisation du module
if __name__ == "__main__":
    # Charger un modèle fictif pour l'exemple
    input_shape = (224, 224, 3)
    model = tf.keras.Sequential([
        tf.keras.layers.Input(shape=input_shape),
        tf.keras.layers.Conv2D(16, 3, activation='relu'),
        tf.keras.layers.GlobalAveragePooling2D(),
        tf.keras.layers.Dense(1, activation='sigmoid')
    ])
    model.compile(optimizer='adam', loss='binary_crossentropy')
    
    # Créer l'optimiseur avec le modèle
    optimizer = ModelOptimizer(model=model)
    
    # Analyser le modèle
    optimizer.analyze_model()
    
    # Convertir en TFLite
    # optimizer.optimize_for_tflite("model.tflite", quantize=True, dynamic_range=True)
