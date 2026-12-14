# Power BI and Tableau

`python run_all.py` writes the star schema as three CSV files in `output/bi/`. Both tools use the same files and the same rule: only points with `is_valid = 1` count. A dashboard is correct only when it shows the reference values below.

> **Status:** the DAX measures and Tableau calculated fields are written here. They were not executed inside Power BI or Tableau, and this repository has no `.pbix` or `.twbx` file. Build the dashboard in each tool, then check it against the table below.

## Reference values (from Python and SQL)

| Check | Expected |
|---|---|
| All points / valid / excluded | 195 / 191 / 4 |
| Data quality | 97.9 % |

At **12 h**:

| Condition | Mean | SD | SEM | Fold change vs Control |
|---|---|---|---|---|
| Control | 985.4 | 33.5 | 19.3 | 1.00 |
| Condition A | 1477.9 | 61.1 | 35.3 | 1.50 |
| Condition B | 1030.4 | 29.7 | 17.1 | 1.05 |
| Condition C | 2172.4 | 30.1 | 17.4 | 2.20 |

## Power BI Desktop (Windows)

1. **Get data → Text/CSV:** load `DimCondition.csv`, `DimSample.csv` and `FactMeasurement.csv`.
2. **Model view:** set up the relationships.
   - `FactMeasurement[well]` → `DimSample[well]` (many-to-one)
   - `DimSample[condition_id]` → `DimCondition[condition_id]` (many-to-one)
3. **Sort order:** select `DimCondition[condition_name]`, then **Sort by column → `sort_order`**.
4. **Measures:** add the measures in [`measures.dax`](measures.dax), one by one with **New measure**.
5. **Page filter:** set `DimCondition[role]` to *is not* `blank`. The cards in step 6 ignore this filter (Edit interactions → None).
6. **Visuals:**
   - Cards: `Valid Points`, `Excluded Points`, `Data Quality %`.
   - Line chart: X = `time_h`, Y = `Mean Signal`, Legend = `condition_name`.
   - Table filtered to `time_h = 12`: `condition_name`, `Mean Signal`, `SD Signal`, `Fold Change vs Control`.
   - Slicer: `condition_name`.
7. **Check:** compare the table with the reference values above.

## Tableau Public (Windows and macOS, free)

1. **Connect → Text file:** open `FactMeasurement.csv`. Drag in `DimSample.csv` (relationship on `well`), then `DimCondition.csv` (relationship on `condition_id`).
2. **Time as a dimension:** right-click `time_h` → **Convert to Dimension**, then **Convert to Continuous**.
3. **Calculated fields:**
   ```
   Valid Signal   = IF [is_valid] = 1 THEN [corrected_signal] END
   Control Signal = {FIXED [time_h] : AVG(IF [role] = "control" THEN [Valid Signal] END)}
   Fold Change    = AVG([Valid Signal]) / MIN([Control Signal])
   ```
4. **Sheet "Time course":** Columns = `time_h`, Rows = `AVG(Valid Signal)`, Color = `condition_name`. Filter `role` to exclude `blank`.
5. **Sheet "At 12 h":** Rows = `condition_name`, Text = `AVG(Valid Signal)`, `STDEV(Valid Signal)` and `Fold Change`. Filter `time_h = 12`.
   - Tableau's `STDEV` is the sample standard deviation (n − 1), the same as pandas.
6. **Sheet "Data quality":** Rows = `flag_reason`, Text = `CNT(FactMeasurement.csv)`.
7. **Dashboard:** combine the three sheets, then **File → Save to Tableau Public**. You get a public link to show.
