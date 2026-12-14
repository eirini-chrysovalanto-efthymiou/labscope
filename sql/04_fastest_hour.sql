-- Q4. When does each condition rise fastest?
-- LAG() looks at the previous hour of the same condition (PARTITION BY);
-- ROW_NUMBER() then keeps the hour with the biggest increase.
WITH hourly AS (
    SELECT c.condition_name, c.sort_order, f.time_h,
           AVG(f.corrected_signal) AS mean_signal
    FROM FactMeasurement f
    JOIN DimSample    s ON s.well = f.well
    JOIN DimCondition c ON c.condition_id = s.condition_id
    WHERE f.is_valid = 1 AND c.role <> 'blank'
    GROUP BY c.condition_name, c.sort_order, f.time_h
),
changes AS (
    SELECT condition_name, sort_order, time_h,
           mean_signal - LAG(mean_signal) OVER (
               PARTITION BY condition_name ORDER BY time_h) AS increase
    FROM hourly
),
ranked AS (
    SELECT *, ROW_NUMBER() OVER (
               PARTITION BY condition_name ORDER BY increase DESC) AS rn
    FROM changes
    WHERE increase IS NOT NULL
)
SELECT condition_name,
       CAST(time_h - 1 AS INTEGER) || ' -> ' || CAST(time_h AS INTEGER) || ' h' AS fastest_hour,
       ROUND(increase, 1)                     AS increase
FROM ranked
WHERE rn = 1
ORDER BY sort_order;
