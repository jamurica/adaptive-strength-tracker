"""The text of openpowerlifting.md. Every number comes from results.json."""

from pathlib import Path

MODELS = {
    "no_change": "No change",
    "last_pace": "Last pace",
    "mean_pace": "Mean pace of similar people",
    "blend": "Blend of both",
    "trees": "Machine learning (trees)",
}
MONTHS = {"3": "3 months", "6": "6 months", "12": "12 months"}


def minus(text: str) -> str:
    return text.replace("-", "−")


def one(value: float) -> str:
    return minus(f"{value:.1f}")


def whole(value: float) -> str:
    """A saved share of the error in whole percent, with its sign."""
    text = f"{100 * value:+.0f}%"
    return "0%" if text in ("+0%", "-0%") else minus(text)


def listed(values: list[str]) -> str:
    return ", ".join(values[:-1]) + " and " + values[-1]


def changed(results: dict, name: str, part: str = "test") -> dict[str, list[str]]:
    """The alternative choices with another label than the main analysis, for each new label."""
    main, found = results[part]["question_2"], {}
    for choice, judged in results[part]["choices"].items():
        for key, item in judged.items():
            label = item["models"][name]["label"]
            if label != main[key]["models"][name]["label"]:
                found.setdefault(label, []).append(f"{choice} ({key})")
    return found


def bands(found: list[dict]) -> dict[str, dict]:
    return {item["band"]: item for item in found}


def write(results: dict, target: Path) -> None:
    test, work, steps = results["test"], results["work"], results["steps"]["raw"]
    pace, judged, third = test["question_1"], test["question_2"], test["question_3"]
    model = {key: judged[key]["models"] for key in MONTHS}
    forecasts = sum(judged[key]["forecasts"] for key in MONTHS)
    groups = test["covered_by_group"]["blend"]
    people = groups["men"]["people"] + groups["women"]["people"]
    alone = {name: bands(found) for name, found in pace["alone"].items()}
    stay = pace["same_people"]["4"]
    overall = {name: found["pace"] for name, found in pace["overall"].items()}
    after = {item["from"]: item for item in third["after_the_last_pace"]}
    everyone, gate = (
        third["groups"]["Everyone"],
        third["groups"]["Own earlier forecasts: the last pace won"],
    )
    noise = work["noise"]
    gone, gone_level = test["disappear"], test["disappear"]["by_level"]
    choices = test["choices"]
    raw_range = [
        found[key]["models"]["trees"]["skill"]
        for name, found in choices.items()
        for key in found
        if "Single-ply" not in name
    ]
    last_range = [
        found[key]["models"]["last_pace"]["skill"] for found in choices.values() for key in found
    ]
    passed = [
        name
        for name in third["groups"]
        for key in MONTHS
        if third["groups"][name].get(key, {}).get("passes")
        and work["question_3"]["groups"][name].get(key, {}).get("passes")
    ]
    outside = [
        model[key][name]["covered"]
        for key in MONTHS
        for name in MODELS
        if not model[key][name]["accurate"]
    ]
    assert min(outside) > 83, "an interval is too narrow: the text of question 2 no longer holds"
    adjusted = {name: bands(found) for name, found in pace["together"].items()}
    plain, calm = test["plain_gains"], third["after_the_last_pace_without_changes_over_25"][0]
    use = list(work["trees_use"].values())
    assert not passed, "a group passed: the text of question 3 no longer holds"
    assert all(model[key]["trees"]["label"].startswith("better, but") for key in MONTHS)

    # The sentences on what is firm are written for these changes of labels.
    other = {name: changed(results, name) for name in MODELS if name != "no_change"}
    suits = "Single-ply suits instead of Raw"
    assert other["last_pace"] == {"no difference": [f"{suits} (3)"]}
    assert other["trees"] == {
        "better": [f"{suits} (3)"],
        "real but small": [f"{suits} (6)", f"{suits} (12)"],
    }
    assert other["mean_pace"]["better"] == ["7 of 9 good attempts (3)"]
    unsure = [text for text in other["blend"]["no difference"] if text.endswith("(3)")]

    def cell(key: str, name: str) -> str:
        item = model[key][name]
        text = f"{one(item['error'])}"
        if name != "no_change":
            low, high = item["skill_95"]
            text += f" ({whole(item['skill'])}; {whole(low)} to {whole(high)})"
        return text

    table = "\n".join(
        f"| {title} | "
        + " | ".join(cell(key, name) for key in MONTHS)
        + " | "
        + " / ".join(one(model[key][name]["too_high"]) for key in MONTHS)
        + " |"
        for name, title in MODELS.items()
    )
    lifts = [
        text for text in changed(results, "trees", "work")["real but small"] if "alone" in text
    ]

    def saved(name: str) -> str:
        return listed([whole(plain[name]["skill"][key]) for key in MONTHS])

    text = f"""# How strength changes, and whether the last pace goes on

A study of {people:,} powerlifters who were kept apart for the test. It was made for one rule of AST: when may a goal show "recent pace continues"? The [protocol](openpowerlifting-protocol.md) and its limits were committed before the first result.

## Answers

1. **Strength rises fastest at the start.** Within the same person the total grows by {one(alone["experience"]["under 1 year"]["pace"])}% a year in the first year after the first meet and by {one(alone["experience"]["8 and more"]["pace"])}% after eight years. With age, level and sex held equal it is {one(adjusted["experience"]["under 1 year"]["pace"])}% and {one(adjusted["experience"]["8 and more"]["pace"])}%.
2. **No forecast met the limit for "better".** Machine learning saved about 15% of the error of "no change", more than the 10% asked for, but was over 5% too high more often than allowed.
3. **The last pace of a person never met the limit,** in none of {len(third["groups"]) - 1} groups. For everybody together its error was {listed([minus(f"{-100 * everyone[key]['skill']:.0f}%") for key in MONTHS])} larger than that of "no change" at 3, 6 and 12 months.

**What this cannot say.** These are competitors, and each number is one maximal attempt on one day. The study does not test AST's rules for sets of 8–10 repetitions, and it shows no causes: not why somebody got stronger, nor what training would do.

## Data and method

All results come from [OpenPowerlifting](https://www.openpowerlifting.org) (public domain, version 2026-12-26). Of {steps[0]["people"]:,} people, {steps[2]["people"]:,} have a full meet without supporting equipment (Raw). {steps[-1]["people"]:,} remain: since 2012, aged 14 or more, not disqualified, of known age, and without names that seem to belong to two people. The outcome is the total: the best squat, bench press and deadlift together.

A forecast starts at a meet with at least three results in the last two years, over half a year or more, and aims at the person's next meet. The models learned from 70% of the people before 2023. The test has the other 30%, from 2023 on: {forecasts:,} forecasts. It was opened once, with committed code. Everyone counts the same, and the uncertainty comes from drawing people, not results.

**Better** means, against "no change": an error at least 10% lower, surely above zero, and at most 2 points more forecasts that are over 5% too high.

## 1. The pace of change

![Pace of change by experience, age, level and sex](openpowerlifting/pace.png)

*Change within the same person, each factor alone, with 95% intervals; {pace["people"]:,} test people, {pace["intervals"]:,} pairs of meets.*

- **The same people over four years** ({stay["people"]:,} with a meet near each anniversary) stood {listed([one(value) + "%" for value in stay["above_first"][1:]])} above their first total. So the slowing is not only a change of who is left.
- **Level** is read from the meet before. Read from the meet where the change starts, the gap between the lowest and highest third grows from {one(alone["level"]["lowest third"]["pace"] - alone["level"]["highest third"]["pace"])} to {one(alone["level_wrong"]["lowest third"]["pace"] - alone["level_wrong"]["highest third"]["pace"])} points, because a lucky day is followed by an ordinary one.
- **Body weight** grows by {one(overall["weight"])}% a year, strength for body weight (Dots) by {one(overall["dots"])}%, the total by {one(overall["total"])}%.
- **Women and men** hardly differ in the test ({one(alone["sex"]["women"]["pace"])}% and {one(alone["sex"]["men"]["pace"])}%), but did in the working part ({one(bands(work["question_1"]["alone"]["sex"])["women"]["pace"])}% and {one(bands(work["question_1"]["alone"]["sex"])["men"]["pace"])}%): not firm.

## 2. Which forecast works

Mean error in percent of the result; in brackets the error saved against "no change" with its 95% interval.

| Forecast | 3 months | 6 months | 12 months | Over 5% too high, % of forecasts (3 / 6 / 12) |
| --- | --- | --- | --- | --- |
{table}

![Error saved by each forecast](openpowerlifting/errors.png)

- **"No change" is hard to beat,** because much of the difference between two meets is noise: about {noise["noise_share"]["3"]:.0f}% of its spread at 3 months and {noise["noise_share"]["12"]:.0f}% at 12 (estimated by the blend on the working part).
- **Machine learning fails the third condition** by {listed([one(model[key]["trees"]["too_high"] - model[key]["no_change"]["too_high"]) for key in MONTHS])} points where 2 are allowed. "No change" expects no gain, so it is rarely too high, and most forecasts that expect one are too high more often. The limit was set beforehand and stays.
- **The 80% intervals** hold {min(model[key][name]["covered"] for key in MONTHS for name in MODELS):.0f}–{max(model[key][name]["covered"] for key in MONTHS for name in MODELS):.0f}% of the results; {len(outside)} of 15 are slightly too wide (over 83%). They do not fit everybody equally: that of the blend holds {groups["lowest third"]["covered"]:.0f}% in the lowest third of strength and {groups["highest third"]["covered"]:.0f}% in the highest.

![Coverage of the intervals and overestimates](openpowerlifting/intervals.png)

## 3. When the last pace is better

![The pace that followed, by the last pace](openpowerlifting/regression.png)

After a pace of about {after[10]["last_pace"]:.0f}% a year came {one(after[10]["next_pace"])}%, after {after[15]["last_pace"]:.0f}% came {one(after[15]["next_pace"])}%. A fast pace is partly luck, and luck does not repeat: regression to the mean. The jump after a fall comes largely from single odd meets; without changes over 25% it is {one(calm["next_pace"])}%.

**What went on was mostly the average gain.** A constant gain of {one(plain["gain"]["gain_a_year"])}% a year for everybody saves {saved("gain")}; a share of the last pace ({plain["share"]["share_of_the_last_pace"]:.2f}) saves {saved("share")}. With both, the share falls to {plain["both"]["share_of_the_last_pace"]:.2f}. This was added after the test.

![The last pace against simple forecasts in each group](openpowerlifting/groups.png)

*Error saved against the better of "no change" and the median of the last three results. Open points: fewer than 300 people, too few to count.*

**More evidence did not help:** not five or more results, not a pace of twice its error, and not a win in the person's own earlier forecasts ({whole(gate["6"]["skill"])} at 6 months, {gate["6"]["people"]} people). That is a much weaker gate than AST's, which asks for 20 forecasts instead of 3.

## Would other choices change this?

![The main result under other choices](openpowerlifting/choices.png)

In {len(choices)} other versions, such as each lift alone or suits instead of Raw:

- **Firm:** the last pace is worse ({whole(max(last_range))} to {whole(min(last_range))}). The one exception is suits at 3 months, with {choices[suits]["3"]["people"]} people and no sure difference.
- **Nearly firm:** for Raw the trees save {100 * min(raw_range):.0f}–{100 * max(raw_range):.0f}% and are too high too often. In the working part {len(lifts)} cases of a single lift fall just below 10%. With suits they met all three conditions at 3 months and fell below 10% later.
- **Not firm:** the mean pace passes 10% in {len({text.rsplit(" (", 1)[0] for text in other["mean_pace"]["better, but too high too often"]})} versions, and all three conditions in one: at 3 months, when only meets with 7 of 9 good attempts count. Nobody knows that beforehand. The gain of the blend at 3 months disappears in {len(unsure)}.

Checks:

- **Leaks:** none found. Cutting each history at its origin changed no input, and trees trained on shuffled results did not beat a constant.
- **People who disappear:** {gone["without_result"]["share"]:.0f}% had no later result within 16 months, {gone_level[0]["share"]:.0f}% of the lowest third and {gone_level[2]["share"]:.0f}% of the highest. Weighting for this changes no label in the test.
- **Failed attempts:** {one(gone["disqualified_before_next"]["share"])}% were disqualified before their next result. Those meets are missing here.

## What did not work

- **The blend was expected to win** and does not beat the plain mean pace. The trees did gain from a person's own past: when those inputs are shuffled, their error grows by {use[0]:.0f}% and {use[1]:.0f}%.
- **The pace between the last two results** is useless: meets a few days apart give absurd numbers.
- **The first report proposed "a fifth of the last pace".** The independent check showed that this is the average gain in disguise.

## Limits

People choose their meets and stop when it goes badly. Shared names and wrong ages cannot all be found. Experience counts from the first recorded meet. With three results the error of a pace is itself uncertain. The intervals leave out the uncertainty of the training.

## For AST

**No change of the rule for goals.** Nothing here speaks for showing "recent pace continues" more often. If a damped pace is ever tried in the [forecast replay](forecast-replay.md), it has to beat a constant gain too.

## Review and repetition

An independent agent computed the main numbers from the archive with its own code: the errors saved agree within half a point. It found no leak and no wrong number, but five sentences or omissions that misled; they are corrected. The [protocol](openpowerlifting-protocol.md#changes) lists every change. [README](README.md) has the setup for the one command:

```powershell
.\\.ast-local\\research-venv\\Scripts\\python.exe research\\opl_study.py --open-test
```

Data from the OpenPowerlifting project, https://www.openpowerlifting.org; a copy can be downloaded at https://openpowerlifting.gitlab.io/opl-csv/. Archive SHA-256 `{results["manifest"]["sha256"][:12]}…`, code `{results["manifest"]["code"]}`.
"""
    target.write_bytes(text.encode())
