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
- History without equipment is only described: how to add the equipment safely (section below, written with the results).

## Commits

1. A with its tests, guide and screenshots.
2. B with its tests, guide and screenshots, and the comparison with the audit.

No merge and no push before the user's review.
