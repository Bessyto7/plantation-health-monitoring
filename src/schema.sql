-- Enable PostGIS extension if not already enabled
CREATE EXTENSION IF NOT EXISTS postgis;

-- Table des utilisateurs
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    email VARCHAR(100),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Table des parcelles
CREATE TABLE parcels (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    name VARCHAR(100),
    geometry GEOMETRY(POLYGON, 4326),
    area_hectares NUMERIC,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Table des analyses
CREATE TABLE analyses (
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
    -- Champs pour la détection CSSVD
    cssvd_risk_score NUMERIC, -- Score entre 0 et 1
    cssvd_risk_level VARCHAR(20), -- 'FAIBLE', 'MOYEN', 'ÉLEVÉ'
    cssvd_prediction VARCHAR(50), -- 'healthy', 'infected_early', 'infected_advanced'
    cssvd_recommendation TEXT -- Recommandation textuelle
);

-- Table des alertes
CREATE TABLE alerts (
    id SERIAL PRIMARY KEY,
    parcel_id INTEGER REFERENCES parcels(id),
    alert_type VARCHAR(50), -- 'disease_risk', 'water_stress', etc.
    severity VARCHAR(20), -- 'low', 'medium', 'high'
    message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_read BOOLEAN DEFAULT FALSE
);

-- Table des images satellites
CREATE TABLE satellite_images (
    id SERIAL PRIMARY KEY,
    parcel_id INTEGER REFERENCES parcels(id),
    image_date TIMESTAMP WITH TIME ZONE,
    source VARCHAR(50), -- 'sentinel', 'google_earth'
    cloud_coverage NUMERIC,
    image_path TEXT,
    image_metadata JSONB
);

-- Index spatiaux et autres
CREATE INDEX parcels_geometry_idx ON parcels USING GIST (geometry);
CREATE INDEX analyses_parcel_date_idx ON analyses (parcel_id, analysis_date);
CREATE INDEX alerts_parcel_date_idx ON alerts (parcel_id, created_at);

-- Fonction pour mettre à jour le timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers pour mettre à jour updated_at
CREATE TRIGGER update_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_parcels_updated_at
    BEFORE UPDATE ON parcels
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
