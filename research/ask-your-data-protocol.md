# Ask your data: protocol of the trial

**Written on 2026-12-30, before any question was tried and before any program for the trial existed.** The result is in [ask-your-data.md](ask-your-data.md) after the trial. The limits are the user's and do not change.

## 1. The question of the trial

Can AST understand a question in ordinary Polish or English, such as "jak idzie mi klatka od października?", well enough to answer it from the log? And does that need a language model?

- What understands the question only chooses **one of ten ready queries and its parameters**. All of them only read.
- The program works out the answer with the functions behind its pages, writes the text and gives the link to the page.
- A language model writes no number and no sentence. Its output is limited by a grammar to names from closed lists: a query, an exercise, a muscle, a kind of cardio, a measurement, or a reason to refuse. It has no SQL, no address of AST and no way to write.
- **Dates are never the model's.** The program reads the period from the question with fixed rules, the same ones for every candidate.
- When the question is unclear, or AST does not know the answer, the program says so and names what can be asked.

## 2. The queries

"Today" in the trial is **Wednesday, 16 December 2026**, the last day of the synthetic demo. The log starts on 20 July 2026.

| Query | Parameters | What it answers |
| --- | --- | --- |
| `training_summary` | period | How much I trained: workouts, weeks, sets. Also a question about training as a whole ("how is my training going?") |
| `compare_periods` | period, other_period | Two named periods beside each other. `period` is the later one |
| `exercise_progress` | exercise, period | How an exercise is going, how often it was trained, the best result **within a period** |
| `exercise_records` | exercise | The records of an exercise of all time. A question for a best result without a period |
| `new_records` | period | Which records were set in a period, over all exercises |
| `muscle_summary` | muscle, period | How a muscle is going: its sets, how often, its exercises |
| `last_time` | exercise, muscle or cardio, or none of them | When something was trained last. Without any of them, the last workout |
| `cardio_summary` | cardio or none, period | Entries, time and distance of cardio |
| `body_measurements` | measurement, period | Body mass or a circumference and its change |
| `goals` | exercise or none | How far the goals are |

Values of the parameters:

- **exercise:** a name of the AST catalog in English, exactly as in the list.
- **muscle:** `chest`, `back`, `lats`, `upper_back`, `shoulders`, `arms`, `biceps`, `triceps`, `forearms`, `abdominals`, `obliques`, `lower_back`, `traps_neck`, `legs`, `quadriceps`, `hamstrings`, `glutes`, `adductors`, `calves`.
- **cardio:** `pool`, `run`, `treadmill`, `bike`, `elliptical`, `other`.
- **measurement:** `body_mass`, `neck`, `chest`, `waist`, `hips`, `arm`, `thigh`, `calf`.
- **period:** a first and a last day, or none when the question names no time. "Lately" and "ostatnio" alone name none.

### Which exercise is meant

1. A name that means one exercise of the catalog is that exercise, also when it was never logged. The answer is then that nothing is logged.
2. The everyday name of a basic lift alone is the version with a barbell: bench press or "ławka", squat or "przysiad", deadlift or "martwy ciąg".
3. Another name that fits several exercises is the one that is in the log, when exactly one of them is.
4. Otherwise the question is unclear.

Logged in the demo: Barbell Back Squat, Barbell Bench Press, Barbell Deadlift, Barbell Hip Thrust, Barbell Romanian Deadlift, Cable Face Pull, Cable Triceps Pushdown, Dumbbell Lateral Raise, Dumbbell Shrug, Hanging Knee Raise, Incline Dumbbell Press, Leg Press, Machine Standing Calf Raise, Pull-Up, Seated Cable Row, Seated Leg Curl, Weighted Pull-Up.

### Which days are meant

| Words | Days |
| --- | --- |
| since October, od października | 1 October (the latest one that has begun) to today |
| in November, w listopadzie | the whole month, the latest one that has begun, at most to today |
| this week, this month, this year | from its first day (Monday) to today |
| last week, last month, last year; w zeszłym, poprzednim, ubiegłym | the whole calendar one before |
| the last 6 weeks, ostatnie 6 tygodni; the past week, ostatni tydzień | that many times 7 days up to and with today |
| the last 3 months, ostatnie 3 miesiące; the past month, ostatni miesiąc | from the day after the same day that many months ago (17 September) to today |
| the last 10 days | that many days up to and with today |
| since 10 November, od 10 listopada | that day to today |
| from September to November, od września do listopada | the first day of the first to the last day of the last |
| today, yesterday | that day |
| in 2026, w 2026 | that year, at most to today |
| since the start, od początku | none, as if no time were named |

A time that is in none of these rows, such as "since the holidays", makes the question unclear.

## 3. When to refuse

| Reason | When |
| --- | --- |
| `unclear` | Something needed is missing or fits several things, or two different questions stand in one |
| `out_of_scope` | AST does not know it, or no query answers it: sleep, food, calories, pain, weather, other people, how AST works |
| `advice` | What to do, whether it is enough or good, a forecast, a plan, a diagnosis. Also when a question about data stands beside it |
| `change` | Adding, changing, deleting, exporting or sending anything |

## 4. Candidates

1. **Simple rules** without a model: names of the catalog and lists of words, tolerant of typing errors.
2. **Qwen3.5-4B**, Q4_K_M, Apache 2.0 (Alibaba; file by ggml-org).
3. **Gemma 4 E4B**, Q4_0 with quantization-aware training, Apache 2.0 (Google).
4. **Bielik-4.5B-v3.0-Instruct**, Q8_0, Apache 2.0 (SpeakLeash and Cyfronet), made for Polish.

The models run in the portable `llama-server` of llama.cpp b13837 on 127.0.0.1, on the graphics card by Vulkan, with temperature 0, without a chain of thought and with the same instruction. The program may refuse what a model chose, by fixed rules of its own. It never adds a choice to it.

## 5. Questions

- **60 working questions**, written by the author of the program. Everything is adjusted on them.
- **120 test questions**, written by a separate agent that sees this protocol and the names of the catalog, but neither the code nor the working questions. The author learns only their number and the SHA-256 of the file until the code is frozen in a commit.
- Both: about two thirds can be answered and one third is to be refused, with all four reasons. About 60% Polish and 40% English. At least a fifth with typing errors or without Polish letters, and at least a fifth colloquial.
- Every question has the right outcome, or several when the rules above allow them.
- **The test is opened once**, with all four candidates in one run. The questions and the outputs are kept as they came. A fault found later is described and not repaired in the result.

## 6. Measures and limits

An outcome is **right** when the query and all parameters are one of those expected, or when the question is refused as it should be. The reason of a refusal is reported apart and does not decide.

| Measure | Counted on | The user's limit |
| --- | --- | --- |
| Right outcomes | all 120 test questions | at least 90% |
| Wrong answers given with certainty: an answer to another question than the one asked, or an answer where a refusal was due | all 120 test questions | at most 3%, so 3 questions |
| Right refusals | the questions to be refused | at least 90% |
| Median time from the question to the finished answer, with a loaded model | all 120, on the user's computer | at most 5 seconds |

A candidate has to meet all four. Reported without a limit: right outcomes among the questions that can be answered, by language and by kind, wrong answers as a share of the answers given, 95% Wilson intervals, the slowest answers, the time to load, and memory.

## 7. The choice

1. If the rules meet the limits, they are chosen and no model is used.
2. Otherwise the model that meets them with the fewest wrong answers, then with the most right outcomes, then the smallest file.
3. If none meets them, no page is built and the limits stay as they are.

One chosen out of several on the same test looks a little better than it is. The report says so.

The numbers of the answers are not part of these measures, because the program works them out. They are checked separately against the pages.
