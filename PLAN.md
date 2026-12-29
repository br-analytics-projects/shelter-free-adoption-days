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

## Changes and details added December 29, 2026, before any results were run

**Changed rule.** The balance check covers age and days waiting. It no longer covers how full the shelter
was. Events happened when the shelter was crowded (740 cats on July 1, 2017, against 262 to 469 on its
comparison days). Everyone in the event group shares one shelter count, so pairing different cats cannot
close that gap. It is reported for every event instead, and checked two ways:

1. Repeat using only comparison days whose cat count is within 30% of the event's. Six of nine events have
   such days. KittyPalooza 2017, National Adopt a Shelter Pet Day 2022 and Clear the Shelters 2022 do not.
2. In the placebo days, check whether being more crowded than the comparison days goes with a higher or
   lower 30-day difference. If it does, the combined result is also shown after allowing for it.

**Details that were not spelled out.**

- Adopted by the end of the event: adopted on or before its last day. A normal day gets the same number of days.
- Adopted within 7 or 30 days: adoption date is no more than 7 or 30 days after the start date.
- Only the outcome "Adoption" counts. A cat transferred, returned to its owner or still waiting was not adopted.
- Returned within 90 days: among matched cats adopted within 30 days, those with a new intake within 90 days
  of adoption.
- Pairing keeps the total gap in days waiting as small as possible, with age as the tie breaker.
- Looser matching: same age group and waiting group, without requiring the same way of arriving.
- Placebo days: every day from March 12, 2014 to April 30, 2023 on the same weekday as the event, at least 30
  days from any waiver or spike, with at least 6 comparison days. Earlier days are left out because cats taken
  in before October 2013 are missing from the data.
- Combined placebo: draw one placebo day per event, weight them the same way as the real events, repeat 10,000
  times. The real result counts as an effect if it falls outside the middle 95% of those draws.

## Correction made December 29, 2026, after seeing the first results

**What was wrong.** On ordinary days the two groups should come out about equal. They did not: ordinary days
centered on 4.1 points below zero at day 30. The cause was the rule "a comparison cat is used once per event".
A cat that waits a long time is in care on several comparison days (2.9 on average). Counting it once leaves out
slow-to-adopt cats, so the normal days look better than they were.

**The fix.** A comparison cat is now a candidate on every comparison day it was in care, and each of those days
is used once. Ordinary days then center on about zero. Nothing else changed.

**Both versions are reported.** The original rule was approved before any results were run and this one was not,
so the results tables carry a `rule` column with `corrected` and `original`. They lead to the same answer at day 30.

**Extra tests.** Leaving out one event at a time, summer-only ordinary days and no pandemic days were added after
seeing the results. They are marked `added later` in `results/repeats.csv`.

## Complete event list, December 29, 2026, before running results on it

**What was wrong.** The first list of events was incomplete. A check of related work turned up an October 2014 fee
waiver we did not have. A year-by-year search of news and the city's monthly shelter reports then found more.

**What did not change.** The rule for including an event, the matching and the tests. Each event below was sorted by
the rule alone. The results had been seen for the first list, but not for the new one.

- Added as main events: KittyPalooza 2016 (July 9 to 10), Overcrowding weekend 2018 (October 5 to 7), Black FURiday
  2018 (November 23 to 25), KittyPalooza 2019 (June 22), Black FURiday 2019 (November 29 to December 1). Two of these
  were on the first list as unexplained spikes.
- Moved from main to the repeat test: Clear the Shelters 2022. It was announced as one day, but fees were still
  waived in September 2022, so its end is not known.
- Added to the repeat test: KittyPalooza 2018 (June 23), also an unexplained spike before. News reports say one day and
  the city says June 21 to 25.
- Added as days that cannot be used: ten periods, listed in `data/events.csv` with the reason for each. Where no end
  was stated, the block runs 30 days past the last report.

That makes 13 main events, 5 for the repeat test and 16 blocked periods.

**Details this required.**

- Clear the Shelters 2018 has only 2 usable comparison days and Overcrowding weekend 2018 has 5. Their ordinary days
  in the placebo test get the same small number of comparison days, so the range reflects the extra noise.
- Two more repeat tests: only events with at least 6 comparison days, and only events with no other waiver in the
  30 days after they start (this leaves out Discover Love 2017 and KittyPalooza 2019).

There may still be waivers this search missed. The shelter's own list would settle it.

**Result with the complete list.** The 30-day difference is +4.5 points, just outside the ordinary range of -5.5 to +4.2.
With the first list it was +4.8, just inside a range of -6.2 to +5.4. The difference barely moved. The range got narrower
because there are more events. Ten of 19 repeat tests put it back inside, so it is described as a close call.
