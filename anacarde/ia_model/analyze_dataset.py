"""
Script d'analyse du dataset new-aug-data pour la détection d'anthracnose
Ne nécessite pas TensorFlow, seulement des dépendances légères
"""
import os
import sys
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import random
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def analyze_dataset(data_dir='D:/Downloads/new-aug-data/new cashew data'):
    """
    Analyse le dataset et affiche des informations sur sa structure
    
    Args:
        data_dir: Chemin vers le répertoire principal du dataset
    """
    logging.info(f"Analyse du dataset dans {data_dir}...")
    
    # Compteur pour chaque classe et ensemble
    counts = {
        'training': {'healthy': 0, 'anthracnose': 0},
        'testing': {'healthy': 0, 'anthracnose': 0}
    }
    
    # Extensions d'images supportées
    img_extensions = {'.jpg', '.jpeg', '.png'}
    
    # Vérifier l'existence des répertoires
    for split in ['training', 'testing']:
        split_dir = os.path.join(data_dir, split)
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
                         if Path(f).suffix.lower() in img_extensions]
            counts[split][class_name] = len(image_files)
            
            # Afficher quelques exemples de noms de fichiers
            if image_files:
                samples = random.sample(image_files, min(3, len(image_files)))
                logging.info(f"Exemples de fichiers dans {split}/{class_name}: {samples}")
    
    # Afficher les résultats
    print("\n" + "="*50)
    print("Analyse du dataset new-aug-data")
    print("="*50)
    
    total_images = 0
    for split, classes in counts.items():
        split_total = sum(classes.values())
        total_images += split_total
        healthy_pct = (classes['healthy'] / split_total * 100) if split_total > 0 else 0
        anthracnose_pct = (classes['anthracnose'] / split_total * 100) if split_total > 0 else 0
        
        print(f"\n{split.capitalize()}:")
        print(f"  - Images saines: {classes['healthy']} ({healthy_pct:.1f}%)")
        print(f"  - Images avec anthracnose: {classes['anthracnose']} ({anthracnose_pct:.1f}%)")
        print(f"  - Total: {split_total} images")
    
    print(f"\nTotal général: {total_images} images")
    
    # Afficher graphique
    try:
        plt.figure(figsize=(10, 6))
        
        # Données pour le graphique
        categories = ['Healthy', 'Anthracnose']
        training_values = [counts['training']['healthy'], counts['training']['anthracnose']]
        testing_values = [counts['testing']['healthy'], counts['testing']['anthracnose']]
        
        x = np.arange(len(categories))
        width = 0.35
        
        plt.bar(x - width/2, training_values, width, label='Training')
        plt.bar(x + width/2, testing_values, width, label='Testing')
        
        plt.xlabel('Classes')
        plt.ylabel('Nombre d\'images')
        plt.title('Distribution des images par classe et ensemble')
        plt.xticks(x, categories)
        plt.legend()
        
        # Sauvegarder le graphique
        output_dir = Path('anacarde/ia_model/analysis')
        output_dir.mkdir(exist_ok=True, parents=True)
        plt.savefig(output_dir / 'dataset_distribution.png')
        print(f"\nGraphique sauvegardé dans {output_dir / 'dataset_distribution.png'}")
        
        plt.close()
    except Exception as e:
        logging.error(f"Erreur lors de la création du graphique: {str(e)}")
    
    return counts

if __name__ == "__main__":
    # Utiliser le chemin fourni en argument ou la valeur par défaut
    data_path = sys.argv[1] if len(sys.argv) > 1 else 'D:/Downloads/new-aug-data/new cashew data'
    analyze_dataset(data_path)
