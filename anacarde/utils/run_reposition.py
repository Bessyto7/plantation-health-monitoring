"""
Script pour exécuter le repositionnement de la colonne analysis_metadata
dans la table anacarde_analyses.
"""

from sqlalchemy import create_engine, text
import os
import sys

# Récupérer le chemin du projet
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(PROJECT_ROOT)

# Importer la configuration de la base de données depuis le script reset_db
from src.reset_db import DB_URI

def reposition_metadata_column():
    """Repositionne la colonne analysis_metadata après les nouvelles colonnes."""
    
    print("Connexion à la base de données:", DB_URI)
    engine = create_engine(DB_URI)
    conn = engine.connect()
    
    try:
        # Début d'une transaction
        trans = conn.begin()
        
        print("Lecture du fichier SQL de repositionnement...")
        
        # Lire le fichier SQL
        script_path = os.path.join(os.path.dirname(__file__), 'reposition_metadata_column.sql')
        with open(script_path, 'r') as f:
            sql_script = f.read()
        
        print("Exécution du script de repositionnement...")
        
        # Exécuter le script SQL
        conn.execute(text(sql_script))
        
        # Valider les changements
        trans.commit()
        
        print("Repositionnement terminé avec succès !")
        print("La colonne analysis_metadata a été déplacée après les nouvelles colonnes:")
        print("- croissance_estimee")
        print("- sante_globale")
        print("- risque_anthracnose")
        
    except Exception as e:
        print(f"Erreur lors du repositionnement: {e}")
        trans.rollback()
        raise
    finally:
        conn.close()

if __name__ == "__main__":
    reposition_metadata_column()
