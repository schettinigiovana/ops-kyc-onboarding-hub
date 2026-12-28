-- Open analysis backlog by days left to the 45-day deadline (prioritisation view).
SELECT CASE WHEN days_to_deadline < 0  THEN '1. Overdue'
            WHEN days_to_deadline <= 10 THEN '2. Due in 0-10 days'
            WHEN days_to_deadline <= 25 THEN '3. Due in 11-25 days'
            ELSE '4. Due in 26+ days' END                   AS bucket,
       COUNT(*)                                             AS open_cases,
       ROUND(SUM(total_amount), 2)                          AS amount_under_review,
       MAX(priority_score)                                  AS max_priority
FROM cases
WHERE status = 'OPEN'
GROUP BY bucket
ORDER BY bucket;
