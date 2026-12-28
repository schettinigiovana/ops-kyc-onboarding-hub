-- Screening results: hits by list and match strength, and hit rate over screened subjects.
SELECT list_name,
       strength,
       COUNT(*)                                                                  AS hits,
       COUNT(DISTINCT entity_id)                                                 AS entities_affected,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM subjects), 2)              AS hit_rate_pct
FROM screening_hits
GROUP BY list_name, strength
ORDER BY list_name, strength;
