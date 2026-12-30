# How strength changes, and whether the last pace goes on

A test on 8,313 powerlifters, made for one rule of AST: when may a goal show "recent pace continues"? The [protocol](openpowerlifting-protocol.md) and its limits were committed before the first result.

## Answers

1. **Strength rises fastest at the start.** Within the same person the total grows by 7.1% a year in the first year after the first meet and by 0.6% after eight years. With age, level and sex held equal it is 4.7% and 1.7%.
2. **No forecast met the limit for "better".** Machine learning saved about 15% of the error of "no change", more than the 10% asked for, but was over 5% too high more often than allowed.
3. **The last pace of a person never met the limit,** in no group out of 23. For everybody together its error was 10%, 32% and 60% larger than that of "no change" at 3, 6 and 12 months.

**What this cannot say.** These are competitors, and each number is one maximal attempt on one day. The study does not test AST's rules for sets of 8–10 repetitions, and it shows no causes: not why somebody got stronger.

## Data and method

All results come from [OpenPowerlifting](https://www.openpowerlifting.org) (public domain, version 2026-12-26). Of 1,028,318 people, 440,965 have a full meet without supporting equipment (Raw). 327,047 remain: since 2012, aged 14 or more, not disqualified, of known age, and without names that seem to belong to two people. The outcome is the total: the best squat, bench press and deadlift together.

A forecast starts at a meet with at least three results in the last two years, over half a year or more, and aims at the person's next meet. The models learned from 70% of the people before 2023. The test has the other 30%, from 2023 on: 19,239 forecasts. It was opened once, with committed code. Everyone counts the same; uncertainty comes from drawing people, not results.

**Better** means, against "no change": an error at least 10% lower, surely above zero, and at most 2 points more forecasts that are over 5% too high.

## 1. The pace of change

![Pace of change by experience, age, level and sex](openpowerlifting/pace.png)

*Change within the same person, each factor alone, with 95% intervals; 21,829 test people, 45,988 pairs of meets.*

- **The same people over four years** (2,457 with a meet near each anniversary) stood 11.0%, 17.7%, 21.8% and 24.2% above their first total. So the slowing is not only a change of who is left.
- **Level** is read from the meet before. Read from the meet where the change starts, the gap between the lowest and highest third grows from 2.6 to 4.2 points, because a lucky day is followed by an ordinary one.
- **Body weight** grows by 1.3% a year, strength for body weight (Dots) by 3.9%, the total by 4.6%.
- **Women and men** hardly differ in the test (4.7% and 4.6%), but did in the working part (5.8% and 4.5%): not firm.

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

- **"No change" is hard to beat,** because much of the difference between two meets is noise: about 79% of its spread at 3 months and 43% at 12 (estimated by the blend on the working part).
- **Machine learning fails the third condition:** it is over 5% too high 4.3, 4.7 and 6.1 points more often, where 2 are allowed. "No change" expects no gain, so it is rarely too high. The limit was set beforehand and stays.
- **The 80% intervals** hold 81–84% of the results; 5 of 15 are slightly too wide (over 83%). They do not fit everybody equally: that of the blend holds 76% in the lowest third of strength and 87% in the highest.

![Coverage of the intervals and overestimates](openpowerlifting/intervals.png)

## 3. When the last pace is better

![The pace that followed, by the last pace](openpowerlifting/regression.png)

After a pace of about 12% a year came 2.9%, after 18% came 4.7%. A fast pace is partly luck, which does not repeat: regression to the mean. The jump after a fall comes largely from single odd meets; without changes over 25% it is 8.6%.

**What went on was mostly the average gain.** A constant gain of 3.3% a year for everybody saves +4%, +7% and +4%; a share of the last pace (0.26) saves +2%, +5% and +5%. With both, the share falls to 0.06. This was added after the test.

![The last pace against simple forecasts in each group](openpowerlifting/groups.png)

*Error saved against the better of "no change" and the median of the last three results. Open points: fewer than 300 people, too few to count.*

**More evidence did not help:** not five or more results, not a pace of twice its error, and not a win in the person's own earlier forecasts (−30% at 6 months, 474 people). That is a much weaker gate than AST's, which asks for 20 forecasts instead of 3.

## Would other choices change this?

![The main result under other choices](openpowerlifting/choices.png)

In 20 other versions, such as each lift alone or suits instead of Raw:

- **Firm:** the last pace is worse (−9% to −78%). The one exception is suits at 3 months, with 172 people and no sure difference.
- **Nearly firm:** for Raw the trees save 10–22% and are too high too often. In the working part 3 cases of a single lift fall just below 10%. With suits they met all three conditions at 3 months and fell below 10% later.
- **Not firm:** the mean pace passes 10% in 3 versions, and all three conditions in one: at 3 months, when only meets with 7 of 9 good attempts count. Nobody knows that beforehand. The gain of the blend at 3 months disappears in 10.

Checks:

- **Leaks:** none found. Cutting each history at its origin changed no input, and trees trained on shuffled results did not beat a constant.
- **People who disappear:** 26% had no later result within 16 months, 31% of the lowest third and 20% of the highest. Weighting for this changes no label in the test.
- **Failed attempts:** 1.7% were disqualified before their next result. Those meets are missing here.

## What did not work

- **The blend was expected to win** and does not beat the plain mean pace. The trees did gain from a person's own past: when those inputs are shuffled, their error grows by 4% and 7%.
- **The pace between the last two results** is useless: meets a few days apart give absurd numbers.
- **The first report proposed "a fifth of the last pace".** The independent check showed that this is the average gain in disguise.

## Limits

People choose their meets and stop when it goes badly. Shared names and wrong ages cannot all be found. Experience counts from the first recorded meet. With three results the error of a pace is itself uncertain. The intervals leave out the uncertainty of the training.

## For AST

**No change of the rule for goals.** Nothing here speaks for showing "recent pace continues" more often. If a damped pace is ever tried in the [forecast replay](forecast-replay.md), it has to beat a constant gain too.

## Review and repetition

An independent agent computed the main numbers from the archive with its own code: the errors saved agree within half a point. It found no leak and no wrong number, but five misleading sentences or omissions, now corrected. The test was then computed again with the constant gain added; no earlier number changed ([list of changes](openpowerlifting-protocol.md#changes)). [README](README.md) has the setup for the one command:

```powershell
.\.ast-local\research-venv\Scripts\python.exe research\opl_study.py --open-test
```

This page uses data from the OpenPowerlifting project, https://www.openpowerlifting.org. You may download a copy of the data at https://data.openpowerlifting.org. The data are in the public domain. Archive SHA-256 `b42cf1ce8046…`, code `d778514`.
