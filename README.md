# Free adoption days at an animal shelter

Do free adoption days add cat adoptions, or just move them up by a few days?

This project uses public records from the Austin, Texas city shelter. It compares cats that were already
waiting on the morning of a free adoption event with similar cats on normal days, then follows both groups
for 30 days.

## Result

Free adoption events clearly got cats adopted sooner. They may also have added some adoptions, but that part is a
close call.

| Share of waiting cats adopted | Free event | Normal day | Difference | Range on ordinary days |
|---|---|---|---|---|
| By the end of the event | 20.5% | 7.8% | +12.7 points | -1.7 to +1.9 |
| Within 7 days | 31.5% | 21.5% | +10.0 points | -3.8 to +3.2 |
| Within 30 days | 53.9% | 49.5% | +4.5 points | -5.5 to +4.2 |

13 events from 2014 to 2023, 5,674 matched pairs of cats. The last column is what the same method gives when
nothing happened. A difference inside that range could be chance. The differences are worked out before rounding.

![Share adopted by day](charts/adoption_curve.png)

![Events compared with ordinary days](charts/event_vs_ordinary_days.png)

- About 65% of the early lead was gone by day 30, which means many of those cats would have been adopted within the
  month anyway.
- Cats adopted during that time came back at about the same rate: 3.7% returned within 90 days, against 3.5% of the
  normal-day cats.

### How sure is this?

- The early effect stayed positive in every repeat test, from 9.6 to 14.0 points.
- The 30-day result is just outside the ordinary range, which is the test set in the plan. It is close: in 10 of the 19
  repeat tests that were compared with ordinary days, it falls back inside.
- It leans on two events. Without KittyPalooza 2014 and 2015, the 30-day difference falls from 4.5 to 2.7 points.
- Two things were corrected after the first results: one matching rule, and an event list that was missing waivers. With
  the first list of 9 events the 30-day result was +4.8 points and just inside its range. [PLAN.md](PLAN.md) has both
  corrections with dates, and the results tables keep the original matching rule beside the corrected one.
- Events happened when the shelter was usually more crowded, and many came with publicity. This measures the whole
  event, not the free fee alone.
- "Waiting" includes cats in foster and medical care, who may not have been available to adopt.
- Some waivers may still be missing from the list.

## How it works

| File | What it does |
|---|---|
| [`PLAN.md`](PLAN.md) | Question, method and checks, with dated notes for every change |
| [`data/events.csv`](data/events.csv) | Free adoption events with sources, and how each one is used |
| [`sql/01_stays.sql`](sql/01_stays.sql) | Cleans the records and joins each intake to its next outcome |
| [`src/build_stays.py`](src/build_stays.py) | Runs that SQL and stops if it does not reproduce the published numbers |
| [`src/matching.py`](src/matching.py) | Pairs each event cat with a similar cat on a normal day |
| [`src/results.py`](src/results.py) | Event results, ordinary-day test and repeat tests |
| [`src/daily_ranges.py`](src/daily_ranges.py) | Results for every day from 0 to 30, used by the chart on [berniceramirez.com](https://berniceramirez.com) |
| [`sql/02_live.sql`](sql/02_live.sql), [`src/build_live.py`](src/build_live.py) | Daily tables on the shelter today |
| [`results/`](results), [`data/live/`](data/live) | The tables the dashboard reads |
| [`docs/dashboard.md`](docs/dashboard.md) | How the Tableau dashboard is put together |
| [`tests/`](tests) | Tests for the code |

To run it:

```
pip install -r requirements.txt
python src/build_stays.py
python src/results.py
python src/daily_ranges.py
python src/charts.py
```

## Data

- October 2013 to May 2025: [intakes](https://data.austintexas.gov/d/wter-evkm) and
  [outcomes](https://data.austintexas.gov/d/9t4d-g238), marked public domain by the City of Austin.
- Since May 2025, refreshed daily: [intakes](https://data.austintexas.gov/d/pyqf-r2dc) and
  [outcomes](https://data.austintexas.gov/d/gsvs-ypi7).
- Names and the addresses where animals were found are left out because the analysis does not need them.

Built with help from Claude.
