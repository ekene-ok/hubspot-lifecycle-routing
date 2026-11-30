-- Customer rate by how fast an old-process MQL was first contacted.
SELECT
    CASE WHEN old_hours_to_first_touch IS NULL THEN '5 Never'
         WHEN old_hours_to_first_touch <= 1  THEN '1 Within 1 hour'
         WHEN old_hours_to_first_touch <= 24 THEN '2 Within 1 day'
         WHEN old_hours_to_first_touch <= 72 THEN '3 Within 3 days'
         ELSE '4 Later' END                                AS speed,
    COUNT(*)                                               AS mqls,
    ROUND(AVG(customer_within_90d), 4)                     AS customer_rate
FROM contacts
WHERE old_mql = 1
GROUP BY 1 ORDER BY 1;
