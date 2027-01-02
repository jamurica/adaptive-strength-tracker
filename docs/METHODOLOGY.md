# Methodology

## Observations (V0.1 and V0.1.1)

AST stores kg as reported, completed reps, optional RIR and an independent failure indicator. Planned reps are targets. Completed and failed statuses record attempts, and dashboard counts include attempted sets in completed workouts. Equipment ratio is displayed load divided by nominal handle load when known. AST computes activity totals and leaves recommendations and physiological estimates to later releases.

V0.1.1 refines the observations without adding calculations:

- RIR is recorded from 0 to 10 in steps of 0.5. Half steps let the user record an estimate between two whole repetitions. A missing RIR stays null and never counts as zero. [Zourdos et al. (2016)](https://doi.org/10.1519/JSC.0000000000001049)
- Exercise discomfort is an optional 0–5 rating per workout exercise. Null means not recorded, and 0 means none was felt. It is a self-report, not a clinical measure. V0.3 will use it as a hold signal for the affected exercise's progression, never as a load input.
- Muscle assignments link exercises to a controlled vocabulary with a role and a weight. Default weights are 1.0 for primary and 0.5 for secondary. They are heuristic volume-accounting coefficients that allocate set counts for comparison across days. They are not EMG activation, measured stimulus or hypertrophy estimates.
- Body measurements store dated body mass and optional circumferences. Body-mass-dependent analytics use the latest body mass on or before the training date and at most 30 days earlier by default (configurable). Without one, the result is "no data", never zero. See [DATA_DICTIONARY.md](DATA_DICTIONARY.md).

### Notebook notation (V0.3.1)

Quick entry and the notebook import store the same observations as the editor; the notation only changes how they are typed ([NOTEBOOK_NOTATION.md](NOTEBOOK_NOTATION.md), DECISIONS 054–058). Each set is stored as a completed set:
- `(!)` stores RIR 1. `rN` stores RIR N. Without a mark, RIR stays null, never 0.
- `(X)` marks a failed last repetition: the counted repetitions, RIR 0 and muscular failure. The failed repetition is not counted, and the set counts in records and estimates like any completed set. In `70x12 (X)` the 12 repetitions were done and the 13th failed.
- `do odciny` in an exercise name (to failure) stores every set of that exercise as RIR 0 with muscular failure. A set marked `(!)` or with a RIR above 0 under it is an error, so no contradictory effort is stored.
- More than 30 repetitions in a set are stored as written, after a warning. A weight or repetition count above 1000 is refused.
- A half repetition (`8.5`) is stored as 8, with "8.5 reps" in the set note. The stored repetitions are never rounded up.
- For the assistance convention, `+N` is N kg of assistance, stored as written. No mechanical ratio is applied, and no conversion is made between conventions.
- A superset is the order of its exercises plus an exercise note on each ("Superset 1 with …"). It changes no calculation. In a drop set the first set is working and the later ones are `drop`. Each step is its own set: it counts toward volume like any drop set (see "Which sets count toward volume"), and progression does not judge it.
- Ambiguous text is reported, never guessed: the user rewrites it or decides in the preview.

## V0.2a personal records and strength estimation (model `ast-strength-v1`)

The rules below are implemented in the pure package `ast_app.analytics`. Parameters live in `ModelConfig`. Changing any formula or limit requires a new `version`, which each API response repeats. [Brzycki (1993)](https://doi.org/10.1080/07303084.1993.10606684) · [STMr model examples](https://github.com/mladenjovanovic/STMr) · [Zourdos et al. (2016)](https://doi.org/10.1519/JSC.0000000000001049)

### Comparable observations

A set counts when it belongs to a completed workout dated on or before the reference date, has status `completed` with at least one repetition, and is not a `warm_up` set. Sets of type `failed_attempt` or with status `failed` count as failed attempts and are excluded. Planned sets and sets with an unknown loading convention are also excluded. These four reasons exclude a set from every record.

A counted set can still lack single results. It then carries one note per reason: `no_body_mass`, `non_positive_load`, `above_estimation_range`, `adjusted_above_estimation_range` or `missing_rir`. Each response lists, per comparison group, how many sets are excluded or carry each note. These counts equal the per-set notes of the strength response. One set can carry several notes, so the counts must not be added up.

Results are compared only within one comparison key: exercise, equipment (or none), loading convention and execution. Different keys are never merged or ranked against each other.

### Comparable load

| Loading convention | Comparable load | Needs body mass |
| --- | --- | --- |
| `total`, `per_hand`, `per_side` | Recorded weight, in the logged convention | Only for relative strength |
| `bodyweight` | Body mass | Yes |
| `added` | Body mass + recorded added weight | Yes |
| `assistance` | Body mass − recorded assistance | Yes |

A load of zero or less, recorded or effective, gives no load records, volume or estimates, and the set is noted as `non_positive_load`. Rep PRs still count it, because they are keyed by the recorded weight.

Body mass comes from the latest measurement with a body mass on or before the training date and at most 30 days older by default (own value in **Settings**, or `AST_BODY_MASS_MAX_AGE_DAYS`). Without one, every body-mass-dependent result is "no data" and the set is counted under `no_body_mass`. It is never zero. Equipment mechanical ratio is not applied: AST compares loads as recorded.

### Estimation

For load `w` > 0 and effective repetitions `n`:

- Epley `w × (1 + n/30)` and Brzycki `36w / (37 − n)`, both defined as exactly `w` at `n = 1`.
- Ensemble: the unweighted mean of the two. Model divergence is `|Epley − Brzycki|`. It describes disagreement between two point estimates, not a confidence interval, and has no probabilistic interpretation.
- Raw e1RM uses `n = completed reps`. RIR-adjusted e1RM uses `n = reps + RIR` (RIR in 0.5 steps, so `n` can be fractional). Without RIR there is no adjusted estimate. Missing RIR is never treated as 0.
- `1 ≤ n ≤ 10` is normal confidence, `10 < n ≤ 15` low confidence, `n > 15` no estimate.
- When the completed repetitions exceed 15, neither estimate exists (`above_estimation_range`). When only reps + RIR exceed 15, the raw estimate exists and the missing adjusted one is noted as `adjusted_above_estimation_range`.

Only normal-confidence estimates can set e1RM records. Low-confidence estimates are listed per set with their confidence. High RIR needs no separate flag, because it raises `n` for the adjusted estimate.

The n = 1 override applies only at exactly one effective repetition, so Epley is discontinuous there: just above n = 1 it is already 31/30 of the load. Brzycki is continuous. A single logged at RIR 0.5 (n = 1.5) therefore gains more than the next half repetition:

| Set | Epley | Brzycki | Ensemble |
| --- | --- | --- | --- |
| 100 kg × 1, RIR 0 (n = 1) | 100.00 | 100.00 | 100.00 |
| 100 kg × 1, RIR 0.5 (n = 1.5) | 105.00 | 101.41 | 103.20 |
| 100 kg × 2, RIR 0 (n = 2) | 106.67 | 102.86 | 104.76 |

The effect is limited to effective repetitions strictly between 1 and 2. Model `ast-strength-v1` keeps it. A change needs a comparison on the user's own data, planned for V1.0, and a new model version (DECISIONS 029).

Arithmetic uses Python `Decimal` from the stored values. The API rounds kg to 0.01 and ratios to 0.001 only when it serializes a response. It reports the improvement as the rounded value minus the rounded previous value, so the displayed numbers add up. Ties are decided on unrounded values.

### Records

| Metric | Kind | Value |
| --- | --- | --- |
| `weight` | Measured | Heaviest comparable load |
| `single` | Measured | Heaviest comparable load for one repetition |
| `raw_e1rm` | Estimated | Highest normal-confidence raw ensemble e1RM |
| `rir_adjusted_e1rm` | Estimated | Highest normal-confidence RIR-adjusted ensemble e1RM |
| `reps_at_weight` | Measured | Most repetitions at one recorded weight. Keyed by the recorded weight (added or assistance kg, none for bodyweight), so it never needs body mass. |
| `weight_at_reps` | Measured | Heaviest comparable load for one repetition count |
| `set_volume` | Measured | Comparable load × repetitions of one set |
| `workout_exercise_volume` | Measured | Sum of set volumes of one comparison key in one workout. Omitted for a workout where any counted set has no positive load. |
| `relative_strength` | Measured | Comparable load ÷ body mass. Needs a measurement and is omitted for the bodyweight convention, where it would always be 1. |

For the bodyweight convention, `weight`, `single` and `weight_at_reps` are omitted, because they would track body mass rather than performance.

A record covers the observations dated within the window. All-time ends on the reference date. A window of N days covers the reference date and the N−1 days before it. The record date is the first training date that reached the record value. Every set or workout that reached the same value is listed as a tie. The previous result is the best value in the same window on a training date strictly before the record date, with the first date it was reached. Improvement is the difference between the two. AST has no intraday order across workouts (DECISIONS 012), so results from the same date are never "previous" to each other.

Records are computed on each request from the stored observations (DECISIONS 013). An edit, a deletion or a changed body measurement changes the next response.

#### Records that change with body mass

For the `bodyweight`, `added` and `assistance` conventions, load, e1RM and volume records use the effective load. They therefore also change when body mass changes. A day-to-day fluctuation of about 1 kg is enough to set such a record without any change in performance. AST keeps these records and marks an improvement that comes only from body mass (DECISIONS 030). A record is marked when its previous result rests on the same recorded inputs:

| Metric | Same recorded inputs |
| --- | --- |
| `weight`, `single`, `weight_at_reps` | Recorded weight |
| `raw_e1rm`, `set_volume` | Recorded weight and repetitions |
| `rir_adjusted_e1rm` | Recorded weight and effective repetitions |
| `workout_exercise_volume` | Recorded weight and repetitions of every set |

The mark shows the body mass of both results. Rep PRs never depend on body mass, and relative strength is meant to reflect it, so neither is marked. Records with a recorded load are never marked.

### Required regression

With RIR 0, the sets 80 kg × 9, 95 kg × 8 and 100 kg × 1 give weight and single records of 100 kg, a highest ensemble e1RM of about 119.13 kg from 95 × 8 (Epley 120.33, Brzycki 117.93, divergence 2.40) and a set-volume record of 760 kg. A warm-up and a failed 105 kg attempt in the same session change none of these. `tests/test_analytics.py` checks this in the pure package and `tests/test_strength_api.py` through the API.

### Deferred

Historical records, current strength and trend are distinct quantities. V0.2a reports only records and per-set estimates, and V0.2b adds per-session bests and descriptive period comparisons. Neither is a current-strength estimate or a trend. V0.4 chose its current level and trend after a walk-forward comparison on chronological data; see "V0.4 goal forecasting" below. Records stay as they are. Lombardi, `w × n^0.10`, serves V0.4 only as one of three repetition curves that bound a conversion error, not as an estimate.

## V0.2b training analytics (rules `ast-training-v2`)

The rules below are implemented in the pure package `ast_app.analytics` (`sessions.py`, `volume.py`, `periods.py`, `overview.py`). Their limits live in `TrainingAnalyticsConfig`, version `ast-training-v2`, which each response repeats next to the strength model `ast-strength-v1`. Version 2 differs from `ast-training-v1` only in where the session threshold of a period comparison applies (DECISIONS 040, "Comparison of two periods" below). Estimates inside these views follow the V0.2a rules unchanged. Every result is computed on request from the current snapshot (DECISIONS 013).

### Strength over time: session bests

A session is one workout within one comparison key. Two workouts on the same date are two sessions, because AST has no intraday order (DECISIONS 012). Session bests use the same counted sets, loads and estimates as the records, so a session best never contradicts a record:

| Value | Kind | Rule |
| --- | --- | --- |
| Best load | Measured | Heaviest comparable load of the session's counted sets. Omitted for the `bodyweight` convention, where it would track body mass. For `added` and `assistance` it is the effective load. |
| Best raw e1RM | Estimated | Highest normal-confidence raw ensemble estimate |
| Best RIR-adjusted e1RM | Estimated | Highest normal-confidence RIR-adjusted ensemble estimate. None when no set of the session has a recorded RIR. |

Low-confidence estimates (more than 10 effective repetitions) are never session bests, as for records (DECISIONS 025). A tie within a session keeps the first set in recorded order. Sessions with no counted set are not listed. The window is the records window: a reference date and all time, 30, 90 or 365 days.

### Which sets count toward volume

Volume counts differ from records on purpose (DECISIONS 034, user decision):

| Set | Volume (sets and volume load) | Records, session bests, e1RM |
| --- | --- | --- |
| Status `completed`, type `working`, `back_off`, `drop` or `amrap` | Counted | Counted |
| Status `failed` with at least one completed repetition, same types | Counted, with the completed repetitions | Excluded |
| Status `failed` with 0 repetitions | Excluded | Excluded |
| Type `failed_attempt`, any status | Excluded | Excluded |
| Type `warm_up` | Excluded | Excluded |
| Status `planned` | Excluded | Excluded |
| Unknown loading convention | Counted as a set, no volume load | Excluded |

Only completed workouts dated on or before the reference date are read. Drafts never count. Each logged set row is one set, so each step of a drop set counts as a set.

### Weekly volume per muscle

Weeks start on Monday, as on the dashboard. A request covers N weeks (1–52) ending with the week that contains the reference date. That week is marked incomplete when the reference date is before its Sunday, and sets after the reference date are ignored.

- **Direct sets** of a muscle count the counted sets of exercises where it is a primary muscle.
- **Weighted sets** add the stored assignment weight of each counted set: 1.0 for primary and 0.5 for secondary by default, or a custom value in (0, 1]. These weights are heuristic volume-accounting coefficients. They do not measure muscle activation, stimulus or hypertrophy (DECISIONS 016), and weighted sets of different muscles are not a total of anything.
- **Sessions** of a muscle count the workouts with at least one counted set assigned to it in any role.
- Counted sets of exercises without any muscle assignment are reported as **unassigned**, with the exercises, so missing assignments stay visible.
- Assignments are read when the request is made and are not versioned. Editing an exercise's muscles changes its whole history (DECISIONS 035).

**Volume load** is comparable load × completed repetitions, using the loads of the V0.2a table (body mass, body mass + added or body mass − assistance for body-mass conventions). It is reported **per comparison key only**, unweighted, and is never added across keys or into a muscle total: loads of different exercises, equipment, conventions or executions are not comparable (DECISIONS 010). For a muscle, AST lists the comparison keys that train it, each with its own volume load. When any counted set of a key in a week or period has no positive comparable load (no matching body mass, a load of zero or less, or an unknown convention), that volume load is "no data" with the count of such sets, rather than an understated sum (as in DECISIONS 027). A week or period without sets of the key has a volume load of 0 kg.

### Comparison of two periods

The user chooses period A (earlier) and period B (later). Each covers 7 to 366 days, and A must end before B starts. The comparison is descriptive: AST runs no significance test and implies no cause. It reports the difference B − A, never an "improvement".

| Level | Metrics per period | Compared as |
| --- | --- | --- |
| Total | Sessions, counted sets, unassigned sets | Per week |
| Comparison key | Sessions, counted sets, volume load (volume counting); best load, best raw and best RIR-adjusted e1RM with their numbers of sessions (session bests) | Sets and volume load per week; bests as the highest session best in the period |
| Muscle | Sessions, direct sets, weighted sets | Per week |

Per-week values divide by the period length in days / 7, so periods of different lengths stay comparable. The highest session best of a period can rise with the number of sessions alone, so its number of sessions is always shown next to it.

The two kinds of value need different handling (DECISIONS 040, user decision):

- **Totals** (sessions, counted, direct and weighted sets, unassigned sets and volume load, all per week) are exact counts and sums of what was logged. Their difference is always computed, also when a period has 0 sessions: training resumed after a break gives a positive difference rather than "insufficient data". Only a volume load that is itself "no data" (a set without a positive comparable load, above) gives a difference of **"no data"**.
- **Bests** (best load, best raw and best RIR-adjusted e1RM) are the maximum over a period's sessions and depend on how many there were. Their difference is computed only when **both periods have at least 2 sessions with that best** (`min_sessions_for_bests`). Otherwise it is **"insufficient data"**.

The values of both periods are always shown with their counts. The API reports the difference as the rounded B value minus the rounded A value (DECISIONS 028). Under `ast-training-v1` the threshold also applied to totals, counting the sessions of the key or muscle, and a missing volume load was reported as "insufficient data".

### Summary of a month

One calendar month beside the month before (DECISIONS 123). Workouts, sets, muscles and best estimates are those of the comparison of two periods, here with periods shorter than 7 days allowed, because a month can have just begun.

- A month is over from the first day after it. Until then it stands beside the same days of the month before (at most to its last day), and no difference is given. Without a completed workout on one side there is none either.
- **Records** are the measured ones as of the last day of the month that were set in it and beat an earlier result, not only by a change of body mass. The value before is that of the exercise's page and can be from the same month.
- **Change of an estimate:** the best raw estimated 1RM of the two months, with at least 2 workouts with an estimate in each. It is listed when its size in percent, rounded to one decimal place as shown, is greater than the usual spread, and not when the same sets give no change without the body mass.
- **Modules:** what the workouts count as in the plan that is on now, from the month in which it was made. The month before it has none, not 0.
- **Usual spread:** the noise band of [stagnation](#stagnation), the median absolute change between consecutive training days in the 84 days up to the end of the month, at least 2%. It is unknown with fewer than 4 such days or above 10%. It is a rule of thumb, not a confidence interval.

### Dashboard indicators

The dashboard repeats a few of these values, computed by the same rules (`overview.py`):

- sessions and counted sets in the last 28 days against the 28 days before, with the difference of the totals, which is always computed (totals, above);
- the five muscles with the most weighted sets in the last 28 days, with their direct sets;
- the latest session of the three most recently trained comparison keys within 365 days, with its best load (measured) and best e1RM (estimated).

## V0.2c muscle map (rules `ast-muscle-map-v2`)

`ast-muscle-map-v2` (2026-12-25, DECISIONS 087) differs from `ast-muscle-map-v1` only in the added region for the obliques. No other region has other muscles or another value.

The map shows weighted sets per week for 16 body regions. Which sets count, the assignment weights and the handling of missing assignments are those of "Which sets count toward volume" and "Weekly volume per muscle" above. The calculation is in `muscle_map.py`, and the regions and limits are in `MuscleMapConfig` (`model.py`).

### Regions

Every muscle of the 22-entry vocabulary belongs to exactly one region:

| Region | Muscles |
| --- | --- |
| Shoulders | anterior, lateral and posterior deltoids, rotator cuff |
| Traps and neck | trapezius, neck |
| Glutes | glutes, abductors |
| Quadriceps | quadriceps, hip flexors |
| Chest, biceps, triceps, forearms, abdominals, obliques, lats, upper back, lower back, hamstrings, adductors, calves | one muscle each |

The obliques count where an exercise moves the trunk against a load: as the primary muscle in Cable Woodchop, Dumbbell Side Bend and Russian Twist, and as a secondary one in the two leg raises of the catalog. Where the trunk only holds still, as in a push-up, a squat or a one-sided row, they are not assigned, so a low value does not mean that they did nothing.

### Value of a region

Each counted set adds to a region the **largest weight among its muscles in that region**, not their sum (DECISIONS 042). A set with the anterior deltoids at 1.0 and the lateral deltoids at 0.5 adds 1.0 to the shoulders. A set with two secondary muscles at 0.5 adds 0.5. So one set never counts as more than one set, and a threshold means the same for a region with one muscle or with four. For a region with one muscle the value equals the muscle's weighted sets. The region details list the counts of each muscle; they do not add up to the region's value. The contributions of the exercises do.

| Period | Days | Value per week |
| --- | --- | --- |
| Last 7 days (default) | The reference date and the 6 days before it | Sum |
| Current week | Monday to the reference date | Sum so far, marked in progress before Sunday and never extrapolated |
| Last 28 days | The reference date and the 27 days before it | Sum ÷ 4, with the sum next to it |

Counted sets, sessions and the counts of exercises and muscles are sums over the period. Over 28 days their labels say "in 28 days", so they are not read as values per week.

### Levels

| Level | Weighted sets per week | Color |
| --- | --- | --- |
| None | 0 | Transparent |
| Low | Above 0 and below 10 | Yellow |
| Moderate | 10 to 20, both included | Orange |
| High | Above 20 | Red |

The level is decided on the value as it is shown: weighted sets per week rounded half up to 0.01 (DECISIONS 043). So the number and the legend never disagree. 9.5 is low and 20.5 is high. 9.995, possible over 28 days with custom weights, is shown as 10 and is moderate, and 20.005 is shown as 20.01 and is high. A value that rounds to 0, possible only with very small custom weights, is shown as 0 and is none, although sets were counted. The owner's own limits in **Settings**, or else those of the training profile (V0.5b), or else `AST_MUSCLE_MAP_MODERATE_FROM` and `AST_MUSCLE_MAP_HIGH_ABOVE`, change the two limits, with at most two decimal places, and every response repeats the values used.

**The levels are a heuristic for the amount of logged volume.** The limits are round numbers chosen for display, the same for every region and person. They do not measure overtraining, fatigue or recovery, and red is not a warning. Fatigue and readiness belong to V0.5 with their own definitions.

### Effort split

Next to the value, the map splits a region's counted sets by recorded RIR: 4 or less, over 4 and not recorded. The three parts are whole sets and add up to the region's counted sets. A missing RIR is its own part and never counts as 0, also for a failed set. The split does not change the value or the color: a set far from failure counts as much as a hard one. A mode that counts only hard sets is planned (ROADMAP).

## V0.3 adaptive progression (rules `ast-progression-v6`)

`ast-progression-v2` (V0.5a, DECISIONS 069) differs from `ast-progression-v1` only in two default ranges: 12–20 repetitions for Captain's Chair Leg Raise and Hanging Knee Raise, which were 8–10. Targets saved under v1 keep their version, range and inputs and are still evaluated.

`ast-progression-v3` (DECISIONS 102) differs from v2 only in the default ranges of exercises that version 2 of the starter catalog added. No exercise of the first catalog changes.

`ast-progression-v4` (DECISIONS 107, 109) changes rule 4 after the [simulated year](../research/year-simulation.md): which saved target tells the range of the last session, and that a result above the range never gives less than the top of the range would.

`ast-progression-v5` (DECISIONS 113) changes rule 5 where the next load is a third heavier or more. It waits until the estimate allows the range there, at the latest until every set has 20 repetitions. Every smaller step is as in v4.

`ast-progression-v6` (DECISIONS 117) changes two rare cases: the lightest load of an equipment list is the next one after every lighter load, and two sessions of nothing but zeros take one step off. Every other target is that of v5.

For every comparison group trained recently, AST proposes the next session's target: load, sets, repetition range and aim, target RIR and, for heavy barbell lifts, warm-ups. Each target comes with reason codes, so the rule that produced it can always be read back. No language model is involved. This is Mode A: there is no training plan, and AST never chooses or swaps exercises. The rules are in the pure package (`loads.py`, `progression.py`, `outcomes.py`), and their parameters in `ProgressionConfig` (`model.py`). Strength estimates follow `ast-strength-v1` unchanged.

### Definitions

- **Group and session:** the comparison key of V0.2a (exercise, equipment or none, loading convention, execution). A session is one completed workout of the group with at least one working set.
- **Working sets:** type `working` or `amrap`, status `completed` or `failed`. A failed set counts with its completed repetitions, also 0. Warm-ups, back-off, drop and planned sets and `failed_attempt` sets are not judged. A failed maximum attempt therefore never sets the working load and never counts as a decline.
- **Working load W:** the recorded weight that most working sets share, the larger one on a tie. Only the working sets at W are judged. The `bodyweight` convention has no W.
- **Repetition range [L, U]:** the user's range for the exercise, else a default per exercise (5–8 for Barbell Bench Press, Barbell Back Squat and Barbell Deadlift, 12–20 for Captain's Chair Leg Raise and Hanging Knee Raise, user decisions; since v3 also 5–8 for Barbell Sumo Deadlift, 12–20 for Crunch, Decline Sit-Up, Back Extension, Bench Dip, Glute Bridge, Single-Leg Calf Raise and Kettlebell Swing, and 8–15 for Hanging Leg Raise and Ab Wheel Rollout), else 8–10. Ranges satisfy 1 ≤ L < U ≤ 20.
- **States of the last session S1** (S2 is the one before):
  - *top:* every judged set has at least U repetitions;
  - *below:* at least half have fewer than L;
  - *far above:* median repetitions ≥ U + 2;
  - *far below:* median repetitions ≤ L − 3.
- **Rhythm T:** the median of the last (up to) 3 gaps in days between the group's distinct training dates before the reference date. With fewer than 2 gaps, T = 7. Two workouts on one date give no gap of 0.
- **Active group:** at most max(42, 3 × T) days from S1 to the reference date. Only active groups are listed.
- **Sets:** the most common count of judged sets in the last 3 sessions, the latest on a tie. Never more than that.
- **Target RIR:** 2 for every target.

### Rules

The first rule that applies decides.

| # | Condition | Action | Target |
| --- | --- | --- | --- |
| 1 | Fewer than 2 sessions | `insufficient_data` | None |
| 2 | Exercise discomfort ≥ 2 in S1 | `hold_discomfort` | S1's load, sets and lowest repetitions |
| 3 | More than max(28, 2 × T) days since S1 | `recalibrate_break` | 90 % of the lower of W and the e1RM load (the latter only when S1 was far below the range), at least one minimum step below W, aim L |
| 3a | More than max(14, 1.5 × T) days since S1 | Rules 4–8 without a load increase | See "Gaps" below |
| 3b | No working set of S1 and S2 had a repetition (v6) | `decrease_load`; `hold_decline` without a lighter load | One available step less, aim L; see "Nothing but zeros" |
| 4 | S1 was done in another range and is not inside the present one (see "A changed range"); S1 far above; or S1 and S2 far below | `recalibrate` | e1RM load, aim L; above the range at least what rules 5 and 8 give (see "Above the range") |
| 5 | S1 top | `increase_load`, `hold_effort` or `top_no_load`; `increase_reps` while a very large step waits | The next load, aim L; see "Effort" and "A very large step" |
| 6 | S1 and S2 below at the same W | `decrease_load` | About 5 % less, aim L |
| 7 | S1 below | `hold_single_weaker` | W, aim L |
| 8 | Otherwise | `increase_reps` | W, aim lowest repetitions + 1, within [L, U] |

- **Decline:** one weaker session changes nothing. Two weak sessions in a row at the same load cut it by about 5 %, rounded down. Because both sessions must share W, a cut is followed by two more weak sessions at the new load before the next cut. On such a decline the set count follows S1 downward when S1 had fewer sets. It never rises.
- **Nothing but zeros** (v6, DECISIONS 117). There is no e1RM without a repetition, so up to v5 most of these cases had no target. When no working set of S1 and S2 had one, at whatever loads and in whatever range, the target is one available step below W: 80 kg × 0, 0 twice gives 77.5 kg. "One step" is the next load at least one minimum step lighter, or any lighter one when there is none: 11 kg beside a list of 10 and 15 kg gives 10 kg. The reason `only_zeros` names both loads, or says that nothing lighter is there. The sets follow S1 downward as on a decline. Discomfort, a break and a session of a lighter week go first, and one session of zeros changes nothing. A set with repetitions at another load means that the session was not nothing but zeros; the rules are then those of v5.
- **Stagnation:** sessions inside the range without a new top keep the load and ask for one more repetition. The reason counts the sessions at this load.
- **Effort:** RIR is optional. Every rule works on repetitions, and a missing RIR is never 0. When every judged set of a top session has a recorded RIR ≤ 1 or a failure flag, the load is held once (`hold_effort`, user decision). It rises when the next session reaches the top again, whatever its RIR. A set without RIR turns the caution off. A RIR outside 0–10 or off the 0.5 grid, or a RIR above 0 on a set flagged as failure, is ignored and reported (`rir_ignored`). The failure flag itself counts as low reserve.
- **Gaps and breaks** (user decision): thresholds follow the group's rhythm, so an exercise trained every 3–4 weeks is not held or cut every time.
  - A *gap* is more than max(14, 1.5 × T) days. In a gap the normal rules apply, but a load or repetition increase becomes `hold_after_gap`: same load, aim U after a top session, else one more repetition. Cuts still apply, and a recalibration is capped at W.
  - A *break* is more than max(28, 2 × T) days. The restart takes 90 % of a base and is a cut: at least one minimum step below W. The base is W, or the e1RM load when S1 was far below the range and that load is lighter than W. History far above the range therefore never lifts a restart to W or above: 60 kg × 15 for 8–10 restarts at 52.5 kg (review P2-1, user decision).
  - The reason `break_days` gives the days, T and both thresholds.
  - Weekly group: 15 days is a gap, 29 a break. Group with gaps of 28, 11 and 29 days (T = 28): 43 days is a gap, 57 a break.
- **A changed range** (v4, DECISIONS 107). AST does not store the range of a session. It takes the one of the last target that was saved before S1, or of the first one saved after S1 when there is none before. "Before" means that S1 could be the outcome of that target.
  - A later saved target decides nothing. **Save targets** therefore never changes a target: the load stays worked out again until the exercise is trained. In v3 the newest saved target counted, so saving took the change as done, and the page then showed another load than the saved one.
  - Example: 80 kg × 9, 9, 9 for 8–10, then the range 10–12. The target is 72.5 kg before and after saving.
- **Above the range** (v4, DECISIONS 109). When rule 4 applies and S1 is far above the range, or no set of it is below L, the target is the better one of two: the e1RM load, or what rules 5 to 8 give for S1. The better one has the heavier load, or at the same load the higher aim.
  - So more repetitions never give less than the top of the range. In v3, 12 kg × 10 for 8–10 gave 14 kg, but 12 kg × 13 stayed at 12 kg, because the e1RM load of 13.2 kg was rounded down. Above 15 repetitions there was no target at all.
  - The exceptions are those of the top: discomfort holds, a gap allows no rise, a break starts lower, and a session of a lighter week is left out. In a gap an e1RM load above W is capped at W, with the aim that rules 5 and 8 would have.
  - **A low RIR** (1 or less in every set) holds the step of rule 5 once, as at the top. It does not hold the e1RM load, which already counts every set as if nothing was left and keeps two repetitions in reserve: 12 kg × 13 at RIR 1 stays at 12 kg, and 60 kg × 12 at RIR 0 gives 62.5 kg, which that estimate allows for 10 repetitions.
  - **How large a rise can be.** The e1RM load is at most 18% above W for 8–10 (after 15 repetitions; 6.5% after 12) and 29% for 5–8. Strength and Hypertrophy limit it to 5% or one step. The step of rule 5 is the next load, however far that is: 20% from 10 to 12 kg. By AST's own estimate 12 kg then allow about 3 repetitions after 10 kg × 10, 6 after × 12 and 9 after × 15. Where the next load is a third heavier or more, it waits (see "A very large step").
  - Above 15 repetitions only rule 5 is left, so the rise is one step. That can be less than after 15 repetitions: 60 kg × 15 gives 70 kg and 60 kg × 16 gives 62.5 kg. The next session goes on from there.
  - A next load at least 10% heavier has the reason `large_step`: the page says that fewer repetitions are possible at first. With dumbbells of 12 and 14 kg that is usual. The share counts the body mass for added weight and assistance.
  - After such a step the ordinary rules go on. Two sessions below the range at the new load take it back. In the [simulation](../research/rules-after-simulation.md) a load goes up, back and up again within 8 sessions no more often than in v3.
- **A very large step** (v5, DECISIONS 113). On a stack of 5, 10 and 15 kg the load after 10 kg is 50% heavier. After 10 kg × 10, 10, 10 for 8–10 the e1RM is 13.3 kg, so 15 kg would not go up once. In v4 AST proposed it anyway, and two failed sessions took it back.
  - *When it waits.* S1 is at the top, the next available load is at least a third heavier, and the e1RM of the weakest set is below what L repetitions there need. The load stays, and the aim is one repetition more than the weakest set, also above the range. The action is `increase_reps`.
  - *When it ends.* The reason `next_load_far` names N, the number of repetitions that every set needs. N is the lowest number whose e1RM at W allows L repetitions at the next load. For added weight and assistance it is worked out with the body mass of the last session, so another body mass can move it by one. **N is never more than 20:** with 20 in every set AST proposes the next load whatever the estimate says. 20 is also the highest repetition that a range can have.

    | Range | A third heavier (15 → 20 kg) | 40% (5 → 7 kg) | 50% (10 → 15 kg) | Twice as heavy (5 → 10 kg) |
    | --- | --- | --- | --- | --- |
    | 5–8 | 15 | 16 | 18 | 20, the end |
    | 8–10 and 8–12 | 17 | 19 | 20 | 20, the end |
    | 10–12 and 10–15 | 19 | 20 | 20, the end | 20, the end |
    | 12–15 | 20, the end | 20, the end | 20, the end | 20, the end |

  - *Example.* 15 kg × 10, 10, 10 for 8–10 with 20 kg next: 15 kg, aim 11. The load rises after 17, 17, 17, because 15 kg × 17 gives an e1RM of 25.25 kg and 20 kg × 8 need 25.08 kg. After 17, 17, 16 the aim is 17.
  - *The formula above 15 repetitions.* AST shows no e1RM there, because it is not reliable. N uses the formula up to 20 all the same: it only says how far to go before a step that would otherwise be tried at once. Nothing else uses it.
  - *How much heavier* counts the body mass for added weight and assistance: 5 to 20 kg added at 80 kg are 18%, so nothing waits. Without a body mass, and for a load per side, whose bar or sled is not in the record, nobody knows the share, and the load rises as before.
  - *The other rules stay.* Discomfort, a break and a gap go first. In a gap the repetitions stay as they are, at most N: back at U the way to N would begin again. So after 10 kg × 14 and a gap the aim is 14, and after N repetitions and a gap it is N once more, and then the load rises. While a step waits, a RIR of 1 or less holds nothing, because the load would not rise anyway. After N repetitions it holds the load once, with the same aim, only when the last session at this load before was not at the top; otherwise the page had promised the step. Where N is not above the range, no page has promised anything, and the RIR holds as at every other load. Rule 4 still applies far above the range, with the median of the sets and L + 2 repetitions: when that load is the next one or a heavier one, it comes first. A load closer than one smallest step does not: after 7 kg × 13 beside a grid of 2.5 kg the e1RM allows 7.5 kg, and the load still waits for 10 kg until every set has 19. The second session of an exercise in an own plan follows the same rule, and N repetitions in the first one raise the load at once: a line can begin from a day of the other module, and its page has named N then.
  - *The way back.* After a break or two weaker sessions the lighter load can be a very large step away from the old one. On a stack of 5 kg steps 10 kg × 12 becomes 5 kg after a break, and 10 kg comes back when every set has 20 repetitions, after 13 sessions instead of 5 in v4, although it was done before. The estimate only sees the sessions with 5 kg. Loads in between, entered under the equipment, avoid it.
  - A third is a heuristic (user decision). After 10 repetitions the e1RM is 1.33 × W, so a load a third heavier would go up about once.
- **Recalibration:** used after a range change, for history far outside the range, and as a break base when it is lighter than W.
  - AST takes the median raw ensemble e1RM of S1's judged sets. Low confidence (up to 15 repetitions) is accepted and stated. The raw estimate treats RIR as 0, which errs low.
  - The load is the one that gives L + 2 repetitions under the inverse of the ensemble, rounded down to an available load. Example: 60 kg × 12 gives an e1RM of 85.2 kg and 62.5 kg for 8–10. A load that is itself available stays, whatever rest the division leaves: 80 kg × 10 gives 80 kg for 8–10 and 8–12 (v5; in v4 the rest could cost a whole step). When the estimate is below the lightest load of a device list, the target is that lightest load. A last load that is lighter still stays: after 5 kg × 9 beside a list from 10 kg on, 10 kg would be a rise that the estimate does not allow (v5).
  - Without an estimate (more than 15 repetitions, none at all, or no body mass for a body-mass convention), the result is `insufficient_data`, except above the range, where the ordinary rules decide (v4).
- **Discomfort** of 2 or more in S1 holds the group with a neutral note. It is a self-report and AST gives no medical advice.
- **Body-mass conventions:**
  - Bodyweight sets progress in repetitions only. At the top, the note says that an added-load variant is a separate exercise; AST does not switch exercises.
  - `added` steps the added kilograms.
  - `assistance` progresses by less assistance, and every rounding goes toward more assistance.
  - Cuts of 5 % and 10 % apply to the effective load (body mass ± the recorded value). Without a body mass, a cut is one minimum step.
  - Added load and assistance end at 0. A step that would pass 0 stops there, so +1 kg added can be cut to none and 1 kg of assistance can progress to none (review P3-5).

### Available loads

| Source | Candidates |
| --- | --- |
| Device with a list of loads | That list only |
| Device with an increment | Multiples of the increment, plus loads recorded in the group |
| Dumbbells, no device setting | 1–10 kg by 1 kg, 12–50 kg by 2 kg (user decision), plus recorded loads |
| Kettlebells, no device setting | 4–16 kg by 2 kg, 20–48 kg by 4 kg, plus recorded loads |
| Anything else | Multiples of 2.5 kg, plus recorded loads |

A change of load is at least the **minimum step** of the equipment type (user decision):
- 2.5 kg for barbells;
- 1 kg for dumbbells up to 10 kg and 2 kg above;
- 2 kg for everything else.

An increase takes the smallest candidate ≥ W + step, so a recorded 30 kg cannot follow 29.5 kg on a cable: the target is 32.5 kg. The one exception (v6): from a load lighter than the whole list of a device, the next one is the lightest load of the list, however close. After 9 kg with a list of 10, 15 and 20 kg it is 10 kg; in v5 it was 15 kg. For assistance that is the largest assistance of the list. A cut takes the largest candidate ≤ min(wanted, W − step). Without a candidate in that direction the load is held with a note.

### Warm-ups

Only for compound barbell exercises with the `total` convention and a target of at least 40 kg: 50 % × 5 and 70 % × 3, plus 85 % × 1 from 100 kg. Each is rounded down to 2.5 kg and is at least the 20 kg bar.

### Saved targets and outcomes

The tab **All targets** of Next workout (until V0.4 the page "Next session") computes targets on request and stores nothing. **Save targets** stores each target with:
- the rules version;
- the reference date;
- the reason codes;
- a snapshot of its inputs: the last sessions with every set, the range and its source, the load candidates, T, the body mass and the e1RM used.

The outcome of a saved target is the group's first session dated on or after the save date whose workout was not an input:

| Decision | Rule |
| --- | --- |
| Followed | Same load (within 0.01 kg; always for bodyweight) and same number of sets |
| Modified | Load within 10 % of the target, or another number of sets. For a 0 kg target (no added load or assistance), 10 % is 0, so the band is the lightest available load at least one minimum step above 0, stored with the target (review P3-4) |
| Not followed | Load further away |

- **Result:** at the target load the result is met, partly met or missed (every, some or no judged set reached the aim). At another load it is not comparable.
- **Manual decision:** the user can set the decision by hand. The computed one is kept.
- **Reference date of a save:** a save is refused when a group being saved already has a session dated after the reference date, because that session would judge the target at once. A session on the reference date is an input, so a workout entered earlier that day is fine (review P3-3).
- **Live evaluation:** outcomes are evaluated live, like every other analysis (DECISIONS 013).
- **Storage:** an outcome is stored when the user saves new targets or marks a decision.

**Limits:** these are conservative rules of thumb for one person's log, not a validated training model. The walk-forward replay in `research/` measures how often a rule agrees with what was done next on synthetic data; it cannot show that the rule improves training.

## V0.4 goal forecasting (rules `ast-forecast-v2`)

`ast-forecast-v2` (DECISIONS 110) differs from v1 only in one state of [stagnation](#stagnation): "declining" is now the neutral fact "lower". No number, forecast or limit changes.

The user accepted these rules on 2026-12-23: decisions D1–D18, proposals P1–P7 of [plans/V0.4.md](plans/V0.4.md) section 14, P5 with a clarification, and two additions (the noise limit of stagnation and goals outside the current repetition range). They are implemented in the pure package `ast_app.forecasting`, and their parameters in `ForecastConfig`, whose version every response repeats. The parameters were fixed on the synthetic demo and by reasoning before the user's history was replayed, and nothing is tuned per user (D7). An independent review on 2026-12-23 led to the fixes of [DECISIONS 066](DECISIONS.md), accepted by the user and included below; the version name stayed `ast-forecast-v1` and the configuration hash changed (V0.4 was not yet released). Strength estimates follow `ast-strength-v1` unchanged. A goal stores only its definition. Everything else is computed on request from the current snapshot (DECISIONS 013), and a forecast snapshot stores only what was shown.

**No probability.** Nothing here is a probability, likelihood or odds of reaching a goal, and no wording implies one. The page shows the required change, the observed pace, what two simple forecasts give and how wrong such forecasts were in this history, each with its counts. "Not enough history" is a normal answer with its reason.

### Goals

- **Types** (D1): *load for repetitions*, W kg for R repetitions (110 kg × 1, 90 kg × 5), and *repetitions at a load*, R repetitions at W kg (12 at 30 kg per hand; 10 pull-ups at bodyweight).
- **Group** (D3): one comparison group, chosen explicitly. W is in the group's recorded convention: total, per hand, per side, added kg or assistance kg. A bodyweight group has only repetition goals.
- **Reached** (D2): by a set of the group dated on or before the reference date, of type working, AMRAP or back-off, with status completed, at least R repetitions and a load of at least W. For assistance, at most W, because less assistance is harder. For bodyweight, any set. The first such date is the date reached; after the deadline the goal is reached late. Warm-ups, drop sets, failed attempts, failed and planned sets never reach a goal, and neither does an estimate.
- **Status**, computed on request: reached, expired (deadline before the reference date and not reached) or active. Only "abandoned" is stored.
- **Best measured result**, always shown next to the level, because a goal is reached by a measurement and not by an estimate:
  - load for repetitions: the heaviest set with at least R repetitions;
  - repetitions at a load: the most repetitions at W or harder;
  - in both cases also the heaviest set at any repetitions.

  These use the same set types as "Reached".
- Priority (1–3) orders the list. A planned frequency only feeds the schedule (D15). Goals are not in the CSV export; the SQLite backup covers them (D14).

### Series

- **Load for repetitions** (D4, P3): one point per training date, the best raw e1RM of the date. The sets are those of the V0.2a records: completed, not a warm-up or failed attempt, a known convention and an available load. The point is the ensemble of Epley and Brzycki at the completed repetitions, ignoring RIR, with normal confidence (at most 10 repetitions). Several workouts on one date give one point, and each point keeps the repetitions of its set. Body-mass conventions use effective loads under the usual policy: the latest measurement on or before the date, at most 30 days old.
- **Low-confidence fallback:** when the group has fewer than 6 normal-confidence points in the last 84 days, the group uses its fallback series. There a date's point is the highest estimate among its sets of up to 15 repetitions, normal or not (review P3-12), so a date whose only set in the current range has 12 repetitions keeps a point. The normal series uses only sets of up to 10 repetitions. Everything built on a fallback series with a low-confidence point carries `low_confidence_series`, and the chart marks those points. The fallback is decided from the data up to the reference date, also at every walk-forward origin.
- **Repetitions at a load:** one point per training date, the most repetitions in a counted set at exactly W (within 0.01 kg). For bodyweight, every set counts.
- **Current repetition range** (e1RM series only, section 14.4 of the plan):
  - The reference is the lower median of the repetitions of the last 3 points.
  - The range is the points within ±2 repetitions of the reference.
  - The level, trend, observed pace, noise band, stagnation and "new best" use only these points. The others stay on the chart, marked, and are never compared with them.
  - **A change of range** (review P2-2) needs a run of at least 2 consecutive points outside the range, on the same side, just before the points that follow the latest point outside it. It dates from the first point after that run and reports the lower median of the run's last 3 points as the repetitions before. A single test day (one single among sets of 4–8), a single AMRAP, or alternating schemes are left out of the range but are not a change.
- **Rhythm and break**, as in V0.3:
  - The rhythm T is the median of the last 3 gaps between the group's distinct training dates before the reference date, or 7 days with fewer than 2 gaps. The schedule then says that it assumes the default rhythm (review P3-4).
  - A break is a gap of more than max(28, 2 × T) days.

### Level, required change and pace

- **Current level** (D18, P2): the median of the last 3 points of the current range, or of the 1 or 2 that exist; the response gives how many (`level_points`) and the page names them. One deload, test or off day does not move it. The best measured result is a record, not a level.
- **Target value:** for load for repetitions, the ensemble e1RM of the target set at W and R. For body-mass conventions, the effective W uses the body mass on the reference date. For repetitions at a load, R itself.
- **Required change:** the target value minus the level, in kg or repetitions and in percent of the level. **Required pace:** that change per week until the deadline.
- **Observed pace:** the trend's slope per week, in kg or repetitions and in percent of the level, shown whenever the trend can be fitted. The gate decides only whether its forecast is shown. Otherwise the page says "no pace shown" with the reason.
- **Context, not a verdict:**
  - The fastest pace in the group's own history is the largest slope, in percent of the level, of the trend fitted at each earlier date of the series. Each fit is the series state at that date, built as at a walk-forward origin, and counts only where that date's own point is the last usable one.
  - It is reported with the number of fitted windows and their first and last dates. It is **comparable** only with at least 4 windows whose dates span at least 28 days (review P2-4); otherwise the page says so and gives no comparison.
  - A required pace above a comparable fastest pace carries `faster_than_history`: "faster than any 12 weeks in your history so far", with the windows behind it.
  - This covers unrealistic goals without a probability.
- **Target outside the current range** (user addition): when R differs by more than 2 from the reference repetitions, for example 105 kg × 1 against sets of 6–8, the goal carries `target_outside_rep_range`.
  - The remaining difference compares estimates across repetition ranges, so it depends on the e1RM conversion and can be understated or overstated.
  - The response quantifies this. Under each of three published repetition curves (Epley, Brzycki, Lombardi, at RIR 0) and at constant true strength, the curve gives AST's e1RM at R and at the reference repetitions. The shown difference is off by the negative of their relative offset, in percent of the level. The response gives the lowest and highest of the three. For 1 repetition against a reference of 7, the true difference is 0.2–1.9% of the level larger than shown.
  - The best measured result is shown next to it.
  - A reached goal has no such note, because it shows no remaining difference (review P3-5).

### Forecasts

- **One series state** (review P3-13): the goal page, the fastest pace and every walk-forward origin call the same functions (`state_of`, `e1rm_state`) for the points, the current range, the level and the trend. The **anchor** is the last current-range point on or before the reference date.
- **Trend** (P1), the one trend model, fixed in advance (D7): ordinary least squares of the value on the date. It uses the current-range points dated in the 84 days up to the anchor, at least 6 of them, spanning at least 42 days. The forecast is the fitted line at the target date. Flat models (moving average, exponential smoothing) are never "recent pace continues".
- **Scenarios:**
  - *No change:* a flat line at the current level.
  - *Recent pace continues:* the trend, only where it is shown.
  - *Required pace:* a line from the level at the reference date to the target at the deadline.

  None is called likely.
- **Dates:** the deadline and 4, 8 and 12 weeks after the reference date.
- **Longest horizon** (D8): min(182 days, the span of the current-range series, from its first to its last point), counted from the anchor. Beyond it, neither forecast is given; the reason names the last session and the days from it (review P3-3). A series of one session has no span and gives `single_session`. The level and the required pace stay.
- **When the trend is shown:** the goal is measurable; it is a load-for-repetitions goal; the trend can be fitted; the date is within the longest horizon; and the evidence gate passes at the forecast's horizon.
  - The forecast's horizon H is the number of days from the anchor to the target date, because the walk-forward measures from its origin's own point.
  - Horizon h of the walk-forward scores targets h to h + 7 days after the origin, so H is judged at the smallest evaluated horizon h (14, 28, 56, 84, 126 or 182 days) with H ≤ h + 7 (review P2-1). For example 28–35 days are judged at 28, 36 days at 56, and beyond 189 days no trend is shown (P5, user clarification). Each horizon has its own gate; a shorter horizon need not pass.
- **Repetition goals:** the walk-forward and its gate cover only the e1RM series. A repetition goal therefore shows the no-change scenario, the required pace and the observed pace, but no "recent pace continues" (`trend_not_validated`).

### Evidence gate and past error

- **Walk-forward** over the owner's e1RM series of every group, using only training dates on or before the reference date:
  - The series state at an origin is built only from data up to it, including the choice of the low-confidence fallback, with the functions the goal page uses.
  - An origin is the end of a training date whose own point is in its current range (the anchor is the origin), with at least 4 current-range points and a fitted trend.
  - A group whose noise band at the origin is above the stagnation limit of 10% gives no forecast from that origin (review P2-5).
  - The target is the first point **in the origin's current range** dated from 14, 28, 56, 84, 126 or 182 days after the origin up to 7 days later; points outside that range are skipped.
  - Three models at the origin: **naive**, the origin's own point (the last current-range point); the **median of 3**, the level (review P2-3); and the **trend** (P1).
  - **Confidence class** (review P2-5): each forecast belongs to the class of the origin's series, normal or low-confidence fallback. Each class has its own gates, and a goal is judged by the gates of its own series' class; the page names the class.
- **Errors** are forecast minus observed in percent of the observed value. They are pooled across groups only in percent, never in kg (D5).
- **Evidence** (P4) at one horizon and class, over the forecasts that all three models gave:
  - at least 20 forecasts;
  - at least 3 groups with at least 3 forecasts each;
  - at least 10 distinct target dates.
- **Pass:** with that evidence, the trend's skill of at least 0.10 against **both** reference models: 1 − MAE(trend) / MAE(naive) ≥ 0.10 and 1 − MAE(trend) / MAE(median of 3) ≥ 0.10 (review P2-3). The response gives, per horizon, the forecasts, groups, groups with the minimum, target dates, n per group, both skills and the decision.
- **Past forecast error** (D6, P6): at a horizon with the evidence, the median and 80th percentile of the absolute relative errors, with n, groups and target dates. The no-change line is the level, so its error is that of the median-of-3 model (review P2-3); the trend's is given only where it is shown. The chart draws ±80th percentile of the median-of-3 model around the no-change line as a labeled band. It describes how wrong such forecasts were in this history, not how likely a goal is.

### Measurability

Checked when a goal is created, while the form is filled in and on every request (P7):

| State | When | Reasons |
| --- | --- | --- |
| Not measurable | The tracker cannot follow the goal from the logs | `unknown_convention`; `reps_above_estimation_range` (load for repetitions with R > 10: offer repetitions at a load instead); `no_body_mass` (load for repetitions in a body-mass convention without a body mass on the reference date); `assistance_above_body_mass` (an assistance target at or above the body mass on the reference date leaves no load to compare, review P3-14); `deadline_passed` |
| Partly measurable | Attainment can be checked, but there is too little recent history for a pace | `few_sessions` (fewer than 6 current-range points in the last 84 days); `rep_range_changed` (fewer than 6 because of a change of range as defined above, while all points would give 6); `no_recent_session` (the last point is older than the break threshold) |
| Measurable | At least 6 current-range points in the last 84 days and a point within the break threshold | – |

Notes in any state: `low_confidence_series`, `recent_break` (a break inside the last 84 days, which the trend spans), `target_outside_rep_range` (not for a reached goal), `faster_than_history` (only against a comparable fastest pace). A measurable goal can still show no pace, for example `short_span` when its points span less than 42 days.

### Stagnation

Descriptive, per comparison group, on the current-range points of the e1RM series (D9). It answers "stalled", "lower", "not stalled" or "not assessed" with a reason, checked in this order:

1. **Not assessed:**
   - `no_estimate`: the group has no e1RM points.
   - `rep_range_changed`: fewer than 6 current-range points in the last 56 days, after a change of range as defined above, while all points would give 6.
   - `few_sessions`: fewer than 6 current-range points in the last 56 days.
   - `no_recent_session`: the last point is older than the break threshold.
   - `after_break`: suppressed for 21 days after the first session following a break.
   - `inconsistent_history` (user addition): the noise band is above 10%. For a history this noisy neither a stall nor a lower estimate is shown.
   - `no_level_before` (review P3-2): no current-range point of the last 56 days is dated at least 28 days before the reference date, so there is no earlier level to compare with.
2. The **noise band** is the group's median absolute relative change between consecutive current-range points in the last 84 days. The **decisive band** is the noise band, but at least 2% (`stagnation_min_noise_pct`, review P3-8), so that identical sets (a band of 0) do not turn a 1% dip into a lower estimate. The noise limit applies to the noise band itself.
3. The **level change** compares the level now with the level of the points of the last 56 days dated at least 28 days before the reference date.
4. **Lower:** the level is lower than before by more than the decisive band. The page says only that, "Estimate 4.3% lower than four weeks ago", and draws no conclusion.
   - Until v1 this was called "declining". In the [simulated year](../research/year-simulation.md) that word was wrong in most cases: the estimate also gets lower when a heavier load leaves fewer repetitions, or when a set stops at the target.
   - Another rule was tried for the word: the best estimate of the last four weeks against the best one of the four weeks before. It was true in 14% of its weeks, and 70% was the limit ([comparison](../research/rules-after-simulation.md)). So the word does not come back.
5. **Stalled:** none of the last 6 points set a new best of the current range, and the level changed by no more than the decisive band either way. A new best is higher than every earlier point in the range, and the first point of the range counts as its first best, so "stalled" needs at least 7 points.
6. Otherwise **not stalled**, with the condition that holds: `recent_best` (a new best within the last 6 points) or `level_rise` (no new best, but the level rose by more than the decisive band).

The output is facts, never advice: "no new best in 7 sessions since 3 Nov; estimated 1RM 102–104 kg", one value when both ends are equal, and a flag for low-confidence estimates (review P3-7). It appears on the goal page, in "Why this target" under All targets as one line for a stalled group (D10) or a lower estimate, and in `GET /analytics/stagnation`.

**The noise limit of 10%** (proposed for the user's addition, which suggested 15% as a starting point):
- On the demo every group's band is 3.7–7.1% at the end date and the pooled median is 5.4%, so 10% is about twice the noise of a periodized plan with deloads and above every demo group then.
- Over the demo history, assessed every 7 days ([research/forecast-replay.md](../research/forecast-replay.md), "Stagnation"), bands reached 13.8% at some dates, after deload weeks and the break, and 16 of 300 group-dates were not assessed for `inconsistent_history`.
- At 15%, a level fall of up to 15% in four weeks would read as "stalled" instead of "lower", which is more than a demo deload week lowers the raw e1RM (10–15%).
- A band above 10% points to mixed machines in one group, alternating heavy and light days within ±2 repetitions, or inconsistent logging. None of these is a plateau.

### Schedule and plan effectiveness

- **Schedule** (D12), descriptive:
  - the days until the deadline;
  - the sessions left at the rhythm T, ⌊days / T⌋, and at the planned frequency, ⌊days × frequency / 7⌋, when one is set;
  - the change needed per session.

  It never changes a plan or a target.
- **Plan effectiveness** (D11), for the goal's group: the saved V0.3 targets with an evaluated outcome on or before the reference date.
  - It counts those targets, those followed (the manual decision, else the computed one) and those met when followed.
  - The level change over the same period stands beside them: from the generation date of the first such target to the reference date.
  - It is shown with at least 5 evaluated targets, otherwise `few_evaluated_targets`.
  - The text says that this is an association within the user's own history, and that targets and progress influence each other.
- **Forecast snapshots** (D13): saved on request with the rules version and its configuration hash, so a forecast can later be compared with what happened. A snapshot never changes.

### Limits

These are simple descriptive forecasts on one person's sparse and noisy log. The demo history that fixed the parameters is synthetic, periodized and built with Epley, so it favours AST's own estimates. Its figures illustrate the procedure; they show neither that a model suits real training nor how likely a goal is. The gate exists so that a trend appears only where it beat "no change" in the same history. State-space, Monte Carlo, Bayesian and hierarchical models stay deferred (V1.0).

## V0.5a next workout (rules `ast-plan-v4`)

`ast-plan-v4` (DECISIONS 103) differs from v3 only in the variety rule: an own exercise rests for another own or a basic one, never for one that the owner never did. `ast-plan-v3` (DECISIONS 102) changed only which of equally similar substitutes come first. No weight, limit or load is different from `ast-plan-v2`.

AST proposes which exercises to train in the next workout, in which order and with how many sets. The load and repetitions of each exercise come from the V0.3 target. The rules spread the owner's own amount of training over the body. They are heuristics: no recovery time, medical statement or probability is involved. They live in the pure package `ast_app.planning`, their values in `PlanConfig`.

**Size.** The medians of exercises and of sets per exercise in the last 8 workouts, or 5 × 3 with fewer than 3 workouts. The usual sets are at most 8, the limit of one region. Both can be overridden.

**Need of a region.** The obliques have no share (DECISIONS 087): their sets are on the map, but decide nothing here. Each of the 15 other map regions has a weekly target: its share of the priority weights (1.0; 0.25 for forearms, traps and neck, lower back and adductors) of the owner's usual weekly sets × 2 credits. Exposure `u` is half the last 28 days and half the last 7 days, each against the target. The next set is worth weight × e^(−2u). Hip flexors give no credit to the quadriceps here.

**Skeleton** (user decision). A workout contains, in this order of priority:

1. an exercise for legs or glutes, with the quadriceps, hamstrings or glutes as a primary muscle;
2. one for the chest;
3. one for the back (lats or upper back);
4. direct work for the biceps, the triceps or the shoulders;
5. a free place, given to the largest need;
6. a second place for the arms or shoulders. Further places are free.

A workout of n exercises uses the first n places, so one of 4 exercises has no free place and with it no direct abdominal work (confirmed by the user) and no calf raise: calves and adductors do not fill the first place, they compete for a free one (user decision, DECISIONS 072). "Direct" means that the region holds the first primary muscle. In places 4 and 6 the region trained directly the longest ago comes first; the larger need decides a tie. When no exercise can fill a place (discomfort, trained directly today or yesterday, nothing available at the gym, or the limits below), the place becomes free and the proposal says why.

**Candidates.** The owner's exercises of the last 365 days, and a basic exercise (barbell, dumbbell, body weight) for a main region without a compound exercise of the history. With a gym the same preference applies to what the gym has (user decision); only where it has no own and no basic exercise for a main region does the rest of the catalog join. Every other available exercise can only be a substitute. An exercise whose equipment the gym does not have is not offered at all.

**Limits.** At most 2 exercises for legs and glutes together and 1 in each other area, no movement pattern or main region twice, at most 8 weighted sets per region.

**Variety** (user decision). The same exercise is in at most 2 of 3 consecutive workouts. An exercise of both last workouts rests when another one of the same area has its main region as a primary muscle. Only an own exercise (logged in the last 365 days) or a basic one makes it rest; the own ones come first. The rest of the catalog never does (user decision, DECISIONS 103): it stays a substitute, and an exercise without an own or a basic alternative does not rest. The one way for the rest of the catalog into the choice is a main region for which the gym has nothing own or basic, as above. The limit counts logged workouts, not proposals that were never trained.

**Rejections** (user decision, DECISIONS 072). A rejected exercise loses value for 28 days, most on the first. When nothing else in the choice trains its main region directly, alternatives join: basic exercises, and without those the rest of the catalog, because here the owner asked for something else; only with equipment that the gym has. Other rejected exercises are no alternative. The rejected one stays in the choice, so it can return at once when it is worth clearly more or nothing else is there: in 60 random synthetic histories 2% of the rejected exercises did (15% before the rule), and 5% at a gym with only barbells, dumbbells and body weight (22% before).

**Selection.** Greedy, then swaps of single exercises, always with every place filled that can be filled. The value of a workout is the value of its sets plus small bonuses for the owner's regular exercises and the previous proposal, a penalty for starting an untrained region with an isolation exercise, and a rejection penalty that fades over 28 days. All values are in [the plan](plans/V0.5.md), section 3.

**Untrained regions.** A region without a set for more than 28 days starts with 2 sets at RIR 3 and never more load than last time.

**Substitutes.** Up to 2 per exercise, by similar muscles, with a small disadvantage for an exercise that is neither the owner's nor a basic one. A substitute keeps the place filled and the limits and has its own V0.3 target or no load. Of equally good ones, those on equipment that neither the exercise nor a better substitute uses come first (since `ast-plan-v3`): a taken machine is the usual reason to swap.

**Stability.** A saved proposal is shown again until the logged sets, the gym or its equipment, the size, the rules or a chosen date change, or more than 28 days (or twice the usual gap, when longer) have passed since the last workout. A new one gives the reasons and the exercises that changed.

**Decisions and outcome.** An exchange replaces one exercise by an offered substitute and keeps the others; it must still satisfy the limits. A rejection lowers the value only of the exercises the owner marks.

**The workout behind an outcome** (user decision, DECISIONS 072) is the first one dated on or after the day the proposal was saved, that the proposal did not know and that is not older than the last one it knew.

- *Late entry:* the date of the workout decides, not the time of entry. A workout done after the saving counts, however late it is entered. One done on an earlier day never does; it only changes the history, so the waiting proposal is made again.
- *Older proposal:* the outcome is computed on each request. A forgotten workout between the saving of an older proposal and its outcome becomes the outcome, because it came first. One from before the saving changes nothing.
- *Same day:* a workout has a date and no time, so one done in the morning also counts for a proposal saved in the evening, when it is entered after it.
- *Two workouts on that day* (user decision, 2026-12-27, DECISIONS 096): the one that fits the proposal best is compared with it. That is the one that covers the most of its exercises, as proposed or with another exercise in their place. If two cover as many, it is the one with more of them as proposed. If they still fit equally, it is the one that was entered first. The day goes before the fit: a workout of a later day is never compared instead, however well it fits. For a module of an own plan the workout entered first counts, because the order of the plan follows the workouts as they were entered.

The outcome compares that workout with the proposal: an exercise is trained, substituted (by a listed substitute, else by another exercise with the same main region) or not trained. It describes what happened and changes no rule.

**Checks.** On the demo: 59 proposals, no broken limit according to an independent checker, no gap to the exact optimum ([report](../research/planning-replay.md)). This says that the rules do what they state, not that they train better than another plan.

## V0.5b training profiles

A profile is a named, versioned set of starting values for the proposals, the targets and the levels of the map. It holds only what differs from the rules above, so **Hybrid**, the default, holds nothing and gives the same results as before the profiles. The values are heuristics with sources in [SOURCES.md](SOURCES.md#training-profiles-v05b); no profile is a medical or a personal recommendation.

| Value | Hybrid | Strength | Hypertrophy | Maintenance |
| --- | --- | --- | --- | --- |
| Region weight 1.0 | 11 regions | chest, shoulders, lats, upper back, glutes, quadriceps, hamstrings | the 11 regions of Hybrid | as Hybrid |
| Region weight 0.5 | – | biceps, triceps, abdominals, lower back, calves | forearms, traps and neck, lower back, adductors | – |
| Region weight 0.25 | forearms, traps and neck, lower back, adductors | forearms, traps and neck, adductors | – | as Hybrid |
| Bench press, back squat, deadlift, sumo deadlift | 5–8 | 3–6 | 6–10 | as Hybrid |
| Other compound lifts with free or added weight | 8–10 | 5–8 | 8–12 | as Hybrid |
| Isolation with a load, Cable Face Pull | 8–10 | 8–10 | 10–15 | as Hybrid |
| Hanging knee raise, captain's chair, crunch, decline sit-up, back extension, bench dip, glute bridge, single-leg calf raise, kettlebell swing | 12–20 | 12–20 | 12–20 | as Hybrid |
| Hanging leg raise, ab wheel | 8–15 | 8–15 | 8–15 | as Hybrid |
| All others | 8–10 | 8–10 | 8–12 | as Hybrid |
| Sets per exercise | last workouts | 4 | 4 | 2 |
| Map: moderate from / high above | 10 / 20 | 5 / 10 | 12 / 20 | 3 / 9 |

Three compound lifts with free weights keep the range of "All others" in Strength on purpose: the press behind the neck and the upright row, where a heavy load bothers many shoulders, and the goblet squat, which the arms limit before the legs. The versions are `strength-v2` and `hypertrophy-v2` since version 2 of the starter catalog; the ranges of the first catalog did not change.

**Order.** A choice for one workout goes first, then the owner's value or range, then the profile, then the environment, then the default or the medians of the last workouts.

**Weekly target.** The target of a region spreads the owner's usual weekly sets by the weights. The usual sets follow the number of sets in use, so with 4 sets the targets are higher and with 2 sets lower, while the number of exercises and workouts stays the owner's.

**Change of a profile.** Saved targets, proposals and goals keep the rules they were made by, which are named with each of them. A changed range follows rule 4 of V0.3. The load is worked out again from the estimated 1RM when the last session lies far outside the new range, or when it lies outside it and was done in another one, as the saved targets tell. Otherwise it goes on from the last load.

**No sudden jump.** In Strength and Hypertrophy a load that is worked out again (`recalibrate`) is at most 5% above the last working load, or one step above it when 5% is less than a step (`rise_limited`, DECISIONS 090). With body mass the 5% count on the effective load. Example: after 100 kg × 8, Strength (3–6) gives 105 kg and not 107.5 kg; if that is too light, the next sessions raise it further. A lower load is not limited. Hybrid and Maintenance use `ast-progression-v4`, which has no such limit, so a return from Hypertrophy can raise a load by more, as after a change of an own range.

**Not in a profile:** the skeleton, the limits of a workout, rest between workouts, the target RIR, the number of exercises, and everything about goals and records.

**Checks.** On the demo, 59 proposals of each profile: no broken limit and no gap to the optimum ([report](../research/profile-replay.md)). The demo followed no profile, so this says nothing about an effect of training.

## Own training plan (rules `ast-own-plan-v5`)

The owner's plan decides the exercises, the sets, the ranges and the order. AST adds loads, exercises for a muscle, substitutes and notes, with the rules above. For a muscle it takes an own exercise, then a basic one, each first when no other module has it. One from the rest of the catalog comes only when neither is left (`ast-own-plan-v2`, DECISIONS 103; in v1 it came before an own exercise of another module). The obliques are a muscle like the others here, although they have no share in a proposal without a plan: the plan goes first (v5, DECISIONS 120; before, such a line stayed empty). The design with its reasons is [own-plan.md](plans/own-plan.md) (DECISIONS 093).

**Which module a workout was.** A line counts as trained when the workout has its exercise, a similar one (the similarity of the V0.5 substitutes) or, for a muscle, an exercise with that main region. For the forearms and the lower back any primary muscle counts, because a hammer curl or a deadlift trains them together with something larger. One exercise counts for one line. The exact exercise goes before a similar one, as described below. The module with the largest share of its lines wins, from one half on. With equal shares the one that explains more of the workout wins, then the one with more lines trained as written. If two are still equal, AST asks; only an accepted proposal for one of them answers without asking. A correction by the owner goes before everything.

**The exact exercise goes before a similar one** (DECISIONS 094). An exercise that the plan names in one module belongs there. It never counts as a similar one in another module, also when its own module stays below one half. Example: module A is a bench press and a row, module C a pull-up, a curl and a leg curl. Pull-ups are similar to a row, but C names them. A workout with nothing but pull-ups is therefore nothing of A and one of three lines of C, so it changes nothing. Three things stay as they were:

- An exercise that the plan does not name counts as a similar one, and an exercise that several modules name counts in each of them.
- What the owner chose in an accepted proposal of the module, with **Busy**, **Use instead** or because the gym lacks the planned exercise, counts for its line, also when another module names it.
- For a line with a muscle, an exercise named in another module counts only when something else of this module was trained too. Squats and pull-ups are then a day of squats and back; pull-ups alone are not.

**What is next.** The place in the order after the last counted workout, by date. If another module was trained, the order goes on from its nearest place, and the modules in between are named as skipped. A module that is not in the order moves nothing. Only completed workouts after the last one known when the plan was saved count. Nothing is stored but the corrections.

**Loads.** The V0.3 target with the range of the line. When this range differs from the one used so far, V0.3 works the load out again (DECISIONS 048). After a single session it is worked out from that result: e1RM and two repetitions above the lower end of the range. Without a break that never lowers the load when no set was below the range, or when the result was far above it (DECISIONS 115). Where the estimate is not heavier, the load then stays, and the aim is one repetition more than the weakest set, up to the top. 80 kg × 9, 8, 8 in a plan with 8–12 gives 80 kg, aim 9, although the estimate alone gives 75 kg; 80 kg × 10, 10, 10 gives 80 kg, aim 11; 80 kg × 9, 9, 7 gives 77.5 kg. Without a session there is the owner's `start` load or none, and the last recorded results in at most two similar exercises stand beside it: same movement pattern and mechanics, a cosine of the muscle weights of at least 0.8, trained in the last 365 days. No load is estimated from them. [The study](../research/careful-start-replay.md) found no kind of pair that is reliable enough.

**The same exercise as a heavy and a light one** (DECISIONS 108). When the plan names an exercise with two or more different ranges, each line reads only the sessions of its own range. A workout that counted as one of these modules belongs to the range of its line. A workout since the plan was saved that counted for no line, because it was outside the plan, fits two modules, or had the exercise as something more in a third module, is given to a line by its result:

- A working load within 10% of the last one of exactly one line belongs to that line.
- Otherwise the nearest load and the nearest repetitions have to agree. If they do not, the workout belongs to no line and changes no load. Where both modules have the same exercises and the next loads are far apart, both lines come to the same load, and a result between their repetitions then stops both: on a stack 5, 10, 15 kg with 8–10 and 12–15, 10 kg asks for 13 and 14 repetitions again and again. An answer to the question which module it was, or an accepted proposal, lets both go on.
- While a line has no session of its own, the repetitions decide, but not for another line whose load is far away.
- After a change of the plan the ranges of that day decide, as for a workout that counted: the line goes on from it, and its load is worked out again for the new range. Without two ranges on that day the lines of now decide.

So a light workout does not take the heavy line down, and a heavy one does not move the light line up. A lower result in the module itself works as always. **A break or a gap** is the longest time without the exercise since the last session of the line, and every day with it in its comparison group counts, in whatever line (DECISIONS 115): whoever went on in another range had no break. A light day every week leaves the heavy line where it was. A time off that was real stays one at first: after 60 days without the bench press and one light day, the heavy line still restarts lighter on its own first day. It is over when the exercise was done on as many days since as one round of the plan has it, at least three, lighter ones not counted. So each line starts lighter once and later sessions do not, also in the order A, B, A, C or with four modules. Three is a heuristic. The time is compared with the rhythm of the line. A lighter session divides it like any other, so 40 days with one in the middle are a gap of 20 and no break. An exercise in one module only, or with equal ranges, is not touched by this. 10% is a heuristic: it is what the rule for a break takes off, and two lines closer than that are told apart by the repetitions. The workout stays in history, records and progress of the exercise in every case.

**Where a line begins** (`ast-own-plan-v4`, DECISIONS 114). Workouts from before the plan was saved belong to no line. In v3 a heavy and a light line of a new plan therefore both began from the last one. Now a line without a session of its own goes on from the last session that fits it:

- *Fits* means that the median repetitions of the working sets are in the range of the line, in the last 90 days, the 90th included. A session of a lighter week counts only when it was done as an ordinary one ("A lighter week by hand").
- *A very large step.* Where the next load is a third heavier or more, AST itself asks for more repetitions than the range has. Later sessions that did so with the same load therefore go on from the one that fits: after 3 kg × 10, 11, 12, 13 and 14 with 4 kg next, a line of 8–10 begins with 3 kg, aim 15.
- The target is then the one that V0.3 gives when this session is the last one, done in the range of the line: 100 kg × 9, 9, 8 begins a line of 9–12 with 100 kg, although one set is below, when the exercise has an older session too. As the only one it is worked out again like every single session with a set below the range, and gives 92.5 kg. The later sessions are passed over: those of the other kind, and also those of the same kind that did not reach the range or went above it. After 100 kg × 6 and three later days with 4 repetitions a new line of 5–8 begins with 100 kg, aim 7; two weaker sessions of its own then lower it as always. The reason `plan_line_start` names the day when it is not the newest one.
- *A break* is the longest time without the exercise since that session, as above (DECISIONS 115). A light line that begins from a day 40 days ago goes on with its load when the exercise was heavy every week since. The rhythm is that of all its sessions. *Discomfort* in the newest session still holds the load, also when it belongs to another line; once the line has a session of its own, the page only warns of that. An older one does not, also when the line begins from that day.
- A workout that counted as the other module can begin a line too, but only when its repetitions are outside the range of that module and inside this one: 95 kg × 10, 10, 10 on a day of 5–8 begins a line of 10–12.
- When nothing fits, the last session of the exercise decides, worked out for the range of the line. That can be one of the other module: in v3 the last one from before the plan decided then, and an exercise trained every week could restart as after a break.
- Example: 100 kg × 6 ten days ago, 75 kg × 11 seven days ago and 100 kg × 6 three days ago. In a new plan 5–8 begins with 100 kg, aim 7, and 10–12 with 75 kg, aim 12. In v3 the light line began with 82.5 kg, worked out from the heavy day.
- An exercise in one module, and equal ranges, begin from the last session as before.

**A target load as steps** (DECISIONS 097). `target 100` means what a goal means: 100 kg or more for at least the lower end of the range in one completed set that is no warm-up. The steps are the loads that V0.3 could give one after the other: the same device list, grid or ladder, the same minimum step.

- *Start.* The hardest set with enough repetitions from before the target was written. If there is none, the best one of the first day that has such a set. If no set ever had enough repetitions, the way begins with the load of the next workout. A new range or another module does not make a target new; another load or another exercise does.
- *Done and next.* A step is done from the first set with enough repetitions at its load or a harder one, and stays done after a break. The next step is the first one that is not done. The load of the next workout stands beside it and can be lower.
- *Clearly lower now* (DECISIONS 100). A result counts for good, and the page says when it is not the level of today: the load of the next workout is then more than one available step below the best result that did a step, and at least 10% lighter. For added weight and assistance this is a tenth of the whole load with the body mass; without a body mass the steps decide alone. A result above the target is compared as if it were the target. 10% is a heuristic: a set to the lower end of the range is about 5% heavier than the workouts with two repetitions in reserve that belong to it, and the rule for a break takes 10% off.
- *End.* The first available load that reaches the target. If the target is not one of the available loads, or the list of the device ends before it, the page says so.
- *No steps.* A target that was done before it was written names that set with its date, however long ago it was, and says when the next workout is lighter. Without a completed set there is nothing to start from. When the exercise is now logged in another way than the target is written, for example without added weight, the two are not compared.
- *Assistance* is mirrored as everywhere: less is harder, down to none.

**Is the pace enough?** (DECISIONS 098). Only for a target with a date, `target 100 by 2027-03-31`, that is not done yet. V0.4 works out both numbers exactly as for a goal with this date, in e1RM: the needed pace from the level of the last three sessions to the target, and the recent one from the last 12 weeks.

- *Answer.* The recent pace divided by the needed one: above 1.1 it is faster than needed, from 0.9 to 1.1 about as needed, below 0.9 slower. This compares the past with the date. There is no chance of success, no expected value and no expected day.
- *Too little data.* A recent pace needs 6 sessions over at least 6 weeks within the last 12. The page says how many are missing at least: the larger of the missing sessions and of the missing weeks at the rhythm of the last sessions, one a week before there is such a rhythm. After a break at least one is always missing. If the sessions are so far apart that 12 weeks never hold 6 of them, it says that instead.
- *No comparison.* The e1RM level is at the target already, and only the set itself is missing; the date is today or has passed; or V0.4 cannot estimate the target, for example with more than 10 repetitions or without a body mass for added weight.
- *Notes* of V0.4 stay beside the answer, for example that the target is outside the repetitions trained so far.

**A target decides nothing.** No rule for the next workout reads it, and a new target or date leaves an accepted workout as it is. A test compares the workouts of a plan without targets with those of the same plan with low, near and far targets on every line; another one adds dates.

**Hints for the plan** (DECISIONS 099, 100). They only offer changes. At most three are shown: first a lasting swap, then muscles that the round leaves out, then those with the smallest part of their share.

- *The sets of a round.* Every module as often as it comes in the order. A set counts for a region with the largest weight among its muscles there, 1 for a primary and usually 0.5 for a secondary muscle, as in the V0.5 proposals. A line with a muscle counts with the exercise that it has in the next workout, and a line without sets with the usual number.
- *The share.* Sets of the round × 2 weighted sets × the weight of the region / the sum of the weights. The weights are those of the training profile. So the plan is only compared with itself: a plan with twice the sets has twice the share.
- *Few sets.* Below 60% of the share, a heuristic, and only when at least 2 sets are missing. The forearms, the traps, the lower back and the adductors never get a hint, in any profile (user decision): they are mostly trained along the way.
- *Left out.* The same with no weighted set at all.
- *Hidden.* A hidden hint stays away until the plan changes in what it is about: for a muscle its weighted sets in a round, where a line without sets and a line for a muscle count as they are written; for a lasting swap the exercise in its module. Both versions are compared with the muscles that the library has now, so an edit of an exercise brings nothing back.
- *A lasting swap.* In the last three workouts that trained the line of a named exercise, it was the same other one each time. Workouts that left the line out do not count.
- *What is offered.* More sets on a line that trains the region directly, up to 5, or a new line for the muscle with 2 to 5 sets in a module that does not, first where its neighbours are trained. Each offer shows the share with the change, which also counts the longer round.
- *Before the plan is saved.* The same rules read the form and pasted text, so the hints are those that the plan will have once it is saved. They wait until every module of the order has a line, because an empty module would make everything look left out that it is going to train. For a change of a saved plan, its workouts still count for a lasting swap.

**The share is a heuristic and no recommended volume.** It spreads the sets that the owner has chosen evenly over the body, by weights that somebody chose. It does not know how much training is enough, and nothing in the literature supports 60% as a limit; the page says so beside the hints. No hint is shown as a warning, and none keeps a plan from being saved.

**A preview over 8 weeks** (DECISIONS 127). It applies the rules of this page again and again under an assumption, and adds none. It is no forecast.

- *The assumption.* Training days 1 and 4, 1, 3 and 5, or 1, 2, 4 and 5 of each week, counted from the first workout, which is never in the past: a waiting proposal of an earlier day is trained today. A set as aimed has the shown load, the repetitions aimed at (without an aim, the lower end of the range) and the reserve aimed at. With missing repetitions, every third time an exercise comes its last set has 2 less and RIR 0. The week off is week 5. Each workout counts for its own module, as an accepted proposal does.
- *No load.* An exercise without a load is trained with one that nobody knows. It counts for the order, the days and the muscles, and has no number in any week.
- *What it cannot say.* Whether somebody can lift these loads. Every set is assumed to be done, so the loads rise as fast as the rules allow.
- *Check.* The same workouts, accepted and saved one after the other in a temporary database, give the same answers of Next workout: for the plan of the demo, two examples and every template.

**Exercises for a muscle.** Chosen once by the values of the V0.5 selection and then kept, so that the results can be compared. A swap for one workout does not change that.

**Sets.** Those of the plan, also when V0.3 suggests fewer; then a note says so. Discomfort never removes an exercise that the plan names: it stays with a warning.

**Comparison groups.** A line continues the group of the exercise that was trained last. A plan never starts another group for an exercise with history.

**Checks.** A test compares the two examples of the plan, with every load and substitute, with what the demo gives. On the demo and on the user's history two rounds of a plan with the most trained exercises started no new group for an exercise with history. These checks say that the rules do what they state, not that they train better than another plan.

## A lighter week by hand

The owner switches it on, for up to 7 days (DECISIONS 105, [design](plans/lighter-week.md)). AST never suggests one, does not judge fatigue and does not say that such a week helps. It is an input of the rules, like the history, and no version of them. Without a lighter week every result is as before.

**The lighter workout.** The rules make the ordinary workout first. Then each of its exercises and substitutes is lowered:

| | Default | Can be |
| --- | --- | --- |
| Sets | 60% of the ordinary number, rounded; at least one less, and at least 1 | 30–80% |
| Load | 90% of the ordinary one, rounded down to an available load, at least one step lighter | 50–95% |
| Repetitions | As on an ordinary day; the lower end of the range where no lighter load exists, as with body weight alone | – |
| RIR | At least 4 | – |

- Example: 4 × 6 at 100 kg, RIR 2 becomes 2 × 6 at 90 kg, RIR 4.
- Added weight and assistance: the share counts for what is lifted together with the body mass, as in every reduction of V0.3. Without a body mass the load falls by one step.
- **A load above the last one.** Where the rules work the load out again, for example after sets of 14 for a range of 4–6, even 90% of it can be above the last ordinary load. The lighter workout then has at least one set less than the usual number, so that it is not read as a heavier workout in spite of the week. With one usual set the last ordinary load stays. Example: 3 × 14 at 80 kg so far and 5 × 4 at 102.5 kg in the plan become 2 × 4 at 90 kg, and after the week the target is again 5 × 4 at 102.5 kg.
- **The shares are a heuristic.** Coaches describe fewer sets, fewer repetitions or both, and no study gives the best amount ([SOURCES](SOURCES.md#a-lighter-week)).

**What is set aside.** A session dated in a lighter week is not read by the progression (V0.3), by the level, trend and pace of a goal, by stagnation (V0.4) and as the outcome of a saved target, which waits for the next ordinary session. So the target after the week is the one from before it. The explanation names how many sessions were left out (`lighter_sessions`).

- **A heavier workout in spite of the week counts.** A session is an ordinary one when it has the usual number of sets, and a heavier load than the last ordinary session or, at the same load, more repetitions in its weakest set. It can raise the next load.
- **No decline from a lighter week.** A load falls after two weaker sessions only when both are ordinary ones by their dates.
- **First sessions.** An exercise without an earlier ordinary session has nothing to return to. Its first session of the week is then its beginning, and a later one of the week counts when it is a heavier one.
- **Breaks.** A gap or a break is the longest time without the exercise since the last ordinary session, so the lighter sessions divide it. A break right after the week is a break as always. The rhythm that judges it is the one from before the week until the next ordinary session. Otherwise a lighter session after a long time without the exercise would raise the usual gap, and the break would become a gap with the full load.
- **Discomfort** recorded in the week still holds the load.
- **An own plan with another range.** Whether the range changed follows from the last session that the rules read, not from a lighter one after it. A module whose only session is a lighter one goes on from the ordinary sessions of the other module with this exercise.

**What reads everything:** records, the strength chart, volume, the muscle map, goals reached, the steps to a target load, and in the proposals the balance of the regions, variety and the days between workouts. The usual number of exercises and sets comes from workouts outside such weeks, the usual number of workouts a week from all. The order of an own plan follows every workout.

**From the date alone.** Nothing is stored in a workout, so one that is entered later or moved to another day belongs to the week that has its date. A changed, ended or undone week changes the reading of its workouts at once. A proposal that waits is then made again and says why (`lighter_week_changed`).

**Checks.** Without a week: every answer of the API on the demo is the one of the version before, apart from the new empty fields. On random histories, lighter sessions put between two ordinary ones do not change the next target. They say that the rules do what they state, not that such a week does any good.

## Planned muscle, fatigue and decisions

The Exercise–Muscle matrix (stored since V0.1.1) assigns 1.0 for primary and 0.5 for secondary sets by default, and 0.0 for unassigned muscles. Coefficients need not sum to one. They allocate counts for comparison across days. Direct sets, weighted sets and volume load are defined above (V0.2b), and body regions under V0.2c. Goal attainment, estimated stimulus, balance and fatigue are later work with their own definitions and legends. No EMG, hypertrophy or atrophy measurement is implied by these assignments.

A candidate fatigue score for muscle m at time t is `F_m(t) = Σ L(j,m) × exp(−(t−t_j)/tau_m)`. Use time in days, positive configurable decay `tau_m` and a documented heuristic session contribution informed by sets, effort, RIR and performance. Assess readiness and workout spacing separately before combining signals. Report low, moderate, high or insufficient data. A sustained pattern can support a deload suggestion. A recorded exercise discomfort of 2 or more holds progression for the affected group (V0.3). This score measures no clinical state or injury likelihood.

Fixed-plan progression is defined in "V0.3 adaptive progression" above, and goal forecasts in "V0.4 goal forecasting". For adaptive selection, measure how often solutions meet equipment, time, volume, balance and continuity constraints.

## Validation and research

Use MAE and RMSE only against credible measured references and record subgroup, equipment, rep range and sample counts. Use walk-forward splits with no future feature or label leakage. Compare recommendation parameters with outcomes and count rep/RIR target attainment, rule stability, alias ranking precision and optimization feasibility. Use synthetic data for boundary and sensitivity tests. Reserve empirical claims for appropriately sampled observations with known limitations. See [research workflow](../research/README.md) and [sources](SOURCES.md).
