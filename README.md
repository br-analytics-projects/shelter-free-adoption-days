# Free adoption days at an animal shelter

Do free adoption days add cat adoptions, or just move them up by a few days?

This project uses public records from the Austin, Texas city shelter. It compares cats that were already
waiting on the morning of a free adoption event with similar cats on normal days, then follows both groups
for 30 days.

## Result

Free adoption events clearly got cats adopted sooner. They may also have added adoptions, but the data does
not prove it.

| Share of waiting cats adopted | Free event | Normal day | Difference | Range on ordinary days |
|---|---|---|---|---|
| By the end of the event | 20.4% | 7.8% | +12.7 points | -2.3 to +2.4 |
| Within 7 days | 33.1% | 23.2% | +9.9 points | -4.6 to +4.1 |
| Within 30 days | 55.1% | 50.3% | +4.8 points | -6.2 to +5.4 |

9 events from 2014 to 2023, 3,522 matched pairs of cats. The last column is what the same method gives when
nothing happened. A difference inside that range could be chance. The differences are worked out before
rounding.

![Share adopted by day](charts/adoption_curve.png)

![Events compared with ordinary days](charts/event_vs_ordinary_days.png)

- About 60% of the early lead was gone by day 30, which means many of those cats would have been adopted
  within the month anyway.
- Cats adopted during that time did not come back more often: 3.3% returned within 90 days, against 3.7% of
  the normal-day cats.

### How sure is this?

- The early effect stayed positive in every repeat test, from 7.0 to 15.0 points.
- The 30-day result is close to the line. It crosses it in 4 of the 13 repeat tests that were compared
  with ordinary days, including the one planned test among them, which allows for how crowded the shelter was.
- It leans on two events. Without KittyPalooza 2014 and 2015, the 30-day difference falls from 4.8 to 1.2 points.
- One matching rule was corrected after the first results. The original rule gives +0.2 points at 30 days,
  which is also inside its range on ordinary days (-9.8 to +1.4). See the notes in [PLAN.md](PLAN.md).
- Events happened when the shelter was more crowded than usual, and many came with publicity. This measures
  the whole event, not the free fee alone.
- "Waiting" includes cats in foster and medical care, who may not have been available to adopt.

## How it works

| File | What it does |
|---|---|
| [`PLAN.md`](PLAN.md) | Question, method and checks, with dated notes for every change |
| [`data/events.csv`](data/events.csv) | Free adoption events with sources, and how each one is used |
| [`sql/01_stays.sql`](sql/01_stays.sql) | Cleans the records and joins each intake to its next outcome |
| [`src/build_stays.py`](src/build_stays.py) | Runs that SQL and stops if it does not reproduce the published numbers |
| [`src/matching.py`](src/matching.py) | Pairs each event cat with a similar cat on a normal day |
| [`src/results.py`](src/results.py) | Event results, ordinary-day test and repeat tests |
| [`sql/02_live.sql`](sql/02_live.sql), [`src/build_live.py`](src/build_live.py) | Daily tables on the shelter today |
| [`results/`](results), [`data/live/`](data/live) | The tables the dashboard reads |
| [`docs/dashboard.md`](docs/dashboard.md) | How the Tableau dashboard is put together |
| [`tests/`](tests) | Tests for the code |

To run it:

```
pip install -r requirements.txt
python src/build_stays.py
python src/results.py
python src/charts.py
```

## Data

- October 2013 to May 2025: [intakes](https://data.austintexas.gov/d/wter-evkm) and
  [outcomes](https://data.austintexas.gov/d/9t4d-g238), marked public domain by the City of Austin.
- Since May 2025, refreshed daily: [intakes](https://data.austintexas.gov/d/pyqf-r2dc) and
  [outcomes](https://data.austintexas.gov/d/gsvs-ypi7).
- Names and the addresses where animals were found are left out because the analysis does not need them.

Built with help from Claude.
