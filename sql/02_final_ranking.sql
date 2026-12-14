-- Q2. Rank the conditions by their mean signal at the last time point.
-- CTE (WITH) builds a small temporary table; RANK() is a window function.
WITH final AS (
    SELECT c.condition_name,
           AVG(f.corrected_signal) AS mean_signal,
           COUNT(*)                AS n
    FROM FactMeasurement f
    JOIN DimSample    s ON s.well = f.well
    JOIN DimCondition c ON c.condition_id = s.condition_id
    WHERE f.is_valid = 1
      AND c.role <> 'blank'
      AND f.time_h = (SELECT MAX(time_h) FROM FactMeasurement)
    GROUP BY c.condition_name
)
SELECT RANK() OVER (ORDER BY mean_signal DESC) AS rank,
       condition_name,
       ROUND(mean_signal, 1) AS mean_signal,
       n
FROM final
ORDER BY rank;
