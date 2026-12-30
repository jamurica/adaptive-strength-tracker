# Summary of a month

**Status: implemented at the user's request on 2026-12-30, reviewed by another session and corrected on the same day.** Values in the examples are synthetic.

## 1. What the user decided

| # | Rule |
| --- | --- |
| 1 | One page for a chosen month, the last finished one at first, with the month before and after. It opens from Dashboard and History and prints on one A4 page. |
| 2 | It has workouts and weeks with a workout, sets and muscles, new records with the value before, the exercises with the largest change of estimated strength, cardio, the modules of a plan and a lighter week if there were any, and how many sets have an RIR and how many workouts sleep, energy and soreness. |
| 3 | The month before stands beside each value. A difference is shown only with data on both sides, with the number of workouts. An unfinished month is labelled so and does not look like a drop. |
| 4 | Only facts: no judgement, advice, forecast or word about declining form. Measured and estimated stay apart. A change of an estimate that is smaller than the usual spread of the exercise is not shown as progress. |
| 5 | The numbers come from the rules that exist and agree with their pages. No new table. |

## 2. Where each number comes from

Everything is worked out on the request. No new table and no migration.

| Number | Rule, and the page it agrees with |
| --- | --- |
| Workouts | Completed workouts, as in Training history |
| Weeks with a workout | Calendar weeks from Monday that have a day in the month, as on the dashboard |
| Sets, weighted sets of each muscle | Period comparison of the two months (`compare_periods`) |
| Records | `analyze` with the last day of the month as the reference date, as on the page of an exercise. A record is one that beat an earlier result, not only by a change of body mass: the rule of **After this workout** |
| Best estimated 1RM of both months | Period comparison, which needs 2 workouts with an estimate in each month |
| Usual spread | The noise band of stagnation: the median change between two training days in the last 84 days, at least 2% |
| Cardio | The sums of the page Cardio, for each kind |
| Modules | What the workouts count as in the plan that is on |
| Lighter week | The weeks in Settings |
| RIR | Completed working sets, as in **Data for the next stages** |
| Sleep, energy, soreness | Completed workouts, also as there |

## 3. Details (the agent's)

- **An unfinished month** stands beside the same days of the month before: 1 to 12 December beside 1 to 12 November. It has no differences and no changes of estimates at all, because either could look like a drop. The last day of a month still belongs to an unfinished one.
- **A first month** is no full month when the log starts inside it. The page then says on which day it starts.
- **Records are measured ones.** An estimated record can be smaller than the usual spread, and rule 4 forbids to show it as progress. Estimates have a table of their own.
- **A record is the one that stood at the end of the month.** A better one in a later month does not remove it. The value before is the one of the exercise's page, so it can be from the same month; its date is shown.
- **One line for each exercise and comparison group:** the heaviest load if it is a record, else the one with the heaviest weight, and the number of further records. They open on the screen and stay closed in print.
- **Estimates:** the five largest changes in percent, up or down, among those beyond the usual spread. How many stay within it, and how many cannot be compared, is said below. The spread needs 4 training days in 84; with fewer it is unknown, and with more than 10% the history is too uneven, as for stagnation. A change that comes only from body mass is not listed. The page says that a heavier load with fewer repetitions can give a lower estimate.
- **The plan** is the one that is on now, because AST does not store which one was on in a month. After the review the user decided that it is shown only from the month in which it was made (`created_at` in local time), under "By the plan that is on now". In that month nothing stands beside it, because a 0 before the plan would not be a count.
- **On paper:** two columns on A4. At most 10 exercises with records are printed, with the number of the others, and a long month gets a smaller text. Long names count as more lines.

## 4. Cases

Empty month · only cardio · one workout · December beside November and January beside December · a workout entered later · two workouts on one day · an exercise in two comparison groups · a month of 28 days beside one of 31 · an unfinished month from its first day · another owner.

## 5. Checks

- For every month of the demo, each number is compared with the answer of its page.
- The demo prints on one page for every month, and so does an invented month with everything in it.
- September to December on a temporary copy of the user's database, which is deleted at the end.
