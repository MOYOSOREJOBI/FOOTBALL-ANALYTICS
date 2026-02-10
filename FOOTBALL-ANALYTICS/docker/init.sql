-- FPL Analytics Database Initialization
-- This file is run on first database creation

-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Snapshot + Raw tables
CREATE TABLE IF NOT EXISTS snapshots (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_meta_json JSONB,
    schema_hash VARCHAR(64),
    status VARCHAR(20) DEFAULT 'pending'
);

CREATE TABLE IF NOT EXISTS raw_payloads (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    snapshot_id UUID NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_raw_payloads_snapshot ON raw_payloads(snapshot_id);

-- Core entities
CREATE TABLE IF NOT EXISTS teams (
    id SERIAL PRIMARY KEY,
    snapshot_id UUID NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    team_id INTEGER NOT NULL,
    name VARCHAR(100) NOT NULL,
    short_name VARCHAR(10),
    strength_overall_home INTEGER,
    strength_overall_away INTEGER,
    strength_attack_home INTEGER,
    strength_attack_away INTEGER,
    strength_defence_home INTEGER,
    strength_defence_away INTEGER,
    raw_json JSONB
);

CREATE INDEX idx_teams_snapshot ON teams(snapshot_id);
CREATE INDEX idx_teams_team_id ON teams(snapshot_id, team_id);

CREATE TABLE IF NOT EXISTS players (
    id SERIAL PRIMARY KEY,
    snapshot_id UUID NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    player_id INTEGER NOT NULL,
    team_id INTEGER NOT NULL,
    position VARCHAR(5) NOT NULL,
    first_name VARCHAR(100),
    second_name VARCHAR(100),
    web_name VARCHAR(100),
    price NUMERIC(5,1) NOT NULL,
    ownership NUMERIC(5,1),
    form NUMERIC(5,2),
    total_points INTEGER DEFAULT 0,
    minutes INTEGER DEFAULT 0,
    goals_scored INTEGER DEFAULT 0,
    assists INTEGER DEFAULT 0,
    clean_sheets INTEGER DEFAULT 0,
    status VARCHAR(5),
    chance_of_playing_next_round INTEGER,
    raw_json JSONB
);

CREATE INDEX idx_players_snapshot ON players(snapshot_id);
CREATE INDEX idx_players_player_id ON players(snapshot_id, player_id);
CREATE INDEX idx_players_position ON players(snapshot_id, position);
CREATE INDEX idx_players_team ON players(snapshot_id, team_id);
CREATE INDEX idx_players_price ON players(snapshot_id, price);

CREATE TABLE IF NOT EXISTS fixtures (
    id SERIAL PRIMARY KEY,
    snapshot_id UUID NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    fixture_id INTEGER NOT NULL,
    gameweek INTEGER,
    kickoff_time TIMESTAMPTZ,
    team_h INTEGER NOT NULL,
    team_a INTEGER NOT NULL,
    team_h_score INTEGER,
    team_a_score INTEGER,
    finished BOOLEAN DEFAULT FALSE,
    difficulty_h INTEGER,
    difficulty_a INTEGER,
    raw_json JSONB
);

CREATE INDEX idx_fixtures_snapshot ON fixtures(snapshot_id);
CREATE INDEX idx_fixtures_gw ON fixtures(snapshot_id, gameweek);

CREATE TABLE IF NOT EXISTS player_gameweek_history (
    id SERIAL PRIMARY KEY,
    snapshot_id UUID NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    player_id INTEGER NOT NULL,
    gw INTEGER NOT NULL,
    minutes INTEGER DEFAULT 0,
    points INTEGER DEFAULT 0,
    goals_scored INTEGER DEFAULT 0,
    assists INTEGER DEFAULT 0,
    clean_sheets INTEGER DEFAULT 0,
    goals_conceded INTEGER DEFAULT 0,
    bonus INTEGER DEFAULT 0,
    influence NUMERIC(6,1) DEFAULT 0,
    creativity NUMERIC(6,1) DEFAULT 0,
    threat NUMERIC(6,1) DEFAULT 0,
    ict_index NUMERIC(6,1) DEFAULT 0,
    value NUMERIC(5,1),
    selected INTEGER DEFAULT 0,
    stats_json JSONB
);

CREATE INDEX idx_player_gw_history_snapshot ON player_gameweek_history(snapshot_id);
CREATE INDEX idx_player_gw_history_player_gw ON player_gameweek_history(player_id, gw);
CREATE INDEX idx_player_gw_history_snapshot_player ON player_gameweek_history(snapshot_id, player_id);

-- ML registry
CREATE TABLE IF NOT EXISTS training_runs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    snapshot_id UUID REFERENCES snapshots(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    status VARCHAR(20) DEFAULT 'pending',
    model_type VARCHAR(50),
    params_json JSONB,
    metrics_json JSONB,
    artifact_path TEXT,
    logs_text TEXT,
    finished_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS model_versions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    training_run_id UUID NOT NULL REFERENCES training_runs(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    schema_hash VARCHAR(64),
    metrics_json JSONB,
    artifact_path TEXT,
    is_production BOOLEAN DEFAULT FALSE
);

CREATE INDEX idx_model_versions_production ON model_versions(is_production) WHERE is_production = TRUE;

-- Ops + monitoring
CREATE TABLE IF NOT EXISTS inference_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    ts TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    model_version_id UUID REFERENCES model_versions(id),
    latency_ms NUMERIC(8,2),
    success BOOLEAN DEFAULT TRUE,
    error_text TEXT,
    player_count INTEGER
);

CREATE TABLE IF NOT EXISTS api_request_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    ts TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    method VARCHAR(10),
    path VARCHAR(255),
    status_code INTEGER,
    latency_ms NUMERIC(8,2)
);

-- Job queue
CREATE TABLE IF NOT EXISTS jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    type VARCHAR(50) NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',
    payload_json JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    started_at TIMESTAMPTZ,
    finished_at TIMESTAMPTZ,
    error_text TEXT
);

CREATE INDEX idx_jobs_status ON jobs(status);
CREATE INDEX idx_jobs_type_status ON jobs(type, status);
