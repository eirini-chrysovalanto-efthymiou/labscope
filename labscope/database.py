"""Step 2 - Load the clean table into a SQLite star schema and run the SQL analyses."""

import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql"

ROLE = {"Blank": "blank", "Control": "control"}  # every other condition is a "test"


def build_database(tidy, db_path):
    """Create the star schema in a new SQLite file and insert everything in one transaction."""
    db_path = Path(db_path)
    if db_path.exists():
        db_path.unlink()  # always rebuild from the source files
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))

    # Dimension: conditions, Blank first, then Control, then the tests in name order.
    names = sorted(tidy["condition"].unique(), key=lambda n: (n != "Blank", n != "Control", n))
    conditions = [(i, name, ROLE.get(name, "test"), i) for i, name in enumerate(names, start=1)]
    condition_id = {name: i for i, name, _, _ in conditions}

    samples = (tidy[["well", "condition", "replicate"]].drop_duplicates()
               .sort_values("well"))
    sample_rows = [(w, condition_id[c], int(r)) for w, c, r in samples.itertuples(index=False)]

    fact_rows = [
        (row.well, float(row.time_h), _num(row.raw_signal), _num(row.background),
         _num(row.corrected_signal), int(row.is_valid), row.flag_reason)
        for row in tidy.itertuples(index=False)
    ]

    with conn:  # transaction: all rows are saved, or none
        conn.executemany("INSERT INTO DimCondition VALUES (?, ?, ?, ?)", conditions)
        conn.executemany("INSERT INTO DimSample VALUES (?, ?, ?)", sample_rows)
        conn.executemany("INSERT INTO FactMeasurement VALUES (?, ?, ?, ?, ?, ?, ?)", fact_rows)
    return conn


def _num(value):
    """pandas NaN -> SQL NULL, otherwise a rounded float."""
    return None if pd.isna(value) else round(float(value), 3)


def run_query(conn, name):
    """Run one file from sql/ and return the result as a DataFrame."""
    query = (SQL_DIR / name).read_text(encoding="utf-8")
    return pd.read_sql_query(query, conn)


def export_for_bi(conn, out_dir):
    """Write the star-schema tables as CSV files for Power BI and Tableau."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for table in ("DimCondition", "DimSample", "FactMeasurement"):
        pd.read_sql_query(f"SELECT * FROM {table}", conn).to_csv(out_dir / f"{table}.csv", index=False)
