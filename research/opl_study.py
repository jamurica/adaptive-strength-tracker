"""How maximal strength changes over time, and which simple forecasts work (OpenPowerlifting).

One command gives every number and chart of openpowerlifting.md again:

    .ast-local\\research-venv\\Scripts\\python.exe research\\opl_study.py --open-test

Without ``--open-test`` it computes the working part only. The protocol, committed before the first
result, is openpowerlifting-protocol.md. The archive and everything made from it stay in the
Git-ignored .ast-local; openpowerlifting/results.json holds aggregates only.
"""

import argparse
import json
import os
import subprocess
import sys
import time
import zipfile
from concurrent.futures import Executor, ProcessPoolExecutor
from dataclasses import asdict, replace
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

import numpy as np
import opl_data as data
import opl_figures
import opl_report
import polars as pl
from opl_measures import (
    SAMPLES,
    SEED,
    SMALLEST_CELL,
    against,
    judge,
    limits,
    quantile,
    ratios,
    spreads,
)
from opl_models import (
    GRID,
    Choice,
    Fitted,
    Pairs,
    Trees,
    crossed,
    features,
    level_bands,
    level_cuts,
    make_pairs,
    percent,
    simple,
    straight_line,
)
from opl_origins import LAGS, Table, eligible, history, next_result
from opl_pace import question_1, yearly
from sklearn.ensemble import HistGradientBoostingClassifier

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".ast-local" / "openpowerlifting"
ARCHIVE = LOCAL / "raw" / "openpowerlifting-latest.zip"
ARCHIVE_SHA256 = "b42cf1ce8046771bf003011a98928a5e8c4c1e58d5d98338e5ed1e432788ce15"
OPENINGS = LOCAL / "test-openings.jsonl"
RESULTS = ROOT / "research" / "openpowerlifting" / "results.json"
CODE = [
    f"research/{name}.py"
    for name in ("opl_data", "opl_origins", "opl_models", "opl_measures", "opl_pace", "opl_study")
]

START = data.day(data.FIRST_DAY)
END = data.day(data.CUTOFF)
WORK = (START, END - data.FOLLOW_UP)
TEST = (END, data.day(data.LAST_ORIGIN))
INNER = (START, data.day("2017-09-01"))
VALIDATION = (data.day("2019-01-01"), END - data.FOLLOW_UP)

CHOICES = [
    Choice("Squat alone", outcome="squat"),
    Choice("Bench press alone", outcome="bench"),
    Choice("Deadlift alone", outcome="deadlift"),
    Choice("Single-ply suits instead of Raw", source="single-ply"),
    Choice("Drug-tested meets only", results="tested"),
    Choice("Dots instead of kg", outcome="dots"),
    Choice("Body weight within 3%", pairs="same_weight"),
    Choice("Without numbered names", results="not_numbered"),
    Choice("With conflicting ages", source="raw-all-names"),
    Choice("Without changes over 25%", pairs="no_jump"),
    Choice("7 of 9 good attempts", pairs="good_attempts"),
    Choice("At least 5 results", minimum=5),
    Choice("Window of 365 days", window=365),
    Choice("Window of 1,095 days", window=1095),
    Choice("First result in the window", target="window"),
    Choice("3, 6, 12 months, no exact date", nominal=True),
    Choice("Every forecast counts once", each_forecast=True),
    Choice("Aged 24 or more", pairs="adults"),
    Choice("Origins from 2024", pairs="from_2024"),
]


class Clock:
    def __init__(self) -> None:
        self.start, self.steps = time.perf_counter(), []

    def __call__(self, name: str) -> None:
        now = time.perf_counter()
        self.steps.append((name, round(now - self.start - sum(s for _, s in self.steps), 1)))
        print(f"{now - self.start:7.1f} s  {name}", flush=True)


# --- the parts -------------------------------------------------------------------------------


def prepare(archive: Path) -> dict:
    """Read the archive once and write both parts; returns what each step removes."""
    folder = LOCAL / "derived"
    folder.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as packed:
        [name] = [item for item in packed.namelist() if item.endswith(".csv")]
        csv = folder / "source.csv"
        with packed.open(name) as source, csv.open("wb") as target:
            while block := source.read(1 << 24):
                target.write(block)
    rows = data.read_rows(csv)
    csv.unlink()
    known = data.people(rows)
    funnel = {}
    for source, equipment, conflicts in (
        ("raw", "Raw", False),
        ("raw-all-names", "Raw", True),
        ("single-ply", "Single-ply", False),
    ):
        results, steps = data.cohort(rows, known, equipment, conflicts)
        work, test = data.split(results)
        assert not set(work["person"]) & set(test["person"]), "a person is on both sides"
        work.write_parquet(folder / f"{source}-work.parquet")
        test.write_parquet(folder / f"{source}-test.parquet")
        funnel[source] = [asdict(step) for step in steps]
    return {"file": Path(name).name, "steps": funnel}


def load(part: str, choice: Choice) -> Table:
    results = pl.read_parquet(LOCAL / "derived" / f"{choice.source}-{part}.parquet")
    if choice.results == "tested":
        results = results.filter(pl.col("tested"))
    if choice.results == "not_numbered":
        results = results.filter(~pl.col("numbered"))
    return Table.of(results)


# --- question 3 ------------------------------------------------------------------------------


def own_gate(table: Table, choice: Choice) -> np.ndarray:
    """For each result: 1 when the last pace beat both references by 10% in the person's earlier
    forecasts, 0 when it did not, -1 with fewer than 3 of them. This is a much weaker version of the
    gate of AST, which asks for 20 forecasts from 3 groups on 10 dates at each horizon."""
    every = make_pairs(table, choice, -(10**6), 10**6)
    known = simple(every)
    errors = np.column_stack(
        [
            np.abs(percent(known[name], every.actual))
            for name in ("last_pace", "no_change", "median_3")
        ]
    )
    before = np.zeros((len(table), 4))
    before[every.origin] = np.column_stack([errors, np.ones(len(errors))])
    # The target of an earlier origin is at most this origin, so its error is known here.
    running = np.vstack([np.zeros(4), np.cumsum(before, axis=0)])
    past = running[np.arange(len(table))] - running[table.start]
    passes = (past[:, 0] <= 0.9 * past[:, 1]) & (past[:, 0] <= 0.9 * past[:, 2])
    return np.where(past[:, 3] < 3, -1, passes.astype(int))


def groups(pairs: Pairs, gate: np.ndarray) -> dict[str, np.ndarray]:
    line = pairs.line
    span = -pairs.x.min(1)
    size = np.abs(yearly(line["slope"]))
    sure = np.abs(line["slope"]) / np.maximum(line["error"], 1e-12)
    experience = pairs.of("experience")
    female = pairs.of("female").astype(bool)
    own = gate[pairs.origin]
    within = pairs.delta <= span
    return {
        "Everyone": np.ones(len(span), bool),
        "3 results in the window": line["n"] == 3,
        "4 results": line["n"] == 4,
        "5 or more results": line["n"] >= 5,
        "Span under a year": span < 1,
        "Span of a year or more": span >= 1,
        "Horizon within the span": within,
        "Horizon beyond the span": ~within,
        "Last pace up": line["slope"] > 0,
        "Last pace down": line["slope"] < 0,
        "Pace under 5% a year": size < 5,
        "Pace of 5-15% a year": (size >= 5) & (size <= 15),
        "Pace over 15% a year": size > 15,
        "Pace under 2 standard errors": sure < 2,
        "Pace of 2 or more standard errors": sure >= 2,
        "Experience under 2 years": experience < 2,
        "Experience of 2-4 years": (experience >= 2) & (experience < 4),
        "Experience of 4 years or more": experience >= 4,
        "Men": ~female,
        "Women": female,
        "Own earlier forecasts: the last pace won": own == 1,
        "Own earlier forecasts: it did not win": own == 0,
        "Own earlier forecasts: too few": own == -1,
        "Strong evidence (5 results, 2 errors, within the span)": (line["n"] >= 5)
        & (sure >= 2)
        & within,
    }


EDGES = (-5, 0, 5, 10, 15, 25)


def after_the_last_pace(pairs: Pairs) -> list[dict]:
    """The pace that followed, by the size of the last pace: regression to the mean."""
    last = np.asarray(yearly(pairs.line["slope"]))
    band = np.searchsorted(EDGES, last, side="right")
    found = []
    for at in range(len(EDGES) + 1):
        here = band == at
        person = pairs.person[here]
        if len(np.unique(person)) < SMALLEST_CELL:
            continue
        change, delta = (pairs.actual - pairs.y[:, 0])[here], pairs.delta[here]
        slope, draws = ratios(person, change, delta)
        found.append(
            {
                "from": EDGES[at - 1] if at else None,
                "to": EDGES[at] if at < len(EDGES) else None,
                "people": len(np.unique(person)),
                "last_pace": float(np.median(last[here])),
                "next_pace": yearly(slope[0]),
                "next_pace_95": [yearly(item) for item in limits(draws[:, 0])],
            }
        )
    return found


def question_3(pairs: Pairs, table: Table) -> dict:
    forecasts = simple(pairs)
    gate = own_gate(table, Choice())
    calm = pairs.take(np.abs(pairs.actual - pairs.y[:, 0]) <= np.log(1.25))
    return {
        "groups": {
            name: against(pairs, forecasts, mask) for name, mask in groups(pairs, gate).items()
        },
        "after_the_last_pace": after_the_last_pace(pairs),
        "after_the_last_pace_without_changes_over_25": after_the_last_pace(calm),
    }


def plain_gains(train: Pairs, pairs: Pairs) -> dict:
    """Added after the test part was opened: is a share of the last pace more than a constant gain?

    Last result + time x (gain + share x last pace), with the smallest mean error (ln) in the
    training: the gain alone, the share alone, and both.
    """
    gains, shares = np.arange(33) / 400, np.arange(-20, 31) / 50
    change, weight = train.actual - train.y[:, 0], train.weight
    slope = train.line["slope"]
    error = np.array(
        [
            [
                np.average(np.abs(change - train.delta * (a + b * slope)), weights=weight)
                for b in shares
            ]
            for a in gains
        ]
    )
    none = int(np.argmin(np.abs(shares)))
    best = {
        "gain": (int(np.argmin(error[:, none])), none),
        "share": (0, int(np.argmin(error[0]))),
        "both": tuple(int(item) for item in np.unravel_index(np.argmin(error), error.shape)),
    }
    forecasts = {
        name: pairs.y[:, 0] + pairs.delta * (gains[a] + shares[b] * pairs.line["slope"])
        for name, (a, b) in best.items()
    }
    names = dict(zip(best, ("mean_pace", "blend", "trees"), strict=True))
    judged = judge(pairs, simple(pairs) | {names[name]: forecasts[name] for name in best})
    return {
        name: {
            "gain_a_year": yearly(gains[a]),
            "share_of_the_last_pace": float(shares[b]),
            "skill": {key: item["models"][names[name]]["skill"] for key, item in judged.items()},
            "skill_95": {
                key: item["models"][names[name]]["skill_95"] for key, item in judged.items()
            },
        }
        for name, (a, b) in best.items()
    }


# --- checks ----------------------------------------------------------------------------------


def all_origins(table: Table, first: int, last: int) -> tuple[Pairs, np.ndarray]:
    """Every origin, also without a later result, and whether a result follows in time."""
    found = history(table)
    origin = np.flatnonzero(eligible(found) & (table.t >= first) & (table.t <= last))
    following = next_result(table)[origin]
    gap = np.where(following >= 0, table.t[following] - table.t[origin], 10**6)
    value = np.log(table.columns["total"])
    inside, index = found.inside[origin], found.index[origin]
    y, x = np.where(inside, value[index], 0), -found.ago[origin]
    dots = np.where(inside, table.columns["dots"][index], 0)
    level = dots[:, 1:].sum(1) / inside[:, 1:].sum(1)
    empty = np.zeros(len(origin))
    pairs = Pairs(
        table, found, origin, origin, empty.astype(int), empty, y, x, inside, y[:, 0],
        np.ones(len(origin)), level, straight_line(y, x, inside),
    )  # fmt: skip
    return pairs, gap <= data.FOLLOW_UP


def disappear(table: Table, first: int, last: int) -> dict:
    """Who has no result within 487 days, by the last change and by the level."""
    pairs, returns = all_origins(table, first, last)
    change = pairs.y[:, 0] - pairs.y[:, 1]
    fifth = np.searchsorted(np.quantile(change, (0.2, 0.4, 0.6, 0.8)), change, side="right")
    female = pairs.of("female").astype(bool)
    level = level_bands(pairs.level, female, level_cuts(pairs.level, female))
    failed = pairs.table.columns["failed_t"].astype(float)[pairs.origin]
    following = next_result(table)[pairs.origin]
    until = np.where(following >= 0, table.t[following], 10**7)
    until = np.minimum(until, table.t[pairs.origin] + data.FOLLOW_UP)

    def share(values: np.ndarray, mask: np.ndarray) -> dict:
        ones = np.ones(int(mask.sum()))
        value, draws = ratios(pairs.person[mask], 100.0 * values[mask], ones)
        return {"share": float(value[0]), "share_95": limits(draws[:, 0]), "origins": len(ones)}

    return {
        "origins": len(returns),
        "people": len(np.unique(pairs.person)),
        "without_result": share(~returns, np.ones(len(returns), bool)),
        "by_last_change": [share(~returns, fifth == at) for at in range(5)],
        "by_level": [share(~returns, level == at) for at in range(3)],
        "disqualified_before_next": share(failed <= until, np.ones(len(returns), bool)),
    }


def returning(table: Table, pairs: Pairs) -> np.ndarray:
    """One over the chance to return, learned on the working part, at most 10."""
    known, returns = all_origins(table, *WORK)
    design, names = features(known, np.zeros(len(known.origin)))
    use = [at for at, name in enumerate(names) if name not in ("delta", "mean_pace")]
    model = HistGradientBoostingClassifier(
        max_leaf_nodes=8, max_iter=200, learning_rate=0.05, early_stopping=False, random_state=SEED
    ).fit(design[:, use], returns)
    design, _ = features(pairs, np.zeros(len(pairs.origin)))
    return np.minimum(1 / model.predict_proba(design[:, use])[:, 1], 10)


def cut_histories(table: Table, people: int = 500) -> int:
    """How many origins look different when everything after them is removed. It must be 0."""
    whole = make_pairs(table, Choice(), *WORK)
    rng = np.random.default_rng(SEED)
    order = rng.permutation(len(whole.origin))
    _, one = np.unique(whole.person[order], return_index=True)
    rows = np.sort(rng.choice(order[one], min(people, len(one)), replace=False))
    mine, gate = whole.take(rows), own_gate(table, Choice())[whole.origin[rows]]
    until = dict(zip(mine.person.tolist(), table.t[mine.origin].tolist(), strict=True))
    limit = np.array([until.get(person, -1) for person in table.person.tolist()])
    kept = table.t <= limit
    columns = {name: values[kept] for name, values in table.columns.items()}
    results = pl.DataFrame({"person": table.person[kept], "t": table.t[kept], **columns})
    short = Table.of(results)
    again, _ = all_origins(short, *WORK)
    last = np.r_[short.person[1:] != short.person[:-1], True][again.origin]
    again = again.take(last)
    assert (again.person == mine.person).all()
    none = np.zeros(len(rows))
    before, names = features(mine, none)
    after, _ = features(again, none)
    use = [at for at, name in enumerate(names) if name != "delta"]
    same = np.isclose(before[:, use], after[:, use], equal_nan=True).all(1)
    same &= own_gate(short, Choice())[again.origin] == gate
    same &= np.isclose(mine.y, again.y).all(1) & np.isclose(mine.x, again.x).all(1)
    return int((~same).sum())


def shuffled(pairs: Pairs, trees: Trees) -> dict:
    """Trees trained on the changes of other people, against one constant change for everybody.

    Both know how much people gain on average, so both beat "no change". Without a leak the trees
    must not beat the constant.
    """
    order = np.random.default_rng(SEED).permutation(len(pairs.origin))
    change = pairs.actual - pairs.y[:, 0]
    wrong = replace(pairs, actual=pairs.y[:, 0] + change[order])
    fold = pairs.of("fifth")
    forecast, constant = np.empty(len(order)), np.empty(len(order))
    for part in range(5):
        here = fold == part
        forecast[here] = Fitted.fit(wrong.take(~here), trees, SEED).forecast(pairs.take(here))[
            "trees"
        ]
        constant[here] = pairs.y[here, 0] + quantile(change[~here], pairs.weight[~here], 0.5)
    judged = judge(pairs, simple(pairs) | {"trees": forecast, "blend": constant}, samples=200)
    return {
        key: 1 - value["models"]["trees"]["error"] / value["models"]["blend"]["error"]
        for key, value in judged.items()
    }


def what_the_trees_use(pairs: Pairs, trees: Trees) -> dict:
    """How much the error of the trees grows when one group of inputs is shuffled among the people
    of one fifth; fitted on the other four."""
    fold = pairs.of("fifth")
    train, valid = pairs.take(fold != 0), pairs.take(fold == 0)
    fitted = Fitted.fit(train, trees, SEED)
    design, names = features(valid, fitted.mean.pace(valid))
    rng = np.random.default_rng(SEED)

    def error(values: np.ndarray) -> float:
        off = percent(valid.y[:, 0] + fitted.trees.predict(values), valid.actual)
        return float(np.average(np.abs(off), weights=valid.weight))

    base, found = error(design), {}
    for title, wanted in {
        "last result against the best and the middle of the window": (
            "best_minus_last", "median_minus_last", "line_minus_last",
        ),
        "changes and pace of the window": ("change_", "ago_", "slope", "slope_error"),
        "mean pace, level, sex, age, experience": (
            "mean_pace", "level", "last", "female", "age", "experience",
        ),
        "time to the target": ("delta",),
        "body weight": ("weight", "weight_change", "weight_change_window"),
        "successful attempts": ("made", "made_before"),
        "number of results and span": ("results", "span"),
    }.items():  # fmt: skip
        columns = [
            at
            for at, name in enumerate(names)
            if name in wanted or any(name.startswith(one) for one in wanted if one.endswith("_"))
        ]
        grown = []
        for _ in range(5):
            values = design.copy()
            values[:, columns] = design[rng.permutation(len(design))][:, columns]
            grown.append(error(values) / base - 1)
        found[title] = 100 * float(np.mean(grown))
    return found


def noise(fitted: Fitted) -> dict:
    """The three variances of the blend, as standard deviations and as shares of a change."""
    blend = fitted.blend
    found = {
        "result_sd": 100 * blend.noise**0.5,
        "wander_sd_a_year": 100 * blend.wander**0.5,
        "pace_sd": 100 * blend.pace**0.5,
        "noise_share": {},
    }
    for months in (3, 6, 12):
        years = months / 12
        spread = 2 * blend.noise + blend.wander * years + blend.pace * years**2
        found["noise_share"][str(months)] = 100 * 2 * blend.noise / spread
    return found


def cover_by_group(pairs: Pairs, forecast: np.ndarray, spread: dict) -> dict:
    """Coverage of the 80% interval of one model in groups, all horizons together."""
    low = np.array([spread[int(item)][0] for item in pairs.horizon])
    high = np.array([spread[int(item)][1] for item in pairs.horizon])
    off = pairs.actual - forecast
    covered = 100.0 * ((off >= low) & (off <= high))
    female = pairs.of("female").astype(bool)
    experience = pairs.of("experience")
    age = pairs.of("age").astype(float)
    level = level_bands(pairs.level, female, level_cuts(pairs.level, female))
    masks = {
        "men": ~female,
        "women": female,
        "aged under 24": age < 24,
        "aged 24-44": (age >= 24) & (age < 45),
        "aged 45 or more": age >= 45,
        "experience under 2 years": experience < 2,
        "experience of 4 years or more": experience >= 4,
        "lowest third": level == 0,
        "highest third": level == 2,
        "3 results": pairs.line["n"] == 3,
        "5 or more results": pairs.line["n"] >= 5,
    }
    found = {}
    for name, mask in masks.items():
        people = len(np.unique(pairs.person[mask]))
        if people < SMALLEST_CELL:
            continue
        weight = pairs.weight[mask]
        value, draws = ratios(pairs.person[mask], covered[mask] * weight, weight)
        found[name] = {
            "people": people,
            "covered": float(value[0]),
            "covered_95": limits(draws[:, 0]),
        }
    return found


# --- both stages -----------------------------------------------------------------------------


def brief(judged: dict) -> dict:
    """What an alternative choice reports: the skill and label of each candidate."""
    return {
        horizon: {
            "people": item["people"],
            "models": {
                name: {key: values[key] for key in ("error", "skill", "skill_95", "label")}
                for name, values in item["models"].items()
                if "label" in values
            }
            | {"no_change": {"error": item["models"]["no_change"]["error"]}},
        }
        for horizon, item in judged.items()
    }


def inner_split() -> tuple[Pairs, Pairs]:
    """Early years of four fifths of the working people, later years of the other fifth."""
    table = load("work", Choice())
    train, valid = make_pairs(table, Choice(), *INNER), make_pairs(table, Choice(), *VALIDATION)
    return train.take(train.of("fifth") != 0), valid.take(valid.of("fifth") == 0)


def try_trees(trees: Trees) -> dict:
    train, valid = inner_split()
    return judge(valid, Fitted.fit(train, trees, SEED).forecast(valid), samples=200)


def work_1() -> dict:
    return question_1(load("work", Choice()), START, END)


def work_main(trees: Trees) -> dict:
    table = load("work", Choice())
    pairs = make_pairs(table, Choice(), *WORK)
    forecasts = crossed(pairs, trees, SEED)
    spread = spreads(pairs, forecasts)
    weighted = replace(pairs, weight=pairs.weight * returning(table, pairs))
    return {
        "question_2": judge(pairs, forecasts, spread),
        "spread": spread,
        "weighted": brief(judge(weighted, forecasts)),
    }


def work_3() -> dict:
    table = load("work", Choice())
    return question_3(make_pairs(table, Choice(), *WORK), table)


def work_checks(trees: Trees) -> dict:
    table = load("work", Choice())
    pairs = make_pairs(table, Choice(), *WORK)
    return {
        "disappear": disappear(table, *WORK),
        "leaks": {
            "changed_by_later_results": cut_histories(table),
            "last_training_target_before_cutoff": bool(table.t[pairs.target].max() < END),
            "shuffled_trees_against_a_constant": shuffled(pairs, trees),
        },
        "noise": noise(Fitted.fit(pairs, trees, SEED)),
        "trees_use": what_the_trees_use(pairs, trees),
    }


def work_choice(choice: Choice, trees: Trees) -> dict:
    pairs = make_pairs(load("work", choice), choice, *WORK)
    return brief(judge(pairs, crossed(pairs, trees, SEED)))


def test_1() -> dict:
    table = load("test", Choice())
    return question_1(table, *TEST, panel=table)


def test_main(trees: Trees, spread: dict) -> dict:
    train_table, table = load("work", Choice()), load("test", Choice())
    pairs = make_pairs(table, Choice(), *TEST)
    train = make_pairs(train_table, Choice(), *WORK)
    forecasts = Fitted.fit(train, trees, SEED).forecast(pairs)
    weighted = replace(pairs, weight=pairs.weight * returning(train_table, pairs))
    return {
        "question_2": judge(pairs, forecasts, spread),
        "covered_by_group": {
            name: cover_by_group(pairs, forecasts[name], {key: spread[key][name] for key in spread})
            for name in ("no_change", "blend", "trees")
        },
        "plain_gains": plain_gains(train, pairs),
        "weighted": brief(judge(weighted, forecasts)),
    }


def test_3() -> dict:
    table = load("test", Choice())
    return question_3(make_pairs(table, Choice(), *TEST), table)


def test_disappear() -> dict:
    return disappear(load("test", Choice()), *TEST)


def test_choice(choice: Choice, trees: Trees) -> dict:
    known = make_pairs(load("work", choice), choice, *WORK)
    pairs = make_pairs(load("test", choice), choice, *TEST)
    return brief(judge(pairs, Fitted.fit(known, trees, SEED).forecast(pairs)))


WEIGHTED = "Weighted by the chance to return"


def working_part(pool: Executor, clock: Clock) -> tuple[dict, Trees, dict]:
    first, second = pool.submit(work_1), pool.submit(work_3)
    judged = list(pool.map(try_trees, GRID))
    errors = [
        float(np.mean([item["models"]["trees"]["error"] for item in found.values()]))
        for found in judged
    ]
    best = int(np.argmin(errors))
    trees = GRID[best]
    clock("working part: choice of the trees")
    choices = [choice for choice in CHOICES if choice.pairs != "from_2024"]
    main = pool.submit(work_main, trees)
    checks = pool.submit(work_checks, trees)
    others = [pool.submit(work_choice, choice, trees) for choice in choices]
    result = {
        "question_1": first.result(),
        "trees": {
            "grid": [
                asdict(item) | {"error": error} for item, error in zip(GRID, errors, strict=True)
            ],
            "chosen": asdict(trees),
            "validation": brief(judged[best]),
        },
        "question_2": main.result()["question_2"],
        "question_3": second.result(),
        **checks.result(),
        "choices": {WEIGHTED: main.result()["weighted"]}
        | {item.name: found.result() for item, found in zip(choices, others, strict=True)},
    }
    clock("working part: the rest")
    return result, trees, main.result()["spread"]


def test_part(pool: Executor, trees: Trees, spread: dict, clock: Clock) -> dict:
    first, third = pool.submit(test_1), pool.submit(test_3)
    main, gone = pool.submit(test_main, trees, spread), pool.submit(test_disappear)
    others = [pool.submit(test_choice, choice, trees) for choice in CHOICES]
    result = {
        "question_1": first.result(),
        "question_2": main.result()["question_2"],
        "covered_by_group": main.result()["covered_by_group"],
        "plain_gains": main.result()["plain_gains"],
        "question_3": third.result(),
        "disappear": gone.result(),
        "choices": {WEIGHTED: main.result()["weighted"]}
        | {item.name: found.result() for item, found in zip(CHOICES, others, strict=True)},
    }
    clock("test part")
    return result


def workers() -> ProcessPoolExecutor:
    """Processes with one thread each: the same numbers on every computer, two threads left free."""
    for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "POLARS_MAX_THREADS"):
        os.environ[name] = "1"
    return ProcessPoolExecutor(max(1, min(10, (os.cpu_count() or 4) - 2)))


# --- the command -----------------------------------------------------------------------------


def git(*words: str) -> str:
    return subprocess.run(
        ["git", *words], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()


def open_test(reason: str) -> dict:
    """Write down the opening with the commit of the code. Changed code is refused; committed
    changes after the first opening are not, so they show in this log and in the protocol."""
    if git("status", "--porcelain", "--", *CODE):
        sys.exit("The test part opens only with committed code: " + ", ".join(CODE))
    earlier = OPENINGS.read_text(encoding="utf-8").splitlines() if OPENINGS.exists() else []
    entry = {
        "opening": len(earlier) + 1,
        "at": datetime.now(UTC).isoformat(timespec="seconds"),
        "commit": git("log", "-1", "--format=%h", "--", *CODE),
        "reason": reason,
    }
    with OPENINGS.open("a", encoding="utf-8") as file:
        file.write(json.dumps(entry) + "\n")
    return entry


def rounded(value):
    if isinstance(value, dict):
        return {key: rounded(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [rounded(item) for item in value]
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, float | np.floating):
        # The pace between two meets a few days apart gives numbers without a meaning.
        return round(float(value), 4) if np.isfinite(value) and abs(value) < 1e6 else None
    if isinstance(value, np.integer):
        return int(value)
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--open-test", action="store_true", help="also compute the test part")
    parser.add_argument("--reason", default="repetition", help="written down with the opening")
    parser.add_argument("--report-only", action="store_true", help="charts and text from the JSON")
    options = parser.parse_args()
    if not options.report_only:
        clock = Clock()
        found = data.sha256(options.archive)
        if found != ARCHIVE_SHA256:
            print(f"Another version of the data ({found}): the numbers will differ.")
        opening = open_test(options.reason) if options.open_test else None
        source = prepare(options.archive)
        clock("data read, cleaned and split")
        with workers() as pool:
            work, trees, spread = working_part(pool, clock)
            test = test_part(pool, trees, spread, clock) if opening else None
        results = {
            "manifest": {
                "inputs": "empirical: OpenPowerlifting, public domain",
                "file": source["file"],
                "sha256": found,
                "code": git("log", "-1", "--format=%h", "--", *CODE),
                "seed": SEED,
                "bootstrap_samples": SAMPLES,
                "results_in_a_window": LAGS,
                "libraries": {
                    name: version(name)
                    for name in ("numpy", "polars", "scipy", "scikit-learn", "matplotlib")
                },
            },
            "steps": source["steps"],
            "work": work,
        }
        if test:
            results["test"] = test
        RESULTS.parent.mkdir(exist_ok=True)
        target = RESULTS if opening else LOCAL / "working-results.json"
        text = json.dumps(rounded(results), indent=1, ensure_ascii=False, allow_nan=False)
        target.write_bytes((text + "\n").encode())
        (LOCAL / "last-run.json").write_text(json.dumps(clock.steps, indent=1), encoding="utf-8")
        if not opening:
            print(f"Written: {target}. The test part stays closed.")
            return
    results = json.loads(RESULTS.read_text(encoding="utf-8"))
    opl_figures.draw(results, RESULTS.parent)
    opl_report.write(results, ROOT / "research" / "openpowerlifting.md")


if __name__ == "__main__":
    main()
