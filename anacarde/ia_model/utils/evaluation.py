"""
Module d'évaluation des performances du modèle de détection d'anthracnose
"""
import os
import numpy as np
import tensorflow as tf
import matplotlib.pyplot as plt
from sklearn.metrics import confusion_matrix, classification_report, roc_curve, auc
import seaborn as sns
import logging
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
import io

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class ModelEvaluator:
    """Classe pour évaluer les performances du modèle"""
    
    def __init__(self, model=None, model_path=None):
        """
        Initialise l'évaluateur de modèle
        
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
    
    def evaluate_model(self, test_generator, output_dir=None):
        """
        Évalue le modèle sur un jeu de données de test
        
        Args:
            test_generator: Générateur de données de test
            output_dir: Répertoire pour sauvegarder les résultats d'évaluation
        
        Returns:
            Dictionnaire des métriques d'évaluation
        """
        if self.model is None:
            raise ValueError("Aucun modèle à évaluer. Utilisez load_model() d'abord.")
        
        # Créer le répertoire de sortie si nécessaire
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
        
        # Évaluer le modèle
        logging.info("Évaluation du modèle sur le jeu de test...")
        results = self.model.evaluate(
            test_generator,
            verbose=1
        )
        
        # Collecter les métriques
        metrics = {name: value for name, value in zip(self.model.metrics_names, results)}
        
        logging.info(f"Métriques d'évaluation: {metrics}")
        
        # Générer prédictions pour analyse détaillée
        logging.info("Génération des prédictions pour analyse détaillée...")
        
        # Réinitialiser le générateur pour éviter des résultats partiels
        test_generator.reset()
        
        # Prédire les étiquettes
        y_pred_prob = self.model.predict(test_generator, verbose=1)
        
        # Convertir en prédictions binaires (pour la classification binaire)
        if y_pred_prob.shape[1] if len(y_pred_prob.shape) > 1 else 1 == 1:
            y_pred = (y_pred_prob > 0.5).astype(int)
        else:
            y_pred = np.argmax(y_pred_prob, axis=1)
        
        # Obtenir les vraies étiquettes
        y_true = test_generator.classes
        
        # Si c'est une classification binaire mais que y_pred a une dimension supplémentaire
        if len(y_pred.shape) > 1 and y_pred.shape[1] == 1:
            y_pred = y_pred.flatten()
        
        # Créer les labels de classe
        class_labels = list(test_generator.class_indices.keys())
        
        # Sauvegarder toutes les analyses dans un rapport
        if output_dir:
            report_path = os.path.join(output_dir, "evaluation_report.txt")
            with open(report_path, 'w') as f:
                f.write("Rapport d'évaluation du modèle de détection d'anthracnose\n")
                f.write("="*50 + "\n\n")
                
                f.write("1. Métriques globales\n")
                f.write("-"*30 + "\n")
                for metric, value in metrics.items():
                    f.write(f"{metric}: {value:.4f}\n")
                f.write("\n")
                
                f.write("2. Rapport de classification détaillé\n")
                f.write("-"*30 + "\n")
                f.write(classification_report(y_true, y_pred, target_names=class_labels))
                f.write("\n")
            
            logging.info(f"Rapport d'évaluation sauvegardé à {report_path}")
            
            # Générer les graphiques d'évaluation
            self._generate_evaluation_plots(
                y_true, y_pred, y_pred_prob, class_labels, output_dir
            )
        
        return metrics
    
    def _generate_evaluation_plots(self, y_true, y_pred, y_pred_prob, class_labels, output_dir):
        """
        Génère des graphiques d'évaluation
        
        Args:
            y_true: Vraies étiquettes
            y_pred: Étiquettes prédites
            y_pred_prob: Probabilités prédites
            class_labels: Noms des classes
            output_dir: Répertoire de sortie pour les graphiques
        """
        # Configuration du style de matplotlib
        plt.style.use('ggplot')
        
        # 1. Matrice de confusion
        plt.figure(figsize=(10, 8))
        cm = confusion_matrix(y_true, y_pred)
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                   xticklabels=class_labels, yticklabels=class_labels)
        plt.title('Matrice de confusion')
        plt.xlabel('Prédiction')
        plt.ylabel('Vraie classe')
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'confusion_matrix.png'), dpi=300)
        plt.close()
        
        # Pour la classification binaire uniquement
        is_binary = len(class_labels) == 2
        if is_binary:
            # Ajuster y_pred_prob pour obtenir les probs de la classe positive
            if len(y_pred_prob.shape) > 1 and y_pred_prob.shape[1] > 1:
                y_pred_prob = y_pred_prob[:, 1]
            elif len(y_pred_prob.shape) > 1:
                y_pred_prob = y_pred_prob.flatten()
            
            # 2. Courbe ROC
            fpr, tpr, _ = roc_curve(y_true, y_pred_prob)
            roc_auc = auc(fpr, tpr)
            
            plt.figure(figsize=(10, 8))
            plt.plot(fpr, tpr, color='darkorange', lw=2, 
                    label=f'ROC curve (area = {roc_auc:.2f})')
            plt.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--')
            plt.xlim([0.0, 1.0])
            plt.ylim([0.0, 1.05])
            plt.xlabel('Taux de faux positifs')
            plt.ylabel('Taux de vrais positifs')
            plt.title('Courbe ROC')
            plt.legend(loc="lower right")
            plt.tight_layout()
            plt.savefig(os.path.join(output_dir, 'roc_curve.png'), dpi=300)
            plt.close()
        
        # 3. Rapport de performance sous forme de tableau
        report = classification_report(
            y_true, y_pred, target_names=class_labels, output_dict=True
        )
        
        # Convertir en dataframe pour meilleure visualisation
        report_df = pd.DataFrame(report).transpose()
        
        plt.figure(figsize=(12, 8))
        sns.heatmap(report_df.iloc[:-3, :].astype(float), annot=True, cmap='YlGnBu', fmt='.2f')
        plt.title('Rapport de performance par classe')
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'class_performance.png'), dpi=300)
        plt.close()
    
    def predict_image(self, image_path, class_names=None):
        """
        Prédit la classe d'une image
        
        Args:
            image_path: Chemin vers l'image à prédire
            class_names: Noms des classes (optionnel)
        
        Returns:
            Dictionnaire avec la classe prédite et sa probabilité
        """
        if self.model is None:
            raise ValueError("Aucun modèle à utiliser. Utilisez load_model() d'abord.")
        
        # Définir les noms de classes par défaut si non fournis
        if class_names is None:
            class_names = ['healthy', 'anthracnose']
        
        # Charger et prétraiter l'image
        img = tf.keras.preprocessing.image.load_img(
            image_path, target_size=(224, 224)
        )
        img_array = tf.keras.preprocessing.image.img_to_array(img)
        img_array = img_array / 255.0  # Normalisation
        img_array = np.expand_dims(img_array, axis=0)  # Ajouter dimension batch
        
        # Prédire
        predictions = self.model.predict(img_array)
        
        # Pour la classification binaire
        if predictions.shape[1] if len(predictions.shape) > 1 else 1 == 1:
            probability = float(predictions[0][0] if len(predictions.shape) > 1 else predictions[0])
            predicted_class = int(probability > 0.5)
            class_probability = probability if predicted_class == 1 else 1 - probability
        else:
            # Pour la classification multi-classes
            predicted_class = np.argmax(predictions[0])
            class_probability = float(predictions[0][predicted_class])
        
        result = {
            'class_name': class_names[predicted_class],
            'class_index': predicted_class,
            'probability': class_probability
        }
        
        logging.info(f"Image {image_path} classifiée comme '{result['class_name']}' "
                    f"avec une probabilité de {result['probability']:.4f}")
        
        return result
    
    def visualize_prediction(self, image_path, output_path=None, class_names=None):
        """
        Visualise la prédiction sur une image
        
        Args:
            image_path: Chemin vers l'image à prédire
            output_path: Chemin pour sauvegarder la visualisation (optionnel)
            class_names: Noms des classes (optionnel)
        
        Returns:
            PIL.Image avec la visualisation
        """
        if self.model is None:
            raise ValueError("Aucun modèle à utiliser. Utilisez load_model() d'abord.")
        
        # Prédire sur l'image
        prediction = self.predict_image(image_path, class_names)
        
        # Définir les noms de classes par défaut si non fournis
        if class_names is None:
            class_names = ['healthy', 'anthracnose']
        
        # Ouvrir l'image originale
        img = Image.open(image_path)
        
        # Créer une image pour la visualisation
        draw = ImageDraw.Draw(img)
        
        # Déterminer la taille de l'overlay
        box_width = img.width
        box_height = 30 if img.height > 100 else img.height // 3
        
        # Dessiner l'overlay avec couleur selon la prédiction
        if prediction['class_name'] == 'healthy':
            color = (0, 255, 0, 180)  # Vert semi-transparent pour sain
        else:
            color = (255, 0, 0, 180)  # Rouge semi-transparent pour anthracnose
        
        # Créer une nouvelle image pour l'overlay
        overlay = Image.new('RGBA', (box_width, box_height), color)
        
        # Fusionner avec l'image originale
        if img.mode != 'RGBA':
            img = img.convert('RGBA')
        
        img.paste(overlay, (0, 0), overlay)
        
        # Ajouter du texte
        draw = ImageDraw.Draw(img)
        font_size = box_height - 10
        
        # Utilisez une police système par défaut
        try:
            font = ImageFont.truetype("arial.ttf", font_size)
        except IOError:
            # Fallback sur une police par défaut
            font = ImageFont.load_default()
        
        text = f"{prediction['class_name']} ({prediction['probability']:.2f})"
        draw.text((10, 5), text, fill="white", font=font)
        
        # Sauvegarder si nécessaire
        if output_path:
            img.save(output_path)
            logging.info(f"Visualisation sauvegardée à {output_path}")
        
        return img
    
    def batch_predict(self, image_dir, output_dir=None, class_names=None):
        """
        Prédit sur un lot d'images
        
        Args:
            image_dir: Répertoire contenant des images
            output_dir: Répertoire pour sauvegarder les résultats (optionnel)
            class_names: Noms des classes (optionnel)
        
        Returns:
            DataFrame avec les résultats
        """
        if self.model is None:
            raise ValueError("Aucun modèle à utiliser. Utilisez load_model() d'abord.")
        
        # Créer le répertoire de sortie si nécessaire
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
        
        # Récupérer la liste des images
        image_files = [f for f in os.listdir(image_dir) 
                      if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
        
        results = []
        
        for img_file in image_files:
            img_path = os.path.join(image_dir, img_file)
            
            try:
                # Prédire
                prediction = self.predict_image(img_path, class_names)
                
                # Ajouter aux résultats
                result = {
                    'image': img_file,
                    'class': prediction['class_name'],
                    'probability': prediction['probability']
                }
                results.append(result)
                
                # Générer visualisation si demandé
                if output_dir:
                    output_img_path = os.path.join(output_dir, f"pred_{img_file}")
                    self.visualize_prediction(img_path, output_img_path, class_names)
            
            except Exception as e:
                logging.error(f"Erreur lors de la prédiction sur {img_file}: {str(e)}")
        
        # Convertir en DataFrame
        results_df = pd.DataFrame(results)
        
        # Sauvegarder les résultats si demandé
        if output_dir and not results_df.empty:
            csv_path = os.path.join(output_dir, "batch_predictions.csv")
            results_df.to_csv(csv_path, index=False)
            logging.info(f"Résultats sauvegardés à {csv_path}")
        
        return results_df

# Exemple d'utilisation du module
if __name__ == "__main__":
    # Exemple avec un modèle fictif
    input_shape = (224, 224, 3)
    model = tf.keras.Sequential([
        tf.keras.layers.Input(shape=input_shape),
        tf.keras.layers.Conv2D(16, 3, activation='relu'),
        tf.keras.layers.GlobalAveragePooling2D(),
        tf.keras.layers.Dense(1, activation='sigmoid')
    ])
    model.compile(optimizer='adam', loss='binary_crossentropy')
    
    # Créer l'évaluateur
    evaluator = ModelEvaluator(model=model)
    
    # Les fonctions d'évaluation seraient appelées avec des données réelles
