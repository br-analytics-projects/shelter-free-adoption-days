# Tableau dashboard

Two pages. All the calculations are already done in the tables, so Tableau only draws them.

## Page 1: the study

| Chart | File | Set up |
|---|---|---|
| Share adopted by day | `results/adoption_curve.csv` | Columns `day`, rows `share_adopted`, color `group`, filter `event` (single value, start on "All 9 events") |
| Events compared with ordinary days | `results/combined.csv` | Filter `rule` to "corrected". Rows `measure`, dot on `gap`, reference band from `placebo_low` to `placebo_high` |
| Each event at 30 days | `results/events.csv` | Filter `rule` to "corrected". Rows `event`, dot on `day_30_gap`, line from `day_30_low` to `day_30_high` |
| Repeat tests | `results/repeats.csv` | Filter `rule` to "corrected". Rows `version`, dot on `day_30_gap` |

Shares and gaps are already in percentage points. Do not add them up or average them across events: the
combined numbers weight each event by its matched pairs.

## Page 2: the shelter today

| Chart | File | Set up |
|---|---|---|
| Four numbers and the refresh date | `data/live/today.csv` | One row: `cats_in_care`, `median_days_waiting`, `waiting_over_60_days`, `adopted_last_30_days`, `refreshed` |
| How long cats have waited | `data/live/waiting.csv` | Bars of `cats` by `time_waiting`, sorted by `sort_order` |
| Taken in and adopted by week | `data/live/weekly.csv` | Two lines by `week_start`. Full weeks only |

## Daily refresh

A GitHub job rebuilds the three `data/live` files every morning. Once this repository is public, a Google Sheet
can read them without a password or key. Put one formula in cell A1 of each of three tabs:

```
=IMPORTDATA("https://raw.githubusercontent.com/br-analytics-projects/shelter-free-adoption-days/main/data/live/today.csv")
=IMPORTDATA("https://raw.githubusercontent.com/br-analytics-projects/shelter-free-adoption-days/main/data/live/waiting.csv")
=IMPORTDATA("https://raw.githubusercontent.com/br-analytics-projects/shelter-free-adoption-days/main/data/live/weekly.csv")
```

Connect Tableau to that Sheet and turn on "Keep my data in sync" when publishing to Tableau Public.

Cats taken in before May 5, 2025 are not in the current system's intake file, so any still waiting are missed.
