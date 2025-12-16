"""
Script pour faciliter l'annotation des données collectées.
Ce script génère un fichier CSV contenant toutes les parcelles
avec leurs données environnementales et permet d'ajouter manuellement
des étiquettes pour l'entraînement du modèle.
"""

import os
import sys
import json
import csv
import pandas as pd
import glob

# Ajouter les répertoires au path pour les importations
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(parent_dir)

# Configuration des chemins
ML_DIR = os.path.join(parent_dir, 'ml_model')
DATA_DIR = os.path.join(ML_DIR, 'data')
RAW_IMG_DIR = os.path.join(DATA_DIR, 'raw')
ENV_DATA_DIR = os.path.join(DATA_DIR, 'environmental')
ANNOTATIONS_FILE = os.path.join(DATA_DIR, 'annotations.csv')

def extract_environmental_data():
    """
    Extrait les données environnementales de toutes les parcelles.
    
    Returns:
        Liste de dictionnaires contenant les données environnementales
    """
    data_list = []
    
    # Parcourir les répertoires de parcelles
    for item in sorted(os.listdir(ENV_DATA_DIR)):
        if item.startswith('parcel_'):
            parcel_dir = os.path.join(ENV_DATA_DIR, item)
            env_file = os.path.join(parcel_dir, 'environmental_data.json')
            
            if os.path.exists(env_file):
                with open(env_file, 'r') as f:
                    env_data = json.load(f)
                
                # Extraire les informations importantes
                parcel_data = {
                    'parcel_id': env_data['parcel_id'],
                    'parcel_name': env_data['parcel_name'],
                    'elevation_mean': env_data['elevation']['elevation_mean'],
                    'aspect_mean': env_data['elevation']['aspect_mean'],
                    'temp_mean': env_data['climate']['temp_mean'],
                    'precipitation_sum': env_data['climate']['precipitation_sum'],
                    'forest_distance': env_data['forest']['forest_distance'],
                    'forest_cover_pct': env_data['forest']['forest_cover_pct'],
                    'label': ''  # Champ vide pour l'annotation
                }
                
                # Vérifier si des images sont disponibles
                rgb_path = glob.glob(os.path.join(RAW_IMG_DIR, f"parcel_{env_data['parcel_id']}", "rgb_*.png"))
                ndvi_path = glob.glob(os.path.join(RAW_IMG_DIR, f"parcel_{env_data['parcel_id']}", "ndvi_*.png"))
                
                parcel_data['has_rgb_image'] = len(rgb_path) > 0
                parcel_data['has_ndvi_image'] = len(ndvi_path) > 0
                
                data_list.append(parcel_data)
    
    return data_list

def generate_annotation_file():
    """
    Génère un fichier CSV pour l'annotation.
    Si le fichier existe déjà, le met à jour avec de nouvelles parcelles.
    """
    # Extraire les données environnementales
    env_data_list = extract_environmental_data()
    
    # Si le fichier existe déjà, le charger et le mettre à jour
    if os.path.exists(ANNOTATIONS_FILE):
        existing_df = pd.read_csv(ANNOTATIONS_FILE)
        
        # Convertir la liste en DataFrame
        new_df = pd.DataFrame(env_data_list)
        
        # Fusionner en conservant les étiquettes existantes
        merged_df = pd.merge(new_df, existing_df[['parcel_id', 'label']], 
                            on='parcel_id', how='left', suffixes=('', '_old'))
        
        # Si une étiquette existe déjà, l'utiliser
        merged_df['label'] = merged_df.apply(
            lambda row: row['label_old'] if pd.notna(row['label_old']) else row['label'],
            axis=1
        )
        
        # Supprimer la colonne temporaire
        merged_df = merged_df.drop('label_old', axis=1, errors='ignore')
        
        # Sauvegarder le fichier mis à jour
        merged_df.to_csv(ANNOTATIONS_FILE, index=False)
        
        print(f"Fichier d'annotations mis à jour: {ANNOTATIONS_FILE}")
        print(f"Total: {len(merged_df)} parcelles, dont {merged_df['label'].notna().sum()} déjà annotées.")
        
    else:
        # Créer un nouveau fichier
        df = pd.DataFrame(env_data_list)
        df.to_csv(ANNOTATIONS_FILE, index=False)
        
        print(f"Nouveau fichier d'annotations créé: {ANNOTATIONS_FILE}")
        print(f"Total: {len(df)} parcelles à annoter.")
    
    print("\nPour annoter les parcelles:")
    print("1. Ouvrez le fichier CSV dans Excel ou un éditeur de texte")
    print("2. Pour chaque parcelle, ajoutez une des étiquettes suivantes dans la colonne 'label':")
    print("   - 'healthy': parcelle en bonne santé")
    print("   - 'infected_early': infection précoce de CSSVD")
    print("   - 'infected_advanced': infection avancée de CSSVD")
    print("3. Sauvegardez le fichier et réexécutez ce script pour vérifier votre progression")

def show_annotation_stats():
    """
    Affiche les statistiques d'annotation si le fichier existe.
    """
    if not os.path.exists(ANNOTATIONS_FILE):
        return
    
    df = pd.read_csv(ANNOTATIONS_FILE)
    total = len(df)
    annotated = df['label'].notna().sum()
    remaining = total - annotated
    
    print("\nStatistiques d'annotation:")
    print(f"- Total: {total} parcelles")
    print(f"- Annotées: {annotated} parcelles ({annotated/total*100:.1f}%)")
    print(f"- Restantes: {remaining} parcelles")
    
    # Distribution des étiquettes
    if annotated > 0:
        print("\nDistribution des étiquettes:")
        label_counts = df['label'].value_counts()
        for label, count in label_counts.items():
            if pd.notna(label) and label != '':
                print(f"- {label}: {count} parcelles ({count/annotated*100:.1f}%)")

def main():
    """Point d'entrée principal."""
    # Créer le répertoire de données si nécessaire
    os.makedirs(DATA_DIR, exist_ok=True)
    
    print("Génération du fichier d'annotations pour MaxEnt...")
    generate_annotation_file()
    
    # Afficher les statistiques d'annotation
    show_annotation_stats()
    
    print("\nCe fichier sera utilisé pour entraîner le modèle MaxEnt.")
    print("Une fois les annotations complétées, utilisez le script hybrid_model_builder.py pour entraîner le modèle.")

if __name__ == "__main__":
    main()
