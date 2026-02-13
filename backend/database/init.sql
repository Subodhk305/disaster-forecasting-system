-- ===========================================
-- DISASTER GUARD AI - DATABASE INITIALIZATION
-- PostgreSQL 15 with PostGIS
-- ===========================================

-- Enable PostGIS extension
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS postgis_topology;
CREATE EXTENSION IF NOT EXISTS fuzzystrmatch;
CREATE EXTENSION IF NOT EXISTS postgis_tiger_geocoder;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create schemas
CREATE SCHEMA IF NOT EXISTS ingestion;
CREATE SCHEMA IF NOT EXISTS forecasting;
CREATE SCHEMA IF NOT EXISTS optimization;
CREATE SCHEMA IF NOT EXISTS auth;
CREATE SCHEMA IF NOT EXISTS monitoring;
CREATE SCHEMA IF NOT EXISTS audit;

-- ===========================================
-- AUTH SCHEMA - User Management
-- ===========================================

CREATE TABLE auth.users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    role VARCHAR(20) NOT NULL CHECK (role IN ('admin', 'operator', 'viewer')),
    permissions JSONB DEFAULT '[]',
    is_active BOOLEAN DEFAULT true,
    last_login TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID REFERENCES auth.users(id),
    metadata JSONB DEFAULT '{}'
);

CREATE TABLE auth.sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    token VARCHAR(500) NOT NULL,
    refresh_token VARCHAR(500),
    ip_address INET,
    user_agent TEXT,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    revoked_at TIMESTAMP WITH TIME ZONE,
    metadata JSONB DEFAULT '{}'
);

CREATE TABLE auth.audit_log (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID REFERENCES auth.users(id),
    action VARCHAR(50) NOT NULL,
    resource_type VARCHAR(50),
    resource_id VARCHAR(100),
    details JSONB,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ===========================================
-- INGESTION SCHEMA - Raw Data Storage
-- ===========================================

CREATE TABLE ingestion.usgs_earthquakes (
    id VARCHAR(50) PRIMARY KEY,
    event_id VARCHAR(50),
    time BIGINT,
    timestamp TIMESTAMP WITH TIME ZONE,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    depth DOUBLE PRECISION,
    magnitude DOUBLE PRECISION,
    magnitude_type VARCHAR(10),
    place TEXT,
    type VARCHAR(50),
    status VARCHAR(20),
    tsunami INTEGER,
    significance INTEGER,
    gap DOUBLE PRECISION,
    rms DOUBLE PRECISION,
    nst INTEGER,
    location GEOMETRY(POINT, 4326),
    raw_data JSONB,
    ingested_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE ingestion.noaa_weather (
    id BIGSERIAL PRIMARY KEY,
    station_id VARCHAR(20),
    date DATE,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    precipitation DOUBLE PRECISION,
    snow_depth DOUBLE PRECISION,
    snowfall DOUBLE PRECISION,
    max_temp DOUBLE PRECISION,
    min_temp DOUBLE PRECISION,
    avg_wind DOUBLE PRECISION,
    location GEOMETRY(POINT, 4326),
    raw_data JSONB,
    ingested_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE ingestion.nasa_modis (
    id BIGSERIAL PRIMARY KEY,
    granule_id VARCHAR(100),
    product VARCHAR(20),
    time_start TIMESTAMP WITH TIME ZONE,
    time_end TIMESTAMP WITH TIME ZONE,
    bbox GEOMETRY(POLYGON, 4326),
    center_location GEOMETRY(POINT, 4326),
    size_mb DOUBLE PRECISION,
    format VARCHAR(20),
    cloud_coverage DOUBLE PRECISION,
    fire_risk_score DOUBLE PRECISION,
    flood_risk_score DOUBLE PRECISION,
    drought_risk_score DOUBLE PRECISION,
    raw_data JSONB,
    ingested_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE ingestion.emdat_disasters (
    id VARCHAR(50) PRIMARY KEY,
    disaster_id VARCHAR(50),
    disaster_type VARCHAR(50),
    disaster_subtype VARCHAR(100),
    country VARCHAR(100),
    iso VARCHAR(3),
    region VARCHAR(50),
    start_date DATE,
    end_date DATE,
    duration_days INTEGER,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    location GEOMETRY(POINT, 4326),
    total_deaths INTEGER,
    total_affected INTEGER,
    total_damage_usd NUMERIC(15,2),
    magnitude DOUBLE PRECISION,
    severity_score DOUBLE PRECISION,
    raw_data JSONB,
    ingested_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ===========================================
-- FORECASTING SCHEMA - Model Predictions
-- ===========================================

CREATE TABLE forecasting.models (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    version VARCHAR(20) NOT NULL,
    name VARCHAR(100) NOT NULL,
    type VARCHAR(50) NOT NULL,
    architecture JSONB,
    hyperparameters JSONB,
    performance_metrics JSONB,
    training_duration INTERVAL,
    training_samples INTEGER,
    validation_samples INTEGER,
    model_path VARCHAR(500),
    is_active BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID REFERENCES auth.users(id),
    metadata JSONB DEFAULT '{}'
);

CREATE TABLE forecasting.predictions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    prediction_id VARCHAR(50) UNIQUE,
    model_version VARCHAR(20),
    event_type VARCHAR(50),
    probability DOUBLE PRECISION,
    severity_score DOUBLE PRECISION,
    confidence DOUBLE PRECISION,
    uncertainty DOUBLE PRECISION,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    location GEOMETRY(POINT, 4326),
    predicted_location GEOMETRY(POINT, 4326),
    feature_importance JSONB,
    shap_values JSONB,
    raw_prediction JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE,
    metadata JSONB DEFAULT '{}'
);

CREATE TABLE forecasting.hotspots (
    id BIGSERIAL PRIMARY KEY,
    hazard_type VARCHAR(50),
    center_latitude DOUBLE PRECISION,
    center_longitude DOUBLE PRECISION,
    center_location GEOMETRY(POINT, 4326),
    radius_km DOUBLE PRECISION,
    intensity DOUBLE PRECISION,
    confidence DOUBLE PRECISION,
    affected_population INTEGER,
    risk_level VARCHAR(20),
    geometry GEOMETRY(POLYGON, 4326),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_predictions_location ON forecasting.predictions USING GIST (location);
CREATE INDEX idx_predictions_created ON forecasting.predictions (created_at);
CREATE INDEX idx_predictions_event_type ON forecasting.predictions (event_type);
CREATE INDEX idx_hotspots_location ON forecasting.hotspots USING GIST (center_location);

-- ===========================================
-- OPTIMIZATION SCHEMA - Resource Allocation
-- ===========================================

CREATE TABLE optimization.depots (
    id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    location GEOMETRY(POINT, 4326) NOT NULL,
    supplies JSONB NOT NULL,
    max_capacity DOUBLE PRECISION,
    operating_hours JSONB,
    contact_info JSONB,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID REFERENCES auth.users(id),
    metadata JSONB DEFAULT '{}'
);

CREATE TABLE optimization.optimization_runs (
    id VARCHAR(50) PRIMARY KEY,
    run_id UUID DEFAULT uuid_generate_v4(),
    name VARCHAR(100),
    status VARCHAR(20) DEFAULT 'pending',
    objective_type VARCHAR(20),
    objective_value DOUBLE PRECISION,
    total_cost DOUBLE PRECISION,
    total_time DOUBLE PRECISION,
    demand_satisfaction_rate DOUBLE PRECISION,
    equity_score DOUBLE PRECISION,
    solve_time DOUBLE PRECISION,
    num_depots INTEGER,
    num_locations INTEGER,
    total_supply DOUBLE PRECISION,
    total_demand DOUBLE PRECISION,
    parameters JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,
    created_by UUID REFERENCES auth.users(id),
    metadata JSONB DEFAULT '{}'
);

CREATE TABLE optimization.allocations (
    id BIGSERIAL PRIMARY KEY,
    optimization_id VARCHAR(50) REFERENCES optimization.optimization_runs(id) ON DELETE CASCADE,
    depot_id VARCHAR(20) REFERENCES optimization.depots(id),
    location_id VARCHAR(50),
    allocation_amount DOUBLE PRECISION,
    distance_km DOUBLE PRECISION,
    travel_time_min DOUBLE PRECISION,
    cost DOUBLE PRECISION,
    resource_type VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE optimization.scenarios (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL,
    description TEXT,
    parameters JSONB NOT NULL,
    modifications JSONB,
    baseline_run_id VARCHAR(50),
    result_run_id VARCHAR(50),
    is_saved BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID REFERENCES auth.users(id),
    metadata JSONB DEFAULT '{}'
);

CREATE INDEX idx_depots_location ON optimization.depots USING GIST (location);
CREATE INDEX idx_optimization_status ON optimization.optimization_runs (status);
CREATE INDEX idx_optimization_created ON optimization.optimization_runs (created_at);

-- ===========================================
-- ALERTS SCHEMA - Real-time Notifications
-- ===========================================

CREATE TABLE alerts.notifications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    alert_id VARCHAR(50) UNIQUE,
    type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    title VARCHAR(200),
    message TEXT,
    probability DOUBLE PRECISION,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    location GEOMETRY(POINT, 4326),
    affected_population INTEGER,
    recommended_action TEXT,
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE,
    acknowledged_at TIMESTAMP WITH TIME ZONE,
    acknowledged_by UUID REFERENCES auth.users(id)
);

CREATE TABLE alerts.thresholds (
    id BIGSERIAL PRIMARY KEY,
    severity_level VARCHAR(20) UNIQUE NOT NULL,
    threshold_value DOUBLE PRECISION NOT NULL,
    color VARCHAR(20),
    icon VARCHAR(50),
    description TEXT,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_by UUID REFERENCES auth.users(id)
);

INSERT INTO alerts.thresholds (severity_level, threshold_value, color, icon, description) VALUES
    ('CRITICAL', 0.9, '#ff0000', 'Error', 'Immediate threat to life/property'),
    ('HIGH', 0.7, '#ff4d4d', 'Warning', 'Significant threat likely'),
    ('MEDIUM', 0.5, '#ffb86b', 'Info', 'Potential threat developing'),
    ('LOW', 0.3, '#00ff9d', 'CheckCircle', 'Minor threat, monitor situation');

CREATE INDEX idx_alerts_location ON alerts.notifications USING GIST (location);
CREATE INDEX idx_alerts_severity ON alerts.notifications (severity);
CREATE INDEX idx_alerts_created ON alerts.notifications (created_at);

-- ===========================================
-- MONITORING SCHEMA - System Metrics
-- ===========================================

CREATE TABLE monitoring.system_metrics (
    id BIGSERIAL PRIMARY KEY,
    service_name VARCHAR(50),
    metric_name VARCHAR(100),
    metric_value DOUBLE PRECISION,
    tags JSONB,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE monitoring.model_performance (
    id BIGSERIAL PRIMARY KEY,
    model_version VARCHAR(20),
    metric_name VARCHAR(50),
    metric_value DOUBLE PRECISION,
    validation_set VARCHAR(50),
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE monitoring.api_requests (
    id BIGSERIAL PRIMARY KEY,
    endpoint VARCHAR(200),
    method VARCHAR(10),
    status_code INTEGER,
    response_time_ms DOUBLE PRECISION,
    user_id UUID REFERENCES auth.users(id),
    ip_address INET,
    user_agent TEXT,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ===========================================
-- AUDIT SCHEMA - Compliance Tracking
-- ===========================================

CREATE TABLE audit.data_access (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID REFERENCES auth.users(id),
    access_type VARCHAR(20),
    resource_type VARCHAR(50),
    resource_id VARCHAR(100),
    query_params JSONB,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE audit.model_operations (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID REFERENCES auth.users(id),
    operation VARCHAR(50),
    model_version VARCHAR(20),
    parameters JSONB,
    status VARCHAR(20),
    error_message TEXT,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ===========================================
-- CREATE INDEXES FOR PERFORMANCE
-- ===========================================

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_username ON auth.users(username);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_email ON auth.users(email);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_role ON auth.users(role);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_sessions_token ON auth.sessions(token);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_audit_user ON auth.audit_log(user_id);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_audit_action ON auth.audit_log(action);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_audit_created ON auth.audit_log(created_at);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_usgs_time ON ingestion.usgs_earthquakes(timestamp);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_usgs_magnitude ON ingestion.usgs_earthquakes(magnitude);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_noaa_date ON ingestion.noaa_weather(date);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_emdat_type ON ingestion.emdat_disasters(disaster_type);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_emdat_date ON ingestion.emdat_disasters(start_date);

-- ===========================================
-- CREATE TRIGGERS AND FUNCTIONS
-- ===========================================

-- Update timestamp function
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create triggers
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON auth.users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_depots_updated_at BEFORE UPDATE ON optimization.depots
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Create function to calculate distance
CREATE OR REPLACE FUNCTION calculate_distance(
    lat1 DOUBLE PRECISION,
    lon1 DOUBLE PRECISION,
    lat2 DOUBLE PRECISION,
    lon2 DOUBLE PRECISION
) RETURNS DOUBLE PRECISION AS $$
DECLARE
    R DOUBLE PRECISION = 6371; -- Earth's radius in km
    dlat DOUBLE PRECISION;
    dlon DOUBLE PRECISION;
    a DOUBLE PRECISION;
    c DOUBLE PRECISION;
BEGIN
    dlat = radians(lat2 - lat1);
    dlon = radians(lon2 - lon1);
    a = sin(dlat/2)^2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)^2;
    c = 2 * asin(sqrt(a));
    RETURN R * c;
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- ===========================================
-- CREATE VIEWS FOR COMMON QUERIES
-- ===========================================

-- Active hotspots view
CREATE VIEW forecasting.active_hotspots AS
SELECT * FROM forecasting.hotspots
WHERE expires_at > NOW()
ORDER BY intensity DESC;

-- Recent predictions view
CREATE VIEW forecasting.recent_predictions AS
SELECT * FROM forecasting.predictions
WHERE created_at > NOW() - INTERVAL '24 hours'
ORDER BY created_at DESC;

-- Depot utilization view
CREATE VIEW optimization.depot_utilization AS
SELECT 
    d.id,
    d.name,
    d.latitude,
    d.longitude,
    d.supplies,
    d.max_capacity,
    COALESCE(SUM(a.allocation_amount), 0) as allocated,
    CASE 
        WHEN d.max_capacity > 0 THEN 
            COALESCE(SUM(a.allocation_amount) / d.max_capacity * 100, 0)
        ELSE 0
    END as utilization_percentage
FROM optimization.depots d
LEFT JOIN optimization.allocations a ON d.id = a.depot_id
GROUP BY d.id, d.name, d.latitude, d.longitude, d.supplies, d.max_capacity;

-- ===========================================
-- INSERT DEFAULT DATA
-- ===========================================

-- Insert default admin user (password: admin123)
INSERT INTO auth.users (id, username, email, password_hash, full_name, role, permissions, is_active)
VALUES (
    uuid_generate_v4(),
    'admin',
    'admin@disasterguard.ai',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj2NQeKpQKtO',
    'System Administrator',
    'admin',
    '["manage_users", "retrain_models", "configure_system", "view_audit_logs", "manage_depots", "manage_supplies", "configure_thresholds", "view_shap_explanations", "trigger_alerts", "run_optimization", "view_dashboard"]',
    true
);

-- Insert default operator (password: operator123)
INSERT INTO auth.users (id, username, email, password_hash, full_name, role, permissions, is_active)
VALUES (
    uuid_generate_v4(),
    'operator',
    'operator@disasterguard.ai',
    '$2b$12$K9Z1Z1Z1Z1Z1Z1Z1Z1Z1Zu1Z1Z1Z1Z1Z1Z1Z1Z1Z1Z1Z1Z1Z1Z1',
    'Emergency Operator',
    'operator',
    '["view_forecasts", "run_optimization", "trigger_alerts", "view_dashboard", "run_simulations", "view_allocations", "view_shap_explanations"]',
    true
);

-- Insert default viewer (password: viewer123)
INSERT INTO auth.users (id, username, email, password_hash, full_name, role, permissions, is_active)
VALUES (
    uuid_generate_v4(),
    'viewer',
    'viewer@disasterguard.ai',
    '$2b$12$L1Z1Z1Z1Z1Z1Z1Z1Z1Z1Zu1Z1Z1Z1Z1Z1Z1Z1Z1Z1Z1Z1Z1Z1Z1',
    'Disaster Analyst',
    'viewer',
    '["view_dashboard", "read_only", "view_forecasts", "view_allocations"]',
    true
);

-- Insert sample depots
INSERT INTO optimization.depots (id, name, latitude, longitude, location, supplies, max_capacity, is_active) VALUES
    ('D001', 'North Regional Depot', 40.7128, -74.0060, ST_SetSRID(ST_MakePoint(-74.0060, 40.7128), 4326), 
     '{"medical_teams": 50, "shelters": 25, "food_packs": 1500, "water_liters": 5000, "blankets": 1000}', 10000, true),
    ('D002', 'East Coast Hub', 42.3601, -71.0589, ST_SetSRID(ST_MakePoint(-71.0589, 42.3601), 4326),
     '{"medical_teams": 35, "shelters": 20, "food_packs": 1200, "water_liters": 4000, "blankets": 800}', 8000, true),
    ('D003', 'West Coast Center', 34.0522, -118.2437, ST_SetSRID(ST_MakePoint(-118.2437, 34.0522), 4326),
     '{"medical_teams": 45, "shelters": 30, "food_packs": 2000, "water_liters": 6000, "blankets": 1200}', 12000, true),
    ('D004', 'Central Command', 41.8781, -87.6298, ST_SetSRID(ST_MakePoint(-87.6298, 41.8781), 4326),
     '{"medical_teams": 40, "shelters": 25, "food_packs": 1800, "water_liters": 5500, "blankets": 900}', 9000, true);

-- Insert initial model record
INSERT INTO forecasting.models (version, name, type, architecture, hyperparameters, performance_metrics, is_active) VALUES
    ('1.0.0', 'Hybrid CNN-LSTM-XGBoost', 'multi-hazard',
     '{"cnn": "ResNet-50", "lstm": {"hidden_dim": 128, "layers": 2}, "xgboost": {"n_estimators": 200}}',
     '{"learning_rate": 0.001, "batch_size": 32, "epochs": 50}',
     '{"f1_score": 0.873, "precision": 0.885, "recall": 0.862, "roc_auc": 0.928}',
     true);

-- ===========================================
-- GRANT PERMISSIONS
-- ===========================================

GRANT ALL PRIVILEGES ON DATABASE disaster_db TO disaster_admin;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA auth TO disaster_admin;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA ingestion TO disaster_admin;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA forecasting TO disaster_admin;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA optimization TO disaster_admin;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA alerts TO disaster_admin;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA monitoring TO disaster_admin;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA audit TO disaster_admin;

-- Create application user with limited permissions
CREATE USER disaster_app WITH PASSWORD 'app_password123';
GRANT CONNECT ON DATABASE disaster_db TO disaster_app;
GRANT USAGE ON SCHEMA forecasting TO disaster_app;
GRANT USAGE ON SCHEMA optimization TO disaster_app;
GRANT USAGE ON SCHEMA alerts TO disaster_app;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA forecasting TO disaster_app;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA optimization TO disaster_app;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA alerts TO disaster_app;

-- ===========================================
-- VACUUM AND ANALYZE
-- ===========================================

VACUUM ANALYZE;