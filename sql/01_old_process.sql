-- How the old process handled MQLs: any form fill (except the newsletter) became an MQL.
SELECT
    COUNT(*) FILTER (WHERE old_mql = 1)                                             AS mqls,
    ROUND(AVG(CASE WHEN old_owner IS NULL OR old_owner = '' THEN 1 ELSE 0 END)
          FILTER (WHERE old_mql = 1), 3)                                            AS share_never_assigned,
    ROUND(AVG(CASE WHEN old_hours_to_first_touch <= 24 THEN 1 ELSE 0 END)
          FILTER (WHERE old_mql = 1), 3)                                            AS share_contacted_24h,
    ROUND(MEDIAN(old_hours_to_first_touch) FILTER (WHERE old_mql = 1), 1)           AS median_hours_to_touch_if_touched,
    ROUND(AVG(CASE WHEN job_role = 'Student' OR company_size = '1-10' THEN 1 ELSE 0 END)
          FILTER (WHERE old_mql = 1), 3)                                            AS share_low_fit
FROM contacts;
