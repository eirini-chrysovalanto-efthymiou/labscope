"""Step 4 - Charts with matplotlib, saved as PNG files."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to files, no window needed
import matplotlib.pyplot as plt

ORDER = ["Control", "Condition A", "Condition B", "Condition C"]
COLORS = {"Control": "#6b7280", "Condition A": "#2563eb",
          "Condition B": "#f59e0b", "Condition C": "#16a34a"}


def time_course(summary, path):
    """Mean +/- SD over time, one line per condition."""
    fig, ax = plt.subplots(figsize=(8, 4.8))
    for condition in ORDER:
        part = summary[summary["condition"] == condition]
        ax.errorbar(part["time_h"], part["mean"], yerr=part["sd"], label=condition,
                    color=COLORS[condition], marker="o", markersize=4, capsize=3)
    ax.set_title("Signal over time (mean ± SD of replicates, background removed)")
    ax.set_xlabel("Time (h)")
    ax.set_ylabel("Corrected signal (a.u.)")
    ax.legend(frameon=False)
    ax.grid(alpha=0.3)
    _save(fig, path)


def final_bars(tests, summary, path):
    """Bar chart at the last hour with SD error bars and the t-test verdict."""
    last = summary["time_h"].max()
    final = summary[summary["time_h"] == last].set_index("condition").loc[ORDER]
    fig, ax = plt.subplots(figsize=(7, 4.8))
    ax.bar(final.index, final["mean"], yerr=final["sd"], capsize=6,
           color=[COLORS[c] for c in final.index])
    verdict = tests.set_index("condition")
    for i, condition in enumerate(final.index):
        if condition in verdict.index:
            p = verdict.loc[condition, "p_value"]
            label = ("p < 0.001" if p < 0.001 else f"p = {p:.3f}") + (" *" if p < 0.05 else " (n.s.)")
            ax.text(i, final.loc[condition, "mean"] + final.loc[condition, "sd"] + 40,
                    label, ha="center", fontsize=9)
    ax.set_title(f"Signal at {last:g} h vs Control (Welch t-test, * = p < 0.05)")
    ax.set_ylabel("Corrected signal (a.u.)")
    ax.set_ylim(0, final["mean"].max() * 1.25)
    ax.grid(axis="y", alpha=0.3)
    _save(fig, path)


def quality_check(tidy, path):
    """Every replicate as a dot; excluded points are marked with a red X."""
    fig, ax = plt.subplots(figsize=(8, 4.8))
    for condition in ORDER:
        part = tidy[(tidy["condition"] == condition) & tidy["is_valid"]]
        ax.scatter(part["time_h"], part["corrected_signal"], s=14,
                   color=COLORS[condition], label=condition, alpha=0.8)
    bad = tidy[~tidy["is_valid"] & tidy["corrected_signal"].notna()]
    ax.scatter(bad["time_h"], bad["corrected_signal"], marker="x", s=80,
               color="#dc2626", label="excluded (" + ", ".join(sorted(set(bad["flag_reason"]))) + ")")
    ax.set_title("All replicates; excluded points in red")
    ax.set_xlabel("Time (h)")
    ax.set_ylabel("Corrected signal (a.u.)")
    ax.legend(frameon=False, fontsize=8)
    ax.grid(alpha=0.3)
    _save(fig, path)


def _save(fig, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
