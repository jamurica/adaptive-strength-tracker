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

Body mass comes from the latest measurement with a body mass on or before the training date and at most 30 days older by default (`AST_BODY_MASS_MAX_AGE_DAYS`). Without one, every body-mass-dependent result is "no data" and the set is counted under `no_body_mass`. It is never zero. Equipment mechanical ratio is not applied: AST compares loads as recorded.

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

Historical records, current strength and trend are distinct quantities. V0.2a reports only records and per-set estimates, and V0.2b adds per-session bests and descriptive period comparisons. Neither is a current-strength estimate or a trend. Before choosing current-strength and trend estimators, evaluate session medians or quality-weighted summaries and EWMA on chronological data. An optional later comparator is Lombardi, `w × n^0.10`.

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

### Dashboard indicators

The dashboard repeats a few of these values, computed by the same rules (`overview.py`):

- sessions and counted sets in the last 28 days against the 28 days before, with the difference of the totals, which is always computed (totals, above);
- the five muscles with the most weighted sets in the last 28 days, with their direct sets;
- the latest session of the three most recently trained comparison keys within 365 days, with its best load (measured) and best e1RM (estimated).

## V0.2c muscle map (rules `ast-muscle-map-v1`)

The map shows weighted sets per week for 15 body regions. Which sets count, the assignment weights and the handling of missing assignments are those of "Which sets count toward volume" and "Weekly volume per muscle" above. The calculation is in `muscle_map.py`, and the regions and limits are in `MuscleMapConfig` (`model.py`).

### Regions

Every muscle of the 21-entry vocabulary belongs to exactly one region:

| Region | Muscles |
| --- | --- |
| Shoulders | anterior, lateral and posterior deltoids, rotator cuff |
| Traps and neck | trapezius, neck |
| Glutes | glutes, abductors |
| Quadriceps | quadriceps, hip flexors |
| Chest, biceps, triceps, forearms, abdominals, lats, upper back, lower back, hamstrings, adductors, calves | one muscle each |

The vocabulary has no obliques. The map therefore has no region for them, and the side of the trunk is a neutral part of the drawing. It does not mean that the obliques were not trained.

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

The level is decided on the value as it is shown: weighted sets per week rounded half up to 0.01 (DECISIONS 043). So the number and the legend never disagree. 9.5 is low and 20.5 is high. 9.995, possible over 28 days with custom weights, is shown as 10 and is moderate, and 20.005 is shown as 20.01 and is high. A value that rounds to 0, possible only with very small custom weights, is shown as 0 and is none, although sets were counted. `AST_MUSCLE_MAP_MODERATE_FROM` and `AST_MUSCLE_MAP_HIGH_ABOVE` change the two limits, with at most two decimal places, and every response repeats the values used.

**The levels are a heuristic for the amount of logged volume.** The limits are round numbers chosen for display, the same for every region and person. They do not measure overtraining, fatigue or recovery, and red is not a warning. Fatigue and readiness belong to V0.5 with their own definitions.

### Effort split

Next to the value, the map splits a region's counted sets by recorded RIR: 4 or less, over 4 and not recorded. The three parts are whole sets and add up to the region's counted sets. A missing RIR is its own part and never counts as 0, also for a failed set. The split does not change the value or the color: a set far from failure counts as much as a hard one. A mode that counts only hard sets is planned (ROADMAP).

## V0.3 adaptive progression (rules `ast-progression-v1`)

For every comparison group trained recently, AST proposes the next session's target: load, sets, repetition range and aim, target RIR and, for heavy barbell lifts, warm-ups. Each target comes with reason codes, so the rule that produced it can always be read back. No language model is involved. This is Mode A: there is no training plan, and AST never chooses or swaps exercises. The rules are in the pure package (`loads.py`, `progression.py`, `outcomes.py`), and their parameters in `ProgressionConfig` (`model.py`). Strength estimates follow `ast-strength-v1` unchanged.

### Definitions

- **Group and session:** the comparison key of V0.2a (exercise, equipment or none, loading convention, execution). A session is one completed workout of the group with at least one working set.
- **Working sets:** type `working` or `amrap`, status `completed` or `failed`. A failed set counts with its completed repetitions, also 0. Warm-ups, back-off, drop and planned sets and `failed_attempt` sets are not judged. A failed maximum attempt therefore never sets the working load and never counts as a decline.
- **Working load W:** the recorded weight that most working sets share, the larger one on a tie. Only the working sets at W are judged. The `bodyweight` convention has no W.
- **Repetition range [L, U]:** the user's range for the exercise, else a default per exercise (5–8 for Barbell Bench Press, Barbell Back Squat and Barbell Deadlift, user decision), else 8–10. Ranges satisfy 1 ≤ L < U ≤ 20.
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
| 3 | More than max(28, 2 × T) days since S1 | `recalibrate_break` | 90 % of the lower of W and the e1RM load (the latter only when S1 was far outside the range), at least one minimum step below W, aim L |
| 3a | More than max(14, 1.5 × T) days since S1 | Rules 4–8 without a load increase | See "Gaps" below |
| 4 | Range changed since the last saved target and S1 not inside it; S1 far above; or S1 and S2 far below | `recalibrate` | e1RM load, aim L |
| 5 | S1 top | `increase_load`, `hold_effort` or `top_no_load` | The next load, aim L; see "Effort" |
| 6 | S1 and S2 below at the same W | `decrease_load` | About 5 % less, aim L |
| 7 | S1 below | `hold_single_weaker` | W, aim L |
| 8 | Otherwise | `increase_reps` | W, aim lowest repetitions + 1, within [L, U] |

- **Decline:** one weaker session changes nothing. Two weak sessions in a row at the same load cut it by about 5 %, rounded down. Because both sessions must share W, a cut is followed by two more weak sessions at the new load before the next cut. On such a decline the set count follows S1 downward when S1 had fewer sets. It never rises.
- **Stagnation:** sessions inside the range without a new top keep the load and ask for one more repetition. The reason counts the sessions at this load.
- **Effort:** RIR is optional. Every rule works on repetitions, and a missing RIR is never 0. When every judged set of a top session has a recorded RIR ≤ 1 or a failure flag, the load is held once (`hold_effort`, user decision). It rises when the next session reaches the top again, whatever its RIR. A set without RIR turns the caution off. A RIR outside 0–10 or off the 0.5 grid, or a RIR above 0 on a set flagged as failure, is ignored and reported (`rir_ignored`). The failure flag itself counts as low reserve.
- **Gaps and breaks** (user decision): thresholds follow the group's rhythm, so an exercise trained every 3–4 weeks is not held or cut every time.
  - A *gap* is more than max(14, 1.5 × T) days. In a gap the normal rules apply, but a load or repetition increase becomes `hold_after_gap`: same load, aim U after a top session, else one more repetition. Cuts still apply, and a recalibration is capped at W.
  - A *break* is more than max(28, 2 × T) days. The restart takes 90 % of a base and is a cut: at least one minimum step below W. The base is W, or the e1RM load when S1 was far outside the range and that load is lighter than W. History far above the range therefore never lifts a restart to W or above: 60 kg × 15 for 8–10 restarts at 52.5 kg (review P2-1, user decision).
  - The reason `break_days` gives the days, T and both thresholds.
  - Weekly group: 15 days is a gap, 29 a break. Group with gaps of 28, 11 and 29 days (T = 28): 43 days is a gap, 57 a break.
- **Recalibration:** used after a range change, for history far outside the range, and as a break base when it is lighter than W.
  - AST takes the median raw ensemble e1RM of S1's judged sets. Low confidence (up to 15 repetitions) is accepted and stated. The raw estimate treats RIR as 0, which errs low.
  - The load is the one that gives L + 2 repetitions under the inverse of the ensemble, rounded down to an available load. Example: 60 kg × 12 gives an e1RM of 85.2 kg and 62.5 kg for 8–10.
  - Without an estimate (more than 15 repetitions, or no body mass for a body-mass convention), the result is `insufficient_data`.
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

An increase takes the smallest candidate ≥ W + step, so a recorded 30 kg cannot follow 29.5 kg on a cable: the target is 32.5 kg. A cut takes the largest candidate ≤ min(wanted, W − step). Without a candidate in that direction the load is held with a note.

### Warm-ups

Only for compound barbell exercises with the `total` convention and a target of at least 40 kg: 50 % × 5 and 70 % × 3, plus 85 % × 1 from 100 kg. Each is rounded down to 2.5 kg and is at least the 20 kg bar.

### Saved targets and outcomes

The "Next session" page computes targets on request and stores nothing. **Save targets** stores each target with:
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

## Planned muscle, fatigue and decisions

The Exercise–Muscle matrix (stored since V0.1.1) assigns 1.0 for primary and 0.5 for secondary sets by default, and 0.0 for unassigned muscles. Coefficients need not sum to one. They allocate counts for comparison across days. Direct sets, weighted sets and volume load are defined above (V0.2b), and body regions under V0.2c. Goal attainment, estimated stimulus, balance and fatigue are later work with their own definitions and legends. No EMG, hypertrophy or atrophy measurement is implied by these assignments.

A candidate fatigue score for muscle m at time t is `F_m(t) = Σ L(j,m) × exp(−(t−t_j)/tau_m)`. Use time in days, positive configurable decay `tau_m` and a documented heuristic session contribution informed by sets, effort, RIR and performance. Assess readiness and workout spacing separately before combining signals. Report low, moderate, high or insufficient data. A sustained pattern can support a deload suggestion. A recorded exercise discomfort of 2 or more holds progression for the affected group (V0.3). This score measures no clinical state or injury likelihood.

Fixed-plan progression is defined in "V0.3 adaptive progression" above. For adaptive selection, measure how often solutions meet equipment, time, volume, balance and continuity constraints. For goal forecasts, compare simple chronological baselines before more complex models and report scenarios or insufficient data.

## Validation and research

Use MAE and RMSE only against credible measured references and record subgroup, equipment, rep range and sample counts. Use walk-forward splits with no future feature or label leakage. Compare recommendation parameters with outcomes and count rep/RIR target attainment, rule stability, alias ranking precision and optimization feasibility. Use synthetic data for boundary and sensitivity tests. Reserve empirical claims for appropriately sampled observations with known limitations. See [research workflow](../research/README.md) and [sources](SOURCES.md).
