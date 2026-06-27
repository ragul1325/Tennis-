-- ============================================================================
-- Tennis Analytics Project — SQL Query Reference
-- Database: SQLite (tennis_analytics.db)
-- Tables  : Categories, Competitions, Complexes, Venues, Competitors,
--           Competitor_Rankings
-- ============================================================================


-- ============================================================================
-- SECTION 1: COMPETITIONS & CATEGORIES
-- ============================================================================

-- 1) List all competitions along with their category name
SELECT
    c.competition_id,
    c.competition_name,
    c.type,
    c.gender,
    cat.category_name
FROM Competitions c
LEFT JOIN Categories cat ON c.category_id = cat.category_id
ORDER BY cat.category_name, c.competition_name;


-- 2) Count the number of competitions in each category
SELECT
    cat.category_name,
    COUNT(c.competition_id) AS competition_count
FROM Categories cat
LEFT JOIN Competitions c ON c.category_id = cat.category_id
GROUP BY cat.category_id, cat.category_name
ORDER BY competition_count DESC;


-- 3) Find all competitions of type 'doubles'
SELECT
    c.competition_id,
    c.competition_name,
    c.gender,
    cat.category_name
FROM Competitions c
LEFT JOIN Categories cat ON c.category_id = cat.category_id
WHERE c.type = 'doubles'
ORDER BY c.competition_name;


-- 4) Get competitions that belong to a specific category (e.g., 'ITF Men')
SELECT
    c.competition_id,
    c.competition_name,
    c.type,
    c.gender
FROM Competitions c
JOIN Categories cat ON c.category_id = cat.category_id
WHERE cat.category_name = 'ITF Men'      -- swap in any category name
ORDER BY c.competition_name;


-- 5) Identify parent competitions and their sub-competitions
SELECT
    parent.competition_id   AS parent_id,
    parent.competition_name AS parent_name,
    child.competition_id    AS sub_competition_id,
    child.competition_name  AS sub_competition_name
FROM Competitions child
JOIN Competitions parent ON child.parent_id = parent.competition_id
ORDER BY parent.competition_name, child.competition_name;


-- 6) Analyze the distribution of competition types by category
SELECT
    cat.category_name,
    c.type,
    COUNT(*) AS num_competitions
FROM Competitions c
LEFT JOIN Categories cat ON c.category_id = cat.category_id
GROUP BY cat.category_name, c.type
ORDER BY cat.category_name, num_competitions DESC;


-- 7) List all competitions with no parent (top-level competitions)
SELECT
    c.competition_id,
    c.competition_name,
    c.type,
    c.gender,
    cat.category_name
FROM Competitions c
LEFT JOIN Categories cat ON c.category_id = cat.category_id
WHERE c.parent_id IS NULL
ORDER BY c.competition_name;


-- ============================================================================
-- SECTION 2: COMPLEXES & VENUES
-- ============================================================================

-- 1) List all venues along with their associated complex name
SELECT
    v.venue_id,
    v.venue_name,
    v.city_name,
    v.country_name,
    comp.complex_name
FROM Venues v
LEFT JOIN Complexes comp ON v.complex_id = comp.complex_id
ORDER BY comp.complex_name, v.venue_name;


-- 2) Count the number of venues in each complex
SELECT
    comp.complex_name,
    COUNT(v.venue_id) AS venue_count
FROM Complexes comp
LEFT JOIN Venues v ON v.complex_id = comp.complex_id
GROUP BY comp.complex_id, comp.complex_name
ORDER BY venue_count DESC;


-- 3) Get details of venues in a specific country (e.g., 'Chile')
SELECT
    v.venue_name,
    v.city_name,
    v.timezone,
    comp.complex_name
FROM Venues v
LEFT JOIN Complexes comp ON v.complex_id = comp.complex_id
WHERE v.country_name = 'Chile'           -- swap in any country name
ORDER BY v.venue_name;


-- 4) Identify all venues and their timezones
SELECT
    venue_name,
    city_name,
    country_name,
    timezone
FROM Venues
ORDER BY timezone, venue_name;


-- 5) Find complexes that have more than one venue
SELECT
    comp.complex_name,
    COUNT(v.venue_id) AS venue_count
FROM Complexes comp
JOIN Venues v ON v.complex_id = comp.complex_id
GROUP BY comp.complex_id, comp.complex_name
HAVING COUNT(v.venue_id) > 1
ORDER BY venue_count DESC;


-- 6) List venues grouped by country
SELECT
    country_name,
    COUNT(*) AS venue_count,
    GROUP_CONCAT(venue_name, ', ') AS venues
FROM Venues
GROUP BY country_name
ORDER BY venue_count DESC;


-- 7) Find all venues for a specific complex (e.g., 'Nacional')
SELECT
    v.venue_name,
    v.city_name,
    v.country_name,
    v.timezone
FROM Venues v
JOIN Complexes comp ON v.complex_id = comp.complex_id
WHERE comp.complex_name = 'Nacional'     -- swap in any complex name
ORDER BY v.venue_name;


-- ============================================================================
-- SECTION 3: DOUBLES COMPETITOR RANKINGS
-- ============================================================================

-- 1) Get all competitors with their rank and points
SELECT
    co.name,
    co.country,
    r.rank,
    r.points,
    r.movement,
    r.competitions_played
FROM Competitor_Rankings r
JOIN Competitors co ON r.competitor_id = co.competitor_id
ORDER BY r.rank ASC;


-- 2) Find competitors ranked in the top 5
SELECT
    co.name,
    co.country,
    r.rank,
    r.points
FROM Competitor_Rankings r
JOIN Competitors co ON r.competitor_id = co.competitor_id
WHERE r.rank <= 5
ORDER BY r.rank ASC;


-- 3) List competitors with no rank movement (stable rank)
SELECT
    co.name,
    co.country,
    r.rank,
    r.points
FROM Competitor_Rankings r
JOIN Competitors co ON r.competitor_id = co.competitor_id
WHERE r.movement = 0
ORDER BY r.rank ASC;


-- 4) Get the total points of competitors from a specific country (e.g., 'Croatia')
SELECT
    co.country,
    SUM(r.points) AS total_points,
    COUNT(DISTINCT co.competitor_id) AS num_competitors
FROM Competitor_Rankings r
JOIN Competitors co ON r.competitor_id = co.competitor_id
WHERE co.country = 'Croatia'             -- swap in any country name
GROUP BY co.country;


-- 5) Count the number of competitors per country
SELECT
    country,
    COUNT(*) AS num_competitors
FROM Competitors
GROUP BY country
ORDER BY num_competitors DESC;


-- 6) Find competitors with the highest points in the current week
-- Assumes Competitor_Rankings stores the most recently pulled snapshot;
-- if multiple weeks are stored, this filters to the latest one first.
SELECT
    co.name,
    co.country,
    r.rank,
    r.points,
    r.ranking_year,
    r.ranking_week
FROM Competitor_Rankings r
JOIN Competitors co ON r.competitor_id = co.competitor_id
WHERE r.ranking_week = (SELECT MAX(ranking_week) FROM Competitor_Rankings)
  AND r.ranking_year = (SELECT MAX(ranking_year) FROM Competitor_Rankings)
ORDER BY r.points DESC
LIMIT 10;
