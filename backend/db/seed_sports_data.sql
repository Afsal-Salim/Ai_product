-- Seed data for the Nexus AI sports testing dataset.
-- This script assumes the schema in postgres_schema.sql has already been created.

INSERT INTO sports_test.teams (name, sport, country, city)
VALUES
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
    ('Shadow Knights', 'basketball', 'Germany', 'Munich')
ON CONFLICT (name, sport) DO NOTHING;

INSERT INTO sports_test.players (name, team_id, position, runs, wickets, goals, assists, points)
SELECT v.name, t.id, v.position, v.runs, v.wickets, v.goals, v.assists, v.points
FROM (
    VALUES
        ('Aarav Singh', 'Thunder Strikers', 'Batsman', 1420, 10, 0, 0, 0),
        ('Rohan Mehta', 'Thunder Strikers', 'All-rounder', 980, 22, 0, 0, 0),

        ('Daniel Cross', 'Royal Blazers', 'Batsman', 1180, 8, 0, 0, 0),
        ('Oliver James', 'Royal Blazers', 'Bowler', 420, 34, 0, 0, 0),

        ('Zaid Khan', 'Desert Hawks', 'Batsman', 1115, 12, 0, 0, 0),
        ('Ammar Hossain', 'Desert Hawks', 'All-rounder', 760, 19, 0, 0, 0),

        ('Lucas Reed', 'Coastal Warriors', 'Batsman', 1280, 14, 0, 0, 0),
        ('Nate Fuller', 'Coastal Warriors', 'Bowler', 350, 28, 0, 0, 0),

        ('Kai Bennett', 'Mountain Royals', 'Batsman', 1335, 11, 0, 0, 0),
        ('Leo Morris', 'Mountain Royals', 'All-rounder', 820, 26, 0, 0, 0),

        ('Mason Scott', 'Royal Cyclones', 'Batsman', 1045, 16, 0, 0, 0),
        ('Jasper Wells', 'Royal Cyclones', 'Bowler', 390, 31, 0, 0, 0),

        ('Kavan Silva', 'Emerald Warriors', 'Batsman', 1210, 9, 0, 0, 0),
        ('Rashan Costa', 'Emerald Warriors', 'All-rounder', 790, 24, 0, 0, 0),

        ('Mateo Alvarez', 'Metro Falcons', 'Forward', 0, 0, 18, 7, 0),
        ('Ibrahim Noor', 'Coastal Tigers', 'Winger', 0, 0, 14, 11, 0),
        ('Luca Becker', 'Valley Wolves', 'Striker', 0, 0, 16, 9, 0),
        ('Enzo Rossi', 'Iron United', 'Forward', 0, 0, 21, 6, 0),
        ('Theo Martin', 'Golden Eagles', 'Midfielder', 0, 0, 12, 13, 0),
        ('Callum Brooks', 'Silver Rangers', 'Forward', 0, 0, 19, 8, 0),
        ('Rui Silva', 'Blue Phoenix', 'Attacker', 0, 0, 17, 12, 0),
        ('Victor De Vos', 'Royal Titans', 'Striker', 0, 0, 15, 10, 0),
        ('Daan Vermeer', 'Storm Breakers', 'Forward', 0, 0, 13, 9, 0),
        ('Nico Ramos', 'Crimson Lions', 'Attacker', 0, 0, 20, 7, 0),

        ('Jordan Lee', 'City Comets', 'Guard', 0, 0, 0, 0, 1320),
        ('Malik Evans', 'City Comets', 'Forward', 0, 0, 0, 0, 1188),
        ('Noah Lewis', 'Mountain Giants', 'Center', 0, 0, 0, 0, 1245),
        ('Aiden Park', 'Neon Panthers', 'Guard', 0, 0, 0, 0, 1160),
        ('Hiro Sato', 'Skyline Dragons', 'Forward', 0, 0, 0, 0, 1278),
        ('Ethan Ross', 'Ocean Kings', 'Guard', 0, 0, 0, 0, 1195),
        ('Marcus Hall', 'Fire Falcons', 'Forward', 0, 0, 0, 0, 1224),
        ('Luca Berg', 'Polar Bears', 'Center', 0, 0, 0, 0, 1211),
        ('Sami Khan', 'Shadow Knights', 'Guard', 0, 0, 0, 0, 1266)
) AS v(name, team_name, position, runs, wickets, goals, assists, points)
JOIN sports_test.teams AS t
  ON t.name = v.team_name
WHERE t.sport = (
    CASE
        WHEN v.runs > 0 THEN 'cricket'
        WHEN v.goals > 0 THEN 'football'
        ELSE 'basketball'
    END
);

INSERT INTO sports_test.matches (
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
SELECT
    'cricket',
    home.id,
    away.id,
    '2026-01-05T14:00:00+00:00'::timestamptz,
    'Stormvale Cricket Ground',
    185,
    172,
    winner.id,
    'completed',
    'Thunder Strikers won by 13 runs.'
FROM sports_test.teams home
JOIN sports_test.teams away
  ON away.name = 'Royal Blazers' AND away.sport = 'cricket'
JOIN sports_test.teams winner
  ON winner.name = 'Thunder Strikers' AND winner.sport = 'cricket'
WHERE home.name = 'Thunder Strikers' AND home.sport = 'cricket'

UNION ALL
SELECT 'cricket', home.id, away.id, '2026-01-08T14:00:00+00:00'::timestamptz, 'Sandridge Stadium', 156, 160, winner.id, 'completed', 'Coastal Warriors won by 4 wickets.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Coastal Warriors' AND away.sport = 'cricket'
JOIN sports_test.teams winner ON winner.name = 'Coastal Warriors' AND winner.sport = 'cricket'
WHERE home.name = 'Desert Hawks' AND home.sport = 'cricket'

UNION ALL
SELECT 'cricket', home.id, away.id, '2026-01-11T14:00:00+00:00'::timestamptz, 'Highpeak Cricket Ground', 201, 198, winner.id, 'completed', 'Mountain Royals won by 3 runs.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Royal Cyclones' AND away.sport = 'cricket'
JOIN sports_test.teams winner ON winner.name = 'Mountain Royals' AND winner.sport = 'cricket'
WHERE home.name = 'Mountain Royals' AND home.sport = 'cricket'

UNION ALL
SELECT 'cricket', home.id, away.id, '2026-01-14T14:00:00+00:00'::timestamptz, 'Emerald Arena', 165, 165, NULL, 'completed', 'Match ended in a tie.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Thunder Strikers' AND away.sport = 'cricket'
WHERE home.name = 'Emerald Warriors' AND home.sport = 'cricket'

UNION ALL
SELECT 'cricket', home.id, away.id, '2026-01-17T14:00:00+00:00'::timestamptz, 'Kingsford Stadium', 210, 190, winner.id, 'completed', 'Royal Blazers won by 20 runs.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Desert Hawks' AND away.sport = 'cricket'
JOIN sports_test.teams winner ON winner.name = 'Royal Blazers' AND winner.sport = 'cricket'
WHERE home.name = 'Royal Blazers' AND home.sport = 'cricket'

UNION ALL
SELECT 'cricket', home.id, away.id, '2026-01-20T14:00:00+00:00'::timestamptz, 'Baycrest Ground', 178, 181, winner.id, 'completed', 'Mountain Royals won by 3 wickets.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Mountain Royals' AND away.sport = 'cricket'
JOIN sports_test.teams winner ON winner.name = 'Mountain Royals' AND winner.sport = 'cricket'
WHERE home.name = 'Coastal Warriors' AND home.sport = 'cricket'

UNION ALL
SELECT 'cricket', home.id, away.id, '2026-01-23T14:00:00+00:00'::timestamptz, 'Cyclone Bay Ground', 195, 188, winner.id, 'completed', 'Royal Cyclones won by 7 runs.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Emerald Warriors' AND away.sport = 'cricket'
JOIN sports_test.teams winner ON winner.name = 'Royal Cyclones' AND winner.sport = 'cricket'
WHERE home.name = 'Royal Cyclones' AND home.sport = 'cricket'

UNION ALL
SELECT 'cricket', home.id, away.id, '2026-01-26T14:00:00+00:00'::timestamptz, 'Stormvale Cricket Ground', 220, 215, winner.id, 'completed', 'Thunder Strikers won by 5 runs.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Mountain Royals' AND away.sport = 'cricket'
JOIN sports_test.teams winner ON winner.name = 'Thunder Strikers' AND winner.sport = 'cricket'
WHERE home.name = 'Thunder Strikers' AND home.sport = 'cricket'

UNION ALL
SELECT 'football', home.id, away.id, '2026-02-01T18:00:00+00:00'::timestamptz, 'Metroburg Stadium', 3, 1, winner.id, 'completed', 'Metro Falcons won 3-1.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Coastal Tigers' AND away.sport = 'football'
JOIN sports_test.teams winner ON winner.name = 'Metro Falcons' AND winner.sport = 'football'
WHERE home.name = 'Metro Falcons' AND home.sport = 'football'

UNION ALL
SELECT 'football', home.id, away.id, '2026-02-04T18:00:00+00:00'::timestamptz, 'Wolfhaven Arena', 2, 2, NULL, 'completed', 'Match ended in a 2-2 draw.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Iron United' AND away.sport = 'football'
WHERE home.name = 'Valley Wolves' AND home.sport = 'football'

UNION ALL
SELECT 'football', home.id, away.id, '2026-02-07T18:00:00+00:00'::timestamptz, 'Goldcrest Stadium', 0, 2, winner.id, 'completed', 'Silver Rangers won 2-0.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Silver Rangers' AND away.sport = 'football'
JOIN sports_test.teams winner ON winner.name = 'Silver Rangers' AND winner.sport = 'football'
WHERE home.name = 'Golden Eagles' AND home.sport = 'football'

UNION ALL
SELECT 'football', home.id, away.id, '2026-02-10T18:00:00+00:00'::timestamptz, 'Phoenix Bay Stadium', 4, 2, winner.id, 'completed', 'Blue Phoenix won 4-2.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Royal Titans' AND away.sport = 'football'
JOIN sports_test.teams winner ON winner.name = 'Blue Phoenix' AND winner.sport = 'football'
WHERE home.name = 'Blue Phoenix' AND home.sport = 'football'

UNION ALL
SELECT 'football', home.id, away.id, '2026-02-13T18:00:00+00:00'::timestamptz, 'Stormport Arena', 1, 3, winner.id, 'completed', 'Crimson Lions won 3-1.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Crimson Lions' AND away.sport = 'football'
JOIN sports_test.teams winner ON winner.name = 'Crimson Lions' AND winner.sport = 'football'
WHERE home.name = 'Storm Breakers' AND home.sport = 'football'

UNION ALL
SELECT 'football', home.id, away.id, '2026-02-16T18:00:00+00:00'::timestamptz, 'Metroburg Stadium', 2, 0, winner.id, 'completed', 'Metro Falcons won 2-0.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Valley Wolves' AND away.sport = 'football'
JOIN sports_test.teams winner ON winner.name = 'Metro Falcons' AND winner.sport = 'football'
WHERE home.name = 'Metro Falcons' AND home.sport = 'football'

UNION ALL
SELECT 'football', home.id, away.id, '2026-02-19T18:00:00+00:00'::timestamptz, 'Seabrook Stadium', 1, 1, NULL, 'completed', 'Match ended in a 1-1 draw.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Golden Eagles' AND away.sport = 'football'
WHERE home.name = 'Coastal Tigers' AND home.sport = 'football'

UNION ALL
SELECT 'football', home.id, away.id, '2026-02-22T18:00:00+00:00'::timestamptz, 'Ironvale Stadium', 3, 2, winner.id, 'completed', 'Iron United won 3-2.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Blue Phoenix' AND away.sport = 'football'
JOIN sports_test.teams winner ON winner.name = 'Iron United' AND winner.sport = 'football'
WHERE home.name = 'Iron United' AND home.sport = 'football'

UNION ALL
SELECT 'football', home.id, away.id, '2026-02-25T18:00:00+00:00'::timestamptz, 'Titanford Arena', 0, 1, winner.id, 'completed', 'Storm Breakers won 1-0.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Storm Breakers' AND away.sport = 'football'
JOIN sports_test.teams winner ON winner.name = 'Storm Breakers' AND winner.sport = 'football'
WHERE home.name = 'Royal Titans' AND home.sport = 'football'

UNION ALL
SELECT 'football', home.id, away.id, '2026-02-28T18:00:00+00:00'::timestamptz, 'Lioncrest Stadium', 2, 3, winner.id, 'completed', 'Silver Rangers won 3-2.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Silver Rangers' AND away.sport = 'football'
JOIN sports_test.teams winner ON winner.name = 'Silver Rangers' AND winner.sport = 'football'
WHERE home.name = 'Crimson Lions' AND home.sport = 'football'

UNION ALL
SELECT 'basketball', home.id, away.id, '2026-03-02T19:00:00+00:00'::timestamptz, 'Comet Arena', 112, 105, winner.id, 'completed', 'City Comets won by 7 points.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Mountain Giants' AND away.sport = 'basketball'
JOIN sports_test.teams winner ON winner.name = 'City Comets' AND winner.sport = 'basketball'
WHERE home.name = 'City Comets' AND home.sport = 'basketball'

UNION ALL
SELECT 'basketball', home.id, away.id, '2026-03-05T19:00:00+00:00'::timestamptz, 'Neon Sports Center', 98, 103, winner.id, 'completed', 'Skyline Dragons won by 5 points.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Skyline Dragons' AND away.sport = 'basketball'
JOIN sports_test.teams winner ON winner.name = 'Skyline Dragons' AND winner.sport = 'basketball'
WHERE home.name = 'Neon Panthers' AND home.sport = 'basketball'

UNION ALL
SELECT 'basketball', home.id, away.id, '2026-03-08T19:00:00+00:00'::timestamptz, 'Oceanview Arena', 120, 115, winner.id, 'completed', 'Ocean Kings won by 5 points.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Fire Falcons' AND away.sport = 'basketball'
JOIN sports_test.teams winner ON winner.name = 'Ocean Kings' AND winner.sport = 'basketball'
WHERE home.name = 'Ocean Kings' AND home.sport = 'basketball'

UNION ALL
SELECT 'basketball', home.id, away.id, '2026-03-11T19:00:00+00:00'::timestamptz, 'Frostburg Court', 88, 91, winner.id, 'completed', 'Shadow Knights won by 3 points.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Shadow Knights' AND away.sport = 'basketball'
JOIN sports_test.teams winner ON winner.name = 'Shadow Knights' AND winner.sport = 'basketball'
WHERE home.name = 'Polar Bears' AND home.sport = 'basketball'

UNION ALL
SELECT 'basketball', home.id, away.id, '2026-03-14T19:00:00+00:00'::timestamptz, 'Cyclone Arena', 101, 110, winner.id, 'completed', 'City Comets won by 9 points.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'City Comets' AND away.sport = 'basketball'
JOIN sports_test.teams winner ON winner.name = 'City Comets' AND winner.sport = 'basketball'
WHERE home.name = 'Royal Cyclones' AND home.sport = 'basketball'

UNION ALL
SELECT 'basketball', home.id, away.id, '2026-03-17T19:00:00+00:00'::timestamptz, 'Giant Peak Court', 107, 107, NULL, 'completed', 'Match ended level before overtime.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Neon Panthers' AND away.sport = 'basketball'
WHERE home.name = 'Mountain Giants' AND home.sport = 'basketball'

UNION ALL
SELECT 'basketball', home.id, away.id, '2026-03-20T19:00:00+00:00'::timestamptz, 'Skyline Arena', 115, 109, winner.id, 'completed', 'Skyline Dragons won by 6 points.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Ocean Kings' AND away.sport = 'basketball'
JOIN sports_test.teams winner ON winner.name = 'Skyline Dragons' AND winner.sport = 'basketball'
WHERE home.name = 'Skyline Dragons' AND home.sport = 'basketball'

UNION ALL
SELECT 'basketball', home.id, away.id, '2026-03-23T19:00:00+00:00'::timestamptz, 'Firehaven Court', 99, 102, winner.id, 'completed', 'Polar Bears won by 3 points.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Polar Bears' AND away.sport = 'basketball'
JOIN sports_test.teams winner ON winner.name = 'Polar Bears' AND winner.sport = 'basketball'
WHERE home.name = 'Fire Falcons' AND home.sport = 'basketball'

UNION ALL
SELECT 'basketball', home.id, away.id, '2026-03-26T19:00:00+00:00'::timestamptz, 'Shadowport Arena', 95, 108, winner.id, 'completed', 'City Comets won by 13 points.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'City Comets' AND away.sport = 'basketball'
JOIN sports_test.teams winner ON winner.name = 'City Comets' AND winner.sport = 'basketball'
WHERE home.name = 'Shadow Knights' AND home.sport = 'basketball'

UNION ALL
SELECT 'cricket', home.id, away.id, '2026-03-29T14:00:00+00:00'::timestamptz, 'Sandridge Stadium', 174, 180, winner.id, 'completed', 'Emerald Warriors won by 6 runs.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Emerald Warriors' AND away.sport = 'cricket'
JOIN sports_test.teams winner ON winner.name = 'Emerald Warriors' AND winner.sport = 'cricket'
WHERE home.name = 'Desert Hawks' AND home.sport = 'cricket'

UNION ALL
SELECT 'football', home.id, away.id, '2026-04-02T18:00:00+00:00'::timestamptz, 'Metroburg Stadium', 3, 3, NULL, 'completed', 'Match ended in a 3-3 draw.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Crimson Lions' AND away.sport = 'football'
WHERE home.name = 'Metro Falcons' AND home.sport = 'football'

UNION ALL
SELECT 'cricket', home.id, away.id, '2026-04-05T14:00:00+00:00'::timestamptz, 'Kingsford Stadium', 199, 185, winner.id, 'completed', 'Royal Blazers won by 14 runs.'
FROM sports_test.teams home
JOIN sports_test.teams away ON away.name = 'Coastal Warriors' AND away.sport = 'cricket'
JOIN sports_test.teams winner ON winner.name = 'Royal Blazers' AND winner.sport = 'cricket'
WHERE home.name = 'Royal Blazers' AND home.sport = 'cricket';
