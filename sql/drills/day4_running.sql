-- SELECT role, volunteer_id, hours_logged,
--        SUM(hours_logged) OVER (PARTITION BY role ORDER BY hours_logged DESC) AS running_hours
-- FROM 'data/volunteer_roster_sample.csv'
-- WHERE role = 'Warehouse'
-- ORDER BY hours_logged DESC
-- LIMIT 20;

-- SELECT role, volunteer_id, hours_logged,
--        SUM(hours_logged) OVER (PARTITION BY role ORDER BY hours_logged DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
-- FROM 'data/volunteer_roster_sample.csv'
-- WHERE role = 'Warehouse'
-- ORDER BY hours_logged DESC
-- LIMIT 20;

SELECT role, volunteer_id, hours_logged,
       ROUND(100.0 * SUM(hours_logged) OVER (PARTITION BY role ORDER BY hours_logged DESC, volunteer_id DESC 
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) / SUM(hours_logged) OVER (PARTITION BY role), 1) AS pct_of_role_hours
FROM 'data/volunteer_roster_sample.csv'
WHERE role = 'Warehouse'
ORDER BY hours_logged DESC;