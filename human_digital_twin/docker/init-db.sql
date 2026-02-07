-- ==========================================================================
-- Human Digital Twin Platform - Database Initialization
-- ==========================================================================
-- Creates schemas and enables extensions for TimescaleDB
-- ==========================================================================

-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;

-- Create schemas for data separation
CREATE SCHEMA IF NOT EXISTS twin_state;          -- Time-series data
CREATE SCHEMA IF NOT EXISTS clinical_knowledge;  -- Drug, disease data
CREATE SCHEMA IF NOT EXISTS simulation;          -- Simulation outputs
CREATE SCHEMA IF NOT EXISTS tenant;              -- Multi-tenant data

-- Grant permissions
GRANT ALL ON SCHEMA twin_state TO twin_admin;
GRANT ALL ON SCHEMA clinical_knowledge TO twin_admin;
GRANT ALL ON SCHEMA simulation TO twin_admin;
GRANT ALL ON SCHEMA tenant TO twin_admin;

-- ==========================================================================
-- Twin State Schema (Time-Series with TimescaleDB)
-- ==========================================================================

-- Vital signs time-series
CREATE TABLE IF NOT EXISTS twin_state.vital_readings (
    id UUID DEFAULT uuid_generate_v4(),
    twin_id UUID NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,
    vital_type VARCHAR(50) NOT NULL,  -- bp_systolic, heart_rate, etc.
    value DOUBLE PRECISION NOT NULL,
    unit VARCHAR(20),
    source VARCHAR(50),  -- wearable, manual, simulation
    metadata JSONB,
    PRIMARY KEY (id, timestamp)
);

-- Convert to hypertable
SELECT create_hypertable(
    'twin_state.vital_readings',
    'timestamp',
    chunk_time_interval => INTERVAL '7 days',
    if_not_exists => TRUE
);

-- Organ state time-series
CREATE TABLE IF NOT EXISTS twin_state.organ_states (
    id UUID DEFAULT uuid_generate_v4(),
    twin_id UUID NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,
    organ VARCHAR(50) NOT NULL,
    stress DOUBLE PRECISION,
    damage DOUBLE PRECISION,
    functional_capacity DOUBLE PRECISION,
    metadata JSONB,
    PRIMARY KEY (id, timestamp)
);

SELECT create_hypertable(
    'twin_state.organ_states',
    'timestamp',
    chunk_time_interval => INTERVAL '7 days',
    if_not_exists => TRUE
);

-- Drug concentration time-series
CREATE TABLE IF NOT EXISTS twin_state.drug_concentrations (
    id UUID DEFAULT uuid_generate_v4(),
    twin_id UUID NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,
    drug_name VARCHAR(255) NOT NULL,
    concentration DOUBLE PRECISION,
    unit VARCHAR(20),
    PRIMARY KEY (id, timestamp)
);

SELECT create_hypertable(
    'twin_state.drug_concentrations',
    'timestamp',
    chunk_time_interval => INTERVAL '7 days',
    if_not_exists => TRUE
);

-- ==========================================================================
-- Simulation Schema
-- ==========================================================================

CREATE TABLE IF NOT EXISTS simulation.simulation_runs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    twin_id UUID,
    cohort_id UUID,
    simulation_type VARCHAR(50) NOT NULL,  -- single, cohort, virtual_trial
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    input_hash VARCHAR(64),
    config JSONB,
    result_summary JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    execution_time_seconds DOUBLE PRECISION
);

CREATE TABLE IF NOT EXISTS simulation.cohort_simulations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    organization_id UUID,
    project_id UUID,
    total_twins INTEGER,
    successful_twins INTEGER,
    failed_twins INTEGER,
    aggregate_stats JSONB,
    config JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

-- ==========================================================================
-- Indexes
-- ==========================================================================

-- Twin state indexes
CREATE INDEX IF NOT EXISTS idx_vital_readings_twin_time 
    ON twin_state.vital_readings (twin_id, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_organ_states_twin_time 
    ON twin_state.organ_states (twin_id, timestamp DESC);

-- Simulation indexes
CREATE INDEX IF NOT EXISTS idx_simulation_runs_twin 
    ON simulation.simulation_runs (twin_id);
CREATE INDEX IF NOT EXISTS idx_simulation_runs_cohort 
    ON simulation.simulation_runs (cohort_id);

-- ==========================================================================
-- Compression Policies (for older data)
-- ==========================================================================

-- Compress data older than 30 days
SELECT add_compression_policy(
    'twin_state.vital_readings',
    INTERVAL '30 days',
    if_not_exists => TRUE
);

SELECT add_compression_policy(
    'twin_state.organ_states',
    INTERVAL '30 days',
    if_not_exists => TRUE
);

-- ==========================================================================
-- Retention Policies (optional - enable for auto-deletion)
-- ==========================================================================

-- Uncomment to enable data retention (delete data older than 1 year)
-- SELECT add_retention_policy(
--     'twin_state.vital_readings',
--     INTERVAL '1 year',
--     if_not_exists => TRUE
-- );

COMMENT ON SCHEMA twin_state IS 'Time-series data for digital twins (hypertables)';
COMMENT ON SCHEMA clinical_knowledge IS 'Drug, disease, and clinical knowledge data';
COMMENT ON SCHEMA simulation IS 'Simulation runs and cohort analysis';
COMMENT ON SCHEMA tenant IS 'Multi-tenant organization, project, and user data';
