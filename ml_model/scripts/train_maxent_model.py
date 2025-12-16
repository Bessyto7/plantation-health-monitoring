"""
Script pour entraîner le modèle MaxEnt avec les données environnementales collectées.
Ce script utilise scikit-learn pour implémenter une version simplifiée de MaxEnt.
"""

import os
import sys
import json
import pandas as pd
import numpy as np
import pickle
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline

# Ajouter les répertoires au path pour les importations
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(parent_dir)

# Configuration des chemins
ML_DIR = os.path.join(parent_dir, 'ml_model')
DATA_DIR = os.path.join(ML_DIR, 'data')
ENV_DATA_DIR = os.path.join(DATA_DIR, 'environmental')
MODELS_DIR = os.path.join(ML_DIR, 'models')
ANNOTATIONS_FILE = os.path.join(DATA_DIR, 'synthetic_annotations.csv')
MODEL_OUTPUT = os.path.join(MODELS_DIR, 'maxent_model.pkl')
IMPORTANCE_PLOT = os.path.join(MODELS_DIR, 'feature_importance.png')

os.makedirs(MODELS_DIR, exist_ok=True)

def load_data():
    """
    Charge les données annotées pour l'entraînement du modèle.
    
    Returns:
        X: Caractéristiques d'entraînement
        y: Étiquettes
        feature_names: Noms des caractéristiques
        parcels: Informations sur les parcelles
    """
    # Charger les annotations
    if not os.path.exists(ANNOTATIONS_FILE):
        print(f"Erreur: Fichier d'annotations introuvable: {ANNOTATIONS_FILE}")
        sys.exit(1)
    
    df = pd.read_csv(ANNOTATIONS_FILE)
    
    # Vérifier si des annotations existent
    if df['label'].isna().all() or (df['label'] == '').all():
        print("Erreur: Aucune annotation trouvée. Veuillez d'abord annoter les parcelles.")
        sys.exit(1)
    
    # Supprimer les lignes sans annotation
    df = df[df['label'].notna() & (df['label'] != '')]
    
    # Sélectionner les caractéristiques environnementales
    feature_columns = [
        'elevation_mean', 
        'aspect_mean', 
        'temp_mean', 
        'precipitation_sum', 
        'forest_distance', 
        'forest_cover_pct'
    ]
    
    # Préparer les données et étiquettes
    X = df[feature_columns].values
    y = df['label'].values
    
    # Garder les informations sur les parcelles
    parcels = df[['parcel_id', 'parcel_name', 'label']].copy()
    
    print(f"Données chargées: {len(X)} parcelles avec annotations")
    print(f"Distribution des classes: {dict(zip(*np.unique(y, return_counts=True)))}")
    
    return X, y, feature_columns, parcels

def train_model(X, y, feature_names):
    """
    Entraîne un modèle MaxEnt (ici implémenté comme un RandomForest).
    
    Args:
        X: Caractéristiques d'entraînement
        y: Étiquettes
        feature_names: Noms des caractéristiques
        
    Returns:
        Modèle entraîné
    """
    print("\nEntraînement du modèle...")
    
    # Créer un pipeline avec normalisation et Random Forest
    pipeline = Pipeline([
        ('scaler', StandardScaler()),
        ('classifier', RandomForestClassifier(n_estimators=100, random_state=42))
    ])
    
    # Note: Nous ne faisons pas de validation croisée en raison du petit nombre d'échantillons
    print("Entraînement sur l'ensemble des données (jeu de données trop petit pour la validation croisée)")
    
    # Entraîner le modèle sur toutes les données
    pipeline.fit(X, y)
    
    # Vérifier l'accuracy sur les données d'entraînement (pour information seulement)
    train_accuracy = pipeline.score(X, y)
    print(f"Accuracy sur les données d'entraînement: {train_accuracy:.2f}")
    print("Note: Cette métrique est optimiste car évaluée sur les données d'entraînement")
    
    # Sauvegarder le modèle
    with open(MODEL_OUTPUT, 'wb') as f:
        pickle.dump({
            'model': pipeline,
            'feature_names': feature_names
        }, f)
    
    print(f"Modèle sauvegardé: {MODEL_OUTPUT}")
    
    return pipeline

def analyze_feature_importance(model, feature_names):
    """
    Analyse et visualise l'importance des caractéristiques.
    
    Args:
        model: Modèle entraîné
        feature_names: Noms des caractéristiques
    """
    print("\nImportance des variables environnementales:")
    
    # Extraire l'importance des caractéristiques
    classifier = model.named_steps['classifier']
    importance = classifier.feature_importances_
    
    # Créer un DataFrame pour faciliter l'affichage
    importance_df = pd.DataFrame({
        'Feature': feature_names,
        'Importance': importance
    }).sort_values('Importance', ascending=False)
    
    # Afficher l'importance
    for i, row in importance_df.iterrows():
        print(f"- {row['Feature']}: {row['Importance']:.4f}")
    
    # Créer un graphique
    plt.figure(figsize=(10, 6))
    plt.barh(importance_df['Feature'], importance_df['Importance'])
    plt.xlabel('Importance')
    plt.title('Importance des variables environnementales pour la détection du CSSVD')
    plt.gca().invert_yaxis()  # Inverser l'axe y pour avoir la plus importante en haut
    plt.tight_layout()
    plt.savefig(IMPORTANCE_PLOT)
    print(f"Graphique d'importance sauvegardé: {IMPORTANCE_PLOT}")

def predict_risk_for_all_parcels(model, feature_names):
    """
    Fait des prédictions pour toutes les parcelles, y compris celles sans annotation.
    
    Args:
        model: Modèle entraîné
        feature_names: Noms des caractéristiques
    """
    print("\nPrédiction du risque pour toutes les parcelles...")
    
    # Charger toutes les données environnementales
    all_data = []
    for item in sorted(os.listdir(ENV_DATA_DIR)):
        if item.startswith('parcel_'):
            parcel_dir = os.path.join(ENV_DATA_DIR, item)
            env_file = os.path.join(parcel_dir, 'environmental_data.json')
            
            if os.path.exists(env_file):
                with open(env_file, 'r') as f:
                    env_data = json.load(f)
                
                # Extraire les caractéristiques
                features = {
                    'parcel_id': env_data['parcel_id'],
                    'parcel_name': env_data['parcel_name'],
                    'elevation_mean': env_data['elevation']['elevation_mean'],
                    'aspect_mean': env_data['elevation']['aspect_mean'],
                    'temp_mean': env_data['climate']['temp_mean'],
                    'precipitation_sum': env_data['climate']['precipitation_sum'],
                    'forest_distance': env_data['forest']['forest_distance'],
                    'forest_cover_pct': env_data['forest']['forest_cover_pct']
                }
                
                all_data.append(features)
    
    if not all_data:
        print("Aucune parcelle trouvée.")
        return
    
    # Convertir en DataFrame
    all_df = pd.DataFrame(all_data)
    
    # Extraire les caractéristiques
    X_all = all_df[feature_names].values
    
    # Faire des prédictions
    probas = model.predict_proba(X_all)
    predicted_class = model.predict(X_all)
    
    # Créer un DataFrame de résultats
    results = pd.DataFrame({
        'parcel_id': all_df['parcel_id'],
        'parcel_name': all_df['parcel_name'],
        'predicted_class': predicted_class
    })
    
    # Ajouter les probabilités pour chaque classe
    classes = model.classes_
    for i, cls in enumerate(classes):
        results[f'prob_{cls}'] = probas[:, i]
    
    # Ajouter un score de risque (probabilité combinée des classes infectées)
    infection_classes = [c for c in classes if 'infected' in c]
    if infection_classes:
        # Somme des probabilités des classes d'infection
        risk_cols = [f'prob_{cls}' for cls in infection_classes]
        results['risk_score'] = results[risk_cols].sum(axis=1)
    else:
        results['risk_score'] = 0
    
    # Trier par score de risque décroissant
    results = results.sort_values('risk_score', ascending=False)
    
    # Afficher les résultats
    print("\nRésultats de prédiction (triés par risque décroissant):")
    print("-" * 80)
    for i, row in results.iterrows():
        risk_msg = "ÉLEVÉ" if row['risk_score'] > 0.7 else "MOYEN" if row['risk_score'] > 0.3 else "FAIBLE"
        print(f"Parcelle {row['parcel_id']} ({row['parcel_name']}):")
        print(f"  Classe prédite: {row['predicted_class']}")
        print(f"  Score de risque: {row['risk_score']:.2f} ({risk_msg})")
        print(f"  Probabilités: ", end="")
        for cls in classes:
            print(f"{cls}: {row[f'prob_{cls}']:.2f}  ", end="")
        print("\n" + "-" * 80)
    
    # Sauvegarder les résultats
    results_file = os.path.join(DATA_DIR, 'risk_predictions.csv')
    results.to_csv(results_file, index=False)
    print(f"Prédictions sauvegardées: {results_file}")

def main():
    """Point d'entrée principal."""
    print("=== Entraînement du modèle MaxEnt pour la détection du CSSVD ===")
    
    # Charger les données
    X, y, feature_names, parcels = load_data()
    
    # Entraîner le modèle
    model = train_model(X, y, feature_names)
    
    # Analyser l'importance des caractéristiques
    analyze_feature_importance(model, feature_names)
    
    # Faire des prédictions pour toutes les parcelles
    predict_risk_for_all_parcels(model, feature_names)
    
    print("\n=== Entraînement terminé avec succès ===")
    print(f"Le modèle MaxEnt a été entraîné et sauvegardé dans: {MODEL_OUTPUT}")
    print("Ce modèle peut maintenant être utilisé pour la détection du risque CSSVD.")

if __name__ == "__main__":
    main()
