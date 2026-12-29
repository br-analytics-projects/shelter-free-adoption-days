# Plan

Written December 28, 2026, before the full analysis. Any later change gets a dated note at the end.

## Question

Do free adoption days add cat adoptions, or move them up by a few days?

| Event day | Day 30 | What it means |
|---|---|---|
| Higher | About the same | Adoptions moved up |
| Higher | Higher | Adoptions were added |
| About the same | About the same | No clear effect |

## Measures

- Main: share of cats adopted within 30 days of the event start.
- Second: share adopted by the end of the event, and within 7 days.
- Guardrail: share of adopted cats that came back to the shelter within 90 days.

## Step 1. Clean the data (SQL, DuckDB)

1. Read both date formats in the outcomes file. Some records have a date with no time.
2. Remove exact duplicates (same animal and same time).
3. Join each intake to that animal's next outcome, before its following intake. Result: one row per stay.
4. Keep stays with no outcome in the table, flag them, and leave them out of the match.
5. Calculate age and days waiting on any date.

The step passes only if it reproduces these numbers:

| Check | Expected | Where it comes from |
|---|---|---|
| Cat intakes, raw | 69,324 | City data |
| Cat outcomes, raw | 69,399 | City data |
| Cats adopted July 12 to 13, 2014 | 192 | Published by the shelter |
| Dogs adopted July 12 to 13, 2014 | 36 | Published by the shelter |
| Cats in care June 27, 2016 | about 800 | Published by the shelter |
| Cats and dogs in care June 22, 2022 | about 1,081 | Published by the shelter |

## Step 2. Build the matched pairs (Python)

Event group: cats already in care on the morning of the event, 8 weeks or older.

Comparison group: cats in care on the morning of a normal day.

- Same weekday as the event start, 5 to 10 weeks before or after it.
- A day is skipped if another known waiver or unexplained spike falls in the 30 days after it.
- This leaves 6 to 12 comparison days per event. National Adopt a Shelter Pet Day 2022 and April Pooches Day
  2023 only have days before the event, and Clear the Shelters 2022 only has days after it.

Each event cat is paired with one comparison cat:

1. Exact match on age group: 8 to 15 weeks, 16 weeks to 1 year, over 1 year.
2. Exact match on days waiting: 0 to 7, 8 to 30, 31 to 60, over 60.
3. Exact match on how it arrived: stray, owner surrender, other.
4. Closest on days waiting, then on age.

Rules:

- The clock starts on the event day for one cat and on the matched normal day for the other. Both must
  already be waiting, so neither gets credit for time before the comparison starts.
- A cat cannot be its own match, and a comparison cat is used once per event.
- Unmatched event cats are counted and reported.
- Balance check: standardized difference under 0.1 on age, days waiting and number of cats in care.

## Step 3. Estimate and test

1. Run July 2014 alone first and check it by hand.
2. Run every main event, then combine them, weighted by matched pairs.
3. Placebo: run the same steps on ordinary days at least 30 days from any event. The real effect has to
   fall outside what ordinary days produce.
4. Repeat with the three events whose dates are inferred.
5. Repeat with looser matching, and with comparison days only from before the event
   (Clear the Shelters 2022 has none, so it drops out of that test).

## Events

Rule: include every announced waiver that covers cats, lasts 3 days or less, has a known start and end,
and falls before fees were waived for good in June 2023. The size of the result plays no part.

- 9 main events with confirmed dates.
- 3 more with inferred dates, used only in the repeat test.
- 9 periods that cannot be used as events or normal days.

See `data/events.csv` for each one and its source.

## Step 4. Auto refresh

A scheduled GitHub job downloads the shelter's current records, which use a newer system with different
columns, and updates a Google Sheet that feeds Tableau.

## Step 5. Tableau dashboard

- Page 1, the study: adoptions by day around each event, matched groups at day 1, 7 and 30, placebo range.
- Page 2, the shelter today: cats in care, days waiting, adoptions by week, last refreshed date.

## Step 6. Publish

Write up the result, make this repository public and add the project to berniceramirez.com.

## Known before starting

A rough pilot was run on December 28, 2026 to see if the project was possible. It showed a large jump on
event days. At 30 days most single events were within the range of ordinary days, but the average across
events was above zero. The question is open.

## Limits

- "In care" includes foster and medical. In June 2016 only about 250 of 800 cats were available. This makes
  the effect look smaller than it was for available cats.
- Many events also had publicity, and some brought in extra foster kittens. This measures the event, not
  the fee alone.
- There may be free days that were never found. That would also make the effect look smaller.
- One shelter, so the result may not apply elsewhere.
