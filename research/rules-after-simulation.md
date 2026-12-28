# Changed rules after the simulated year: before and after

2026-12-28. The [simulated year](year-simulation.md) had four proposals, and the user decided on all four (DECISIONS 107 to 110). This report compares the program before and after with the same artificial people. What counts as better and what must not get worse was [written down before](rules-after-simulation-plan.md) the first change.

**The people are artificial.** A better number means that the program does what is intended, not that a person trains better.

@@SHORT@@

## Before and after

The seeds 20270111 and 20270122 were not used while the rules were changed. 48 people each, 52 weeks.

@@TABLE@@

- **Standstill:** one load for at least 8 sessions and 8 weeks while the hidden strength grew by 5% or more.
- **Below the range:** share of the sessions done as proposed in which at least half of the sets have fewer repetitions than the range.
- **Large drop:** a followed load more than 15% and more than two steps below the last one, without a break.
- **Circling:** the load rises, falls back to the earlier load or below, and rises again within 8 sessions. Per 100 sessions.
- **Strength after a year:** the hidden strength at the end against the start, median of the people. It depends on how often somebody trains and not on the load, so **it cannot show a benefit or a harm of a rule.** The repetitions left are beside it for that reason: fewer means that the loads follow the strength more closely.

@@LIMITS@@

@@CHECKS@@

## 1. Saved targets

@@T3@@

## 2. The same exercise as a heavy and a light one

- **Random histories** of a plan with the bench press as a heavy and a light line, 300 of each kind, before and after one more session. A light session that counted for no module moved the heavy line in 149 of 154 cases before and in none after. A heavy one moved the light line in 140 of 146 cases before and in one after. In that one the light line had no session of its own yet, so it begins from the heavy result, as intended.
- **Nothing else changes:** with the exercise in one module, and with equal ranges, all 600 histories give the same workout as before.
- **In the simulation** six people of 48 have a plan with the same exercises in both modules and do one workout in five without accepting it.

## 3. Repetitions above the range

- **60,000 random histories** with the present rules, each once as it is and once with everything above the top of the range cut off: the full one never gives a lighter load, and never fewer repetitions at the same load.
- **Up and down?** @@CIRCLE@@

## 4. The label "declining"

The word is gone at once, and the page says "Estimate 4.3% lower than four weeks ago". The question was whether another rule deserves the word: the best estimate of the last four weeks below the best one of the four weeks before, by more than twice the noise band and more than 2%. The margin was chosen on the seed of the design. The limit is 70% true weeks.

@@LABEL@@

- **True** means that the hidden strength is more than 1% lower than four weeks before. That is rare: @@RARE@@ of the assessed weeks. After a break, when strength is really lower, AST does not assess the trend at all.
- **Why both rules fail:** an estimate comes from the repetitions that were done, not from those that were possible. It gets lower when a heavier load leaves fewer repetitions, when a set stops at the target, and after a tired day. That is not weakness, and a comparison of two estimates cannot tell it apart.
- **So the label does not come back.** The neutral fact stays.

## What stays as it was

- **A target can still be a surprise on All targets** when a plan has another range than the exercise itself: that page does not know the plan (C5).
- **One line in one module** still reads every workout with the exercise, also a light one outside the plan. The user limited decision 2 to an exercise in several modules.
- **The rules after two sessions far below the range** are not changed.

## Run it again

```powershell
.\.venv\Scripts\python.exe research\year_simulation.py --people 48 --workers 8 --seed 20270111
.\.venv\Scripts\python.exe research\year_simulation.py --people 48 --workers 8 --seed 20270111 --quick
```

The first command has every check and takes about 40 minutes, the second only the numbers. For the numbers before, the same files of `research/` ran with the program of `f0b3911`. The databases are temporary; no real history is read.
