"""The replay of a careful start: no look ahead, conversions, thresholds and private output."""

import importlib.util
import sys
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from types import ModuleType

import pytest
from ast_app.config import ROOT_DIR, Settings
from ast_app.domain import Execution, LoadingConvention
from ast_app.identity import current_user_id


def load_script(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, ROOT_DIR / "research" / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


tool = load_script("careful_start_replay")


@pytest.fixture(scope="module")
def history():
    found, _ = tool.planning.demo_history(user_id=current_user_id(), settings=Settings())
    return found


@pytest.fixture(scope="module")
def data(history):
    return tool.data_of(history)


def test_an_estimate_reads_only_earlier_workouts_of_other_exercises(history, data) -> None:
    cases = tool.cases(data)
    assert cases
    case = cases[len(cases) // 2]
    name, day = case.target.variant.exercise_id, case.target.performed_on
    assert case.source.exercise_id != name
    # Without the exercise's other sessions and without anything from that day on, nothing changes.
    kept = tuple(
        item
        for item in history.observations
        if (item.key.exercise_id == name and item.performed_on == day)
        or (item.key.exercise_id != name and item.performed_on < day)
    )
    again = tool.cases(tool.data_of(replace(history, observations=kept)))
    [same] = [item for item in again if item.target.variant == case.target.variant]
    assert (same.source, same.estimated, same.start_load) == (
        case.source,
        case.estimated,
        case.start_load,
    )


def test_one_first_session_for_each_exercise(data) -> None:
    first = [item for item in tool.cases(data) if item.first]
    assert len(first) == len({item.target.variant.exercise_id for item in first})


@pytest.mark.parametrize(
    ("convention", "execution", "sides"),
    [
        (LoadingConvention.TOTAL, Execution.BILATERAL, 1),
        (LoadingConvention.PER_HAND, Execution.BILATERAL, 2),
        (LoadingConvention.PER_HAND, Execution.UNILATERAL, 2),
        (LoadingConvention.TOTAL, Execution.UNILATERAL, 2),
    ],
)
def test_loads_are_compared_for_both_sides_together(convention, execution, sides: int) -> None:
    assert tool.sides(tool.Variant("x", convention, execution)) == sides


def test_an_old_source_gives_no_strength(data) -> None:
    own = next(iter(data.series.values()))
    last = own[-1].performed_on
    assert tool.level(own, last + timedelta(days=tool.SOURCE_DAYS)) is not None
    assert tool.level(own, last + timedelta(days=tool.SOURCE_DAYS + 1)) is None
    assert tool.level(own, own[0].performed_on) is None


def test_the_rule_of_the_plan_uses_the_lowest_estimate(data) -> None:
    pairs = tool.cases(data, all_sources=True)
    for item in tool.lowest(pairs):
        others = [
            other.estimated
            for other in pairs
            if (other.target.variant, other.target.performed_on)
            == (item.target.variant, item.target.performed_on)
        ]
        assert item.estimated == min(others)


def test_the_thresholds() -> None:
    good = tool.Summary(
        cases=10,
        exercises=10,
        median_error=-0.1,
        median_absolute=0.12,
        largest_over=0.2,
        too_heavy=1,
        largest_too_heavy=0.05,
        share_of_careful=0.8,
    )
    assert (good.verdict, good.design_verdict) == ("passes", "passes")
    assert replace(good, exercises=4).verdict == "too few cases"
    assert replace(good, exercises=9).design_verdict == "too few cases"
    assert replace(good, median_absolute=0.16).verdict == "fails: error"
    assert replace(good, median_absolute=0.16).design_verdict == "passes"
    assert replace(good, share_of_careful=0.5).design_verdict == "fails: too light to help"
    for changed in (replace(good, too_heavy=2), replace(good, largest_too_heavy=0.11)):
        assert changed.verdict.startswith("fails") and changed.design_verdict.startswith("fails")


def test_a_private_report_stays_out_of_the_repository(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="inside the repository"):
        tool.run(
            tmp_path / "own.sqlite3",
            ROOT_DIR / "research" / "careful-start-replay.md",
            user_id=current_user_id(),
        )


def test_the_second_load_is_read_from_the_first_session_only(data) -> None:
    found = tool.second_loads(data)
    assert found
    # Without any later session the same loads are compared with the same second session.
    early = replace(data, series={variant: own[:2] for variant, own in data.series.items()})
    assert tool.second_loads(early) == found
    single = replace(data, series={variant: own[:1] for variant, own in data.series.items()})
    assert tool.second_loads(single) == []
