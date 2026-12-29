# Cardio

**Status: planned and implemented at the user's request on 2026-12-30 (DECISIONS 118), on `feat/cardio-and-templates`.** Values in the examples are synthetic.

## 1. What the user decided

| # | Rule |
| --- | --- |
| 1 | An entry has a date, a kind (pool, run, treadmill, bike, elliptical, other), a time, a distance and a note. Time or distance is enough. AST works out the pace: min/100 m in the pool, min/km for a run, km/h on a bike. |
| 2 | A day with only cardio is valid. Cardio can be on the day of a strength workout. |
| 3 | The notebook import reads the lines that it skipped, in Polish and English, and shows the time, distance and pace. `5:20 min` is the whole time; a pace only stands with `/km` or `/100m`. What cannot be read without doubt is asked. |
| 4 | The strength entries of the same notes do not change at all. |
| 5 | Importing the same notes again doubles nothing, and cardio can be added to days that are stored already without touching their workout. |
| 6 | A page with the list, the time and distance of each week, and the longest and fastest entry of each kind. The dashboard shows cardio in the activity. |
| 7 | Cardio changes no load, proposal, break, plan, muscle map, record or data condition. |

## 2. The entry

A table of its own, `cardio_entries` (migration 0013), not a kind of workout. No code of the strength side reads it, so rule 7 holds by construction and is proved by a comparison.

- `duration_s` in whole seconds, up to 24 hours; `distance_m` in whole metres, up to 1,000 km. One of them is required.
- The pace is worked out on request and never stored. It needs both values. Treadmill has min/km like a run; elliptical and other have km/h (agent).
- `original_text` keeps the line of the notebook. The next import recognizes an entry by it, also after its values were corrected in AST.
- Several entries on one day are allowed, also equal ones.

## 3. Reading a line

Only a line that the import skipped until now can become cardio, and one that names a kind and has a time or a distance but no set such as `80x8`. Everything else takes the way it took before. So the names, sets, supersets and questions of the strength entries stay the same.

| Written | Read as |
| --- | --- |
| `600m`, `1.2 km`, `1,2 km` | Distance |
| `25 min`, `90 s`, `1 h 20 min`, `1.5 h` | Time |
| `5:20 min`, `1:05:30` | The whole time: 5 min 20 s; 1 h 5 min 30 s |
| `5:20/km`, `2:05/100m`, `12 km/h` | A pace. With only a distance or only a time beside it, it gives the other one |
| Other words | The note |

**Asked, with the possible readings as buttons where there are two:**

- a time such as `1:20` without a unit (hours and minutes, or minutes and seconds);
- `30 m` that can be metres or minutes;
- a number without a unit, or two times or two distances;
- a line that names two kinds, or a kind with only a pace;
- a pace that does not agree with the time and distance beside it, and a speed that nobody has on that kind.

A name alone, such as `Basen`, is skipped with a warning as before. A question blocks the import until it is answered or the entry is left out, like an unknown exercise.

## 4. The import

The preview lists cardio in a section of its own, each entry with its date, a tick, and fields for the kind, time and distance. A new entry is ticked, one that is stored already is not. The workouts keep their own ticks, so a stored day can get only its cardio.

An entry is stored already when the same day has one with the same line of the notebook, or with the same kind, time and distance. Each stored entry stands for one line: two equal lines of a day are two entries.

Sleep, energy and soreness belong to a strength workout. On a day with only cardio they are left out with a warning.

## 5. Page and dashboard

- **Cardio** in the navigation: add, edit, delete, a choice of the kind, the last 12 weeks as two charts (time and distance have different units, so they are not one chart), the longest and fastest entry of each kind, and the list.
- *Longest* is the largest distance, and the longest time only while no entry of the kind has a distance. *Fastest* is the best pace of an entry with both values. The first one counts when two are equal.
- An entry without a time is missing in the weekly time, and one without a distance in the distance. The page says how many.
- **Dashboard:** each week of the activity counts workouts and cardio, with the cardio of the present week in words.

## 6. Checks

- Migration up and down, the full export and import, a file of before the change, owner scoping.
- All targets, proposals, plans, maps, records, goals and data conditions of the demo and of a temporary copy of the user's database, before and after adding cardio on many days: identical.
- The strength part of the preview of real notes, before and after the change: identical.
