-- AML/CFT (PLD/FT) indicators by monitoring rule: alerts, cases, Coaf reports and deadlines.
WITH alert_rule AS (
    SELECT a.rule, a.alert_id, c.case_id, c.status, c.flow, c.within_analysis_deadline, c.analysis_days
    FROM alerts a
    JOIN cases c ON instr(', ' || c.alert_ids || ',', ', ' || a.alert_id || ',') > 0
)
SELECT rule,
       COUNT(*)                                                                    AS alerts,
       COUNT(DISTINCT case_id)                                                     AS cases,
       SUM(CASE WHEN status = 'COMMUNICATED' THEN 1 ELSE 0 END)                    AS reported_to_coaf,
       SUM(CASE WHEN status = 'CLOSED_NO_SUSPICION' THEN 1 ELSE 0 END)             AS closed_no_suspicion,
       SUM(CASE WHEN status = 'OPEN' THEN 1 ELSE 0 END)                            AS open,
       ROUND(100.0 * SUM(CASE WHEN status = 'COMMUNICATED' THEN 1 ELSE 0 END)
             / NULLIF(SUM(CASE WHEN status <> 'OPEN' THEN 1 ELSE 0 END), 0), 1)    AS conversion_pct,
       ROUND(AVG(analysis_days), 1)                                                AS avg_analysis_days
FROM alert_rule
GROUP BY rule
ORDER BY alerts DESC;
