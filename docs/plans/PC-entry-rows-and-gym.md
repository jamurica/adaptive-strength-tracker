# PC additions: one row for each set, and a gym for the whole workout

2026-12-25, branch `feat/entry-rows-and-gym`. Proposals A and B of the [audit](../ux-audit.md#proposals-not-implemented), chosen by the user. C to G are not part of it. No migration and no new dependency.

## A. One set in one row

**Today** a set takes 246 pixels in the workout form, so three sets fill a window of 768 pixels.

**Layout**

- A set is one row: number, weight, repetitions, RIR, type, status, muscular failure, note, remove. The names of the columns are written once, above the rows.
- When the form is at least 52 rem wide, every field is in the row and nothing is folded. That includes a window of 1366 pixels.
- When it is narrower, type, status, failure and note move to a second line behind **Set details**. If one of them is filled, the line is always open. The width of the form decides (a container query), not the width of the window.
- Usual values (Working, Completed, Unknown) are muted, so that another one stands out.
- Every field keeps its accessible name, and every row is still the group "Set 1", "Set 2".

**Keyboard**

- **Tab** goes through the fields. **Enter** goes on: to the weight or the repetitions when they are missing, else to the next set. After the last set it adds one. In an empty last set it removes this set and goes to the search for the next exercise.
- **Add set** puts the focus on the new set. Removing a set or an exercise leaves the focus beside it.
- On a phone the focus does not move by itself, because it would open the keyboard.

## B. A gym for the whole workout

**What is stored does not change.** A workout has no gym of its own. The choice only helps to pick the equipment, which has a gym. When a saved workout is opened, its gym is read from its equipment if all of it belongs to one gym. Comparison groups and old entries stay as they are.

**One rule for the form, quick entry and the import**, on the server (`equipment.py`):

| History of the exercise at this gym (completed workouts) | What AST does |
| --- | --- |
| One piece of equipment | Suggests it, marked **Suggested** |
| Several | Asks. The likely ones are buttons, the last used first. **No equipment** is an answer too |
| None | Suggests nothing and says so. The equipment of the gym is first in the list |

- Several pieces used to give the last one (057). That is a guess, and a wrong one starts or feeds the wrong comparison group. So this part of 057 changes, for the import too.
- An open question stops **Finish workout** and the import, because a question that is easy to miss would leave the results without equipment. A draft can be saved.
- A suggestion follows a change of the gym. An own choice stays.
- In an exercise that has sets already, equipment is filled in only when its loading convention and execution are the ones shown, because the typed loads were meant that way. Otherwise AST asks.

**Import**

- The gym on the date line still works. A gym that AST does not know is named, and one can be chosen instead.
- **Gym** beside the year applies to every workout whose date line names none. Each workout has its own choice too.
- A chosen gym works as if its name were on the date line, so it also gives the default title.

**API**

- `GET /equipment/suggestions`: for each exercise and gym of the owner, the suggested equipment or the candidates. Read-only, limited to the owner.
- `POST /notebook/preview` and `/import` accept `gym_id`, and `gym_id` for each workout. The preview has `gym_id` for each workout, `ask` and `candidates` for each piece of equipment, and `equipment_questions` in the summary.

## Checks

- Unit and API tests for the rule, the owner, the import and the draft; browser tests on desktop and mobile. The iPhone suite runs in CI only.
- axe-core on the workout form and the import. Screenshots at 1366, 1920 and 390 pixels are viewed.
- Clicks, keys, scrolling and time are measured with the method of the audit and compared with its results.
- History without equipment is only described: how to add the equipment safely ([below](#history-without-equipment)).

## Results

Times and clicks are in the [audit](../ux-audit.md#proposals-a-and-b-implemented), checks in [HANDOFF.md](../HANDOFF.md).

## Changes after the review

2026-12-25, DECISIONS 082. A device is filled in only when that goes on with a comparison group; otherwise it is offered. One device is never a question. Before saving, the form, the import and **Train** say when a choice starts a separate group, with the number of earlier entries. `GET /equipment/suggestions` became `GET /equipment/history`, which also has the entries of each group.

## History without equipment

**Decided by the user on 2026-12-25: old sets are not filled in, neither by hand nor by a script.** The rest of this section is the description on which the decision was taken.

Nothing here is implemented, and AST never fills old entries in by itself. Sets without equipment are a comparison group of their own, so their records, targets and progress do not count together with sets on known equipment.

**Why not automatically.** The entry does not say which device it was, nor at which gym. The device used most later is only a guess, and a wrong one joins two series that cannot be compared. A target would then start from a load of another machine. Unknown is better than wrong.

**A few workouts, by hand.** Open the workout, choose the equipment in each exercise and save. The loads, their convention and the identity of the workout stay. AST says so when the equipment is loaded in another way than the sets were entered; then leave the entry alone or check it first.

**Many workouts: a script, if the user wants it.** Proposed after the example of `scripts/backfill_personal_aliases.py`:

1. A backup first (`scripts/backup_db.py`), and a dry run that only lists the entries without equipment: exercise, first and last date, number of workouts and sets, convention and execution.
2. The user writes the answers: this exercise, from this date to that one, on this equipment. There is no answer by default and no suggestion from later workouts.
3. The script changes only entries of this owner that still have no equipment, whose convention and execution are the ones of the chosen equipment. Everything else is listed and left alone.
4. It runs in one transaction with `--apply` and writes a list of the changed entries, so the change can be undone. Loads, repetitions, names and dates do not change.
5. Afterwards records and targets are computed again by themselves. Goals and saved targets that belong to the group without equipment have to be checked by hand, because their history moves away.

It should be tried on a copy of the database first.

## Commits

1. A with its tests, guide and screenshots.
2. B with its tests, guide and screenshots, and the comparison with the audit.

No merge and no push before the user's review.
