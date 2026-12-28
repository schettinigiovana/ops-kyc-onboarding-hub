-- Onboarding productivity and SLA by segment (KYC clients, offshore US Broker-Dealer, KYS suppliers).
SELECT segment,
       COUNT(*)                                                            AS requests,
       SUM(CASE WHEN decided_at IS NOT NULL THEN 1 ELSE 0 END)             AS decided,
       SUM(CASE WHEN decision LIKE 'PENDING%' THEN 1 ELSE 0 END)           AS pending_documents,
       ROUND(100.0 * SUM(CASE WHEN exceptions = '' THEN 1 ELSE 0 END) / COUNT(*), 1) AS first_time_right_pct,
       ROUND(AVG(tat_hours), 1)                                            AS avg_tat_hours,
       ROUND(100.0 * SUM(within_sla) / NULLIF(SUM(CASE WHEN decided_at IS NOT NULL THEN 1 ELSE 0 END), 0), 1) AS within_sla_pct
FROM onboarding
GROUP BY segment
ORDER BY segment;
