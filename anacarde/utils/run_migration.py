"""
Script pour exécuter la migration des colonnes sur la table anacarde_analyses.
Ce script ajoute les nouvelles colonnes sans réinitialiser la base de données.
"""

from sqlalchemy import create_engine, text
import os
import sys

# Récupérer le chemin du projet
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(PROJECT_ROOT)

# Importer la configuration de la base de données depuis le script reset_db
from src.reset_db import DB_URI

def run_column_migration():
    """Ajoute les nouvelles colonnes à la table anacarde_analyses."""
    
    print("Connexion à la base de données:", DB_URI)
    engine = create_engine(DB_URI)
    conn = engine.connect()
    
    try:
        # Début d'une transaction
        trans = conn.begin()
        
        print("Lecture du fichier de migration SQL...")
        
        # Lire le fichier de migration SQL
        migration_path = os.path.join(os.path.dirname(__file__), 'add_columns_migration.sql')
        with open(migration_path, 'r') as f:
            migration_sql = f.read()
        
        print("Exécution de la migration pour ajouter les nouvelles colonnes...")
        
        # Exécuter la migration SQL
        conn.execute(text(migration_sql))
        
        # Valider les changements
        trans.commit()
        
        print("Migration terminée avec succès !")
        print("Les colonnes suivantes ont été ajoutées à la table anacarde_analyses:")
        print("- croissance_estimee: Pourcentage de croissance estimée (0-100)")
        print("- sante_globale: Score de santé globale de la parcelle (0-100)")
        print("- risque_anthracnose: Pourcentage de risque d'anthracnose (0-100)")
        
    except Exception as e:
        print(f"Erreur lors de la migration: {e}")
        trans.rollback()
        raise
    finally:
        conn.close()

if __name__ == "__main__":
    run_column_migration()
