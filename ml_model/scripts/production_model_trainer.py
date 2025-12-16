"""
Script d'entraînement pour un modèle de production réaliste.
Ce script entraîne le modèle sur un jeu de données externe, puis
l'applique aux parcelles des utilisateurs pour prédire leur risque CSSVD.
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
import datetime

# Ajouter les répertoires au path pour les importations
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(parent_dir)

# Configuration des chemins
ML_DIR = os.path.join(parent_dir, 'ml_model')
DATA_DIR = os.path.join(ML_DIR, 'data')
ENV_DATA_DIR = os.path.join(DATA_DIR, 'environmental')
MODELS_DIR = os.path.join(ML_DIR, 'models')
EXTERNAL_DATA = os.path.join(DATA_DIR, 'external_training_data.csv')
FEATURES_DIR = os.path.join(ML_DIR, 'features')
MODEL_OUTPUT = os.path.join(MODELS_DIR, 'production_model.pkl')
IMPORTANCE_PLOT = os.path.join(MODELS_DIR, 'feature_importance_production.png')
MODEL_METRICS = os.path.join(MODELS_DIR, 'model_performance.json')

# Créer les répertoires s'ils n'existent pas
for directory in [MODELS_DIR, FEATURES_DIR]:
    os.makedirs(directory, exist_ok=True)

def load_external_training_data():
    """
    Charge le jeu de données d'entraînement externe.
    
    Returns:
        X_train: Caractéristiques d'entraînement
        X_test: Caractéristiques de test
        y_train: Étiquettes d'entraînement
        y_test: Étiquettes de test
        feature_names: Noms des caractéristiques
    """
    if not os.path.exists(EXTERNAL_DATA):
        print(f"Erreur: Jeu de données externe introuvable: {EXTERNAL_DATA}")
        sys.exit(1)
    
    # Charger les données externes
    df = pd.read_csv(EXTERNAL_DATA)
    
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
    
    # Diviser en ensembles d'entraînement et de test (80/20)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    
    print(f"Données externes chargées: {len(df)} parcelles annotées")
    print(f"Distribution des classes: {dict(zip(*np.unique(y, return_counts=True)))}")
    print(f"Ensemble d'entraînement: {len(X_train)} parcelles")
    print(f"Ensemble de test: {len(X_test)} parcelles")
    
    return X_train, X_test, y_train, y_test, feature_columns

def train_production_model(X_train, X_test, y_train, y_test, feature_names):
    """
    Entraîne un modèle de production avec validation.
    
    Args:
        X_train, y_train: Données d'entraînement
        X_test, y_test: Données de test
        feature_names: Noms des caractéristiques
        
    Returns:
        Modèle entraîné et métriques de performance
    """
    print("\nEntraînement du modèle de production...")
    
    # Créer un pipeline avec normalisation et Random Forest
    pipeline = Pipeline([
        ('scaler', StandardScaler()),
        ('classifier', RandomForestClassifier(n_estimators=100, random_state=42))
    ])
    
    # Validation croisée sur l'ensemble d'entraînement
    cv_scores = cross_val_score(pipeline, X_train, y_train, cv=5)
    print(f"Accuracy (validation croisée): {cv_scores.mean():.2f} ± {cv_scores.std():.2f}")
    
    # Entraîner le modèle final sur l'ensemble d'entraînement
    pipeline.fit(X_train, y_train)
    
    # Évaluer sur l'ensemble de test
    test_score = pipeline.score(X_test, y_test)
    print(f"Accuracy (ensemble de test): {test_score:.2f}")
    
    # Prédictions détaillées sur l'ensemble de test
    y_pred = pipeline.predict(X_test)
    print("\nRapport de classification:")
    class_report = classification_report(y_test, y_pred, output_dict=True)
    print(classification_report(y_test, y_pred))
    
    # Matrice de confusion
    conf_matrix = confusion_matrix(y_test, y_pred)
    print("\nMatrice de confusion:")
    print(conf_matrix)
    
    # Sauvegarder les métriques
    metrics = {
        'cv_scores': cv_scores.tolist(),
        'cv_mean': float(cv_scores.mean()),
        'cv_std': float(cv_scores.std()),
        'test_accuracy': float(test_score),
        'classification_report': class_report,
        'confusion_matrix': conf_matrix.tolist(),
        'training_date': datetime.datetime.now().isoformat()
    }
    
    with open(MODEL_METRICS, 'w') as f:
        json.dump(metrics, f, indent=2)
    
    # Sauvegarder le modèle
    with open(MODEL_OUTPUT, 'wb') as f:
        pickle.dump({
            'model': pipeline,
            'feature_names': feature_names,
            'metrics': metrics
        }, f)
    
    print(f"Modèle sauvegardé: {MODEL_OUTPUT}")
    print(f"Métriques sauvegardées: {MODEL_METRICS}")
    
    return pipeline, metrics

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
    
    # Sauvegarder les données d'importance
    importance_file = os.path.join(FEATURES_DIR, 'feature_importance.csv')
    importance_df.to_csv(importance_file, index=False)
    print(f"Données d'importance sauvegardées: {importance_file}")

def extract_user_parcel_features():
    """
    Extrait les caractéristiques des parcelles des utilisateurs.
    
    Returns:
        DataFrame contenant les caractéristiques des parcelles utilisateurs
    """
    print("\nExtraction des caractéristiques des parcelles utilisateurs...")
    
    user_data = []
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
                
                user_data.append(features)
    
    if not user_data:
        print("Aucune parcelle utilisateur trouvée.")
        return None
    
    # Convertir en DataFrame
    user_df = pd.DataFrame(user_data)
    print(f"Caractéristiques extraites pour {len(user_df)} parcelles utilisateurs")
    
    # Sauvegarder les caractéristiques
    features_file = os.path.join(FEATURES_DIR, 'user_parcels_features.csv')
    user_df.to_csv(features_file, index=False)
    print(f"Caractéristiques sauvegardées: {features_file}")
    
    return user_df

def predict_user_parcels(model, feature_names):
    """
    Fait des prédictions pour les parcelles des utilisateurs.
    
    Args:
        model: Modèle entraîné
        feature_names: Noms des caractéristiques
    """
    print("\nPrédiction du risque pour les parcelles des utilisateurs...")
    
    # Extraire les caractéristiques des parcelles
    user_df = extract_user_parcel_features()
    if user_df is None:
        return
    
    # Extraire les caractéristiques
    X_user = user_df[feature_names].values
    
    # Faire des prédictions
    probas = model.predict_proba(X_user)
    predicted_class = model.predict(X_user)
    
    # Créer un DataFrame de résultats
    results = pd.DataFrame({
        'parcel_id': user_df['parcel_id'],
        'parcel_name': user_df['parcel_name'],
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
    
    # Ajouter un niveau de risque
    def risk_level(score):
        if score > 0.7:
            return "ÉLEVÉ"
        elif score > 0.3:
            return "MOYEN"
        else:
            return "FAIBLE"
    
    results['risk_level'] = results['risk_score'].apply(risk_level)
    
    # Trier par score de risque décroissant
    results = results.sort_values('risk_score', ascending=False)
    
    # Afficher les résultats
    print("\nRésultats de prédiction pour les parcelles utilisateurs:")
    print("-" * 80)
    for i, row in results.iterrows():
        print(f"Parcelle {row['parcel_id']} ({row['parcel_name']}):")
        print(f"  Classe prédite: {row['predicted_class']}")
        print(f"  Score de risque: {row['risk_score']:.2f} ({row['risk_level']})")
        print(f"  Probabilités: ", end="")
        for cls in classes:
            print(f"{cls}: {row[f'prob_{cls}']:.2f}  ", end="")
        print("\n" + "-" * 80)
    
    # Sauvegarder les prédictions
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    results_file = os.path.join(DATA_DIR, f'risk_predictions_{timestamp}.csv')
    results.to_csv(results_file, index=False)
    
    # Créer un lien symbolique vers la dernière prédiction
    latest_file = os.path.join(DATA_DIR, 'latest_risk_predictions.csv')
    results.to_csv(latest_file, index=False)
    
    print(f"Prédictions sauvegardées: {results_file}")
    print(f"Prédictions les plus récentes également disponibles: {latest_file}")
    
    return results

def generate_recommendation(results):
    """
    Génère des recommandations basées sur les prédictions.
    
    Args:
        results: DataFrame contenant les prédictions
    """
    print("\nRecommandations d'action:")
    print("-" * 80)
    
    # Parcelles à haut risque
    high_risk = results[results['risk_level'] == "ÉLEVÉ"]
    if len(high_risk) > 0:
        print("PARCELLES À RISQUE ÉLEVÉ - ACTION IMMÉDIATE REQUISE:")
        for i, row in high_risk.iterrows():
            print(f"- Parcelle {row['parcel_name']} (ID: {row['parcel_id']})")
            if 'infected_advanced' in row['predicted_class']:
                print(f"  ⚠️ Signes d'infection avancée détectés (confiance: {row['prob_infected_advanced']:.2f})")
                print(f"  📋 Recommandation: Inspection immédiate et mise en quarantaine")
            else:
                print(f"  ⚠️ Signes d'infection précoce détectés (confiance: {row['prob_infected_early']:.2f})")
                print(f"  📋 Recommandation: Inspection dans les 48 heures")
        print()
    
    # Parcelles à risque moyen
    medium_risk = results[results['risk_level'] == "MOYEN"]
    if len(medium_risk) > 0:
        print("PARCELLES À RISQUE MOYEN - SURVEILLANCE ACCRUE:")
        for i, row in medium_risk.iterrows():
            print(f"- Parcelle {row['parcel_name']} (ID: {row['parcel_id']})")
            print(f"  ⚠️ Risque modéré détecté (score: {row['risk_score']:.2f})")
            print(f"  📋 Recommandation: Surveillance hebdomadaire et nouvelle analyse dans 3-5 jours")
        print()
    
    # Parcelles à faible risque
    low_risk = results[results['risk_level'] == "FAIBLE"]
    if len(low_risk) > 0:
        print("PARCELLES À RISQUE FAIBLE - SURVEILLANCE NORMALE:")
        print(f"- {len(low_risk)} parcelles présentent un faible risque")
        print(f"  📋 Recommandation: Maintenir le calendrier habituel d'inspection")
    
    print("-" * 80)
    
    # Sauvegarder les recommandations
    recommendations_file = os.path.join(DATA_DIR, 'latest_recommendations.txt')
    with open(recommendations_file, 'w') as f:
        f.write("RECOMMANDATIONS DE GESTION CSSVD\n")
        f.write("================================\n\n")
        f.write(f"Généré le: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        if len(high_risk) > 0:
            f.write("PARCELLES À RISQUE ÉLEVÉ - ACTION IMMÉDIATE REQUISE:\n")
            for i, row in high_risk.iterrows():
                f.write(f"- Parcelle {row['parcel_name']} (ID: {row['parcel_id']})\n")
                if 'infected_advanced' in row['predicted_class']:
                    f.write(f"  * Signes d'infection avancée détectés (confiance: {row['prob_infected_advanced']:.2f})\n")
                    f.write(f"  * Recommandation: Inspection immédiate et mise en quarantaine\n")
                else:
                    f.write(f"  * Signes d'infection précoce détectés (confiance: {row['prob_infected_early']:.2f})\n")
                    f.write(f"  * Recommandation: Inspection dans les 48 heures\n")
            f.write("\n")
        
        if len(medium_risk) > 0:
            f.write("PARCELLES À RISQUE MOYEN - SURVEILLANCE ACCRUE:\n")
            for i, row in medium_risk.iterrows():
                f.write(f"- Parcelle {row['parcel_name']} (ID: {row['parcel_id']})\n")
                f.write(f"  * Risque modéré détecté (score: {row['risk_score']:.2f})\n")
                f.write(f"  * Recommandation: Surveillance hebdomadaire et nouvelle analyse dans 3-5 jours\n")
            f.write("\n")
        
        if len(low_risk) > 0:
            f.write("PARCELLES À RISQUE FAIBLE - SURVEILLANCE NORMALE:\n")
            f.write(f"- {len(low_risk)} parcelles présentent un faible risque\n")
            f.write(f"  * Recommandation: Maintenir le calendrier habituel d'inspection\n")
    
    print(f"Recommandations sauvegardées: {recommendations_file}")

def main():
    """Point d'entrée principal."""
    print("=== Entraînement d'un modèle de production pour la détection du CSSVD ===")
    
    # Charger les données d'entraînement externes
    X_train, X_test, y_train, y_test, feature_names = load_external_training_data()
    
    # Entraîner le modèle
    model, metrics = train_production_model(X_train, X_test, y_train, y_test, feature_names)
    
    # Analyser l'importance des caractéristiques
    analyze_feature_importance(model, feature_names)
    
    # Faire des prédictions pour les parcelles des utilisateurs
    results = predict_user_parcels(model, feature_names)
    
    # Générer des recommandations
    if results is not None:
        generate_recommendation(results)
    
    print("\n=== Traitement terminé avec succès ===")
    print(f"Le modèle de production a été entraîné et sauvegardé dans: {MODEL_OUTPUT}")
    print("Ce modèle est maintenant prêt à être utilisé en production pour la détection du risque CSSVD.")
    print("\nLes prédictions et recommandations sont disponibles dans les fichiers suivants:")
    print(f"- Prédictions: {os.path.join(DATA_DIR, 'latest_risk_predictions.csv')}")
    print(f"- Recommandations: {os.path.join(DATA_DIR, 'latest_recommendations.txt')}")

if __name__ == "__main__":
    main()
