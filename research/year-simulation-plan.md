# A simulated year: what counts as an error

**Written on 2026-12-27, before the first run.** Later changes are listed at the end, with their reason.

The aim is to find errors and odd behaviour of the program after a long time of use. It is **not** to show that the rules are good for a person. The people are artificial: their strength follows a simple formula with invented numbers, so nothing here says how a body reacts to training. A result such as "the loads rose by 12%" describes the formula, not a benefit of AST.

## The artificial people

Each person has a hidden strength for every exercise, which AST never sees. AST gets only what a user would enter.

- **Strength:** a level that grows at first quickly and then slowly, a factor for each exercise, and a random form of the day (standard deviation 3%). It falls in a pause after 10 days, in an illness and in a weaker month.
- **Repetitions:** how many are possible follows from the load and the strength by a curve that is neither Epley nor Brzycki and differs between people. Every set makes the next one harder.
- **Behaviour:** the person takes the load, sets and repetitions that AST proposes. Some stop at the target, some go on while they have two repetitions left. If the target is not possible, they do what they can. Some choose another load, leave an exercise out, swap one or train something else, with a small probability.
- **Records:** RIR with an error, for every set, for some or never. Discomfort is rare.
- A first load, when AST has none, is the person's own careful guess.

The seed is fixed. The same seed gives the same people, workouts and answers.

## Situations

Pauses of 1, 3 and 8 weeks · an illness · a weaker month · a change of the training profile · a plan switched on, changed and switched off · lighter weeks · swaps, with and without telling AST · no RIR · a load with a slipped decimal point, corrected some workouts later · workouts entered days later and in another order · two gyms with different equipment · the turn of the year · both changes of the clock, with workouts entered shortly before and after midnight.

## Three kinds of findings

| Kind | Meaning | What happens |
| --- | --- | --- |
| **Error** | Disagrees with a described rule, or the program fails | Fixed, with a test |
| **Odd** | Agrees with the rules, but a user would find it strange | The rule stays. An example, how often, and a proposal |
| **Of the model** | Only the artificial people make it happen | Said so |

## Checks

"Last load" is the working load of the last ordinary session in the same group: the same exercise, device, way of counting the load and execution.

| # | Check | Limit | Kind when it is broken |
| --- | --- | --- | --- |
| S1 | Server errors, and refusals of a request that a page would send | None | Error |
| S2 | Time of one answer, on this computer | 1 s after a year, 2 s after five | Odd |
| L1 | The proposed load exists on the equipment | Always | Error |
| L2 | Why a load rises: every judged set at the top of the range, or a load that is worked out again (a changed range, far above the range, a second session in a plan) | Always one of them, and in the first case the next available load | Error |
| L3 | Why a load falls: two weaker sessions at one load, a break, a load that is worked out again, a careful start, a lighter week | Always one of them | Error |
| L4 | After a gap no rise; after a break less than the last load; after discomfort of 2 or more the same load | Always | Error |
| L5 | Repetitions inside the range, at least one set | Always | Error |
| L6 | A sudden jump: a target more than 10% and more than two steps above the last load | Counted | Odd; an error without a reason from L2 |
| L7 | A sudden drop: a target more than 15% below the last load without a break or a lighter week | Counted | Odd; an error without a reason from L3 |
| L8 | Not doable: below the range in most sets in three sessions in a row at the same load | None | Error, because the rule lowers the load after two |
| L9 | Too heavy for long: in at least 4 sessions in a row, at whatever load, most sets stay below the range | Counted | Odd |
| L10 | Standstill: the same load for at least 8 sessions and 8 weeks, while the hidden strength grew by 5% or more | Counted | Odd |
| L11 | Too light for long: 6 or more repetitions in reserve at the target in at least 6 sessions in a row | Counted | Odd |
| M1 | The module that is offered is the one after the last trained one in the order of the plan, by an own count | Always | Error |
| M2 | Without a plan: a region of full weight without a weighted set for 28 days, at two or more workouts a week that are done as proposed | Counted | Odd; an error when the described rules would have chosen it |
| C1 | All targets and Next workout give the same load for the same group, without a plan, a careful start and a lighter week | Always | Error |
| C2 | The numbers in a reason are those of the target and of the history | Always | Error |
| C3 | Messages that exclude each other: "stalled" or "declining" while the load has just risen, a goal that is reached and not reached, "lighter week" outside one | None | Error or odd, by the text |
| D1 | After a mistyped load is corrected, every target is the one of a history without the mistake | Always | Error |
| D2 | The same workouts entered in another order give the same targets, except on days with two workouts | Always | Error |
| D3 | The target after a lighter week is the one from before it, except after a gap or a heavier workout | Always | Error |
| D4 | The data file of a year, imported into an empty database: everything is added, a second time nothing, the export of the copy is the same and so are the next workout and the targets | Always | Error |
| D5 | Records, sets and workouts of every week, counted again from the entered sets, also in the week of the turn of the year | Equal | Error |
| D6 | `integrity_check` and `foreign_key_check` of the database | Clean | Error |
| T1 | Workouts entered around midnight and around the change of the clock belong to their day, and a proposal finds its workout | Always | Error |
| G1 | A proposal for a gym has only equipment of that gym | Always | Error |

An odd result is counted per person and per 100 workouts, so that a single case is not taken for a rule.

## What it cannot say

- Whether the loads, the volume or the choice of exercises help anybody.
- How often a real person meets a case. The situations are more frequent here than in life.
- Anything about pain, illness or recovery. The words stand for "trains less" and "is weaker for a while".

## Later changes

All after the first eight people (seed 20261227). No limit was raised. The independent review is at the end; it took back one change.

- **The clock moves by a second with every request.** Before, three goals had the same time of creation, and the export and the copy listed them in another order. Nobody saves two things in one second.
- **D3 leaves out weeks in which the profile or the plan changed,** because the ranges are other ones after them.
- **L6 and L7 compare within one module of a plan.** Two modules can have the same exercise with 5–8 and with 10–12 repetitions, and the way between them is no jump. A step is the next load that exists, so 5 kg on a machine with steps of 5 kg.
- **L5 after discomfort is counted apart.** The described rule repeats the last session, whatever its repetitions were.
- **C3 is counted by its text.** "Stalled" beside a higher load is no contradiction: there was no new best, and now a heavier load is tried. "Declining" beside a higher load is odd.
- **L10 and L11 leave out exercises with body weight alone,** which have no load that could rise.
- **L9 apart for sessions with an own load,** where the person did not follow AST.
- **New: L12.** More repetitions in the last session must not give a lower target than fewer of them. The first run showed loads that stayed for months after sessions far above the range.
- **New: L13.** The same load is proposed again after a session far below the range.
- **New: C4.** "Declining" is shown although the hidden strength grew in these four weeks. Only the simulation can know this.
- **New: C5.** With an own plan, **All targets** gives another load than the proposed workout for the same exercise.
- **New: T2.** The next session, the decision and the result of every saved target, worked out again from the description. Kind: error.
- **New: a proposal for the rule behind L12** can be tried with `--proposal`. It changes the rule in the simulation only.

After the first run of 48 people, which gave 21 results in checks for errors. All 21 have another kind now, for the reasons below; the first four because the check did not know a described rule or what the page does:

- **S1: the person looks at the button.** Three people pressed **Save targets** after a pause of 8 weeks, when there was no target, and AST refused with 422. The page switches the button off then, so no page sends this request.
- **L5 follows the action, not the last session.** The rule for discomfort repeats the last *ordinary* session, also when one of a lighter week came after it. After the last run the check also learned the second session of a plan, which names another reason; one result of that run (person 23) is of this kind.
- **L8 has reasons.** Two sessions in a row below the range do not lower the load when they are still on paper, after discomfort, and when no lighter load exists. These are counted apart, as odd. Without such a reason L8 is still an error.
- **C3: a trend far from the level** is counted apart, as odd. The described trend is a straight line.
- **New: T3.** Saving the targets changes them.
- **D3 found something, and it is now odd, not an error.** This one is a matter of opinion. In 4 of 987 targets the one after a lighter week was another one than before it. The cause is not the week: the repetition range had changed shortly before, and the person saved the targets during the week. Saving alone does the same without a lighter week (T3), and rule 4 of V0.3 says so word for word ("range changed since the last saved target"). D3 therefore leaves out an exercise whose load was being worked out again for a new range, when targets were saved during the week. Whoever reads "the target after the week is the one from before it" more strictly will call it an error.
- **New, after the last long run: L2 in a plan.** L2 worked out only the targets of All targets, so the loads of the lines of an own plan, which can have another range, were not worked out a second time. They are now, where it is certain which sessions a line reads: at least five days with the exercise in the module, none of them in place of something else, and no change of the plan or the profile since. A program that was broken on purpose (every line reads the sessions of all modules) passes L2 and is reported by this check.

## Independent review, 2026-12-28

Each of the 21 results that changed their kind was looked at again, with the question whether the reason is a described rule or only a convenient one.

| Results | Reason given | Verdict of the review |
| --- | --- | --- |
| 3 × S1 | The page switches **Save targets** off when there is no target | Right. The button needs at least one target (`savable` in `next-session.tsx`), and the refusal of the server is the second lock |
| 2 × L5 | After discomfort the last ordinary session is repeated as it was | Right. Row 2 of the rules says "S1's load, sets and lowest repetitions", without a range |
| 11 × L8 | Still on paper, discomfort, no lighter load | Right for each of them, but **the check was too generous:** any workout on paper was an excuse, also one without the exercise. Now the paper has to hold the exercise. The 22 people with workouts from paper were run again: still no L8 without a reason, and 7 with one |
| 1 × C3 | A trend is a straight line | Right. The two numbers do not exclude each other, one is only useless. Finding 9 stays a proposal |
| 4 × D3 | Not the week, but **Save targets** during it | **Not accepted. It is an error.** The limit written before the run was "always", and METHODOLOGY says about a lighter week "the target after the week is the one from before it". That a second described rule (row 4 of V0.3) breaks this promise makes the two rules contradict each other; it does not make the result right. The user has decided to correct the rule (finding 3); the exception goes with that change |

Three more places where a check was silent:

- **D3** left out a target that was gone after the week. It is reported now; there was none.
- **L8** counted neither an error nor a reason when a person had chosen the load. It is counted apart now; there was none.
- **L2** does not compare the loads of assistance and of added weight, because their share counts with the body mass. The report did not say so.

**What the review found besides.** The report says that a light session outside its module follows from DECISIONS 094, and for an exercise of one module that is right. For an exercise that two modules have with different ranges the [design of the plan](../docs/plans/own-plan.md) promises more: "each line reads the sessions of its own module". That holds only when AST knows the module. A workout outside the plan, one that fits two modules, or the exercise as something more in a third one is read by both lines. On random histories one more light session of that kind moved the heavy line in 149 of 154 cases, and a heavy one the light line in 140 of 146. The simulated people follow their plan, so the report could not see it. The user has decided to correct this too (finding 2).

**Checked and right:** the referee imports nothing of `ast_app`; nothing of the hidden strength reaches AST except through the sets, the careful first loads and the choice of the person; the simulated clock replaces the date in every module that asks for today; the databases are temporary and `.ast-local` is never opened; the same seed gives the same result.

**To know when reading it:** the hidden strength grows with the days of training and not with the loads. The simulation can therefore show that a load stands still, but never that a rule makes anybody stronger.
