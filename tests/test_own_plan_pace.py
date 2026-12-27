"""The recent pace beside the one that the date of a target asks for (DECISIONS 098).

Synthetic data only. The numbers must be those of a goal with the same date, and no answer may
sound like a forecast: there is no chance, no expected value and no expected date.
"""

from datetime import date, timedelta

import pytest
from ast_app.forecasting import GoalSpec, GoalType
from ast_app.forecasting.config import DEFAULT_FORECAST_CONFIG as RULES
from ast_app.forecasting.target_pace import PaceState, target_pace
from fastapi.testclient import TestClient
from test_own_plan_proposals import DAY, demo, demo_settings, from_text, get
from test_own_plan_targets import (
    KEY,
    START,
    WEIGHTED,
    exercises,
    log,
    on,
    one_module,
    saved_with,
    targets,
)
from test_own_plans_api import BENCH, line, send

__all__ = ["demo", "demo_settings", "exercises"]


def rising(client: TestClient, exercise_id: str, *, days: list[int], first: float = 80) -> None:
    """One set of six on every day, 2.5 kg heavier every second time."""
    for number, day in enumerate(days):
        log(client, day, exercise_id, (first + 2.5 * (number // 2), 6))


def goal_of(client: TestClient, target: dict, **changes: object) -> dict:
    """An ordinary goal that asks for the same as the target."""
    group = target["group"]
    payload = {
        "goal_type": "load_for_reps",
        "exercise_id": target["exercise_id"],
        "equipment_id": group["equipment_id"],
        "loading_convention": group["loading_convention"],
        "execution": group["execution"],
        "target_load_kg": target["target_load_kg"],
        "target_repetitions": target["repetitions"],
        "deadline": target["target_by"],
        "priority": 2,
    }
    return send(client, "POST", "/goals", payload | changes)


def test_without_a_date_there_are_only_the_steps(
    client: TestClient, exercises: dict[str, str]
) -> None:
    bench = exercises[BENCH]
    rising(client, bench, days=list(range(0, 57, 7)))
    plan = one_module(client, line(bench, 3, "5-8", target_load_kg=100))
    [plain] = targets(client, plan)
    assert (plain["target_by"], plain["pace"], plain["goal_id"]) == (None, None, None)
    saved = saved_with(client, plan, line(bench, 3, "5-8", target_load_kg=100, target_by=on(120)))
    assert saved["modules"][0]["items"][0]["target_by"] == on(120)
    [dated] = targets(client, plan)
    assert dated["pace"]["state"] and dated["target_by"] == on(120)
    # The date adds the comparison and changes nothing in the way.
    assert {**dated, "pace": None, "target_by": None} == plain


def test_the_date_decides_whether_the_pace_is_enough(
    client: TestClient, exercises: dict[str, str]
) -> None:
    bench = exercises[BENCH]
    rising(client, bench, days=list(range(0, 57, 7)))
    plan = one_module(client, line(bench, 3, "5-8", target_load_kg=100))
    seen = []
    for day in (61, 75, 90, 95, 100, 105, 110, 150, 300):
        saved_with(client, plan, line(bench, 3, "5-8", target_load_kg=100, target_by=on(day)))
        [found] = targets(client, plan)
        pace = found["pace"]
        share = pace["recent"]["per_week"] / pace["needed"]["per_week"]
        expected = "slower" if share < 0.9 else "about" if share <= 1.1 else "faster"
        assert pace["state"] == expected, (day, share)
        assert pace["reasons"] == [] and pace["sessions_missing"] is pace["too_rare_days"] is None
        assert set(pace) == {
            *("state", "needed", "recent", "reasons", "notes"),
            *("sessions_missing", "too_rare_days"),
        }
        seen.append(pace["state"])
        # The same numbers as for an ordinary goal with this date.
        goal = goal_of(client, found)
        detail = get(client, f"/goals/{goal['id']}", as_of=on(60))
        for ours, theirs in (("needed", "required_pace"), ("recent", "observed_pace")):
            assert pace[ours] == detail[theirs]
        assert pace["notes"] == detail["notes_codes"]
    assert seen == sorted(seen, key=("slower", "about", "faster").index)
    assert set(seen) == {"slower", "about", "faster"}


@pytest.mark.parametrize("rhythm", [2, 3, 5, 7, 10, 14])
@pytest.mark.parametrize("done", [1, 2, 3, 5])
def test_the_missing_sessions_are_enough_and_one_less_is_not(
    client: TestClient, exercises: dict[str, str], rhythm: int, done: int
) -> None:
    """At the rhythm so far. Before there is one, it is a session a week."""
    bench = exercises[BENCH]
    if done < 3:
        rhythm = RULES.default_rhythm_days
    days = [rhythm * number for number in range(done)]
    rising(client, bench, days=days)
    plan = one_module(client, line(bench, 3, "5-8", target_load_kg=140, target_by=on(700)))
    [found] = targets(client, plan, days[-1])
    pace = found["pace"]
    assert (pace["state"], pace["recent"], pace["too_rare_days"]) == ("too_little_data", None, None)
    missing = pace["sessions_missing"]
    for number in range(missing):
        [found] = targets(client, plan, days[-1])
        assert found["pace"]["state"] == "too_little_data"
        assert found["pace"]["sessions_missing"] == missing - number
        days.append(days[-1] + rhythm)
        log(client, days[-1], bench, (80 + 2.5 * number, 6))
    [found] = targets(client, plan, days[-1])
    assert found["pace"]["state"] in {"slower", "about", "faster"}


def test_an_exercise_that_was_never_done_needs_seven_weekly_sessions(
    client: TestClient, exercises: dict[str, str]
) -> None:
    bench = exercises[BENCH]
    plan = one_module(client, line(bench, 3, "5-8", target_load_kg=140, target_by=on(700)))
    [found] = targets(client, plan, 0)
    assert (found["state"], found["pace"]["state"]) == ("no_history", "too_little_data")
    assert found["pace"]["sessions_missing"] == 7
    rising(client, bench, days=list(range(0, 36, 7)))
    assert targets(client, plan, 35)[0]["pace"]["sessions_missing"] == 1
    log(client, 42, bench, (85, 6))
    assert targets(client, plan, 42)[0]["pace"]["recent"] is not None


def test_too_rare_sessions_never_make_a_pace(client: TestClient, exercises: dict[str, str]) -> None:
    bench = exercises[BENCH]
    rising(client, bench, days=[0, 20, 40, 60])
    plan = one_module(client, line(bench, 3, "5-8", target_load_kg=140, target_by=on(300)))
    [found] = targets(client, plan)
    assert (found["pace"]["state"], found["pace"]["too_rare_days"]) == ("too_little_data", 20)


def test_after_a_break_the_exercise_must_be_trained_again(
    client: TestClient, exercises: dict[str, str]
) -> None:
    bench = exercises[BENCH]
    rising(client, bench, days=list(range(0, 57, 4)))
    plan = one_module(client, line(bench, 3, "5-8", target_load_kg=140, target_by=on(300)))
    assert targets(client, plan)[0]["pace"]["recent"] is not None
    [found] = targets(client, plan, 56 + RULES.measurable_days + 1)
    pace = found["pace"]
    assert (pace["state"], pace["needed"], pace["recent"]) == ("too_little_data", None, None)
    assert [item["code"] for item in pace["reasons"]] == ["no_recent_session"]
    assert pace["sessions_missing"] >= 1
    # The steps stay as they were.
    assert found["next_load_kg"] is not None


def test_a_level_that_is_there_needs_no_pace(client: TestClient, exercises: dict[str, str]) -> None:
    bench = exercises[BENCH]
    for day in range(0, 57, 7):
        log(client, day, bench, (97.5, 8))
    plan = one_module(client, line(bench, 3, "5-8", target_load_kg=100, target_by=on(90)))
    [found] = targets(client, plan)
    assert (found["state"], found["pace"]["state"]) == ("underway", "level_there")
    assert found["pace"]["needed"] is found["pace"]["recent"] is None


def test_a_date_that_came_only_says_so(client: TestClient, exercises: dict[str, str]) -> None:
    bench = exercises[BENCH]
    rising(client, bench, days=list(range(0, 57, 7)))
    plan = one_module(client, line(bench, 3, "5-8", target_load_kg=100, target_by=on(60)))
    assert targets(client, plan, 59)[0]["pace"]["state"] != "date_passed"
    # On the day itself the date is not over, but no time is left for a pace.
    for day, state in ((60, "date_today"), (61, "date_passed"), (90, "date_passed")):
        pace = targets(client, plan, day)[0]["pace"]
        assert (pace["state"], pace["needed"], pace["sessions_missing"]) == (state, None, None)


def test_a_done_target_needs_no_pace(client: TestClient, exercises: dict[str, str]) -> None:
    bench = exercises[BENCH]
    log(client, 0, bench, (90, 6))
    plan = one_module(client, line(bench, 3, "5-8", target_load_kg=85, target_by=on(90)))
    [found] = targets(client, plan)
    assert (found["state"], found["pace"]) == ("done_before", None)
    saved_with(client, plan, line(bench, 3, "5-8", target_load_kg=95, target_by=on(90)))
    log(client, 7, bench, (95, 5))
    [found] = targets(client, plan)
    assert (found["state"], found["pace"]) == ("reached", None)


def test_what_the_estimate_cannot_say_is_not_measurable(
    client: TestClient, exercises: dict[str, str]
) -> None:
    bench, weighted = exercises[BENCH], exercises[WEIGHTED]
    for day in range(0, 57, 7):
        log(client, day, bench, (60, 12))
        log(client, day, weighted, (5, 6), convention="added")
    plan = one_module(client, line(bench, 3, "12-15", target_load_kg=80, target_by=on(120)))
    pace = targets(client, plan)[0]["pace"]
    assert pace["state"] == "not_measurable"
    assert [item["code"] for item in pace["reasons"]] == ["reps_above_estimation_range"]
    # Added weight needs the body mass.
    saved_with(client, plan, line(weighted, 3, "5-8", target_load_kg=20, target_by=on(120)))
    pace = targets(client, plan)[0]["pace"]
    assert pace["state"] == "not_measurable" and pace["sessions_missing"] is None
    assert {item["code"] for item in pace["reasons"]} & {"no_body_mass", "body_mass_missing"}
    send(client, "POST", "/body-measurements", {"measured_on": on(50), "body_mass_kg": 80})
    assert targets(client, plan)[0]["pace"]["needed"] is not None


def test_another_range_is_compared_with_its_own_sets(
    client: TestClient, exercises: dict[str, str]
) -> None:
    bench = exercises[BENCH]
    for number, day in enumerate(range(0, 57, 7)):
        log(client, day, bench, (100 + 2.5 * (number // 2), 3))
    plan = one_module(client, line(bench, 3, "3-5", target_load_kg=130, target_by=on(300)))
    [found] = targets(client, plan)
    assert found["pace"]["recent"] is not None and found["pace"]["notes"] == []
    # Ten repetitions are converted from sets of three, and the answer says so.
    lighter = line(bench, 3, "10-12", target_load_kg=100, target_by=on(300))
    saved_with(client, plan, lighter)
    [found] = targets(client, plan)
    assert found["pace"]["recent"] is not None
    assert [item["code"] for item in found["pace"]["notes"]] == ["target_outside_rep_range"]
    # After the change of the trained range only the sessions since then count.
    for number in range(3):
        log(client, 63 + 7 * number, bench, (80, 10))
        found = targets(client, plan, 63 + 7 * number)[0]
    pace = found["pace"]
    assert (pace["state"], pace["recent"], pace["sessions_missing"]) == ("too_little_data", None, 4)


def test_a_goal_that_asks_for_the_same_is_named(
    client: TestClient, other_client: TestClient, exercises: dict[str, str]
) -> None:
    bench = exercises[BENCH]
    rising(client, bench, days=list(range(0, 57, 7)))
    log(other_client, 0, bench, (80, 5))
    plan = one_module(client, line(bench, 3, "5-8", target_load_kg=100, target_by=on(120)))
    [found] = targets(client, plan)
    goal_of(client, found, target_repetitions=6)
    goal_of(client, found, target_load_kg=102.5)
    goal_of(other_client, found)
    assert targets(client, plan)[0]["goal_id"] is None
    # Another date is still the same goal.
    goal = goal_of(client, found, deadline=on(200))
    assert targets(client, plan)[0]["goal_id"] == goal["id"]
    send(client, "DELETE", f"/goals/{goal['id']}")
    assert targets(client, plan)[0]["goal_id"] is None


def test_a_date_needs_a_target_load(client: TestClient, exercises: dict[str, str]) -> None:
    for wrong in (
        line(exercises[BENCH], 3, "5-8", target_by=on(90)),
        line(exercises[BENCH], 3, "5-8", start_load_kg=60, target_by=on(90)),
        line(muscle="chest", target_by=on(90)),
        line(exercises[BENCH], 3, "5-8", target_load_kg=100, target_by="31.03.2027"),
    ):
        payload = {"name": "P", "order": ["A"], "modules": [{"label": "A", "items": [wrong]}]}
        send(client, "POST", "/plans", payload, 422)


def test_the_demo_has_every_answer(demo: TestClient) -> None:
    text = (
        "Plan: Dates\n"
        "A:\nBarbell Bench Press 4x5-8 target 100 by 2027-03-31\n"
        "Seated Cable Row 3x8-12 target 85 by 2027-03-31\n"
        "Cable Face Pull 3x12-15 target 40 by 2027-01-31\n"
        "Incline Dumbbell Press 3x8-12 target 34 by 2026-12-10\n"
        "B:\nBarbell Bench Press 4x5-8 target 105 by 2027-03-31\n"
    )
    plan = from_text(demo, text)
    found = get(demo, f"/plans/{plan['id']}/targets", as_of=DAY.isoformat())["targets"]
    assert [item["pace"]["state"] for item in found] == [
        *("faster", "slower", "not_measurable", "date_passed", "about")
    ]
    # The table in section 9 of docs/plans/own-plan.md, in kg of estimated 1RM a week.
    [near, *_, far] = [item["pace"] for item in found]
    paces = [pace[name]["per_week"] for pace in (near, far) for name in ("needed", "recent")]
    assert paces == [pytest.approx(value, abs=0.005) for value in (0.58, 0.95, 0.97, 0.95)]
    # A date moves nothing in the next workout.
    dated = get(demo, "/planning/next-workout", as_of=DAY.isoformat())["proposal"]
    plain = from_text(demo, text.replace(" by 2027-03-31", "").replace(" by 2027-01-31", ""))
    assert plain["id"] != plan["id"]
    undated = get(demo, "/planning/next-workout", as_of=DAY.isoformat())["proposal"]
    assert {**dated, "plan": None} == {**undated, "plan": None}


def test_only_a_date_has_a_pace() -> None:
    goal = GoalSpec(
        key=KEY, goal_type=GoalType.LOAD_FOR_REPS, target_load_kg=100, target_repetitions=5
    )
    with pytest.raises(ValueError, match="date"):
        target_pace(goal, None, as_of=START)
    assert (
        target_pace(
            GoalSpec(
                key=KEY,
                goal_type=GoalType.LOAD_FOR_REPS,
                target_load_kg=100,
                target_repetitions=5,
                deadline=date(2026, 6, 1) + timedelta(days=30),
            ),
            None,
            as_of=START,
        ).state
        is PaceState.TOO_LITTLE_DATA
    )
