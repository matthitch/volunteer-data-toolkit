-- SELECT role, volunteer_id, hours_logged,
--        LAG(hours_logged)  OVER (PARTITION BY role ORDER BY hours_logged DESC) AS prev_hours,
--        LEAD(hours_logged) OVER (PARTITION BY role ORDER BY hours_logged DESC) AS next_hours,
--        ABS(hours_logged - prev_hours) AS gap
-- FROM 'data/volunteer_roster_sample.csv'
-- WHERE role = 'Events'
-- ORDER BY hours_logged DESC;

WITH ranked_hours_per_role AS (
SELECT role, volunteer_id, hours_logged,
       LAG(hours_logged)  OVER (PARTITION BY role ORDER BY hours_logged DESC) AS prev_hours,
       LEAD(hours_logged) OVER (PARTITION BY role ORDER BY hours_logged DESC) AS next_hours,
       LAG(hours_logged)  OVER (PARTITION BY role ORDER BY hours_logged DESC) - hours_logged AS gap
FROM 'data/volunteer_roster_sample.csv'
WHERE role = 'Events'
)
SELECT *
FROM ranked_hours_per_role
WHERE gap > 10
ORDER BY hours_logged DESC;