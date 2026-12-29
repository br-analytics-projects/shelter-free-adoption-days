"""Share adopted on every day from 0 to 30, beside what ordinary days produce.

Feeds the interactive chart on berniceramirez.com. Uses the corrected matching rule and the same
random draws as src/results.py, so days 7 and 30 match results/combined.csv.
Run: python src/daily_ranges.py      (needs data/shelter.duckdb, takes about 2 minutes)
Writes results/daily_ranges.csv.
"""

import duckdb
import numpy as np
import pandas as pd

import matching as m
import results as r

DAYS = np.arange(31)


def shares(pairs):
    """Share adopted by each day, in percent, for event cats and normal-day cats."""
    out = []
    for side in ("event", "normal"):
        days = (pairs[f"outcome_date_{side}"] - pairs[f"day_{side}"]).dt.days.to_numpy()
        adopted = pairs[f"adopted_{side}"].to_numpy(bool)
        out.append(np.array([100 * (adopted & (days <= d)).mean() for d in DAYS]))
    return out


def ordinary_days(cats, events, main):
    """The gap on every ordinary day, for each event shape. Same days and choices as run_placebo."""
    rng, gaps = np.random.default_rng(r.SEED), {}
    for shape in sorted({r.shape(row) for row in main.itertuples()}):
        weekday, length, days_used = shape
        gaps[shape] = []
        for day, comps in r.placebo_dates(events, weekday):
            if days_used < r.MIN_DAYS:
                comps = sorted(rng.choice(np.array(comps, dtype=object), days_used, replace=False))
            row, pairs = r.run_day(cats, day, length, events, days=comps, once_per="day")
            if row:
                event, normal = shares(pairs)
                gaps[shape].append(event - normal)
        gaps[shape] = np.array(gaps[shape])
    return gaps


def table(name, pairs, event, normal, ordinary):
    low, high = np.percentile(ordinary, [2.5, 97.5], axis=0)
    return pd.DataFrame({"event": name, "day": DAYS, "pairs": pairs, "free_event": event, "normal_day": normal,
                         "gap": event - normal, "ordinary_low": low, "ordinary_high": high})


def main():
    con = duckdb.connect(str(r.ROOT / "data" / "shelter.duckdb"), read_only=True)
    cats, events = m.load_cats(con), m.load_events()
    main_rows, pairs = r.run_events(cats, events, once_per="day")
    gaps = ordinary_days(cats, events, main_rows)

    rng, total = np.random.default_rng(r.SEED), 0
    for row in main_rows.itertuples():
        same = gaps[r.shape(row)]
        total = total + row.pairs * same[rng.integers(len(same), size=r.DRAWS)]
    tables = [table(f"All {len(main_rows)} events", len(pairs), *shares(pairs), total / main_rows.pairs.sum())]
    for row in main_rows.itertuples():
        tables.append(table(row.event, row.pairs, *shares(pairs[pairs.event == row.event]), gaps[r.shape(row)]))
    pd.concat(tables).to_csv(r.OUT / "daily_ranges.csv", index=False, float_format="%.4f", lineterminator="\n")


if __name__ == "__main__":
    main()
