"""The preview of a plan (DECISIONS 127): what it is made from, its cases and its limits.

Where the rules decide, the answer is compared with Next workout after the same workouts were saved
(``plan_replay.py``). Synthetic data only.
"""

from collections.abc import Callable
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from ast_app import next_workout, profile_preview, progression
from ast_app.config import Settings
from ast_app.planning.preview import Scenario, done_sets, misses, training_days
from fastapi.testclient import TestClient
from plan_replay import SCENARIOS, check_replay, content, preview, rows, same_exercises
from processor_time import relative_cost
from test_own_plan_proposals import (
    DAY,
    NEXT,
    THREE_DAYS,
    busy,
    change,
    demo,
    demo_settings,
    from_text,
    get,
    save,
    set_saved,
)
from test_own_plans_api import BENCH, CURL, PULL_UP, ROW, SQUAT, exercises, line, send

__all__ = ["demo", "demo_settings", "exercises"]

MODULES = (next_workout, progression, profile_preview)
START = date(2026, 12, 18)
Rows = list[tuple[float | None, int]]


# The assumption.


def test_the_days_of_a_scenario() -> None:
    for per_week, days in {2: [0, 3], 3: [0, 2, 4], 4: [0, 1, 3, 4]}.items():
        found = list(training_days(START, per_week, Scenario.AS_AIMED))
        assert found[:per_week] == [(1, START + timedelta(days=day)) for day in days]
        assert (len(found), found[-1][0]) == (8 * per_week, 8)
        off = list(training_days(START, per_week, Scenario.WEEK_OFF))
        assert off == [item for item in found if item[0] != 5]


def test_the_repetitions_of_a_scenario() -> None:
    assert [misses(Scenario.MISSED_REPS, n) for n in range(1, 7)] == [False, False, True] * 2
    assert not any(misses(Scenario(name), 3) for name in ("as_aimed", "week_off"))
    rir = Decimal(2)
    assert done_sets(3, 8, rir, missed=False) == [(8, rir)] * 3
    assert done_sets(3, 8, rir, missed=True) == [(8, rir), (8, rir), (6, Decimal(0))]
    assert done_sets(1, 1, rir, missed=True) == [(0, Decimal(0))]


# What a plan is.


def test_a_plan_that_is_off_is_shown_as_after_switching_it_on(demo: TestClient) -> None:
    plan = from_text(demo, THREE_DAYS, activate=False)
    off = preview(demo, plan)
    send(demo, "POST", f"/plans/{plan['id']}/activate")
    assert preview(demo, plan) == off
    first = get(demo, NEXT)["proposal"]
    assert [item["load_kg"] for item in first["items"]] == [
        item["load_kg"] for item in off["workouts"][0]["items"]
    ]


def test_the_first_workout_can_be_on_a_later_day(demo: TestClient) -> None:
    plan = from_text(demo, THREE_DAYS)
    day = DAY + timedelta(days=40)
    found = send(
        demo, "POST", f"/plans/preview?as_of={day}", content(plan) | {"plan_id": plan["id"]}
    )
    following = get(demo, NEXT, as_of=str(day))["proposal"]
    assert same_exercises(following["items"], found["workouts"][0]["items"])
    assert found != preview(demo, plan)


def test_a_plan_in_the_form_is_shown_as_after_saving_it(
    demo_settings: Settings, demo: TestClient
) -> None:
    before = rows(demo_settings)
    read = from_text(demo, THREE_DAYS)
    send(demo, "DELETE", f"/plans/{read['id']}")
    assert rows(demo_settings) == before
    new = {key: read[key] for key in ("order", "modules")}
    in_form = preview(demo, new)
    assert rows(demo_settings) == before
    assert in_form["plan_name"] is None
    saved = from_text(demo, THREE_DAYS)
    assert preview(demo, saved) == in_form | {"plan_name": "Three days"}


def test_a_change_in_the_form_is_shown_as_after_saving_it(
    demo_settings: Settings, demo: TestClient
) -> None:
    plan = from_text(demo, THREE_DAYS)
    old = preview(demo, plan)
    changed = plan | {"order": ["A", "C", "B"]}
    changed["modules"][0]["items"][0] |= {"sets": 5, "rep_min": 3, "rep_max": 5}
    before = rows(demo_settings)
    in_form = preview(demo, changed, next_place=1)
    assert rows(demo_settings) == before
    assert [item["module"] for item in in_form["workouts"][:4]] == ["C", "B", "A", "C"]
    saved = change(demo, changed, next_place=1)
    assert saved["revision"] == 2
    assert preview(demo, saved) == in_form != old


def test_the_first_workout_is_the_saved_one_with_its_swap(
    demo_settings: Settings, demo: TestClient
) -> None:
    plan = from_text(demo, THREE_DAYS)
    swapped = busy(demo, save(demo, "A", accept=True), 0)
    set_saved(demo_settings, swapped, DAY)
    found = check_replay(demo_settings, demo, plan, per_week=3, scenario="as_aimed")
    first, later = (found["workouts"][n]["items"][0]["group"]["exercise_name"] for n in (0, 3))
    assert (first == BENCH, later) == (False, BENCH)


def test_the_gym_of_next_workout_holds_for_every_workout(
    demo_settings: Settings, demo: TestClient
) -> None:
    device = {
        "name": "Synthetic dumbbells",
        "gym_name": "Synthetic small gym",
        "equipment_type": "dumbbell",
        "loading_convention": "per_hand",
        "execution": "bilateral",
    }
    gym = send(demo, "POST", "/equipment", device)["gym_id"]
    send(demo, "PUT", f"/planning/gyms/{gym}/equipment-types", {"equipment_types": ["dumbbell"]})
    plan = from_text(demo, THREE_DAYS)
    set_saved(demo_settings, save(demo, "A", gym_id=gym, accept=True), DAY)
    found = check_replay(demo_settings, demo, plan, per_week=2, scenario="as_aimed", gym=gym)
    assert found["gym"] == {"id": gym, "name": "Synthetic small gym"}
    names = {x["group"]["exercise_name"] for w in found["workouts"] for x in w["items"]}
    assert BENCH not in names


# The rules, each beside the real workouts.


def test_a_lighter_week_of_the_owner(demo_settings: Settings, demo: TestClient) -> None:
    week = {"starts_on": str(DAY + timedelta(days=7)), "ends_on": None}
    send(demo, "POST", "/lighter-weeks", week, 201)
    plan = from_text(demo, THREE_DAYS)
    found = check_replay(demo_settings, demo, plan, per_week=3, scenario="as_aimed")
    assert {item["week"] for item in found["workouts"] if item["lighter"]} == {2}
    bench = [item["items"][0] for item in found["workouts"] if item["module"] == "A"]
    assert bench[1]["load_kg"] < bench[0]["load_kg"]
    # A lighter load is no change, and after the week the load is beside that of before it.
    assert (bench[1]["change"], bench[2]["load_kg"] >= bench[0]["load_kg"]) == (None, True)
    assert all(item["change"] != "easier" for item in bench)


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_a_heavy_and_a_light_line_of_one_exercise(
    demo_settings: Settings, demo: TestClient, scenario: str
) -> None:
    text = f"Plan: Two\nOrder: A, B\n\nA\n{BENCH} 4x4-6\nback 3x8-12\n\nB\n{BENCH} 3x8-12\nlegs 3x8-12\n"
    found = check_replay(demo_settings, demo, from_text(demo, text), per_week=2, scenario=scenario)
    loads = {
        label: [x["items"][0]["load_kg"] for x in found["workouts"] if x["module"] == label]
        for label in "AB"
    }
    assert min(loads["A"]) > max(loads["B"])


def test_after_a_long_break(
    demo_settings: Settings, demo: TestClient, set_today: Callable[..., None]
) -> None:
    plan = from_text(demo, THREE_DAYS)
    usual = preview(demo, plan)["workouts"][0]["items"][0]
    set_today(DAY + timedelta(days=50), *MODULES)
    found = check_replay(demo_settings, demo, plan, per_week=2, scenario="as_aimed")
    assert found["workouts"][0]["items"][0]["load_kg"] < usual["load_kg"]


def test_a_week_off_is_a_break_for_an_exercise_that_comes_rarely(
    demo_settings: Settings, demo: TestClient
) -> None:
    """Six modules in two workouts a week: three weeks between two bench days, four with a week off."""
    modules = "".join(f"\n{label}\n{name} 3x8-12\n" for label, name in zip("BCDEF", (
        ROW, SQUAT, "Leg Press", PULL_UP, "Barbell Hip Thrust"), strict=True))  # fmt: skip
    text = f"Plan: Rare\nOrder: A, B, C, D, E, F\n\nA\n{BENCH} 3x5-8\n{modules}"
    found = check_replay(
        demo_settings, demo, from_text(demo, text), per_week=2, scenario="week_off"
    )
    assert {item["week"] for item in found["workouts"]} == {1, 2, 3, 4, 6, 7, 8}


def logged(client: TestClient, exercise_id: str, *days: Rows, **values: object) -> None:
    """One workout a week before today, the last one three days ago."""
    for index, sets in enumerate(days):
        day = START - timedelta(days=3 + 7 * (len(days) - 1 - index))
        send(client, "POST", "/workouts", {
            "title": "Synthetic workout", "performed_on": str(day), "status": "completed",
            "exercises": [{"exercise_id": exercise_id, "execution": "bilateral", "sets": [
                {"set_type": "working", "status": "completed", "weight_kg": load,
                 "repetitions": reps, "rir": 2} for load, reps in sets
            ]} | values],
        }, 201)  # fmt: skip


def one_module(client: TestClient, *items: dict) -> dict:
    plan = {"name": "One", "order": ["A"], "modules": [{"label": "A", "items": list(items)}]}
    return send(client, "POST", "/plans", plan | {"activate": True})


@pytest.fixture
def today(set_today: Callable[..., None]) -> None:
    set_today(START, *MODULES)


def test_the_loads_of_a_device(
    settings: Settings, client: TestClient, exercises: dict[str, str], today: None
) -> None:
    device = {
        "name": "Synthetic row",
        "equipment_type": "machine",
        "available_loads_kg": [40, 47, 54, 61],
    }
    stack = send(client, "POST", "/equipment", device)["id"]
    sets = [(47, 10)] * 3
    logged(client, exercises[ROW], sets, sets, equipment_id=stack, loading_convention="total")
    plan = one_module(client, line(exercises[ROW], 3, "8-12", target_load_kg=60))
    found = check_replay(settings, client, plan, per_week=3, scenario="as_aimed")
    loads = [item["items"][0]["load_kg"] for item in found["workouts"]]
    assert set(loads) == {47, 54, 61}
    assert found["workouts"][0]["items"][0]["group"]["equipment_name"] == "Synthetic row"
    # 61 kg is the first load of the device that reaches 60 kg.
    [target] = found["targets"]
    assert (target["result"], target["workout"]) == ("in_preview", loads.index(61) + 1)
    assert target["week"] == found["workouts"][loads.index(61)]["week"]
    # At the last load of the list nothing rises any more.
    assert loads[-1] == 61


def test_a_proposal_of_an_earlier_day_is_trained_today(
    settings: Settings,
    client: TestClient,
    exercises: dict[str, str],
    today: None,
    set_today: Callable[..., None],
) -> None:
    """Counted from its own day, the second workout would lie in the past and miss the gap."""
    sets = [(60, 12)] * 3
    logged(client, exercises[ROW], sets, sets, loading_convention="total")
    modules = [
        {"label": label, "items": [line(exercises[name], 3, "8-12")]}
        for label, name in (("A", BENCH), ("B", ROW))
    ]
    plan = {"name": "Two", "order": ["A", "B"], "modules": modules, "activate": True}
    plan = send(client, "POST", "/plans", plan)
    set_saved(settings, save(client, "A", START, accept=True), START)
    now = START + timedelta(days=12)
    set_today(now, *MODULES)
    found = check_replay(
        settings, client, plan, per_week=3, scenario="as_aimed", own_load=61, today=now
    )
    row = [item["items"][0] for item in found["workouts"] if item["module"] == "B"]
    assert [(item["load_kg"], item["target_reps"]) for item in row[:2]] == [(60, 12), (62.5, 8)]


def test_less_assistance_is_the_harder_load(
    settings: Settings, client: TestClient, exercises: dict[str, str], today: None
) -> None:
    send(client, "POST", "/body-measurements", {"measured_on": str(START), "body_mass_kg": 80})
    sets = [(20, 7)] * 3
    logged(client, exercises[PULL_UP], sets, sets, loading_convention="assistance")
    plan = one_module(client, line(exercises[PULL_UP], 3, "6-8"))
    found = check_replay(settings, client, plan, per_week=2, scenario="as_aimed")
    changes = [(x["items"][0]["load_kg"], x["items"][0]["change"]) for x in found["workouts"]]
    harder = [load for load, change in changes if change]
    assert harder == sorted(harder, reverse=True) and harder[0] < 20
    assert {change for _load, change in changes} == {None, "harder"}


def test_a_discomfort_holds_the_load(
    settings: Settings, client: TestClient, exercises: dict[str, str], today: None
) -> None:
    bench, sets = exercises[BENCH], [(80, 8)] * 3
    logged(client, bench, sets, sets, loading_convention="total", discomfort=4)
    plan = one_module(client, line(bench, 3, "5-8"))
    found = check_replay(settings, client, plan, per_week=2, scenario="as_aimed")
    first, second = (item["items"][0] for item in found["workouts"][:2])
    assert (first["load_kg"], first["change"]) == (80, None)
    assert (second["load_kg"], second["change"]) == (82.5, "harder")


# No number is invented.


def test_without_a_history_only_a_start_load_gives_numbers(
    settings: Settings, client: TestClient, exercises: dict[str, str], today: None
) -> None:
    plan = one_module(
        client,
        line(exercises[BENCH], 3, "5-8"),
        line(exercises[CURL], 3, "8-12", start_load_kg=14, target_load_kg=18),
        line(exercises[PULL_UP], 3, "6-10"),
    )
    found = check_replay(settings, client, plan, per_week=3, scenario="as_aimed", own_load=61)
    bench, curl, pull_up = (
        [item["items"][n] for item in found["workouts"]] for n in range(3)
    )  # fmt: skip
    assert {(x["load_kg"], x["target_reps"], x["needs_own_load"]) for x in bench} == {
        (None, None, True)
    }
    assert (curl[0]["load_kg"], curl[0]["needs_own_load"]) == (14, False)
    assert all(item["load_kg"] >= 14 for item in curl)
    assert all(not item["needs_own_load"] and item["load_kg"] is None for item in pull_up)
    [missing] = found["missing"]
    assert (missing["exercise_name"], missing["modules"]) == (BENCH, ["A"])
    assert missing["reason"]["code"] == "no_history"


def test_the_number_of_an_unknown_load_changes_nothing_else(
    settings: Settings, client: TestClient, exercises: dict[str, str], today: None
) -> None:
    """No part of the preview depends on what the owner would take there: two very different loads."""
    plan = one_module(client, line(exercises[BENCH], 3, "5-8"), line(muscle="back"))
    found = check_replay(settings, client, plan, per_week=2, scenario="missed_reps", own_load=150)
    assert not any(
        x["missed"] for w in found["workouts"] for x in w["items"] if x["needs_own_load"]
    )


def test_targets_done_before_and_without_a_way_to_compare(
    settings: Settings, client: TestClient, exercises: dict[str, str], today: None
) -> None:
    sets = [(80, 6)] * 3
    logged(client, exercises[BENCH], sets, sets, loading_convention="total")
    logged(client, exercises[SQUAT], sets, sets, loading_convention="total")
    plan = one_module(
        client,
        line(exercises[BENCH], 3, "5-8", target_load_kg=75),
        line(exercises[SQUAT], 3, "5-8", target_load_kg=200),
        line(exercises[CURL], 3, "8-12", target_load_kg=20),
    )
    found = preview(client, plan)["targets"]
    assert [(x["result"], x["workout"], x["week"]) for x in found] == [
        ("done_already", None, None),
        ("not_in_preview", None, None),
        ("not_in_preview", None, None),
    ]


# Limits.


def test_what_is_refused(client: TestClient, exercises: dict[str, str]) -> None:
    plan = {"order": ["A"], "modules": [{"label": "A", "items": [line(exercises[BENCH])]}]}
    for choices in ({"per_week": 1}, {"per_week": 5}, {"scenario": "best"}, {"next_place": 14}):
        preview(client, plan, 422, **choices)
    send(client, "POST", "/plans/preview", content(plan) | {"plan_id": str(uuid4())}, 404)


def test_another_owner_has_no_part_in_it(
    settings: Settings,
    client: TestClient,
    other_client: TestClient,
    exercises: dict[str, str],
    today: None,
) -> None:
    sets = [(80, 6)] * 3
    logged(client, exercises[BENCH], sets, sets, loading_convention="total")
    plan = one_module(client, line(exercises[BENCH], 3, "5-8"))
    before = rows(settings)
    preview(other_client, plan, 404)
    theirs = preview(other_client, {key: plan[key] for key in ("order", "modules")})
    assert all(item["items"][0]["load_kg"] is None for item in theirs["workouts"])
    assert preview(client, plan)["workouts"][0]["items"][0]["load_kg"] == 80
    assert rows(settings) == before


def test_the_answer_comes_within_two_seconds(demo: TestClient) -> None:
    """Four workouts a week took 0.7 s, 2.0 to 2.6 times the reference of ``processor_time``."""
    plan = from_text(demo, THREE_DAYS)
    assert relative_cost(lambda: preview(demo, plan, per_week=4)) < 4
