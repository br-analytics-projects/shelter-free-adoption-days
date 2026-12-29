"""Compare adoption between matched event cats and normal-day cats, then test the result.

Every step runs under two versions of one matching rule (see the December 29 notes in PLAN.md):
  corrected  a cat in care on several comparison days is a candidate on each of them
  original   each comparison cat is used once per event, which favors cats adopted quickly

Run: python src/results.py      (needs data/shelter.duckdb from src/build_stays.py, takes about 10 minutes)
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
GAPS = [f"{k}_gap" for k in MEASURES]
RULES = {"corrected": "day", "original": "cat"}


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


def shape(event_row):
    """What an ordinary day must share with an event: weekday, length and number of comparison days."""
    return event_row.start.weekday(), event_row.length, min(event_row.comparison_days, MIN_DAYS)


def run_placebo(cats, events, main, once_per):
    """Every ordinary day, once for each event shape.

    A few events have fewer than 6 usable comparison days, which makes their result noisier.
    Their ordinary days get the same small number, picked at random, so the test is fair.
    """
    rng, rows = np.random.default_rng(SEED), []
    for weekday, length, days_used in sorted({shape(r) for r in main.itertuples()}):
        for day, comps in placebo_dates(events, weekday):
            if days_used < MIN_DAYS:
                comps = sorted(rng.choice(np.array(comps, dtype=object), days_used, replace=False))
            row, _ = run_day(cats, day, length, events, days=comps, once_per=once_per)
            if row:
                rows.append({"weekday": weekday, "length": length, "days_used": days_used, **row})
    return pd.DataFrame(rows)


def draw_placebo(main, placebo, draws=DRAWS, seed=SEED):
    """Combined result of one random ordinary day per event, repeated many times."""
    rng = np.random.default_rng(seed)
    total = np.zeros((draws, len(GAPS)))
    for r in main.itertuples():
        weekday, length, days_used = shape(r)
        same = placebo[(placebo.weekday == weekday) & (placebo.length == length)
                       & (placebo.days_used == days_used)][GAPS].to_numpy()
        total += r.pairs * same[rng.integers(len(same), size=draws)]
    return pd.DataFrame(total / main.pairs.sum(), columns=GAPS)


def against_placebo(main, placebo):
    """The combined gap for each measure beside the middle 95% of ordinary days."""
    draws, rows = draw_placebo(main, placebo), []
    for k in MEASURES:
        d, real = draws[f"{k}_gap"], combine(main, k)
        low, high = np.percentile(d, [2.5, 97.5])
        rows.append({"measure": k, "event": np.average(main[f"{k}_event"], weights=main.pairs),
                     "normal": np.average(main[f"{k}_normal"], weights=main.pairs),
                     "gap": real, "placebo_middle": d.median(), "placebo_low": low, "placebo_high": high,
                     "outside_placebo": not low <= real <= high,
                     "share_of_draws_this_high": (d >= real).mean()})
    return pd.DataFrame(rows)


def allow_for_crowding(main, placebo):
    """Remove the part of each gap that goes with being more crowded than the comparison days.

    The size of that link comes from ordinary days only.
    """
    main, placebo = main.copy(), placebo.copy()
    for g in GAPS:
        slope = np.polyfit(placebo.crowding, placebo[g], 1)[0]
        main[g] -= slope * main.crowding
        placebo[g] -= slope * placebo.crowding
    return main, placebo


def repeat_tests(cats, events, main, placebo, once_per):
    """The day 30 result under other reasonable choices, each beside ordinary days."""
    when = pd.to_datetime(placebo.start)
    versions = [("Main result", "plan", main, placebo)]
    for name, options in {
        "Add the 5 events with uncertain dates": {"uses": ("main", "sensitivity")},
        "Looser matching": {"exact": ("age_group", "wait_group")},
        "Comparison days from before the event only": {"only_before": True},
        "Comparison days within 30% of the event's cat count": {"similar_crowding": True},
    }.items():
        rows, _ = run_events(cats, events, once_per=once_per, **options)
        versions.append((name, "plan", rows, None))
    versions.append(("Allow for crowding", "plan", *allow_for_crowding(main, placebo)))
    # Decided with the complete event list, before running it.
    followed = {e.name for e in events if any(o.start > e.end and (o.start - e.start).days <= m.FOLLOW_UP
                                              for o in events)}
    versions += [
        ("Only events with at least 6 comparison days", "plan", main[main.comparison_days >= MIN_DAYS], placebo),
        ("Only events with no other waiver in the next 30 days", "plan", main[~main.event.isin(followed)], placebo),
    ]
    # Not in the plan. Added after seeing the results, to try to break them.
    versions += [
        ("Ordinary days from April to September only", "added later", main, placebo[when.dt.month.between(4, 9)]),
        ("No ordinary days from the pandemic (January 2020 to June 2021)", "added later", main,
         placebo[~when.between("2020-01-15", "2021-06-30")]),
        ("Without KittyPalooza 2014 and 2015", "added later",
         main[~main.event.isin(["KittyPalooza 2014", "KittyPalooza 2015"])], placebo),
        *[(f"Without {e}", "added later", main[main.event != e], placebo) for e in main.event],
    ]
    out = []
    for name, source, rows, p in versions:
        row = {"version": name, "source": source, "events": len(rows), "pairs": rows.pairs.sum(),
               **{g: np.average(rows[g], weights=rows.pairs) for g in GAPS}}
        if p is not None:
            day_30 = against_placebo(rows, p).iloc[2]
            row |= {"placebo_low": day_30.placebo_low, "placebo_high": day_30.placebo_high,
                    "outside_placebo": day_30.outside_placebo}
        out.append(row)
    return pd.DataFrame(out)


def adoption_curve(pairs, last_day=30):
    """Share adopted by each day after the start, for both groups, by event and combined."""
    rows = []
    for name, p in [(f"All {pairs.event.nunique()} events", pairs), *pairs.groupby("event", sort=False)]:
        for side in ("event", "normal"):
            days = (p[f"outcome_date_{side}"] - p[f"day_{side}"]).dt.days.where(p[f"adopted_{side}"].astype(bool))
            rows += [{"event": name, "group": f"{side} day", "day": d, "pairs": len(p),
                      "share_adopted": 100 * (days <= d).mean()} for d in range(last_day + 1)]
    return pd.DataFrame(rows)


def main():
    con = duckdb.connect(str(ROOT / "data" / "shelter.duckdb"), read_only=True)
    cats, events = m.load_cats(con), m.load_events()
    tables = {"events": [], "combined": [], "placebo_days": [], "repeats": []}
    for rule, once_per in RULES.items():
        rows, pairs = run_events(cats, events, once_per=once_per)
        placebo = run_placebo(cats, events, rows, once_per)
        tables["events"].append(rows.assign(rule=rule))
        tables["placebo_days"].append(placebo.assign(rule=rule))
        tables["combined"].append(against_placebo(rows, placebo).assign(rule=rule))
        tables["repeats"].append(repeat_tests(cats, events, rows, placebo, once_per).assign(rule=rule))
        if rule == "corrected":
            curve = adoption_curve(pairs)
    OUT.mkdir(exist_ok=True)
    tables = {k: pd.concat(v, ignore_index=True) for k, v in tables.items()} | {"adoption_curve": curve}
    for name, table in tables.items():
        table.to_csv(OUT / f"{name}.csv", index=False, float_format="%.4f", lineterminator="\n")
    return tables


if __name__ == "__main__":
    pd.set_option("display.width", 250, "display.max_columns", 50, "display.precision", 1)
    t = main()
    print(t["combined"].to_string(index=False))
    print(t["repeats"].drop(columns=["source"]).to_string(index=False))
