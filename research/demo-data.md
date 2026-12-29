# Synthetic demo data

`scripts/seed_demo.py` generates the training history in the README screenshots. It is synthetic: no value comes from a real person or a dataset, and it must not be used as evidence about strength, estimation error or training. It exists to show the application with a plausible amount of data.

| Manifest | Value |
| --- | --- |
| Label | Every workout title starts with "Synthetic". Every workout, body measurement and goal carries the note "Synthetic demo data. Not a real training log." Devices are named "Demo …" in the "Synthetic demo gym". |
| Seed and end date | `20261216` and 2026-12-16 (`--seed`, `--end-date`) |
| Span | 22 calendar weeks, up to 4 sessions per week, 73 completed workouts with the default seed, one planned draft, 39 body measurements, 5 goals and 18 cardio entries |
| Units | kg, cm, RIR in steps of 0.5 |
| Identities | UUID version 5 from the training date and position, so they do not depend on the run |

## How the values are made

1. **Latent maximum.** Each of 17 exercises has a starting one-repetition maximum and a gain of 8–15% over the plan, which flattens with time. For pull-ups and hanging knee raises the maximum includes body mass.
2. **Plan.** Weeks have a target RIR from 3 down to 1, then a deload at 90% of the load with fewer sets. Two weeks in October have no training. Strength then starts 5% lower and recovers over 3 weeks. About 7% of the sessions are missed.
3. **Accessory rotation.** The last block, after the last deload, swaps calf raises for hanging knee raises and dumbbell shrugs and seated leg curls for barbell hip thrusts. So the abdominals and trapezius are trained at the end and the calves rest. Its last week adds two sets of rows and five sets of face pulls to Upper A. In the last 7 days the muscle map therefore shows every level: none for the calves, high for the upper back. The dumbbell shrug comes from the starter catalog (trapezius primary, forearms secondary), like every other demo exercise. Before the catalog gained it on 2026-12-21, the script added it itself.
4. **Load.** The planned load follows from the maximum, the target repetitions and the target RIR with the Epley formula, rounded to the increment of the device. Bodyweight pull-ups and knee raises progress in repetitions instead.
5. **Performance.** The maximum of a day varies by a normal term (1.5%, limited to two standard deviations), and each set adds fatigue. When fewer repetitions are possible than planned, the set ends early or is recorded as failed.
6. **Recording.** RIR is noted with an error (0.3) and is missing in about 18% of the sets. Warm-ups have no RIR. Bench tests add heavy singles and failed attempts. Some sessions have readiness values or exercise discomfort.
7. **Body mass** rises slowly from about 82 to 84 kg with daily variation of 0.35 kg and is measured twice a week outside the break.
8. **Goals.** Five goals, saved through the application's goal functions with the demo note. Deadlines count from the end date. Bench press 115 kg × 1, a single outside the 3–7 repetitions of the demo's sets, so it shows `target_outside_rep_range`. Back squat 135 kg × 5. 15 pull-ups at bodyweight. Incline dumbbell press 32 kg × 8, reached in the last week. Barbell deadlift 180 kg × 4, abandoned, with a required pace above the fastest in the history.

Because loads are derived with Epley, the estimates of AST, which average Epley and Brzycki, fit this history better than they would fit real data. Do not evaluate the strength model on it.

## Reproduce

The same seed and end date give the same CSV exports, and `tests/test_seed_demo.py` checks this. Only creation times differ. Data is written through migrations and the validation and write functions of the application, never with raw SQL. Usage is described in [Set up AST](../docs/SETUP.md#try-the-demo-data).
