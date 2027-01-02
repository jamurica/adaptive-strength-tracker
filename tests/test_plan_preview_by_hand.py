"""Loads of a preview worked out by hand from docs/METHODOLOGY.md, without running the program.

``82.5 x 5-8`` in a case stands for four workouts at 82.5 kg that aim at 5, 6, 7 and 8 repetitions.
Synthetic data only.
"""

from collections.abc import Callable
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from plan_replay import preview
from test_own_plans_api import BENCH, CURL, PULL_UP, ROW, exercises, line, send
from test_plan_preview import MODULES, START, one_module

__all__ = ["exercises"]

Aims = list[tuple[float | None, int | None]]


@pytest.fixture(autouse=True)
def today(set_today: Callable[..., None]) -> None:
    set_today(START, *MODULES)


def log(client: TestClient, exercise_id: str, ago: int, load: float, reps: int, **values) -> None:
    """Three equal sets with two repetitions in reserve, so many days before today."""
    one = {"set_type": "working", "status": "completed", "rir": 2}
    sets = [one | {"weight_kg": load, "repetitions": reps}] * 3
    exercise = {"exercise_id": exercise_id, "execution": "bilateral", "loading_convention": "total"}
    send(client, "POST", "/workouts", {
        "title": "Synthetic workout", "performed_on": str(START - timedelta(days=ago)),
        "status": "completed", "exercises": [exercise | {"sets": sets} | values],
    }, 201)  # fmt: skip


def steps(*parts: tuple[float | None, int, int]) -> Aims:
    """A load with the first and the last repetitions of its workouts."""
    return [(load, reps) for load, low, high in parts for reps in range(low, high + 1)]


def aims(found: dict, module: str = "A", number: int = 0) -> Aims:
    items = [x["items"][number] for x in found["workouts"] if x["module"] == module]
    return [(item["load_kg"], item["target_reps"]) for item in items]


def bench_plan(client: TestClient, bench: str, reps: str, sets: int = 3) -> dict:
    return one_module(client, line(bench, sets, reps))


def test_a_barbell_rises_by_one_step_from_the_top(client, exercises) -> None:
    """80 x 8 is the top of 5-8, so 82.5 comes first, and each load takes four workouts."""
    for ago in (10, 3):
        log(client, exercises[BENCH], ago, 80, 8)
    plan = bench_plan(client, exercises[BENCH], "5-8")
    found = preview(client, plan, per_week=2)
    assert aims(found) == steps((82.5, 5, 8), (85, 5, 8), (87.5, 5, 8), (90, 5, 8))


def test_missed_repetitions_set_the_aim_back(client, exercises) -> None:
    """Workout 3 aims at 7 and has 7, 7, 5, so the next aim is 6. Workout 9 has 5, 5, 3: 5 again."""
    for ago in (10, 3):
        log(client, exercises[BENCH], ago, 80, 8)
    plan = bench_plan(client, exercises[BENCH], "5-8")
    found = preview(client, plan, per_week=2, scenario="missed_reps")
    expected = [(82.5, reps) for reps in (5, 6, 7, 6, 7, 8, 7, 8)]
    expected += [(85, reps) for reps in (5, 5, 6, 7, 6, 7, 8, 7)]
    assert aims(found) == expected
    missed = [x["number"] for x in found["workouts"] if x["items"][0]["missed"]]
    assert missed == [3, 6, 9, 12, 15]


def test_a_start_load_of_dumbbells(client, exercises) -> None:
    """14 x 8 alone allows 13.2 kg for 10 repetitions, but no set was short, so 14 stays: aim 9."""
    item = line(exercises[CURL], 3, "8-12", start_load_kg=14)
    found = preview(client, one_module(client, item), per_week=3)
    first: Aims = [(14, None)]
    assert aims(found) == first + steps((14, 9, 12), (16, 8, 12), (18, 8, 12), (20, 8, 12), (22, 8, 11))  # fmt: skip


def test_a_week_off_can_be_a_gap_for_a_module_that_comes_rarely(client, exercises) -> None:
    """Module A is on days 0, 10, 21 and 38. 17 days are more than 1.5 times 10, so nothing rises."""
    for ago in (10, 3):
        log(client, exercises[BENCH], ago, 82.5, 5)
    modules = [
        {"label": label, "items": [line(exercises[name], 3, "5-8")]}
        for label, name in zip("ABC", (BENCH, ROW, CURL), strict=True)
    ]
    plan = {"name": "Three", "order": ["A", "B", "C"], "modules": modules, "activate": True}
    plan = send(client, "POST", "/plans", plan)
    usual = preview(client, plan, per_week=2)
    assert aims(usual) == [(82.5, 6), (82.5, 7), (82.5, 8), (85, 5), (85, 6), (85, 7)]
    found = preview(client, plan, per_week=2, scenario="week_off")
    days = [x["day"] for x in found["workouts"] if x["module"] == "A"]
    assert days == [0, 10, 21, 38, 49]
    assert aims(found) == [(82.5, 6), (82.5, 7), (82.5, 8), (82.5, 8), (85, 5)]


def test_assistance_falls(client, exercises) -> None:
    """The next one after 20 kg is at least 2 kg less on a grid of 2.5 kg."""
    send(client, "POST", "/body-measurements", {"measured_on": str(START), "body_mass_kg": 80})
    for ago in (10, 3):
        log(client, exercises[PULL_UP], ago, 20, 7, loading_convention="assistance")
    found = preview(client, one_module(client, line(exercises[PULL_UP], 3, "6-8")), per_week=2)
    falling = [(load, 6, 8) for load in (17.5, 15, 12.5, 10, 7.5)]
    assert aims(found) == steps((20, 8, 8), *falling)


def device(client: TestClient, loads: list[float]) -> str:
    body = {"name": "Synthetic stack", "equipment_type": "machine", "available_loads_kg": loads}
    return send(client, "POST", "/equipment", body)["id"]


def test_the_list_of_a_device_ends(client, exercises) -> None:
    stack = device(client, [40, 47, 54, 61])
    for ago in (10, 3):
        log(client, exercises[ROW], ago, 47, 10, equipment_id=stack)
    found = preview(client, one_module(client, line(exercises[ROW], 3, "8-12")), per_week=3)
    expected = steps((47, 11, 12), (54, 8, 12), (61, 8, 12))
    assert aims(found) == expected + [(61, 12)] * (24 - len(expected))


def test_a_very_large_step_waits(client, exercises) -> None:
    """15 kg after 10 kg for 8-10 comes when every set has 20 repetitions (the table of v5)."""
    stack = device(client, [5, 10, 15])
    for ago in (10, 3):
        log(client, exercises[ROW], ago, 10, 10, equipment_id=stack)
    found = preview(client, one_module(client, line(exercises[ROW], 3, "8-10")), per_week=3)
    expected = steps((10, 11, 20), (15, 8, 10))
    assert aims(found) == expected + [(15, 10)] * (24 - len(expected))


def test_a_heavy_and_a_light_line(client, exercises) -> None:
    """4-6 goes on from 100 x 6 and 8-12 from 75 x 11, each with its own steps.

    Nothing is older than 100 x 6, so it counts as a single session: 118.1 kg once, and 118.1 / 1.18 =
    100 kg for 6 repetitions. The load stays for one more workout.
    """
    log(client, exercises[BENCH], 10, 100, 6)
    log(client, exercises[BENCH], 3, 75, 11)
    modules = [
        {"label": label, "items": [line(exercises[BENCH], 3, reps)]}
        for label, reps in (("A", "4-6"), ("B", "8-12"))
    ]
    plan = {"name": "Two", "order": ["A", "B"], "modules": modules, "activate": True}
    found = preview(client, send(client, "POST", "/plans", plan), per_week=2)
    assert aims(found, "A") == steps((100, 6, 6), (102.5, 4, 6), (105, 4, 6), (107.5, 4, 4))
    assert aims(found, "B") == steps((75, 12, 12), (77.5, 8, 12), (80, 8, 9))


def test_a_lighter_week(client, exercises) -> None:
    """90% of 82.5 are 74.25, so 72.5, and 60% of 4 sets are 2. After it the aim is still 7."""
    for ago in (10, 3):
        log(client, exercises[BENCH], ago, 80, 8)
    week = {"starts_on": str(START + timedelta(days=7)), "ends_on": None}
    send(client, "POST", "/lighter-weeks", week, 201)
    plan = bench_plan(client, exercises[BENCH], "5-8", sets=4)
    found = preview(client, plan, per_week=2)
    expected = steps((82.5, 5, 6)) + [(72.5, 7)] * 2
    expected += steps((82.5, 7, 8), (85, 5, 8), (87.5, 5, 8), (90, 5, 6))
    assert aims(found) == expected
    assert [x["items"][0]["sets"] for x in found["workouts"]][:5] == [4, 4, 2, 2, 4]


def test_after_a_break(client, exercises) -> None:
    """33 days are more than 28. 90% of 80 are 72, so 70 for 5 repetitions."""
    for ago in (40, 33):
        log(client, exercises[BENCH], ago, 80, 8)
    found = preview(client, bench_plan(client, exercises[BENCH], "5-8"), per_week=2)
    assert aims(found) == steps((70, 5, 8), (72.5, 5, 8), (75, 5, 8), (77.5, 5, 8))


def test_another_range(client, exercises) -> None:
    """80 x 8 allows 100.3 kg once, and 100.3 / 1.42 = 70.6 kg for 12 repetitions: 70 for 10."""
    for ago in (10, 3):
        log(client, exercises[BENCH], ago, 80, 8)
    found = preview(client, bench_plan(client, exercises[BENCH], "10-12"), per_week=2)
    rising = [(load, 10, 12) for load in (70, 72.5, 75, 77.5, 80)]
    assert aims(found) == steps(*rising, (82.5, 10, 10))


def test_body_weight_stays_at_the_top(client, exercises) -> None:
    found = preview(client, one_module(client, line(exercises[PULL_UP], 3, "6-10")), per_week=2)
    first: Aims = [(None, None)]
    assert aims(found) == first + steps((None, 7, 10)) + [(None, 10)] * 11
