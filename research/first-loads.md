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

---

# Results

2026-12-29, after the change (`ast-progression-v5`, `ast-own-plan-v4`, DECISIONS 113 and 114). "Before" is the program of `7b5f41c` with the same histories, the same people and the same files of `research/`.

**In short:** both changes do what was intended, and nothing outside the two cases changes. No target of the demo and none of the user's own changes. Three criteria are not met to the letter: two are explained under "Later changes", and the standstills of the simulated year are 154 instead of 151. An independent review found one P1 and four P2, so the branch was not merged without the user, who decided the second part of this file; the numbers below are those after their correction, on seeds that were not used before.

## 1. A very large next step

**Random histories,** 30,000 of one exercise with all loading conventions, devices, gaps, breaks and discomfort. The seeds were not used while the rule was written.

| | Before | After |
| --- | ---: | ---: |
| Steps of a third or more that the weakest set does not allow, without 20 repetitions | 1,221 | 109 |
| Targets that differ | – | 1,916 |
| Of them without a next load a third heavier or more | – | 0 |
| Targets with a heavier load than before | – | 0 |
| Targets that differ after discomfort or a break | – | 0 |

In 125 of the changed targets the reason `next_load_far` does not appear. The next load is far there too, but rule 4 decides. In 88 the estimate allows a load in between, which is less than one step away and therefore no next load of its own. In 37 a gap holds the load as before, and only the name of the action differs.

**Artificial people with light exercises:** 200 for each seed, two sessions a week for a year, on stacks with steps of 5 kg, on dumbbells and on cables, from the lightest loads on.

| | Seed 2, before | after | Seed 3, before | after |
| --- | ---: | ---: | ---: | ---: |
| Sessions with at least half of the sets below the range | 33.4% | **6.5%** | 35.1% | **6.9%** |
| Sessions in which not one repetition went up | 15.7% | 1.9% | 17.6% | 2.4% |
| Steps back by a quarter or more | 3,266 | 529 | 3,426 | 548 |
| Load at the end against the start, mean | 1.33 | 1.15 | 1.31 | 1.13 |

- **The page keeps its word:** in these runs, with at least two sessions, without a gap and without a low RIR, in no case did the load stay after every set had the number that the page had said. No load was held for this reason with 20 repetitions in every set.
- **The end** was chosen on seed 1, by the share of sessions below the range: 34.9% before, 17.3% with an end at 15 repetitions, 10.8% at 17 and 5.8% at 20.
- **The price** is in the last row. The load at the end is lower, because it is no longer tried before it can be done. These people get stronger with time and not by their load, so this says nothing about how well they train.

## 2. A new plan with a heavy and a light line

**Random plans,** 480 with new seeds, the bench press in one, two or three modules.

| | Lines |
| --- | ---: |
| Exercise in one module, or equal ranges: lines that differ | 0 of 376 |
| Line of a new plan, and a session of 90 days fits | 400 |
| Of them begun from the last one that fits, before | 153 |
| The same, after | 397 |
| The session that fits is longer ago than 28 days | 139 |
| Of them begun lighter, or held after discomfort | 129 |
| Discomfort in the newest session: load held | 43 of 43 |
| Nothing fits: lines that differ | 0 of 47 |

- The other 3 of the 400 begin from a session of a lighter week that was done heavier than planned. Such a session counts as an ordinary one everywhere (METHODOLOGY, "A lighter week by hand").
- Ten of the 139 are neither lighter nor held. In eight a lighter week lies in between, which divides the time without the exercise as everywhere. Two begin from a later session of a lighter week as above.
- **A plan that already has workouts:** 111 of 376 lines differ, every one a line without a session of its own. 26 of them begin from a workout of the other module whose repetitions fit only this line, and 18 from the newest workout of the other module, because nothing fits.
- **Checked by the reviewer's own scripts** as well, 1,100 other plans: no line with one range, no line with a session of its own and no list of substitutes changes.

## The whole program

**The demo:** 9 days with every target, 27 proposals and all goals ([the test](../tests/hybrid_results.py)). Only the names of the rules differ.

**A copy of the user's database,** deleted afterwards: 1,019 targets on 36 days and 12 proposed workouts. None differs, today's 27 targets included. With a trial plan of a heavy and a light line for each exercise, 13 of 96 lines differ. 11 begin from an earlier day that fits, and 2 go on from the newest one, which fits, instead of being worked out again.

**The simulated year, quick,** 48 people for each of two new seeds:

| | Before | After | Limit |
| --- | ---: | ---: | --- |
| Workouts | 13,957 | 13,957 | |
| Sessions of one exercise | 47,238 | 47,224 | |
| Sessions below the range | 7.01% | 6.95% | at most 0.5 points more |
| Circling, for 100 sessions | 1.296 | 1.279 | at most 0.2 more |
| Large drops (9 and 12, then 11 and 10 on the two seeds) | 21 | 21 | at most a tenth more |
| Standstills | 151 | **154** | no more, see below |
| Standstills before a far step, counted apart | – | 13 | |
| Four and more sessions in a row below the range (L9) | 17 | 13 | |
| Strength after a year, median | +17.0% | +17.0% | |
| Repetitions left in a set, mean | 4.02 | 3.93 | |

**Standstills: the limit is not met to the letter.** There are three more. Only one of the 154 is a wait before a far step that the count did not recognize: 5 kg on a cable with 8, 9, 10, 11, 12 and 13 repetitions. 118 are the same in both programs, one is the same run two sessions shorter, and the others are at loads whose next step is less than a third, where neither rule decides. They come and go because a history goes another way after the first session that differs. In the nine people whose number differs it went up in four and down in five, by one to five each. The spread of such a sum is about seven, so three more are no sign of an effect. 96 people cannot rule out a small one.

**The simulated year with every check,** six people with a heavy and a light line, seed 20261229, 748 workouts, on the final program: no error in any of the checks. Among them are 5,022 targets worked out a second time by an independent copy of the described rules, 56 lines of an own plan, and 26 lines of new plans that have to begin from the session named above (check L14, new).

## Later changes

- **Rule 4 is not touched** (written after the first run). The first criterion asks for no far step at all that the weakest set does not allow. In that run 98 of 1,235 were left, in the table above 109 of 1,221. All of them come from the rule for results far above the range, which reads the middle set and not the weakest one, and asks for two repetitions more than the lower end. 15 kg × 15, 15, 8 with a range of 3–6 and 20 kg next is such a case. There the estimate itself proposes the load, so the reason for the change does not apply. The criterion stays as it was written and counts as met with this exception.
- **Where nothing fits,** the criterion said "the same workout as before" (changed after the review). The rule above it says "from the last session", and v3 did something else once the plan had workouts: it took the last session from before the plan. An exercise trained every week in the other module could then restart as after a break. The rule of the user decides, so such a line now begins from the last session of all.
- **While a very large step waits,** the repetitions rise above every range, so "fits" alone missed the last weeks (changed after the review). Later sessions with the same load now go on from the one that fits.
- **"Always"** holds for an unchanged body mass. For added weight and assistance the number is worked out with it, and half a kilogram to one more or less moved it by one in 5 of 810 cases.
- **A session of the other module** can begin a line (written while the rule was made). "The lines are those of v3" would have left such a workout out, although it fits the range and is the newest one. It is taken only when its repetitions are outside the range of its own module.

---

# The user's decisions, and three older errors

Decided on 2026-12-29, after the results above. This part too was **written and committed before the rules were changed**; its results follow below it. "Before" is now the program of `0de824d`, with both rules.

**Stays as it is:** the end of the wait at 20 repetitions, no wait for a load per side and for added weight without a body mass, and a line that begins from a workout of the other module when its repetitions fit only this line. The 154 standstills instead of 151 are accepted. The limit is not moved: it said "no more", and it is not met.

## What is going to change

1. **A break counts from the last day with the exercise** in the same comparison group, also when that was in another line of the plan. Whoever did the exercise a few days ago in another range had no break. The same holds for a gap, which is a shorter break. *Changes:* lines of an own plan whose group has a later session that the line itself does not go on from, and that were a break or a gap only because of it. They get the target of the ordinary rules. *Does not change:* the rhythm that the days are compared with is still the one of the line. A lighter week still divides the time and hides no break, and discomfort still holds.
2. **A result in the range never lowers the load.** Two causes, two changes:
   - *The second session of an exercise in a plan.* Its load is worked out from the first result with two repetitions in reserve, so 80 kg × 8 in a plan with 8–12 gave 75 kg. When no set was below the range, or the result was far above it, and the estimate gives an easier load, the load now stays and the aim is one repetition more than the weakest set, up to the top of the range. *Does not change:* a result with a set below the range, and every load that the estimate leaves or raises.
   - *A rounding error.* Where the estimate is exactly an available load, a rest of the division could make it a hair lighter, and it was rounded down by a whole step: 80 kg × 10 for 8–12 gave 77.5 kg, 60 kg × 10 gave 60 kg. It gives the load itself now, everywhere a load is worked out from the estimate. *Changes:* targets whose estimate is within a billionth of a kilogram of an available load, by one step up.
3. **The text after nothing but zeros.** When no judged set of the last session has a repetition, the reason says that, and no longer "Too many repetitions for an estimate". No target changes.
4. **The day of a discomfort.** When the load of a line is held for a discomfort, the workout names the session that it was recorded in, with its value. Before it named the last workout with the exercise, also when nothing was recorded there. No target changes. A discomfort in the last workout of all is named as before.

## Added after the review

Five independent reviews of the branch and the simulated year found cases that these four points did not cover. They were written down here after the changes above and **after the criteria**, so they are exceptions to them and no predictions.

5. **A real time off stays a break.** Point 1 taken at its word lets one day in the other line end every break. The first review found it for lighter weeks, and the simulated year for everybody: three of 48 people came back after about two months, did a light day and got the heavy load of before the pause two days later, 72.5 kg for 1, 0 and 0 repetitions. Now the longest time without the exercise since the last session of the line counts, and the days of every line, ordinary or lighter, divide it. *Changes:* such lines are a break again, with the lighter start that they had before point 1. *Different from before:* 40 days with one day of the other line in the middle are a gap of 20 and no break. *Over after three days* (third review): a time off counts until the exercise was done on three ordinary days since. Without this end, 29 days off ten weeks ago took a new line back to 90 kg after nine sessions with 105 kg. *A plan whose round has the exercise more often* (fourth review) needs as many days as that: with three, the light line of A, B, A, C came back with its old load after 60 days.
6. **The rhythm of a line that begins** is that of all sessions of the exercise, because its days are counted from all of them too. *Changes:* a gap or a break of such a line can appear or disappear.
7. **The same aim for the same load.** Where the estimate gives the load of the first result itself, the aim is one repetition more, as in point 2. Before, 80 kg × 10 asked for fewer repetitions than 80 kg × 9. *Changes:* only the aim.
8. **A first result at the top waits for a far load** as every later session does. *Changes:* the second session of an exercise in a plan, where the next load is at least a third heavier. Some of these loads are **lighter than before**, because the load no longer rises at once.
9. **No load closer than one smallest step while a far load waits.** After 7 kg × 13 beside a grid of 2.5 kg the estimate allowed 7.5 kg, although the page had said that the load rises at 19. *Changes:* these targets keep the load. An estimate below the whole list of a device is no step either (fourth review): 3 kg × 12 beside a list from 5 kg on keeps 3 kg.
10. **Texts.** A held line names the discomfort that holds it first and one of the last workout after it. The workout of a plan has the text after zeros too. More repetitions than the range are explained beside a substitute and in a lighter week.
11. **The page keeps its word in three more cases** (third review), all before a very large step. N repetitions on the first day of a line raise the load; before, the aim went back to the top of the range. A low RIR no longer holds a step that was promised, when a session with another load lies in between. After a gap, or when a low RIR holds the load, the repetitions stay as they are; before, 3 kg × 17 went back to an aim of 10, and the way to 17 began again. *Changes:* only targets whose next load is at least a third heavier, also in All targets. A low RIR still holds a step that no page has promised, because the range itself ends at 20 (fourth review).

12. **An estimate below the whole list never raises the load** (fifth review, written before the change). Point 9 covers only results at the top of the range. With a list of 10, 15 and 20 kg and a range of 8–12, a first result of 5 kg × 9 still gave 10 kg, although 5 kg × 12 keeps 5 kg, and so did two sessions of 5 kg × 4. The program before had the same error. *Changes:* where the estimate is below the lightest load of a list and the used load is lighter still, the load stays instead of rising to the lightest one, in a plan and in All targets. The aim is that of point 7 when no set was below the range, else the lower end. These loads are **lighter than before**. *Does not change:* anything with a used load that is on the list or above its lightest one, the ordinary step to the lightest load after the top of the range, a break and discomfort.

**What follows from the rule for new lines** and was not written down before (second review): the later sessions are passed over also when they are of the same kind and failed. 100 kg × 6 and then three days with 4 repetitions begin a new line of 5–8 with 100 kg, aim 7, where the last session alone would lower it to 95 kg. 80 kg × 10, 11, 12, 13, 14 in five sessions begin a line of 8–12 from the third one with 82.5 kg and not with 90 kg.

**What follows from the wait** and was not written down (third review): the way back after a break or two weaker sessions is longer, where the lighter load is far below the old one. 10 kg × 12 on a stack of 5 kg steps becomes 5 kg after a break, and 10 kg comes back after 13 sessions and not after 5.

**Two modules with the same exercises on a coarse stack** can stop (fourth review). Where AST's question which module it was stays open, only the result tells the lines apart (DECISIONS 108). The wait brings both to the same load, and a result between their repetitions then belongs to neither. This limit is older, but the wait makes it more frequent. It is described in the guide, and a test shows it.

**The lightest load of a list can be passed over** (fifth review). With a list of 10, 15 and 20 kg and a used load of 9 kg, 10 kg is less than one smallest step away, so the next load is 15 kg and waits for 20 repetitions. The smallest step is an older rule. Before, an estimate below the list lifted such a load to 10 kg by accident; since point 12 it stays more often. Entering 9 kg under the equipment changes nothing here; doing 10 kg once does.

**After two sessions of nothing but zeros there is no target** (fourth review), also at a load that AST proposed after 20 repetitions. This is the older rule for zeros and is not changed here.

One finding was not followed. Discomfort on a day of the other line holds a line that has no session of its own yet, and stops to hold it after its first one. That is the program of `0de824d`, and the user decided that discomfort works as before.

## Criteria

- Every changed target, reason and text on the demo, on a copy of the user's database and on random histories and plans belongs to one of the four points. One that does not is an error.
- No load gets lighter by any of the changes, and no target becomes a break or a gap that was none.
- **All targets** and the proposals without a plan change only by the rounding error and the text after zeros.
- On the simulated year, the same people as above: sessions below the range by at most 0.5 percentage points more, circling by at most 0.2 per 100 sessions more, and large drops by at most a tenth more than before.

## Results

**Compared target by target,** `0de824d` against the branch after the fifth review (`be871a6`):

| | Compared | Changed | Of them outside the points above |
| --- | ---: | ---: | ---: |
| Demo: All targets and proposals | 492 | 0 | 0 |
| Demo: lines of trial plans | 153 | 4 | 0 |
| Copy of the user's database: All targets | 891 | 0 | 0 |
| The same: proposals | 54 | 0 | 0 |
| The same: lines of trial plans (there is no plan) | 378 | 57 | 0 |
| Random histories of one exercise | 15,000 | 1,009 | 0 |
| Lines of random plans | 3,376 | 1,226 | 0 |

- Of the 57 lines of trial plans, 42 have the same load and a higher aim (point 7), 34 of them only in a substitute. 9 have a load that no longer falls after a first result, and 6 are no longer a break or a gap.
- In the random comparison a script judged every difference by the points above, and worked out for every line whether it is a gap or a break. It could not place 23 differences, which were read one by one: two have the same target and name another rhythm in the reason (point 6), and 21 have a load below the smallest of its list (points 9 and 12).
- **One criterion does not hold after the review:** 30 of the 15,000 histories have a lighter load than before, all by the points 8, 9 and 12 (17 of them beside a list that begins above the load). There the load no longer rises early to one that the page had put off. No line of a plan got lighter.
- Three of the 3,376 lines are a gap that were none before, all by point 6, and none is a new break.

**The simulated year,** 96 people (seeds 20270201 and 20270202), the same before and after:

| | Before | After | Limit |
| --- | ---: | ---: | --- |
| Sessions below the range | 6.15% | 6.29% | 6.65% |
| Circling, for 100 sessions | 1.146 | 1.135 | 1.346 |
| Large drops | 20 | 19 | 22 |
| Six repetitions in reserve in six sessions in a row | 591 | 521 | none written |
| Standstills, waits before a far step included | 130 | 146 | none written |

- The criteria are met. A first run missed the one for large drops on the first 48 people, 15 instead of 11, and led to point 5.
- **The price is in the last row,** and no criterion covered it: 16 more standstills, 15 of them in plans (58 before, 73 after). The second workout no longer goes back to a lighter load, so the way from the lower end of the range to its top is longer at one load. The repetitions rise meanwhile. In return people train less often far too lightly.
- **With every check,** 12 other people (seed 20270203, 1,627 workouts): no error. Among the checks are 21,965 targets and 1,004 lines of plans worked out a second time by the independent copy of the rules, 2,059 lines whose break has to be a real one (L15, new) and 34 first results in the range that must not lower a load (L16, new).

## Run it again

```powershell
.\.venv\Scripts\python.exe research\year_simulation.py --people 48 --workers 8 --seed 20270201 --quick
```

The random histories and plans were made by scripts that are not kept. The tests repeat their rules on smaller numbers: `test_the_load_rises_when_the_page_said_and_never_later_than_at_20` and `test_each_line_of_a_new_plan_begins_from_the_last_day_that_fits`.
