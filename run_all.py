#!/usr/bin/env python3
"""LabScope - run the whole pipeline with one command:  python run_all.py

raw instrument CSV -> pandas cleaning -> SQLite star schema -> SQL analysis
-> statistics (SciPy) -> charts (matplotlib) -> CSV files for Power BI / Tableau
"""

import json
from pathlib import Path

from labscope import charts, generate
from labscope.clean import clean, load_raw
from labscope.database import build_database, export_for_bi, run_query
from labscope.stats import compare_with_control, summary_by_time

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "output"
QUERIES = ["01_summary_by_time.sql", "02_final_ranking.sql", "03_fold_change.sql",
           "04_fastest_hour.sql", "05_data_quality.sql"]


def main():
    # 0. Synthetic raw data (fixed seed, so every run gives the same numbers)
    generate.main(DATA)

    # 1. Clean with pandas
    raw, plate_map = load_raw(DATA / "plate_reader_export.csv", DATA / "plate_map.csv")
    tidy, audit = clean(raw, plate_map)
    OUT.mkdir(exist_ok=True)
    tidy.to_csv(OUT / "clean_measurements.csv", index=False)
    print("Cleaning audit:", audit)

    # 2. SQLite star schema + SQL analysis
    conn = build_database(tidy, OUT / "labscope.sqlite")
    (OUT / "sql_results").mkdir(exist_ok=True)
    results = {}
    for name in QUERIES:
        results[name] = run_query(conn, name)
        results[name].to_csv(OUT / "sql_results" / name.replace(".sql", ".csv"), index=False)
    print("\nRanking at the last hour (SQL):\n", results["02_final_ranking.sql"].to_string(index=False))
    print("\nFold change vs Control (SQL):\n", results["03_fold_change.sql"].to_string(index=False))

    # 3. Statistics with pandas / SciPy
    summary = summary_by_time(tidy)
    tests = compare_with_control(tidy)
    (OUT / "stats").mkdir(exist_ok=True)
    summary.round(3).to_csv(OUT / "stats" / "summary_by_time.csv", index=False)
    tests.round(6).to_csv(OUT / "stats" / "t_tests.csv", index=False)
    print("\nWelch t-test vs Control:\n", tests[["condition", "mean", "control_mean", "p_value",
                                                 "significant"]].round(4).to_string(index=False))

    # Cross-check: SQL and pandas must give the same means (to 0.1)
    sql_means = results["01_summary_by_time.sql"].set_index(["condition_name", "time_h"])["mean_signal"]
    py_means = summary.set_index(["condition", "time_h"])["mean"].round(1)
    mismatches = (sql_means.sort_index().values != py_means.sort_index().values).sum()
    if mismatches:
        raise SystemExit(f"SQL and pandas disagree on {mismatches} means")
    print(f"\nCross-check passed: SQL and pandas agree on all {len(py_means)} means.")

    # 4. Charts
    charts.time_course(summary, OUT / "charts" / "1_time_course.png")
    charts.final_bars(tests, summary, OUT / "charts" / "2_final_vs_control.png")
    charts.quality_check(tidy, OUT / "charts" / "3_quality_check.png")

    # 5. Files for Power BI and Tableau (same star schema)
    export_for_bi(conn, OUT / "bi")
    conn.close()

    # 6. Reference numbers that the dashboards must reproduce
    last = summary["time_h"].max()
    final = summary[summary["time_h"] == last].set_index("condition")
    reference = {
        "dataset": "Synthetic demonstration data (not a real experiment)",
        "audit": audit,
        "last_hour": float(last),
        "final_mean_signal": final["mean"].round(1).to_dict(),
        "final_sd": final["sd"].round(1).to_dict(),
        "p_values_vs_control": tests.set_index("condition")["p_value"].round(6).to_dict(),
    }
    (OUT / "reference_values.json").write_text(json.dumps(reference, indent=2) + "\n", encoding="utf-8")
    print("All outputs written to", OUT)


if __name__ == "__main__":
    main()
