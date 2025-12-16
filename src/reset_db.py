"""
Script pour réinitialiser et reconfigurer la base de données.
Ce script supprime et recrée les tables en utilisant directement le schéma SQL.
"""

from sqlalchemy import create_engine, text
import os

# Configuration de la base de données
DB_URI = 'postgresql://postgres:postgis663@localhost:5001/cacao_surveillance'

def reset_database():
    """Supprime et recrée les tables de la base de données."""
    
    engine = create_engine(DB_URI)
    conn = engine.connect()
    
    try:
        # Début d'une transaction
        trans = conn.begin()
        
        print("Suppression des tables existantes...")
        
        # Supprimer les tables dans l'ordre inverse de création (pour éviter les problèmes de clés étrangères)
        conn.execute(text("DROP TABLE IF EXISTS satellite_images CASCADE;"))
        conn.execute(text("DROP TABLE IF EXISTS anacarde_analyses CASCADE;"))
        conn.execute(text("DROP TABLE IF EXISTS alerts CASCADE;"))
        conn.execute(text("DROP TABLE IF EXISTS analyses CASCADE;"))
        conn.execute(text("DROP TABLE IF EXISTS parcels CASCADE;"))
        conn.execute(text("DROP TABLE IF EXISTS users CASCADE;"))
        
        print("Lecture du fichier de schéma SQL principal...")
        
        # Lire le fichier de schéma SQL
        schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
        with open(schema_path, 'r') as f:
            schema_sql = f.read()
        
        print("Création des tables de base...")
        
        # Exécuter le schéma SQL principal
        conn.execute(text(schema_sql))
        
        print("Lecture du schéma d'extension pour l'anacarde...")
        
        # Lire le fichier d'extension pour l'anacarde
        anacarde_schema_path = os.path.join(os.path.dirname(__file__), '..', 'anacarde', 'utils', 'schema_extension.sql')
        if os.path.exists(anacarde_schema_path):
            with open(anacarde_schema_path, 'r') as f:
                anacarde_schema_sql = f.read()
            
            print("Création des tables spécifiques à l'anacarde...")
            
            # Exécuter le schéma d'extension pour l'anacarde
            conn.execute(text(anacarde_schema_sql))
        else:
            print(f"AVERTISSEMENT: Le fichier d'extension {anacarde_schema_path} n'a pas été trouvé")
        
        # Valider la transaction
        trans.commit()
        
        print("Base de données réinitialisée avec succès!")
        
    except Exception as e:
        # En cas d'erreur, annuler la transaction
        trans.rollback()
        print(f"Erreur lors de la réinitialisation de la base de données: {str(e)}")
    finally:
        # Fermer la connexion
        conn.close()

if __name__ == "__main__":
    reset_database()
