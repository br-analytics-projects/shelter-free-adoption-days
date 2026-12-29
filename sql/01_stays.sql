-- One row per shelter stay: each intake joined to that animal's next outcome.
-- Run through src/build_stays.py, which sets the paths and checks the result.

CREATE OR REPLACE TABLE intakes AS
WITH parsed AS (
    SELECT
        animal_id,
        animal_type,
        intake_type,
        intake_condition,
        age_upon_intake,
        CAST(datetime AS TIMESTAMP) AS intake_at,
        ROW_NUMBER() OVER (                      -- same animal and same time = duplicate
            PARTITION BY animal_id, datetime
            ORDER BY intake_type, intake_condition, age_upon_intake
        ) AS copy_number
    FROM read_csv(getvariable('intakes_file'), all_varchar = true)
)
SELECT * EXCLUDE (copy_number),
    LEAD(intake_at) OVER (PARTITION BY animal_id ORDER BY intake_at) AS next_intake_at
FROM parsed
WHERE copy_number = 1;

-- The file mixes "2014-12-27T00:00:00-05:00" and "2014-03-27T08:00:00".
-- The first 19 characters are local time in both, so the offset is dropped, not converted.
-- A midnight time means only the date is known. Those sort at the end of their day, so that
-- a cat taken in at 2 pm and released the same day does not look released before it arrived.
CREATE OR REPLACE TABLE outcomes AS
WITH parsed AS (
    SELECT
        animal_id,
        animal_type,
        outcome_type,
        outcome_subtype,
        TRY_CAST(date_of_birth AS DATE) AS date_of_birth,
        CAST(LEFT(datetime, 19) AS TIMESTAMP) AS recorded_at,
        ROW_NUMBER() OVER (
            PARTITION BY animal_id, LEFT(datetime, 19)
            ORDER BY outcome_type NULLS LAST, outcome_subtype NULLS LAST
        ) AS copy_number
    FROM read_csv(getvariable('outcomes_file'), all_varchar = true)
)
SELECT * EXCLUDE (copy_number, recorded_at),
    CAST(recorded_at AS TIME) = TIME '00:00:00' AS date_only,
    CASE WHEN CAST(recorded_at AS TIME) = TIME '00:00:00'
         THEN recorded_at + INTERVAL '23 hours 59 minutes 59 seconds'
         ELSE recorded_at END AS outcome_at
FROM parsed
WHERE copy_number = 1;

CREATE OR REPLACE TABLE stays AS
WITH candidates AS (
    SELECT
        i.*,
        o.outcome_at,
        o.outcome_type,
        o.outcome_subtype,
        o.date_of_birth,
        o.date_only,
        ROW_NUMBER() OVER (PARTITION BY i.animal_id, i.intake_at ORDER BY o.outcome_at) AS pick
    FROM intakes i
    LEFT JOIN outcomes o
        ON  o.animal_id = i.animal_id
        AND o.outcome_at >= i.intake_at
        AND (i.next_intake_at IS NULL OR o.outcome_at < i.next_intake_at)
)
SELECT
    animal_id,
    LOWER(animal_type) AS species,
    intake_at,
    CAST(intake_at AS DATE) AS intake_date,
    CASE intake_type WHEN 'Stray' THEN 'stray'
                     WHEN 'Owner Surrender' THEN 'owner surrender'
                     ELSE 'other' END AS arrival,
    age_upon_intake,
    date_of_birth,
    outcome_at,
    CAST(outcome_at AS DATE) AS outcome_date,
    outcome_type,
    outcome_subtype,
    outcome_at IS NOT NULL AS has_outcome,
    outcome_type IS NOT DISTINCT FROM 'Adoption' AS adopted,
    CAST(next_intake_at AS DATE) AS next_intake_date
FROM candidates
WHERE pick = 1
ORDER BY intake_at, animal_id;
