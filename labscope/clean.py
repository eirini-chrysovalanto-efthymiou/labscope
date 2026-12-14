"""Step 1 - Clean the raw export with pandas and keep an audit of every decision.

Nothing is deleted silently: a bad value stays in the table with a reason in
`flag_reason`, and only rows with `is_valid == True` are used in the analysis.
"""

import pandas as pd

BLANK = "Blank"
OUTLIER_RELATIVE = 0.5   # 50 % away from the replicate median ...
OUTLIER_ABSOLUTE = 50.0  # ... and at least 50 signal units away


def load_raw(export_path, plate_map_path):
    # dtype=str: read every cell as text first, so "OVER" or "" cannot break the import.
    raw = pd.read_csv(export_path, dtype=str, keep_default_na=False)
    plate_map = pd.read_csv(plate_map_path, dtype={"well": str, "condition": str})
    return raw, plate_map


def clean(raw, plate_map):
    """Return (tidy measurements table, audit dictionary)."""
    audit = {"raw_rows": len(raw)}

    # 1. Duplicate rows: identical rows are an export glitch, so keep one copy.
    data = raw.drop_duplicates()
    audit["duplicate_rows_removed"] = len(raw) - len(data)
    if data["Time"].duplicated().any():
        raise ValueError("The same time point appears twice with different values")

    # 2. Wide -> long: one row per (time, well) instead of one column per well.
    long = data.melt(id_vars="Time", var_name="well", value_name="raw_text")
    long["time_h"] = pd.to_timedelta(long["Time"]).dt.total_seconds() / 3600
    long["raw_signal"] = pd.to_numeric(long["raw_text"], errors="coerce")  # text -> NaN
    audit["cells"] = len(long)

    # 3. Flag problems (first matching reason wins).
    text = long["raw_text"].str.strip()
    long["flag_reason"] = ""
    long.loc[text == "", "flag_reason"] = "missing"
    long.loc[text.str.upper() == "OVER", "flag_reason"] = "saturated"
    long.loc[(long["flag_reason"] == "") & long["raw_signal"].isna(), "flag_reason"] = "not_a_number"
    long.loc[(long["flag_reason"] == "") & (long["raw_signal"] < 0), "flag_reason"] = "negative"

    # 4. Plate map: tidy the hand-typed names ("condition a " -> "Condition A").
    plate_map = plate_map.copy()
    plate_map["well"] = plate_map["well"].str.strip().str.upper()
    plate_map["condition"] = plate_map["condition"].str.strip().str.title()
    if plate_map["well"].duplicated().any():
        raise ValueError("A well appears twice in the plate map")

    # 5. Attach condition and replicate to each measurement (like a SQL LEFT JOIN).
    long = long.merge(plate_map, on="well", how="left", validate="many_to_one", indicator=True)
    if (long["_merge"] != "both").any():
        raise ValueError("Some wells in the export are missing from the plate map")
    long = long.drop(columns="_merge")

    # 6. Background subtraction: the mean of the valid Blank wells at the same time.
    ok = long["flag_reason"] == ""
    background = (long[ok & (long["condition"] == BLANK)]
                  .groupby("time_h")["raw_signal"].mean().rename("background"))
    long = long.join(background, on="time_h")
    long["corrected_signal"] = long["raw_signal"] - long["background"]

    # 7. Outliers: compare each replicate with the median of its replicates.
    #    With 3 replicates the median is the middle value, so one bad well cannot move it.
    samples = ok & (long["condition"] != BLANK)
    median = long[samples].groupby(["condition", "time_h"])["corrected_signal"].transform("median")
    distance = (long.loc[samples, "corrected_signal"] - median).abs()
    is_outlier = (distance > OUTLIER_RELATIVE * median.abs()) & (distance > OUTLIER_ABSOLUTE)
    long.loc[is_outlier[is_outlier].index, "flag_reason"] = "outlier"

    long["is_valid"] = long["flag_reason"] == ""
    for reason in ("missing", "saturated", "not_a_number", "negative", "outlier"):
        audit[reason] = int((long["flag_reason"] == reason).sum())
    audit["valid_points"] = int(long["is_valid"].sum())

    columns = ["well", "condition", "replicate", "time_h", "raw_signal",
               "background", "corrected_signal", "is_valid", "flag_reason"]
    tidy = long[columns].sort_values(["condition", "replicate", "time_h"]).reset_index(drop=True)
    return tidy, audit
