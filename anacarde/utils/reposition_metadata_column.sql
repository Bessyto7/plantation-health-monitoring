-- Script pour repositionner la colonne analysis_metadata après les nouvelles colonnes
-- dans la table anacarde_analyses

-- Étape 1: Créer une colonne temporaire avec le même contenu
ALTER TABLE anacarde_analyses 
ADD COLUMN analysis_metadata_temp JSONB;

-- Étape 2: Copier les données existantes
UPDATE anacarde_analyses 
SET analysis_metadata_temp = analysis_metadata;

-- Étape 3: Supprimer l'ancienne colonne
ALTER TABLE anacarde_analyses 
DROP COLUMN analysis_metadata;

-- Étape 4: Créer la nouvelle colonne dans la position souhaitée
-- (après les trois nouvelles colonnes)
ALTER TABLE anacarde_analyses 
ADD COLUMN analysis_metadata JSONB;

-- Étape 5: Restaurer les données
UPDATE anacarde_analyses 
SET analysis_metadata = analysis_metadata_temp;

-- Étape 6: Supprimer la colonne temporaire
ALTER TABLE anacarde_analyses 
DROP COLUMN analysis_metadata_temp;

-- Étape 7: Ajouter un commentaire expliquant la structure
COMMENT ON COLUMN anacarde_analyses.analysis_metadata IS 'Données d''analyse complètes en JSON (repositionné après les colonnes individuelles)';

-- Message indiquant la fin de la migration
DO $$
BEGIN
    RAISE NOTICE 'Repositionnement de la colonne analysis_metadata terminé avec succès';
END $$;
