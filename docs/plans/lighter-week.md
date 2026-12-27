# A lighter week by hand

**Status: planned, implemented and reviewed at the user's request on 2026-12-27 (DECISIONS 105). It is not on `main` yet.** Loads and dates in the examples are synthetic.

## 1. What the user decided

| # | Rule |
| --- | --- |
| 1 | The user switches a lighter week on, from a chosen day for 7 days, and can end it early or undo it. AST never suggests one and does not judge fatigue. |
| 2 | During it **Next workout**, with and without a plan, has the same exercises with fewer sets and lighter loads. The default values are a heuristic and can be changed in **Settings**. |
| 3 | Its workouts are no decline. They do not lower later loads, are no stagnation and no missed target, and do not spoil the pace. Afterwards the progression goes on from the state before the week. |
| 4 | Records, muscle map and volume show the truth. |
| 5 | The modules of a plan go on in their order. The print and the dashboard say that it is a lighter week. |
| 6 | Such weeks are counted in **Data for the next stages**. Export, import, backups and the migration in both directions carry them. |
| 7 | Without a lighter week every result is the same as before. |

## 2. The week

One row per week: the first and the last day, and the owner. Nothing is stored in a workout. Whether a workout is in a lighter week follows from its date alone, so a workout entered later, an import and a changed date need no special case, and undoing a week makes its workouts ordinary again.

- **At most 7 days.** A new week has exactly 7. Ending it early moves the last day; the days can also be corrected later. A week may lie in the past or in the future.
- **No overlap.** Two weeks can follow each other directly.
- **End now** makes today an ordinary day again. When a workout of today is logged already, today stays the last lighter day. A week that began today without a workout is removed.

## 3. The lighter workout

The rules first make the ordinary workout, with the ordinary exercises, sets and loads. Only then is it made lighter. So the exercises, their order and the substitutes cannot differ from those of an ordinary day.

| | Default | Can be |
| --- | --- | --- |
| Sets | about 60% of the ordinary ones, at least one less and at least 1: 3 → 2, 4 → 2, 5 → 3, 2 → 1. Fewer than usual when even the lighter load is above the last one | 30–80% |
| Load | 90% of the ordinary one, rounded down to an available load, at least one step lighter | 50–95% |
| Repetitions | unchanged; with body weight alone the lower end of the range | – |
| Reserve | at least RIR 4 | – |

**These values are a heuristic.** In a survey of 246 strength and physique athletes all had such weeks and mostly kept their exercises; coaches describe fewer sets, fewer repetitions or both. No study gives the best share. In one controlled trial a week without any training in the middle of nine weeks gave less strength in the legs and no more muscle ([SOURCES](../SOURCES.md)). AST therefore only does what it is told, and does not say that such a week helps.

- Added weight and assistance are counted with the body mass, as in every other reduction (V0.3). Without a body mass the load falls by one step.
- Warm-ups are worked out again for the lighter load.
- The start load of a plan is made lighter in the same way. Without a load there is none to lower.
- A saved proposal keeps what it was made with. When a week is switched on, moved, ended or undone, a waiting one is made again, with the reason.

## 4. What the week leaves out

For each exercise, a session in a lighter week is **set aside**: the progression, the level and trend of a goal, the pace to a target, stagnation and the outcome of a saved target do not read it. The next saved target waits for the next ordinary session.

**It still counts as an ordinary session when it was one:** with the usual number of sets, and with a heavier load than in the last ordinary session, or with more repetitions in its weakest set at the same load. A heavier workout in spite of the week is therefore not lost, and it can raise the next load. A load is lowered after two weaker sessions only when neither of them is from a lighter week.

**What still reads every session:**

| | Why |
| --- | --- |
| Records, charts, volume, muscle map, goals reached, steps to a target load | They say what was done |
| Balance, variety and the days between two workouts of a proposal | The muscles were trained |
| Rhythm, gaps and breaks of the progression | The user did train. A long break is a break: the longest time without the exercise since the last ordinary session counts, judged by the rhythm from before the week |
| Recorded discomfort | It is a warning. A load is not raised after it |
| The order of a plan | A lighter workout of module B is module B |

The usual number of exercises and sets of a workout comes from the workouts outside such weeks, the usual frequency from all.

An exercise that was done for the first time in a lighter week has nothing to go back to, so this session is its beginning.

**In an own plan** the range of an exercise can differ from the one before the plan or from the one in another module. Whether it changed follows from the last session that the rules read. A lighter session with the new range does not hide the change, and is no result to go on from while another module has an ordinary one (review).

## 5. Where it is

- **Next workout** · a line among the choices at the top switches it on, with the first day. During the week it says until when, what is lighter, and has **End now**, **Change the days** and **Undo**. Each exercise shows its ordinary load and sets beside the lighter ones. Earlier weeks are listed and can be corrected.
- **Goals:** the chart shows the points that the trend reads, and a note says how many sessions are left out.
- **All targets** and the steps of **My plan** keep the ordinary targets, those of after the week, and say so.
- **Settings** has the two shares.
- The printed sheet and the dashboard name the week.
- `GET` and `POST /lighter-weeks`, `PUT` and `DELETE /lighter-weeks/{id}`, `POST /lighter-weeks/{id}/end`; `lighter` in a proposal and `ordinary` in each of its exercises.

## 6. Data

Migration `0012_lighter_weeks`: the table `lighter_weeks` with a non-null `user_id`, and two empty columns in `user_settings`. No existing row changes. The downgrade removes both and logs how many weeks are lost; their workouts stay and count as ordinary ones.

The data file has one more table. A file from before is accepted. An earlier version refuses a file with a lighter week and says why.

## 7. Cases for the tests

1. Without a lighter week: every answer as on `main`, on the demo and on random histories.
2. The week with lighter workouts: the next ordinary target is the one from before the week, for every action of the rules.
3. A workout of the week entered later, and one moved into the week or out of it by its date.
4. Changed days of the week, an early end, undo.
5. A heavier workout in spite of the week.
6. Two weeks in a row.
7. A long break right after the week, and one before it.
8. Discomfort in the week.
9. An exercise done for the first time in it.
10. Saved targets, goals, stagnation, the pace to a target.
11. A plan: the same modules in the same order; a swap during the week; another range than before the plan, or than in another module.
12. Two owners, export and import, the migration in both directions.

## 8. Not a part of it

A suggestion when to have such a week, any judgement of fatigue, other lengths than up to 7 days, and lighter weeks written into a plan.
