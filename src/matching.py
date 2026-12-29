"""Pair cats in care on an event morning with similar cats in care on normal days.

Nothing here reads what happened to a cat afterwards, except to know it was still in care.
"""

import csv
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parent.parent

MIN_AGE = 56                          # 8 weeks
AGE_EDGES = [MIN_AGE, 112, 365]       # 8 to 15 weeks, 16 weeks to 1 year, over 1 year
WAIT_EDGES = [0, 8, 31, 61]           # 0 to 7, 8 to 30, 31 to 60, over 60 days
WEEKS = range(5, 11)                  # 5 to 10 weeks before or after
FOLLOW_UP = 30
NO_MATCH = 1e6


@dataclass(frozen=True)
class Event:
    name: str
    start: date
    end: date
    use: str = "main"

    @property
    def length(self):
        return (self.end - self.start).days + 1


def load_events(path=ROOT / "data" / "events.csv"):
    with open(path, encoding="utf-8") as f:
        return [Event(r["event"], date.fromisoformat(r["start_date"]), date.fromisoformat(r["end_date"]), r["use"])
                for r in csv.DictReader(f)]


def is_clear(day, events, before=0, after=FOLLOW_UP):
    """True if no known waiver or spike falls between `before` days earlier and `after` days later."""
    return all(e.end < day - timedelta(before) or e.start > day + timedelta(after) for e in events)


def comparison_days(start, events, only_before=False):
    signs = (-1,) if only_before else (-1, 1)
    days = [start + timedelta(weeks=s * w) for s in signs for w in WEEKS]
    return sorted(d for d in days if is_clear(d, events))


def load_cats(con):
    """Cat stays with a known outcome, dates as pandas timestamps."""
    return con.execute("""
        SELECT animal_id, intake_date, date_of_birth, arrival, outcome_date, adopted, next_intake_date
        FROM stays WHERE species = 'cat' AND has_outcome
        ORDER BY animal_id, intake_at
    """).df()


def in_care(cats, day):
    """Cats 8 weeks or older already in care on the morning of `day`."""
    d = pd.Timestamp(day)
    here = cats[(cats.intake_date < d) & (cats.outcome_date >= d)]
    out = here.assign(day=d,
                      age=(d - here.date_of_birth).dt.days,
                      wait=(d - here.intake_date).dt.days,
                      cats_in_care=len(here))
    out = out[out.age >= MIN_AGE]
    return out.assign(age_group=np.digitize(out.age, AGE_EDGES),
                      wait_group=np.digitize(out.wait, WAIT_EDGES)).reset_index(drop=True)


def pair(treated, pool, exact=("age_group", "wait_group", "arrival"), once_per="cat"):
    """Pair one to one, closest on days waiting and then on age. Returns row positions.

    The same cat can be in care on several comparison days.
    once_per="cat": it is one candidate, on whichever of those days is closest (the original rule).
    once_per="day": it is a separate candidate on each day (the corrected rule, see PLAN.md).
    An event cat is never its own match.
    """
    if treated.empty or pool.empty:
        return np.array([], int), np.array([], int)
    # Age only breaks ties: all age gaps together add up to less than one day of waiting.
    distance = (np.abs(treated.wait.to_numpy()[:, None] - pool.wait.to_numpy()[None, :])
                + 1e-7 * np.abs(treated.age.to_numpy()[:, None] - pool.age.to_numpy()[None, :]))
    allowed = treated.animal_id.to_numpy()[:, None] != pool.animal_id.to_numpy()[None, :]
    for column in exact:
        allowed &= treated[column].to_numpy()[:, None] == pool[column].to_numpy()[None, :]
    distance = np.where(allowed, distance, NO_MATCH)

    cat = pd.factorize(pool.animal_id)[0] if once_per == "cat" else np.arange(len(pool))
    order = np.argsort(cat, kind="stable")
    starts = np.r_[0, np.flatnonzero(np.diff(cat[order])) + 1]
    best = np.minimum.reduceat(distance[:, order], starts, axis=1)
    rows, cols = linear_sum_assignment(best)
    keep = best[rows, cols] < NO_MATCH
    rows, cols = rows[keep], cols[keep]
    ends = np.r_[starts[1:], len(order)]
    picked = [order[starts[c]:ends[c]][np.argmin(distance[r, order[starts[c]:ends[c]]])]
              for r, c in zip(rows, cols)]
    return rows, np.array(picked, int)


def similar_days(cats, start, days, within=0.30):
    """Comparison days when the shelter held within 30% as many cats as on the event morning."""
    def count(day):
        d = pd.Timestamp(day)
        return ((cats.intake_date < d) & (cats.outcome_date >= d)).sum()
    target = count(start)
    return [d for d in days if abs(count(d) / target - 1) <= within]


def match_event(cats, start, events, days=None, only_before=False,
                exact=("age_group", "wait_group", "arrival"), once_per="cat"):
    """Return (event cats, matched pairs, comparison days used) for one event start date."""
    treated = in_care(cats, start)
    if days is None:
        days = comparison_days(start, events, only_before)
    if not days:
        return treated, None, days
    pool = pd.concat([in_care(cats, d) for d in days], ignore_index=True)
    t, c = pair(treated, pool, exact, once_per)
    pairs = treated.iloc[t].reset_index(drop=True).join(
        pool.iloc[c].reset_index(drop=True), lsuffix="_event", rsuffix="_normal")
    return treated, pairs, days


def balance(pairs, columns=("age", "wait", "cats_in_care")):
    """Standardized difference between the two groups. Under 0.1 is balanced."""
    out = {}
    for c in columns:
        a, b = pairs[f"{c}_event"].astype(float), pairs[f"{c}_normal"].astype(float)
        spread = np.sqrt((a.var() + b.var()) / 2)
        out[c] = (a.mean() - b.mean()) / spread if spread else 0.0
    return out
