CREATE SCHEMA IF NOT EXISTS sports_test;

CREATE TABLE IF NOT EXISTS data_registry (
    id BIGSERIAL PRIMARY KEY,
    category VARCHAR(100) NOT NULL,
    table_name VARCHAR(150) NOT NULL,
    display_name VARCHAR(150) NOT NULL,
    description TEXT NOT NULL,
    schema_notes TEXT,
    database_name VARCHAR(100) NOT NULL DEFAULT 'nexus_ai',
    schema_name VARCHAR(100) NOT NULL DEFAULT 'public',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_data_registry_category_table
        UNIQUE (category, table_name, schema_name)
);

CREATE INDEX IF NOT EXISTS idx_data_registry_category
ON data_registry(category, is_active);

CREATE TABLE IF NOT EXISTS sports_test.teams (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    sport VARCHAR(50) NOT NULL,
    country VARCHAR(100),
    city VARCHAR(100),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_team_name_sport UNIQUE (name, sport)
);

CREATE INDEX IF NOT EXISTS idx_teams_sport
ON sports_test.teams(sport);

CREATE TABLE IF NOT EXISTS sports_test.players (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    team_id BIGINT NOT NULL REFERENCES sports_test.teams(id),
    position VARCHAR(100),
    runs INTEGER NOT NULL DEFAULT 0,
    wickets INTEGER NOT NULL DEFAULT 0,
    goals INTEGER NOT NULL DEFAULT 0,
    assists INTEGER NOT NULL DEFAULT 0,
    points INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_player_stats_nonnegative CHECK (
        runs >= 0 AND wickets >= 0 AND goals >= 0
        AND assists >= 0 AND points >= 0
    )
);

CREATE INDEX IF NOT EXISTS idx_players_team
ON sports_test.players(team_id);

CREATE TABLE IF NOT EXISTS sports_test.matches (
    id BIGSERIAL PRIMARY KEY,
    sport VARCHAR(50) NOT NULL,
    home_team_id BIGINT NOT NULL REFERENCES sports_test.teams(id),
    away_team_id BIGINT NOT NULL REFERENCES sports_test.teams(id),
    match_date TIMESTAMPTZ NOT NULL,
    venue VARCHAR(200),
    home_score INTEGER NOT NULL DEFAULT 0,
    away_score INTEGER NOT NULL DEFAULT 0,
    winner_team_id BIGINT REFERENCES sports_test.teams(id),
    status VARCHAR(30) NOT NULL DEFAULT 'scheduled',
    result_summary TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_different_teams CHECK (home_team_id <> away_team_id),
    CONSTRAINT chk_match_scores CHECK (home_score >= 0 AND away_score >= 0),
    CONSTRAINT chk_match_status CHECK (status IN ('scheduled', 'completed', 'cancelled'))
);

CREATE INDEX IF NOT EXISTS idx_matches_sport_date
ON sports_test.matches(sport, match_date);

CREATE INDEX IF NOT EXISTS idx_matches_home_team
ON sports_test.matches(home_team_id);

CREATE INDEX IF NOT EXISTS idx_matches_away_team
ON sports_test.matches(away_team_id);

INSERT INTO data_registry (
    category,
    table_name,
    display_name,
    description,
    schema_notes,
    database_name,
    schema_name,
    is_active
)
VALUES
    (
        'sports',
        'teams',
        'Sports Teams',
        'Contains fictional cricket, football and basketball teams.',
        'Primary key: id. Fields: name, sport, country, city.',
        'nexus_ai',
        'sports_test',
        TRUE
    ),
    (
        'sports',
        'players',
        'Sports Players',
        'Contains fictional players and their aggregated statistics.',
        'Primary key: id. Foreign key: team_id references sports_test.teams.id. Cricket statistics: runs, wickets. Football statistics: goals, assists. Basketball statistics: points.',
        'nexus_ai',
        'sports_test',
        TRUE
    ),
    (
        'sports',
        'matches',
        'Sports Matches',
        'Contains fictional match schedules, scores and results.',
        'Primary key: id. Foreign keys: home_team_id, away_team_id and winner_team_id reference sports_test.teams.id. Use status = completed when querying historical results.',
        'nexus_ai',
        'sports_test',
        TRUE
    )
ON CONFLICT (category, table_name, schema_name) DO NOTHING;
