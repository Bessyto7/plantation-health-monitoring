-- Script pour supprimer la colonne analysis_metadata de la table anacarde_analyses
-- Cette colonne est devenue redondante avec les colonnes dédiées

-- Vérifier d'abord si la colonne existe
DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_name = 'anacarde_analyses'
        AND column_name = 'analysis_metadata'
    ) THEN
        -- Supprimer la colonne
        ALTER TABLE anacarde_analyses DROP COLUMN analysis_metadata;
        RAISE NOTICE 'Colonne analysis_metadata supprimée avec succès.';
    ELSE
        RAISE NOTICE 'La colonne analysis_metadata n''existe pas dans la table anacarde_analyses.';
    END IF;
END $$;
