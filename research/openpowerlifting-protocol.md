# OpenPowerlifting study: protocol

Written on 2026-12-30 and committed before any change of strength or any forecast error was computed. Until then only the structure of the file was looked at: columns, missing values, and the counts below. Later changes are listed at the end, with their reason and whether the test part was already open.

## Questions

1. How fast does maximal strength change within the same person, by experience, level, age and sex?
2. Which simple forecast of the next result works at about 3, 6 and 12 months?
3. When is the person's last pace better than "no change"? AST shows "recent pace continues" only where it beat two simple forecasts by 10% ([METHODOLOGY](../docs/METHODOLOGY.md#evidence-gate-and-past-error)).

These are competitors and single maximal attempts at meets. The study tests no AST rule for sets of 8–10 repetitions and shows no causes.

**Expected before the results:** strength rises more slowly with experience; the last pace alone loses against "no change", because two noisy results make a noisy pace; a blend wins, by less than 10% at 3 months.

## Data

OpenPowerlifting, all competition data, public domain, version 2026-12-26, revision `a3d94123`, downloaded on 2026-12-30 from <https://openpowerlifting.gitlab.io/opl-csv/bulk-csv.html>. SHA-256 of the archive: `b42cf1ce8046771bf003011a98928a5e8c4c1e58d5d98338e5ed1e432788ce15`. The file stays in `.ast-local/`. The repository gets code and aggregates of at least 50 people, no names and no single lifter.

## Who enters

One kind of equipment, **Raw** (bare knees or sleeves), because suits and wraps change the result by much more than a year of training. Full meets only. Outcome: the **total** in kg, the sum of the best squat, bench press and deadlift. The three lifts alone are an alternative choice below.

| Step | People | Results |
| --- | ---: | ---: |
| All entries of the file | 1,028,318 | 4,109,267 |
| Women and men (Mx: 210 entries, too few for a group) | 1,028,228 | 4,109,057 |
| Full sanctioned meets, Raw | 440,965 | 1,223,030 |
| Since 2012 (before, hardly any class without equipment) | 429,592 | 1,195,262 |
| With a total, three lifts and a body weight; not disqualified | 415,779 | 1,146,313 |
| One result for each day, the best total (several divisions of one meet) | 415,779 | 1,073,482 |
| Age known at least once, needed to see shared names | 348,794 | 948,510 |
| No sign of a shared name: one sex, years of birth that agree within a year, no two countries on one day | 330,428 | 874,142 |
| Aged 14 or more on that day, or unknown | 327,047 | 865,178 |

A **forecast origin** is a result with at least 3 results in the 730 days up to it (itself included, at most the last 8), over at least 180 days. All models see the same origins. The **target** is the person's next result, which counts for the horizon in whose window it falls: 61–121 days (3 months), 122–243 (6) or 244–487 (12). The date of the target counts as known, as a deadline is.

## Split

- **People:** 30% are the test people, by a hash of the name without its number, so that "X #1" and "X #2" stay on one side.
- **Time:** the working part has the other 70%, only before 2023-01-01. The test has origins from 2023-01-01 to 2025-06-30, so that each can be followed for 487 days. For the same reason the last origin of the training is 487 days before its end. Earlier results of test people serve only as their own history.
- **Choices inside the working part:** training origins until 2017-09-01, validation on other people (a fifth) with origins from 2019-01-01.

| Part | Origins | People | 3 months | 6 months | 12 months | No result within 487 days |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Working, whole | 73,428 | 24,272 | 13,347 | 19,068 | 11,709 | 22,221 |
| Test | 28,945 | 12,314 | 4,637 | 9,240 | 5,362 | 7,548 |

The test part is opened once, after the code is committed. The program refuses with changed code and writes down the commit. Every later run is a repetition; a change of code after the opening is listed here and in the report.

## Question 1: pace

Consecutive results of one person, 61–730 days apart. The change of ln(total) is regressed on the time between them, through zero, with one slope for each band: the person's own level cancels out, and only the change within the person counts. Bands are read at the start of the interval:

- experience since the first entry of any kind: under 1 year, 1–2, 2–3, 3–5, 5–8, 8 and more;
- age: 14–17, 18–23, 24–34, 35–44, 45–54, 55 and more;
- sex;
- level: thirds of Dots (strength for body weight) within the sex, **from the result before the interval**. The result at the start would carry its own luck into the change. The wrong way is shown beside it.

Each factor alone, then all together. The same is done for body weight and Dots, and for the same people through their first four years, because those who stay may differ from those who leave.

## Question 2: forecasts

All on ln(total), Δ = time to the target.

| Model | Forecast |
| --- | --- |
| **No change** | The last result |
| **Last pace** | Least-squares line through the results of the window, read at the target's date, as AST does |
| **Mean pace** | The last result plus Δ × the mean pace of similar people: a sum of effects of sex, experience, age and level (Dots of the earlier results of the window), fitted on the training |
| **Blend** | A result is the person's true strength plus noise; the true strength moves with a personal pace, which varies around the mean pace, and wanders at random. The three variances are fitted on the training by maximum likelihood; the forecast is the expected value given the window |
| **Machine learning** | Gradient-boosted trees (`HistGradientBoostingRegressor`, absolute error) for the change from the last result, from Δ, the changes and paces of the window, level, sex, age, experience, number of results, body weight and its change, successful attempts, and the mean pace. Leaves (8 or 31), smallest leaf (100 or 500) and rounds (200 or 500) are chosen on the validation |

Beside them, not as candidates: the median of the last 3 results (the second reference of AST), the last pace drawn from the last result, and the pace between the last two results.

**Measures**, for each horizon, each person with the same weight:

- error 100 × (forecast − result) / result; the main measure is the mean absolute error;
- overestimates separately: the share of forecasts more than 5% too high, and the mean size of the overestimates;
- **80% interval:** the forecast times the 10th to 90th percentile of the errors in the training, for each model and horizon, from five-fold fits with other people. It is accurate when it covers 77–83% of the results of the test.

**A model is better than "no change" at a horizon when, on the test part:**

1. its mean absolute error is at least **10% lower**, the limit that AST uses for its goals;
2. the 95% interval of this difference is above 0;
3. forecasts more than 5% too high are at most 2 points more frequent.

A difference above 0 but below 10% is called "real but small". An interval that includes 0 is "no difference", one below 0 is "worse". Uncertainty: 2,000 bootstrap samples of people, never of results.

## Question 3: when the last pace is better

The same limit against "no change" **and** the median of the last 3, as in AST, in these groups, fixed now: results in the window (3, 4, 5 or more); span (under a year, a year or more); horizon within or beyond the span; pace up or down; size of the pace (under 5, 5–15, over 15% a year); pace over its standard error (under 2, 2 or more); experience (under 2 years, 2–4, 4 or more); sex; the **own gate of AST** (at least 3 earlier forecasts of this person: the last pace 10% better than both references, not better, or too few); and **strong evidence** (5 or more results, pace over its error at least 2, horizon within the span). A group counts only with at least 300 people, and only if it passes in the working part and in the test. Beside it: which share of the last pace continues, the slope of the actual change on the expected one.

## Checks

- **Leaks:** no person on both sides; no training target on or after the cutoff; the origins and features of a history cut at the origin are the same; trees trained on shuffled results gain nothing; horizon as 91, 182 or 365 days instead of the exact date.
- **Shared names:** without numbered names; with the people removed for conflicting ages; without changes of more than 25%.
- **Body weight:** Dots instead of kg; only targets with a body weight within 3%.
- **Failed attempts:** how many origins are followed by a disqualification before the next total; only origins and targets with at least 7 of 9 good attempts.
- **People who disappear:** who has no result within 487 days, by last change and level; the errors again with weights for the chance to return.
- **Regression to the mean:** the next change by the size of the last one; how much of the spread between two results is noise.
- **Other choices:** each lift alone; Single-ply instead of Raw; drug-tested meets only; at least 5 results; windows of 365 and 1,095 days; the first result in the window even if others lie between; every forecast with the same weight; adults from 24; origins from 2024.

A conclusion is called firm when its label does not change in these choices; the others are named.

## Changes

**After the working part, before the test part was opened** (2026-12-30). No model, limit, group or measure changed.

1. *Shuffled results.* "Trees trained on shuffled results gain nothing" was the wrong question: they still learn how much people gain on average, and beat "no change" by 5–7% without any leak. They are now compared with one constant change for everybody, which they must not beat.
2. *Level, the wrong way.* It is shown on the same intervals as the right way. At first it also had each person's first interval, so it compared other people.
3. *Added, only on the working part and only as a description:* how much the error of the trees grows when a group of their inputs is shuffled.
4. *Two small edits:* paces under −15% a year were put together with those under −5%, because so few people had them; the error saved against the mean pace was added to the measures.
5. *Seen and left as it was:* the third condition for "better" is hard for every forecast that expects a gain, because "no change" is too low on average and so rarely too high. The pace between the last two results is useless as a forecast: meets a few days apart give absurd paces.

**After the test part was opened** (first opening 2026-12-30, 11:09:10 UTC, code `7cd39ae`, untouched results in `a17a89e`). An independent agent had computed the main numbers with its own code and read everything. No number of the first opening changed; the file was computed again and compared.

1. *Added, not planned:* whether a share of the last pace is more than a constant gain for everybody, fitted on the working part. The first report proposed "a fifth of the last pace"; this comparison took the proposal back.
2. *Added, not planned:* the pace that followed, without changes of more than 25%.
3. *Names:* the groups called "AST's own gate" are now "own earlier forecasts". They ask for 3 earlier forecasts, AST for 20 from 3 groups on 10 dates at each horizon, so it is a much weaker gate.
4. *Output:* numbers without a meaning (over a million, infinite), all of the pace between the last two results, are written as `null`.
5. *Only the text and the charts:* the paces with all four factors together, what changes in the working part, groups with fewer than 300 people, and several sentences that said too much.

The program refuses to open the test with uncommitted code. Later openings with committed changes are not refused; they are written down with their commit, and the list above has to name them.
