-- Q3. Fold change: how many times bigger than the Control is each condition at the end?
-- Two CTEs, then a CROSS JOIN so every row can see the single Control value.
WITH final AS (
    SELECT c.condition_name, c.role, AVG(f.corrected_signal) AS mean_signal
    FROM FactMeasurement f
    JOIN DimSample    s ON s.well = f.well
    JOIN DimCondition c ON c.condition_id = s.condition_id
    WHERE f.is_valid = 1
      AND f.time_h = (SELECT MAX(time_h) FROM FactMeasurement)
    GROUP BY c.condition_name, c.role
),
control AS (
    SELECT mean_signal AS control_signal FROM final WHERE role = 'control'
)
SELECT final.condition_name,
       ROUND(final.mean_signal, 1)                                 AS mean_signal,
       ROUND(final.mean_signal / control.control_signal, 2)        AS fold_change,
       ROUND(100.0 * (final.mean_signal / control.control_signal - 1), 1) AS change_pct
FROM final CROSS JOIN control
WHERE final.role = 'test'
ORDER BY fold_change DESC;
