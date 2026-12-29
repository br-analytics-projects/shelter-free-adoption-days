"""Compare adoption between matched event cats and normal-day cats, then test the result.

Run: python src/results.py      (needs data/shelter.duckdb from src/build_stays.py)
Writes one CSV per table to results/.
"""

from datetime import date, timedelta
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

import matching as m

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results"
FIRST_PLACEBO, LAST_PLACEBO = date(2014, 3, 12), date(2023, 4, 30)
MIN_DAYS = 6
DRAWS = 10_000
SEED = 20261229
MEASURES = ["event_end", "day_7", "day_30"]


def add_results(pairs, length):
    """Add adopted by event end, day 7 and day 30, and returned within 90 days, to both sides."""
    p = pairs.copy()
    for side in ("event", "normal"):
        days = (p[f"outcome_date_{side}"] - p[f"day_{side}"]).dt.days
        adopted = p[f"adopted_{side}"].astype(bool)
        p[f"event_end_{side}"] = adopted & (days <= length - 1)
        p[f"day_7_{side}"] = adopted & (days <= 7)
        p[f"day_30_{side}"] = adopted & (days <= 30)
        gone = (p[f"next_intake_date_{side}"] - p[f"outcome_date_{side}"]).dt.days
        p[f"returned_{side}"] = p[f"day_30_{side}"] & (gone <= 90)
    return p


def summarize(p):
    """Share adopted in each group and the gap in points, with a 95% range for matched pairs."""
    row = {"pairs": len(p)}
    for k in MEASURES:
        a, b = p[f"{k}_event"].astype(float), p[f"{k}_normal"].astype(float)
        gap = a - b
        margin = 1.96 * gap.std(ddof=1) / np.sqrt(len(p))
        row |= {f"{k}_event": 100 * a.mean(), f"{k}_normal": 100 * b.mean(), f"{k}_gap": 100 * gap.mean(),
                f"{k}_low": 100 * (gap.mean() - margin), f"{k}_high": 100 * (gap.mean() + margin)}
    for side in ("event", "normal"):
        row[f"adopted_30_{side}"] = int(p[f"day_30_{side}"].sum())
        row[f"returned_90_{side}"] = int(p[f"returned_{side}"].sum())
    return row


def run_day(cats, start, length, events, days=None, **options):
    treated, pairs, used = m.match_event(cats, start, events, days=days, **options)
    if pairs is None or pairs.empty:
        return None, None
    p = add_results(pairs, length)
    b = m.balance(p, ("age", "wait"))
    crowd_event, crowd_normal = p.cats_in_care_event.mean(), p.cats_in_care_normal.mean()
    row = {"start": start, "event_cats": len(treated), "comparison_days": len(used), **summarize(p),
           "balance_age": b["age"], "balance_wait": b["wait"], "in_care_event": crowd_event,
           "in_care_normal": crowd_normal, "crowding": np.log(crowd_event / crowd_normal)}
    return row, p


def combine(rows, measure):
    return np.average(rows[f"{measure}_gap"], weights=rows["pairs"])


def run_events(cats, events, uses=("main",), similar_crowding=False, **options):
    rows, all_pairs = [], []
    for e in events:
        if e.use not in uses:
            continue
        days = None
        if similar_crowding:
            days = m.similar_days(cats, e.start, m.comparison_days(e.start, events))
        row, p = run_day(cats, e.start, e.length, events, days=days, **options)
        if row is None:
            continue
        rows.append({"event": e.name, "use": e.use, "length": e.length, **row})
        all_pairs.append(p.assign(event=e.name))
    return pd.DataFrame(rows), pd.concat(all_pairs, ignore_index=True)


def placebo_dates(events, weekday):
    day = FIRST_PLACEBO
    while day <= LAST_PLACEBO:
        if day.weekday() == weekday and m.is_clear(day, events, before=30, after=30):
            comps = [d for d in m.comparison_days(day, events) if d >= date(2014, 1, 1)]
            if len(comps) >= MIN_DAYS:
                yield day, comps
        day += timedelta(days=1)


def run_placebo(cats, events, main):
    """Every ordinary day, once for each event weekday and length."""
    rows = []
    for weekday, length in sorted({(r.start.weekday(), r.length) for r in main.itertuples()}):
        for day, comps in placebo_dates(events, weekday):
            row, _ = run_day(cats, day, length, events, days=comps)
            rows.append({"weekday": weekday, "length": length, **row})
    return pd.DataFrame(rows)


def draw_placebo(main, placebo, columns, draws=DRAWS, seed=SEED):
    """Combined result of one random ordinary day per event, repeated many times."""
    rng = np.random.default_rng(seed)
    total = np.zeros((draws, len(columns)))
    for r in main.itertuples():
        same = placebo[(placebo.weekday == r.start.weekday()) & (placebo.length == r.length)][columns].to_numpy()
        total += r.pairs * same[rng.integers(len(same), size=draws)]
    return pd.DataFrame(total / main.pairs.sum(), columns=columns)


def main():
    con = duckdb.connect(str(ROOT / "data" / "shelter.duckdb"), read_only=True)
    cats, events = m.load_cats(con), m.load_events()
    OUT.mkdir(exist_ok=True)

    main_rows, pairs = run_events(cats, events)
    placebo = run_placebo(cats, events, main_rows)
    gaps = [f"{k}_gap" for k in MEASURES]
    draws = draw_placebo(main_rows, placebo, gaps)
    combined = []
    for k in MEASURES:
        d, real = draws[f"{k}_gap"], combine(main_rows, k)
        low, high = np.percentile(d, [2.5, 97.5])
        combined.append({"measure": k, "event": np.average(main_rows[f"{k}_event"], weights=main_rows.pairs),
                         "normal": np.average(main_rows[f"{k}_normal"], weights=main_rows.pairs),
                         "gap": real, "placebo_middle": d.median(), "placebo_low": low, "placebo_high": high,
                         "outside_placebo": not low <= real <= high,
                         "draws_at_least_this_high": (d >= real).mean()})
    combined = pd.DataFrame(combined)

    repeats = []
    for name, options in {
        "Main result": {},
        "Add the 3 events with uncertain dates": {"uses": ("main", "sensitivity")},
        "Looser matching": {"exact": ("age_group", "wait_group")},
        "Comparison days from before the event only": {"only_before": True},
        "Comparison days within 30% of the event's cat count": {"similar_crowding": True},
    }.items():
        rows, _ = run_events(cats, events, **options)
        repeats.append({"version": name, "events": len(rows), "pairs": rows.pairs.sum(),
                        **{f"{k}_gap": combine(rows, k) for k in MEASURES}})
    repeats = pd.DataFrame(repeats)

    for name, table in {"events": main_rows, "combined": combined, "placebo_days": placebo,
                        "repeats": repeats}.items():
        table.to_csv(OUT / f"{name}.csv", index=False, float_format="%.4f", lineterminator="\n")
    return main_rows, pairs, placebo, draws, combined, repeats


if __name__ == "__main__":
    pd.set_option("display.width", 250, "display.max_columns", 50, "display.precision", 1)
    main_rows, _, placebo, _, combined, repeats = main()
    print(main_rows[["event", "event_cats", "pairs", *[f"{k}_gap" for k in MEASURES],
                     "day_30_low", "day_30_high"]].to_string(index=False))
    print(combined.to_string(index=False))
    print(repeats.to_string(index=False))
    print(placebo.groupby(["weekday", "length"]).size())
