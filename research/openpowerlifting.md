# How strength changes, and whether the last pace goes on

A study of 8,313 powerlifters who were kept apart for the test. It was made for one rule of AST: when may a goal show "recent pace continues"? The [protocol](openpowerlifting-protocol.md) and its limits were committed before the first result.

## Answers

1. **Strength rises fastest at the start.** Within the same person the total grows by 7.1% a year from a start in the first year after the first meet, and by 0.6% after eight years.
2. **No forecast met the limit for "better".** Machine learning saved about 15% of the error of "no change", more than the 10% that were asked for, but it was much more than 5% too high too often. The other models saved less or nothing.
3. **The last pace of a person was never the better forecast,** in none of 23 groups. Its error was 10%, 32% and 60% larger than that of "no change" at 3, 6 and 12 months.

**What this cannot say.** These are competitors, and each number is one maximal attempt on one day. The study does not test AST's rules for sets of 8–10 repetitions, and it shows no causes: not why somebody got stronger, nor what training would do.

## Data and method

All results come from [OpenPowerlifting](https://www.openpowerlifting.org) (public domain, version 2026-12-26). Of 1,028,318 people, 440,965 have a full meet without supporting equipment (Raw), and 327,047 remain after removing disqualifications, unknown ages and names that seem to belong to two people. The outcome is the total: the best squat, bench press and deadlift together.

A forecast starts at a meet with at least three results in the last two years, over half a year or more, and aims at the person's next meet. The models learned from 70% of the people before 2023. The test has the other 30%, from 2023 on: 19,239 forecasts. It was opened once, with committed code. Everyone counts the same, however often they compete, and the uncertainty comes from drawing people, not results.

**Better** means, against "no change": an error at least 10% lower, surely above zero, and at most 2 points more forecasts that are over 5% too high.

## 1. The pace of change

![Pace of change by experience, age, level and sex](openpowerlifting/pace.png)

*Change within the same person, with 95% intervals; 21,829 test people, 45,988 pairs of meets.*

- **The same people over four years** (2,457 with a meet near each anniversary) stood 11.0%, 17.7%, 21.8% and 24.2% above their first total. So the slowing is not only a change of who is left.
- **Level** is read from the meet before. Read from the meet where the change starts, the gap between the lowest and highest third grows from 2.6 to 4.2 points, because a lucky day is followed by an ordinary one.
- **Body weight** grows too, by 1.3% a year. Strength for body weight (Dots) grows by 3.9%, the total by 4.6%.
- **Women and men** hardly differ in the test (4.7% and 4.6%). In the working part women were faster (5.8% and 4.5%), so this is not firm.

## 2. Which forecast works

Mean error in percent of the result; in brackets the error saved against "no change" with its 95% interval.

| Forecast | 3 months | 6 months | 12 months | Over 5% too high, % of forecasts (3 / 6 / 12) |
| --- | --- | --- | --- | --- |
| No change | 4.2 | 4.2 | 5.3 | 5.8 / 6.4 / 8.8 |
| Last pace | 4.6 (−10%; −14% to −7%) | 5.6 (−32%; −36% to −28%) | 8.4 (−60%; −66% to −54%) | 16.9 / 27.8 / 43.0 |
| Mean pace of similar people | 4.0 (+5%; +4% to +5%) | 3.9 (+9%; +8% to +10%) | 4.8 (+9%; +7% to +11%) | 7.1 / 9.2 / 15.6 |
| Blend of both | 4.0 (+3%; +1% to +5%) | 3.9 (+8%; +6% to +9%) | 4.8 (+9%; +7% to +11%) | 5.6 / 8.2 / 15.8 |
| Machine learning (trees) | 3.6 (+15%; +12% to +17%) | 3.6 (+15%; +13% to +16%) | 4.5 (+15%; +13% to +17%) | 10.0 / 11.1 / 14.9 |

![Error saved by each forecast](openpowerlifting/errors.png)

- **"No change" is hard to beat:** most of the difference between two meets is noise: about 79% of its spread at 3 months and 43% at 12, by the model behind the blend.
- **Machine learning fails the third condition.** It is over 5% too high 4.3, 4.7 and 6.1 points more often. "No change" expects no gain, so it is rarely too high; any forecast that expects one pays for it. The limit was set beforehand and stays.
- **The 80% intervals** hold 81–84% of the results. A little too wide, over 83%: last pace at 6 months (83.2%), mean pace of similar people at 6 months (83.5%), machine learning at 6 months (83.6%), mean pace of similar people at 12 months (83.1%) and machine learning at 12 months (83.4%). For the trees at 6 months the interval runs from −5.6% to +4.8% around the forecast. It is not the same for everybody: it holds 76% in the lowest third of strength and 87% in the highest (blend).

![Coverage of the intervals and overestimates](openpowerlifting/intervals.png)

## 3. When the last pace is better

![The pace that followed, by the last pace](openpowerlifting/regression.png)

After a pace of about 12% a year came 2.9%, after 18% came 4.7%. A fast pace is partly luck, and luck does not repeat: regression to the mean.

![The last pace against simple forecasts in each group](openpowerlifting/groups.png)

*Error saved against the better of "no change" and the median of the last three results, the two references of AST. The best group, a pace under 5% a year, is level with "no change" (+2%, 0% and −4%): such a forecast hardly differs from it.*

**More evidence did not help.** With five or more results, or a pace of twice its error, the last pace did no better. The same holds for the people in whose own past it had won by 10%, which is how AST's gate decides: −16%, −30% and −56% (474 people at 6 months).

## Would other choices change this?

![The main result under other choices](openpowerlifting/choices.png)

In 20 other versions, such as each lift alone, body weight held steady or suits instead of Raw:

- **Firm:** the last pace is worse (−9% to −78%). The one exception is suits at 3 months, with 172 people and no sure difference.
- **Firm for Raw:** the trees save 10–22% and are too high too often. With suits they save +17%, +9% and +9%.
- **Not firm:** the mean pace passes 10% in 3 versions, and all three conditions in one: at 3 months, when only meets with 7 of 9 good attempts count. Nobody knows that beforehand. The gain of the blend at 3 months disappears in 10 versions.

Checks:

- **Leaks:** none found. Cutting each history at its origin changed no input, and trees trained on shuffled results did not beat a constant (0% at 6 months).
- **People who disappear:** 26% had no later result within 16 months, 31% of the lowest third and 20% of the highest. Weighting for this changes no label in the test.
- **Failed attempts:** 1.7% were disqualified, mostly without a total, before their next result. They are missing here.

## What did not work

- **The blend was expected to win** and does not beat the plain mean pace. In this form, the own past of a person added nothing to the average of similar people.
- **The pace between the last two results** is useless: meets a few days apart give absurd numbers.
- **One leak check was asked wrongly** at first; see the changes in the protocol.

## Limits

People choose their meets and stop when it goes badly. Shared names and wrong ages cannot all be found. Experience counts from the first recorded meet, not from the first training. Three results in two years are far fewer than the sets in a training log.

## A proposal for AST, not built

- **Keep the gate** for "recent pace continues", and do not loosen it. A win in one's own past did not carry over here.
- **Try a damped pace** in AST's own [forecast replay](forecast-replay.md): about a fifth of the last pace instead of all of it. Only a win there would justify a change, because a training log differs from meets.

## Run it again

One command gives every number and chart; [README](README.md) has the setup.

```powershell
.\.ast-local\research-venv\Scripts\python.exe research\opl_study.py --open-test
```

Data from the OpenPowerlifting project, https://www.openpowerlifting.org; a copy can be downloaded at https://openpowerlifting.gitlab.io/opl-csv/. Archive SHA-256 `b42cf1ce8046…`, code `7cd39ae`.
