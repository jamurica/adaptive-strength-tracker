# Changelog

## 0.6.0a11 · Preview of a plan, calendar of a year, online demo · 2027-01-02

Everything since 0.6.0a10.

**To upgrade:** stop AST, take the new version and start it again. No migration and no new dependency of the program. No target or proposal changes.

**Preview of a plan over 8 weeks** (DECISIONS 127, [guide](docs/USER_GUIDE.md#preview-8-weeks)). On My plan, a saved plan, the plan in the form and every template show what the rules of Next workout give over 8 weeks, for 2, 3 or 4 workouts a week and one of three assumptions. It lists when a load rises, when a target load would be done and where a load is missing, and it prints. It is no forecast and saves nothing. No migration, and no proposal or target changes.

**Calendar of a year** (DECISIONS 128, [guide](docs/USER_GUIDE.md#a-year-at-a-glance)). **Year** in History has one cell for each day: filled for strength, a dot for cardio, and a colour for the number of counted sets. Below it are the workouts, weeks with a workout, sets and cardio entries, for the year and for each month. No migration. In the month calendar a chosen day now shows its cardio too.

**On a narrow screen the menu is one button** with the name of the present page, so the page itself begins at once (DECISIONS 129). On a PC nothing changes.

**Import notebook in January:** when a date without a year is after today and would not be in the year before, one button takes that year. AST never changes the year by itself.

**[A demo in the browser](https://jamurica.github.io/adaptive-strength-tracker/)** (DECISIONS 126): the real pages with artificial data and a fixed day, without installing anything. It saves nothing. AST on your computer does not change, except that **Log set by set** no longer says "Loading" beside an error.

## 0.6.0a10 · Summary of a month · 2026-12-30

Everything since 0.6.0a9.

**To upgrade:** stop AST, take the new version and start it again. No migration and no new dependency. No target or proposal changes.

**Summary of a month** (DECISIONS 123, [guide](docs/USER_GUIDE.md#summary-of-a-month)). **Month summary** on the Dashboard and in History shows one month beside the month before: workouts, sets and muscles, new measured records, changes of the estimated 1RM beyond their usual spread, cardio, the modules of a plan, lighter weeks and how much is recorded. A month that is not over has no changes. It prints on one A4 page. With the keyboard the focus stays on the button or the choice that changed the month, and goes to the button beside it when there is no further month.

**Two studies are published, and neither changes AST.**

- [Competitive powerlifters](research/openpowerlifting.md): no simple forecast of the next result met the limit, and the last pace was worse than "no change" (DECISIONS 122).
- [Questions in ordinary words](research/ask-your-data.md): simple rules and three small language models tried to understand questions about the log. None met the limit, so AST has no such page (DECISIONS 124).

**The setup guides** begin with Git and getting the code, and say which messages of the first start are harmless.

## 0.6.0a9 · Cardio and templates for a plan · 2026-12-30

Everything since 0.6.0a8.

**To upgrade:** one migration, `0013_cardio`. Stop AST, back up the database, run `.\.venv\Scripts\python.exe -m alembic upgrade head` and start both servers again. No new dependency.

**Cardio** (DECISIONS 118, [guide](docs/USER_GUIDE.md#21-record-your-cardio)). It changes nothing in the strength training.

- **A page Cardio** for the pool, runs, the treadmill, the bike, the elliptical and other kinds: time or distance or both, with the pace, the last 12 weeks as charts, and the longest and fastest entry of each kind. The dashboard counts it beside the workouts.
- **The notebook import reads cardio lines** that it skipped before, such as `Basen 800m x30 min`, and shows the time, distance and pace. What is not clear is asked, and what was read can be kept with one button. The same notes again add nothing twice, and a stored day can get only its cardio.
- **Two lines for sets and cardio.** `Bench 80x8, rower 10 min` on one line is an error of the exercise, as before, so that no set is lost.
- The file with all data and the backups have it. The CSV of the workouts does not, and Training history says so. The strength entries of the same notes are read as before.

**Templates for an own plan** (DECISIONS 119, [guide](docs/USER_GUIDE.md#start-from-a-template)). On My plan five ready plans fill in the form and save nothing: full body for two or three workouts, upper and lower body, push, pull and legs, and a short one. Each shows its modules, its sets and whom it is for. Unsaved entries and saved plans are never replaced without asking.

**A line for the obliques in your plan gets an exercise,** like every other muscle, `ast-own-plan-v5` (DECISIONS 120). Before, it stayed empty when AST had to choose. Without a plan the proposals have no share for the obliques, as before.

**Two rare cases of the rules,** `ast-progression-v6` (DECISIONS 117). Every other target stays as it is.

- **The lightest load of an equipment list is always the next one** after a lighter load. After 9 kg with a list from 10 kg on AST proposed 15 kg.
- **After two sessions without a single repetition** the load is one available step lighter, and the page says why. Before, there was no target. Without a lighter load the page says so.

## 0.6.0a8 · The first loads and very large steps · 2026-12-29

Everything since 0.6.0a7.

**To upgrade:** stop AST, take the new version and start it again. No migration and no new dependency. Some targets change, as described below.

- **A README for new readers,** with the method and its results, the limits and a short way to the demo. Setup, upgrades, backups, data transfer and all pictures moved to [docs/](docs/README.md), word for word.
- **A licence:** AST is open source under the [MIT License](LICENSE).

**Corrected rules,** `ast-progression-v5` and `ast-own-plan-v4` (DECISIONS 113 to 115). No migration. Saved targets and proposals stay as they are, and every target outside the cases below is the one of before ([before and after](research/first-loads.md)).

- **A very large next step waits.** When the next load is a third heavier or more, for example 15 kg after 10 kg on a stack, and AST's own estimate says that you cannot do the lower end of your range there, the load stays and you add repetitions. The page says at how many the load rises. After 20 in every set AST proposes the next load in any case. Smaller steps work as before.
- **A heavy and a light line of a new plan each begin from their own day.** Before the first workout of a line AST takes your last session of the last 90 days whose repetitions fit its range, and only without one your last session. Discomfort in the last session holds the load, also when that was a day of the other line; once the line has a workout of its own, only its own discomfort does.
- **A break in a plan is a break of the exercise.** Every day with it counts, also in the other line. Before, a heavy line started lighter after four weeks of only light days. After weeks without the exercise both lines still start lighter, each on its own first day, until the exercise was done on three days, or on as many as one round of the plan has.
- **A result in the range of the plan never lowers the load,** unless there was a break. The second workout of an exercise in a plan could be lighter than the first although every set was in the range: 80 kg × 8 with 8–12 gave 75 kg. It now stays at 80 kg, and the aim is one repetition more.
- **A rounding error** could take one step off a load that is worked out again: 80 kg × 10 for 8–12 gave 77.5 kg and not 80 kg.
- **A load lighter than everything on the list of a device** no longer jumps to the lightest one there when AST's estimate is below it: 5 kg × 9 beside 10, 15 and 20 kg gave 10 kg and now keeps 5 kg.
- **Two texts:** after a session with nothing but zeros the page no longer speaks of too many repetitions, and the workout of a plan names the discomfort that holds the load, and a later one as well.
- **Artificial people** with light exercises and large steps have 7% instead of 34% of their sessions below the range. The price: the load rises later there.
- In the API the exercises of a proposal have a new field, `above_range`: the repetitions to aim for stand above the range while a step waits. The preview of a profile has it too, with `target_reps`.

## 0.6.0a7 · Rules corrected after a simulated year · 2026-12-28

Everything since 0.6.0a6.

Four user decisions after the [simulated year](research/year-simulation.md). New rules: `ast-progression-v4`, `ast-own-plan-v3`, `ast-forecast-v2`. No migration and no new dependency. Saved targets, proposals and forecasts stay as they are. Decisions 107 to 112.

**To upgrade:** stop AST, take the new version and start it again. Some targets change, as described below.

- **More repetitions than the range has never give less than its top.** 12 kg × 13 with a range of 8–10 raises the load as 12 kg × 10 does. Before, it often stayed. Discomfort, a break and a lighter week hold it as they do at the top, and so does a low RIR, unless the estimated 1RM itself allows more. When the next load is at least 10% heavier, the page says that you may manage fewer reps at first.
- **Save targets never changes a target.** After a change of the range the load is worked out again until you train the exercise, saved or not.
- **A heavy and a light line of one exercise stay apart.** A light workout no longer takes the heavy load of your plan down, and a heavy one no longer moves the light one up, also when AST cannot tell which module it was. After a change of the plan such a workout keeps the range of its day.
- **"Declining" is gone.** AST says only what it knows: "Estimate 4.3% lower than four weeks ago". In the simulation the word was wrong in most cases. In the API the state `declining` of the stagnation is now `lower`, and on a goal the fact stands under "Last four weeks".
- **Compared before and after** on 96 artificial people that were not used for the design ([report](research/rules-after-simulation.md)): 71 large drops of a load become 14, standstills fall by 17%, and no load goes up and down more often.

## 0.6.0a6 · A lighter week, when you want one · 2026-12-27

Everything since 0.6.0a5. **Without a lighter week AST works as before**; only the windows changed, which start in their first field.

**To upgrade:** stop AST, back up the database, then run `python -m alembic upgrade head` (migration `0012_lighter_weeks`: the table `lighter_weeks` and two empty columns in `user_settings`, no existing row changes). [Upgrade](docs/UPGRADE.md#upgrade-a-v05-or-v06-database) has the commands. No new dependency, and no new exercises to seed. Decisions 105 and 106.

**A lighter week** ([plan](docs/plans/lighter-week.md), [guide](docs/USER_GUIDE.md#a-lighter-week), DECISIONS 105):

- **You switch it on** on Next workout, from a chosen day for 7 days, and can end it, move it or undo it. AST never suggests one and does not judge how tired you are.
- **The same exercises with fewer sets and lighter loads,** with and without your own plan: about 60% of the sets, 90% of the load and at least RIR 4. The two shares are rules of thumb and can be changed in Settings. The ordinary target stands beside the lighter one. The print and the dashboard name the week.
- **It is no decline.** Its workouts lower no later load, are no stagnation and no missed target, and do not slow the pace to a goal. Afterwards your targets go on from before the week. A workout that was heavier in spite of it counts. Records, volume and the muscle map show what you did.
- **Settings › Data for the next stages** also counts lighter weeks and breaks of at least 7 days.
- `GET` and `POST /lighter-weeks`, `PUT` and `DELETE /lighter-weeks/{id}`, `POST /lighter-weeks/{id}/end`. New fields: `lighter` in a proposal, `ordinary` in its exercises. The export has one more table; earlier files are accepted.

**Fixed:** a window starts in its first field and not at **Close**. One without fields starts at the button that changes nothing.

**Reviewed** before the release by a session that did not write it ([handoff-archive](docs/handoff-archive.md)).

## 0.6.0a5 · Targets and hints for your plan, and twice as many exercises · 2026-12-27

Everything since 0.6.0a4. The main points:

- **Your plan says where you are:** the steps to a target load, whether the pace is enough for its date, and at most three hints, which never change the plan.
- **121 exercises instead of 60,** so that a taken rack or machine has a substitute, with Polish names and an easier search.
- **AST keeps to your exercises.** One that you never did stays a substitute, unless the gym has nothing else for that muscle or you reject your only one.
- **Loads, sets and ranges of your exercises are worked out as before.**

**To upgrade:** stop AST, back up the database, then run `python -m alembic upgrade head` (migration `0011_plan_targets_and_hints`: two empty columns, no existing row changes). For the new exercises, run `python -m ast_app.seed` afterwards; it only adds. [Upgrade](docs/UPGRADE.md#upgrade-a-v05-or-v06-database) has the commands. No new dependency. Decisions 095–104.

**A larger exercise catalog** ([why these](docs/plans/larger-catalog.md), [guide](docs/USER_GUIDE.md#7-the-exercise-library-aliases-and-administration)):

- **121 exercises instead of 60,** chosen so that a taken rack or machine has a substitute: more for the chest, hips, calves, forearms, traps, lower back, abdominals and shoulders on other equipment. Each has its muscles, equipment, way of counting the load, a default range, a short description and names in English and Polish. The first 60 got Polish names too.
- **Your database changes only when you run `python -m ast_app.seed`.** Your own exercises, edits and names stay; an exercise whose name you already use is left out and listed (DECISIONS 101).
- **The notebook import gives the same exercises and the same first suggestions as before.** Up to two new ones can follow. A Polish name is recognized without its letters too.
- **The library is easier to search:** any words in any order, Polish letters optional, words for muscles such as `calves` or `łydki`, filters by primary muscle, equipment and own workouts, and shorter cards. Exercises from your own workouts come first among equal results, also in the forms of goals and plans.
- **Your own exercises keep their place.** One rests after two workouts only when another own or a basic one trains the same region. An exercise that you never did stays a substitute, also for a line of your plan with only a muscle (`ast-own-plan-v2`, DECISIONS 103).
- **Substitutes:** of equally similar ones, those on other equipment come first. Rules `ast-plan-v4`, `ast-progression-v3`, `strength-v2` and `hypertrophy-v2`; no load, limit or range of an earlier exercise changes (DECISIONS 102). A proposal saved before is marked as made by earlier rules.

**Own training plan, stage 2** ([plan](docs/plans/own-plan.md), [guide](docs/USER_GUIDE.md#steps-to-a-target-load)):

- **Steps to a target load:** the available loads on the way to it, the done ones with their date, and the next one. A target never raises a load sooner. A result from before the plan counts, and when your next workout is clearly lighter than it, the page says that this is not your level today. `GET /plans/{id}/targets`.
- **Is the pace enough?** A target can have a date, in the form or as `target 100 by 2027-03-31` (`cel 100 do 31.03.2027`). AST compares your recent pace with the needed one by the rules of the goals, without a chance or a forecast, or says how many sessions are missing. **Save as goal** makes an ordinary goal after a click.
- **Hints for the plan:** at most three, about a muscle with few sets or none and about an exercise that you always replace by the same other one. A change is previewed, goes into the form and is saved only by you. Each hint can be hidden and comes back only after a change that is about it, for example the sets for its muscle. Forearms, traps, lower back and adductors get none. They are there already while a plan is written or pasted, and never keep it from being saved. The share behind them and the limit of 60% are heuristics, not a recommended volume. `GET /plans/{id}/hints`, `PUT /plans/{id}/hidden-hints`, `POST /plans/hints`.

**Fixed:**

- Of two workouts on one day, a proposal that AST chose is compared with the one that fits it better, and of equal ones with the one entered first (DECISIONS 096).
- A new target or date in a plan leaves an accepted workout as it is. Only a change of what the workouts contain asks for a new one (DECISIONS 103).
- What you type into the form of a plan right after saving it is no longer lost.

**Reviewed** before the release: the catalog by a session that did not write it, and the targets and hints a second time with fresh eyes ([handoff-archive](docs/handoff-archive.md)).

## 0.6.0a4 · Your own training plan, and how you felt in the notes · 2026-12-27

Everything since 0.6.0a3. The main points:

- **Before a workout:** write your own plan of modules A, B, C once, or paste it as text. **Next workout** then shows the next module with its loads.
- **During it:** **Busy** takes a substitute when a rack is taken, and the printed sheet lists the substitutes with their loads.
- **After it:** AST says which module the workout was, and sleep, energy and soreness can stand in the notes as one line.
- **Without a plan that is on, AST works as before.**

**To upgrade:** stop AST, back up the database, then run `python -m alembic upgrade head` (migration `0010_own_plans`: new tables and two empty columns, no existing row changes). [Upgrade](docs/UPGRADE.md#upgrade-a-v05-or-v06-database) has the commands. No new dependency, and no new exercises to seed. Decisions 092–095.

**Own training plan, stage 1** ([plan](docs/plans/own-plan.md), [guide](docs/USER_GUIDE.md#20-train-by-your-own-plan)):

- **My plan**, a new tab of **Next workout**: your own modules A, B, C with exercises or only muscles, and their order without weekdays. Written with the keyboard or [pasted as text](docs/PLAN_TEXT.md) in English or Polish, with a preview of every line. Several plans, one switched on.
- **Next workout** shows the next module with loads by the known rules, says what counted last and what was skipped, and lets you choose another module or a workout without the plan.
- **Busy** takes the next substitute. A swap is for one workout, or goes into the plan with **Change in the plan**.
- **The sheet** has the substitutes with their loads and a place for the load and repetitions of every set.
- **After saving or importing**, AST says which module the workout counted as, with **Change**. If two modules fit equally, it asks. An exercise that you wrote in one module never counts as a similar one in another (DECISIONS 094).
- **No invented loads:** an exercise without history shows your start load, or your last results in at most two similar exercises.
- **Without a plan that is on nothing changes.** All answers of the API were compared with the version before; only empty fields are new.
- API: `/plans` with its revisions, `POST /plans/parse`, `GET /plans/{id}/text`, `GET /plans/progress`, `GET /plans/{id}/workouts` and corrections of a workout; `module` and `plan` on `GET /planning/next-workout`, `module` when a proposal is saved, `scope` of a swap. Rules `ast-own-plan-v1`; `ast-plan-v2` and `ast-progression-v2` are unchanged.
- The data file carries plans. A file from an earlier version is accepted; an earlier version refuses a file with plans and says why.
- An independent review before the release found 9 faults, all fixed with tests ([handoff-archive](docs/handoff-archive.md)).

**Notes and data:**

- **How you felt, in the notes:** a line such as `sen 7, energia 3, zakwasy 2` or `sleep 7, energy 3, soreness 2` below the date fills in sleep, energy and soreness of the imported workout. Every part is optional. The preview shows what was read, and a wrong value is named and blocks the import. Notes in which none of these words is followed by a number give the same result as before.
- **Data for the next stages**, at the end of **Settings**: how much of the data that planned features wait for is recorded, needed and missing.
- **After an import** the message says how many working sets have no RIR.
- API: `GET /data-progress`; `readiness` in the workouts of the notebook preview; `working_sets_without_rir` in the result of the import; eight new issue codes of the notation.

## 0.6.0a3 · For the PC: convenience, settings, your data in one file and training profiles · 2026-12-26

Everything since 0.6.0a2. The main points:

- **Before a workout:** the dashboard and **Next workout** show the proposal at once, with **Accept and print** and one page to photograph.
- **After a workout:** one row for each set, entry without the mouse, one gym for the workout with its equipment suggested, and **After this workout** with new records and what comes next.
- **Settings:** your own values and repetition ranges, remembered names, and a training profile: Hybrid, Strength, Hypertrophy or Maintenance. Without a choice AST works as before.
- **All your data in one file** for another computer, a muscle region for the obliques, and a shortcut on the desktop.

**To upgrade:** stop AST, back up the database, then run `python -m alembic upgrade head` (migrations `0007_settings`, `0008_obliques` and `0009_profiles`) and `python -m ast_app.seed` (three new exercises). [Upgrade](docs/UPGRADE.md#upgrade-a-v05-or-v06-database) has the commands. No new dependency.

### V0.5b · Training profiles · 2026-12-26

Migration `0009_profiles` adds an empty column to the own settings; no existing row changes (DECISIONS 089). The plan is section 9 of [docs/plans/V0.5.md](docs/plans/V0.5.md).

- **Training profile** on **Settings**: Hybrid (the default), Strength, Hypertrophy and Maintenance. A profile sets the weights of the regions, the default repetition ranges, the sets per exercise and the limits of the muscle map. Hybrid gives the same results as before.
- **A preview before the choice:** each value now and after with its source, the changed ranges, the next workout with both profiles, the levels of the map, and what stays.
- **Your own values and ranges go first**, then the profile, then `.env` and the defaults. Settings names the source of every value and lists the ranges in use.
- **Saved proposals, targets and goals do not change.** A proposal of another profile stays on **Next workout** with a note and a button for a new one.
- API: `GET /settings` has `inherited`, `inherited_from`, `profile` and `profiles`. New: `PUT /settings/profile`, `GET /settings/profiles/{name}/preview`, `GET /progression/rep-ranges/in-use`, `profile=current` on `GET /planning/next-workout`.
- `AST_TRAINING_PROFILE` sets the profile of an owner who chose none.
- **No sudden jump of a load:** in Strength and Hypertrophy a load that is worked out again for another range rises by at most 5% or one step at a time (review, DECISIONS 090). Hybrid and Maintenance keep the rule from before.
- **Settings** names the profile as the source of every range in Strength and Hypertrophy, also where the range equals the default (review).
- `research/profile_replay.py` compares the four profiles on the demo or, privately, on your database.

### Review of the completions · 2026-12-26

DECISIONS 088. No migration beyond the two below.

- **Import of all your data:** a workout that is in both places is recognized by its date and sets and is not doubled; rows that are here with other values are counted as **Different here** instead of "Here already"; later forecasts of a goal that is here are added; an exercise that joins one with another name is named; a file with a missing part is refused. The answer of the API has `different` and `other_names`.
- **A draft opened again** shows the gym of its equipment, and a question about equipment stops **Finish workout** only when you chose the gym in that form.
- **Settings:** the API refuses `true` and `"3"` as numbers.
- Three tests no longer depend on the date of the computer.

### Completions on the PC · 2026-12-25

Migration `0007_settings` adds a table; no existing row changes (DECISIONS 084). Migration `0008_obliques` adds a muscle and assigns it to two exercises of the catalog (DECISIONS 087). Run `python -m ast_app.seed` afterwards for three new exercises.

- **Settings** is a new page: the usual number of exercises and sets of a proposal, the limits of the muscle map, the age of a body measurement that still counts, and all your repetition ranges in one list. An empty field follows the default or `.env`, as before.
- **Names remembered from notes** are listed on the same page. Point one to another exercise or forget it; only later imports change (DECISIONS 085).
- **All your data in one file**: export everything you entered and import it in another AST, with a table of what would be added before anything is stored (DECISIONS 086). The CSV files stay as they are.
- **Obliques** are a muscle of their own, with a region on the muscle map (`ast-muscle-map-v2`) and three new exercises: Cable Woodchop, Dumbbell Side Bend and Russian Twist. The two leg raises of the catalog count for them by half, also in the past. No other number changes, and the proposals stay as they were (DECISIONS 087).
- API: `GET /transfer/data.json`, `POST /transfer/data/preview` and `POST /transfer/data`.

### Names, Next workout and a shortcut · 2026-12-25

Proposals D, E and F of the [audit](docs/ux-audit.md#proposals-d-e-and-f-implemented) (DECISIONS 083). No migration and no new dependency.

- **Enter workout** is the name of the form for a workout that is over, and **Log set by set** of the screen for the time between two sets, on every page. Until now they were called Start workout, full form, Train and Start this workout.
- **Next workout** shows the proposal at once: at 1366 × 768 the first two exercises are in the window with their reasons and substitutes. The settings are one row, a gym's equipment opens by a click, and the reasons for a new proposal are below it.
- `scripts/create_shortcut.ps1` puts a shortcut with the icon of AST on the desktop.
- `start.ps1` opens AST when it runs already, instead of reporting a port in use.

### Additions on the PC · 2026-12-25

Proposals A and B of the [audit](docs/ux-audit.md#proposals-not-implemented) ([plan](docs/plans/PC-entry-rows-and-gym.md), DECISIONS 081). No migration and no new dependency.

- The workout form shows each set in one row with all its fields. Three sets take 192 pixels instead of 762. In a narrow window the rarer fields are folded, but a filled one is always shown.
- **Enter** in a set goes on to the next one, adds a set after the last, and leaves an empty last set for the next exercise.
- **Gym** is chosen once for a workout, in the form and in the notebook import. The equipment you always used there for an exercise is filled in and marked. If you used several, AST asks, and finishing or importing waits for the answer. The gym is not stored, and old entries do not change.
- A suggestion never moves an exercise to another comparison group. Where it would, the equipment is only offered (DECISIONS 082).
- If the equipment you choose starts a separate comparison group, the form, the import and **Train** say so before you save, with the number of earlier entries.
- Changed: with several devices at a gym, the import used to take the last one. Now it asks, too.
- The import names words on a date line that are none of your gyms, and each workout there has its own **Gym**.
- API: `GET /equipment/history`, and `gym_id` for the text and for each workout in the notebook import.

### Convenience on the PC · 2026-12-25

Fixes from the [audit of convenience](docs/ux-audit.md) (DECISIONS 079). No migration and no new dependency.

- Fixed: sets typed in **Quick entry** but not added were left out of the saved workout without a word. Saving now stops at the field.
- Added **After this workout**, shown after an import or a finished workout: the outcome of the proposal, new records with the previous value, and the next workout (`GET /workouts/{id}/records`).
- The dashboard starts with the next workout and the ways to enter a finished one.
- **Next workout** has **Accept and print** and **Show on one page**. Its buttons stay in sight, and only an accepted workout is printed.
- The workout form can be filled without the mouse: **Enter** takes the first exercise found, **Ctrl+Enter** adds the sets and **Tab** goes on to the next exercise. The search is below the exercises.
- The notebook import offers likely exercises as buttons, folds recognized names and keeps its state and button in sight.
- AST asks before it discards an unsaved workout or import text.
- The message about a stopped tracker names `start.ps1`. Pages have their own titles, and AST has an icon in the browser tab.

Fixes from the independent review (DECISIONS 080):

- Fixed: the mouse wheel over a number field changed its value while the page was scrolled, and a browser in English turned `72,5` into 725. Both could store a wrong load.
- Fixed: when the answer to a save was lost, saving again recorded the workout or the import twice.
- **Ctrl+Enter** works before the preview appears. **Enter** in a field no longer saves a draft and closes the form.
- A value that is out of range in a folded section opens the section instead of stopping the save in silence.
- AST asks about unsaved entries only when something would be lost, and staying on the page leaves no trace in the browser's history.
- **After this workout** names the equipment of first results, says when an accepted proposal no longer applies, and leaves out a workout deleted below it. **Accept and print** prints the stored proposal.

## 0.6.0a2 · Backup in a second place (V0.6b) · 2026-12-24

- Added `scripts/offsite_backup.py`: checked copies of the database in another folder (a second disk or a folder synchronized with a cloud), in storage compatible with S3, or in both ([plan](docs/plans/V0.6.md), section 16, DECISIONS 077).
- `copy` reads the new copy back and checks it before it deletes those older than 30 days, so the last good copy always stays. A failure ends with a message, exit code 1 and, for a scheduled task, a window.
- `restore` writes the newest copy to a new file and checks integrity, foreign keys, the schema version, the rows of every table and the age of the newest entry. The working database is only read.
- A database of another training log, such as the demo, is refused. A full disk leaves no half file, and an unexpected error of a scheduled task is shown too, without the data in it.
- The README and the user guide start with the usual way of working: the proposal before a workout, the notebook import or quick entry after it. **Train** is an option. The phone, a server and accounts are postponed (DECISIONS 078).
- The user guide has the steps and the commands for Task Scheduler. `backup_db.py` and tasks that use it are unchanged. No migration and no new dependency.

### Hosted mode, preparation (V0.6c, checkpoint 1) · 2026-12-24

- Added hosted mode as a setting (`AST_MODE`, `AST_PUBLIC_URL`, `AST_STATIC_DIR`): one server for the page and the API, security headers on every answer, changes only from the own origin, and a refusal to start with an unsafe configuration ([plan](docs/plans/V0.6.md), section 15, DECISIONS 075).
- It cannot be started yet: AST has no sign-in, and without one every configuration is refused.
- Added `python -m ast_app.serve`, which in local mode listens on this computer only. No migration.
- Local mode answers only programs on this computer, also when `uvicorn` or Vite was started by hand on a network address or behind a tunnel. `start.ps1` and the commands of the README work as before.
- Hosted mode limits the size of a request, keeps training data out of its log, and refuses to start when the database lies in the folder of the page.

## 0.6.0a1 · Workout screen (V0.6a) · 2026-12-24

- Added **Train**: logging one set at a time on a phone-sized screen, from an accepted proposal, the last workout or an empty one, with targets, last results, load buttons that follow the equipment, substitutes and a check before finishing ([plan](docs/plans/V0.6.md), sections 9 and 14, DECISIONS 074).
- A set exists only after **Save set**. A skipped RIR stays empty.
- Entries are kept on the device first. They survive a reload, a closed tab and a lost connection, and are sent when the connection returns. Sending again records nothing twice. When the workout was changed elsewhere, AST shows both versions and asks.
- A line on the screen always says where the workout is saved. Other pages mention a workout that is not on the server yet.
- **Next workout** has **Start this workout** after a proposal is accepted, and drafts in the history have **Log set by set**. The full form, quick entry and the notebook import are unchanged.
- A workout belongs to the database it was started with. When another one runs at the same address, such as the demo, the workout waits on the device and is not sent there (`GET /log` and the header `X-AST-Log`, DECISIONS 076).
- A workout opened on one day and trained on another gets the day of its first set. Without a device, or with one of unknown loading, an exercise goes back to its usual loading convention.
- On a narrow screen the main button of the dashboard is **Log set by set**.
- The browser tests also run in WebKit, the engine of Safari, in the size of an iPhone, in CI too.
- API: `POST /workouts` accepts an optional `id`, and `PUT /workouts/{id}` an optional `new_ids: true`, so that a client may choose the identities and repeat a request. Without them nothing changes. No migration.
- A page that cannot be loaded without a connection says so, instead of an empty window.

## 0.5.0a2 · Rules `ast-plan-v2` for the next workout · 2026-12-24

- The place for legs or glutes needs an exercise for the quadriceps, hamstrings or glutes. Calf raises compete only for a free place, so a workout of 4 or fewer exercises has one only when another place cannot be filled (DECISIONS 072).
- Rejecting an exercise without an alternative in your history brings basic exercises into the choice, then the rest of the catalog, with the equipment of the gym respected.
- Only a workout dated on or after the day a proposal was saved is compared with it. A forgotten workout of an earlier day no longer counts, whenever it is entered.
- A saved proposal of `ast-plan-v1` stays readable and is made again under the new rules. No migration.

## 0.5.0a1 · Next workout (V0.5a) · 2026-12-24

- Added **Next workout**: what to train next, as a short list of exercises with the V0.3 target, the reason and up to two substitutes for each. The gym, date, number of exercises and sets are optional. A proposal can be saved, accepted, changed by swapping an exercise, rejected with a reason, and printed. The workout that follows is compared with it.
- **Next workout** is one navigation entry with two tabs: **Proposed workout** (what to train) and **All targets** (the former page Next session). Old addresses still work.
- Migration `0006_v05a`: saved proposals with their items and the equipment types of a gym. API under `/api/v1/planning`, limited to the owner (DECISIONS 070).
- Added the pure package `ast_app.planning` with the rules `ast-plan-v1` ([plan](docs/plans/V0.5.md), DECISIONS 068).
- Workout skeleton, turns of biceps, triceps and shoulders, and a variety limit of 2 in 3 workouts (DECISIONS 069).
- Progression rules `ast-progression-v2`: Captain's Chair Leg Raise and Hanging Knee Raise default to 12–20 repetitions. Targets saved under `ast-progression-v1` stay readable.
- Starter catalog: Dumbbell Standing Calf Raise (57 exercises). Run `python -m ast_app.seed` to add it to an existing database. It is one of the basic exercises that can be proposed without history.
- Added `research/planning_replay.py` and its report on the demo history: limits, gap to the exact optimum, sensitivity and simulated consecutive workouts.
- With a gym, the proposal prefers your own exercises as it does without one, and neither an exercise nor a substitute needs equipment that the gym does not have (DECISIONS 071).
- Fixes of the independent review: true texts about turns, rejections and exercises logged at another gym; a whole workout also with more than 8 usual sets; substitutes, notes and saved proposals follow merges, swaps and edits of uncounted sets; a refused decision shows the current proposal.
- The speed tests of the forecasts measure processor time against a fixed calculation, so a busy computer does not fail them.
- HANDOFF.md now holds only the current state; finished stages are in docs/handoff-archive.md (DECISIONS 067).

## 0.4.0a1 · Goal forecasting (V0.4) · 2026-12-23

- Added **goals** (Goals in the navigation, DECISIONS 059–065, rules `ast-forecast-v1` in METHODOLOGY "V0.4 goal forecasting").
  - A goal is a load for repetitions or repetitions at a load in one comparison group. Only a logged working, AMRAP or back-off set of the group reaches it, never an estimate.
  - Each goal shows the best measured result beside the current level (the median of the last 3 sessions in the current repetition range), the remaining difference, the required and observed pace, the fastest 12-week pace in the history and a schedule.
  - Measurable, partly measurable or not measurable, with reasons, checked live while the form is filled in.
  - A target far outside the current repetition range (for example 115 kg × 1 against sets of 3–7) carries `target_outside_rep_range`: the remaining difference depends on the e1RM conversion, and the page gives its range under three published repetition curves, next to the best measured result.
  - Reached, expired and abandoned goals; edit, abandon, make active again and delete.
- Added **goal forecasts** on the goal page: a chart and a data table with the no-change line, the recent pace (a least-squares trend over 84 days) and the required pace.
  - The trend is shown only at distances where an evidence gate passes. The gate is judged per horizon on the owner's own walk-forward history: at least 20 past forecasts from 3 groups and 10 target dates, and an error at least 10% below assuming no change.
  - The past forecast error (median and 80th percentile) is shown with its counts. No probability of reaching a goal is shown anywhere, and a Vitest scan of the copy enforces it.
  - Saved forecasts store what the page showed for a reference date.
  - Plan effectiveness sets saved Next session targets beside the level change once 5 are evaluated, as an association.
- Added **stagnation**: stalled, declining, not stalled or not assessed with a reason, per group. A noise band above 10% gives "not assessed" (`inconsistent_history`), never "stalled". Next session shows one line for a stalled or declining group. `GET /api/v1/analytics/stagnation` lists every active group.
- Added the pure package `ast_app.forecasting` and the owner-scoped router `goals.py` (10 endpoints, see ARCHITECTURE).
- Added migration `0005_v04`: `goals` and `goal_forecast_snapshots`, and `model_versions.kind` accepts `forecast`. No existing row changes. The downgrade logs and drops goals, saved forecasts and forecast rules versions. A catalog merge moves goals to the surviving exercise.
- Demo: five synthetic goals. The forecast replay now uses the accepted configuration and counts the product's stagnation states every 7 days.
- User guide section 14, "Set goals and follow their forecasts"; README, ARCHITECTURE, DATA_DICTIONARY and ROADMAP updated; screenshots of Goals and a goal on desktop and mobile; the other screenshots retaken for the new navigation item.
- Tests:
  - the pure package (80): equality with the research replay, no look-ahead, stagnation scenarios including a very noisy group, `target_outside_rep_range` and the conversion spread;
  - the API (26, including 10,000 sets in under a second);
  - migration 0005; owner scoping with two owners (46 scoped endpoints);
  - the demo goals; Vitest for the formatting and copy;
  - Playwright for creating, forecasting, saving and deleting a goal and for the stagnation line, on desktop and mobile.
- Fixed after the independent review (DECISIONS 066, accepted by the user on 2026-12-23):
  - a forecast is judged at the horizon whose 7-day target window reaches it;
  - the gate also needs the trend to beat the median of the last 3 sessions, and the no-change error and band come from that model;
  - gates per confidence class, without groups noisier than 10% and without targets outside the origin's repetition range;
  - one test day or AMRAP is no longer a change of repetition range;
  - the fastest pace gives its windows and is compared only with 4 windows over 28 days;
  - stagnation decides with a band of at least 2%, says which condition keeps a group not stalled, and has `no_level_before`;
  - the fallback series takes each date's best estimate up to 15 repetitions;
  - `single_session`, `assistance_above_body_mass`, dates counted from the last session, no repetition-range note for a reached goal, the default rhythm and the level's basis named, two decimals for weekly percent paces, clearer stagnation copy.
- Fixed while testing: the goal form and goal page no longer widen narrow screens. The muscle map E2E test moves the pointer off the figure before focusing a region.

### Research · V0.4 goal forecasting, checkpoint 1 · 2026-12-23

- The V0.4 plan is [docs/plans/V0.4.md](docs/plans/V0.4.md), with the user's decisions D1–D17 (D4, D5 and D7 changed) and a proposal for the forecast rules `ast-forecast-v1` that awaits acceptance. No product code.
- Added `research/forecast_replay.py`, a walk-forward replay of goal-forecast models on the raw e1RM per training date, with normal-confidence and low-confidence series, relative errors, an evidence gate that counts forecasts, groups and target dates, and an analysis of repetition-range changes. Its demo report is [research/forecast-replay.md](research/forecast-replay.md). With `--database` it replays a database read-only into `.ast-local`.
- Tests: no forecast changes when anything after its origin changes (generated histories), the models on hand-computed series, the current repetition range, the gate's counts, a deterministic report and a read-only database replay.

### Maintenance · E2E and screenshot server folders · 2026-12-22

- Fixed the known P3: E2E and screenshot runs no longer leave `ast-e2e-*` and `ast-demo-*` folders in the temporary folder, and a killed Playwright process no longer leaves servers running.
  - The Python test servers remove their folder on a stop signal and when their parent process is gone (end of standard input).
  - Each folder carries a marker with its server's process ID. Playwright's main process removes the marked folders of stopped servers when it exits and at the start of the next run; folders of a suite still running are kept.
  - The API and Vite wrappers stop with Playwright.
- Tests: both servers stopped by end of input and by a stop signal (pytest), and the folder sweep (Vitest).

### Documentation · user guide · 2026-12-22

- Added [docs/USER_GUIDE.md](docs/USER_GUIDE.md), a task-oriented guide: installation and the start script, the first run, equipment, the workout editor and quick entry, the notebook import, history, the exercise library and administration (aliases, muscles, merges), body measurements, records and the strength chart (measured and estimated results), muscle volume, the muscle map, period comparison, Next session (ranges, printing, saved targets and outcomes), CSV transfer, backups and restoring, and the demo data. Linked from the README.
- Four desktop screenshots for the guide (exercise library, administration, equipment, body measurements), taken by the screenshot script from the synthetic demo database. The other images were retaken, because several still showed the navigation before V0.3.

## 0.3.1a1 · Quick entry, notebook import and convenience (V0.3.1) · 2026-12-22

- Added the **notebook notation**, one pure parser shared by both features (DECISIONS 054–055). [docs/NOTEBOOK_NOTATION.md](docs/NOTEBOOK_NOTATION.md) is the user guide, and every example in it is a test.
  - `WxR` sets, weights before the first `x` with the same reps, and bare numbers after a set as reps at the previous weight.
  - `(n)` identical sets, `(!)` RIR 1, `(X)` a failed last repetition (RIR 0 and failure, not counted), `rN` RIR N.
  - Half repetitions are rounded down with a note. Other text in parentheses is a set note, and `+N` is assistance.
  - Ambiguous text is reported by code and never guessed.
- Added **Quick entry** to each exercise of the workout editor: type the notation, see the sets and their problems, then add them with "Add N sets" or Ctrl+Enter. They are saved with the workout as before. Backed by `POST /api/v1/notation/sets`, which stores nothing.
- Added the **notebook import** (Training history → Import notebook), backed by `POST /api/v1/notebook/preview` and `/import` (DECISIONS 056–057).
  - It reads pasted text with many workouts: `DD.MM` date lines with a Year field and an optional gym, supersets, drop sets, and lines without sets skipped with a warning.
  - The preview matches every name to the catalog (personal alias, exact, candidates to confirm, unrecognized). A confirmed name can be remembered, and a new one can become a provisional exercise.
  - Equipment and the loading convention are chosen per exercise and gym; no mechanical ratio is applied.
  - Dates and titles can be edited. A workout with the same date and sets as one already in the history, or earlier in the text, is left out unless included.
  - The import writes in one transaction or not at all.
- Added migration `0004_v031`: the owner-scoped table `user_exercise_aliases`. No existing row changes, and the downgrade drops the table and logs its rows. A catalog merge moves personal aliases to the target.
- Added `scripts/start.ps1`.
  - It starts the API and the frontend in one window, waits until both answer (also through the proxy) and opens the tracker. Ctrl+C or closing the window stops both.
  - It checks first that the setup exists, that the ports are free and that the database is at the newest migration. It never migrates.
- Owner scoping now covers 36 endpoints. The notebook import uses only the owner's personal aliases, equipment and workouts.
- Tests: parser, guide, notation and notebook APIs, migration 0004, owner scoping in both directions, rollback on a failed write, Vitest for the notation and import formatting, and Playwright on desktop and mobile for quick entry and the notebook import.

### Review fixes · 2026-12-22 (DECISIONS 058)

- Notation:
  - A comma separates sets, so `70,80,80 x12` and `41, 54, 54x12` are read. Only a comma between digits and a single digit before `x`, as in `72,5x8`, is reported as ambiguous.
  - `do odciny` in a name means RIR 0 and failure for every set of that exercise; `(!)` or another RIR on it is a conflict.
  - More than 30 repetitions is a warning, and a number above 1000 is refused. A refused set no longer makes the numbers after it errors too.
  - A line such as `12.10 x10` or `20.5x8` is a set, not a date. A name containing sets, a name over 200 characters and text after a stray `{` are reported. Cardio such as `Basen 600m x25 min` is skipped with a warning.
- Notebook import:
  - The page keeps the text you type and the focus while the preview updates, and a choice shows at once. An invalid year is reported before any request.
  - Equipment is suggested only when the date line names the gym where it was used.
  - Fuzzy candidates scoring below 80 are not offered. Personal names fold `ł` to `l`.
  - Convention errors wait until the name is resolved. A different workout on a date already in the history is marked.
  - A workout without a gym gets a dated title, and imported workouts carry the note "Imported from a notebook." A refusal names the workout and the line.
- `scripts/start.ps1` reports a missing database file instead of creating it and restores the environment variables it sets.
- Added `scripts/backfill_personal_aliases.py`, a one-time script that remembers the names of your logged workouts as personal aliases when each name maps to one exercise. It lists conflicts for you to decide and writes only with `--apply`.

## 0.3.0a1 · Adaptive progression (V0.3, Mode A) · 2026-12-21

- Added **Next session**: a target for every comparison group trained recently, with sets, a repetition range, load, aim, target RIR 2 and warm-ups for heavy barbell lifts, grouped by the workout each was last trained in. Rules `ast-progression-v1` (METHODOLOGY "V0.3 adaptive progression", DECISIONS 047–052):
  - double progression with a minimum load step (2.5 kg barbell, 1 kg dumbbells up to 10 kg and 2 kg above, 2 kg otherwise) over the loads the equipment offers;
  - holds after exercise discomfort of 2 or more, after one weaker session, once at RIR 1 or less, and after a gap; a cut of about 5% after two weaker sessions at the same load;
  - gaps, breaks and the active window relative to the group's own rhythm T: a gap after max(14, 1.5 × T) days, a break after max(28, 2 × T) restarting at 90% of the lower of the working load and the e1RM load, at least one minimum step below the working load, listed up to max(42, 3 × T);
  - recalibration from the e1RM after a range change or far outside the range;
  - explanations as reason codes that the interface renders.
- **Print** gives a table per workout with a blank Done column. **Save targets** stores the targets; **Saved targets** compares each with the next session (followed, modified or not followed; met, partly met or missed) and takes a manual decision.
- Personal repetition ranges per exercise. The default is 8–10, 5–8 for the barbell bench press, back squat and deadlift.
- From the review: the repetition aim stays within the range; added load and assistance can step to 0; a 0 kg target counts one available step as modified; saving targets for a date with later sessions is refused; the line under each target names the reason behind its action.
- Migration `0003_v03`: `model_versions` (shared reference data), `progression_rep_ranges`, `recommendations` and `recommendation_outcomes`. No existing row changes; the downgrade drops the new tables.
- API under `/api/v1/progression`: next-session targets (computed, never stored), saving, saved targets, manual decisions and repetition ranges, all limited to the owner. A catalog merge moves saved targets and ranges.
- `research/progression_replay.py` replays the rules walk-forward on the demo history (`research/progression-replay.md`) or, read-only, on your own database with the report kept outside the repository.
- Versions: Python package 0.3.0a1, frontend 0.3.0-alpha.1. No new dependency.

### Starter catalog additions · 2026-12-21

- The starter catalog grows from 30 to 56 exercises, all authored for AST: dumbbell, Smith machine and machine presses, a machine chest fly and reverse pec deck, three lat pulldown variants, machine and seal rows, the dumbbell shrug, the Arnold and behind-the-neck presses, EZ-bar, preacher and cable curls, six triceps exercises and the captain's chair leg raise. Each comes with its muscles, equipment, loading convention and aliases.
- `python -m ast_app.seed` adds the new exercises to an existing database and keeps the others as they are. IDs are derived from the slugs, as before.
- The demo now takes the dumbbell shrug from the starter catalog instead of adding its own.
- After review by the user: Captain's Chair Leg Raise has the category Bodyweight, like Hanging Knee Raise, and the close-grip, single-arm and cross cable lat pulldowns list the forearms as a secondary muscle, like Lat Pulldown.
- ROADMAP plans a user guide in English after V0.3.

## 0.2.0a3 · Muscle map (V0.2c) · 2026-12-20

- Added **Analytics → Muscle map**: an original SVG figure, front and back, with 15 body regions colored by weighted sets per week, for the last 7 days (default), the current week or the last 28 days.
  - A set counts once per region, with the largest weight among its muscles there (DECISIONS 042).
  - Levels none, low, moderate and high at 0, under 10, 10–20 and over 20, configurable with `AST_MUSCLE_MAP_MODERATE_FROM` and `AST_MUSCLE_MAP_HIGH_ABOVE`. They are a volume heuristic, not a measure of overtraining, fatigue or recovery (DECISIONS 043).
  - Each region shows its exercises, its muscles and a split of its sets by RIR (4 or less, over 4, not recorded), which does not change the color.
  - Regions work with the keyboard, and a table lists the same numbers.
- Added read-only `GET /api/v1/analytics/muscle-map` and the rules `ast-muscle-map-v1`. The counting rules `ast-training-v2` are unchanged.
- Versions: Python package 0.2.0a3, frontend 0.2.0-alpha.3. No new dependency and no database migration.

### Review fixes and backup · 2026-12-21

- Over the last 28 days, every sum on the map page (counted sets, sessions, exercise and muscle counts) says "in 28 days", next to the values per week.
- A level is decided on the value as shown, rounded to 0.01, so a value shown as 10 is never low. Map limits have at most two decimal places (DECISIONS 043).
- The map tooltip stays while the pointer moves onto it (WCAG 1.4.13). The chart tooltips stay as they are (DECISIONS 046).
- With equal limits, the legend says "Moderate: 10" instead of "10 to 10".
- The demo's last block rotates accessories: knee raises and dumbbell shrugs replace calf raises, hip thrusts replace leg curls, and its last week adds upper-back work. The map's screenshot shows every level. The demo adds the dumbbell shrug to its own catalog; the starter catalog is unchanged.
- Added `scripts/backup_db.py`: a checked copy of the working database with the date and time in its name, never overwriting a file, with `--keep` for the newest copies. README describes a weekly task in Windows Task Scheduler.

### Owner scoping and demo material

- Added `scripts/seed_demo.py`, which creates a separate, reproducible demo database with a labeled synthetic training history (research/demo-data.md). It refuses to replace a database that holds anything else.
- Added README screenshots on desktop and mobile from that data, and `npm run screenshots` to take them again (not part of CI).
- The owner of personal data is now a request dependency (`identity.current_user_id`), passed explicitly to every query, helper and analytics loader (DECISIONS 041). It still returns the one local owner; there is no login and no change in behavior for a single user.
- Analytics equipment names and the workout CSV export now filter equipment by owner.
- Tests with a second synthetic owner cover every personal-data endpoint, analytics, the dashboard and CSV export and import. Two known gaps, cross-owner references in the database and 409 for imported foreign identities, are covered by tests of the current behavior.
- E2E tests use unique names, dates and years per repeat, so `--repeat-each` works. `AST_E2E_CLIENT_PORT` and `AST_E2E_API_PORT` let several E2E runs work at the same time.

## 0.2.0a2 · Training analytics views (V0.2b) · 2026-12-15

- Added training-analytics rules `ast-training-v1` in the pure package (DECISIONS 032–037, METHODOLOGY "V0.2b training analytics"):
  - session bests per workout and comparison group: best load (measured), best raw and RIR-adjusted e1RM (estimated, normal confidence only)
  - weekly direct and weighted sets per muscle from the current assignments, unassigned exercises reported, volume load per comparison group only and never summed
  - a descriptive comparison of two periods, per week, with session counts and "insufficient data" below 2 sessions per period (amended by the review fixes below)
  - dashboard indicators from the same rules
  - failed sets with at least one completed repetition count toward volume, never toward bests or e1RM (user decision, DECISIONS 034)
- Added read-only `GET /api/v1/exercises/{id}/session-bests`, `/analytics/muscle-volume`, `/analytics/period-comparison` and `/analytics/overview`, computed on each request. The loaders moved to `observation_store.py`.
- Added a strength chart per exercise (Recharts 3, loaded on demand, DECISIONS 038). Measured and estimated values differ in line style, marker fill and marker shape as well as color, and the chart has a text summary and a data table.
- Added **Analytics** with **Muscle volume** (muscles × weeks table, weekly chart, volume load per comparison group) and **Period comparison** (tables with n and insufficient data), and a training-analytics section on the dashboard.
- Fixed scrolling tables so screen-reader text in a cell cannot widen the page on narrow screens.
- README setup uses a normally installed Node.js on PATH.
- Versions: Python package 0.2.0a2, frontend 0.2.0-alpha.2. No database migration.
- Fixes from the independent review (2026-12-15), rules now `ast-training-v2` (DECISIONS 040):
  - In period comparison and on the dashboard, differences of sessions, sets and volume load are always given, also from or to 0 sessions (user decision). The 2-session threshold now applies only to best load and e1RM. The API field `min_sessions_per_period` is renamed `min_sessions_for_bests`.
  - A volume-load difference that cannot be computed, because a set has no positive comparable load, is `no_data` ("No data") rather than `insufficient_data`.
  - Reference dates too close to year 1 or 9999 for the selected window or weeks return 422 instead of 500 on records, strength, session bests, muscle volume and the overview. Preset periods and the strength chart's date axis now also handle years 1–99.
  - The library button **Progress** is now **Strength chart**, as on the Records page.
  - Dashboard: one loading status at a time, a note that **Sets logged** includes warm-ups and failed attempts, and clearer copy when no session is listed.
  - Tests for keyboard access to the strength chart and for session bests of a merged exercise. SOURCES lists `@standard-schema/spec` (MIT).

## 0.2.0a1 · Personal records and strength estimation (V0.2a) · 2026-12-13

- Added the pure analytics package `ast_app.analytics`, with no FastAPI, Pydantic or ORM imports. It contains:
  - the comparability key: exercise, equipment, loading convention and execution
  - effective load for bodyweight, added and assistance sets, from the matching body measurement; "no data" without one
  - Epley and Brzycki e1RM, raw and RIR-adjusted, with their mean and the model divergence
  - effective-rep confidence limits (normal up to 10, low up to 15, none above)
  - a versioned `ModelConfig` (`ast-strength-v1`)
- Added personal records with 30/90/365-day and all-time windows at a reference date, ties, the previous result and the improvement:
  - weight, single and Rep-Max
  - Rep PR at a recorded weight
  - raw and RIR-adjusted e1RM (estimated)
  - set and workout-exercise volume
  - relative strength (with body mass only)
- Added read-only `GET /api/v1/exercises/{id}/records` and `/strength`. Each record is marked `measured` or `estimated`. Results are computed on each request and never stored.
- Added a Records page per exercise, opened from the library, with Measured and Estimated badges, excluded-set reasons and a per-set estimate table.
- Versions: Python package 0.2.0a1, frontend 0.2.0-alpha.1. No database migration.
- Fixes from the independent review (2026-12-13), still model `ast-strength-v1`:
  - Records that improved only because body mass changed, with the same recorded weight and repetitions, are marked `improvement_from_body_mass_only` in the API and **Body mass only** in the Records page. The previous result now carries its body mass (DECISIONS 030).
  - The Epley n = 1 convention is kept and documented, including its jump for singles at RIR 0.5 (DECISIONS 029).
  - A recorded load of 0 kg no longer creates 0 kg load, volume or relative-strength records. It is noted as `non_positive_load`, like an assisted load at or above body mass.
  - Exclusion counts now equal the per-set notes. A missing body mass with a recorded load is noted on each set.
  - New per-set note `adjusted_above_estimation_range` when only reps + RIR exceed 15. The per-set table explains every missing estimate.
  - The API reports the improvement as the difference of the rounded values.
  - Repetition records in added-load and assisted groups name the recorded weight ("with 20 kg added", "with 30 kg assistance").
  - Added AST body CSV v1: `GET` and `POST /api/v1/transfer/body-measurements.csv` and import and export controls in Body measurements (DECISIONS 031).
  - Removed the unused `RECORD_WINDOWS_DAYS` constant; the API's `Window` type is the only list of windows.
  - New tests: merges, 90- and 365-day windows, edits of date, status and convention, storage classes after the migration downgrade, body CSV round trip and validation, and Vitest cases for the Records formatting.

## 0.1.1 · Data model corrections · 2026-12-13

- Added migration `0002_v011` with a working downgrade. It was tested by upgrade, downgrade and upgrade on a database holding V0.1 data. SQLite migrations now run with foreign-key enforcement off and finish with `PRAGMA foreign_key_check`, because batch table rebuilds cascade-deleted child rows when enforcement was on.
- Added a 21-entry muscle vocabulary (`GET /api/v1/muscles`) and exercise–muscle assignments with a primary or secondary role and a heuristic weight (default 1.0 and 0.5). V0.1 muscle labels were migrated. Labels that could not be mapped unambiguously are kept on the exercise, reported in the migration log and listed by `python -m ast_app.muscles`. Added `PUT /exercises/{id}/muscles` and a muscle picker and review controls in Administration. The library shows muscles with their weights.
- Added an optional per-exercise discomfort rating (0–5, null when not recorded) to the workout editor and history. A copy resets it.
- RIR accepts 0–10 in steps of 0.5 in the API, the database and the editor. A missing RIR stays distinct from 0.
- Added body measurements (date, body mass in kg, seven optional circumferences in cm) with CRUD routes under `/api/v1/body-measurements`, a Body measurements page and a documented matching policy (`AST_BODY_MASS_MAX_AGE_DAYS`, default 30).
- CSV export now writes AST CSV v2 (exercise discomfort, half-step RIR). Import accepts v1 and v2.
- Removed an uncommitted V0.2 analytics draft from an earlier session after archiving it locally (see DECISIONS 014).
- Fixes from the independent review:
  - RIR validation is exact: 2.0000000001 now returns 422 instead of 409.
  - CSV numeric cells must use ASCII notation.
  - Migrations refuse a database with foreign-key violations they did not cause.
  - The downgrade keeps the V0.1 column order of `exercises`.
  - A repeated unmapped label can be dismissed one copy at a time.
  - History discomfort notes use the recorded exercise name.

## 0.1.0 · Workout Tracker · 2026-12-04

- Added the React and FastAPI local tracker, SQLite schema, Alembic migration and authored starter catalog.
- Added canonical and fuzzy search, provisional exercises, review, alias maintenance and explicit merges.
- Added equipment registration, draft and completed workout logging, calendar history, edits and copies.
- Added recorded-activity dashboard and transactional AST CSV v1 import and export.
- Added Python, frontend and browser checks, CI workflow and project continuity documentation.
