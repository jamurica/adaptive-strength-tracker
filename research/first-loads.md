# A very large next step, and the first load of a new line

Two small corrections of the rules, decided by the user on 2026-12-29. This file has two parts: what has to get better and what must not get worse, **written and committed before the rules were changed**, and the results after it.

The people of the simulations are artificial. A better number means that the program does what is intended. It does not mean that a person trains better.

## What is wrong today

1. **A very large next step.** A stack goes 5, 10, 15 kg. After 10 kg × 10, 10, 10 with a range of 8–10 AST proposes 15 kg × 8. Its own estimate from the same three sets says that 15 kg cannot be lifted once. The session fails, the next one fails, and the load goes back to 10 kg.
2. **A new plan with a heavy and a light line of one exercise.** Before the first session of each line both start from the last session of all. After a light day with 70 kg × 10 the heavy line starts from 70 kg too, although 100 kg × 6 was three days earlier.

## The rules that are going to be tested

**1. Hold and add repetitions.** When the next available load is a third heavier or more, and AST's estimate says that the lower end of the range is out of reach there, the load stays and every session asks for one more repetition, also above the range.

- The load rises when every working set has the repetitions from which the estimate allows the lower end of the range at the next load.
- **The end is 20 repetitions.** With 20 in every set AST proposes the next load whatever the estimate says. 20 is the highest number that a range may have in AST. A lower end was not chosen: the estimate ends at 15 repetitions, and a range of 10–15 would then never be helped.
- Everything else stays: discomfort, a break, a gap, a lighter week, every step below a third.

**2. The last session that fits.** A line without a session of its own starts from the last session of the last 90 days whose median repetitions are in its range. Only when there is none it starts from the last session, as before. "Without a session of its own" and the lines are those of `ast-own-plan-v3`.

## Criteria for 1

- **Better, on random histories:** no target takes a step of a third or more while the estimate from the weakest set gives fewer repetitions than the range has, unless every set has 20. Before the change some do.
- **Better, on artificial people who train light exercises with large steps:** the share of sessions with at least half of the sets below the range falls by at least half.
- **The page keeps its word:** when it says that the load rises at N repetitions and the next session has N in every set at that load, without discomfort, a gap or a break, the load rises. Always.
- **There is an end:** no hold for this reason when every set has 20 or more.
- **Not worse:** where the next load is less than a third heavier, every target is the one of before, in every field. No target anywhere has a heavier load than before. No target after discomfort or a break changes.

## Criteria for 2

- **Better, on random histories** with heavy and light days and a new plan: a line without a session of its own goes on from the last fitting session of 90 days in every case where there is one. Before the change about half of the lines do not.
- **Not worse:** the same workout as before, in every field, for an exercise in one module, for equal ranges, for a line with a session of its own, and where nothing fits in 90 days.
- **A break and discomfort still count:** a line that starts from a session longer ago than a break restarts lighter, and discomfort in the last session of the exercise holds the load.

## Criteria for the whole program

On the simulated year, people that were not used for a choice, before and after:

- **Not worse:** sessions below the range by at most 0.5 percentage points, circling by at most 0.2 per 100 sessions, large drops by at most a tenth.
- **Standstills** may rise only by those in which the load is held for reason 1. There the repetitions rise and the load cannot. They are counted apart.
- On the demo and on a copy of the user's database every changed target belongs to one of the two cases.

If one of the limits under "not worse" is broken, the change is not merged.
