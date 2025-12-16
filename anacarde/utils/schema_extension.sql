-- Extension du schéma SQL pour la détection de l'anthracnose sur l'anacarde
-- Ce fichier ajoute les tables nécessaires pour gérer les analyses spécifiques aux parcelles d'anacarde
-- Toutes les tables préexistantes sont réutilisées (users, parcels, etc.)

-- Table des analyses d'anacarde
CREATE TABLE IF NOT EXISTS anacarde_analyses (
    id SERIAL PRIMARY KEY,
    parcel_id INTEGER REFERENCES parcels(id),
    analysis_date TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    ndvi_mean NUMERIC,
    ndvi_min NUMERIC,
    ndvi_max NUMERIC,
    ndwi_mean NUMERIC,
    ndwi_min NUMERIC,
    ndwi_max NUMERIC,
    health_status VARCHAR(50), -- 'healthy', 'at_risk', 'infected'
    confidence_score NUMERIC,
    image_path VARCHAR(255),
    ndvi_image_path VARCHAR(255),
    -- Champs spécifiques à l'anthracnose
    anthracnose_risk_score NUMERIC, -- Score entre 0 et 1
    anthracnose_risk_level VARCHAR(20), -- 'FAIBLE', 'MOYEN', 'ÉLEVÉ'
    recommendation TEXT, -- Recommandation textuelle
    -- Données météorologiques
    avg_temperature NUMERIC,
    avg_humidity NUMERIC,
    days_favorable_to_anthracnose INTEGER,
    -- Référence aux images de feuilles (optionnel)
    leaf_image_id INTEGER,
    analysis_metadata JSONB,  -- Ce nom est correct car il est spécifique
    
    -- Nouvelles colonnes pour stocker les valeurs calculées
    croissance_estimee NUMERIC, -- Pourcentage de croissance estimée (0-100)
    sante_globale NUMERIC, -- Score de santé globale de la parcelle (0-100)
    risque_anthracnose NUMERIC -- Pourcentage de risque d'anthracnose (0-100)
);

-- Table pour les images de feuilles d'anacardier
CREATE TABLE IF NOT EXISTS anacarde_leaf_images (
    id SERIAL PRIMARY KEY,
    parcel_id INTEGER REFERENCES parcels(id),
    image_path VARCHAR(255),
    upload_date TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    processed BOOLEAN DEFAULT FALSE,
    -- Résultats d'analyse de l'image par IA
    is_anthracnose BOOLEAN,
    confidence_score NUMERIC,
    detection_areas JSONB -- Zones détectées au format JSON
);

-- Table pour les données météorologiques
CREATE TABLE IF NOT EXISTS anacarde_weather_data (
    id SERIAL PRIMARY KEY,
    latitude NUMERIC,
    longitude NUMERIC,
    date_recorded DATE,
    temperature_avg NUMERIC,
    temperature_min NUMERIC,
    temperature_max NUMERIC,
    humidity_pct NUMERIC,
    precipitation_mm NUMERIC,
    is_favorable_to_anthracnose BOOLEAN,
    -- Clé de région pour regrouper les données
    region_key VARCHAR(50)
);

-- Index pour optimiser les requêtes
CREATE INDEX IF NOT EXISTS anacarde_analyses_parcel_date_idx ON anacarde_analyses (parcel_id, analysis_date);
CREATE INDEX IF NOT EXISTS anacarde_leaf_images_parcel_idx ON anacarde_leaf_images (parcel_id);
CREATE INDEX IF NOT EXISTS anacarde_weather_data_region_date_idx ON anacarde_weather_data (region_key, date_recorded);
