# Own plan as text

A plan can be pasted in **My plan** instead of being filled in. The preview shows how every line was read, and nothing is saved before you confirm it. A saved plan can also be copied as text, and that text reads back as the same plan.

Every example on this page is a test.

## The whole plan

```plan
Plan: Three days
Order: A, B, C

A: Bench day
Barbell Bench Press 4x5-8 target 100
Seated Cable Row 3x8-12
shoulders 3x10-15

B: Leg day
Barbell Back Squat 4x5-8
calves 3x10

C:
Pull-Up 3x6-12
Seated Dumbbell Shoulder Press 3x8-12 start 14
```

```result
Three days: A, B, C
A Bench day
  Barbell Bench Press | 4 × 5–8 | target 100
  Seated Cable Row | 3 × 8–12
  any exercise for shoulders | 3 × 10–15
B Leg day
  Barbell Back Squat | 4 × 5–8
  any exercise for calves | 3 × 8–10
C
  Pull-Up | 3 × 6–12
  Seated Dumbbell Shoulder Press | 3 × 8–12 | start 14
```

- `Plan:` is the name. Without it you name the plan in the form.
- `Order:` is the order of the modules. Without it they follow as written. It starts again at its end, and a module can come twice: `A, B, A, C`.
- A module starts with a letter and a colon. A name after it is optional.
- Every other line is one exercise or one muscle.

The same in Polish, without an order:

```plan
Plan: Cały tydzień
Trening A:
1. Barbell Back Squat 3x5-8
2. plecy 3x8-12
Trening B:
- tył uda 3x6-10
- brzuch 3x12-20
```

```result
Cały tydzień: A, B
A
  Barbell Back Squat | 3 × 5–8
  any exercise for back | 3 × 8–12
B
  any exercise for hamstrings | 3 × 6–10
  any exercise for abdominals | 3 × 12–20
```

Numbers and dashes at the beginning of a line are left out. `Kolejność:` means `Order:`, `cel` means `target`, and `do` before a date means `by`.

## One line

| Text | Meaning |
| --- | --- |
| `4x5-8` | 4 sets of 5 to 8 repetitions |
| `3x10` | 3 sets of **8 to 10**. Progression needs a range, so one number means that number and two below it |
| `3x` | 3 sets, with your usual range |
| `5-8` | 5 to 8 repetitions, with your usual number of sets |
| nothing | Both are left to AST |
| `target 100` | The load you want to reach, for the lower end of the range. More than 0, except for added weight and assistance. AST shows the steps to it; it does not change what is proposed |
| `target 100 by 2027-03-31` | The same with the day by which you want it. AST then compares your recent pace with the one you need. `by 31.03.2027` works too, with the day first |
| `start 14` | The load for your first session with this exercise. It is used only until there is a result |

Loads are kilograms and mean what you usually log for the exercise, so the load per hand for most dumbbell exercises.

```plan
A:
Barbell Bench Press
Seated Cable Row 3x
Barbell Back Squat 5-8
Barbell Romanian Deadlift 3 x 10, target 120 kg by 31.03.2027, start 72,5
```

```result
no name: A
A
  Barbell Bench Press
  Seated Cable Row | 3 ×
  Barbell Back Squat | 5–8
  Barbell Romanian Deadlift | 3 × 8–10 | target 120 by 2027-03-31 | start 72.5
```

**The first number is sets.** In the notes of your workouts it is the load. A plan therefore refuses `80x8`:

```plan
A:
Barbell Bench Press 80x8
Seated Cable Row 70 kg 3x8-12
Barbell Back Squat 4x8-5
Barbell Romanian Deadlift 3x8-10 by 2027-03-31
shoulders 3x10 target 40
```

```result
line 2: load_first (80x8)
line 3: load_without_word (70 kg)
line 4: range_order (4x8-5)
line 5: date_without_target (by 2027-03-31)
line 6: load_for_muscle (shoulders)
```

## Names

Names are matched as in your notes: first the names you had AST remember, then the library. If a name fits several exercises, the preview asks which one you mean.

A name in quotation marks is taken as it stands. You need them only when the name of an exercise looks like something else:

```plan
A:
"Squat 5x5" 3x5-8
"Back" 3x8-12
```

```result
no name: A
A
  Squat 5x5 | 3 × 5–8
  Back | 3 × 8–12
```

## Muscles

A muscle leaves the exercise to AST. The word must be the whole name, so "Shoulder Press" stays an exercise.

| Muscle | Words |
| --- | --- |
| Chest | chest, pecs, klatka, klatka piersiowa, klata |
| Back | back, plecy |
| Lats | lats, najszerszy, najszerszy grzbietu, najszersze |
| Upper back | upper back, middle back, góra pleców, górne plecy, środek pleców |
| Shoulders | shoulders, delts, deltoids, barki, naramienne |
| Arms | arms, ramiona, ręce |
| Biceps | biceps, bicepsy |
| Triceps | triceps, tricepsy |
| Forearms | forearms, przedramiona |
| Abdominals | abs, abdominals, core, brzuch |
| Obliques | obliques, skośne, skośne brzucha |
| Lower back | lower back, dół pleców, dolne plecy, lędźwie, prostowniki, prostowniki grzbietu |
| Traps and neck | traps, traps and neck, neck, kaptury, czworoboczne, kark |
| Legs | legs, nogi |
| Quadriceps | quads, quadriceps, czworogłowe, przód uda |
| Hamstrings | hamstrings, dwugłowe uda, tył uda |
| Glutes | glutes, pośladki |
| Adductors | adductors, przywodziciele |
| Calves | calves, łydki |

## Limits

A plan has up to 10 modules, 12 lines in a module and 14 places in the order. A line has 1 to 10 sets, 1 to 20 repetitions and loads up to 1000 kg.
