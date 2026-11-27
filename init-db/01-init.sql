-- CoastFlow AI PostGIS Initialization Script
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS postgis_topology;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Schema for vessel AIS positions and telemetry
CREATE TABLE IF NOT EXISTS vessel_positions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    mmsi VARCHAR(20) NOT NULL,
    ship_name VARCHAR(100),
    ship_type INT,
    speed_knots NUMERIC(5, 2),
    course_degrees NUMERIC(5, 2),
    heading_degrees INT,
    location GEOMETRY(Point, 4326) NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Spatial index for high performance geographic queries
CREATE INDEX IF NOT EXISTS idx_vessel_positions_location ON vessel_positions USING GIST (location);
CREATE INDEX IF NOT EXISTS idx_vessel_positions_mmsi ON vessel_positions (mmsi);
CREATE INDEX IF NOT EXISTS idx_vessel_positions_timestamp ON vessel_positions (timestamp DESC);

