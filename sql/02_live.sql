-- Tables for the "shelter today" page, from the system in use since May 5, 2025.
-- Run through src/build_live.py. Counts cats and kittens together.

CREATE OR REPLACE TABLE live_intakes AS
SELECT DISTINCT ON (id) id, animal_id,
    CAST(source_date AS TIMESTAMP) AS intake_at,
    CAST(date_of_birth AS DATE) AS date_of_birth
FROM read_csv(getvariable('live_intakes_file'), all_varchar = true)
WHERE type IN ('Cat', 'Kitten')
ORDER BY id;

CREATE OR REPLACE TABLE live_outcomes AS
SELECT DISTINCT ON (id) id, animal_id,
    CAST(outcome_date AS TIMESTAMP) AS outcome_at,
    outcome_status,
    outcome_status LIKE 'Adopted%' AS adopted
FROM read_csv(getvariable('live_outcomes_file'), all_varchar = true)
WHERE type IN ('Cat', 'Kitten')
ORDER BY id;

-- In care now: taken in, with no outcome on or after that day.
-- Cats taken in before May 5, 2025 are not in this system's intake file, so any still there are missed.
CREATE OR REPLACE TABLE waiting AS
SELECT i.animal_id,
    CAST(getvariable('today') AS DATE) - CAST(i.intake_at AS DATE) AS days_waiting,
    CAST(getvariable('today') AS DATE) - i.date_of_birth AS age_days
FROM live_intakes i
WHERE NOT EXISTS (
    SELECT 1 FROM live_outcomes o
    WHERE o.animal_id = i.animal_id AND CAST(o.outcome_at AS DATE) >= CAST(i.intake_at AS DATE)
)
QUALIFY ROW_NUMBER() OVER (PARTITION BY i.animal_id ORDER BY i.intake_at DESC) = 1;

CREATE OR REPLACE TABLE live_today AS
SELECT CAST(getvariable('today') AS DATE) AS refreshed,
    (SELECT COUNT(*) FROM waiting) AS cats_in_care,
    (SELECT MEDIAN(days_waiting) FROM waiting) AS median_days_waiting,
    (SELECT COUNT(*) FROM waiting WHERE days_waiting > 60) AS waiting_over_60_days,
    (SELECT COUNT(*) FROM live_outcomes WHERE adopted
        AND CAST(outcome_at AS DATE) BETWEEN CAST(getvariable('today') AS DATE) - 30 AND CAST(getvariable('today') AS DATE) - 1
    ) AS adopted_last_30_days,
    (SELECT COUNT(*) FROM live_intakes
        WHERE CAST(intake_at AS DATE) BETWEEN CAST(getvariable('today') AS DATE) - 30 AND CAST(getvariable('today') AS DATE) - 1
    ) AS taken_in_last_30_days;

CREATE OR REPLACE TABLE live_waiting AS
SELECT
    CASE WHEN days_waiting <= 7 THEN 1 WHEN days_waiting <= 30 THEN 2 WHEN days_waiting <= 60 THEN 3 ELSE 4 END AS sort_order,
    CASE WHEN days_waiting <= 7 THEN '0 to 7 days' WHEN days_waiting <= 30 THEN '8 to 30 days'
         WHEN days_waiting <= 60 THEN '31 to 60 days' ELSE 'Over 60 days' END AS time_waiting,
    COUNT(*) AS cats
FROM waiting GROUP BY ALL ORDER BY sort_order;

-- Full weeks only (Monday to Sunday), so the last bar never looks like a drop.
CREATE OR REPLACE TABLE live_weekly AS
WITH weeks AS (
    SELECT CAST(UNNEST(generate_series(DATE '2025-05-12',
        CAST(date_trunc('week', CAST(getvariable('today') AS DATE)) AS DATE) - 7, INTERVAL 7 DAY)) AS DATE) AS week_start
)
SELECT week_start,
    (SELECT COUNT(*) FROM live_intakes  WHERE CAST(date_trunc('week', intake_at)  AS DATE) = week_start) AS taken_in,
    (SELECT COUNT(*) FROM live_outcomes WHERE adopted AND CAST(date_trunc('week', outcome_at) AS DATE) = week_start) AS adopted
FROM weeks ORDER BY week_start;
