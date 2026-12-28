# Changed rules after the simulated year: how to tell that they help

**Written on 2026-12-28, before the rules were changed and before any run with them.** The [simulated year](year-simulation.md) proposed changes, and the user decided on four of them. This file says for each one what has to get better and what must not get worse. Later changes of this file are listed at the end, with their reason.

The people are artificial, so a better number means that the program does what is intended. It does not mean that a person trains better. **The hidden strength of a simulated person depends on how often they train and not on the load,** so the strength after a year cannot show a benefit of a rule. It is in the table because it was asked for, with the load that a person uses beside it.

## Runs

- **Design:** the seed of the first report, 20261227. Values may be chosen on it.
- **Judgement:** the seeds 20270111 and 20270122, 48 people each, for 52 weeks. They are used once the rules and the limits below are fixed. "Before" is the program of `main` with the same people and the same code of the simulation.
- The people get one more kind of plan, a heavy and a light day with the same exercises, because decision 2 is about it and no plan of the first report had it.

## The numbers of the table

Ordinary sessions of exercises with a load, in the order of one exercise and one module. Sessions of a lighter week do not count.

| Number | Meaning |
| --- | --- |
| Standstill | L10 of the simulation: one load for at least 8 sessions and 8 weeks while the strength grew by 5% or more |
| Below the range | Share of the sessions that were done as proposed in which at least half of the sets have fewer repetitions than the range |
| Large drop | L7: a target more than 15% and more than two steps below the last load, without a break |
| Circling | The load rises, falls back to the earlier load or below, and rises again, all within 8 sessions. Per 100 sessions |
| Strength after a year | Hidden strength at the end against the start, median of the people |
| Load used | Median of the repetitions that were left in the last four weeks. Fewer means that the loads follow the strength more closely |

## 1. Saved targets after a change of the range

The load is worked out again until the exercise is trained, whether the targets are saved or not.

- **Better:** in the simulation no target changes by saving (T3: 38 of 9,573 before, 0 after). The exception for saved targets in the check of a lighter week (D3) is removed, and the check stays silent.
- **Not worse:** without a change of a range every target is the one of before, on the demo and on random histories.

## 2. The same exercise in two modules with different ranges

A heavy line goes on from heavy sessions and a light line from light ones, also when AST does not know which module a workout was.

- **Better:** on random histories of a heavy and a light line, one more session of the other kind, in whatever workout, changes neither the load nor the repetitions of a line. Before, some do.
- **Not worse:** with the exercise in one module, or with equal ranges, every target is the one of before. A real decline in the own module lowers the load as before, and a break restarts as before.

## 3. Repetitions far above the range

A result above the range gives at least what the top of the range would give.

- **Better:** no target is lower than the one for fewer repetitions (L12: 31% before, 0 after). Standstills fall by at least a quarter.
- **Not worse:** the share of sessions below the range rises by at most 3 percentage points; large drops do not rise by more than a tenth; circling does not rise by more than 1 per 100 sessions.
- **If circling rises more,** the rule gets a brake or is taken back.

## 4. "Declining"

**At once:** the label goes, and a neutral fact takes its place: "estimate 4.3% lower than four weeks ago". No text of the program calls it a decline.

**The label comes back only if** another rule passes: the best estimate of the last four weeks is below the best one of the four weeks before by more than the noise.

- *True* is a hidden strength that is more than 1% lower than four weeks before, as in check C4.
- **Limit:** at least 70% of the weeks with the label are true, on both seeds of the judgement together and at least 60% on each. A label that is wrong in nearly every third case is the most that a word like this can bear.
- **And it has to find something:** at least 25% of the assessed weeks with a true fall of 5% or more get the label.
- Reported in any case: how many true falls it misses, of more than 1% and of more than 5%.
- The margin may be chosen on the seed of the design, and only there. It is written here before the judgement.

## Taken back

A change that misses a limit under "Not worse" and cannot be corrected without a new decision of the user is taken back, and the report says why.

## Later changes

- **The heavy and light plan** (people 7, 15, 23 and so on) has a squat, a bench press and a row in both modules. One workout in five is done without accepting it, so that AST cannot tell the module. The plan of the first report already had one exercise in two modules, the bench press; the sentence under "Runs" is wrong there.
- **Large drops are counted twice:** L7 as in the first report, for every proposed load, and in the table for the loads that a person followed. The second number also exists in the quick runs without the checks.
- **The margin of point 4, chosen on the seed of the design** (48 people, 14,132 assessed weeks of an exercise, before the runs of the judgement): the best estimate of the last 28 days is below the best one of the 28 days before by more than twice the noise band, and by more than 2%. Of 16 margins this one had the most true weeks, 11%. The others had 4 to 11%, the old label 11%. No margin is near the limit of 70%, so the rule is expected to fail. It is judged all the same. One assessed week in twenty has a true fall of more than 1%, which any rule has to find among the others.
- **"Before" on the new seeds** runs without the checks (`--quick`). The people and the loads are the same, and the numbers of the table need no referee. L12 and T3 before the change are known from the first report. "After" has every check.
- **Design seed, all 48 people, before and after:** standstills 70 and 50, below the range 4.7% and 5.8%, large drops 42 and 14, circling 1.37 and 1.36. Nothing in the rules was changed after these numbers.
