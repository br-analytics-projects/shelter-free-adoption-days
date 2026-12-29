# Free adoption days at an animal shelter

Do free adoption days add cat adoptions, or just move them up by a few days?

This project uses public records from the Austin, Texas city shelter. It compares cats in the
shelter's care on a free adoption day with similar cats on a normal day, then checks who had been
adopted 30 days later.

Status: planning is done and the data is being cleaned. No results yet.
[PLAN.md](PLAN.md) has the method, which was written before the full analysis.

## What is here

| File | What it does |
|---|---|
| `PLAN.md` | Question, method, checks and limits |
| `data/events.csv` | Free adoption events with sources, and how each one is used |
| `src/fetch_data.py` | Downloads cat and dog records from the city's open data site |
| `tests/` | Tests for the code |

## Data

- [Intakes](https://data.austintexas.gov/d/wter-evkm) and [outcomes](https://data.austintexas.gov/d/9t4d-g238), October 2013 to May 2025, marked public domain by the City of Austin.
- Names and the addresses where animals were found are left out because the analysis does not need them.

Built with help from Claude.
