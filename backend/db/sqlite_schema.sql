PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS data_registry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    table_name TEXT NOT NULL,
    display_name TEXT NOT NULL,
    description TEXT NOT NULL,
    schema_notes TEXT,
    database_name TEXT NOT NULL DEFAULT 'nexus_ai',
    schema_name TEXT NOT NULL DEFAULT 'main',
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(category, table_name, schema_name)
);

CREATE INDEX IF NOT EXISTS idx_data_registry_category
ON data_registry(category, is_active);

CREATE TABLE IF NOT EXISTS teams (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    sport TEXT NOT NULL,
    country TEXT,
    city TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(name, sport)
);

CREATE INDEX IF NOT EXISTS idx_teams_sport
ON teams(sport);

CREATE TABLE IF NOT EXISTS players (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    team_id INTEGER NOT NULL,
    position TEXT,
    runs INTEGER NOT NULL DEFAULT 0,
    wickets INTEGER NOT NULL DEFAULT 0,
    goals INTEGER NOT NULL DEFAULT 0,
    assists INTEGER NOT NULL DEFAULT 0,
    points INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE,
    CHECK (runs >= 0 AND wickets >= 0 AND goals >= 0 AND assists >= 0 AND points >= 0)
);

CREATE INDEX IF NOT EXISTS idx_players_team
ON players(team_id);

CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sport TEXT NOT NULL,
    home_team_id INTEGER NOT NULL,
    away_team_id INTEGER NOT NULL,
    match_date TEXT NOT NULL,
    venue TEXT,
    home_score INTEGER NOT NULL DEFAULT 0,
    away_score INTEGER NOT NULL DEFAULT 0,
    winner_team_id INTEGER,
    status TEXT NOT NULL DEFAULT 'scheduled',
    result_summary TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (home_team_id) REFERENCES teams(id) ON DELETE RESTRICT,
    FOREIGN KEY (away_team_id) REFERENCES teams(id) ON DELETE RESTRICT,
    FOREIGN KEY (winner_team_id) REFERENCES teams(id) ON DELETE SET NULL,
    CHECK (home_team_id <> away_team_id),
    CHECK (home_score >= 0 AND away_score >= 0),
    CHECK (status IN ('scheduled', 'completed', 'cancelled'))
);

CREATE INDEX IF NOT EXISTS idx_matches_sport_date
ON matches(sport, match_date);

CREATE INDEX IF NOT EXISTS idx_matches_home_team
ON matches(home_team_id);

CREATE INDEX IF NOT EXISTS idx_matches_away_team
ON matches(away_team_id);
