import sys
from datetime import date
from pathlib import Path

import duckdb
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import build_live
import build_stays
import fetch_data
import matching as m
import results as r


@pytest.fixture(scope="module")
def con(tmp_path_factory):
    return build_stays.build(tmp_path_factory.mktemp("db") / "test.duckdb")


def test_cleaned_data_reproduces_the_published_numbers(con):
    assert [c[0] for c in build_stays.run_checks(con) if not c[3]] == []


def test_one_row_per_stay_and_no_outcome_before_intake(con):
    assert con.execute("SELECT COUNT(*) - COUNT(DISTINCT (animal_id, intake_at)) FROM stays").fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM stays WHERE outcome_at < intake_at").fetchone()[0] == 0


def cats(*rows):
    return pd.DataFrame(rows, columns=["animal_id", "wait", "age"]).assign(age_group=1, wait_group=1, arrival="stray")


def test_pairing_takes_the_closest_and_never_the_same_cat():
    t, c = m.pair(cats(("A", 10, 100)), cats(("A", 10, 100), ("B", 12, 100), ("C", 11, 400)))
    assert list(c) == [2]                       # not itself, and waiting time comes before age


def test_age_breaks_ties():
    _, c = m.pair(cats(("A", 10, 100)), cats(("B", 11, 400), ("C", 9, 120)))
    assert list(c) == [1]


def test_original_rule_uses_a_cat_once_and_corrected_rule_once_per_day():
    event, pool = cats(("A", 10, 100), ("B", 17, 107)), cats(("X", 10, 100), ("X", 17, 107))
    assert len(m.pair(event, pool, once_per="cat")[0]) == 1
    assert len(m.pair(event, pool, once_per="day")[0]) == 2


def test_groups_must_match_exactly():
    assert len(m.pair(cats(("A", 10, 100)), cats(("B", 10, 100)).assign(arrival="other"))[0]) == 0


def test_comparison_days_avoid_every_waiver():
    events = m.load_events()
    for e in events:
        if e.use != "block":
            days = m.comparison_days(e.start, events)
            assert 1 <= len(days) <= 12
            assert all(d.weekday() == e.start.weekday() for d in days)
            assert all(m.is_clear(d, events) for d in days)


def test_july_2014_pairs_are_balanced_and_measured_from_the_right_day(con):
    data, events = m.load_cats(con), m.load_events()
    row, p = r.run_day(data, date(2014, 7, 12), 2, events, once_per="day")
    assert row["event_cats"] == 501
    assert abs(row["balance_age"]) < 0.1 and abs(row["balance_wait"]) < 0.1
    assert (p.intake_date_normal < p.day_normal).all() and (p.outcome_date_normal >= p.day_normal).all()
    assert (p.event_end_event <= p.day_7_event).all() and (p.day_7_event <= p.day_30_event).all()


def test_live_tables(tmp_path):
    i = [{"id": "1", "source_date": "2026-01-01T09:00:00.000", "animal_id": "1", "type": "Cat"},
         {"id": "2", "source_date": "2026-01-01T09:00:00.000", "animal_id": "2", "type": "Kitten"},
         {"id": "3", "source_date": "2026-02-01T09:00:00.000", "animal_id": "1", "type": "Cat"},
         {"id": "4", "source_date": "2026-01-01T09:00:00.000", "animal_id": "9", "type": "Dog"}]
    o = [{"id": "1", "outcome_date": "2026-01-05T00:00:00.000", "animal_id": "1", "type": "Cat",
          "outcome_status": "Adopted Altered"}]
    fetch_data.save(i, ["id", "source_date", "animal_id", "type", "date_of_birth"], tmp_path / "live_intakes.csv.gz")
    fetch_data.save(o, ["id", "outcome_date", "animal_id", "type", "outcome_status"], tmp_path / "live_outcomes.csv.gz")
    live = build_live.build(tmp_path, "2026-02-03").execute("SELECT * FROM live_today").df().iloc[0]
    assert live.cats_in_care == 2               # cat 1 came back, cat 2 never left, the dog is ignored
    assert live.adopted_last_30_days == 1
    assert live.waiting_over_60_days == 0


def test_daily_ranges_match_the_published_results():
    daily = pd.read_csv(ROOT / "results" / "daily_ranges.csv")
    published = pd.read_csv(ROOT / "results" / "combined.csv")
    published = published[published.rule == "corrected"].set_index("measure")
    everything = daily[daily.event == daily.event.iloc[0]].set_index("day")
    for measure, day in (("day_7", 7), ("day_30", 30)):
        for ours, theirs in (("gap", "gap"), ("ordinary_low", "placebo_low"), ("ordinary_high", "placebo_high")):
            assert everything[ours][day] == pytest.approx(published[theirs][measure], abs=0.001)
