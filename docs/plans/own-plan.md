# Own training plan

**Status: decided on 2026-12-26 ([section 10](#10-decisions-of-the-user), DECISIONS 093). Stage 1 is released in 0.6.0a4 after an independent review (2026-12-27). Stage 2 is released in 0.6.0a5 after an independent review (2026-12-27, DECISIONS 096 to 100): the user decided not to wait for a month of use (DECISIONS 095).** The roadmap calls it "Mode B". Loads and dates come from the synthetic demo; from the user's own history only summary errors in percent are given.

## 1. The idea and the user's rules

The user writes a plan of modules (A, B, C) and their order. A line of a module names an exercise or only a muscle, optionally with sets, a repetition range and a target load. AST fills in the missing exercises, loads and substitutes.

| # | Rule set by the user |
| --- | --- |
| 1 | Order instead of weekdays. A missed workout breaks nothing, and a module can be chosen by hand. |
| 2 | The plan comes first. AST never changes it, it only gives hints. |
| 3 | Without a plan everything works exactly as today. A plan can be switched on and off. |
| 4 | A swap is for one workout, unless "Change in the plan" is chosen. |
| 5 | The plan is entered in a form or pasted as text, like notes. |
| 6 | An exercise without history gets no estimated load. The page shows the user's last results in at most two similar exercises, without working out a load. A `start` load of one's own can stand in the plan. |

Rule 6 first asked for an approximate load from similar exercises. The study below did not support it, so the user withdrew it on 2026-12-26 (decision 1). V0.5 therefore holds without an exception: no load is invented and none is transferred.

| Stage | Content |
| --- | --- |
| **1** | Modules and order, form and pasted text, next workout from the plan, exercises for a muscle, substitutes, results in similar exercises |
| **2** | Target load as steps, whether the pace is enough (without faster progression), hints for the plan |

## 2. Study of the careful start

Script: [careful_start_replay.py](../../research/careful_start_replay.py). Report on the demo: [careful-start-replay.md](../../research/careful-start-replay.md). The history of each exercise was hidden, its first load was estimated from earlier workouts of similar exercises and compared with what was lifted.

**Threshold set before any result was read**, for each kind of pair, on first sessions: at least 5 exercises, a median absolute error of at most 15%, at most 10% of the starts too heavy, and none too heavy by more than 10%. "Too heavy" means above the load that the session supports for the lower end of the range with nothing in reserve.

**Result: no kind of pair passes.**

- **Demo:** only 2 of 15 exercises had a similar earlier one, too few to judge. With every session hidden, the share of too heavy starts was 0 of 35 between barbell and dumbbells, 15 of 36 between two barbell exercises and 17 of 53 between barbell and machine. The author of the demo chose the strength of each exercise, so these numbers check the procedure and prove nothing about real exercises.
- **The user's history:** no kind of pair passes there either. The median absolute error of a first load was 38% over all pairs, 30% between barbell and dumbbells and 45% between two cable exercises. Barbell and dumbbells came out too light rather than too heavy, cables and machines were wrong in both directions.

After the first look, a narrower rule was found that passes a weaker threshold: free weights with a dumbbell exercise in the pair, and the lowest estimate of all similar exercises. It was chosen on the same data that it passed on, so this proves nothing.

**Decision 1: the careful start is not implemented.** No pair passed the threshold set before the study, and the narrower rule came from the same data. The study is repeated when 10 new exercises with free weights have a first session (decision 12). Published ratios agree with the direction only: dumbbell presses are about 17% below the barbell bench press and 7% below the standing barbell press ([SOURCES](../SOURCES.md#careful-start-of-an-own-plan)).

### What an exercise without history shows

1. The plan's own `start` load, if it has one, with 3 repetitions in reserve.
2. Otherwise "choose a load that leaves 3 repetitions", and the **last results in at most two similar exercises**: name, day, loads and repetitions as they were recorded. Nothing is worked out from them.

Similar: the same movement pattern and mechanics, muscle weights with a cosine of at least 0.8, trained in the last 365 days. This is the definition of the study with a longer window, because the day stands beside the result.

**The second session.** V0.3 has no target yet after one session, because it needs two. The second load is therefore worked out from the first result with V0.3's existing rule for a changed range: e1RM, two repetitions above the lower end (decision 8). Without a break a result in the range never lowers the load (DECISIONS 115). From the second session on, V0.3 decides alone.

## 3. Stage 1: the order

### Which module was trained

AST computes it from the workouts, as it already does for proposals, and stores only the user's corrections.

- An item counts as trained when the workout has its exercise, one of its substitutes, or, for a muscle line, an exercise with that main muscle. One exercise counts for one item.
- **An exact exercise goes before a similar one** (user, 2026-12-27, DECISIONS 094). An exercise that is named in one module never counts as a similar one in another. Pull-ups alone are therefore not the day with the row. A substitute chosen in an accepted proposal (Busy, a swap) still counts for its item. For a muscle line, an exercise named in another module counts only beside another trained item of this module.
- A workout counts as the module with the largest share of trained items, if that share is **at least half**. With equal shares, the module that explains more of the workout wins, then the one with more items trained as written.
- **If two modules still fit equally, AST asks and does not guess** (decision 4). Until the answer, the workout does not move the order. Only one thing answers the question without asking: the workout followed a proposal that the user had accepted for one of these modules.
- Below half, the workout is outside the plan.
- After saving or importing, AST says "Counted as module B · Change". The choice can be another module or "outside the plan", and it stays.

On the demo, whose four sessions were taken as four modules, all 73 workouts were recognized correctly. That is an easy case: its sessions differ clearly.

### What comes next

The order is a list of places and starts again at its end. The next module is the place after the last counted workout. `A, B, A, B` is the same as `A, B`; `A, B, A, C` stays as it is.

| What happened | Next module (order A, B, C; A was last) | Why |
| --- | --- | --- |
| A workout was missed | B | Dates do not matter |
| A was trained again | B | The place after A |
| C was trained instead of B | A | The order goes on from what was trained (decision 3). The page says that B was skipped and when it was last done |
| B was broken off with at least half of its items | C | It counts; the missing exercises are named |
| B was broken off with less than half | B | Button **Count it as done** |
| A workout is entered later for an earlier day | Computed again by date; usually unchanged | Only the last counted workout decides |
| A workout outside the plan | B | It counts for history, loads and muscle balance, not for the order |
| A counted workout is deleted or its date changes | Computed again | Nothing is stored that could become wrong |

Drafts do not count. Workouts from before the plan was saved do not count either: only those dated after the last workout known at that time.

### Changing the plan

Saving makes a new **revision**. Old revisions stay, so the history still says "B, second version". Before saving, AST shows which module comes next: the same one if it still exists, otherwise the first remaining one after it. The user can change it. Workouts, saved targets and proposals are not touched. Several plans can be saved, and at most one is on.

## 4. Stage 1: the workout from a module

There is no second engine. A new function `propose_module` in `ast_app.planning` puts existing parts together:

| Question | Existing part | What is new |
| --- | --- | --- |
| Load and repetitions | V0.3 targets of the candidates | The range of the plan line; the second session from the first result |
| Exercise for a muscle | Values of the V0.5 selection: muscle need, history, compound first | Only this line is filled. It avoids exercises named elsewhere in the plan |
| Substitutes | `find_substitutes`: same muscles, gym, how often it is trained | One for the same main muscle has a known load, where there is one |
| No history | – | The `start` load of the plan, or the last results in similar exercises (section 2) |
| Followed or not | `workout_outcome` | Module recognition (section 3) |

**Named exercises always stay.** The limits per muscle, the skeleton and the variety rule do not apply to them. AST only adds a note: trained yesterday, discomfort recorded, not at this gym. If V0.3 asks for fewer sets, the sets of the plan stay and a note says so (decision 9). **A warning about discomfort is always in sight**, also when the plan line changes nothing else.

**A muscle line keeps its exercise** (decision 6). The first choice comes from the selection. Later the line keeps what was trained there last, so that it can progress; a swap for one workout does not change it. The user can write another name into the plan.

**The plan never names equipment.** An exercise continues the comparison group that was trained last, also when that group has no equipment. So a plan cannot split a history that was recorded without equipment.

**Order of values:** the plan line, then the own range or size, the profile, `.env`, the default. The plan does not overwrite own ranges; they apply again when it is off.

**A changed range must be passed on as a change.** The prototype showed why: with a plan range of 6–10, the substitute Barbell Deadlift first came out at 155 kg, after sets of 155 kg × 4, 4, 3. With the earlier range passed as `previous_ranges`, V0.3 works it out again and gives 135 kg.

**The same exercise in two modules with different ranges** (heavy and light): each line reads the sessions of its own module, otherwise the range would seem to change every time. Since `ast-own-plan-v3` this also holds for a workout that counted for no line: its load and repetitions say which line it belongs to (DECISIONS 108). Since `ast-own-plan-v4` a line without a session of its own begins from the last session of 90 days that fits its range, else from the last one of the exercise (DECISIONS 114).

### Substitutes and "Busy"

- Every exercise has up to two substitutes with their own loads, never a load taken from the planned exercise.
- **Busy** takes the next substitute for this workout. It is not a rejection and does not change later proposals.
- **Change in the plan** makes a new revision with the other exercise. Sets and range stay; target and start loads are removed, because they belong to the old exercise.
- If the gym does not have an exercise, the first substitute takes its place for this workout, shown as "instead of …" (decision 7).
- **Print:** the sheet already lists substitutes with loads. New: the module, the one after it, and a place for the load and repetitions of every set. Every module can be printed, not only the next one.

### With the rest of AST

| Part | Behavior |
| --- | --- |
| Next workout | Without an active plan, the same code and answers as today. With one, the module takes the place of the selection; **Without the plan this time** gives today's proposal |
| Saved proposals | Keep the plan revision and place they were made from. A waiting one is replaced for two new reasons: the plan changed, another module is next. Switching the plan off shows an earlier waiting proposal again, if it still applies and no module was saved since: saving a proposal replaces every waiting one |
| Goals | Unchanged. A target load in a plan is not a goal (stage 2) |
| Profiles | Fill what the plan leaves open, and set the rules of progression |
| Notes import | No new notation. The result names the module of each workout |
| Export and copies | The data file gets the new tables, and older files stay readable. The plan can also be copied as text. SQLite copies contain it anyway |
| Data for the next stages | Proposals from a plan do not count towards the 20 that check the selection, because the plan made the choice |

## 5. Text format

```text
Plan: Three days
Order: A, B, C

A: Bench day
Barbell Bench Press 4x5-8 target 100
Seated Cable Row 3x8-12
shoulders 3x10-15
```

- A line is a name, then optionally `sets x repetitions`, `target` and `start` with kilograms. Loads are written as the exercise is usually logged, so per hand for dumbbells.
- **The first number is sets.** In notes it is the load. `80x8` is refused with an explanation.
- `3x10` is read as 8–10, since progression needs a range (decision 5). The preview always shows the range that was read. `3x` gives only the sets, and what is missing is left to AST.
- A muscle is one of a fixed list of words in English or Polish, for example `back` or `plecy`, `legs` or `nogi`. It must be the whole name: "Shoulder Press" stays an exercise.
- `Order:` can be left out; the modules then follow as written.
- Names are matched as in notes, with remembered names and a choice for unclear ones. Every problem names its line. Nothing is saved before the preview is confirmed.
- Text to plan and back gives the same plan. The examples of the guide are run as tests, like those of the notebook notation.

## 6. Two examples on the demo

Computed for 2026-12-18. A test reads the two texts and both tables from this page and compares them with the answers of the API. Many substitutes have no load, because the demo trains few exercises.

### A, B, C

```text
Plan: Three days
Order: A, B, C

A: Bench day
Barbell Bench Press 4x5-8 target 100
Seated Cable Row 3x8-12
shoulders 3x10-15
triceps 3x10-15

B: Leg day
Barbell Back Squat 4x5-8
Barbell Romanian Deadlift 3x6-10
calves 3x10-15
abs 3x12-20

C: Pull-up day
Pull-Up 3x6-12
Flat Dumbbell Bench Press 3x8-12
Seated Dumbbell Shoulder Press 3x8-12 start 14
biceps 3x8-12
```

| Module | Line | Proposed | Substitutes |
| --- | --- | --- | --- |
| A | Barbell Bench Press | 4 × 5–8, 92.5 kg, aim 6 | Incline Dumbbell Press, 34 kg per hand · Flat Dumbbell Bench Press, choose a load |
| A | Seated Cable Row | 3 × 8–12, 70 kg, aim 10 | Barbell Bent-Over Row, choose a load · Single-Arm Dumbbell Row, choose a load |
| A | shoulders | Dumbbell Lateral Raise 3 × 10–15, 11 kg per hand, aim 13 | Machine Lateral Raise, choose a load · Cable Lateral Raise, choose a load |
| A | triceps | Cable Triceps Pushdown 3 × 10–15, 32.5 kg, aim 13 | Dumbbell Overhead Triceps Extension, choose a load · EZ-Bar French Press, choose a load |
| B | Barbell Back Squat | 4 × 5–8, 125 kg, aim 6 | Leg Press, 205 kg · Barbell Front Squat, choose a load |
| B | Barbell Romanian Deadlift | 3 × 6–10, 105 kg, aim 9 | Barbell Deadlift, 135 kg · Dumbbell Romanian Deadlift, choose a load |
| B | calves | Machine Standing Calf Raise 3 × 10–15, 70 kg, aim 15 | Dumbbell Standing Calf Raise, choose a load · Single-Leg Calf Raise, body weight |
| B | abs | Hanging Knee Raise 3 × 12–20, aim 15 | Hanging Leg Raise, body weight · Cable Crunch, choose a load |
| C | Pull-Up | 3 × 6–12, aim 12 | Weighted Pull-Up, +5 kg · Seated Cable Row, 70 kg |
| C | Flat Dumbbell Bench Press | 3 × 8–12, choose a load, 3 in reserve; last results in Barbell Bench Press, Incline Dumbbell Press | Barbell Bench Press, 77.5 kg · Incline Dumbbell Press, 32 kg per hand |
| C | Seated Dumbbell Shoulder Press | 3 × 8–12, 14 kg per hand (from the plan), 3 in reserve | Barbell Overhead Press, choose a load · Machine Shoulder Press, choose a load |
| C | biceps | Dumbbell Biceps Curl 3 × 8–12, choose a load, 3 in reserve | Cable Biceps Curl, choose a load · Barbell Curl, choose a load |

If C is trained instead of B, the next module is A, and the page says that B was skipped.

### A, B, A, B

```text
Plan: Full body
Order: A, B, A, B

A: Squat day
Barbell Back Squat 3x5-8
chest 3x6-10
back 3x8-12
triceps 2x10-15

B: Hinge day
hamstrings 3x6-10
Incline Dumbbell Press 3x8-12
back 3x8-12
biceps 2x10-15
abs 3x12-20
```

| Module | Line | Proposed | Substitutes |
| --- | --- | --- | --- |
| A | Barbell Back Squat | 3 × 5–8, 125 kg, aim 6 | Leg Press, 205 kg · Barbell Front Squat, choose a load |
| A | chest | Barbell Bench Press 3 × 6–10, 82.5 kg, aim 6 | Incline Dumbbell Press, 32 kg per hand · Flat Dumbbell Bench Press, choose a load |
| A | back | Seated Cable Row 3 × 8–12, 70 kg, aim 10 | Barbell Bent-Over Row, choose a load · Single-Arm Dumbbell Row, choose a load |
| A | triceps | Cable Triceps Pushdown 2 × 10–15, 32.5 kg, aim 13 | Dumbbell Overhead Triceps Extension, choose a load · EZ-Bar French Press, choose a load |
| B | hamstrings | Seated Leg Curl 3 × 6–10, 42.5 kg, aim 10 | Barbell Romanian Deadlift, 105 kg · Lying Leg Curl, choose a load |
| B | Incline Dumbbell Press | 3 × 8–12, 32 kg per hand, aim 9 | Barbell Bench Press, 77.5 kg · Flat Dumbbell Bench Press, choose a load |
| B | back | Pull-Up 3 × 8–12, aim 12 | Weighted Pull-Up, no added load · Seated Cable Row, 70 kg |
| B | biceps | Dumbbell Biceps Curl 2 × 10–15, choose a load, 3 in reserve | Cable Biceps Curl, choose a load · Barbell Curl, choose a load |
| B | abs | Hanging Knee Raise 3 × 12–20, aim 15 | Hanging Leg Raise, body weight · Cable Crunch, choose a load |

"back" stands in both modules and gets two different exercises. The order is saved as A, B, so after A, B, A the next module is B.

## 7. Data, migration and API

Migration `0010_own_plans` adds tables and nullable columns. No existing row changes. A downgrade removes the plans and says how many; proposals made from a plan stay as ordinary ones.

| Table | Content |
| --- | --- |
| `training_plans` | `user_id`, name, `activated_at`: null when the plan is off (a unique partial index allows one plan that is on per user) |
| `training_plan_revisions` | plan, number, order (list of module labels), first place, last day known when it was saved and the workouts of that day |
| `training_plan_modules` | revision, position, label, name |
| `training_plan_items` | module, position, `exercise_id` **or** muscle (exactly one), sets, range, target load, start load and their convention |
| `plan_workout_marks` | plan, workout, module label, or null for "outside the plan" (only corrections) |
| `plan_proposals` (new columns) | `plan_revision_id`, `plan_module` |

- Only `training_plans` needs a `user_id`; the others are reached through it (DECISIONS 039). A mark checks that plan and workout have the same owner.
- A revision is never changed after saving. Every change of a plan adds one, also a change of the order.
- The rules of recognition and of a workout from a module get the version `ast-own-plan-v1`. `ast-plan-v2` and `ast-progression-v2` do not change. (Version 2 of the starter catalog brought `ast-plan-v3` and `ast-progression-v3` later, for all proposals: DECISIONS 102. `ast-own-plan-v2` puts an own exercise of another module before one that was never done: DECISIONS 103. `ast-own-plan-v3` keeps a heavy and a light line of one exercise apart: DECISIONS 108. `ast-own-plan-v4` begins each of them from the last session that fits: DECISIONS 114.)
- The data file lists the new tables, and a catalog merge moves the exercises of plan lines. An imported plan comes in switched off when another one is on here.

| Request | Purpose |
| --- | --- |
| `GET, POST /plans` · `GET, PUT, DELETE /plans/{id}` | Plans; `PUT` makes a revision and refuses an outdated one with 409 |
| `POST /plans/parse` · `GET /plans/{id}/text` | Text to preview, plan to text |
| `POST /plans/{id}/activate` · `/deactivate` | On and off |
| `GET /plans/progress` · `GET /plans/{id}/progress` | The next module, the last counted workout, what was skipped, what is asked |
| `GET /plans/{id}/workouts` | What the workouts since the plan was saved counted as |
| `PUT, DELETE /plans/{id}/workouts/{workout_id}` | Correct a counted workout |
| `GET /planning/next-workout?module=B` | The proposal, with a new field `plan` (null without a plan); `plan=off` for "without the plan this time" |
| `POST /planning/proposals/{id}/swap` | New `scope`: `once` (default) or `plan` |

### Tests

- **Without a plan:** every answer of the API on the demo compared with that of `main`, as in V0.5b, and privately on a copy of the user's database. The only difference allowed is the empty field `plan`.
- **Order:** each row of the table in section 3, every order of entering the same workouts, deleting, editing and two workouts on one day.
- **No load invented:** without history and without `start` there is never a load, only results that were recorded.
- **Comparison groups:** with a history without equipment, every line and substitute continues the group that was trained last.
- **Text:** round trip, both languages, random input, each error with its line.
- **Owner scoping, migration up and down, data file of 0.6.0a3, backup, catalog merge,** and the demo with both examples as fixed results.
- **Browser:** setting up the plan with the keyboard only, print, switching on and off, narrow screen.

## 8. Screens

**Next workout** gets a third tab, **My plan**, beside the workout and the targets. Everything else stays where it is.

```text
MY PLAN                                         [Paste text]
Name  [Three days                ]     Order [A, B, C      ]

A [Bench day]                      sets   reps     target   start
  1 [Barbell Bench Press       ]   [4]   [5-8 ]   [100]    [   ]   ↑ ↓ ×
  2 [Seated Cable Row          ]   [3]   [8-12]   [   ]    [   ]   ↑ ↓ ×
  3 [Any exercise for: shoulders]  [3]   [10-15]  [   ]    [   ]   ↑ ↓ ×
  + exercise or muscle   (Enter adds the next line)
B [Leg day  ] …
[+ Module]
Next workout: A (first time)            [Save and switch on]  [Save only]
```

```text
PASTE TEXT                              WHAT AST READ
Order: A, B, C                          Order A → B → C → A …
A: Bench day                            A Bench day
Barbell Bench Press 4x5-8 target 100    ✓ Barbell Bench Press   4 × 5–8   target 100 kg
wyciskanie skos 3x10                    ? Which one?  [Incline Dumbbell Press ▾]  3 × 8–10
back 80x8                               ! Line 5: the first number is sets (1–10).
```

```text
NEXT WORKOUT · B Leg day                Plan: Three days      then C Pull-up day
Last: A on 14 December · Change         [Another module ▾] [Without the plan this time]
1 Barbell Back Squat   4 × 5–8   125 kg   aim 6                        [Busy] [Swap ▾]
  or: Leg Press 205 kg · Barbell Front Squat, choose a load
…
[Save] [Print]

After Busy:  1 Leg Press  4 × 5–8  205 kg  (instead of Barbell Back Squat)
             Only this workout · Change in the plan · Undo
```

```text
PRINT                                   B Leg day · 18 December · then C Pull-up day
Barbell Back Squat      4 × 5–8   125 kg          ___ kg × ___  (one for each set)
   or Leg Press         4 × 5–8   205 kg
   or Front Squat       4 × 5–8   own load, leave 3 in reserve
Flat Dumbbell Bench     3 × 8–12  own load, leave 3 in reserve
   similar: Incline Dumbbell Press 32 kg × 10, 9, 9 per hand (14 December)
```

**Less than 3 minutes for A, B, C.** Estimated with the keystroke model of the [audit](../ux-audit.md), for the 12 lines of the first example and a plan the user already has in mind:

| Way | Steps | Time |
| --- | --- | --- |
| Form | 12 lines × 6.6 s (13 keys, 2 decisions, short wait), 3 modules × 5.3 s, opening, checking and saving 15 s | about 1 min 50 s |
| Pasted text that already exists | Opening, pasting, reading the preview, two unclear names, saving | about 45 s |

**Measured in the browser** on 2026-12-26 at the same speed (280 ms a key, 1.35 s a decision, 1.5 s a click with the mouse), with the first example on the demo:

| Way | Counted | Time |
| --- | --- | --- |
| Form | 256 keys, 7 clicks, 30 decisions | 2 min 12 s |
| Pasted text that already exists | 4 clicks, every line of the preview read | 26 s |
| A, B, C to A, B, A, B | 4 clicks on the page, 5 from Next workout | 11 s |

The speed is that of the model, not of a person. A third way, a plan made from recent workouts, was in the draft and is not part of stage 1.

## 9. Stage 2

**Target load as steps.** `target 100` means 100 kg for at least the lower end of the range in one set, the same definition as a goal. AST lists the available loads on the way: from 92.5 kg these are 95, 97.5 and 100 kg. V0.3 alone decides when the next step comes. A target never raises a load sooner.

**Is the pace enough?** With a date (`target 100 by 2027-03-31`), AST compares the pace needed with the recent one, both from the V0.4 code. Demo, Barbell Bench Press for 5 repetitions until 2027-03-31:

| Target | Needed, e1RM a week | Recent | Text |
| --- | --- | --- | --- |
| 100 kg | 0.58 kg | 0.95 kg | Recent pace is faster than needed |
| 105 kg | 0.97 kg | 0.95 kg | Recent pace is about as needed |

"About" means within 10%. The text describes the past and gives no chance of success. With too little history it says so, with the reasons of V0.4. Without a date only the steps are shown (user decision, 2026-12-27). **Save as goal** makes an ordinary goal; the line then points to it, so there are not two targets to maintain.

**Hints for the plan.** They compare the weighted sets of one round of the order with the V0.5 share of each muscle. A hint appears below 60% of the share, at most three at a time, and each can be hidden. In the first example, at the demo's four workouts a week, these are hamstrings, abdominals and calves, each at 47%: "Hamstrings: about 3 more sets in a round would reach your share." Two more hints: a muscle that is missing completely, and an exercise that was replaced by the same other one three times in a row. Nothing changes without a click.

**As built (2026-12-27).** The rules are in [METHODOLOGY](../METHODOLOGY.md), the reasons in DECISIONS 097 to 100.

- A step is done when one set of the target's comparison group reached it, also before the plan was made, and its date is in sight. When the next workout is clearly lighter than the best result, the page says that this is not the level of today (user decision). If the loads of the gym do not contain the target, the first heavier one reaches it.
- The table above is a test: both targets give these paces and answers. Without a date there is neither a pace nor **Save as goal**. With too little data the page says how many sessions are missing at least.
- The hints use the sets of the plan itself, so they never say that somebody trains too little. Forearms, traps, lower back and adductors give none, also when a plan leaves them out (user decision).
- The hints are there while a plan is written or pasted, as soon as every module of the order has a line. They never keep it from being saved. A hidden one comes back only after a change of the plan that is about it, for example the sets for its muscle (user decision).
- The limit of 60% stays, named as a heuristic (user decision). Only use can show whether it is a good one, whether three hints are too many, and whether the comparison of the paces helps.

## 10. Decisions of the user

Taken on 2026-12-26 (DECISIONS 093).

| # | Question | Decision |
| --- | --- | --- |
| 1 | A careful start for exercises without history? | **No automatic one for now.** No pair passed the threshold set before the study, and the narrower rule came from the same data. Instead the page shows the last results in at most two similar exercises, without working out a load |
| 2 | A `start` load of one's own in the plan? | **Yes**, for every exercise without history |
| 3 | After C instead of B: go on with A, or go back to B? | **Go on with A.** A short note says that B was skipped and when it was last done |
| 4 | From which share does a broken-off workout count? | **Half of the lines.** If two modules fit equally, AST asks and does not guess |
| 5 | What does `3x10` mean? | **8–10.** The preview always shows the range that was read |
| 6 | Does a muscle line keep its exercise? | Yes, until it is swapped in the plan |
| 7 | An exercise that the gym does not have? | The first substitute, only for this workout |
| 8 | The second session after a first one? | **The load is worked out from the first result** |
| 9 | V0.3 suggests fewer sets than the plan, for example after a break? | The sets of the plan stay, with a note. **Warnings about discomfort stay in sight** |
| 10 | Several saved plans? | Yes, one switched on |
| 11 | Target load and goals? | Separate, with "Save as goal" in stage 2 |
| 12 | When is the careful start studied again? | **After 10 new exercises with free weights** |
| 13 | Muscle words in Polish too? | Yes, both languages |
| 14 | When? | **Stage 1 now**, stage 2 after about a month of use. Changed on 2026-12-27: stage 2 at once (DECISIONS 095) |

## 11. Order of work

1. Tables with revisions, the migration in both directions, owner scoping, data file and backups.
2. Pure rules: recognition of a module, the next one, an exercise for a muscle, substitutes. No second engine of progression.
3. The text format in Polish and English, with a preview and clear errors.
4. The page of the plan: form, pasting, several plans with one switched on, and an order that is easy to change.
5. Next workout from the plan: another module, "Busy", a swap once or in the plan, print.
6. "Counted as module B · Change" after saving and after an import.

Not planned: weekdays or a calendar, automatic changes of a plan, supersets, warm-ups in the plan, plans shared between users, plans written by a language model.
