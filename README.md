# LabScope

**An end-to-end analysis of lab measurements: a raw instrument export goes in, and checked results come out in Python, SQL, Power BI and Tableau.**

```
raw instrument CSV ──► pandas cleaning ──► SQLite star schema ──► SQL analysis
   (messy, wide)       (audit of every        (fact + 2 dims)       (CTEs, window
                        decision)                                    functions)
                              │                                          │
                              └──► statistics (SciPy t-test) ◄───────────┘
                                         │
                       charts (matplotlib) + CSVs for Power BI / Tableau
```

The experiment has 4 conditions plus background wells, 3 replicate wells each, measured every hour for 12 hours (195 data points). **The data are synthetic.** They are generated with a fixed seed and planted problems, to show the workflow, not the results of a real experiment.

## Results

![Signal over time, mean ± SD](output/charts/1_time_course.png)

| At 12 h | Mean signal | Fold change vs Control | Welch t-test vs Control |
|---|---|---|---|
| Control | 985.4 | 1.00 | — |
| Condition A | 1477.9 | **1.50** | p < 0.001, significant |
| Condition B | 1030.4 | 1.05 | p = 0.158, **not significant** |
| Condition C | 2172.4 | **2.20** | p < 0.001, significant |

**Interpretation:** Conditions A and C raise the signal clearly above Control. Condition B is 4.6 % higher, but with 3 replicates this difference is within the noise, so it should not be reported as an effect. All conditions rise fastest around 5–7 h.

![Final values with error bars and p-values](output/charts/2_final_vs_control.png)

## Data cleaning: nothing is deleted silently

The raw export contains problems that real instrument files have. Each one is caught, kept in the table with a reason, and left out of the statistics.

| Problem in the raw file | How it is handled |
|---|---|
| A time point exported twice | identical row removed (`drop_duplicates`) |
| An empty cell | flagged `missing` |
| `OVER` instead of a number (detector saturation) | flagged `saturated` |
| A negative reading | flagged `negative` (physically impossible) |
| A spike in one replicate | flagged `outlier`: more than 50 % and 50 units from the median of its replicates |
| Condition names typed inconsistently (`" Control"`, `"condition a"`) | normalised (`strip`, `title`) |
| Instrument background | subtracted, using the mean of the blank wells at the same hour |

Result: **191 of 195 points valid (97.9 %)**. See `sql/05_data_quality.sql`.

![All replicates with excluded points marked](output/charts/3_quality_check.png)

## One set of numbers, checked across tools

- The pipeline stops if the SQL means and the pandas means disagree. They agree on all 52 condition × hour means.
- [`bi/`](bi) contains the Power BI measures (DAX), the Tableau calculated fields and the reference values that each dashboard must reproduce.

## Run it

Requires Python 3.10+.

```sh
pip install -r requirements.txt
python run_all.py                          # whole pipeline, all outputs in output/
python -m unittest discover -s tests -v    # 7 automated checks
```

## Structure

| Path | What it does |
|---|---|
| `labscope/generate.py` | Synthetic plate-reader export (wide format) and plate map, with planted problems |
| `labscope/clean.py` | pandas: wide → long, flags, plate-map merge, background subtraction, outliers, audit |
| `sql/schema.sql` | Star schema: `FactMeasurement` (one well at one hour) + `DimSample` + `DimCondition`, with constraints |
| `labscope/database.py` | Loads the schema in one transaction, runs the SQL files, exports CSVs for BI |
| `sql/01–05_*.sql` | JOIN + GROUP BY, CTE + `RANK()`, fold change, `LAG()` + `ROW_NUMBER()`, data quality |
| `labscope/stats.py` | Mean, SD, SEM, Welch t-test against Control (SciPy) |
| `labscope/charts.py` | Three matplotlib charts |
| `bi/` | `measures.dax`, Power BI and Tableau steps, reference values |
| `tests/test_pipeline.py` | Checks for cleaning counts, background, SQL = pandas, t-test verdicts and DB constraints |
| `output/` | Everything the pipeline produces |

## Limitations

- The data are synthetic, and the effects are designed into the generator.
- Three replicates is a small sample. A t-test with n = 3 has little power, and several comparisons against one Control would normally need a correction (e.g. Holm).
- The outlier rule is a simple, stated threshold. In real work, an outlier should be checked against lab notes before it is excluded.
- The Power BI and Tableau definitions were not executed in those applications.
