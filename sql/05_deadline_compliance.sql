-- Regulatory deadline compliance: 45-day analysis (COS) and next-business-day reporting (COE and COS).
SELECT flow,
       COUNT(*)                                                                          AS cases,
       SUM(CASE WHEN status <> 'OPEN' THEN 1 ELSE 0 END)                                 AS concluded,
       ROUND(100.0 * SUM(CASE WHEN within_analysis_deadline = 1 THEN 1 ELSE 0 END)
             / NULLIF(SUM(CASE WHEN status <> 'OPEN' THEN 1 ELSE 0 END), 0), 1)          AS within_deadline_pct,
       SUM(CASE WHEN status = 'COMMUNICATED' THEN 1 ELSE 0 END)                          AS reports,
       ROUND(100.0 * SUM(CASE WHEN communication_bdays <= 1 THEN 1 ELSE 0 END)
             / NULLIF(SUM(CASE WHEN status = 'COMMUNICATED' THEN 1 ELSE 0 END), 0), 1)   AS reported_by_next_bday_pct
FROM cases
GROUP BY flow;
