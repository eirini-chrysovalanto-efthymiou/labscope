-- Q5. Data-quality report: how many points were kept, and why the others were excluded.
SELECT CASE WHEN is_valid = 1 THEN 'valid' ELSE flag_reason END AS status,
       COUNT(*)                                                  AS points,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM FactMeasurement), 1) AS pct
FROM FactMeasurement
GROUP BY status
ORDER BY points DESC;
