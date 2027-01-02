# A tour of AST

**[Try the demo](https://jamurica.github.io/adaptive-strength-tracker/)** to click through these pages yourself, with artificial data and without installing anything. It saves nothing.

What AST does today, how it is used and every page in a picture. The [user guide](USER_GUIDE.md) explains each step.

## What it covers

AST is a local strength-training journal and a foundation for explainable adaptive progression. It runs on your PC: before a workout it proposes what to train, and after it you enter the results, for example from a paper notebook. Version 0.6.0a11 covers the complete logging workflow from exercise and equipment selection to saved sets, calendar history and CSV transfer. Sets can be typed in a short [notebook notation](NOTEBOOK_NOTATION.md), one exercise at a time or as whole pasted notebook pages. It also shows personal records, strength estimates and a strength chart for each exercise, weekly volume per muscle, a muscle map and a comparison of two periods, and suggests a target for the next session of each exercise, with its reasons, which can be printed and compared with what you then did. It proposes the exercises of your next workout from what you trained recently, with a reason and substitutes for each, or shows the next module of [a plan of your own](USER_GUIDE.md#20-train-by-your-own-plan). Goals for one exercise show the best measured set, the remaining difference, the pace so far and two simple forecasts with how wrong such forecasts were in your own history, never a probability of success. **Settings** holds your own values and a training profile, Hybrid, Strength, Hypertrophy or Maintenance, and exports everything you entered to one file. An optional page, **Log set by set**, logs one set at a time during a workout. The [roadmap](ROADMAP.md) lists the releases and says [what waits for data](ROADMAP.md#what-waits-for-data).

The [user guide](USER_GUIDE.md) walks through every task step by step: installing and starting AST, logging and importing workouts, the exercise library, equipment, records, analytics, the next workout, next-session targets, goals, settings and training profiles, your own training plan, moving your data and backups.

## How it is used

1. **Before the workout** open **Next workout**. AST proposes the exercises with targets, reasons and substitutes; with a plan of your own it shows the next module. Change what you want and select **Accept and print**, or copy the workout into your notebook.
2. **Train,** and write down what you did.
3. **After the workout** enter it: **Import notebook** reads typed or pasted notebook text, and **Enter workout** with **Quick entry** takes one exercise after another. AST then shows how it compares with the accepted proposal, your new records and what comes next, and the next proposal follows from it.

The user guide has the same steps [in more detail](USER_GUIDE.md#the-usual-way-before-and-after-a-workout). A phone, a server and accounts are [postponed](ROADMAP.md#postponed-by-the-user): AST answers only on the computer it runs on.

## Log a session

Register your equipment in **Equipment**. After a workout, **Import notebook** on the dashboard takes whole pasted pages in the [notebook notation](NOTEBOOK_NOTATION.md). Or select **Enter workout**, choose an exercise and its equipment, and enter each set's actual weight and repetitions, with RIR when you estimated it; **Quick entry** takes the same notation for one exercise. Save a draft or finish the workout. If you prefer to log while you train, the optional page **Log set by set** takes one set after another, also from an accepted proposal. Records, the strength chart, **Analytics** and **Next workout** are then calculated from your history.

The [user guide](USER_GUIDE.md) describes each step and page: [logging a workout](USER_GUIDE.md#4-log-a-workout), [notebook import](USER_GUIDE.md#5-import-pages-of-a-paper-notebook), [records and the strength chart](USER_GUIDE.md#9-records-and-the-strength-chart) (what is measured and what is estimated), [muscle volume](USER_GUIDE.md#10-muscle-volume), [the muscle map](USER_GUIDE.md#11-the-muscle-map), [period comparison](USER_GUIDE.md#12-compare-two-periods), [the next workout](USER_GUIDE.md#13-choose-the-next-workout), [next-session targets](USER_GUIDE.md#14-see-the-targets-of-all-exercises) [goals](USER_GUIDE.md#15-set-goals-and-follow-their-forecasts) and [the settings with the training profiles](USER_GUIDE.md#19-settings). To replay the next-session rules or the goal forecasts over your own history read-only, see [research/README.md](../research/README.md).

## Screenshots

*Synthetic demo data.* No value comes from a real person; [research/demo-data.md](../research/demo-data.md) describes how the history is generated.

| View | What it shows |
| --- | --- |
| [![Dashboard, synthetic demo data](images/dashboard-desktop.png)](images/dashboard-desktop.png) | **Dashboard.** The next workout, the ways to enter a finished one, training activity, the last 28 days against the 28 before, the most trained muscles and the latest sessions. |
| [![Workout editor, synthetic demo data](images/workout-editor-desktop.png)](images/workout-editor-desktop.png) | **Workout editor.** Each set has a load, repetitions, RIR in half steps, a type and a status. Equipment and loading convention belong to the exercise entry. Quick entry reads sets typed in the notebook notation and shows them before they are added. |
| [![Workout screen, synthetic demo data](images/workout-screen-desktop.png)](images/workout-screen-desktop.png) | **Workout screen, optional.** One set at a time while you train: the target, the last result, large buttons, and a line that always says where the workout is saved. |
| [![Training history, synthetic demo data](images/history-desktop.png)](images/history-desktop.png) | **Training history.** A list or a calendar with drafts and completed sessions, the notebook import, and CSV import and export. |
| [![Notebook import, synthetic text](images/notebook-import-desktop.png)](images/notebook-import-desktop.png) | **Notebook import.** Pasted notebook pages with names to confirm, equipment and loading per exercise, and each workout's sets before anything is saved. |
| [![Calendar of a year, synthetic demo data](images/year-calendar-desktop.png)](images/year-calendar-desktop.png) | **Calendar of a year.** One cell for each day: filled for strength, a dot for cardio, and a colour for the number of sets. Below it only what was done. |
| [![Summary of a month, synthetic demo data](images/month-summary-desktop.png)](images/month-summary-desktop.png) | **Summary of a month.** One month beside the month before: training, muscles, measured records, the changes of estimates beyond their usual spread, and cardio. It [prints on one page](images/month-summary-print-desktop.png). |
| [![Personal records, synthetic demo data](images/records-desktop.png)](images/records-desktop.png) | **Personal records.** Records per equipment, loading convention and execution, marked as measured or estimated, with the previous best. |
| [![Strength chart, synthetic demo data](images/strength-chart-desktop.png)](images/strength-chart-desktop.png) | **Strength chart.** The best result of each workout: measured load, estimated 1RM and RIR-adjusted estimate. Lighter deload weeks and a two-week break are visible. |
| [![Muscle volume, synthetic demo data](images/muscle-volume-desktop.png)](images/muscle-volume-desktop.png) | **Muscle volume.** Direct or weighted sets per muscle and week, with a chart and the volume load of each exercise for the selected muscle. |
| [![Muscle map, synthetic demo data](images/muscle-map-desktop.png)](images/muscle-map-desktop.png) | **Muscle map.** Weighted sets per week for 16 body regions, with the exercises, muscles and effort behind the selected region. The colors are a rough guide to volume, not to fatigue or recovery. |
| [![Period comparison, synthetic demo data](images/period-comparison-desktop.png)](images/period-comparison-desktop.png) | **Period comparison.** Two periods side by side with the number of sessions behind each value. Descriptive, without a significance test. |
| [![Next workout, synthetic demo data](images/next-workout-desktop.png)](images/next-workout-desktop.png) | **Next workout, proposed workout.** What to train next: a few exercises in order, each with its target, the reason and substitutes. You accept, change or reject it. |
| [![Next workout printed, synthetic demo data](images/next-workout-print-desktop.png)](images/next-workout-print-desktop.png) | **Next workout, printed.** The workout with its substitutes and an empty column to write down what you did. |
| [![My plan, synthetic demo data](images/my-plan-desktop.png)](images/my-plan-desktop.png) | **My plan.** Your own modules with exercises or only muscles, and their order. It can also begin with a template or be pasted as text. |
| [![Templates for an own plan, synthetic demo data](images/plan-templates-desktop.png)](images/plan-templates-desktop.png) | **Templates.** Five ready plans, mostly of muscles, with their sets and whom they are for. One fills in the form and saves nothing. |
| [![Preview of a plan over 8 weeks, synthetic demo data](images/plan-preview-desktop.png)](images/plan-preview-desktop.png) | **8 weeks of a plan.** What the rules give if you train as assumed. It is no forecast and saves nothing. |
| [![Cardio, synthetic demo data](images/cardio-desktop.png)](images/cardio-desktop.png) | **Cardio.** Time, distance and pace of swims, runs and rides, beside the training and without an effect on it. |
| [![Steps to three targets, synthetic demo data](images/plan-targets-desktop.png)](images/plan-targets-desktop.png) | **Steps to your targets.** The available loads up to a target load, and for a date whether your recent pace is enough. A target never raises a load sooner. |
| [![Preview of a hint for the plan, synthetic demo data](images/plan-hint-desktop.png)](images/plan-hint-desktop.png) | **A hint for the plan.** At most three, each with a preview. The plan changes only when you save it. |
| [![Next workout from a plan, synthetic demo data](images/plan-workout-desktop.png)](images/plan-workout-desktop.png) | **Next workout with a plan.** The next module with its loads, what counted last, and **Busy** for a rack that is taken. |
| [![Printed module, synthetic demo data](images/plan-print-desktop.png)](images/plan-print-desktop.png) | **A module, printed.** Substitutes with their loads and a place for every set. |
| [![A lighter week, synthetic demo data](images/lighter-week-desktop.png)](images/lighter-week-desktop.png) | **A lighter week.** When you switch it on: the same exercises with fewer sets and lighter loads, beside the ordinary ones. AST never suggests it. |
| [![Lighter week printed, synthetic demo data](images/lighter-week-print-desktop.png)](images/lighter-week-print-desktop.png) | **A lighter week, printed.** The sheet says that it is one. |
| [![All targets, synthetic demo data](images/next-session-desktop.png)](images/next-session-desktop.png) | **Next workout, all targets.** A target for each recently trained exercise, grouped by the workout it was last trained in, with warm-ups, the reasons and the repetition range. |
| [![All targets printed, synthetic demo data](images/next-session-print-desktop.png)](images/next-session-print-desktop.png) | **All targets, printed.** One table per workout with an empty column to write down what you did. |
| [![Goals, synthetic demo data](images/goals-desktop.png)](images/goals-desktop.png) | **Goals.** Each goal with its best measured set, current level, remaining difference and stagnation state; reached and abandoned goals apart. |
| [![A goal, synthetic demo data](images/goal-desktop.png)](images/goal-desktop.png) | **A goal.** Required and observed pace, a chart with the no-change, recent-pace and required-pace lines and the past forecast error, and the evidence behind each forecast. A single outside the current repetition range says how much the conversion can shift the remaining difference. |
| [![What changes with a training profile, synthetic demo data](images/training-profile-desktop.png)](images/training-profile-desktop.png) | **Training profile, in Settings.** Hybrid, Strength, Hypertrophy or Maintenance as starting values for proposals, targets and the muscle map. Before you use one, AST shows what it would change and what stays. Your own values always go first. |

The same pages on a phone-sized screen (*synthetic demo data*):

<p>
  <img src="images/dashboard-mobile.png" alt="Dashboard on a narrow screen, synthetic demo data" width="200">
  <img src="images/workout-screen-mobile.png" alt="Workout screen at phone size, synthetic demo data" width="200">
  <img src="images/workout-editor-mobile.png" alt="Workout editor on a narrow screen, synthetic demo data" width="200">
  <img src="images/history-mobile.png" alt="Training history on a narrow screen, synthetic demo data" width="200">
  <img src="images/notebook-import-mobile.png" alt="Notebook import on a narrow screen, synthetic text" width="200">
  <img src="images/records-mobile.png" alt="Personal records on a narrow screen, synthetic demo data" width="200">
  <img src="images/strength-chart-mobile.png" alt="Strength chart on a narrow screen, synthetic demo data" width="200">
  <img src="images/muscle-volume-mobile.png" alt="Muscle volume on a narrow screen, synthetic demo data" width="200">
  <img src="images/muscle-map-mobile.png" alt="Muscle map on a narrow screen, synthetic demo data" width="200">
  <img src="images/period-comparison-mobile.png" alt="Period comparison on a narrow screen, synthetic demo data" width="200">
  <img src="images/next-workout-mobile.png" alt="Next workout on a narrow screen, synthetic demo data" width="200">
  <img src="images/next-session-mobile.png" alt="All targets on a narrow screen, synthetic demo data" width="200">
  <img src="images/goals-mobile.png" alt="Goals on a narrow screen, synthetic demo data" width="200">
  <img src="images/goal-mobile.png" alt="A goal on a narrow screen, synthetic demo data" width="200">
</p>
