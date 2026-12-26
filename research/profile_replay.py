"""Replay of the training profiles (V0.5b): Hybrid, Strength, Hypertrophy and Maintenance.

By default the script builds the synthetic demo database in a temporary folder and writes
``research/profile-replay.md``. Each profile proposes a workout for every training date and gives a
target for every session of the same history, always from the earlier sets only. The report gives,
beside each other for the four profiles:

- broken limits, found by the independent checker of ``planning_replay.py`` (must be 0);
- the gap to the exact optimum, and how much the proposals change when a value changes by 20%;
- the targets compared with those of Hybrid on the same dates;
- an example workout, and what twelve workouts done as proposed would add to each region.

The history followed no profile, so nothing here says that one of them trains better.

With ``--database`` the script opens your database read-only. That report holds your training data,
so it is written to ``.ast-local/profile-replay.md`` or outside the repository.
"""

import argparse
import statistics
import sys
import tempfile
from collections import Counter
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from ast_app.analytics.progression import Action
from ast_app.config import ROOT_DIR, Settings
from ast_app.domain import ProfileName
from ast_app.identity import current_user_id
from ast_app.planning.profiles import PROFILES, plan_rules, progression_rules

sys.path.insert(0, str(Path(__file__).parent))
import planning_replay as planning

base = planning.base
table, share, number = base.table, base.share, planning.number

DEMO_REPORT = ROOT_DIR / "research" / "profile-replay.md"
PRIVATE_REPORT = ROOT_DIR / ".ast-local" / "profile-replay.md"
SIMULATED = 12
NAMES = {name: name.value.capitalize() for name in ProfileName}
HEADER = tuple(NAMES[name] for name in ProfileName)


@dataclass(frozen=True, slots=True)
class Result:
    """What one profile gives on a history."""

    origins: list[planning.Origin]
    changes: list[planning.Sensitivity]
    steps: list[Any]
    example: planning.SimulatedWorkout
    workouts: list[planning.SimulatedWorkout]
    balance: list[tuple[object, ...]]


def history_for(history: planning.History, name: ProfileName) -> planning.History:
    options = {**history.options, "progression": progression_rules(name)}
    return replace(history, options=options, sets=PROFILES[name].sets)


def examine(
    name: ProfileName,
    history: planning.History,
    inputs: Any,
    start: date,
) -> Result:
    rules = plan_rules(name)
    own = history_for(history, name)
    origins = planning.replay(own, rules)
    workouts, done = planning.simulate(own, start=start, workouts=SIMULATED, config=rules)
    return Result(
        origins=origins,
        changes=planning.sensitivity(origins, rules),
        steps=base.replay(history.observations, inputs, config=progression_rules(name)),
        example=workouts[0],
        workouts=workouts,
        balance=planning.balance_rows(own, done, workouts, rules),
    )


def examine_all(history: planning.History, inputs: Any, start: date) -> dict[ProfileName, Result]:
    """One process for each profile, because the exact optimum takes most of the time."""
    with ProcessPoolExecutor(max_workers=len(ProfileName)) as pool:
        found = {name: pool.submit(examine, name, history, inputs, start) for name in ProfileName}
        return {name: item.result() for name, item in found.items()}


# Rendering.


def by_profile(results: dict[ProfileName, Result], value: Callable[[Result], object]) -> list[Any]:
    return [value(results[name]) for name in ProfileName]


def value_rows() -> list[tuple[object, ...]]:
    def limits(name: ProfileName) -> str:
        found = PROFILES[name].map_limits
        return f"{found[0]} / {found[1]}" if found else "AST, 10 / 20"

    def hashes(name: ProfileName) -> str:
        return f"{plan_rules(name).version}, {plan_rules(name).payload_hash()[:12]}"

    return [
        ("Version", *(PROFILES[name].version for name in ProfileName)),
        ("Rules of the proposal, configuration", *(hashes(name) for name in ProfileName)),
        (
            "Rules of the targets, configuration",
            *(
                f"{progression_rules(name).version}, {progression_rules(name).payload_hash()[:12]}"
                for name in ProfileName
            ),
        ),
        ("Sets per exercise", *(PROFILES[name].sets or "as before" for name in ProfileName)),
        ("Map: moderate from / high above", *(limits(name) for name in ProfileName)),
    ]


def proposal_rows(results: dict[ProfileName, Result]) -> list[tuple[object, ...]]:
    hybrid = [set(item.proposal.exercise_ids) for item in results[ProfileName.HYBRID].origins]

    def gaps(result: Result) -> list[float]:
        return [planning.gap(item) for item in result.origins]

    def other(result: Result) -> str:
        pairs = zip(result.origins, hybrid, strict=True)
        changed = sum(set(item.proposal.exercise_ids) != ids for item, ids in pairs)
        return share(changed, len(hybrid))

    def sets(result: Result) -> str:
        totals = [
            sum(item.candidate.sets for item in found.proposal.items) for found in result.origins
        ]
        return number(statistics.mean(totals))

    measures: list[tuple[str, Callable[[Result], object]]] = [
        ("Proposals", lambda r: len(r.origins)),
        ("Broken limits (independent checker)", lambda r: sum(len(o.broken) for o in r.origins)),
        ("Equal to the optimum", lambda r: share(sum(g < 1e-9 for g in gaps(r)), len(r.origins))),
        ("Mean gap", lambda r: f"{statistics.mean(gaps(r)):.2%}"),
        ("Largest gap", lambda r: f"{max(gaps(r)):.2%}"),
        ("Gap above 5%", lambda r: share(sum(g > 0.05 for g in gaps(r)), len(r.origins))),
        ("Other exercises than Hybrid", other),
        ("Working sets in a workout, mean", sets),
    ]
    return [(label, *by_profile(results, value)) for label, value in measures]


def region_rows(results: dict[ProfileName, Result]) -> list[tuple[object, ...]]:
    """How often each region was the first primary muscle of a proposed exercise."""
    counts = by_profile(
        results,
        lambda r: Counter(i.candidate.main_region for o in r.origins for i in o.proposal.items),
    )
    return [
        (planning.region_name(region.slug), *(found[region.slug] for found in counts))
        for region in planning.REGIONS
        if any(found[region.slug] for found in counts)
    ]


def sensitivity_rows(results: dict[ProfileName, Result]) -> list[tuple[object, ...]]:
    def changed(result: Result) -> str:
        found = result.changes
        return share(sum(e.changed for e in found), sum(e.origins for e in found))

    def items(result: Result) -> str:
        found = result.changes
        return share(sum(e.replaced_items for e in found), sum(e.items for e in found))

    def largest(result: Result) -> str:
        found = sorted(result.changes, key=lambda e: (-e.changed, e.label))[:3]
        return "<br>".join(f"{e.label}: {share(e.changed, e.origins)}" for e in found)

    return [
        ("Proposals changed, over all changes", *by_profile(results, changed)),
        ("Items replaced, over all changes", *by_profile(results, items)),
        ("The three largest", *by_profile(results, largest)),
    ]


ACTIONS = (
    ("More load", {Action.INCREASE_LOAD}),
    ("One more repetition", {Action.INCREASE_REPS}),
    ("Load worked out again for the range", {Action.RECALIBRATE}),
    ("Less load after a break", {Action.RECALIBRATE_BREAK}),
    ("Less load or fewer sets after a decline", {Action.DECREASE_LOAD, Action.HOLD_DECLINE}),
)


def target_rows(results: dict[ProfileName, Result]) -> list[tuple[object, ...]]:
    """The targets of each profile beside those of Hybrid for the same group and date."""
    hybrid = {
        (step.key, step.performed_on): step.recommendation.target
        for step in results[ProfileName.HYBRID].steps
    }

    def given(result: Result) -> list[Any]:
        return [step for step in result.steps if step.recommendation.target is not None]

    def loads(result: Result) -> str:
        ratios = [
            float(step.recommendation.target.load_kg / other.load_kg)
            for step in given(result)
            if (other := hybrid[step.key, step.performed_on]) is not None
            and other.load_kg
            and step.recommendation.target.load_kg
            and (step.recommendation.target.rep_low, step.recommendation.target.rep_high)
            != (other.rep_low, other.rep_high)
        ]
        return f"{statistics.median(ratios) - 1:+.1%} ({len(ratios)})" if ratios else "–"

    def rise(result: Result) -> str:
        """The largest rise of a load worked out again, against the last working load."""
        found = [
            float(item.target.load_kg / item.last_session.working_load) - 1
            for item in (step.recommendation for step in given(result))
            if item.action == Action.RECALIBRATE
            and item.target.load_kg
            and item.last_session.working_load
        ]
        return f"{max(found):+.1%}" if found and max(found) > 0 else "–"

    rows: list[tuple[object, ...]] = [("Targets", *by_profile(results, lambda r: len(given(r))))]
    for label, actions in ACTIONS:
        rows.append(
            (
                label,
                *by_profile(
                    results,
                    lambda r, wanted=actions: share(
                        sum(step.recommendation.action in wanted for step in given(r)),
                        len(given(r)),
                    ),
                ),
            )
        )
    return [
        *rows,
        (
            "Load against Hybrid where the range differs, median (targets)",
            *map(loads, results.values()),
        ),
        (
            "Largest rise of a load worked out again, against the last session",
            *map(rise, results.values()),
        ),
    ]


def balance_table(results: dict[ProfileName, Result]) -> list[str]:
    """The weighted sets a week in the simulated workouts, by region."""
    rows = zip(*by_profile(results, lambda r: r.balance), strict=True)
    return table(("Region", *HEADER), ((row[0][0], *(item[4] for item in row)) for row in rows))


def render(
    results: dict[ProfileName, Result],
    names: dict[str, str],
    manifest: dict[str, str],
    *,
    private: bool,
) -> str:
    first = results[ProfileName.HYBRID].example.day
    broken = sum(len(w.broken) for result in results.values() for w in result.workouts)
    intro = (
        "Private: personal training data. "
        if private
        else "The history is synthetic and was not generated by these rules. "
    )
    lines = [
        "# Training profiles on " + ("your history" if private else "the demo history"),
        "",
        "Generated by [profile_replay.py](profile_replay.py). The profiles and their values are in "
        "[the V0.5 plan](../docs/plans/V0.5.md), section 9. "
        + intro
        + "It followed no profile, so nothing here says that one of them trains better.",
        "",
        *table(("Manifest", "Value"), manifest.items()),
        "",
        "## Values",
        "",
        *table(("Value", *HEADER), value_rows()),
        "",
        "## Proposals",
        "",
        f"One proposal per training date after the first {planning.WARM_UP_DAYS} days, each from "
        "the sets before that date. The optimum is the best selection of the same candidates under "
        "the same limits.",
        "",
        *table(("Measure", *HEADER), proposal_rows(results)),
        "",
        "Exercises by their main region, over all proposals:",
        "",
        *table(("Region", *HEADER), region_rows(results)),
        "",
        "## Sensitivity",
        "",
        f"Each of the {len(results[ProfileName.HYBRID].changes)} changes moves one value by "
        f"{planning.CHANGE:.0%}, at every date.",
        "",
        *table(("Measure", *HEADER), sensitivity_rows(results)),
        "",
        "## Targets",
        "",
        "One target per session of every comparison group, from the earlier sets. A saved range is "
        "not assumed, so the recalibration that a change of the profile can start is not in here.",
        "",
        *table(("Measure", *HEADER), target_rows(results)),
        "",
        f"## Workouts on {first.isoformat()}",
        "",
        "The next workout after the history with each profile.",
        "",
    ]
    for name in ProfileName:
        lines += planning.workout_section(results[name].example, NAMES[name], names, ())
    lines += [
        "## Weighted sets per week and region",
        "",
        f"In {SIMULATED} consecutive workouts, each done exactly as proposed. Broken limits: "
        f"{broken}.",
        "",
        *balance_table(results),
        "",
    ]
    return "\n".join(lines)


def run(
    database: Path | None,
    output: Path,
    *,
    user_id: str,
    start: date | None = None,
    settings: Settings | None = None,
) -> Path:
    settings = settings or Settings()
    output = base.check_output(output, private=database is not None, database=database)
    with tempfile.TemporaryDirectory(prefix="ast-profiles-") as folder:
        if database is None:
            demo = base.seed_demo_module()
            source = Path(folder) / "ast-demo.sqlite3"
            demo.create_demo_database(source)
            start = start or demo.DEFAULT_END + timedelta(days=2)
            manifest = {
                "input": base.DEMO_LABEL,
                "seed": str(demo.DEFAULT_SEED),
                "end date": demo.DEFAULT_END.isoformat(),
            }
        else:
            source = database
            start = start or date.today()
            manifest = {"input": base.OWN_LABEL, "first workout": start.isoformat()}
        history = planning.load_history(source, user_id=user_id, settings=settings)
        engine = base.read_only_engine(source)
        try:
            _, inputs = base.load_inputs(engine, user_id=user_id, settings=settings)
        finally:
            engine.dispose()
    manifest["base commit (HEAD)"] = base.commit()
    results = examine_all(history, inputs, start)
    report = render(results, dict(history.names), manifest, private=database is not None)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(report, encoding="utf-8", newline="\n")
    return output


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--database", type=Path, help="SQLite database to read (read-only)")
    parser.add_argument("--output", type=Path, help="Markdown report to write")
    parser.add_argument("--date", type=date.fromisoformat, help="Date of the example workout")
    options = parser.parse_args(argv)
    default = DEMO_REPORT if options.database is None else PRIVATE_REPORT
    written = run(
        options.database,
        options.output or default,
        user_id=current_user_id(),
        start=options.date,
    )
    print(f"Wrote {written}.")


if __name__ == "__main__":
    main()
