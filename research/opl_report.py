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


def changed(results: dict, name: str) -> dict[str, list[str]]:
    """The alternative choices with another label than the main analysis, for each new label."""
    main, found = results["test"]["question_2"], {}
    for choice, judged in results["test"]["choices"].items():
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
    everyone, gate = third["groups"]["Everyone"], third["groups"]["AST's own gate: passed"]
    slow = third["groups"]["Pace under 5% a year"]
    noise, leaks = work["noise"], work["leaks"]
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
    wide = [
        f"{MODELS[name].split(' (')[0].lower()} at {MONTHS[key]} ({one(model[key][name]['covered'])}%)"
        for key in MONTHS
        for name in MODELS
        if not model[key][name]["accurate"]
    ]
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
    text = f"""# How strength changes, and whether the last pace goes on

A study of {people:,} powerlifters who were kept apart for the test. It was made for one rule of AST: when may a goal show "recent pace continues"? The [protocol](openpowerlifting-protocol.md) and its limits were committed before the first result.

## Answers

1. **Strength rises fastest at the start.** Within the same person the total grows by {one(alone["experience"]["under 1 year"]["pace"])}% a year from a start in the first year after the first meet, and by {one(alone["experience"]["8 and more"]["pace"])}% after eight years.
2. **No forecast met the limit for "better".** Machine learning saved about 15% of the error of "no change", more than the 10% that were asked for, but it was much more than 5% too high too often. The other models saved less or nothing.
3. **The last pace of a person was never the better forecast,** in none of {len(third["groups"]) - 1} groups. Its error was {listed([minus(f"{-100 * everyone[key]['skill']:.0f}%") for key in MONTHS])} larger than that of "no change" at 3, 6 and 12 months.

**What this cannot say.** These are competitors, and each number is one maximal attempt on one day. The study does not test AST's rules for sets of 8–10 repetitions, and it shows no causes: not why somebody got stronger, nor what training would do.

## Data and method

All results come from [OpenPowerlifting](https://www.openpowerlifting.org) (public domain, version 2026-12-26). Of {steps[0]["people"]:,} people, {steps[2]["people"]:,} have a full meet without supporting equipment (Raw), and {steps[-1]["people"]:,} remain after removing disqualifications, unknown ages and names that seem to belong to two people. The outcome is the total: the best squat, bench press and deadlift together.

A forecast starts at a meet with at least three results in the last two years, over half a year or more, and aims at the person's next meet. The models learned from 70% of the people before 2023. The test has the other 30%, from 2023 on: {forecasts:,} forecasts. It was opened once, with committed code. Everyone counts the same, however often they compete, and the uncertainty comes from drawing people, not results.

**Better** means, against "no change": an error at least 10% lower, surely above zero, and at most 2 points more forecasts that are over 5% too high.

## 1. The pace of change

![Pace of change by experience, age, level and sex](openpowerlifting/pace.png)

*Change within the same person, with 95% intervals; {pace["people"]:,} test people, {pace["intervals"]:,} pairs of meets.*

- **The same people over four years** ({stay["people"]:,} with a meet near each anniversary) stood {listed([one(value) + "%" for value in stay["above_first"][1:]])} above their first total. So the slowing is not only a change of who is left.
- **Level** is read from the meet before. Read from the meet where the change starts, the gap between the lowest and highest third grows from {one(alone["level"]["lowest third"]["pace"] - alone["level"]["highest third"]["pace"])} to {one(alone["level_wrong"]["lowest third"]["pace"] - alone["level_wrong"]["highest third"]["pace"])} points, because a lucky day is followed by an ordinary one.
- **Body weight** grows too, by {one(overall["weight"])}% a year. Strength for body weight (Dots) grows by {one(overall["dots"])}%, the total by {one(overall["total"])}%.
- **Women and men** hardly differ in the test ({one(alone["sex"]["women"]["pace"])}% and {one(alone["sex"]["men"]["pace"])}%). In the working part women were faster ({one(bands(work["question_1"]["alone"]["sex"])["women"]["pace"])}% and {one(bands(work["question_1"]["alone"]["sex"])["men"]["pace"])}%), so this is not firm.

## 2. Which forecast works

Mean error in percent of the result; in brackets the error saved against "no change" with its 95% interval.

| Forecast | 3 months | 6 months | 12 months | Over 5% too high, % of forecasts (3 / 6 / 12) |
| --- | --- | --- | --- | --- |
{table}

![Error saved by each forecast](openpowerlifting/errors.png)

- **"No change" is hard to beat:** most of the difference between two meets is noise: about {noise["noise_share"]["3"]:.0f}% of its spread at 3 months and {noise["noise_share"]["12"]:.0f}% at 12, by the model behind the blend.
- **Machine learning fails the third condition.** It is over 5% too high {listed([one(model[key]["trees"]["too_high"] - model[key]["no_change"]["too_high"]) for key in MONTHS])} points more often. "No change" expects no gain, so it is rarely too high; any forecast that expects one pays for it. The limit was set beforehand and stays.
- **The 80% intervals** hold {min(model[key][name]["covered"] for key in MONTHS for name in MODELS):.0f}–{max(model[key][name]["covered"] for key in MONTHS for name in MODELS):.0f}% of the results. A little too wide, over 83%: {listed(wide)}. For the trees at 6 months the interval runs from {one(model["6"]["trees"]["interval"][0])}% to +{one(model["6"]["trees"]["interval"][1])}% around the forecast. It is not the same for everybody: it holds {groups["lowest third"]["covered"]:.0f}% in the lowest third of strength and {groups["highest third"]["covered"]:.0f}% in the highest (blend).

![Coverage of the intervals and overestimates](openpowerlifting/intervals.png)

## 3. When the last pace is better

![The pace that followed, by the last pace](openpowerlifting/regression.png)

After a pace of about {after[10]["last_pace"]:.0f}% a year came {one(after[10]["next_pace"])}%, after {after[15]["last_pace"]:.0f}% came {one(after[15]["next_pace"])}%. A fast pace is partly luck, and luck does not repeat: regression to the mean.

![The last pace against simple forecasts in each group](openpowerlifting/groups.png)

*Error saved against the better of "no change" and the median of the last three results, the two references of AST. The best group, a pace under 5% a year, is level with "no change" ({listed([whole(slow[key]["skill"]) for key in MONTHS])}): such a forecast hardly differs from it.*

**More evidence did not help.** With five or more results, or a pace of twice its error, the last pace did no better. The same holds for the people in whose own past it had won by 10%, which is how AST's gate decides: {listed([whole(gate[key]["skill"]) for key in MONTHS])} ({gate["6"]["people"]} people at 6 months).

## Would other choices change this?

![The main result under other choices](openpowerlifting/choices.png)

In {len(choices)} other versions, such as each lift alone, body weight held steady or suits instead of Raw:

- **Firm:** the last pace is worse ({whole(max(last_range))} to {whole(min(last_range))}). The one exception is suits at 3 months, with {choices[suits]["3"]["people"]} people and no sure difference.
- **Firm for Raw:** the trees save {100 * min(raw_range):.0f}–{100 * max(raw_range):.0f}% and are too high too often. With suits they save {listed([whole(choices[suits][key]["models"]["trees"]["skill"]) for key in MONTHS])}.
- **Not firm:** the mean pace passes 10% in {len({text.rsplit(" (", 1)[0] for text in other["mean_pace"]["better, but too high too often"]})} versions, and all three conditions in one: at 3 months, when only meets with 7 of 9 good attempts count. Nobody knows that beforehand. The gain of the blend at 3 months disappears in {len(unsure)} versions.

Checks:

- **Leaks:** none found. Cutting each history at its origin changed no input, and trees trained on shuffled results did not beat a constant ({whole(leaks["shuffled_trees_against_a_constant"]["6"])} at 6 months).
- **People who disappear:** {gone["without_result"]["share"]:.0f}% had no later result within 16 months, {gone_level[0]["share"]:.0f}% of the lowest third and {gone_level[2]["share"]:.0f}% of the highest. Weighting for this changes no label in the test.
- **Failed attempts:** {one(gone["disqualified_before_next"]["share"])}% were disqualified, mostly without a total, before their next result. They are missing here.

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
.\\.ast-local\\research-venv\\Scripts\\python.exe research\\opl_study.py --open-test
```

Data from the OpenPowerlifting project, https://www.openpowerlifting.org; a copy can be downloaded at https://openpowerlifting.gitlab.io/opl-csv/. Archive SHA-256 `{results["manifest"]["sha256"][:12]}…`, code `{results["manifest"]["code"]}`.
"""
    target.write_bytes(text.encode())
