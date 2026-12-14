"""Step 3 - Statistics with pandas and SciPy: mean, standard deviation, t-test."""

import pandas as pd
from scipy import stats

ALPHA = 0.05  # significance level


def summary_by_time(tidy):
    """Mean, standard deviation (SD), standard error (SEM) and n per condition and hour."""
    valid = tidy[tidy["is_valid"] & (tidy["condition"] != "Blank")]
    table = (valid.groupby(["condition", "time_h"])["corrected_signal"]
             .agg(n="count", mean="mean", sd="std")   # std uses n-1 (sample SD)
             .reset_index())
    table["sem"] = table["sd"] / table["n"] ** 0.5
    return table


def compare_with_control(tidy, time_h=None):
    """Welch t-test of every test condition against Control at one time point.

    Welch's version does not assume equal variances, which is the safer choice
    with only 3 replicates per group.
    """
    valid = tidy[tidy["is_valid"]]
    if time_h is None:
        time_h = valid["time_h"].max()
    at_time = valid[valid["time_h"] == time_h]
    control = at_time.loc[at_time["condition"] == "Control", "corrected_signal"]

    rows = []
    for condition in sorted(set(at_time["condition"]) - {"Control", "Blank"}):
        group = at_time.loc[at_time["condition"] == condition, "corrected_signal"]
        result = stats.ttest_ind(group, control, equal_var=False)
        rows.append({
            "condition": condition,
            "time_h": time_h,
            "n": len(group),
            "mean": group.mean(),
            "control_mean": control.mean(),
            "difference": group.mean() - control.mean(),
            "t": result.statistic,
            "p_value": result.pvalue,
            "significant": bool(result.pvalue < ALPHA),
        })
    return pd.DataFrame(rows)
