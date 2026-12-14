-- Q1. For every condition and hour: how many valid replicates, their mean, min and max.
-- JOIN the fact table to both dimensions, keep valid points only, then GROUP BY.
SELECT c.condition_name,
       f.time_h,
       COUNT(*)                          AS n,
       ROUND(AVG(f.corrected_signal), 1) AS mean_signal,
       ROUND(MIN(f.corrected_signal), 1) AS min_signal,
       ROUND(MAX(f.corrected_signal), 1) AS max_signal
FROM FactMeasurement f
JOIN DimSample    s ON s.well = f.well
JOIN DimCondition c ON c.condition_id = s.condition_id
WHERE f.is_valid = 1
  AND c.role <> 'blank'
GROUP BY c.condition_name, f.time_h
ORDER BY c.sort_order, f.time_h;
