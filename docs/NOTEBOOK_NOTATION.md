# Notebook notation

AST reads training written the way it is often written in a paper notebook. Use the notation in two places:

- **Quick entry** in the workout editor holds the sets of one exercise. The loading convention of that exercise entry applies.
- **Import notebook** in Training history takes many workouts at once: dates, exercises, sets and supersets. You choose the exercise, equipment and convention in the preview.

Both show a preview first and save nothing until you confirm. Nothing ambiguous is guessed. AST marks it with a message, and you rewrite the text or decide in the preview. An error blocks adding or importing, while a warning only informs you.

Each example below shows the text you write and what AST reads from it, one set per line. The same parser reads both. A test runs every example in this guide, so the guide and the application cannot drift apart. In the results, `RIR` is repetitions in reserve, `failure` is the muscular failure indicator, and `note` is the set note.

## Sets of one exercise

### Sets and repetitions

`WxR` is a set of W kilograms and R repetitions. Commas separate sets, and a dot is the decimal separator. `x`, `X` and `×` all work, with or without spaces.

```notation
80x8, 82.5 x 7, 85×6
```

```result
80 kg × 8
82.5 kg × 7
85 kg × 6
```

A number alone after a set gives the repetitions at the previous weight:

```notation
80x8, 75x9,9
```

```result
80 kg × 8
75 kg × 9
75 kg × 9
```

### Weights before the first x

Numbers before the first `x` of a group are weights, each done for the repetitions of the set that follows them:

```notation
70, 75x9
```

```result
70 kg × 9
75 kg × 9
```

```notation
60, 70, 80x5, 4
```

```result
60 kg × 5
70 kg × 5
80 kg × 5
80 kg × 4
```

A comma always separates sets, also without a space after it:

```notation
70,80,80 x12
```

```result
70 kg × 12
80 kg × 12
80 kg × 12
```

A comma at the end, as at the end of a notebook line, is ignored:

```notation
80x8, 7,
```

```result
80 kg × 8
80 kg × 7
```

### Groups

A semicolon or a new line starts a new group, so weights may again come before an `x`:

```notation
60, 70x10; 75, 80x8, 7
```

```result
60 kg × 10
70 kg × 10
75 kg × 8
80 kg × 8
80 kg × 7
```

```notation
60, 70x10
75, 80x8, 7
```

```result
60 kg × 10
70 kg × 10
75 kg × 8
80 kg × 8
80 kg × 7
```

Without a separator, a number after a set always means repetitions. Here 85 is read as 85 repetitions at 80 kg. The preview shows it with a warning, because more than 30 repetitions in one set is unusual. Write `80x8; 85, 90x5` to mean the weights 85 and 90.

```notation
80x8, 85, 90x5
```

```result
80 kg × 8
80 kg × 85
90 kg × 5
warning many_repetitions: 85
```

The warning does not block adding. It also catches a slip such as `20x121` for `20x12`:

```notation
20x121
```

```result
20 kg × 121
warning many_repetitions: 20x121
```

### Repeated sets

`(n)` after a set repeats it n times, from 1 to 20:

```notation
100x5(3), 4
```

```result
100 kg × 5
100 kg × 5
100 kg × 5
100 kg × 4
```

### Effort

- `(!)`: close to failure, RIR 1.
- `(X)` or `(x)`: the last attempted repetition failed. The set keeps the completed repetitions, with RIR 0 and muscular failure. The failed repetition is not counted, and the set stays a completed set.
- `rN` after a set: RIR N, from 0 to 10 in steps of 0.5.

```notation
80x8(!), 80x8(X), 80x7(x), 80x8 r2, 80x8r1.5
```

```result
80 kg × 8 · RIR 1
80 kg × 8 · RIR 0 · failure
80 kg × 7 · RIR 0 · failure
80 kg × 8 · RIR 2
80 kg × 8 · RIR 1.5
```

A set without an effort mark has no RIR. It is unknown, never 0.

### Half repetitions

A half repetition is rounded down, and the written value goes into the set note:

```notation
80x8.5, 7.5
```

```result
80 kg × 8 · note "8.5 reps"
80 kg × 7 · note "7.5 reps"
```

### Notes

Any other text in parentheses is a set note. Only exactly `(!)`, `(X)` and `(x)` are effort marks, so text with `!` or `X` next to other characters is a note.

```notation
80x8(pause), 100x3(BARK!), 90x5(ZA DUŻO!) r1, 80x8.5(slow)(belt)
```

```result
80 kg × 8 · note "pause"
100 kg × 3 · note "BARK!"
90 kg × 5 · RIR 1 · note "ZA DUŻO!"
80 kg × 8 · note "8.5 reps; slow; belt"
```

### Bodyweight, added load and assistance

The loading convention decides what a number means.

With **bodyweight**, numbers are repetitions and no weight is recorded. `x12` also works.

```notation convention=bodyweight
12, 10, 8.5
```

```result
bodyweight × 12
bodyweight × 10
bodyweight × 8 · note "8.5 reps"
```

```notation convention=bodyweight
x12, 10
```

```result
bodyweight × 12
bodyweight × 10
```

With **assistance**, the weight is the assistance. `+N` also means N kg of assistance.

```notation convention=assistance
+14 x 8, 9; 20x10
```

```result
14 kg × 8
14 kg × 9
20 kg × 10
```

With **added**, the weight is the added load:

```notation convention=added
10x8, 7
```

```result
10 kg × 8
10 kg × 7
```

### Reported, never guessed

Each of these is an error. AST names the problem, and nothing is added until you rewrite the text.

A count together with an effort mark could mean every set or only the last. Write the sets separately, for example `80x8(2), 8(!)`.

```notation
80x8(3)(!)
```

```result
error count_with_effort: 80x8(3)(!)
```

Marks that contradict each other or repeat:

```notation
80x8(!)(X)
```

```result
error conflicting_marks: 80x8(!)(X)
```

Three factors, where the order of sets and repetitions is unknown. Use `80x8(3)`.

```notation
80x8x3
```

```result
error ambiguous_multiplication: 80x8x3
```

A number, a comma and a single digit followed by `x` could be a decimal comma. This is the only form of comma that is reported. Write `72.5x8` for 72.5 kg, or `72, 5x8` with a space for the weights 72 and 5.

```notation
72,5x8
```

```result
error ambiguous_decimal_comma: 72,5x8
```

```notation
72, 5x8
```

```result
72 kg × 8
5 kg × 8
```

Two digits after the comma are a weight, so `70,75x9` is the weights 70 and 75:

```notation
70,75x9
```

```result
70 kg × 9
75 kg × 9
```

Weights that no set follows:

```notation
70, 75
```

```result
error weight_without_repetitions: 70
error weight_without_repetitions: 75
```

Repetitions other than whole numbers or halves, no completed repetition, a RIR off the scale and a count outside 1–20:

```notation
80x8.3
```

```result
error invalid_repetitions: 80x8.3
```

```notation
80x0
```

```result
error zero_repetitions: 80x0
```

```notation
80x8 r11
```

```result
error invalid_rir: r11
```

```notation
80x8(0)
```

```result
error invalid_count: (0)
```

A weight or a repetition count above 1000:

```notation
80x1200
```

```result
error number_out_of_range: 80x1200
```

Text that is not part of the notation, a mark without a set, an empty entry, empty parentheses and a parenthesis that is never closed:

```notation
80 kg x 8
```

```result
error unrecognized_text: kg x 8
```

```notation
80x8, (!)
```

```result
error mark_without_set: (!)
```

```notation
80x8,,9
```

```result
error empty_entry: ,
```

```notation
80x8 ()
```

```result
error empty_parentheses: ()
```

```notation
80x8 (pause
```

```result
error unbalanced_parenthesis: (pause
```

A weight that the convention does not allow:

```notation convention=bodyweight
80x8
```

```result
error weight_for_bodyweight: 80x8
```

```notation
+14 x 8
```

```result
error plus_requires_assistance: +14 x 8
```

```notation convention=assistance
20x8, +5
```

```result
error plus_on_repetitions: +5
```

```notation
x8
```

```result
error weight_missing: x8
```

## A notebook with many workouts

**Import notebook** reads a pasted page. The results below show each workout, its exercises and their sets, followed by the warnings and errors with their line numbers. In these examples every exercise uses the convention `total` unless the example names another. In the application you choose it in the preview.

### Workouts and exercises

A line with a date `DD.MM` starts a workout. A gym name may follow the date. It becomes the default title of the workout, and the preview suggests equipment you used at that gym. Without a gym name you can choose the gym in the preview; without either, the title is "Notebook workout" with the date, and no equipment is suggested. Each exercise has its own line: a name, then its sets. A colon or a dash between them is optional.

```notebook year=2026 today=2026-12-22
12.03 City Gym
Bench press 70, 75x9, 80x8(!), 7
Squat: 100x5(3)
Romanian deadlift - 90x8, 8
```

```result
Workout 2026-03-12 · City Gym
  Bench press
    70 kg × 9
    75 kg × 9
    80 kg × 8 · RIR 1
    80 kg × 7
  Squat
    100 kg × 5
    100 kg × 5
    100 kg × 5
  Romanian deadlift
    90 kg × 8
    90 kg × 8
```

A name that contains a number must end with a colon, so that the number is not read as a set:

```notebook year=2026 today=2026-12-22
13.03
Row 2: 80x8
```

```result
Workout 2026-03-13
  Row 2
    80 kg × 8
```

### Names and sets on separate lines

A line that starts with a set belongs to the name above it. A name on its own line therefore takes the sets on the following lines. Those sets are never added to the exercise before it. Further lines of sets continue the same exercise as new groups.

```notebook year=2026 today=2026-12-22 assistance="Assissted pull up"
14.03
Lat pulldown 60x10, 9
Assissted pull up
+14 x 8, 9
Barbell row 80x8
85, 90x5
```

```result
Workout 2026-03-14
  Lat pulldown
    60 kg × 10
    60 kg × 9
  Assissted pull up
    14 kg × 8
    14 kg × 9
  Barbell row
    80 kg × 8
    85 kg × 5
    90 kg × 5
```

A line of sets whose first weight looks like a date, such as `12.5 x 10`, still continues the exercise above it. A date line has nothing after the date but a gym name.

```notebook year=2026 today=2026-12-22
12.03
Biceps curl 10x12
12.5 x 12, 10
22.5 x 8
Barbell row 80x8
```

```result
Workout 2026-03-12
  Biceps curl
    10 kg × 12
    12.5 kg × 12
    12.5 kg × 10
    22.5 kg × 8
  Barbell row
    80 kg × 8
```

A name with no sets after it is skipped with a warning. So is a line without sets, and a line with a time or a distance (`m`, `km`, `min`, `s`, `h`) but no set of the form `80x8`, unless it is [cardio](#cardio). A date with nothing left is skipped too.

```notebook year=2026 today=2026-12-22
15.03
Bench press 80x8
Face pull
Plank 60 s, 45 s
16.03
Stretching 30 min
```

```result
Workout 2026-03-15
  Bench press
    80 kg × 8
warning name_without_sets (line 3): Face pull
warning line_without_sets (line 4): Plank 60 s, 45 s
warning line_without_sets (line 6): Stretching 30 min
warning workout_without_exercises (line 5): 2026-03-16
```

### Cardio

A line that names a kind of cardio and has a time or a distance becomes a cardio entry. It stands beside the workout of its day and is no part of it. A day with only cardio is fine too.

| Kind | Words |
| --- | --- |
| Pool | `basen`, `pływanie`, `pool`, `swim`, `swimming` |
| Run | `bieg`, `bieganie`, `trucht`, `run`, `running`, `jogging` |
| Treadmill | `bieżnia`, `treadmill` |
| Bike | `rower`, `rowerek`, `bike`, `cycling`, `spinning` |
| Elliptical | `orbitrek`, `eliptyk`, `elliptical` |
| Other | `cardio`, `spacer`, `marsz`, `wioślarz`, `walk`, `hike`, `rowing machine`, `stepper`, `schody`, `skakanka`, only when the line has no other word |

| Written | Read as |
| --- | --- |
| `600m`, `1.2 km`, `1,2 km`, `5k` | The distance |
| `25 min`, `25'`, `25'30"`, `90 s`, `1 h 20 min`, `1 h 5 min 30 s`, `1h20`, `1.5 h` | The time |
| `5:20 min`, `1:05:30`, `1:20 h` | The whole time, never a pace |
| `5:20/km`, `2:05/100m`, `12 km/h` | A pace. With only a distance or only a time beside it, it gives the other one |
| Other words, and text in parentheses | The note |

```notebook year=2026 today=2026-12-22
15.03
Bench press 80x8
Treadmill 1.5 km 8:15 min
16.03
Basen 800m x30 min
17.03
Bieg poranny 6 km 5:30/km (deszcz)
```

```result
Workout 2026-03-15
  Bench press
    80 kg × 8
Cardio 2026-03-15
  treadmill · 8:15 · 1500 m
Cardio 2026-03-16
  pool · 30:00 · 800 m
Cardio 2026-03-17
  run · 33:00 · 6000 m · note "poranny; deszcz"
```

What can be read in two ways, or not at all, is a question in the preview. You answer it there, or leave the entry out:

```notebook year=2026 today=2026-12-22
15.03
Rower 20 km 1:20
Bieg 30m
Basen 20 x 25m
Basen, rower 40 min
Bieg 5 km 40 min 5:00/km
Bieg 5 m 25 min
```

```result
Cardio 2026-03-15
  bike · 20000 m · asks time_without_unit
Cardio 2026-03-15
  run · asks metres_or_minutes
Cardio 2026-03-15
  pool · asks unread_number
Cardio 2026-03-15
  unknown kind · 40:00 · note "Basen; rower" · asks kind_unclear
Cardio 2026-03-15
  run · 40:00 · 5000 m · asks pace_differs
Cardio 2026-03-15
  run · 25:00 · 5 m · asks unlikely_speed
```

A name with ordinary sets stays an exercise, whatever it is called: `Rowerek 3x20` is read like any other line of sets. Write sets and cardio on two lines: `Bench 80x8, rower 10 min` is an error, so that no set is lost. Of repeats such as `20 x 25m` only the time beside them is read. `12.5 km rower` is a distance and no date. Sleep, energy and soreness belong to a strength workout, so on a day with only cardio they are left out with a warning.

### Sleep, energy and soreness

One line below the date records how you felt: `sen 7, energia 3, zakwasy 2`, or in English `sleep 7, energy 3, soreness 2`. The values go into **Readiness and notes** of the workout, with the same scales:

| Word | Value |
| --- | --- |
| `sen`, `sleep` | Hours of sleep, 0–24, with a dot for decimals: `7.5`. `7.5h` and `7 godz.` work too |
| `energia`, `energy` | A whole number from 1 (low) to 5 (high) |
| `zakwasy`, `soreness` | A whole number from 1 (low) to 5 (high) |

Every part is optional, the order is free, and a missing part stays empty, never 0. The line can stand anywhere below the date of its workout. A colon, `=` or a dash with a space after it may follow the word.

```notebook year=2026 today=2026-12-22
19.03 City Gym
sen 7, energia 3, zakwasy 2
Bench press 80x8 r2
20.03
Sleep 7.5; soreness 1
Squat 100x5(3)
21.03
Squat 100x5
```

```result
Workout 2026-03-19 · City Gym
  sleep 7 h · energy 3 · soreness 2
  Bench press
    80 kg × 8 · RIR 2
Workout 2026-03-20
  sleep 7.5 h · soreness 1
  Squat
    100 kg × 5
    100 kg × 5
    100 kg × 5
Workout 2026-03-21
  Squat
    100 kg × 5
```

A value outside its scale, a decimal comma, a number without one of the words and a value given twice are errors:

```notebook year=2026 today=2026-12-22
22.03
sen 7,5, energia 6, stres 3
Bench press 80x8
zakwasy 2, zakwasy 3
```

```result
Workout 2026-03-22
  soreness 2
  Bench press
    80 kg × 8
error invalid_sleep (line 2): sen 7,5
error invalid_energy (line 2): energia 6
error unrecognized_readiness (line 2): stres 3
error repeated_readiness (line 4): zakwasy 3
```

A line belongs here only when it starts with one of these words, has no sets and gives one of the words a number. So an exercise can still be called `Energy`, and a line without any number is skipped with a warning, like every name without sets. Text without a number beside the values is skipped with a warning too:

```notebook year=2026 today=2026-12-22
23.03
sen dobry
Energy 80x8
24.03
sen 6h, zmęczony
Squat 80x8
```

```result
Workout 2026-03-23
  Energy
    80 kg × 8
Workout 2026-03-24
  sleep 6 h
  Squat
    80 kg × 8
warning name_without_sets (line 2): sen dobry
warning readiness_text (line 5): zmęczony
```

These values on the date line are an error (`date_line_with_readiness`), and so is a readiness line before the first date (`readiness_before_date`). Only energy alone is read as a name there, because a gym can be called "Energy 24". On a date without exercises the values are skipped with the date, also when it has cardio (`readiness_of_cardio`, a warning).

Notes in which none of these words is followed by a number are read exactly as before this line existed.

### Supersets

`Superset {` or `Superseria {`, in any case and also written `Super set` or `Super seria`, opens a superset, and `}` closes it. The brace may stand on its own line, and the closing brace may end the last exercise line. The exercises keep their order, and each gets the exercise note "Superset 1 with …", which names the other exercises of that superset.

```notebook year=2026 today=2026-12-22
17.03
Superseria {
Biceps curl 12x12, 10
Triceps pushdown 25x12(2)
}
super set
{
Lateral raise 8x15
Face pull 20x15 }
Super seria { Shrug 30x12
}
```

```result
Workout 2026-03-17
  Biceps curl · superset 1
    12 kg × 12
    12 kg × 10
  Triceps pushdown · superset 1
    25 kg × 12
    25 kg × 12
  Lateral raise · superset 2
    8 kg × 15
  Face pull · superset 2
    20 kg × 15
  Shrug · superset 3
    30 kg × 12
```

### Drop sets, sets to failure and words left out of matching

When an exercise name contains `dropset` or `drop set`, its first set is a working set and every later set is a drop set. When it contains `do odciny` (to failure), every set of that exercise has RIR 0 and muscular failure, as if each were marked `(X)`. The words `dropset`, `drop set` and `do odciny` stay in the logged name but are left out when the name is matched to the exercise catalog.

```notebook year=2026 today=2026-12-22
18.03
Lat pulldown dropset 60x10, 50x8, 40x8
Leg extension do odciny 50x12, 10
45x10(2)
```

```result
Workout 2026-03-18
  Lat pulldown dropset · matched as Lat pulldown
    60 kg × 10
    50 kg × 8 · drop
    40 kg × 8 · drop
  Leg extension do odciny · matched as Leg extension
    50 kg × 12 · RIR 0 · failure
    50 kg × 10 · RIR 0 · failure
    45 kg × 10 · RIR 0 · failure
    45 kg × 10 · RIR 0 · failure
```

A set marked `(!)` or with a RIR above 0 contradicts `do odciny` and is an error:

```notebook year=2026 today=2026-12-22
18.03
Biceps curl do odciny 20x12, 10(!)
```

```result
Workout 2026-03-18
  Biceps curl do odciny · matched as Biceps curl
    error conflicting_marks (line 2): 10(!)
```

### Dates and years

A date without a year takes the year from the import page, which defaults to the current year. In January the page offers the year before when a date would otherwise be after today. You can change the date of each workout in the preview. `DD.MM.YYYY` gives the year explicitly. Like a line with only a year, it sets the year for the dates below. A date that comes earlier in the calendar than the date before it moves to the next year, with a warning:

```notebook year=2025 today=2026-12-22
28.12
Bench press 80x8
03.01
Bench press 82.5x8
2026
05.02
Bench press 85x6
10.02.2026
Bench press 85x7
```

```result
Workout 2025-12-28
  Bench press
    80 kg × 8
Workout 2026-01-03
  Bench press
    82.5 kg × 8
Workout 2026-02-05
  Bench press
    85 kg × 6
Workout 2026-02-10
  Bench press
    85 kg × 7
warning year_rollover (line 3): 03.01
```

A date after today, a date that does not exist and a date line with sets are errors:

```notebook year=2026 today=2026-12-22
12.03 Bench press 80x8
31.02
Bench press 80x8
24.12
Bench press 80x8
```

```result
Workout invalid date
  Bench press
    80 kg × 8
Workout 2026-12-24
  Bench press
    80 kg × 8
error date_line_with_sets (line 1): 12.03 Bench press 80x8
warning workout_without_exercises (line 1): 2026-03-12
error invalid_date (line 2): 31.02
error future_date (line 4): 24.12
```

### Structure errors

An exercise before the first date, sets with no name above them, and braces that do not pair up are errors:

```notebook year=2026 today=2026-12-22
Bench press 80x8
19.03
85x5
}
Superset
Curl 12x12
Superset {
Curl 12x12
Superset {
Pushdown 25x12
```

```result
Workout 2026-03-19
  Curl
    12 kg × 12
  Curl · superset 1
    12 kg × 12
  Pushdown · superset 1
    25 kg × 12
error exercise_before_date (line 1): Bench press 80x8
error sets_without_exercise (line 3): 85x5
error stray_brace (line 4): }
error superset_without_brace (line 5): Superset
error nested_superset (line 9): {
error unclosed_superset (line 7): {
```

Sets glued to a name, with no space or colon between them, would be lost, so they are an error. The exercise and the lines of sets below it are skipped until you rewrite the line. A `{` before sets outside a superset is reported, and the sets after it are still read for the exercise above:

```notebook year=2026 today=2026-12-22
21.03
Bench-80x8
85x5
Barbell row
{70x5, 75x5
}
```

```result
Workout 2026-03-21
  Barbell row
    70 kg × 5
    75 kg × 5
error sets_in_name (line 2): Bench-80x8
error stray_brace (line 5): {
error stray_brace (line 6): }
```

Errors in the sets of an exercise are listed under it, with their line:

```notebook year=2026 today=2026-12-22
20.03
Bench press 80x8
72,5x8
```

```result
Workout 2026-03-20
  Bench press
    error ambiguous_decimal_comma (line 3): 72,5x8
```

## In the import preview

These steps happen after the text is read. The [user guide](USER_GUIDE.md#5-import-pages-of-a-paper-notebook) shows them on the page:

- **Names:** each name is matched to the catalog. A name is *recognized* when it equals an exercise name, a catalog alias or one of your remembered names. It is *uncertain* when it only resembles one, and *unrecognized* otherwise. Uncertain and unrecognized names need your choice: a suggested exercise, one found by searching the catalog, or a new provisional exercise. With **Remember**, ticked by default after a choice, the name is recognized in your next import (marked *Remembered*). Remembered names belong to you only and do not change the shared catalog.
- **Equipment and convention:** check them for each exercise and gym. The gym is on the date line or chosen in the preview. If you always used the same equipment for the exercise there, AST suggests it, unless you did the exercise without equipment since. If you used several, it asks and the import waits. If your choice starts a separate comparison group, the preview says so. Without a gym it suggests nothing. It never converts loads with a mechanical ratio.
- **Uncertain names:** a name is offered a catalog exercise only when the two are clearly similar.
- **Errors that depend on the convention**, such as a weight without repetitions, are shown once the name is resolved, because the convention follows the chosen exercise.
- **Duplicates:** a workout with the same date and the same exercises, weights and repetitions as one you already have, or as another in the same text, is not imported unless you tick it. RIR, notes and sleep, energy and soreness are not compared, so pasting a workout again does not add them: use **Edit** in **History**. A different workout on a date that already has one is imported, with a notice.
- **Import:** all included workouts are saved as completed workouts in one transaction, or nothing is saved. Each gets the note "Imported from a notebook." If working sets have no RIR, the message after the import adds one line with their number.

## Quick reference

| Write | Meaning |
| --- | --- |
| `80x8` | 80 kg × 8 |
| `80x8, 7` | then 7 repetitions at 80 kg |
| `70, 75x9` or `70,75x9` | 70 kg × 9 and 75 kg × 9 |
| `72,5x8` | ambiguous: write `72.5x8` or `72, 5x8` |
| `;` or a new line | a new group: weights may again come first |
| `(3)` | three identical sets |
| `(!)` | RIR 1 |
| `(X)` / `(x)` | RIR 0, muscular failure, completed repetitions only |
| `r2` | RIR 2 |
| `8.5` repetitions | 8, with "8.5 reps" in the note |
| `(text)` | set note |
| `+14` | 14 kg of assistance (convention assistance) |
| `DD.MM gym` | a new workout (import) |
| `sen 7, energia 3, zakwasy 2` or `sleep 7, energy 3, soreness 2` | hours of sleep, energy 1–5 and soreness 1–5 of the workout (import) |
| `Superset {` … `}` | a superset (import) |
| `dropset` in a name | later sets are drop sets (import) |
| `do odciny` in a name | every set RIR 0 with muscular failure (import) |
