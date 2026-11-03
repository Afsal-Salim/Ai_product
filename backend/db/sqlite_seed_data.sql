INSERT OR IGNORE INTO data_registry (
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
        'main',
        1
    ),
    (
        'sports',
        'players',
        'Sports Players',
        'Contains fictional players and their aggregated statistics.',
        'Primary key: id. Foreign key: team_id references teams.id. Cricket statistics: runs, wickets. Football statistics: goals, assists. Basketball statistics: points.',
        'nexus_ai',
        'main',
        1
    ),
    (
        'sports',
        'matches',
        'Sports Matches',
        'Contains fictional match schedules, scores and results.',
        'Primary key: id. Foreign keys: home_team_id, away_team_id and winner_team_id reference teams.id. Use status = completed when querying historical results.',
        'nexus_ai',
        'main',
        1
    );

INSERT OR IGNORE INTO teams (name, sport, country, city) VALUES
    ('Thunder Strikers', 'cricket', 'India', 'Mumbai'),
    ('Royal Blazers', 'cricket', 'England', 'London'),
    ('Desert Hawks', 'cricket', 'UAE', 'Dubai'),
    ('Coastal Warriors', 'cricket', 'Australia', 'Perth'),
    ('Mountain Royals', 'cricket', 'New Zealand', 'Auckland'),
    ('Royal Cyclones', 'cricket', 'South Africa', 'Cape Town'),
    ('Emerald Warriors', 'cricket', 'Sri Lanka', 'Colombo'),

    ('Metro Falcons', 'football', 'Spain', 'Madrid'),
    ('Coastal Tigers', 'football', 'Brazil', 'Rio'),
    ('Valley Wolves', 'football', 'Germany', 'Berlin'),
    ('Iron United', 'football', 'Italy', 'Milan'),
    ('Golden Eagles', 'football', 'France', 'Paris'),
    ('Silver Rangers', 'football', 'Scotland', 'Glasgow'),
    ('Blue Phoenix', 'football', 'Portugal', 'Lisbon'),
    ('Royal Titans', 'football', 'Belgium', 'Brussels'),
    ('Storm Breakers', 'football', 'Netherlands', 'Amsterdam'),
    ('Crimson Lions', 'football', 'Argentina', 'Buenos Aires'),

    ('City Comets', 'basketball', 'USA', 'Chicago'),
    ('Mountain Giants', 'basketball', 'Canada', 'Toronto'),
    ('Neon Panthers', 'basketball', 'USA', 'Miami'),
    ('Skyline Dragons', 'basketball', 'Japan', 'Tokyo'),
    ('Ocean Kings', 'basketball', 'Australia', 'Sydney'),
    ('Fire Falcons', 'basketball', 'USA', 'Denver'),
    ('Polar Bears', 'basketball', 'Sweden', 'Stockholm'),
    ('Shadow Knights', 'basketball', 'Germany', 'Munich');

INSERT OR IGNORE INTO players (name, team_id, position, runs, wickets, goals, assists, points)
SELECT 'Aarav Singh', t.id, 'Batsman', 1420, 10, 0, 0, 0 FROM teams t WHERE t.name = 'Thunder Strikers' AND t.sport = 'cricket';
INSERT OR IGNORE INTO players (name, team_id, position, runs, wickets, goals, assists, points)
SELECT 'Rohan Mehta', t.id, 'All-rounder', 980, 22, 0, 0, 0 FROM teams t WHERE t.name = 'Thunder Strikers' AND t.sport = 'cricket';
INSERT OR IGNORE INTO players (name, team_id, position, runs, wickets, goals, assists, points)
SELECT 'Daniel Cross', t.id, 'Batsman', 1180, 8, 0, 0, 0 FROM teams t WHERE t.name = 'Royal Blazers' AND t.sport = 'cricket';
INSERT OR IGNORE INTO players (name, team_id, position, runs, wickets, goals, assists, points)
SELECT 'Oliver James', t.id, 'Bowler', 420, 34, 0, 0, 0 FROM teams t WHERE t.name = 'Royal Blazers' AND t.sport = 'cricket';
INSERT OR IGNORE INTO players (name, team_id, position, runs, wickets, goals, assists, points)
SELECT 'Kai Bennett', t.id, 'Batsman', 1335, 11, 0, 0, 0 FROM teams t WHERE t.name = 'Mountain Royals' AND t.sport = 'cricket';
INSERT OR IGNORE INTO players (name, team_id, position, runs, wickets, goals, assists, points)
SELECT 'Lucas Reed', t.id, 'Batsman', 1280, 14, 0, 0, 0 FROM teams t WHERE t.name = 'Coastal Warriors' AND t.sport = 'cricket';
INSERT OR IGNORE INTO players (name, team_id, position, runs, wickets, goals, assists, points)
SELECT 'Mateo Alvarez', t.id, 'Forward', 0, 0, 18, 7, 0 FROM teams t WHERE t.name = 'Metro Falcons' AND t.sport = 'football';
INSERT OR IGNORE INTO players (name, team_id, position, runs, wickets, goals, assists, points)
SELECT 'Ibrahim Noor', t.id, 'Winger', 0, 0, 14, 11, 0 FROM teams t WHERE t.name = 'Coastal Tigers' AND t.sport = 'football';
INSERT OR IGNORE INTO players (name, team_id, position, runs, wickets, goals, assists, points)
SELECT 'Luca Becker', t.id, 'Striker', 0, 0, 16, 9, 0 FROM teams t WHERE t.name = 'Valley Wolves' AND t.sport = 'football';
INSERT OR IGNORE INTO players (name, team_id, position, runs, wickets, goals, assists, points)
SELECT 'Enzo Rossi', t.id, 'Forward', 0, 0, 21, 6, 0 FROM teams t WHERE t.name = 'Iron United' AND t.sport = 'football';
INSERT OR IGNORE INTO players (name, team_id, position, runs, wickets, goals, assists, points)
SELECT 'Callum Brooks', t.id, 'Forward', 0, 0, 19, 8, 0 FROM teams t WHERE t.name = 'Silver Rangers' AND t.sport = 'football';
INSERT OR IGNORE INTO players (name, team_id, position, runs, wickets, goals, assists, points)
SELECT 'Rui Silva', t.id, 'Attacker', 0, 0, 17, 12, 0 FROM teams t WHERE t.name = 'Blue Phoenix' AND t.sport = 'football';
INSERT OR IGNORE INTO players (name, team_id, position, runs, wickets, goals, assists, points)
SELECT 'Jordan Lee', t.id, 'Guard', 0, 0, 0, 0, 1320 FROM teams t WHERE t.name = 'City Comets' AND t.sport = 'basketball';
INSERT OR IGNORE INTO players (name, team_id, position, runs, wickets, goals, assists, points)
SELECT 'Noah Lewis', t.id, 'Center', 0, 0, 0, 0, 1245 FROM teams t WHERE t.name = 'Mountain Giants' AND t.sport = 'basketball';
INSERT OR IGNORE INTO players (name, team_id, position, runs, wickets, goals, assists, points)
SELECT 'Hiro Sato', t.id, 'Forward', 0, 0, 0, 0, 1278 FROM teams t WHERE t.name = 'Skyline Dragons' AND t.sport = 'basketball';
INSERT OR IGNORE INTO players (name, team_id, position, runs, wickets, goals, assists, points)
SELECT 'Ethan Ross', t.id, 'Guard', 0, 0, 0, 0, 1195 FROM teams t WHERE t.name = 'Ocean Kings' AND t.sport = 'basketball';

INSERT OR IGNORE INTO matches (
    sport,
    home_team_id,
    away_team_id,
    match_date,
    venue,
    home_score,
    away_score,
    winner_team_id,
    status,
    result_summary
)
SELECT 'cricket',
       h.id,
       a.id,
       '2026-01-05T14:00:00',
       'Stormvale Cricket Ground',
       185,
       172,
       w.id,
       'completed',
       'Thunder Strikers won by 13 runs.'
FROM teams h, teams a, teams w
WHERE h.name = 'Thunder Strikers' AND h.sport = 'cricket'
  AND a.name = 'Royal Blazers' AND a.sport = 'cricket'
  AND w.name = 'Thunder Strikers' AND w.sport = 'cricket';

INSERT OR IGNORE INTO matches (
    sport,
    home_team_id,
    away_team_id,
    match_date,
    venue,
    home_score,
    away_score,
    winner_team_id,
    status,
    result_summary
)
SELECT 'cricket',
       h.id,
       a.id,
       '2026-01-08T14:00:00',
       'Sandridge Stadium',
       156,
       160,
       w.id,
       'completed',
       'Coastal Warriors won by 4 wickets.'
FROM teams h, teams a, teams w
WHERE h.name = 'Desert Hawks' AND h.sport = 'cricket'
  AND a.name = 'Coastal Warriors' AND a.sport = 'cricket'
  AND w.name = 'Coastal Warriors' AND w.sport = 'cricket';

INSERT OR IGNORE INTO matches (
    sport,
    home_team_id,
    away_team_id,
    match_date,
    venue,
    home_score,
    away_score,
    winner_team_id,
    status,
    result_summary
)
SELECT 'football',
       h.id,
       a.id,
       '2026-02-01T18:00:00',
       'Metroburg Stadium',
       3,
       1,
       w.id,
       'completed',
       'Metro Falcons won 3-1.'
FROM teams h, teams a, teams w
WHERE h.name = 'Metro Falcons' AND h.sport = 'football'
  AND a.name = 'Coastal Tigers' AND a.sport = 'football'
  AND w.name = 'Metro Falcons' AND w.sport = 'football';

INSERT OR IGNORE INTO matches (
    sport,
    home_team_id,
    away_team_id,
    match_date,
    venue,
    home_score,
    away_score,
    winner_team_id,
    status,
    result_summary
)
SELECT 'football',
       h.id,
       a.id,
       '2026-02-04T18:00:00',
       'Wolfhaven Arena',
       2,
       2,
       NULL,
       'completed',
       'Match ended in a 2-2 draw.'
FROM teams h, teams a
WHERE h.name = 'Valley Wolves' AND h.sport = 'football'
  AND a.name = 'Iron United' AND a.sport = 'football';

INSERT OR IGNORE INTO matches (
    sport,
    home_team_id,
    away_team_id,
    match_date,
    venue,
    home_score,
    away_score,
    winner_team_id,
    status,
    result_summary
)
SELECT 'basketball',
       h.id,
       a.id,
       '2026-03-02T19:00:00',
       'Comet Arena',
       112,
       105,
       w.id,
       'completed',
       'City Comets won by 7 points.'
FROM teams h, teams a, teams w
WHERE h.name = 'City Comets' AND h.sport = 'basketball'
  AND a.name = 'Mountain Giants' AND a.sport = 'basketball'
  AND w.name = 'City Comets' AND w.sport = 'basketball';

INSERT OR IGNORE INTO matches (
    sport,
    home_team_id,
    away_team_id,
    match_date,
    venue,
    home_score,
    away_score,
    winner_team_id,
    status,
    result_summary
)
SELECT 'basketball',
       h.id,
       a.id,
       '2026-03-05T19:00:00',
       'Neon Sports Center',
       98,
       103,
       w.id,
       'completed',
       'Skyline Dragons won by 5 points.'
FROM teams h, teams a, teams w
WHERE h.name = 'Neon Panthers' AND h.sport = 'basketball'
  AND a.name = 'Skyline Dragons' AND a.sport = 'basketball'
  AND w.name = 'Skyline Dragons' AND w.sport = 'basketball';
