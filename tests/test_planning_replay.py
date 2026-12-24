"""The planning replay: an independent limit checker, no look-ahead and private output rules."""

import importlib.util
import sys
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from types import ModuleType

import pytest
from ast_app.analytics.progression import Reason
from ast_app.config import ROOT_DIR, Settings
from ast_app.domain import Mechanics
from ast_app.identity import current_user_id
from ast_app.planning import DEFAULT_PLAN_CONFIG, WorkoutProposal, WorkoutSize, propose_workout


def load_script(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, ROOT_DIR / "research" / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


tool = load_script("planning_replay")


@pytest.fixture(scope="module")
def demo():
    history, module = tool.demo_history(user_id=current_user_id(), settings=Settings())
    return history, module.DEFAULT_END + timedelta(days=2)


@pytest.fixture(scope="module")
def proposal(demo) -> WorkoutProposal:
    history, day = demo
    return propose_workout(
        history.observations,
        history.catalog,
        as_of=day,
        size=WorkoutSize(exercises=5, sets=3, sessions_per_week=3.5),
        **history.options,
    )


def swapped(proposal: WorkoutProposal, position: int, **changes: object) -> WorkoutProposal:
    """The proposal with one item's candidate changed, as a wrong planner could return it."""
    item = proposal.items[position]
    items = list(proposal.items)
    items[position] = replace(item, candidate=replace(item.candidate, **changes))
    return replace(proposal, items=tuple(items))


def broken(proposal: WorkoutProposal, history) -> str:
    return "; ".join(tool.violations(proposal, history.observations, history.catalog))


def test_the_checker_accepts_a_correct_proposal(demo, proposal: WorkoutProposal) -> None:
    assert len(proposal.items) == 5
    assert broken(proposal, demo[0]) == ""


def test_the_checker_finds_every_broken_limit(demo, proposal: WorkoutProposal) -> None:
    history, day = demo
    items = proposal.items
    first = items[0].candidate
    doubled = replace(proposal, items=(*items[:-1], items[0]))
    assert "an exercise appears twice" in broken(doubled, history)
    assert "pattern" in broken(doubled, history) and "main region" in broken(doubled, history)
    assert "more exercises than asked for" in broken(
        replace(proposal, items=(*items, items[0])), history
    )
    assert "weighted sets for" in broken(swapped(proposal, 0, sets=9), history)
    # An exercise that nobody logged and that is not on the basic list.
    logged = {item.key.exercise_id for item in history.observations}
    new = next(
        entry
        for entry in history.catalog
        if entry.exercise_id not in logged | set(DEFAULT_PLAN_CONFIG.basic_exercises)
        and any(share.role == "primary" for share in entry.muscles)
    )
    wrong = swapped(
        proposal,
        0,
        exercise=new,
        key=replace(first.key, exercise_id=new.exercise_id, equipment_id=None),
        load_kg=Decimal(50),
    )
    text = broken(wrong, history)
    assert "neither in the history nor a basic exercise" in text
    assert "has a load without history" in text
    # The same proposal on the day after its main regions were trained.
    done = tool.perform(proposal, "done")
    later = replace(proposal, as_of=day + timedelta(days=1))
    assert "trained today or yesterday" in "; ".join(
        tool.violations(later, [*history.observations, *done], history.catalog)
    )
    # Discomfort in the last session of an exercise holds it for 14 days.
    recent = next(
        item.exercise_id
        for item in items
        if any(
            seen.key.exercise_id == item.exercise_id and (day - seen.performed_on).days <= 14
            for seen in history.observations
        )
    )
    hurt = [
        replace(item, discomfort=3) if item.key.exercise_id == recent else item
        for item in history.observations
    ]
    assert f"{recent} is held for discomfort" in "; ".join(
        tool.violations(proposal, hurt, history.catalog)
    )


def test_the_checker_finds_a_third_leg_exercise_and_a_heavy_start(demo) -> None:
    history, day = demo
    neglected = tool.without_leg_work(history, since=day - timedelta(days=56))
    found = propose_workout(
        neglected.observations,
        neglected.catalog,
        as_of=day,
        size=WorkoutSize(exercises=5, sets=3, sessions_per_week=3.5),
        **neglected.options,
    )
    legs = [i for i, item in enumerate(found.items) if item.candidate.area.slug == "legs_glutes"]
    assert len(legs) == 2 and broken(found, neglected) == ""
    assert "too much work" in broken(swapped(found, legs[0], sets=3), neglected)
    assert "too much work" in broken(swapped(found, legs[0], target_rir=2), neglected)
    other = next(
        entry
        for entry in history.catalog
        if tool.LEG_MUSCLES & set(tool._primary(entry))
        and entry.mechanics == Mechanics.ISOLATION
        and entry.exercise_id not in found.exercise_ids
    )
    upper = next(i for i in range(len(found.items)) if i not in legs)
    key = replace(found.items[upper].candidate.key, exercise_id=other.exercise_id)
    third = swapped(found, upper, exercise=other, key=key, load_kg=None)
    assert "3 exercises for legs and glutes" in broken(third, neglected)


def without(proposal: WorkoutProposal, place: str) -> WorkoutProposal:
    """The proposal without any exercise for a place, also one that took a free place."""
    regions = next(item.regions for item in DEFAULT_PLAN_CONFIG.skeleton if item.slug == place)
    return replace(
        proposal, items=tuple(i for i in proposal.items if not i.candidate.trains(regions))
    )


def logged_set(history, exercise_id: str):
    """One counted set of an exercise in the demo."""
    return next(
        item
        for item in history.observations
        if item.key.exercise_id == exercise_id and tool.volume_exclusion(item) is None
    )


def test_the_checker_finds_an_empty_place_and_a_wrong_turn(demo, proposal) -> None:
    history, day = demo
    for place in ("legs_glutes", "chest", "back", "arms_shoulders"):
        found = broken(without(proposal, place), history)
        assert f"the place {place} is empty without a reason" in found
        note = Reason("place_unfilled", (("place", place), ("why", "discomfort")))
        said = replace(without(proposal, place), notes=(note,))
        assert f"{place} is empty although an exercise is available" in broken(said, history)
    # The arms exercise of the turn trained again yesterday, by a workout the planner did not see.
    position = next(i for i, item in enumerate(proposal.items) if item.place == "arms_shoulders")
    own = proposal.items[position]
    any_set = logged_set(history, proposal.items[0].exercise_id)
    logged = replace(any_set, key=own.candidate.key)
    late = replace(logged, performed_on=day - timedelta(days=2), workout_id="late", set_id="late")
    text = "; ".join(tool.violations(proposal, [*history.observations, late], history.catalog))
    assert f"{own.candidate.main_region} takes the turn of" in text


def test_the_checker_finds_an_exercise_in_a_third_workout_in_a_row(demo, proposal) -> None:
    history, day = demo
    chest = next(item for item in proposal.items if item.place == "chest")
    logged = logged_set(history, chest.exercise_id)
    again = [
        replace(
            logged, performed_on=day - timedelta(days=2), workout_id=f"late-{n}", set_id=f"late-{n}"
        )
        for n in range(2)
    ]
    text = "; ".join(tool.violations(proposal, [*history.observations, *again], history.catalog))
    assert "would be in three workouts in a row" in text


def test_the_demo_replay_breaks_no_limit_and_reads_no_later_sets(demo) -> None:
    history, _ = demo
    origins = tool.replay(history)
    assert len(origins) > 40
    assert [text for origin in origins for text in origin.broken] == []
    # Decision 4: the heuristic stays unless the gap passes 5% on more than 10% of the dates.
    gaps = [tool.gap(origin) for origin in origins]
    assert sum(gap > 0.05 for gap in gaps) <= 0.1 * len(gaps)
    # The last third of the history removed: every earlier proposal stays the same.
    cut = origins[len(origins) * 2 // 3].day
    shorter = replace(
        history, observations=tuple(i for i in history.observations if i.performed_on <= cut)
    )
    assert [(o.day, o.proposal) for o in tool.replay(shorter)] == [
        (o.day, o.proposal) for o in origins if o.day <= cut
    ]


def test_consecutive_proposals_break_no_limit_and_bring_neglected_legs_back(demo) -> None:
    history, day = demo
    neglected = tool.without_leg_work(history, since=day - timedelta(days=56))
    workouts, done = tool.simulate(neglected, start=day, workouts=8)
    assert [text for item in workouts for text in item.broken] == []
    gaps = {(b.day - a.day).days for a, b in zip(workouts, workouts[1:], strict=False)}
    assert len(gaps) == 1
    rows = {
        row[0]: row for row in tool.balance_rows(neglected, done, workouts, DEFAULT_PLAN_CONFIG)
    }
    for region in ("glutes", "quadriceps", "hamstrings", "calves"):
        assert float(rows[region][3]) == 0 < float(rows[region][4])


def test_a_private_report_stays_out_of_the_repository(tmp_path: Path) -> None:
    source = tmp_path / "ast.sqlite3"
    tool.base.seed_demo_module().create_demo_database(source)
    before = source.read_bytes()
    with pytest.raises(SystemExit, match="inside the repository"):
        tool.run(source, ROOT_DIR / "research" / "own.md", user_id=current_user_id())
    with pytest.raises(SystemExit, match="is a database"):
        tool.run(source, source, user_id=current_user_id())
    output = tool.run(
        source, tmp_path / "own.md", user_id=current_user_id(), start=tool.date(2026, 12, 18)
    )
    text = output.read_text(encoding="utf-8")
    assert text.count("### Workout ") == tool.SIMULATED_OWN_WORKOUTS
    assert text.count("Broken limits: 0.") == tool.SIMULATED_OWN_WORKOUTS
    assert "Private: personal training data" in text and str(source) not in text
    assert source.read_bytes() == before
    again = tool.run(
        source, tmp_path / "again.md", user_id=current_user_id(), start=tool.date(2026, 12, 18)
    )
    assert again.read_text(encoding="utf-8") == text
