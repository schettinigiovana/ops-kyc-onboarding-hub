-- Risk rating mix and onboarding decisions.
SELECT risk_rating,
       COUNT(*)                                                           AS entities,
       SUM(CASE WHEN decision = 'APPROVE' THEN 1 ELSE 0 END)              AS approved,
       SUM(CASE WHEN decision LIKE 'ENHANCED%' THEN 1 ELSE 0 END)         AS enhanced_review,
       SUM(CASE WHEN decision LIKE 'PENDING%' THEN 1 ELSE 0 END)          AS pending,
       SUM(CASE WHEN decision LIKE 'REJECT%' THEN 1 ELSE 0 END)           AS rejected
FROM onboarding
GROUP BY risk_rating
ORDER BY CASE risk_rating WHEN 'PROHIBITED' THEN 0 WHEN 'HIGH' THEN 1 WHEN 'MEDIUM' THEN 2 ELSE 3 END;
