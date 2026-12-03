-- SELECT role, volunteer_id, hours_logged,
--        ROW_NUMBER() OVER (PARTITION BY role ORDER BY hours_logged DESC) AS row_num,
--        RANK()       OVER (PARTITION BY role ORDER BY hours_logged DESC) AS rnk,
--        DENSE_RANK() OVER (PARTITION BY role ORDER BY hours_logged DESC) AS dense_rnk
-- FROM 'data/volunteer_roster_sample.csv'
-- ORDER BY role, hours_logged DESC;

WITH ranked_hours_per_role AS (
SELECT role, volunteer_id, hours_logged,
       ROW_NUMBER() OVER (PARTITION BY role ORDER BY hours_logged DESC) AS row_num,
       RANK()       OVER (PARTITION BY role ORDER BY hours_logged DESC) AS rnk,
       DENSE_RANK() OVER (PARTITION BY role ORDER BY hours_logged DESC) AS dense_rnk
FROM 'data/volunteer_roster_sample.csv'
)
SELECT * FROM ranked_hours_per_role
WHERE rnk <= 3
ORDER BY role, hours_logged DESC;