# User guide

This guide walks through the tasks of Adaptive Strength Tracker (AST) 0.6.0a10, from installing it to backing up your data. AST runs on your own computer: the tracker opens in your browser, but your training data stays in one local database file.

*Every screenshot shows synthetic demo data.* No value comes from a real person ([how the demo history is made](../research/demo-data.md)).

## Contents

- [The usual way: before and after a workout](#the-usual-way-before-and-after-a-workout)

1. [Install and start](#1-install-and-start)
2. [First run](#2-first-run)
3. [Register your equipment](#3-register-your-equipment)
4. [Log a workout](#4-log-a-workout)
5. [Import pages of a paper notebook](#5-import-pages-of-a-paper-notebook)
6. [Review and edit your history](#6-review-and-edit-your-history)
7. [The exercise library, aliases and administration](#7-the-exercise-library-aliases-and-administration)
8. [Body measurements](#8-body-measurements)
9. [Records and the strength chart](#9-records-and-the-strength-chart)
10. [Muscle volume](#10-muscle-volume)
11. [The muscle map](#11-the-muscle-map)
12. [Compare two periods](#12-compare-two-periods)
13. [Choose the next workout](#13-choose-the-next-workout)
14. [See the targets of all exercises](#14-see-the-targets-of-all-exercises)
15. [Set goals and follow their forecasts](#15-set-goals-and-follow-their-forecasts)
16. [Move or export your data](#16-move-or-export-your-data)
17. [Back up and restore the database](#17-back-up-and-restore-the-database)
18. [Try AST with demo data](#18-try-ast-with-demo-data)
19. [Settings](#19-settings)
20. [Train by your own plan](#20-train-by-your-own-plan)
21. [Record your cardio](#21-record-your-cardio)

## The usual way: before and after a workout

AST is made for the PC at home. You look up what to do before a workout and enter the results after it. In the gym a printed sheet or a paper notebook is enough.

**Before the workout**

1. The **Dashboard** shows the next workout. Select **Open and print** there, or **Next workout** in the navigation. The tab **Proposed workout** shows what to train, with a target, a reason and substitutes for each exercise. Choose the gym if you use more than one ([section 13](#13-choose-the-next-workout)).
2. Swap or reject what does not suit you. A swap also accepts the workout.
3. Select **Accept and print**, or **Print** when the workout is already accepted. The sheet has an empty **Done** column. **Show on one page** shows the same table on the screen, to photograph it or copy it into your notebook. Only a proposal accepted before you train can be compared with the workout.

If you already know what you will train, the tab **All targets** is enough ([section 14](#14-see-the-targets-of-all-exercises)). If you follow a plan of your own, such as A, B, C, write it once in **My plan**; **Next workout** then shows its next module ([section 20](#20-train-by-your-own-plan)).

**After the workout**, enter it in one of two ways:

- **Notebook import:** select **Import notebook** on the dashboard or in **History**, type or paste your notes, check the preview and import ([section 5](#5-import-pages-of-a-paper-notebook)). This is the quicker way for whole workouts, also several at once.
- **Quick entry:** select **Enter workout**, add an exercise, type its sets as `80x8, 80x8, 80x7` and continue with the next one ([section 4](#quick-entry)).

AST then opens **After this workout**: what you trained, substituted or left out of the proposal, your new records and the next workout ([section 6](#6-review-and-edit-your-history)).

A [backup](#17-back-up-and-restore-the-database) can run by itself every day.

## 1. Install and start

You need Windows with **Git**, **Python 3.13** and **Node.js 24 LTS with npm** (Node.js 22.13 or newer also works). After installing them, open a new PowerShell and get AST with `git clone https://github.com/jamurica/adaptive-strength-tracker.git`. Go into its folder with `cd adaptive-strength-tracker` and check that `node --version` and `npm.cmd --version` answer.

Set up AST once:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
npm.cmd --prefix frontend ci
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m ast_app.seed
```

- The fourth line creates your database, `.ast-local\ast.sqlite3`, and the fifth fills the exercise catalog. Git ignores `.ast-local`, so your data never ends up in the repository.
- If `py -3.13` opens the Microsoft Store, create the environment with the installed Python instead, for example `& "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" -m venv .venv`.

Then start the tracker with one command:

```powershell
.\scripts\start.ps1
```

The script starts the API and the frontend in one window, waits until both answer and opens the tracker at `http://127.0.0.1:5173`. Press **Ctrl+C** or close the window to stop both.

To start it with a double click instead, create a shortcut on your desktop once:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\create_shortcut.ps1
```

- **Adaptive Strength Tracker** with the icon of AST appears on the desktop. It opens the window of `start.ps1`; keep that window open while you use AST, and close it to stop. If AST cannot start, the window stays open and says why.
- A second double click while AST runs only opens it in the browser.
- After you move the folder of AST, run the command again. It updates its own shortcut and never replaces another file of that name. `-Folder` puts the shortcut somewhere else. To remove it, delete it like any file.

More about `start.ps1`:

- If PowerShell refuses to run scripts, use `powershell -ExecutionPolicy Bypass -File scripts\start.ps1`. It changes no system setting.
- `-ApiPort` and `-ClientPort` choose other ports (defaults 8000 and 5173), and `-NoBrowser` leaves the browser closed. `-Check` starts both servers, checks that the tracker answers, stops them and exits.
- Before it starts, the script checks that the database exists and is at the newest migration. It never creates or migrates a database. If it reports a database that is not migrated, back it up ([section 17](#17-back-up-and-restore-the-database)) and run `.\.venv\Scripts\python.exe -m alembic upgrade head`.

[Set up AST](SETUP.md#run-on-windows) also shows how to run the two servers in separate terminals, and [Upgrade an older version](UPGRADE.md) how to upgrade a database from an earlier version.

## 2. First run

The tracker opens on the **Dashboard**. With a new database your history is empty, and the dashboard says so. The navigation on the left leads to every page: **Dashboard**, **Log set by set**, **History**, **Next workout**, **Goals**, **Exercise library**, **Analytics**, **Equipment**, **Body measurements**, **Administration** and **Settings**. In a narrow window and on a phone the pages stand behind one button at the top, which has the name of the page that is open.

The catalog already holds 121 exercises with their muscles, equipment type, loading convention and names in English and Polish. After an update, [add the new exercises](#add-the-exercises-of-a-new-version) to a database you already have.

A good order for a first session:

1. Register the equipment you train with ([section 3](#3-register-your-equipment)).
2. Record your body mass, if you do bodyweight exercises such as pull-ups ([section 8](#8-body-measurements)).
3. Log a workout ([section 4](#4-log-a-workout)), or import past workouts from a notebook ([section 5](#5-import-pages-of-a-paper-notebook)).

[![Dashboard, synthetic demo data](images/dashboard-desktop.png)](images/dashboard-desktop.png)

The first panel leads to the two daily tasks. **Next workout** lists the exercises AST proposes, and **After the workout** has the ways to enter what you did.

With some history, the dashboard counts your completed workouts, logged sets and saved drafts, shows training activity by week, and compares the last 28 days with the 28 before. **Most weighted sets** lists the muscles you trained most, and **Latest sessions** shows the best load (measured) and the estimated 1RM (estimated) of recent exercises.

## 3. Register your equipment

Equipment records describe the bar, machine or dumbbells you use, so that results from different devices are never mixed. A 60 kg leg press on one machine is not the same as 60 kg on another.

1. Open **Equipment** and select **Add equipment**.
2. Enter a **Name** and, if you train in several places, the **Gym**.
3. Choose the **Equipment type**, the **Loading convention** and the **Execution**:
   - **Total load**: the weight you enter is everything you lift, such as a barbell with its plates.
   - **Per hand** or **Per side**: the weight of one dumbbell, or of one side of a machine.
   - **Bodyweight only**, **Added load** (a weight belt) or **Assistance** (an assisted pull-up machine).
4. Optionally enter the **Load increment (kg)**, the smallest step you can add, and the **Available loads (kg)** as comma-separated weights, for example `10, 12.5, 15` for a dumbbell rack. The targets use them to choose loads you can actually set ([section 14](#14-see-the-targets-of-all-exercises)).
5. Select **Save equipment**.

[![Equipment page, synthetic demo data](images/equipment-desktop.png)](images/equipment-desktop.png)

With the gym filled in, AST can suggest the right equipment when you enter a workout ([section 4](#the-gym-of-a-workout)). Select the pencil on a card to edit it. You can also add equipment from the workout editor with **Add equipment** next to an exercise.

The weight you log is always kept exactly as you entered it, with its convention. **Mechanical ratio** only records a known ratio of a machine; AST does not convert loads with it.

## 4. Log a workout

There are two ways, and they have the same names on every page: **Enter workout** is the form for a workout that is over, and **Log set by set** is for the time between two sets.

The workout form below takes a whole workout after training. To paste a whole page of notes instead, see [section 5](#5-import-pages-of-a-paper-notebook). The [workout screen](#log-set-by-set-the-workout-screen) is an option for logging one set after another while you train.

1. Select **Enter workout** on the dashboard or in **History**. On a phone-sized screen **Log set by set** comes first.
2. Enter a **Workout name** and the **Training date**, and choose the **Gym** ([below](#the-gym-of-a-workout)). **Readiness and notes** holds optional sleep, energy, mood, soreness and discomfort values and notes for the whole workout.
3. Under **Exercises**, type into **Search exercises**, for example `bench`. Small typing errors still find the exercise. Select it in the results, or press **Enter** to take the first one. The search for the next exercise is below the ones you added.
   - If the exercise is not in the catalog, select **Add unrecognized exercise "…"**. It is logged under the name you typed and waits for review in **Administration** ([section 7](#7-the-exercise-library-aliases-and-administration)).
4. In the exercise, check the **Equipment** or choose it. Its loading convention and execution are copied to the exercise; you can change them under **Loading and exercise details**.
5. Enter the sets. Either:
   - type them in **Quick entry**, as described below, or
   - select **Add set** and fill in the row: **Weight (kg)**, **Reps** and **RIR** (repetitions in reserve, in steps of 0.5; leave it blank when you did not estimate it).
6. Each set is one row. It also has a **Type** (Working, Warm-up, Back-off, Drop, AMRAP or Failed attempt), a **Status** (Completed, Planned or Failed), a mark for muscular **Failure** and a **Note**. The usual values are grey, so a different one stands out. In a narrow window these four fields are behind the button with three dots (**Set details**), but a set in which one of them is filled always shows them.
7. **Exercise discomfort (0–5)** is optional. Leave it blank when you did not record it, and enter 0 for none. A value of 2 or more holds that exercise's next target ([section 14](#14-see-the-targets-of-all-exercises)).
8. Select **Save draft** to finish later, or **Finish workout** to record it as complete. Only completed workouts count in records and analytics. After **Finish workout** you see [what the workout changed](#after-this-workout).

If you leave the form with unsaved entries, AST asks first. Saving works only with the buttons, so **Enter** in a field never saves a half-finished workout. If AST does not answer, your entries stay in the form: save again, and the workout is still recorded once. You can write a decimal in a field as `72.5` or `72,5`; the short notation takes only `72.5`.

[![Workout editor with quick entry, synthetic demo data](images/workout-editor-desktop.png)](images/workout-editor-desktop.png)

### The gym of a workout

Choose the **Gym** once, and AST fills in the equipment of each exercise from your finished workouts there:

| At this gym you did the exercise | What you see |
| --- | --- |
| Always on the same equipment | It is filled in and marked **Suggested** |
| On the same equipment, but later without any | "You used … here" with a button to use it. Nothing is filled in, and nothing waits for you |
| On several | "Which equipment did you use at …?" with a button for each, the last used first, and **No equipment** |
| Never with recorded equipment | A note. The equipment of the gym is first in the list |

- You can always choose something else in **Equipment**. If you change the gym, suggestions follow it, and what you chose yourself stays.
- **Finish workout** waits until the questions about several pieces of equipment are answered. **Save draft** does not wait. Without a gym AST asks nothing.
- A draft you open again shows the gym of its equipment and can suggest from it. Its questions can stay open, unless you choose the gym yourself.
- Results are compared only within one group: the same exercise, equipment and loading. If your choice starts a separate group, AST says so under **Equipment** before you save, with the number of earlier entries that stay behind, for example "Your 19 earlier entries of this exercise without equipment will not count together with it." A suggestion never moves an exercise to another group; only your choice does.
- If you choose the equipment after typing the sets, their loads keep their meaning. AST says so when the equipment is loaded another way, for example per side.
- The gym only helps to find the equipment and is not stored with the workout. A saved workout shows the gym of its equipment, and choosing another one there changes nothing in it.
- **Gym** appears when at least one piece of your equipment has a gym ([section 3](#3-register-your-equipment)).

**Old workouts without equipment** stay as they are, and you can go on without equipment: records, targets and proposals continue in the same group.

### Quick entry

**Quick entry**, below the sets of each exercise, reads the short notation of a paper notebook. For example, `70, 75x9, 80x8(!)` means 70 kg and 75 kg for 9 repetitions, then 80 kg for 8 repetitions at RIR 1.

- As you type, the preview shows each set, and either "3 sets ready to add." or the problems to fix. Nothing is guessed: ambiguous text such as `80x8x3` is reported, with the way to write it, and no set is added.
- **Add 3 sets** (or **Ctrl+Enter**) appends the sets to the exercise. They are saved with the workout, so save it afterwards. You can press **Ctrl+Enter** before the preview appears; the sets are added when it does. While sets are typed but not added, the workout cannot be saved, so none of them gets lost.
- `(3)` repeats a set three times, `(X)` marks a failed last repetition, `r2` is RIR 2, and other text in parentheses is a note on the set.

**Without the mouse:** type part of the exercise's name and press **Enter**, type the sets and press **Ctrl+Enter**, then press **Tab** to search for the next exercise.

In the rows of the sets, **Tab** goes through the fields and **Enter** goes on: to the weight or the repetitions if they are still missing, otherwise to the next set. After the last set it adds another one. In an empty last set, **Enter** removes that set and goes on to the search for the next exercise.

The [notebook notation guide](NOTEBOOK_NOTATION.md) explains every mark with examples, and its [quick reference](NOTEBOOK_NOTATION.md#quick-reference) fits on one page.

### Log set by set: the workout screen

This page is optional; the usual way is to enter the workout afterwards. **Log set by set** in the navigation is made for the time between two sets: one exercise at a time, large buttons and as little typing as possible. The workout form above stays as it is; use whichever you like, also for the same workout.

[![Log set by set, synthetic demo data](images/train-desktop.png)](images/train-desktop.png)

Start in one of three ways:

- **Start the proposed workout** takes the proposal you accepted on **Next workout** ([section 13](#13-choose-the-next-workout)). There, **Log set by set** does the same after you accept it.
- **Repeat the last workout** takes the exercises, sets and loads of your last completed workout as the plan. RIR, discomfort and notes are not copied.
- **Start empty** begins without exercises, and you add them as you go.

A draft in **History** also has **Log set by set**.

<img src="images/workout-screen-mobile.png" alt="Workout screen at phone size, synthetic demo data" width="280">

1. The screen shows the exercise with its **Target** and what you did **Last** time. Load and repetitions are filled in; change them with **−** and **+** or type them. The load moves by the steps of your equipment ([section 3](#3-register-your-equipment)).
2. Choose the RIR if you estimated it. It is never filled in, and without a choice it stays empty. **−½** and **+½** correct it by halves, up to 10 above the button **4**.
3. Select **Save set 1**. Only now does the set exist: a target or a typed number is not a record. The kind of set, for example a warm-up, is chosen above the load.
4. Saved sets are listed below. Select one to correct or remove it.
5. **Next** and **Previous** move between exercises, and **All exercises** jumps to any of them. **Change exercise** offers the substitutes of the proposal, adds another exercise or removes this one. If you already saved sets, a substitute comes after the exercise and the sets stay.
6. **Equipment, note and discomfort** holds the rest of the exercise. **Workout** keeps the screen on, opens the workout form or discards the workout.
7. **Finish** shows the whole workout with its name and date. Exercises without a set, note or discomfort are left out, and the page names them. Select **Finish workout**. Until then it is a draft and does not count in your analytics.

**Where is my workout?** The line at the bottom always says it:

| The line | What it means |
| --- | --- |
| Nothing recorded yet. | An opened workout without a set leaves nothing in your history |
| Saved on the server, 18:22 | Everything is in your database |
| Saved on this device, 18:22. Sending… | It is safe here, and on its way |
| Saved on this device, 18:22. No connection… or The server does not answer… | Carry on. AST sends it when the connection or the server is back |
| Saved on this device only… The server refused it: … | The reason follows, for example equipment that was deleted meanwhile. Correct it here |
| Saved on this device only… The server has another version: choose one. | See below |
| Saved on this device… It belongs to another training log… | You started it with another database, for example the [demo](SETUP.md#try-the-demo-data). It waits here and is sent when AST runs with that database again. **Discard workout** removes it from this device |
| Not saved yet… | The browser refuses to keep data, for example in some private windows. Leave the page open until the line says "server"; the browser asks before it closes |

- **A reload or a closed tab loses nothing,** not even typed values. Open **Log set by set** and select **Continue**. A workout that is not sent yet is also mentioned at the top of the other pages.
- **The day.** A workout belongs to the day of its first set, also when you opened it earlier or finish after midnight. Change the date under **Finish**.
- **A set is never recorded twice,** also after a double tap, with two tabs or when an answer of the server got lost.
- **Two versions.** If you change the workout in the workout form or on another device while this one has unsent sets, AST shows both versions and asks which one to keep. Nothing is overwritten before you choose.

Limits: the screen works only in the browser of the computer that runs AST. Using it on a phone in the gym is [postponed](ROADMAP.md#postponed-by-the-user). Without a connection, a page that is already open keeps working, but a reload cannot load it until the connection is back; the sets stay on the device. Clearing the browser's site data deletes a workout that has not been sent, unless its page is still open.

## 5. Import pages of a paper notebook

If you keep a paper notebook, you can type or paste many workouts at once.

1. Select **Import notebook** on the dashboard or in **History**.
2. Paste the text into **Notebook text**. A date line such as `12.03` or `12.03 Gym name` starts each workout, followed by one exercise per line with its sets in the [notebook notation](NOTEBOOK_NOTATION.md#a-notebook-with-many-workouts). A line such as `Pool 600m 25 min` or `Bieg 5 km 5:20/km` is [cardio](#from-your-notes). Other lines without sets are skipped with a warning. A line such as `sleep 7, energy 3, soreness 2` (or `sen 7, energia 3, zakwasy 2`) below the date records [how you felt](NOTEBOOK_NOTATION.md#sleep-energy-and-soreness); every part is optional.
3. Choose the **Gym** if the date lines do not name it. It counts for every workout without a gym on its date line, works as if its name were written there, and is optional.
4. Check the **Year**. Dates are written without one, so this year is used, and a date earlier in the calendar than the one before it moves to the next year. A date after today is reported. If it would not be after today in the year before, as with notes of December typed in January, a button below the year offers that year. AST never changes it by itself.

The preview below the text shows what will be imported. A line at the bottom of the window sums it up, for example "1 workout found, 1 to import with 2 exercises and 6 sets.", and says what still blocks the import.

[![Notebook import preview, synthetic text](images/notebook-import-desktop.png)](images/notebook-import-desktop.png)

5. **Exercise names**: each name in the text is matched to the catalog and marked **Remembered**, **Recognized**, **Uncertain** or **Unrecognized**. For each name that is not recognized, select one of the likely exercises (up to five), choose it in the list, search the catalog below it, or choose **New provisional exercise**. Tick **Remember** to have the name recognized in your next import. Recognized names are folded into one line; open it to check or change them.
6. **Equipment and loading**: check the equipment, loading convention and execution of each exercise. With a gym, AST suggests or asks [as in the form](#the-gym-of-a-workout) and says when a choice starts a separate group. One answer counts for every workout at that gym in the text. The import waits for the answers. Without a gym nothing is suggested. Loads are kept as written.
7. **Workouts**: check each workout's date, title, gym, sleep, energy and soreness (**Readiness**) and sets. A value that cannot be read is named with its line, and the import waits until you correct the text. A workout's title is what its date line says, else the gym, else "Notebook workout" with the date. If the words on the date line are none of your gyms, for example "Push day", AST says so and you can choose the gym there. Untick **Import this workout** to leave one out.
   - A workout already in your history with the same date and sets is left out unless you include it, so pasting the same page twice adds nothing unnoticed.
   - A different workout on a date that already has one is marked; both are kept if you import it.
8. When the preview says "Ready to import.", select **Import N workouts**. Everything is written at once, or nothing is if an error occurs. Imported workouts carry the note "Imported from a notebook." You then see [what they changed](#after-this-workout). If working sets have no RIR, the message at the edge of the window adds one line, for example "12 working sets without an RIR." It asks for nothing.

To see or correct the names you had remembered before, follow **See and change remembered names** beside the names, or open **Settings** ([section 19](#19-settings)). They open in a new tab, and your text stays.

The notation guide's section [In the import preview](NOTEBOOK_NOTATION.md#in-the-import-preview) explains the messages. If you used AST before version 0.3.1, you can also [remember the names of the workouts you already logged](UPGRADE.md#upgrade-a-v03-database).

## 6. Review and edit your history

**History** lists your workouts, newest first.

- **List**, **Calendar** and **Year** switch the view. In the calendar, select a day to see its workouts and its cardio, and **Clear selected day** to see the whole month again. **Year** shows [a year at a glance](#a-year-at-a-glance). **From date**, **Through date** and **Workout status** filter the list.
- **Log set by set** opens a draft on the [workout screen](#log-set-by-set-the-workout-screen).
- **Edit** opens a workout in the editor; a completed workout is saved with **Save changes**.
- **Copy** creates a new draft with the same exercises, equipment and sets as planned sets, and no discomfort values. Use it to start a session like an earlier one.
- **Delete** asks for confirmation, then removes the workout and its sets.
- Recorded exercise discomfort is listed under each workout, for example "Leg Press: discomfort 1/5".
- **Month summary** shows [one month beside the month before](#summary-of-a-month).

[![Training history calendar, synthetic demo data](images/history-desktop.png)](images/history-desktop.png)

Records, charts and analytics are recalculated from your history every time, so an edit or a deletion applies immediately.

### A year at a glance

**Year** in **History** has one small square for each day, in weeks from Monday. It opens with the newest year that has a workout or cardio, and the buttons beside the title go to the other years with something in them.

[![Calendar of a year, synthetic demo data](images/year-calendar-desktop.png)](images/year-calendar-desktop.png)

- **A filled square** is a strength workout, **a dot** is cardio, and a filled square with a dot is both. **A dashed frame** is a day of a [lighter week](#a-lighter-week).
- **The colour** says only how many counted sets the day has: 1–9, 10–14, 15–19, or 20 and more. It does not say how much is enough.
- **Point at a day** to read its date, sets and cardio above the calendar, and click to open it. On a phone the first tap shows the day and the second opens it. With the keyboard, **Tab** goes to the calendar once, the arrow keys go from day to day, **Home** and **End** to the first and the last day, and **Enter** opens one.
- **Below it** are the workouts, the weeks with a workout, the counted sets and the cardio entries of the year. **Month by month** has the same numbers for each month, as in its [summary](#summary-of-a-month). Drafts are not counted. A week that lies in two years, or in two months, counts in both when it has a workout in both.

### Summary of a month

**Month summary**, on the **Dashboard** and in **History**, opens the last month that is over. The buttons beside the title go one month back and forth, and **Month** offers every month since your first entry.

[![Summary of a month, synthetic demo data](images/month-summary-desktop.png)](images/month-summary-desktop.png)

- **Training:** workouts, weeks with a workout and counted sets. A week that lies in two months counts in both when it has a workout in both.
- **Muscles:** weighted sets, and in brackets the direct ones, as in [Period comparison](#12-compare-two-periods).
- **Modules of the plan** and **Lighter week** appear when there are any. The plan is always the one that is on now. It appears from the month in which it was made; earlier months have no plan. In that first month there is nothing beside it, and workouts logged before the plan do not count in it.
- **How much is recorded:** how many working sets have an RIR, and how many workouts have sleep, energy and soreness.
- **New records:** measured results that beat an earlier one, with the value before and its date. Each exercise shows its heaviest one; **more records** opens the others. They are the records as they stood at the end of the month, so a better result of a later month does not remove them.
- **Estimated 1RM: largest changes:** up to five exercises, up or down, whose best estimate changed by more than it usually moves between two of your training days. Those within that usual spread are only counted. Each month needs at least 2 workouts with an estimate of the exercise. Estimates are not measured results.
- **Cardio:** entries, time and distance of each kind.

**A month that is not over** has "so far" in its title and stands beside the same days of the month before, without changes. They appear when the month is over. A month without a workout on one side has no changes either. The page says when your log starts in the middle of a month.

**Print** puts the month on one A4 page, with at most 10 exercises with records. A month with much in it gets a smaller text.

[![Printed summary of a month, synthetic demo data](images/month-summary-print-desktop.png)](images/month-summary-print-desktop.png)

### After this workout

After you finish a workout in the form or import one, **History** opens with a panel on top:

[![After this workout, synthetic demo data](images/workout-result-desktop.png)](images/workout-result-desktop.png)

- **Your proposal:** which exercises of the accepted proposal you trained, substituted or left out, and what you added.
- **New records:** the values this workout improved, each with the previous value and its date. The most telling ones are shown; the exercise's name leads to [all its records](#9-records-and-the-strength-chart). An exercise without an earlier comparable result cannot improve anything, so it is only named, with its equipment: results with other equipment are not compared ([section 9](#9-records-and-the-strength-chart)).
- **What it was in your plan,** for example "Counted as module B Leg day · Change", when [a plan of your own](#20-train-by-your-own-plan) is on.
- **What next:** the next workout, which already takes this one into account. If you had accepted another proposal before you entered this workout, for example one for tomorrow while yesterday's workout was missing, the panel says that this one is new.

A workout with an earlier date shows only records that still stand today. After an import of several workouts, the panel covers the last three. Later changes of your history also change the panel, because it is calculated each time it opens.

## 7. The exercise library, aliases and administration

### Find an exercise

**Exercise library** lists the catalog. Each card shows the exercise's primary and secondary muscles with their weights and its equipment type, and links to its **Records** and **Strength chart**. **Other names and details** opens the loading convention, the other names and the source.

- **Search** by any words of a name, in any order, in English or Polish, with or without Polish letters: `press incline`, `wyciskanie skos`, `lydki`. A word for a muscle, such as `calves` or `łydki`, also finds the exercises that train it. Of equally good results, the exercises from your own workouts come first. The search for an exercise in a workout works the same way.
- **Primary muscle** and **Equipment type** narrow the list, for example to everything for the triceps that needs a cable station.
- **Only exercises from my workouts** hides what you have never logged.

[![Exercise library, synthetic demo data](images/exercise-library-desktop.png)](images/exercise-library-desktop.png)

### Add the exercises of a new version

An update of AST can bring more exercises. They come into a database you already have only when you ask for them:

1. Stop AST and [back up the database](#17-back-up-and-restore-the-database).
2. Run `.\.venv\Scripts\python.exe -m ast_app.seed`. It says how many exercises and names it added.
3. Start AST again.

What it does to your own things:

- Your exercises, edits, aliases, workouts, goals and plans stay as they are, and an alias you deleted does not come back.
- An exercise is **not added when you already use one of its names** for another exercise, also without the Polish letters. The command lists it with yours. Usually both are the same, and you can go on with yours. If they are not, remove that name from yours with **Remove alias** in **Administration** and run the command again.
- Exercises that were there get their Polish names once, except those you renamed. A name you use elsewhere is left out and listed.
- New exercises have no history, so they come as **substitutes**. They never take the place of an exercise that you train. AST proposes one by itself only for a muscle for which your gym has neither an exercise of yours nor a basic one, or after you rejected the only one you have.

### Administration

**Administration** maintains the catalog.

[![Administration with aliases and muscle assignments, synthetic demo data](images/administration-desktop.png)](images/administration-desktop.png)

- **Exercise requests** lists the exercises added as unrecognized in a workout or created in a notebook import. Select **Review** to correct the name, category, muscles and other details, then **Approve exercise**.
- **Create exercise** adds a new catalog exercise.
- Under **Manage catalog**, search for an exercise and choose it in **Select an exercise**. Then:
  - **Aliases**: type an **Alias name** and select **Add alias**, or select × on an alias to remove it. An alias is another name that finds the exercise in every search, such as "Flat Barbell Press" for Barbell Bench Press.
  - **Muscle assignments**: add, remove or change muscles, their role and their weight, then **Save muscles**. The weights are accounting coefficients for volume (by default 1.0 for a primary and 0.5 for a secondary muscle), not measured muscle activation. They change muscle volume and the muscle map.
  - **Merge exercises** moves every workout of the selected exercise to a surviving exercise you choose, for example a provisional duplicate into its catalog exercise. Workouts keep the name you logged ("Logged as …") and their sets.

## 8. Body measurements

Bodyweight exercises such as pull-ups, and exercises with added load or assistance, need your body mass: their effective load is your body mass plus the added load, or minus the assistance.

1. Open **Body measurements** and select **Add measurement**.
2. Enter the **Measurement date** and the **Body mass (kg)**, and any circumferences you measure, such as **Waist (cm)**.
3. Select **Save measurement**.

[![Body measurements, synthetic demo data](images/body-measurements-desktop.png)](images/body-measurements-desktop.png)

Records, estimates and targets use the latest body mass on or before each training date, at most 30 days earlier ([another number of days](#19-settings) is possible). Without one, those results show no data. Record your body mass about once a week if you train bodyweight exercises.

## 9. Records and the strength chart

### Records

In the **Exercise library**, select **Records** on an exercise.

[![Personal records, synthetic demo data](images/records-desktop.png)](images/records-desktop.png)

- Records are listed separately for each combination of equipment, loading convention and execution, because results from different devices are not comparable.
- **Reference date** and **Period** (last 30, 90 or 365 days, or all time) choose the window.
- The **Type** column tells **measured** from **estimated** results:
  - **Measured** records come straight from your logged sets: the heaviest load, the heaviest single, the most repetitions at a load, the heaviest load for a number of repetitions, and set and workout volume.
  - **Estimated** records are estimates of your one-repetition maximum (e1RM) from a set of several repetitions, the mean of the Epley and Brzycki formulas. **Estimated 1RM, RIR-adjusted** also counts the repetitions you had in reserve. An estimate is not a measurement: a heavy single you actually lifted is the measured "Heaviest single".
- **Previous best** and **Change** show the improvement, and **Achieved** counts ties. A record that improved only because your body mass changed says **Body mass only**.
- **Estimates per set** lists each set's estimates, both formulas and their divergence, and why an estimate is missing, for example "RIR not recorded" or too many repetitions. Warm-ups and failed attempts are listed as excluded.

### Strength chart

Select **Strength chart** on an exercise or on its Records page.

[![Strength chart, synthetic demo data](images/strength-chart-desktop.png)](images/strength-chart-desktop.png)

Each point is the best result of one workout, one chart per combination of equipment, convention and execution.

- **Measured: best load** is a solid line with filled markers.
- **Estimated: 1RM** and **Estimated: 1RM, RIR-adjusted** are dashed lines with hollow markers. Only estimates of normal confidence are plotted.
- Point at a marker, or move to it with the keyboard, for the set behind it. **Data table** lists every plotted value.

## 10. Muscle volume

Open **Analytics**. Its first tab is **Muscle volume**.

[![Muscle volume, synthetic demo data](images/muscle-volume-desktop.png)](images/muscle-volume-desktop.png)

- **Weeks** chooses how many weeks to show, and **Count** switches between:
  - **Direct sets**: sets of exercises in which the muscle is primary.
  - **Weighted sets**: each set adds the exercise's weight for the muscle, by default 1.0 primary and 0.5 secondary. Weighted sets of different muscles do not add up to a total.
- Weeks start on Monday, and the current week is marked "in progress".
- Select a muscle for its weekly chart and the **volume load** (load × completed repetitions) of each exercise and equipment that trains it. Volume load is never added across exercises or devices.
- Counted sets are completed sets and failed sets with at least one completed repetition, from completed workouts. Warm-ups, failed attempts and planned sets are not counted.

## 11. The muscle map

The **Muscle map** tab colors 16 body regions, front and back, by weighted sets per week.

[![Muscle map, synthetic demo data](images/muscle-map-desktop.png)](images/muscle-map-desktop.png)

1. Choose the **Period**: **Last 7 days**, **Last 28 days** (as an average per week) or **Current week**.
2. Point at a region, tap it or move to it with Tab to see its numbers. Select it for **Region details**: its exercises and muscles, and how many of its sets had an RIR of 4 or less.
3. **All regions**, below the figure, lists the same numbers as a table.

The levels are **None** (0), **Low** (under 10), **Moderate** (10 to 20) and **High** (over 20 weighted sets per week). A [training profile](#training-profile) can have other limits. The colors are a rough guide to training volume. They do not show overtraining, fatigue or recovery. **Change the limits in Settings** below the map leads to the place where you can set your own ([section 19](#19-settings)).

The **Obliques**, at the sides of the trunk, count where an exercise turns, bends or lifts the trunk against a load: Cable Woodchop, Dumbbell Side Bend, Russian Twist and, by half, the two leg raises. Your own exercises count for them when you add the muscle in **Administration** ([section 7](#7-the-exercise-library-aliases-and-administration)).

## 12. Compare two periods

The **Period comparison** tab puts two periods side by side: period A is the earlier and B the later one.

[![Period comparison, synthetic demo data](images/period-comparison-desktop.png)](images/period-comparison-desktop.png)

- **Periods** offers the last 4 or 12 weeks with the same number of weeks before, or **Custom dates** with **Period A from**, **Period A through**, **Period B from** and **Period B through**.
- The tables cover **All training**, **Comparison groups** (each exercise with its equipment) and **Muscles**.
- Each value shows **n**, the number of sessions it comes from. Sessions, sets and volume load are compared per week, so periods of different lengths stay comparable.
- A best (best load or estimated 1RM) is compared only when each period has at least 2 sessions with that best; otherwise the cell says **Insufficient data**. **No data** means that a value could not be computed, for example without body mass.
- The comparison is descriptive. It has no significance test, and a difference does not show its cause.

## 13. Choose the next workout

**Next workout** in the navigation has three tabs, and they answer different questions:

| Tab | Question | What you get |
| --- | --- | --- |
| **Proposed workout** | *What* should I train? | One workout: a few exercises in order, with the reason and substitutes for each |
| **All targets** ([section 14](#14-see-the-targets-of-all-exercises)), the former page "Next session" | *How much* should I do in an exercise? | A target of sets, repetitions and load for *every* exercise you train, without choosing among them |
| **My plan** ([section 20](#20-train-by-your-own-plan)) | *Which plan* do I follow? | Your own modules and their order. While a plan is on, **Proposed workout** shows its next module; otherwise everything is as described in this section |

The loads and repetitions of a proposed workout come from All targets. Two things can differ: the number of sets follows the size of the workout, and an exercise for a region you have not trained for more than 28 days starts carefully, with 2 sets at RIR 3 and never more load than last time. If you already know what you will train, All targets is enough. Bookmarks of the former page still open it.

[![Next workout, synthetic demo data](images/next-workout-desktop.png)](images/next-workout-desktop.png)

### Read the proposal

A workout of 5 exercises has one for legs or glutes, one for the chest, one for the back, one direct exercise for the biceps, triceps or shoulders (the one you trained the longest ago), and one for the region with the largest need. With 6 or more there is a second one for arms or shoulders. With 4 or fewer, the last places are dropped. The place for legs or glutes needs an exercise for the thighs or glutes. Calf raises and abdominal exercises compete for the place with the largest need, so a workout of 4 or fewer usually has neither. Legs and glutes, calves included, get at most 2 exercises.

Each exercise shows:

- its **target**: load and repetitions from All targets, sets from the size of the workout. When you have not logged the exercise often enough, there is no load, and you choose one that leaves the given RIR;
- **Why** it is there, for example "Turn of the triceps: last direct work 9 days ago" or "Chest: 4.5 sets a week, below its share of 6.8";
- up to two **substitutes** with their own targets, where possible on other equipment, for a machine that is taken. No load is carried over from one exercise to another.

The same exercise comes at most twice in three workouts when another one that you train, or a basic one, works the same muscle. **Notes on this workout** says what was left out, for example after recorded discomfort, and why a place could not be filled. **Balance of the last 28 days** compares your sets per region with an even share of your own training. The share is not a recommended volume. The obliques have no share, so no exercise is proposed only for them.

### Choose the date, gym and size

- **Workout date** is today, or your next usual training day when today's workout is already logged.
- **Gym** is optional. The proposal uses your own exercises first and basic ones with a barbell, dumbbells or body weight where you have none; other exercises are offered as substitutes. With a gym, all of them, substitutes too, use only what the gym has. Open **Equipment at …** under the choices, tick what is there and select **Save equipment**; until then the page says that no list is saved and assumes a barbell, dumbbells and body weight. Exercises you logged on equipment registered at that gym ([section 3](#3-register-your-equipment)) are always included. When the gym has none of your own and basic exercises for a region, another exercise of the library fills in.
- **Exercises** and **Sets per exercise** follow your last 8 workouts unless you choose a number. A number that you always want belongs in **Settings** ([section 19](#19-settings)); the first choice then reads, for example, **Your default (4)**. With the profiles Strength, Hypertrophy and Maintenance the number of sets comes from the [profile](#training-profile), as in **Strength (4)**.

### Accept, change or reject

Looking at the page stores nothing. The proposal is saved when you decide:

- **Accept and print** keeps the workout as it is and opens the print window. **Accept** only keeps it. **Save for later** keeps it without a decision.
- **Use instead** swaps one exercise for a substitute and accepts the workout with that change. The other exercises stay, and **Back to …** undoes the swap.
- **Reject…** closes this proposal, with an optional reason. Tick the exercises you do not want: they lose priority for the next 28 days. If you train nothing else for the same muscles, basic exercises join the choice, and without those the rest of the library, only with what the chosen gym has. An exercise can still return when nothing else fits its place better; then swap it for a substitute. Without a tick, the next proposal can be the same.

A saved proposal stays the same until you log a workout, choose another date, gym or size, or take a long break. The new one then says below the exercises why it is new and which of them changed.
**Print** appears once the workout is accepted and gives a sheet with the targets, the substitutes and an empty **Done** column. **Show on one page** shows the same table on the screen, to photograph it. These buttons stay at the top of the window while you scroll.

### After the workout

Enter the workout with the notebook import ([section 5](#5-import-pages-of-a-paper-notebook)) or with **Enter workout** ([section 4](#4-log-a-workout)). **Log set by set** is the option for logging it while you train ([section 4](#log-set-by-set-the-workout-screen)). The first workout after the proposal is compared with it, in the panel [After this workout](#after-this-workout) and later under **Saved proposals**: which exercises you **trained**, which you **substituted** with a similar one, which were **not trained** and what you added. Nothing has to be marked by hand.

Only a workout dated on or after the day you saved the proposal can be compared with it. The date you give the workout decides, not the day you type it in:

- You save a proposal on Tuesday, train on Wednesday and enter that workout on Friday: it is compared.
- You enter a forgotten workout of Monday instead: it is not compared, because it was done before the proposal was saved. The proposal still waits, and the page shows a new one made from the longer history.
- You enter a forgotten workout between the saving of an older proposal and the workout it was compared with: the forgotten one takes its place, because it came first.
- You train twice on one day: the workout that fits the proposal better is compared. If both fit equally, it is the one that you entered first.

So save a proposal before you train. For a workout done earlier than the day of saving there is no comparison.

### A lighter week

You decide when to take a few easier days. AST does not suggest them, does not judge how tired you are and does not promise that they help. It only does two things: it makes the workouts of these days lighter, and it does not take them for a decline.

[![A lighter week on Next workout, synthetic demo data](images/lighter-week-desktop.png)](images/lighter-week-desktop.png)

1. On **Next workout** open **Lighter week** under the choices.
2. Choose the **First lighter day** and select **Switch on**. The week has 7 days with that one. It can also begin later, or lie in the past when you had such a week already.

During the week **Next workout** has the same exercises as otherwise, with or without your own plan, with about 60% of the sets, 90% of the load and at least 4 repetitions in reserve. For example, 4 × 6 at 100 kg becomes 2 × 6 at 90 kg. Under each target you see what it would be **On an ordinary day**. Where no lighter load exists, the page says so. When even the lighter load is above your last one, because your target was just worked out again, the sets stay below your usual number. The sheet, the page to photograph and the dashboard say that it is a lighter week. The two shares are rules of thumb, and you can change them in [Settings](#your-own-values).

**After the week** your targets go on from where they were before it. Its workouts lower no load, do not count as stagnation or as a missed target, and do not slow the pace to a goal. **Why this target** says how many sessions were left out. **All targets** and the steps of **My plan** always show the ordinary targets, also during the week, and say so.

- **You lifted more than planned?** An exercise with the usual number of sets counts as always when its load is heavier than in the last ordinary workout, or the same with more repetitions in the weakest set. So progress in the week is not lost.
- **Records, volume and the muscle map** count every workout as it was.
- **The order of your plan** goes on: a lighter module B is module B.
- **Recorded discomfort** and long breaks count as always.

Open **Lighter week** again to correct it:

- **End now** makes today an ordinary day again. If you have logged a workout today, today stays the last lighter day.
- **Change the days** moves the first or the last day, up to 7 days.
- **Undo** takes the week back. Its workouts then count as ordinary ones, so lighter loads can lower the next targets.

Only the date of a workout decides, also when you enter it later or change its date. A workout that waits is made again when you switch a week on, change or undo it, and says why. Two weeks can follow each other, but cannot share a day.

## 14. See the targets of all exercises

Open **Next workout** and select the tab **All targets**. It gives targets; to choose which exercises to train, see [Proposed workout](#13-choose-the-next-workout).

**All targets** suggests a target for every exercise you trained recently: sets, a repetition range, a load, the repetitions to aim for and a target RIR of 2, with warm-ups for heavy barbell lifts. Review it before training.

[![All targets, synthetic demo data](images/next-session-desktop.png)](images/next-session-desktop.png)

- Exercises are grouped by the workout they were last trained in, the one trained longest ago first. Each target has a label such as **Add repetitions**, **Add load**, **Hold** or **Recalibrate**, and a one-line reason.
- **Reference date** is today by default. An earlier date shows the targets as they were then.

### How targets are made

The rules are double progression:

- Add repetitions until every working set reaches the top of the range, then add the smallest available load step of the equipment.
- The load is held after exercise discomfort of 2 or more, after one weaker session, once when every set was at RIR 1 or less, and after a gap longer than usual for that exercise.
- Two weaker sessions in a row at the same load lower it by about 5%. After two sessions without a single repetition the load goes one available step down; when the equipment has nothing lighter, the page says so.
- After a long break, a change of range, or results far outside the range, the load is recalibrated from the estimated 1RM.
- More repetitions than the range has never give less than its top: 12 kg × 13 with a range of 8–10 raises the load just as 12 kg × 10 does. With RIR 1 or less in every set it rises only when the estimated 1RM allows it.

When the next load is at least 10% heavier, as often with dumbbells, **Why this target** says so: "This is 17% more at once, so you may manage fewer reps at first." That is expected. If two sessions in a row stay below the range, the load goes back.

Sometimes the next load is a third heavier or more, as from 10 to 15 kg on a stack with few plates. If you could not do the lower end of your range there by AST's estimate, the load stays and you add repetitions, also above the range. The page says how far: "The next load, 15 kg, is 50% heavier, and AST estimates fewer than 8 reps with it. The load rises once every set has 20 reps." 20 is the end: AST then proposes the next load whatever the estimate says. If the equipment has loads in between, enter them under [your equipment](#3-register-your-equipment), and the steps get smaller.

Targets are suggestions, not medical or coaching advice. Change them as you see fit when you train.

### Why this target

Select **Why this target** under a target for every reason, your last session and how often you usually train the exercise ("Usually every 7 days; last session 3 days ago.").

When an exercise has stalled, its target also shows one line such as "Stagnation: No new best in 8 sessions since Nov 3, 2026; estimated 1RM 102–104 kg." A lower estimate is shown as a fact: "Estimate 4.3% lower than four weeks ago; sessions usually differ by 2.5%." That does not mean that you are weaker. It also happens after a step to a heavier load, or when you stop at the target. On the page of a goal it stands under **Last four weeks**. The line states what your logs show and does not change the target. [Section 15](#15-set-goals-and-follow-their-forecasts) explains when an exercise counts as stalled.

### Repetition ranges

With the profile Hybrid the default range is 8–10 repetitions, 5–8 for the barbell bench press, back squat, deadlift and sumo deadlift, 8–15 for Hanging Leg Raise and Ab Wheel Rollout, and 12–20 for what is usually done with many repetitions: lighter exercises with body weight, such as the crunch, the knee raises, the bench dip or the back extension, and the kettlebell swing. Another [training profile](#training-profile) has other ranges; the page then names it, for example "3–6 reps (Profile Strength)". To change the range for one exercise, open **Why this target**, enter the **Lowest** and **Highest** repetitions under **Repetition range** and select **Save range**. The range then reads, for example, "6–12 reps (Your range)". **Use default** returns to the range of the profile or the default. A range applies to the exercise with every piece of equipment. **Settings** lists all your ranges in one place ([section 19](#19-settings)).

### Print

Select **Print** for a sheet with one table per workout and an empty **Done** column, to take to the gym and fill in by hand.

[![All targets, printed, synthetic demo data](images/next-session-print-desktop.png)](images/next-session-print-desktop.png)

### Save targets and see how they went

1. Select **Save targets**. They are saved for the reference date, which must be today or the date of your latest session. A date before a session you already logged is refused and the message names the exercises with a later session, because those sessions would judge the targets.
2. Train and log the session as usual.
3. Select **Saved targets**. Each saved target is compared with the next session of the same exercise, equipment and convention:
   - before that session it says "Awaiting the next session.";
   - afterwards it shows what you did, the computed decision (**Followed**, **Modified** or **Not followed**) and the result (**Met**, **Partly met**, **Missed** or **Not comparable**).
4. If the computed decision is wrong, change it in **Your decision**. **Use computed** returns to it.

Targets that you do not save are only computed and never stored.

## 15. Set goals and follow their forecasts

**Goals** keeps target sets, such as 115 kg × 1 on the bench press or 15 pull-ups. For each goal it shows the best set you logged, how far the goal is, your pace so far and two simple forecasts from your own history. It states facts from your logs and how wrong such forecasts were before. It never gives a chance of reaching a goal.

[![Goals, synthetic demo data](images/goals-desktop.png)](images/goals-desktop.png)

### Create a goal

1. Select **New goal**.
2. Choose the **Exercise**, then the **Group from your history**: the equipment, loading convention and execution of sets you have logged. A goal belongs to one group, so dumbbell presses never reach a barbell bench press goal.
3. Choose the **Goal type**:
   - **Load for repetitions**, for example 115 kg × 1 or 90 kg × 5;
   - **Repetitions at a load**, for example 12 at 30 kg per hand, or 15 pull-ups at bodyweight. A bodyweight-only group takes only this type, without a load.
4. Enter the **Load** as you log it for that group: total kg, kg per hand, added kg or assistance kg.
5. Optionally enter a **Deadline**, a **Priority**, the **Planned sessions per week** and **Notes**.
6. **Check before saving** updates while you type. It shows whether the goal is measurable and why, the best set that counts for it, your current level and the remaining difference. Select **Save goal**.

**Reference date** is today by default. An earlier date shows every goal as it was then.

### When a goal is reached

Only a logged set of the goal's group reaches it: a completed working, AMRAP or back-off set with at least the target repetitions at the target load or heavier (for assistance, with at most the target assistance). Warm-ups, drop sets, failed attempts and estimates never reach a goal.

**Reached** and **Deadline passed** follow your history at once, also after you edit an earlier workout. **Abandon** moves a goal to **Abandoned goals**, and **Make active again** brings it back. **Delete** removes the goal and its saved forecasts.

### Measurable, partly measurable, not measurable

- **Measurable:** at least 6 sessions of the group in its current repetition range in the last 12 weeks, and a recent one.
- **Partly measurable:** the tracker can tell when the goal is reached, but there is too little recent history for a pace, for example after a change of repetitions or a long absence.
- **Not measurable:** for example a load for more than 10 repetitions, which the estimated 1RM cannot use ("Repetitions at a load" can), a bodyweight convention without a recent body mass, or a target assistance at or above your body mass.

A single test day, such as one heavy single among sets of 4–8, or one high-repetition set, is left out of the current repetition range but does not count as a change of repetitions. A change needs at least two sessions in a row in the new range's direction.

### The goal page

Open a goal from the list.

[![A goal, synthetic demo data](images/goal-desktop.png)](images/goal-desktop.png)

- **Where it stands:**
  - the best measured result;
  - the **Current level**, the median of your last 3 sessions in the current repetition range (or of the 1 or 2 there are, as the page says), as an estimated 1RM for load goals;
  - the remaining difference and the **Required pace** to the deadline;
  - the **Pace of the last 12 weeks**, with the fastest 12-week pace in your history and the number of 12-week windows it comes from. A required pace is compared with it only when there are at least 4 windows over at least 4 weeks;
  - a **Schedule** with the days and usual sessions left. With too few sessions to tell your rhythm, it says that it assumes one session a week;
  - the stagnation state.
- **The chart** shows your sessions, the target and the deadline. It also draws three lines: **No change**, **Recent pace continues** (only where it is shown, see below) and **Required pace**. Sessions outside your current repetition range and low-confidence estimates (11–15 repetitions) are marked. The shaded band is the past forecast error: 80% of earlier forecasts at that distance were closer. **Data table** lists every session and forecast.
- **Forecasts** lists the deadline and the dates 4, 8 and 12 weeks ahead.
  - **No change** is always given while the goal is measurable.
  - **Recent pace continues** is shown only where such forecasts, replayed over your own history, were at least 10% more accurate at that distance than both the last session and the median of the last 3 sessions. **Evidence from your history** shows the counts behind that test for each distance, and which kind of series they come from: sets of up to 10 repetitions, or the less reliable 11–15 repetitions. A goal is judged only by series of its own kind.
  - Distances count from your last session. A distance of 4 weeks covers dates 28 to 35 days after it.
  - Beyond the span of your history, counted from your last session, neither forecast is given. With only one session there is no forecast yet.
  - Repetition goals show the no-change line and the paces, but no "recent pace continues".
- A goal whose repetitions are far from your current sets, such as 115 kg × 1 when you train sets of 3–7, says so. The remaining difference then converts between repetition ranges, so it may be understated or overstated. The page gives the range under three published repetition curves, and the best measured result is shown beside it. Once the goal is reached, the note disappears.
- **Saved targets and progress** sets your saved targets beside the change of your level once 5 of them have been evaluated. It is an association in your own history, not proof that the plan caused the change.
- **Save this forecast** stores what the page shows for the reference date, so you can later compare it with what happened. Saved forecasts never change.

### Stagnation

The stagnation state describes an exercise group over the last 8 weeks:

- **Stalled:** no new best in the last 6 sessions, and a level within your usual session-to-session variation, counted as at least 2%.
- **Estimate lower than four weeks ago,** by more than that variation. This is only a comparison of two numbers. AST cannot tell from it whether you are weaker.
- **Not assessed**, with the reason: fewer than 6 sessions in 8 weeks, a recent change of repetitions, a recent break, no recent session, no session 4 to 8 weeks ago to compare with, or sessions that vary by more than 10% from one to the next. With that much variation a stall cannot be told from noise.
- Otherwise **Not stalled**, with what holds: a new best within the last 6 sessions, or a level that rose by more than the usual variation.

## 16. Move or export your data

One file holds everything you entered, for example for a new computer. The CSV files hold only workouts or only body measurements, for a spreadsheet. None of them replaces a backup, which also has the whole library: see [section 17](#17-back-up-and-restore-the-database).

### Everything in one file

1. **Settings** → **All your data in one file** → **Export everything** downloads the file `ast-data.json`. In it are workouts, body measurements, gyms and equipment, goals with their forecasts, saved targets and proposals, repetition ranges, remembered names, your own training plans with every version, your lighter weeks, your cardio, and your settings with the training profile, with the exercises they use.
2. In the other AST, open the same place, select **Import a file** and choose the file. A table shows what it holds, how much of it would be added, how much is here already and how much is here with other values. Nothing is stored yet.
3. Select **Import**. Everything is added, or nothing if something in the file is wrong.

Good to know:

- An import only adds. What is there already stays as it is, also when the file has other values. The column **Different here** counts such rows: they stay out. The same file a second time adds nothing.
- Exercises, gyms and equipment are recognized by their names, so your history joins the ones that are there. When an exercise joins one with another name, the table says which.
- A workout with the same date and the same sets is the same workout, also when you entered or imported it on both computers. It is not added again. The same holds for cardio with the same day, kind, time and distance, or from the same line of a notebook.
- An exercise that is there keeps its muscles. If they differ from the file, the table names the exercise, because its muscle volume can differ.
- A workout that you log set by set and have not saved yet is only on that device, so it is not in the file. Exercises you never used are not in it either.
- A plan comes in switched off when another one is on here.
- A file from before the own plans, the target dates, the lighter weeks, the cardio or the training profiles is accepted. Without a choice of your own the profile is then Hybrid.
- Install the same or a newer version of AST on the other computer first.

### Workouts as CSV

- **History** → **Export CSV** downloads every workout, including drafts, with its exercises, sets and the equipment those workouts use (AST CSV v2). Your cardio is not in it; the file with everything has it.
- **History** → **Import CSV** reads such a file (v1 or v2, up to 20 MiB). Workouts whose ID already exists are skipped, so importing the same file twice adds nothing: the second import reports "0 workouts imported". If any row is invalid, nothing is imported. Exercises the target database does not know wait for review in **Administration**.
- The file does not contain body measurements, catalog edits (aliases, muscle assignments), equipment that no workout uses, goals, saved targets or repetition ranges. The one file above has them.

### Body measurements as CSV

Body measurements have their own file: **Body measurements** → **Export CSV** and **Import CSV**. Known measurements are skipped, and the whole file is refused if a row is invalid or a date already has a different measurement. Transfer both files to reproduce records of bodyweight exercises.

Keep exports private: they contain your training data. If you open one in a spreadsheet, keep the header, the row order and the IDs.

## 17. Back up and restore the database

Your whole history, catalog edits, equipment, measurements, goals, settings and saved targets and proposals are in one file, `.ast-local\ast.sqlite3`. Back it up regularly.

### Make a backup

```powershell
.\.venv\Scripts\python.exe scripts\backup_db.py --to D:\Backups\AST --keep 8
```

- Choose a folder outside the repository; the script refuses one inside it (except `.ast-local`).
- Each copy is named after the date and time, for example `ast-backup-20261221-201500.sqlite3`, and is checked with SQLite's integrity check before it keeps its name. The script reports "integrity ok".
- `--keep 8` deletes the oldest copies made by the script in that folder, so the newest eight remain. Other files in the folder are left alone.
- The backup is safe while the tracker is running.

### Back up every week

To back up every Sunday at 20:00 with Windows Task Scheduler, follow [Weekly backup with Windows Task Scheduler](BACKUP.md#weekly-backup-with-windows-task-scheduler). It also shows how to check, run and remove the task.

### Keep a copy in a second place

A backup on the same disk does not help when the disk fails. `scripts\offsite_backup.py` keeps checked copies in another place: a folder, storage compatible with S3, or both. It is separate from the weekly backup above, which can stay as it is.

**The simple way: a folder**

1. Create a folder on another disk, or inside a folder that OneDrive, Google Drive or a similar program synchronizes. The script never creates it, so that a disk that is not connected is noticed. Two letters can be parts of one disk, which fail together: `Get-Partition | Select-Object DriveLetter, DiskNumber` shows the number of the disk behind each letter.
2. Open `.env` at the repository root in a text editor (copy `.env.example` to `.env` if there is none) and add one line with your folder, without quotation marks:

   ```text
   AST_BACKUP_FOLDER=E:\AST copies
   ```

3. Make the first copy, in PowerShell at the repository root:

   ```powershell
   .\.venv\Scripts\python.exe scripts\offsite_backup.py copy
   ```

   It says "Stored … read back and checked". With a cloud folder, check once on the provider's page or on your phone that the file arrived.

**Storage compatible with S3**

You need an account at a company such as Cloudflare (R2) or Backblaze (B2). Read its price and free limit first; a copy of AST has a few megabytes at most.

1. Create a **private** bucket.
2. Create a key that may read, write, list and delete objects in this bucket only.
3. Add to `.env`, with the values the company shows:

   ```text
   AST_BACKUP_S3_ENDPOINT=https://address-without-the-bucket
   AST_BACKUP_S3_BUCKET=name-of-the-bucket
   AST_BACKUP_S3_KEY_ID=identifier-of-the-key
   AST_BACKUP_S3_SECRET=secret-of-the-key
   ```

   Some companies also need `AST_BACKUP_S3_REGION`, for example `eu-central-003`. For R2 leave it out.
4. Run `copy` as above. A wrong key, bucket or address is named in the message.

`.env` is ignored by Git. The secret is readable in it, so do not send the file to anybody. The copies are not encrypted: whoever can open the folder or the bucket can read your training history.

**What `copy` does with old copies:** it deletes its own copies older than 30 days, and only after the new one was read back and found good. The last good copy is therefore never deleted. It deletes nothing, and says so, when an earlier copy holds more than twice as many workouts as the new one. A database of another training log, such as the demo, is not stored at all.

### Copy to the second place automatically

Paste this in PowerShell at the repository root. It adds a new task and changes no other one. It runs every day at 20:30, or as soon as possible after a missed start:

```powershell
$repo = (Get-Location).Path
$action = New-ScheduledTaskAction -Execute "$repo\.venv\Scripts\pythonw.exe" `
  -Argument 'scripts\offsite_backup.py copy --window' -WorkingDirectory $repo
$trigger = New-ScheduledTaskTrigger -Daily -At 20:30
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 12)
Register-ScheduledTask -TaskName 'AST copy in a second place' -Action $action -Trigger $trigger -Settings $settings
```

- For a copy every week, use `New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 20:30` in the third step.
- **Try it:** `Start-ScheduledTask -TaskName 'AST copy in a second place'`, then `.\.venv\Scripts\python.exe scripts\offsite_backup.py list` shows the new copy.
- **When it fails,** a window says why. `(Get-ScheduledTaskInfo -TaskName 'AST copy in a second place').LastTaskResult` is 0 after a success.
- **Remove it:** `Unregister-ScheduledTask -TaskName 'AST copy in a second place' -Confirm:$false`. The copies stay.

### Check that a copy can be restored

Once a month, or when you want to be sure:

```powershell
.\.venv\Scripts\python.exe scripts\offsite_backup.py restore
```

It writes the newest copy to a new file in `.ast-local` and checks it: integrity, foreign keys, schema version, the rows of every table next to those of your database, and the age of the newest entry. Your database is only read. The last line says **The copy is good**; anything else is explained. Delete the restored file afterwards.

- With both places set, add `--only folder` or `--only s3`.
- `--copy NAME` takes an older copy from `list`, and `--output` names another file.
- "The newest copy is old" means that copying has stopped, although the file itself is good.

### Restore a backup

A copy from the second place is first written to a file with `restore`, as above. Then:

1. Stop the tracker (Ctrl+C in the window of `start.ps1`).
2. Rename the current `.ast-local\ast.sqlite3`, for example to `ast-before-restore.sqlite3`, so that nothing is lost.
3. Copy the backup into `.ast-local` and name it `ast.sqlite3`.
4. Start the tracker again. If the backup comes from an earlier version, `start.ps1` asks you to migrate it first ([section 1](#1-install-and-start)).

## 18. Try AST with demo data

To look around without entering anything, create a separate database with about five months of synthetic training and start the tracker with it:

```powershell
.\.venv\Scripts\python.exe scripts\seed_demo.py --end-date (Get-Date -Format yyyy-MM-dd)
$env:AST_DATABASE_URL = 'sqlite:///./.ast-local/ast-demo.sqlite3'
.\scripts\start.ps1
```

The demo also has five synthetic goals: active goals for the bench press (a single, outside the demo's sets of 3–7 repetitions), the back squat and pull-ups, a reached incline press goal and an abandoned deadlift goal, and some swimming, running and cycling. The demo database never touches your own. Close the window, or run `Remove-Item Env:AST_DATABASE_URL`, to return to your own database. Every demo workout title starts with "Synthetic", and the devices are named "Demo …".

## 19. Settings

**Settings** in the menu holds your training profile and your own values. Under each field you see where its value comes from. A field left empty follows the profile, then the default, so you can always go back by clearing it. Select **Save settings** after a change; nothing you logged changes, and every page counts with the new values from then on.

[![Settings, synthetic demo data](images/settings-desktop.png)](images/settings-desktop.png)

### Training profile

A profile is a set of starting values: how much each part of the body counts in a proposal, the repetition ranges, the number of sets, and the limits of the muscle map.

| Profile | For | What is different |
| --- | --- | --- |
| **Hybrid** (the default) | Strength and muscle size together | Nothing: AST works as before the profiles |
| **Strength** | A stronger squat, bench press, deadlift and the like | 3–6 repetitions in these (also in the sumo deadlift) and 5–8 in other compound lifts with free weights; 4 sets; more weight on the muscles that do them, less on arms, abdominals and calves; map limits 5 and 10 |
| **Hypertrophy** | Muscle size | 8–12 repetitions, 6–10 in the three big lifts and 10–15 in isolation exercises; 4 sets; the small muscles count more; map limits 12 and 20 |
| **Maintenance** | A time when training is not the priority | The same repetitions and loads with 2 sets; map limits 3 and 9 |

The numbers are rules of thumb. Studies give their direction ([SOURCES.md](SOURCES.md#training-profiles-v05b)), not a measurement of what you need. In the studies behind Maintenance, older adults kept less of their muscle size than younger ones, so they may need more sets.

[![What changes with a training profile, synthetic demo data](images/training-profile-desktop.png)](images/training-profile-desktop.png)

1. Select a profile. Nothing is saved yet. **All values of …** lists everything it sets.
2. Read **What changes with …**: the values now and after, the exercises with another repetition range, your next workout with both profiles, and the regions of the muscle map that get another level.
3. Select **Use …**, or **Keep …** to leave everything as it is.

**Your own values go first.** A number of sets, limits of the map or a repetition range that you set yourself stays, whatever the profile. The order is: your choice for one workout, your own value, the profile, the configuration of the installation (`.env`), the default.

**What is saved does not change.** Workouts, records and goals never depend on the profile. Saved targets keep their load and range. A proposal that waits for its workout stays on **Next workout**; the page says which profile made it, and **Propose with …** makes a new one. **Back to the saved proposal** returns to the old one, as long as you have not accepted or saved the new one.

**The first loads after a change.** When your last session of an exercise lies outside its new range, the next target can work out the load again from your estimated 1RM. In **Strength** and **Hypertrophy** such a load rises by at most 5% or one step at a time, so a change of the profile gives no sudden jump: after 100 kg × 8, Strength asks for 105 kg and lets the next sessions do the rest. Otherwise the target goes on from your last load, and the load grows or falls with the new repetitions from session to session. A return to **Hybrid** or **Maintenance** follows the usual rules without this limit, so after many repetitions in Hypertrophy a load can rise by more. Check it before you train.

### Your own values

| Setting | Without your value | What it does |
| --- | --- | --- |
| **Exercises**, **Sets per exercise** | The number of sets of your profile, else the usual size of your last 8 workouts | The size of the proposal on **Next workout**, until you choose another number there |
| **Moderate from**, **High above** | The limits of your profile, in Hybrid 10 and 20 weighted sets a week | Only the shade of a region on the muscle map. Give both or none |
| **Load** and **Sets** of a lighter week | 90% and 60% | What a [lighter week](#a-lighter-week) keeps of the ordinary load and number of sets. Allowed are 50–95% of the load and 30–80% of the sets |
| **Oldest measurement used** | 30 days | How old a body measurement may be to count for a workout. With 0 only a measurement of the same day counts |

**Repetition ranges** lists the exercises with a range of your own. **Add a range** finds an exercise and asks for the lowest and highest number of repetitions; the pencil changes a range, and the bin returns the exercise to the range of your profile or its default. **Ranges of the exercises you trained in the last year** shows the range of each exercise and whether it is yours, from the profile or the default. These are the same ranges as under **Why this target** in [section 14](#14-see-the-targets-of-all-exercises).

**Names remembered from notes** lists every name for which you ticked **Remember** in an [import of a notebook](#5-import-pages-of-a-paper-notebook), with its exercise. The pencil points a name to another exercise, and the bin forgets it. Both apply to your next import; workouts that are saved keep their exercises. When the library knows the name as another exercise, the line says so, because without your choice the import takes that one.

**All your data in one file** exports everything you entered and imports such a file: see [section 16](#16-move-or-export-your-data).

**Data for the next stages**, at the end of the page, counts the records that planned features wait for: how many are recorded, needed and missing. These are only numbers. The [roadmap](ROADMAP.md#what-waits-for-data) says what each is for.

- **Workouts with RIR**: completed workouts in which at least 80% of the completed working sets have an RIR, and the calendar weeks (Monday to Sunday) with such a workout.
- **Workouts with sleep, energy and soreness**: all three values are entered. Below it: how many of them also have RIR, and how many have an energy below and above your own median.
- **Accepted proposals with a workout after them**: for one training profile, the one with the most.
- **Lighter weeks, or breaks of at least 7 days**: a [lighter week](#a-lighter-week) counts once it is over and has a workout, a break when at least 7 days lie between two workouts.

If you have set limits in the file `.env`, they stay the default until you give your own value here.

## 20. Train by your own plan

A plan is a few modules, for example A, B and C, and the order in which you train them. A module lists exercises, or only muscles. You write the plan; AST adds the loads, chooses an exercise where you named a muscle, says which module is next and offers substitutes. It never changes the plan by itself.

There are no weekdays. A missed workout breaks nothing: the next module simply waits. Without a plan that is on, AST works as in [section 13](#13-choose-the-next-workout).

### Write the plan

Open **Next workout** and select the tab **My plan**.

[![My plan, synthetic demo data](images/my-plan-desktop.png)](images/my-plan-desktop.png)

1. Type the **Name of the plan**, and a name for the module if you like. Enter goes on to the next field.
2. In **Exercise or muscle**, type a part of the name and press Enter for the first suggestion. A muscle, such as `shoulders` or `barki`, leaves the exercise to AST.
3. Fill in **Sets** and **Reps**, or leave them empty for AST. Progression needs a range, so `10` becomes `8-10`; the field shows what was read. Enter opens the next line, and Enter on an empty line ends the module.
4. **Start kg** is your own load for the first session with an exercise you have not logged yet. **Target kg** is the load you want to reach, more than 0 except for added weight and assistance; [the steps to it](#steps-to-a-target-load) are shown below the form.
5. **Module** adds the next module. The **Order** follows by itself. Take a letter out or add one with a click: A, B, C becomes A, B, A, B with four clicks, the last one on **Save changes**.
6. **Next workout** says where to begin. Select **Save and switch on**.

You can save several plans; one can be on. **Switch off** returns to the workouts that AST chooses. A change makes a new version, and earlier workouts keep the version they followed.

### Start from a template

**Start from a template** shows five ready plans, each with whom it is for, its modules, and the number of sets in every line, module and round:

[![Templates on My plan, synthetic demo data](images/plan-templates-desktop.png)](images/plan-templates-desktop.png)

- **Full body, 2 workouts** (A, B) and **Full body, 3 workouts** (A, B, C).
- **Upper and lower body, 4 workouts** (A to D).
- **Push, pull, legs, 3 workouts** (A, B, C).
- **Short workouts, 30 to 40 minutes** (A, B), four lines in each.

**Fill in the form** puts the template in the form and saves nothing. Change what you like, then save it as any other plan. Entries in the form that are not saved are only replaced after you agree. When a saved plan is open, the template becomes a new plan and the saved one stays as it is.

Most lines name a muscle, so AST chooses the exercise by its usual rules: first one that you have logged and that your gym has. One line needs an exercise: on the day for pulling, `shoulders` could become a press, so the template names one for the back of the shoulder. It takes the one you have logged, else Cable Face Pull.

A template is a heuristic of AST for spreading sets over the body. It is no recommended volume and does not know you. [The hints](#hints-for-the-plan) work on it at once and can still name a muscle, for example with another training profile.

### Paste it as text

**Paste text** takes a whole plan at once, in English or Polish:

```text
Plan: Three days
Order: A, B, C

A: Bench day
Barbell Bench Press 4x5-8 target 100
Seated Cable Row 3x8-12
shoulders 3x10

B: Leg day
Barbell Back Squat 4x5-8
calves 3x10-15

C:
Pull-Up 3x6-12
Seated Dumbbell Shoulder Press 3x8-12 start 14
```

**What AST read** shows every line with its range, asks which exercise you mean when a name fits several, and names a line that it cannot read. The first number is always sets, so `80x8` is refused. **Fill in the form** puts the result into the form, where you save it. **Copy as text** gives a saved plan back as text. The whole notation is in [Own plan as text](PLAN_TEXT.md).

### Steps to a target load

Below the form, **Steps to your targets** lists the available loads from where you started to each target. A target of 100 kg on a line with 5–8 repetitions is reached with 100 kg or more for at least 5 repetitions in one set.

[![Steps to three targets and the pace of two, synthetic demo data](images/plan-targets-desktop.png)](images/plan-targets-desktop.png)

- A step with a check mark is done, with the date. **next** marks the first one that is not.
- **AST proposes 92.5 kg for now** is the load of the next workout. Your usual progression alone decides when it rises. A target never makes it faster, and a break never takes a done step away.
- If you had done the target before you wrote it, the page names that set with its date. A result counts for good, but it may not be your level today: when the next workout is clearly lighter, for example after a break, the page says so.
- If no available load is exactly your target, it names the first one that reaches it.
- Without a completed set of the exercise there are no steps yet.

**Is the pace enough?** Enter a **Target date** below the line, or write `target 100 by 2027-03-31`. The page then says whether your recent pace is faster than needed, about as needed or slower, with both numbers. It compares your last 12 weeks with the date. It is no forecast and changes no load. Until there is enough data, it says how many sessions are missing at least. Without a date you see only the steps.

**Save as goal** makes an ordinary goal of a target with a date, with its own page and chart in **Goals**. It is made only when you select it. After that the target leads to the goal.

**Next workout** shows the target and the next step in one line below the load.

### Hints for the plan

Below the modules, and below a plan that you paste, **Hints for this plan** shows at most three things that you may want to change:

- a muscle with less than 60% of its share of the sets, or without any set, in one round of the order;
- an exercise that you replaced by the same other one in the last three workouts of its module.

The share comes from the weights of your training profile and spreads the sets of your own plan over the body. **The share and the 60% are heuristics, not a recommended volume.** A plan that leaves something out on purpose is fine. Forearms, traps, lower back and adductors get no hints, because most plans train them along the way.

**See the change** shows the module with the change, and you can choose between several, for example more sets on one line or a new line in another module. **Put it into the form** fills in the form. The plan changes only when you save it. **Hide** removes a hint. It comes back only when you change what it is about, for example the number of sets for its muscle, and not with a new target or other sets for another muscle. **Show again** brings all hidden ones back.

[![Preview of a change that a hint offers, synthetic demo data](images/plan-hint-desktop.png)](images/plan-hint-desktop.png)

The hints are there while you still fill in the form, as soon as every module of the order has an exercise or a muscle, and they follow every change. **You can always save the plan with hints open.** What you hide or show again before saving is saved with the plan.

### Preview 8 weeks

**Preview 8 weeks** shows what the rules of AST give when a plan is trained for 8 weeks. The button is beside every saved plan, below the form for what stands there now, and at every template. Nothing is saved, and what you typed in the form stays.

[![Preview of a plan over 8 weeks, synthetic demo data](images/plan-preview-desktop.png)](images/plan-preview-desktop.png)

**This is no forecast.** The tables show only what follows from the rules if you train exactly as assumed. They know nothing about how your strength will change. Choose the assumption:

- **Workouts a week:** 2, 3 or 4.
- **Every set as aimed:** each set has the load and the reps that the page asks for.
- **Every third time, reps missing in the last set:** every third time an exercise comes, its last set has 2 reps less, with nothing left in reserve (RIR 0).
- **Every set as aimed, week 5 off:** no workout in week 5.

The page also names the days: 1 and 4, 1, 3 and 5, or 1, 2, 4 and 5 of each week, counted from the first workout. Where a cell has a range of reps, as at a start load, every set is taken with its lower end.

How to read it:

- Each module has a table, with a column for each week. `92.5 × 6` is the load and the reps aimed at in every set. The sets and the range stand under the name of the exercise, and in a cell only when they differ there, for example in a lighter week that you have planned.
- An arrow marks a load that rises or drops. **When the load changes** lists these places again, with the number of the workout. **Target loads** says after which workout a target would be done, or that it is not within the 8 weeks.
- **no load** means that AST has nothing to go on from. It makes up no number, and **What is missing** says why. Log a workout with the exercise, or write a **Start kg** in the plan.

The first workout is the one that **Next workout** shows when the plan is on, and the others follow by the same rules, as if you had accepted and saved each of them. A week off usually lowers no load, as AST calls it a break only after a longer time without the exercise. The weight of your body is not measured again in the preview. For exercises with added weight or assistance it is too old after 30 days, as in real use.

**Print** puts the tables and the lists on paper, without the list of plans.

The preview usually takes about a second. With a history of several years it can take a little over 2 seconds.

### The next workout with a plan

[![Next workout from a plan, synthetic demo data](images/plan-workout-desktop.png)](images/plan-workout-desktop.png)

- The heading names the module, the plan and the module after it. **Module** shows another one; if you train it, the order goes on from there. **Without the plan this time** gives a workout that AST chooses, and the plan waits.
- Sets and repetitions come from the plan, loads from your log by the same rules as in **All targets**. **Exercises** and **Sets per exercise** are therefore not asked.
- An exercise that you have not logged gets no invented load. You see your start load, or **Your last results in similar exercises**, at most two, as they were logged. The load for the second session is worked out from the first one. Without a long break it is never lower when every set was in the range of the plan.
- An exercise that AST chose for a muscle stays the same from one round to the next, until you swap it.
- **Recorded discomfort** stays visible as a warning beside the exercise you named. You decide. For a muscle, AST chooses another exercise.
- If the gym lacks an exercise, the first substitute takes its place in this workout, and the plan stays as it is.

**When a rack is taken,** select **Busy**: the next substitute takes the place of the exercise, with its own load. Select it again for the one after it. Under **Substitutes** you can choose one yourself with **Use instead**. A swap is for this workout only. **Undo** takes it back, and **Change in the plan** makes it permanent, with the sets and the range of the line.

**Accept and print** and **Accept** work as in [section 13](#accept-change-or-reject). **Print only** prints without saving anything. There is no **Reject…**, because the exercises are yours: change the plan instead. The sheet has each exercise with its load, the substitutes with theirs, and a place for the load and the repetitions of every set:

[![Printed module of a plan, synthetic demo data](images/plan-print-desktop.png)](images/plan-print-desktop.png)

### Which module a workout was

You need not mark anything. After you save or import a workout, AST says **Counted as module B Leg day**. A workout counts as the module of which it has the most, if that is at least half of the lines. An exercise from the plan counts, a similar one too, and for a muscle any exercise for it. An exercise that you wrote in one module belongs there and does not count as a similar one in another: with pull-ups in C, pull-ups alone are never the day with the row. What you took with **Busy** or **Use instead** counts for the exercise it replaced.

| What happened | What AST does (order A, B, C; A was last) |
| --- | --- |
| You trained C instead of B | A is next. The page says that B was skipped and when you last did it |
| You trained A again | B is next |
| You stopped after half of B or more | C is next |
| You stopped earlier | B stays next. **Count it as done** changes that |
| The workout fits two modules equally | AST asks which one it was. If you had accepted one of them before the workout, it was that one |
| You trained something else | B stays next. The workout counts for your loads and records as always |
| You enter, change or delete an earlier workout | The place in the order is worked out again |

**The same exercise in two modules,** for example a squat of 4-6 in A and 10-12 in B, has two loads that go on separately. A light squat does not take the heavy one down, and a heavy one does not move the light one up, also when you squat outside the plan. AST then sees from the load and the repetitions which of the two it was. If that is not clear, neither changes. So answer the question which module it was when both have the same exercises: on a machine with large steps both can otherwise ask for the same again and again.

**In a new plan** each of the two begins from your last session for its range, from the last 90 days: the squat of 4-6 from the last heavy day, the squat of 10-12 from the last light one. The page names the day when it is not the newest one. Without such a session a line begins from the last one, worked out for its range. A [break](#how-targets-are-made) is time without the exercise, whichever kind it was: if you did the heavy squat every week, the light one starts with its old load, also when its own last day was long ago. After weeks without any squat both start lighter, each on its own first day, until you have done squats on three days, or on as many as one round of your plan has.

**Change** corrects the answer: another module, **Outside the plan**, or later **As AST counts it** to take the correction back. A workout from before the plan was saved does not count in it.

## 21. Record your cardio

Swimming, running, the treadmill, the bike, the elliptical and anything else have a page of their own. **Cardio changes nothing in your strength training:** no load, proposal, break, plan, muscle map, record or data condition. A day with only cardio is fine, and it can stand on the day of a workout.

1. Open **Cardio** and select **Add cardio**.
2. Choose the date and the kind, and enter the time or the distance. One of them is enough. The pool has metres, every other kind kilometres.
3. Select **Save cardio**. With a time and a distance AST works out the pace: min/100 m in the pool, min/km for a run and the treadmill, km/h for the rest.

[![Cardio, synthetic demo data](images/cardio-desktop.png)](images/cardio-desktop.png)

- **Time per week** and **Distance per week** show the last 12 weeks. The dashed bar is the present week. An entry without a time or a distance is missing in that chart, and the text above it says how many there are.
- **Longest and fastest** has one card for each kind. The longest entry is the one with the largest distance; the time decides only while no entry of the kind has a distance. The fastest one needs both values.
- **Kind** above the charts shows one kind alone.
- The **Dashboard** counts cardio beside the workouts of each week under **Training activity**, with the time and distance of the present week.

### From your notes

**Import notebook** reads cardio lines too, in Polish and English ([notation](NOTEBOOK_NOTATION.md#cardio)):

| Line | Read as |
| --- | --- |
| `Basen 800m x30 min` | Pool, 800 m in 30 min, 3:45 min/100 m |
| `Treadmill 1.5 km 8:15 min` | Treadmill, 1.5 km in 8 min 15 s, 5:30 min/km. `8:15 min` is the whole time |
| `Bieg 5 km 5:20/km` | Run, 5 km at 5:20 min/km, so 26 min 40 s. Only `/km` or `/100m` makes it a pace |

[![Cardio in the import preview, synthetic text](images/notebook-cardio-desktop.png)](images/notebook-cardio-desktop.png)

- **Write sets and cardio on two lines.** `Bench 80x8, rower 10 min` is an error of the exercise, so that no set is lost.
- **Check** the time, distance and pace of each entry and correct them there if you like. The date can be changed too.
- **A line that can be read in two ways is a question,** for example `Rower 20 km 1:20`. Select the right reading, keep what was read, enter the values, or untick **Import this entry**. The import waits for it.
- **The same notes again add nothing twice.** An entry that is stored already is not ticked, also when you corrected its values in AST. When you gave an entry another date, it is not recognized.
- **A day that you imported before can get only its cardio:** paste its notes again. The workout is left out as a duplicate, the cardio is ticked, and the import adds only the cardio.
- An error in the rest of the text can still hold the import back. Then paste only the days you want.
