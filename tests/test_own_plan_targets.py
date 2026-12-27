"""The steps to the target loads of an own plan (DECISIONS 097).

Synthetic data only. A target shows the way and decides nothing: the last tests compare the
workouts of a plan with targets and of the same plan without them.
"""

from collections.abc import Callable
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from ast_app import goals, next_workout, progression
from ast_app.analytics import ComparisonKey
from ast_app.analytics.loads import load_scale
from ast_app.analytics.model import DEFAULT_PROGRESSION_CONFIG
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.domain import EquipmentType, Execution, LoadingConvention
from ast_app.forecasting import GoalSpec, GoalType
from ast_app.forecasting.target_path import target_path
from ast_app.models import TrainingPlanItem
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_own_plan_proposals import DAY, THREE_DAYS, demo, demo_settings, from_text, get, train
from test_own_plans_api import API, BENCH, CURL, PULL_UP, ROW, SQUAT, line, send

__all__ = ["demo", "demo_settings"]

ASSISTED, WEIGHTED = "Assisted Pull-Up", "Weighted Pull-Up"
START = date(2026, 6, 1)
KEY = ComparisonKey(
    exercise_id="1",
    equipment_id=None,
    loading_convention=LoadingConvention.TOTAL,
    execution=Execution.BILATERAL,
)


@pytest.fixture
def exercises(
    client: TestClient, run_seed: Callable[[], int], set_today: Callable[..., None]
) -> dict[str, str]:
    assert run_seed() > 0
    set_today(START + timedelta(days=60), goals, next_workout, progression)
    found = client.get(f"{API}/exercises", params={"limit": 200}).json()
    return {item["canonical_name"]: item["id"] for item in found}


def log(
    client: TestClient,
    day: int,
    exercise_id: str,
    *sets: tuple[float | None, int],
    convention: str | None = None,
    equipment_id: str | None = None,
) -> dict:
    """A workout ``day`` days after the start with these loads and repetitions."""
    library = client.get(f"{API}/exercises", params={"limit": 200}).json()
    [entry] = [item for item in library if item["id"] == exercise_id]
    done = [
        {
            "set_type": "working",
            "status": "completed",
            "weight_kg": load,
            "repetitions": reps,
            "rir": 2,
        }
        for load, reps in sets
    ]
    return send(
        client,
        "POST",
        "/workouts",
        {
            "title": "Synthetic workout",
            "performed_on": (START + timedelta(days=day)).isoformat(),
            "status": "completed",
            "exercises": [
                {
                    "exercise_id": exercise_id,
                    "equipment_id": equipment_id,
                    "loading_convention": convention or entry["loading_convention"],
                    "execution": entry["execution"],
                    "sets": done,
                }
            ],
        },
    )


def one_module(client: TestClient, *items: dict, **changes: object) -> dict:
    payload = {
        "name": "Synthetic plan",
        "order": ["A"],
        "activate": True,
        "modules": [{"label": "A", "items": list(items)}],
    }
    return send(client, "POST", "/plans", payload | changes)


def saved_with(client: TestClient, plan: dict, *items: dict) -> dict:
    current = send(client, "GET", f"/plans/{plan['id']}")
    payload = {
        "name": plan["name"],
        "order": ["A"],
        "revision": current["revision"],
        "modules": [{"label": "A", "items": list(items)}],
    }
    return send(client, "PUT", f"/plans/{plan['id']}", payload)


def targets(client: TestClient, plan: dict, day: int = 60) -> list[dict]:
    as_of = (START + timedelta(days=day)).isoformat()
    return get(client, f"/plans/{plan['id']}/targets", as_of=as_of)["targets"]


def steps(target: dict) -> list[tuple[float, str | None]]:
    return [
        (item["load_kg"], item["done"]["performed_on"] if item["done"] else None)
        for item in target["steps"]
    ]


def on(day: int) -> str:
    return (START + timedelta(days=day)).isoformat()


def test_the_way_goes_through_the_available_loads(
    client: TestClient, exercises: dict[str, str]
) -> None:
    bench = exercises[BENCH]
    log(client, 0, bench, (90, 6), (90, 6), (90, 5))
    # A heavier set with too few repetitions does not count.
    log(client, 3, bench, (92.5, 5), (100, 2))
    plan = one_module(client, line(bench, 3, "5-8", target_load_kg=100), line(exercises[ROW]))
    [found] = targets(client, plan)
    assert (found["module"], found["line"], found["exercise_name"]) == ("A", 0, BENCH)
    assert (found["state"], found["repetitions"]) == ("underway", 5)
    assert (found["start"]["weight_kg"], found["start"]["performed_on"]) == (92.5, on(3))
    assert steps(found) == [(95, None), (97.5, None), (100, None)]
    assert found["next_load_kg"] == 95

    log(client, 7, bench, (95, 5), (95, 5), (95, 4))
    log(client, 10, bench, (97.5, 4), (97.5, 3))
    [found] = targets(client, plan)
    # The way still begins where the target was written.
    assert found["start"]["weight_kg"] == 92.5
    assert steps(found) == [(95, on(7)), (97.5, None), (100, None)]
    assert (found["next_load_kg"], found["reached"]) == (97.5, None)
    # On an earlier day the later workouts are not known.
    [found] = targets(client, plan, 5)
    assert found["next_load_kg"] == 95


def test_a_reached_target_keeps_its_steps(client: TestClient, exercises: dict[str, str]) -> None:
    bench = exercises[BENCH]
    log(client, 0, bench, (95, 5))
    plan = one_module(client, line(bench, 3, "5-8", target_load_kg=100))
    # A harder load does the steps below it too.
    log(client, 7, bench, (102.5, 5))
    log(client, 9, bench, (105, 6))
    [found] = targets(client, plan)
    assert (found["state"], found["next_load_kg"]) == ("reached", None)
    assert (found["reached"]["weight_kg"], found["reached"]["performed_on"]) == (102.5, on(7))
    assert steps(found) == [(97.5, on(7)), (100, on(7))]


def test_a_target_below_the_present_result_has_no_steps(
    client: TestClient, exercises: dict[str, str]
) -> None:
    bench = exercises[BENCH]
    log(client, 0, bench, (100, 6))
    log(client, 3, bench, (110, 5))
    log(client, 7, bench, (105, 5))
    plan = one_module(client, line(bench, 3, "5-8", target_load_kg=100))
    [found] = targets(client, plan)
    assert (found["state"], found["steps"], found["next_load_kg"]) == ("done_before", [], None)
    # The best set from before the target says it, not the first that was enough.
    assert (found["reached"]["weight_kg"], found["reached"]["performed_on"]) == (110, on(3))
    log(client, 10, bench, (112.5, 5))
    [later] = targets(client, plan)
    assert (later["reached"], later["best"]) == (found["reached"], found["best"])
    assert {**later, "proposed_load_kg": found["proposed_load_kg"]} == found


def test_another_range_asks_for_other_sets(client: TestClient, exercises: dict[str, str]) -> None:
    bench = exercises[BENCH]
    log(client, 0, bench, (80, 9), (80, 8))
    log(client, 4, bench, (95, 5), (95, 5))
    plan = one_module(client, line(bench, 3, "5-8", target_load_kg=100))
    log(client, 8, bench, (97.5, 5))
    [found] = targets(client, plan)
    assert steps(found) == [(97.5, on(8)), (100, None)]

    changed = saved_with(client, plan, line(bench, 3, "8-12", target_load_kg=100))
    [found] = targets(client, plan)
    assert changed["revision"] == 2 and found["repetitions"] == 8
    # Eight repetitions were last done with 80 kg, so the way is longer.
    assert found["start"]["weight_kg"] == 80
    assert found["next_load_kg"] == 82.5
    assert steps(found)[-1] == (100, None)
    # Back at the old range the target is still the one from before the workout with 97.5 kg.
    saved_with(client, plan, line(bench, 4, "5-8", target_load_kg=100))
    [found] = targets(client, plan)
    assert steps(found) == [(97.5, on(8)), (100, None)]


def test_repetitions_that_were_never_done_begin_at_the_load_of_the_next_workout(
    client: TestClient, exercises: dict[str, str]
) -> None:
    bench = exercises[BENCH]
    log(client, 0, bench, (95, 5), (95, 5))
    plan = one_module(client, line(bench, 3, "10-12", target_load_kg=90))
    [found] = targets(client, plan)
    assert found["start"] is None and found["state"] == "underway"
    # A lighter load for more repetitions, by the rule for a changed range alone.
    assert found["proposed_load_kg"] < 90
    assert steps(found)[0] == (found["proposed_load_kg"], None)
    assert found["next_load_kg"] == found["proposed_load_kg"]
    assert steps(found)[-1] == (90, None)
    # The target is lighter than the load of the next workout: it is the only step.
    saved_with(client, plan, line(bench, 3, "10-12", target_load_kg=60))
    [found] = targets(client, plan)
    assert steps(found) == [(60, None)]


def test_a_new_target_begins_a_new_way(client: TestClient, exercises: dict[str, str]) -> None:
    bench = exercises[BENCH]
    log(client, 0, bench, (90, 5))
    plan = one_module(client, line(bench, 3, "5-8", target_load_kg=95))
    log(client, 7, bench, (95, 5))
    assert targets(client, plan)[0]["state"] == "reached"
    saved_with(client, plan, line(bench, 3, "5-8", target_load_kg=100))
    [found] = targets(client, plan)
    assert found["start"]["weight_kg"] == 95
    assert steps(found) == [(97.5, None), (100, None)]
    # Written again after it was reached, the old target was done before.
    saved_with(client, plan, line(bench, 3, "5-8", target_load_kg=95))
    assert targets(client, plan)[0]["state"] == "done_before"


def test_another_exercise_has_its_own_way(client: TestClient, exercises: dict[str, str]) -> None:
    bench, squat = exercises[BENCH], exercises[SQUAT]
    log(client, 0, bench, (90, 5))
    plan = one_module(client, line(bench, 3, "5-8", target_load_kg=100))
    saved_with(client, plan, line(squat, 3, "5-8", target_load_kg=100))
    [found] = targets(client, plan)
    assert (found["exercise_name"], found["state"]) == (SQUAT, "no_history")
    assert (found["group"], found["steps"], found["next_load_kg"]) == (None, [], None)
    log(client, 7, squat, (95, 6))
    # The first day with the exercise is where its way begins.
    [found] = targets(client, plan)
    assert (found["start"]["weight_kg"], found["next_load_kg"]) == (95, 97.5)
    # A muscle and a line without a target have none.
    saved_with(client, plan, line(squat, 3, "5-8"), line(muscle="chest"))
    assert targets(client, plan) == []


def test_done_steps_stay_after_a_break(client: TestClient, exercises: dict[str, str]) -> None:
    bench = exercises[BENCH]
    log(client, 0, bench, (90, 6), (90, 6), (90, 6))
    plan = one_module(client, line(bench, 3, "5-8", target_load_kg=100))
    for day in (3, 7, 10):
        log(client, day, bench, (95, 6), (95, 6), (95, 6))
    [fresh] = targets(client, plan, 13)
    [rested] = targets(client, plan, 60)
    # Only the load of the next workout is lower. It comes from the rule for a break.
    assert (fresh["proposed_load_kg"], fresh["now_lower"]) == (95, False)
    assert (rested["proposed_load_kg"], rested["now_lower"]) == (85, True)
    assert {**rested, "proposed_load_kg": 95, "now_lower": False} == fresh
    assert steps(rested) == [(92.5, on(3)), (95, on(3)), (97.5, None), (100, None)]


def now(client: TestClient, plan: dict, day: int) -> tuple[str, float, float, bool]:
    [found] = targets(client, plan, day)
    assert found["best"] is not None
    return (
        found["state"],
        found["best"]["weight_kg"],
        found["proposed_load_kg"],
        found["now_lower"],
    )


def test_a_result_that_is_no_longer_the_level_says_so(
    client: TestClient, exercises: dict[str, str]
) -> None:
    """User decision (DECISIONS 100): the result counts, and it is not the level of today."""
    bench = exercises[BENCH]
    log(client, 0, bench, (100, 5))
    done = one_module(client, line(bench, 3, "5-8", target_load_kg=100))
    # Two repetitions in reserve make the next workout lighter than a set to the end. No decline.
    assert now(client, done, 3) == ("done_before", 100, 92.5, False)
    # A month without the exercise.
    assert now(client, done, 30) == ("done_before", 100, 90, True)
    # The way to a harder target says the same about its last step.
    harder = one_module(client, line(bench, 3, "5-8", target_load_kg=110))
    assert now(client, harder, 30) == ("underway", 100, 90, True)
    # A target that the next workout is above is there today, however hard the best result was.
    easy = one_module(client, line(bench, 3, "5-8", target_load_kg=80))
    assert now(client, easy, 30) == ("done_before", 100, 90, False)
    # Training with less counts as a break does, and the result with its date stays.
    for day in (5, 8, 11):
        log(client, day, bench, (80, 8), (80, 8), (80, 8))
    assert now(client, done, 12) == ("done_before", 100, 82.5, True)
    [found] = targets(client, done, 12)
    assert found["reached"]["performed_on"] == found["best"]["performed_on"] == on(0)


def test_one_step_of_small_dumbbells_is_no_decline(
    client: TestClient, exercises: dict[str, str]
) -> None:
    curl = exercises[CURL]
    log(client, 0, curl, (10, 12), convention="per_hand")
    plan = one_module(client, line(curl, 3, "8-12", target_load_kg=10))
    # One pair down is 10% here, but it is the smallest step there is.
    assert now(client, plan, 30) == ("done_before", 10, 9, False)
    log(client, 2, curl, (8, 8), (8, 8), convention="per_hand")
    assert now(client, plan, 4) == ("done_before", 10, 8, True)


@pytest.mark.parametrize(
    ("name", "convention", "best", "less"),
    [(WEIGHTED, "added", 30, 20), (ASSISTED, "assistance", 10, 20)],
)
def test_with_the_body_mass_the_whole_load_decides(
    client: TestClient,
    exercises: dict[str, str],
    name: str,
    convention: str,
    best: float,
    less: float,
) -> None:
    log(client, 0, exercises[name], (best, 6), convention=convention)
    plan = one_module(client, line(exercises[name], 3, "6-10", target_load_kg=best))
    assert now(client, plan, 1) == ("done_before", best, best, False)
    for day in (3, 6):
        log(client, day, exercises[name], (less, 6), (less, 6), convention=convention)
    # Without a body mass more than one step says it alone.
    assert now(client, plan, 8) == ("done_before", best, less, True)
    # 10 kg of 110 kg are less than a tenth, 10 kg of 70 kg are more.
    send(client, "POST", "/body-measurements", {"measured_on": on(1), "body_mass_kg": 80})
    assert now(client, plan, 8) == ("done_before", best, less, convention == "assistance")


def test_a_way_without_a_result_has_nothing_to_compare(
    client: TestClient, exercises: dict[str, str]
) -> None:
    bench = exercises[BENCH]
    plan = one_module(client, line(bench, 3, "8-10", target_load_kg=100))
    [found] = targets(client, plan)
    assert (found["state"], found["best"], found["now_lower"]) == ("no_history", None, False)
    log(client, 0, bench, (100, 3))
    [found] = targets(client, plan)
    assert (found["state"], found["best"], found["now_lower"]) == ("underway", None, False)


@pytest.mark.parametrize("field", ["target_load_kg", "start_load_kg"])
def test_zero_is_a_load_only_beside_the_body_mass(
    client: TestClient, exercises: dict[str, str], field: str
) -> None:
    for name in (BENCH, CURL):
        payload = {
            "name": "P",
            "order": ["A"],
            "modules": [{"label": "A", "items": [line(exercises[name], 3, "5-8", **{field: 0})]}],
        }
        answer = send(client, "POST", "/plans", payload, 422)
        assert "more than 0 kg" in answer["detail"]
    for name, convention in ((WEIGHTED, "added"), (ASSISTED, "assistance")):
        item = line(exercises[name], 3, "5-8", loading_convention=convention, **{field: 0})
        assert len(targets(client, one_module(client, item))) == (field == "target_load_kg")


def test_a_stored_target_of_zero_kilograms_is_left_out(
    client: TestClient, exercises: dict[str, str], settings: Settings
) -> None:
    plan = one_module(
        client,
        line(exercises[BENCH], 3, "5-8", target_load_kg=100, target_by=on(90)),
        line(exercises[ROW], 3, "8-12", target_load_kg=60),
    )
    engine = make_engine(settings)
    with Session(engine) as session, session.begin():
        [row] = session.scalars(select(TrainingPlanItem).where(TrainingPlanItem.position == 0))
        row.target_load_kg = Decimal(0)
    engine.dispose()
    assert [item["exercise_name"] for item in targets(client, plan)] == [ROW]


@pytest.mark.parametrize(
    "convention", ["total", "per_hand", "per_side", "added", "assistance", "unknown"]
)
def test_an_exercise_that_was_never_logged_takes_every_way_of_logging(
    client: TestClient, exercises: dict[str, str], convention: str
) -> None:
    """The library may say another one, or that the exercise has no load at all."""
    given = {"target_load_kg": 10, "target_by": on(200), "loading_convention": convention}
    for name in (PULL_UP, WEIGHTED, ASSISTED, BENCH, CURL):
        plan = one_module(client, line(exercises[name], 3, "5-8", **given))
        [found] = targets(client, plan)
        assert (found["state"], found["loading_convention"]) == ("no_history", convention)
        assert found["pace"]["state"] in {"too_little_data", "not_measurable"}


def test_a_target_per_hand_follows_the_dumbbells(
    client: TestClient, exercises: dict[str, str]
) -> None:
    curl = exercises[CURL]
    log(client, 0, curl, (9, 10), convention="per_hand")
    plan = one_module(client, line(curl, 3, "8-12", target_load_kg=15))
    [found] = targets(client, plan)
    assert (found["loading_convention"], found["group"]["loading_convention"]) == (
        "per_hand",
        "per_hand",
    )
    # One kilogram up to 10 kg, then two. No pair weighs 15 kg, so the first heavier one counts.
    assert steps(found) == [(10, None), (12, None), (14, None), (16, None)]


def test_less_assistance_is_a_step_up(client: TestClient, exercises: dict[str, str]) -> None:
    pull_up = exercises[ASSISTED]
    log(client, 0, pull_up, (20, 8), convention="assistance")
    plan = one_module(client, line(pull_up, 3, "6-10", target_load_kg=10))
    log(client, 7, pull_up, (17.5, 6), convention="assistance")
    [found] = targets(client, plan)
    assert steps(found) == [(17.5, on(7)), (15, None), (12.5, None), (10, None)]
    assert found["next_load_kg"] == 15
    # More help than before is a target that was done long ago.
    saved_with(client, plan, line(pull_up, 3, "6-10", target_load_kg=25))
    assert targets(client, plan)[0]["state"] == "done_before"
    # Down to no assistance at all.
    saved_with(client, plan, line(pull_up, 3, "6-10", target_load_kg=0))
    assert steps(targets(client, plan)[0])[-1] == (0, None)


def test_body_weight_has_no_target_and_added_weight_has(
    client: TestClient, exercises: dict[str, str]
) -> None:
    log(client, 0, exercises[PULL_UP], (None, 8), convention="bodyweight")
    refused = line(exercises[PULL_UP], 3, "6-10", target_load_kg=10)
    payload = {"name": "P", "order": ["A"], "modules": [{"label": "A", "items": [refused]}]}
    answer = send(client, "POST", "/plans", payload, 422)
    assert "logged without a load" in answer["detail"]

    weighted = exercises[WEIGHTED]
    log(client, 0, weighted, (2.5, 6), convention="added")
    dated = line(weighted, 3, "6-10", target_load_kg=10, target_by=on(200))
    plan = one_module(client, dated)
    [found] = targets(client, plan)
    assert found["loading_convention"] == "added"
    assert steps(found) == [(5, None), (7.5, None), (10, None)]
    # Logged without added weight since then: nothing to compare the target with.
    log(client, 5, weighted, (None, 9), convention="bodyweight")
    [found] = targets(client, plan)
    assert (found["state"], found["group"]["loading_convention"]) == (
        "not_comparable",
        "bodyweight",
    )
    assert (found["steps"], found["next_load_kg"]) == ([], None)
    assert (found["pace"], found["goal_id"]) == (None, None)


def test_the_loads_of_a_device_can_end_before_the_target(
    client: TestClient, exercises: dict[str, str]
) -> None:
    row = exercises[ROW]
    device = {
        "name": "Synthetic row",
        "equipment_type": "machine",
        "available_loads_kg": [40, 47, 54, 61],
    }
    stack = send(client, "POST", "/equipment", device)["id"]
    log(client, 0, row, (47, 10), equipment_id=stack, convention="total")
    plan = one_module(client, line(row, 3, "8-12", target_load_kg=60))
    [found] = targets(client, plan)
    assert found["group"]["equipment_name"] == "Synthetic row"
    # 61 kg is the first load of the device that reaches 60 kg.
    assert (steps(found), found["ends_early"]) == ([(54, None), (61, None)], False)
    saved_with(client, plan, line(row, 3, "8-12", target_load_kg=70))
    [found] = targets(client, plan)
    assert (steps(found), found["ends_early"]) == ([(54, None), (61, None)], True)
    log(client, 5, row, (61, 8), equipment_id=stack, convention="total")
    [found] = targets(client, plan)
    assert (found["state"], found["next_load_kg"]) == ("underway", None)


def test_two_modules_have_a_target_each(client: TestClient, exercises: dict[str, str]) -> None:
    bench = exercises[BENCH]
    log(client, 0, bench, (90, 5), (75, 10))
    plan = one_module(
        client,
        order=["A", "B"],
        modules=[
            {"label": "A", "items": [line(bench, 3, "5-8", target_load_kg=95)]},
            {"label": "B", "items": [line(bench, 3, "8-12", target_load_kg=80)]},
        ],
    )
    heavy, light = targets(client, plan)
    assert (heavy["module"], heavy["repetitions"], steps(heavy)) == (
        "A",
        5,
        [(92.5, None), (95, None)],
    )
    assert (light["module"], light["repetitions"], steps(light)) == (
        "B",
        8,
        [(77.5, None), (80, None)],
    )


def test_a_plan_of_nobody_has_no_targets(client: TestClient, other_client: TestClient) -> None:
    send(client, "GET", f"/plans/{uuid4()}/targets", None, 404)


def test_another_owner_does_not_see_the_targets(
    client: TestClient, other_client: TestClient, exercises: dict[str, str]
) -> None:
    plan = one_module(client, line(exercises[BENCH], 3, "5-8", target_load_kg=100))
    log(client, 0, exercises[BENCH], (95, 5))
    log(other_client, 0, exercises[BENCH], (120, 5))
    assert targets(client, plan)[0]["start"]["weight_kg"] == 95
    send(other_client, "GET", f"/plans/{plan['id']}/targets", None, 404)


# A target decides nothing.


def without_plan_data(answer: dict) -> dict:
    """A proposal without what names the plan itself."""
    kept = {key: value for key, value in answer["proposal"].items() if key != "plan"}
    return kept | {"module": answer["proposal"]["plan"]["module"]}


def test_a_target_changes_nothing_in_the_workouts(demo: TestClient) -> None:
    """Low, near and far targets on every line, over the first four workouts of the plan."""
    plain = THREE_DAYS.replace(" target 100", "")
    read = send(demo, "POST", "/plans/parse", {"text": plain})
    without = from_text(demo, plain)
    names = [item["exercise_name"] for module in read["modules"] for item in module["items"]]
    assert BENCH in names

    def modules(load: float | None) -> list[dict]:
        found = []
        for module in without["modules"]:
            items = []
            for item in module["items"]:
                entry = {k: v for k, v in item.items() if k != "exercise_name"}
                if entry["exercise_id"] and item["exercise_name"] != PULL_UP:
                    entry["target_load_kg"] = load
                items.append(entry)
            found.append({"label": module["label"], "name": module["name"], "items": items})
        return found

    plans = [
        send(
            demo,
            "POST",
            "/plans",
            {"name": f"Target {load}", "order": without["order"], "modules": modules(load)},
        )
        for load in (20, 100, 400)
    ]
    day = DAY
    seen = set()
    for _workout in range(4):
        answers = []
        for plan in (without, *plans):
            send(demo, "POST", f"/plans/{plan['id']}/activate")
            for label in ("A", "B", "C"):
                answer = get(demo, "/planning/next-workout", as_of=day.isoformat(), module=label)
                answers.append((label, without_plan_data(answer), answer["plan"]["next"]))
        for label in ("A", "B", "C"):
            group = [item for item in answers if item[0] == label]
            assert len(group) == 4
            assert all(item == group[0] for item in group[1:])
        seen |= {
            item["state"]
            for plan in plans
            for item in get(demo, f"/plans/{plan['id']}/targets", as_of=day.isoformat())["targets"]
        }
        send(demo, "POST", f"/plans/{without['id']}/activate")
        train(demo, get(demo, "/planning/next-workout", as_of=day.isoformat())["proposal"], day)
        day += timedelta(days=2)
    assert seen >= {"underway", "done_before"}


# The rule itself.


def test_only_a_target_load_has_steps() -> None:
    repetitions = GoalSpec(
        key=KEY,
        goal_type=GoalType.REPS_AT_LOAD,
        target_load_kg=Decimal(50),
        target_repetitions=8,
    )
    scale = load_scale(
        convention=KEY.loading_convention,
        exercise_type=EquipmentType.BARBELL,
        device=None,
        history_kg=(),
        config=DEFAULT_PROGRESSION_CONFIG,
    )
    with pytest.raises(ValueError, match="target load"):
        target_path(
            repetitions,
            None,
            as_of=START,
            scale=scale,
            is_before=lambda _day, _workout: False,
            working_load_kg=None,
        )
