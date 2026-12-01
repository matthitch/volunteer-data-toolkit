-- QUERY WITH python -m toolkit.run_sql sql/drills/day1_dedupe.sql IN THE TERMINAL

-- SELECT * FROM 'data/volunteer_roster_sample.csv' LIMIT 5;

-- SELECT lower(trim(email)) AS email_key, volunteer_id, first_name, signup_date
-- FROM 'data/volunteer_roster_sample.csv'
-- ORDER BY email_key;

-- SELECT lower(trim(email)) AS email_key, volunteer_id, first_name,
--        ROW_NUMBER() OVER (PARTITION BY lower(trim(email)) ORDER BY volunteer_id DESC) AS rn
-- FROM 'data/volunteer_roster_sample.csv'
-- ORDER BY email_key, rn;

WITH ranked AS (
    SELECT lower(trim(email)) AS email_key, volunteer_id, first_name,
           ROW_NUMBER() OVER (PARTITION BY lower(trim(email)) ORDER BY volunteer_id DESC) AS rn
    FROM 'data/volunteer_roster_sample.csv'
)
SELECT * FROM ranked WHERE rn = 1;