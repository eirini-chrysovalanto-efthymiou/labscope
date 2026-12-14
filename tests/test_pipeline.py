"""Automated checks: python -m unittest discover -s tests -v"""

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from labscope import generate  # noqa: E402
from labscope.clean import clean, load_raw  # noqa: E402
from labscope.database import build_database, run_query  # noqa: E402
from labscope.stats import compare_with_control, summary_by_time  # noqa: E402


class PipelineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        tmp = Path(cls.tmp.name)
        generate.main(tmp)
        raw, plate_map = load_raw(tmp / "plate_reader_export.csv", tmp / "plate_map.csv")
        cls.tidy, cls.audit = clean(raw, plate_map)
        cls.conn = build_database(cls.tidy, tmp / "test.sqlite")

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()
        cls.tmp.cleanup()

    def test_every_planted_problem_is_caught(self):
        expected = {"duplicate_rows_removed": 1, "missing": 1, "saturated": 1,
                    "negative": 1, "outlier": 1, "valid_points": 191, "cells": 195}
        for key, value in expected.items():
            self.assertEqual(self.audit[key], value, key)

    def test_condition_names_are_normalised(self):
        self.assertEqual(set(self.tidy["condition"]),
                         {"Blank", "Control", "Condition A", "Condition B", "Condition C"})

    def test_background_is_removed(self):
        blanks = self.tidy[(self.tidy["condition"] == "Blank") & self.tidy["is_valid"]]
        per_hour = blanks.groupby("time_h")["corrected_signal"].mean()
        self.assertTrue((per_hour.abs() < 1e-9).all())

    def test_excluded_points_keep_their_reason(self):
        excluded = self.tidy[~self.tidy["is_valid"]]
        self.assertTrue((excluded["flag_reason"] != "").all())

    def test_sql_and_pandas_agree(self):
        sql = run_query(self.conn, "01_summary_by_time.sql")
        py = summary_by_time(self.tidy)
        merged = sql.merge(py, left_on=["condition_name", "time_h"], right_on=["condition", "time_h"])
        self.assertEqual(len(merged), len(py))
        self.assertTrue(((merged["mean_signal"] - merged["mean"]).abs() <= 0.05).all())

    def test_t_test_verdicts(self):
        verdict = compare_with_control(self.tidy).set_index("condition")["significant"]
        self.assertTrue(verdict["Condition A"])
        self.assertFalse(verdict["Condition B"])  # designed to have no real effect
        self.assertTrue(verdict["Condition C"])

    def test_database_rejects_inconsistent_rows(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO FactMeasurement VALUES ('B1', 99, 1, 1, NULL, 1, '')")


if __name__ == "__main__":
    unittest.main()
