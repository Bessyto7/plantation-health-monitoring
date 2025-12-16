"""
Script principal pour l'entraînement du modèle de détection d'anthracnose
"""
import os
import argparse
import logging
import tensorflow as tf
from datetime import datetime
import matplotlib.pyplot as plt
import pandas as pd

# Importer nos propres modules
from utils.data_prep import DataPreprocessor
from models.cnn_model import AnthracnoseDetector
from models.model_optimize import ModelOptimizer
from utils.evaluation import ModelEvaluator

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("training.log"),
        logging.StreamHandler()
    ]
)

def parse_arguments():
    """Parse les arguments de ligne de commande"""
    parser = argparse.ArgumentParser(description='Entraînement du modèle de détection d\'anthracnose')
    
    parser.add_argument('--data_dir', type=str, default='D:/Downloads/new-aug-data/new cashew data',
                        help='Répertoire des données')
    parser.add_argument('--model_type', type=str, default='mobilenetv2',
                        choices=['mobilenetv2', 'efficientnet'],
                        help='Type de modèle CNN à utiliser')
    parser.add_argument('--img_size', type=int, default=224,
                        help='Taille des images (carré)')
    parser.add_argument('--batch_size', type=int, default=32,
                        help='Taille des batchs pour l\'entraînement')
    parser.add_argument('--epochs', type=int, default=10,
                        help='Nombre d\'époques pour l\'entraînement')
    parser.add_argument('--learning_rate', type=float, default=0.001,
                        help='Taux d\'apprentissage initial')
    parser.add_argument('--fine_tuning', action='store_true',
                        help='Activer le fine-tuning après le transfer learning')
    parser.add_argument('--fine_tuning_epochs', type=int, default=5,
                        help='Nombre d\'époques pour le fine-tuning')
    parser.add_argument('--fine_tuning_lr', type=float, default=0.0001,
                        help='Taux d\'apprentissage pour le fine-tuning')
    parser.add_argument('--output_dir', type=str, default='./output',
                        help='Répertoire de sortie pour les modèles et rapports')
    parser.add_argument('--optimize', action='store_true',
                        help='Optimiser le modèle pour le déploiement après l\'entraînement')
    
    return parser.parse_args()

def plot_training_history(history, output_dir):
    """
    Trace et sauvegarde les courbes d'entraînement
    
    Args:
        history: Historique d'entraînement Keras
        output_dir: Répertoire de sortie pour les graphiques
    """
    # Créer le répertoire si nécessaire
    os.makedirs(output_dir, exist_ok=True)
    
    # Convertir l'historique en DataFrame pour faciliter la manipulation
    hist_df = pd.DataFrame(history.history)
    
    # Sauvegarder l'historique en CSV
    hist_csv_file = os.path.join(output_dir, 'training_history.csv')
    with open(hist_csv_file, mode='w') as f:
        hist_df.to_csv(f)
    
    # Tracer la précision d'entraînement et de validation
    plt.figure(figsize=(12, 5))
    
    plt.subplot(1, 2, 1)
    plt.plot(hist_df.index, hist_df['accuracy'], label='Train')
    if 'val_accuracy' in hist_df:
        plt.plot(hist_df.index, hist_df['val_accuracy'], label='Validation')
    plt.title('Précision du modèle')
    plt.xlabel('Époque')
    plt.ylabel('Précision')
    plt.legend()
    
    # Tracer la perte d'entraînement et de validation
    plt.subplot(1, 2, 2)
    plt.plot(hist_df.index, hist_df['loss'], label='Train')
    if 'val_loss' in hist_df:
        plt.plot(hist_df.index, hist_df['val_loss'], label='Validation')
    plt.title('Perte du modèle')
    plt.xlabel('Époque')
    plt.ylabel('Perte')
    plt.legend()
    
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'training_curves.png'))
    plt.close()
    
    logging.info(f"Courbes d'entraînement sauvegardées dans {output_dir}")

def main():
    """Fonction principale d'entraînement"""
    # Récupérer les arguments
    args = parse_arguments()
    
    # Créer un timestamp pour les sauvegardes
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Préparer les répertoires
    base_output_dir = args.output_dir
    model_output_dir = os.path.join(base_output_dir, f"model_{timestamp}")
    os.makedirs(model_output_dir, exist_ok=True)
    
    # Log des paramètres d'entraînement
    logging.info(f"Démarrage de l'entraînement avec les paramètres suivants:")
    for arg in vars(args):
        logging.info(f"  {arg}: {getattr(args, arg)}")
    
    # Étape 1: Prétraitement des données
    logging.info("Étape 1: Prétraitement des données")
    
    preprocessor = DataPreprocessor(
        raw_data_dir=os.path.join(args.data_dir, 'raw'),
        processed_data_dir=os.path.join(args.data_dir, 'processed'),
        img_size=(args.img_size, args.img_size)
    )
    
    # Prétraiter les données si ce n'est pas déjà fait
    if not os.path.exists(os.path.join(args.data_dir, 'processed', 'train')):
        preprocessor.preprocess_and_split_data()
    
    # Créer les générateurs de données
    train_gen, val_gen, test_gen = preprocessor.create_data_generators(
        batch_size=args.batch_size
    )
    
    logging.info(f"Générateurs de données créés:")
    logging.info(f"  Classes: {train_gen.class_indices}")
    logging.info(f"  Échantillons d'entraînement: {train_gen.samples}")
    logging.info(f"  Échantillons de validation: {val_gen.samples}")
    logging.info(f"  Échantillons de test: {test_gen.samples}")
    
    # Étape 2: Création du modèle
    logging.info("Étape 2: Création du modèle")
    
    detector = AnthracnoseDetector(
        img_size=(args.img_size, args.img_size),
        base_model_type=args.model_type,
        num_classes=len(train_gen.class_indices)
    )
    
    model = detector.build_model()
    
    # Étape 3: Entraînement initial avec transfer learning
    logging.info("Étape 3: Entraînement initial (transfer learning)")
    
    # Callbacks pour l'entraînement
    callbacks = [
        tf.keras.callbacks.ModelCheckpoint(
            filepath=os.path.join(model_output_dir, 'best_model.h5'),
            monitor='val_accuracy',
            save_best_only=True,
            verbose=1
        ),
        tf.keras.callbacks.EarlyStopping(
            monitor='val_accuracy',
            patience=5,
            restore_best_weights=True,
            verbose=1
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor='val_loss',
            factor=0.2,
            patience=3,
            min_lr=1e-6,
            verbose=1
        ),
        tf.keras.callbacks.TensorBoard(
            log_dir=os.path.join(model_output_dir, 'logs'),
            histogram_freq=1
        )
    ]
    
    # Entraînement initial
    history = model.fit(
        train_gen,
        epochs=args.epochs,
        validation_data=val_gen,
        callbacks=callbacks,
        verbose=1
    )
    
    # Étape 4: Fine-tuning (si demandé)
    if args.fine_tuning:
        logging.info("Étape 4: Fine-tuning du modèle")
        
        # Dégeler les dernières couches du modèle de base
        detector.unfreeze_layers()
        
        # Entraînement avec fine-tuning
        fine_tuning_history = model.fit(
            train_gen,
            epochs=args.fine_tuning_epochs,
            validation_data=val_gen,
            callbacks=callbacks,
            verbose=1
        )
        
        # Fusionner les historiques
        for key in fine_tuning_history.history:
            history.history[key].extend(fine_tuning_history.history[key])
    
    # Étape 5: Évaluation du modèle
    logging.info("Étape 5: Évaluation du modèle")
    
    # Sauvegarder le modèle final
    final_model_path = os.path.join(model_output_dir, 'final_model.h5')
    model.save(final_model_path)
    logging.info(f"Modèle final sauvegardé à {final_model_path}")
    
    # Tracer et sauvegarder les courbes d'entraînement
    plot_training_history(history, model_output_dir)
    
    # Évaluation sur le jeu de test
    evaluator = ModelEvaluator(model=model)
    evaluation_dir = os.path.join(model_output_dir, 'evaluation')
    
    metrics = evaluator.evaluate_model(
        test_generator=test_gen,
        output_dir=evaluation_dir
    )
    
    # Étape 6: Optimisation du modèle pour déploiement (si demandé)
    if args.optimize:
        logging.info("Étape 6: Optimisation du modèle pour déploiement")
        
        optimizer = ModelOptimizer(model=model)
        
        # Répertoire pour les modèles optimisés
        optimized_dir = os.path.join(model_output_dir, 'optimized')
        os.makedirs(optimized_dir, exist_ok=True)
        
        # Optimisation pour TFLite (quantification dynamique)
        tflite_path = os.path.join(optimized_dir, 'model_quantized.tflite')
        optimizer.optimize_for_tflite(
            output_path=tflite_path,
            quantize=True,
            dynamic_range=True
        )
        
        # Optimisation pour web (si tensorflow.js est installé)
        try:
            web_model_path = os.path.join(optimized_dir, 'web_model')
            optimizer.optimize_for_web(
                output_dir=web_model_path,
                model_name="cashew_anthracnose_detector"
            )
        except ImportError:
            logging.warning("TensorFlow.js n'est pas installé, optimisation pour web ignorée")
    
    logging.info("Entraînement et évaluation terminés avec succès!")
    return 0

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logging.error(f"Erreur lors de l'exécution: {str(e)}", exc_info=True)
