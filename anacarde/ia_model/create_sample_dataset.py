"""
Script pour créer un échantillon équilibré du dataset new-aug-data
Cet échantillon sera suffisamment petit pour tenir dans Google Drive.
"""
import os
import random
import shutil
from pathlib import Path
import argparse

def create_sample_dataset(
    source_dir='D:/Downloads/new-aug-data/new cashew data',
    target_dir='D:/bessy/mass_hackathon/modele/anacarde/ia_model/data/sample',
    samples_per_class=1500,
    seed=42
):
    """
    Crée un échantillon équilibré du dataset.
    
    Args:
        source_dir: Répertoire source contenant le dataset complet
        target_dir: Répertoire cible pour l'échantillon
        samples_per_class: Nombre d'images à prendre pour chaque classe
        seed: Graine pour la reproductibilité
    """
    random.seed(seed)
    
    # Créer les répertoires cibles
    target_train_dir = os.path.join(target_dir, 'training')
    target_test_dir = os.path.join(target_dir, 'testing')
    
    for split in ['training', 'testing']:
        for class_name in ['healthy', 'anthracnose']:
            # Créer les dossiers cibles
            target_class_dir = os.path.join(target_dir, split, class_name)
            os.makedirs(target_class_dir, exist_ok=True)
            
            # Récupérer tous les fichiers de la classe dans le dataset source
            source_class_dir = os.path.join(source_dir, split, class_name)
            if not os.path.exists(source_class_dir):
                print(f"Dossier source {source_class_dir} introuvable!")
                continue
                
            # Lister toutes les images
            image_files = [f for f in os.listdir(source_class_dir) 
                          if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
            
            # Calculer le nombre d'échantillons à prendre
            # Pour l'entraînement, prendre le nombre spécifié
            # Pour le test, prendre un nombre proportionnel
            if split == 'training':
                n_samples = min(samples_per_class, len(image_files))
            else:
                # Typiquement 20-30% de la taille d'entraînement pour le test
                n_samples = min(int(samples_per_class * 0.25), len(image_files))
            
            # Sélectionner aléatoirement les fichiers
            selected_files = random.sample(image_files, n_samples)
            
            # Copier les fichiers sélectionnés
            for filename in selected_files:
                source_path = os.path.join(source_class_dir, filename)
                target_path = os.path.join(target_class_dir, filename)
                shutil.copy2(source_path, target_path)
                
            print(f"Copié {len(selected_files)} images de {split}/{class_name}")
    
    # Calculer la taille totale du dataset échantillonné
    total_size = 0
    for root, dirs, files in os.walk(target_dir):
        for file in files:
            total_size += os.path.getsize(os.path.join(root, file))
    
    print(f"\nÉchantillon créé avec succès dans {target_dir}")
    print(f"Taille totale de l'échantillon: {total_size / (1024*1024*1024):.2f} Go")
    
    # Compter le nombre d'images
    image_count = {
        'training': {'healthy': 0, 'anthracnose': 0},
        'testing': {'healthy': 0, 'anthracnose': 0}
    }
    
    for split in ['training', 'testing']:
        for class_name in ['healthy', 'anthracnose']:
            dir_path = os.path.join(target_dir, split, class_name)
            if os.path.exists(dir_path):
                image_count[split][class_name] = len([f for f in os.listdir(dir_path) 
                                                  if f.lower().endswith(('.jpg', '.jpeg', '.png'))])
    
    print("\nRépartition des images:")
    for split, classes in image_count.items():
        print(f"  {split.capitalize()}: {classes['healthy']} images saines, {classes['anthracnose']} images avec anthracnose")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Crée un échantillon équilibré du dataset new-aug-data")
    parser.add_argument("--source", type=str, default="D:/Downloads/new-aug-data/new cashew data",
                        help="Répertoire source du dataset complet")
    parser.add_argument("--target", type=str, default="D:/bessy/mass_hackathon/modele/anacarde/ia_model/data/sample",
                        help="Répertoire cible pour l'échantillon")
    parser.add_argument("--samples", type=int, default=1500,
                        help="Nombre d'échantillons par classe pour l'entraînement")
    
    args = parser.parse_args()
    create_sample_dataset(args.source, args.target, args.samples)
