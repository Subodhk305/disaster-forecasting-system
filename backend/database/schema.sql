-- ===========================================
-- DISASTER GUARD AI - DATABASE SCHEMA VERSION 1.0.0
-- Migration and Schema Management
-- ===========================================

CREATE TABLE IF NOT EXISTS schema_migrations (
    id BIGSERIAL PRIMARY KEY,
    version VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    applied_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    applied_by VARCHAR(100),
    execution_time_ms INTEGER,
    success BOOLEAN DEFAULT true,
    error_message TEXT,
    checksum VARCHAR(64),
    script_content TEXT
);

INSERT INTO schema_migrations (version, name, applied_by, execution_time_ms) VALUES
    ('20240101_0001', 'Initial schema creation', 'system', 1500),
    ('20240101_0002', 'Add PostGIS extensions', 'system', 500),
    ('20240101_0003', 'Create auth schema and users', 'system', 800),
    ('20240101_0004', 'Create ingestion schema and tables', 'system', 1200),
    ('20240101_0005', 'Create forecasting schema and tables', 'system', 1100),
    ('20240101_0006', 'Create optimization schema and tables', 'system', 1300),
    ('20240101_0007', 'Create alerts schema and thresholds', 'system', 600),
    ('20240101_0008', 'Create monitoring and audit schemas', 'system', 900),
    ('20240101_0009', 'Create indexes and performance optimizations', 'system', 2000),
    ('20240101_0010', 'Insert default data and sample records', 'system', 700);

-- Rollback function (for emergency use)
CREATE OR REPLACE FUNCTION rollback_to_version(target_version VARCHAR)
RETURNS VOID AS $$
DECLARE
    migration RECORD;
BEGIN
    FOR migration IN 
        SELECT version FROM schema_migrations 
        WHERE applied_at > (
            SELECT applied_at FROM schema_migrations WHERE version = target_version
        )
        ORDER BY applied_at DESC
    LOOP
        RAISE NOTICE 'Rolling back migration: %', migration.version;
        -- Execute rollback logic here
        UPDATE schema_migrations SET success = false WHERE version = migration.version;
    END LOOP;
END;
$$ LANGUAGE plpgsql;