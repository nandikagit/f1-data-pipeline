-- Transform: staging views over the raw CSVs, then a small star schema.
-- Every model is rebuilt from scratch on each run, so the pipeline is idempotent.

-- ---------- dimensions ----------
CREATE OR REPLACE TABLE dim_driver AS
SELECT id AS driver_id, name AS driver_name, abbreviation, nationalityCountryId AS nationality
FROM raw_drivers;

CREATE OR REPLACE TABLE dim_constructor AS
SELECT id AS constructor_id, name AS constructor_name
FROM raw_constructors;

CREATE OR REPLACE TABLE dim_race AS
SELECT
    r.id          AS race_id,
    r.year,
    r.round,
    CAST(r.date AS DATE) AS race_date,
    r.grandPrixId AS grand_prix_id,
    r.officialName AS race_name,
    r.circuitId   AS circuit_id,
    c.name        AS circuit_name,
    r.circuitType AS circuit_type,
    r.laps
FROM raw_races r
LEFT JOIN raw_circuits c ON c.id = r.circuitId;

-- ---------- facts ----------
-- One row per car per race. Classified finishers have a numeric position.
CREATE OR REPLACE TABLE fct_race_result AS
SELECT
    rr.raceId                     AS race_id,
    rr.year,
    rr.round,
    rr.driverId                   AS driver_id,
    rr.constructorId              AS constructor_id,
    rr.positionNumber             AS finish_position,
    rr.positionText               AS finish_text,
    rr.gridPositionNumber         AS grid_position,
    COALESCE(rr.points, 0)        AS points,
    COALESCE(rr.polePosition, FALSE) AS from_pole,
    rr.positionNumber = 1         AS is_win,
    COALESCE(rr.sharedCar, FALSE) AS shared_car,
    rr.laps,
    rr.reasonRetired              AS retirement_reason
FROM raw_race_results rr;

CREATE OR REPLACE TABLE fct_sprint_result AS
SELECT raceId AS race_id, year, round, driverId AS driver_id,
       constructorId AS constructor_id, COALESCE(points, 0) AS points
FROM raw_sprint_results;

-- Pit lane time per stop (pit entry to exit), recorded since 1994.
CREATE OR REPLACE TABLE fct_pit_stop AS
SELECT raceId AS race_id, year, round, driverId AS driver_id,
       constructorId AS constructor_id, stop AS stop_number, lap,
       timeMillis / 1000.0 AS pit_lane_seconds
FROM raw_pit_stops
WHERE timeMillis IS NOT NULL;

-- ---------- marts ----------
-- Points per driver per season, built bottom-up from race and sprint results.
CREATE OR REPLACE TABLE mart_driver_season_points AS
SELECT year, driver_id, SUM(points) AS points
FROM (
    SELECT year, driver_id, points FROM fct_race_result
    UNION ALL
    SELECT year, driver_id, points FROM fct_sprint_result
)
GROUP BY year, driver_id;

-- Cumulative points after each round, used for the championship-race chart.
CREATE OR REPLACE TABLE mart_driver_points_by_round AS
WITH per_round AS (
    SELECT year, round, driver_id, SUM(points) AS points
    FROM (
        SELECT year, round, driver_id, points FROM fct_race_result
        UNION ALL
        SELECT year, round, driver_id, points FROM fct_sprint_result
    )
    GROUP BY year, round, driver_id
)
SELECT year, round, driver_id,
       SUM(points) OVER (PARTITION BY year, driver_id ORDER BY round) AS cumulative_points
FROM per_round;
