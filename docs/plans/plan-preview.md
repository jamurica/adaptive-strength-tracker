# Preview of a plan over 8 weeks

**Status: built on 2027-01-02, at the user's request** (DECISIONS 127); it waits for the review on `feat/plan-preview`. Loads in the examples are synthetic.

## 1. What the user decided

| # | Rule |
| --- | --- |
| 1 | More than one workout ahead may be shown, but **only as a display of AST's rules under a given assumption**. It is no forecast of strength and no plan that stores anything. |
| 2 | In **My plan**, for a saved plan, for a plan in the form and for a template: **Preview 8 weeks**. The choices are 2, 3 or 4 workouts a week and one of three scenarios: every set as aimed · in every third workout of an exercise its last set misses repetitions · as the first one, with a week off in the middle. |
| 3 | Exactly the rules of **Next workout**, step by step on data in memory. No second copy of a rule, nothing written, no migration. |
| 4 | A table of weeks and modules with load, repetition range and sets; apart from it when a load rises, and after which workout a target load would come. Print. |
| 5 | An exercise without history and without a start load gets no invented number. The preview says what is missing. A lighter week, a break, the loads of a device and one exercise in two modules work as in Next workout. |
| 6 | One sentence above the table: this follows from the rules on the assumption that you train like this. No dates as promises, no estimated strength, no word about future progress. |
| 7 | The page answers within 2 seconds. |

## 2. How it works

`backend/ast_app/plan_preview.py` repeats what the owner does:

1. Ask `next_in_plan`, the function behind Next workout, for the workout of the day.
2. Write it down as sets in memory (`SetObservation`), with the loads the page shows.
3. Give the planner the history with these sets (`Planner.with_workouts`) and go to the next training day.

The planner reads the database once. Every later step reads its copy in memory, so the order of the modules, the exercise a muscle line keeps, gaps, breaks, lighter weeks and discomfort come from the same code as always. The pure part (days and repetitions of a scenario) is `ast_app/planning/preview.py`. Which workout reaches a target comes from `PlanTargets`, which already decides that for **Steps to your targets**.

| Plan | What is asked |
| --- | --- |
| Saved, unchanged | The plan as it is, also when it is off: then as after switching it on |
| In the form, for a saved plan | The next revision, which is never stored |
| New, pasted or a template | A plan that is never stored; every earlier workout is from before it |

`POST /plans/preview` takes the content of the form, as `POST /plans/hints` does, with `plan_id`, `next_place`, `per_week` and `scenario`. A POST, because the body holds a plan. It stores nothing.

## 3. The assumptions (the agent's details)

- **Training days** in a week, counted from the first workout: 1 and 4 · 1, 3 and 5 · 1, 2, 4 and 5. The first workout is the one of Next workout, on its day.
- **A set as aimed** has the load and the repetitions that the page asks for and its reserve (RIR). Where there is only a range, as for a start load, the lower end of the range.
- **Missed repetitions:** every third time an exercise comes, its last set has 2 repetitions less than the aim, with nothing in reserve. One less would often be the result of the time before.
- **The week off** is week 5, so 4 weeks come before it and 3 after it.
- **The owner follows the workouts as proposed**, as after **Accept**. So a workout that would fit two modules counts as its own one, and AST has no question to ask.
- **Without a load** the exercise is trained with a load that nobody knows. It counts for the order, the muscles and the days, and it never gets a number. The preview lists it with the reason of Next workout.
- **The body mass** stays as it was measured last. Nothing is entered during the preview, so it gets too old after 30 days, as it would in use.
- **The gym** is the one of Next workout for every workout.
- Dates are not shown. The page says "week 3, workout 8".

## 4. The page

A panel in My plan in place of the form, as for **Paste text** and the templates. What is in the form stays. One table for each module: the exercises with sets and range on the left, one column for each week, and in a cell the load and the aim. A cell says sets and range again where they differ, for example in a lighter week. A rise has an arrow and a text for screen readers, so colour is not alone. Below: **When the load changes** and **Target loads**.

## 5. Checks

1. The first workout equals Next workout: exercise, sets, range, aim, reserve and load.
2. The whole preview equals the answers of Next workout while the same workouts are accepted and saved one after the other in a temporary database. For the plan of the demo, both examples of [own-plan.md](own-plan.md), every template, an empty catalog, all scenarios and all numbers of workouts.
3. A lighter week, a break, a device with a list of loads, one exercise as a heavy and a light line, a start load, another gym, another owner.
4. Every row of every table is the same before and after.
5. The time on the demo and on a longer history.
6. The texts of the page hold no word about strength, progress or a forecast.
7. The online demo shows the three scenarios for the plan of the demo.
8. One template on a temporary copy of the user's database, which is deleted at the end.

## 6. Order of work

1. The planner with workouts in memory, the preview and its tests.
2. The panel, the print and the demo online.
3. Guide, screenshots, the local Polish guides, the full verification, the copy of the user's database and the handoff with a checklist for the review.
