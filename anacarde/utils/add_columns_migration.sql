-- Script de migration pour ajouter les nouvelles colonnes à la table anacarde_analyses existante
-- À exécuter manuellement si nécessaire

-- Ajout des colonnes pour les valeurs calculées
ALTER TABLE anacarde_analyses ADD COLUMN IF NOT EXISTS croissance_estimee NUMERIC;
ALTER TABLE anacarde_analyses ADD COLUMN IF NOT EXISTS sante_globale NUMERIC;
ALTER TABLE anacarde_analyses ADD COLUMN IF NOT EXISTS risque_anthracnose NUMERIC;

-- Ajout de commentaires pour documentation
COMMENT ON COLUMN anacarde_analyses.croissance_estimee IS 'Pourcentage de croissance estimée de la parcelle (0-100)';
COMMENT ON COLUMN anacarde_analyses.sante_globale IS 'Score de santé globale de la parcelle (0-100)';
COMMENT ON COLUMN anacarde_analyses.risque_anthracnose IS 'Pourcentage de risque d''anthracnose (0-100)';

-- Message indiquant la fin de la migration
DO $$
BEGIN
    RAISE NOTICE 'Migration terminée avec succès: ajout des colonnes croissance_estimee, sante_globale et risque_anthracnose à la table anacarde_analyses';
END $$;
