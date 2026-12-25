# Audit of convenience on the PC

2026-12-25, branch `fix/ux-audit`, version 0.6.0a2. AST is an application for the PC (DECISIONS 078), so this audit looks at two tasks on a computer: what happens before a workout and what happens after it.

## Result

| Scenario | Goal | Before | After |
| --- | --- | --- | --- |
| 1. From `start.ps1` to a printed sheet, with one exercise swapped | under 60 s | 35 s | 31 s |
| 2a. Pasted notes of 5 exercises, to the end: outcome, records, what next | under 120 s | 160 s | 41 s |
| 2b. The same workout with quick entry, only until it is saved | under 120 s | 167 s | 87 s |
| 2b. Quick entry, to the end | under 120 s | about 280 s | 98 s |

All goals are met now. The times are estimates for a person who knows the program, not measurements of a person ([method](#method)).

Speed was not the worst problem. Three faults cost data or left a question open: quick entry could lose typed sets without a word, a saved workout showed no result, and the dashboard led to neither scenario.

## Method

- **Data:** the synthetic demo database with 73 completed workouts. The user's own database was not used.
- **Window:** 1366 × 768, the smallest common laptop size, in Chrome. The changed pages were also viewed at 1920 × 1080 and 390 × 844.
- **Clicks, keys and scrolling** were counted by a script that went through the real pages. Scrolling is given in window heights.
- **Time** is the measured waiting plus an estimate with the keystroke-level model: 0.28 s for a key, 1.1 s to point, 0.2 s to click, 0.4 s to move the hand between mouse and keyboard, 1.35 s to decide on each action.
- **Own assumptions**, the same before and after: 1 s for each window height scrolled, 10 s to read the proposal, 10 s to check the import preview, 5 s for the outcome and 5 s for records (before the changes, 5 s for each of the five record pages).
- **Not included:** the walk to the printer, and in 2a the typing of the notes. Typing these six lines takes about 45 s more, so 2a then needs about 87 s.
- **Not measured:** the end of 2b before the changes. The table adds the 113 s that 2a needed for the same steps after saving.
- **Accessibility:** axe-core 4.10.3 (WCAG 2.0 to 2.2, A and AA, and best practice) on six pages: dashboard, next workout, history, notebook import, workout form, all targets.

## Scenario 1: before the workout

| Step | Before | After |
| --- | --- | --- |
| Start `start.ps1`; the browser opens | 5.6 s | 5.6 s |
| Get to the proposal | **Next workout** in the navigation. The dashboard did not mention it | **Open and print** on the dashboard, beside the exercises |
| Read the proposal and its substitutes | 10 s | 10 s |
| Swap an exercise | One click, which also accepts. The confirmation appeared 1,100 pixels above the visible part, and the keyboard focus was lost | One click. The confirmation is visible, and the focus is on the new exercise |
| Print | Scroll back to the top, **Print**, confirm in the browser | **Print** is always in sight, confirm in the browser |
| Photograph instead | Not possible on one screen: the page is about 2,900 pixels high | **Show on one page** |

| Until | Clicks | Window heights scrolled | Time without the start |
| --- | --- | --- | --- |
| Swapped and accepted | 2 → 2 | 1.6 → 1.6 | 20.9 s → 20.2 s |
| Printed | 4 → 4 | 3.6 → 1.6 | 29.7 s → 25.6 s |

## Scenario 2: after the workout

**2a. Notebook import**, 5 exercises with 15 sets, two names to confirm:

| Until | Clicks | Keys | Window heights scrolled | Time |
| --- | --- | --- | --- | --- |
| Saved | 8 → 4 | 2 → 2 | 4.1 → 2.7 | 46.1 s → 31.0 s |
| Outcome of the proposal and next workout seen | 9 → 4 | 2 → 2 | 7.9 → 2.7 | 59.9 s → 36.3 s |
| Records of all 5 exercises seen | 24 → 4 | 48 → 2 | 10.5 → 2.7 | 159.6 s → 41.3 s |

**2b. Quick entry**, the same workout:

| Until | Clicks | Keys | Window heights scrolled | Time |
| --- | --- | --- | --- | --- |
| Saved | 17 → 3 | 120 → 129 | 37.7 → 0.6 | 166.7 s → 87.4 s |
| Outcome, records and next workout seen | not measured → 3 | not measured → 129 | not measured → 0.6 | about 280 s → 97.7 s |

## Findings and fixes

**P1:** data is lost, or a scenario cannot be finished without searching. **P2:** costs time or misleads every time. **P3:** small, with one obvious solution. All findings below are fixed.

### P1

| # | Finding | Fix |
| --- | --- | --- |
| 1 | Sets typed in **Quick entry** but not added yet were left out when the workout was saved. The page said "saved"; in the test 3 of 5 sets were stored | Saving stops at the field and says that these sets are not in the workout yet |
| 2 | After saving, nothing showed the result. The outcome was about 2,400 pixels down on another page, and new records had to be looked up exercise by exercise | **After this workout** opens after an import and after **Finish workout**: the outcome of the proposal, new records with the previous value, and the next workout. It uses a new read-only endpoint |
| 3 | The dashboard showed neither the next workout nor a way to the notebook import | The first panel has both: the next workout with **Open and print**, and **After the workout** with **Import notebook** and **Start workout** |

### P2

| # | Finding | Fix |
| --- | --- | --- |
| 4 | In the workout form the search stayed above all exercises, and each exercise adds about 1,440 pixels, so every exercise meant a longer way back | The search is below the exercises |
| 5 | The form could not be filled from the keyboard: **Enter** in the search did nothing, a chosen exercise did not take the focus, and the focus was lost after adding sets | **Enter** takes the first result, which is marked. The focus goes to **Quick entry**, stays there after **Ctrl+Enter**, and **Tab** leads to the next search |
| 6 | A link, **Back** or a reload discarded an unsaved workout or import text without a question | AST asks first |
| 7 | **Print** also printed a proposal that was not saved, and AST could never compare it with the workout | **Accept and print** is the main button. **Print** appears after accepting |
| 8 | The buttons and the confirmation were out of sight after a swap, and the focus was lost | The buttons stay at the top of the window and the confirmation in its corner. The focus follows the action |
| 9 | The proposal did not fit on a photograph | **Show on one page**: a light table with exercises, warm-up, targets and substitutes |
| 10 | In the import, recognized names took as much space as the ones to confirm: 3,509 pixels for 5 exercises | Recognized names are folded into one line |
| 11 | Confirming an uncertain name took two clicks in a list | The likely exercises are buttons |
| 12 | The state of the import and its button were never visible together, and the text field had to be clicked first | Both stay at the bottom of the window. The field has the focus |

### P3

| # | Finding | Fix |
| --- | --- | --- |
| 13 | With AST stopped, the message was "The request could not be completed." | The message names `start.ps1` |
| 14 | Every page had the same title in the browser tab, and the tab had no icon | Each page has its title, and AST has an icon |
| 15 | "No load given: choose one that leaves RIR 2" was repeated on the sheet and filled it | The sheet says "your own load, RIR 2" |
| 16 | Two regions of Next workout had the same name for a screen reader, the only violation axe-core found | The names differ. axe-core reports no violation on the six pages |

### Checked, no change needed

- **Contrast:** no violation. axe-core cannot judge some texts on gradients or under fixed bars; these were viewed and are legible.
- **Focus:** the outline is clearly visible everywhere.
- **Print:** black on white, one A4 page for 4 exercises, with room to write.
- **Messages about notation and empty workouts** say what is wrong, where, and how to write it.

## Proposals, not implemented

These change the layout of whole pages, touch earlier decisions or need the user's choice. The user chose A and B first, then D, E and F. All five are implemented ([A and B](#proposals-a-and-b-implemented), [D, E and F](#proposals-d-e-and-f-implemented)). C and G are postponed by the user.

| # | Proposal | Why | What to consider |
| --- | --- | --- | --- |
| A | One row for each set in the workout form | A set takes about 258 pixels, so three sets fill the window. Correcting and checking a workout means scrolling | The largest remaining gain in the form. A new layout for the whole page, also on narrow screens |
| B | A gym in the notebook import and the workout form, chosen once for the workout, with equipment suggested from it | Without equipment, results go to a separate comparison group, and records and targets lose their continuity | A gym named in the date line already does this. Decisions 057 and 058 say that nothing is guessed without a gym; an explicit choice would keep that rule |
| C | Remember the last gym on Next workout | After a trained proposal the choice returns to "Any gym" | Wrong for a person who changes gyms often, unless it is easy to see |
| D | Clear names for **Start workout** (the form), **Start this workout** and **Train** (set by set) | The names do not say which one is for entering a finished workout. For example: **Enter workout** | Changes the guide, screenshots and tests, but no data |
| E | Next workout: a shorter introduction and a narrower row of settings | The proposal starts below the middle of a 768-pixel window | The settings are needed when the gym changes |
| F | A shortcut on the desktop for `start.ps1` | Starting AST needs a PowerShell window | Changes the user's computer, so only at the user's request |
| G | Dates in messages from the server in the same form as on the page | One message says 2026-12-22, the page says Dec 22, 2026 | Small, but affects every server message with a date |

A and B were the most useful next steps: A for quick entry, B for reliable records and targets.

## Proposals A and B, implemented

2026-12-25, branch `feat/entry-rows-and-gym` ([plan](plans/PC-entry-rows-and-gym.md), DECISIONS 081). Both columns were measured on the same day with the operator of this audit, on fresh demo data at 1366 × 768. "Before" is `main` after the review of the audit. It gave the times of the audit again, 31.0 s and 87.4 s, so the numbers can be compared.

| Workout of 5 exercises with 15 sets, until it is saved | Clicks | Window heights scrolled | Time |
| --- | --- | --- | --- |
| Import, gym on the date line | 4 → 4 | 2.7 → 2.7 | 31.0 s → 31.1 s |
| Import, no gym in the text, with equipment | 12 → 6 | 2.7 → 2.7 | 55.7 s → 36.3 s |
| Quick entry, without equipment | 3 → 3 | 0.6 → 0.6 | 87.4 s → 87.3 s |
| Quick entry, with equipment | 15 → 5 | 0.6 → 0.6 | 122.4 s → 92.6 s |
| All 15 sets checked in the form, 2 corrected | 3 → 3 | 21.8 → 11.9 | 71.2 s → 54.5 s |

- **The audit left out the equipment.** Its 87 s for quick entry gave results without equipment, in a comparison group of their own. The same with equipment took 122 s and takes 93 s now, still under the goal of 120 s.
- The keys did not change (129 for quick entry, 2 for the import, 6 for the corrections).
- "With equipment" means 4 of the 5 exercises; the demo history has none for the fifth. Every exercise with a question would add one click, about 2.7 s.
- **Height at 1366 × 768:** three sets 762 → 192 pixels, one exercise with three sets 1,441 → 805 pixels.
- Checking all sets counts 1 s for each set, the same before and after.

## Proposals D, E and F, implemented

2026-12-25, branch `feat/pc-names-proposal-shortcut` (DECISIONS 083). The table gives the names in use now; the texts above keep the names of the time.

| Until now | Now | Where |
| --- | --- | --- |
| Start workout, "the full form" | **Enter workout**, "the workout form" | Dashboard, History, title of the form, link on the page Log set by set |
| Train, Log set by set, Start this workout | **Log set by set** | Navigation, dashboard, a draft in History, an accepted proposal, title of the page |
| Start this workout, on the page Train | **Start the proposed workout** | Beside **Repeat the last workout** and **Start empty** |

**Next workout at 1366 × 768**, fresh demo data with a proposal of 4 exercises, in pixels from the top of the page:

| What | Before | Now |
| --- | --- | --- |
| The proposal starts, any gym | 483 | 312 |
| The proposal starts, a gym without a saved list of equipment | 805, below the window | 315 |
| The first two exercises with reasons and substitutes end, any gym | 1,246 | 769 |
| One exercise takes about | 300 | 160 |

- The introduction is one line, and the tabs are beside the title, also on **All targets**.
- The list of a gym's equipment is one line in the settings until it is opened. It says when no list is saved.
- Why a proposal is new is said in one line above the exercises and in full below them.
- From a window 1,200 pixels wide, the target, the reasons and the substitutes of an exercise are beside each other. Narrower windows and phones keep the order below each other.
- axe-core finds no violation at 1366, 1920, 1024 and 390 pixels; nothing is wider than the window.

**The shortcut** (`scripts/create_shortcut.ps1`) starts `start.ps1` with the icon of AST. Another click while AST runs opens it in the browser instead of an error about a port in use. Starting takes no PowerShell command any more.
