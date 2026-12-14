"""Step 0 - Create a synthetic instrument export, with deliberate data problems.

The file imitates what a plate reader exports: one row per time point and one
column per well ("wide" format). Five conditions x 3 replicate wells, measured
every hour for 12 hours. The numbers are synthetic: they demonstrate the
workflow, not a real experiment.

Problems planted on purpose, so the cleaning step has real work to do:
  * one time point exported twice (duplicate row)
  * one empty cell (missing value)
  * one "OVER" cell (the instrument's saturation marker, not a number)
  * one negative reading (physically impossible)
  * one spike in one replicate (an outlier)
  * condition names typed inconsistently in the plate map
"""

import csv
import math
import random
from pathlib import Path

SEED = 42
HOURS = range(0, 13)  # 0, 1, ..., 12 h
BACKGROUND = 100.0    # instrument signal with no sample (arbitrary units)

# Plate layout: well row -> (condition name as typed in the plate map, final signal)
# The names are deliberately messy; cleaning has to normalise them.
LAYOUT = {
    "A": ("BLANK", 0),          # background wells: no sample
    "B": (" Control", 1000),    # reference condition
    "C": ("condition a", 1500),
    "D": ("Condition B ", 1000),  # designed to have NO real effect vs Control
    "E": ("Condition C", 2200),
}
REPLICATES = (1, 2, 3)


def signal(plateau, hour, rng):
    """Background + an S-shaped rise towards the plateau, with noise."""
    rise = plateau / (1 + math.exp(-0.8 * (hour - 6)))  # logistic curve
    value = BACKGROUND + rise
    return round(value * rng.gauss(1, 0.03) + rng.gauss(0, 3), 1)


def main(out_dir=Path(__file__).resolve().parent.parent / "data"):
    rng = random.Random(SEED)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    wells = [f"{row}{rep}" for row in LAYOUT for rep in REPLICATES]

    # Each replicate well gets its own small, constant offset (real wells differ a bit).
    well_factor = {well: rng.gauss(1, 0.04) for well in wells}

    rows = []
    for hour in HOURS:
        row = {"Time": f"{hour:02d}:00:00"}
        for well in wells:
            plateau = LAYOUT[well[0]][1] * well_factor[well]
            row[well] = signal(plateau, hour, rng)
        rows.append(row)

    # --- plant the data problems -------------------------------------------
    rows[3]["D1"] = ""             # missing value at 03:00
    rows[2]["C1"] = -12.0          # negative reading at 02:00
    rows[11]["E2"] = "OVER"        # saturation marker at 11:00
    rows[6]["D3"] = round(rows[6]["D3"] * 3, 1)  # spike (outlier) at 06:00
    rows.insert(6, dict(rows[5]))  # 05:00 exported twice

    with (out_dir / "plate_reader_export.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["Time", *wells])
        writer.writeheader()
        writer.writerows(rows)

    with (out_dir / "plate_map.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["well", "condition", "replicate"])
        for well in wells:
            writer.writerow([well, LAYOUT[well[0]][0], int(well[1])])

    print(f"Wrote {len(rows)} rows x {len(wells)} wells to {out_dir}")


if __name__ == "__main__":
    main()
