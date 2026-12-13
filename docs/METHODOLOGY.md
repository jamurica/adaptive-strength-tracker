# Methodology

## Observations (V0.1 and V0.1.1)

AST stores kg as reported, completed reps, optional RIR and an independent failure indicator. Planned reps are targets. Completed and failed statuses record attempts, and dashboard counts include attempted sets in completed workouts. Equipment ratio is displayed load divided by nominal handle load when known. AST computes activity totals and leaves recommendations and physiological estimates to later releases.

V0.1.1 refines the observations without adding calculations:

- RIR is recorded from 0 to 10 in steps of 0.5. Half steps let the user record an estimate between two whole repetitions. A missing RIR stays null and never counts as zero. [Zourdos et al. (2016)](https://doi.org/10.1519/JSC.0000000000001049)
- Exercise discomfort is an optional 0–5 rating per workout exercise. Null means not recorded, and 0 means none was felt. It is a self-report, not a clinical measure. V0.3 will use it as a hold signal for the affected exercise's progression, never as a load input.
- Muscle assignments link exercises to a controlled vocabulary with a role and a weight. Default weights are 1.0 for primary and 0.5 for secondary. They are heuristic volume-accounting coefficients that allocate set counts for comparison across days. They are not EMG activation, measured stimulus or hypertrophy estimates.
- Body measurements store dated body mass and optional circumferences. Body-mass-dependent analytics use the latest body mass on or before the training date and at most 30 days earlier by default (configurable). Without one, the result is "no data", never zero. See [DATA_DICTIONARY.md](DATA_DICTIONARY.md).

## Proposed V0.2 baselines

For positive comparable external load \(w\) and effective repetitions \(n\), define Epley as `w × (1 + n/30)` and Brzycki as `36w/(37 − n)`. Both return exactly `w` at one effective repetition by explicit AST convention. Use `n = completed reps` for raw and `n = completed reps + RIR` for the adjusted observation. A missing RIR leaves the adjusted output absent. An optional later Lombardi comparator is `w × n^0.10`. Start with the unweighted Epley/Brzycki mean and report the model range as descriptive disagreement. [Brzycki (1993)](https://doi.org/10.1080/07303084.1993.10606684) · [STMr model examples](https://github.com/mladenjovanovic/STMr) · [Zourdos et al. (2016)](https://doi.org/10.1519/JSC.0000000000001049)

Use 1–10 effective reps as the initial baseline domain. Treat 11–15 reps and high reported RIR as low-confidence sensitivity analyses. Exclude greater counts, failed attempts, warm-ups, unknown conventions and bodyweight/assistance observations from the initial e1RM comparison. Save the eligibility and confidence rules as model settings. Show high-rep and sparse-data limits alongside outputs. Model spread has no probabilistic interpretation.

Partition by exercise, equipment, convention and execution. Compare actual weight, single weight, max reps at a fixed load, max load at a fixed rep count and load × completed reps in each partition. Sum compatible set-volume observations for workout-exercise volume. Weight per hand or side stays in the logged convention. Relative strength requires a valid body measurement for the observation date under the matching policy above. For 30/90/365-day windows, include the as-of date and the preceding N−1 days. Report ties, observation dates and improvement against the prior comparable result.

Required synthetic unit case with RIR 0 uses 80 kg × 9, 95 kg × 8 and 100 kg × 1. The weight and single records are 100 kg, highest ensemble e1RM is approximately 119.13 kg from 95 kg × 8, and set volume peaks at 760 kg. Historical record, current strength and trend are distinct. Evaluate session medians or quality-weighted summaries and EWMA on chronological data before choosing current-strength and trend estimators.

## Planned muscle, fatigue and decisions

The Exercise–Muscle matrix (stored since V0.1.1) assigns 1.0 for primary and 0.5 for secondary sets by default, and 0.0 for unassigned muscles. Coefficients need not sum to one. They allocate counts for comparison across days. Direct sets, weighted sets, volume, goal attainment, stimulus, balance and fatigue have separate definitions and legends. No EMG, hypertrophy or atrophy measurement is implied by these assignments.

A candidate fatigue score for muscle m at time t is `F_m(t) = Σ L(j,m) × exp(−(t−t_j)/tau_m)`. Use time in days, positive configurable decay `tau_m` and a documented heuristic session contribution informed by sets, effort, RIR and performance. Assess readiness and workout spacing separately before combining signals. Report low, moderate, high or insufficient data. A sustained pattern can support a deload suggestion. A recorded exercise discomfort holds automatic progression for the affected exercise. This score measures no clinical state or injury likelihood.

Double progression starts by increasing reps inside a fixed range. Increase load only after comparable successful sessions satisfy the upper target and effort criteria, rounding to an available increment. Maintain, decrease or recalibrate with conservative rules and explicit sparse-data handling. Store preceding observations and a versioned decision explanation. For adaptive selection, measure how often solutions meet equipment, time, volume, balance and continuity constraints. For goal forecasts, compare simple chronological baselines before more complex models and report scenarios or insufficient data.

## Validation and research

Use MAE and RMSE only against credible measured references and record subgroup, equipment, rep range and sample counts. Use walk-forward splits with no future feature or label leakage. Compare recommendation parameters with outcomes and count rep/RIR target attainment, rule stability, alias ranking precision and optimization feasibility. Use synthetic data for boundary and sensitivity tests. Reserve empirical claims for appropriately sampled observations with known limitations. See [research workflow](../research/README.md) and [sources](SOURCES.md).
