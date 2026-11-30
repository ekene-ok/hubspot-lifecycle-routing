-- Customer rate by new lead score band, across all contacts.
SELECT
    CASE WHEN lead_score < 20 THEN '1 Under 20'
         WHEN lead_score < 40 THEN '2 20 to 39'
         WHEN lead_score < 60 THEN '3 40 to 59'
         WHEN lead_score < 80 THEN '4 60 to 79'
         ELSE '5 80 and up' END                            AS score_band,
    COUNT(*)                                               AS contacts,
    SUM(customer_within_90d)                               AS customers,
    ROUND(AVG(customer_within_90d), 4)                     AS customer_rate
FROM scored
GROUP BY 1 ORDER BY 1;
