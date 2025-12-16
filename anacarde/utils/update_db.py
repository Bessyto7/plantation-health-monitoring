"""
Script pour mettre à jour la base de données avec les nouvelles tables pour l'anacarde.
Ce script ajoute les tables définies dans schema_extension.sql sans modifier les tables existantes.
"""

from sqlalchemy import create_engine, text
import os

# Configuration de la base de données (même que celle utilisée dans l'application)
DB_URI = 'postgresql://postgres:postgis663@localhost:5001/cacao_surveillance'

def update_database_for_anacarde():
    """Ajoute les nouvelles tables pour l'anacarde à la base de données existante."""
    
    engine = create_engine(DB_URI)
    conn = engine.connect()
    
    try:
        # Début d'une transaction
        trans = conn.begin()
        
        print("Lecture du fichier d'extension du schéma pour l'anacarde...")
        
        # Lire le fichier de schéma d'extension SQL
        current_dir = os.path.dirname(os.path.abspath(__file__))
        schema_path = os.path.join(current_dir, 'schema_extension.sql')
        
        if not os.path.exists(schema_path):
            print(f"ERREUR: Fichier {schema_path} non trouvé!")
            return False
            
        with open(schema_path, 'r') as f:
            schema_sql = f.read()
        
        print("Ajout des nouvelles tables pour l'anacarde...")
        
        # Exécuter le schéma SQL d'extension
        conn.execute(text(schema_sql))
        
        # Valider la transaction
        trans.commit()
        
        print("Base de données mise à jour avec succès pour l'anacarde!")
        return True
        
    except Exception as e:
        # En cas d'erreur, annuler la transaction
        trans.rollback()
        print(f"Erreur lors de la mise à jour de la base de données: {str(e)}")
        return False
    finally:
        # Fermer la connexion
        conn.close()

if __name__ == "__main__":
    update_database_for_anacarde()
