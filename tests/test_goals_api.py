"""Goals, goal forecasts, saved forecasts and stagnation through the API (V0.4).

Synthetic history only: weekly bench sessions of 3 × 8 on one bar, the load rising 1 kg a week.
"""

from collections.abc import Callable
from datetime import date, timedelta

import pytest
from ast_app import goals
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.models import Goal, GoalForecastSnapshot, ModelVersion
from fastapi.testclient import TestClient
from processor_time import relative_cost
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from test_progression_api import bar, get, save_workout, working  # noqa: F401

API = "/api/v1"
GOALS = f"{API}/goals"
START = date(2026, 8, 3)
WEEKS = 16
LAST = START + timedelta(weeks=WEEKS - 1)
FORECAST_COST_LIMIT = 3.5  # Measured 1.6 to 1.9, idle and with 12 busy processes.
AS_OF = LAST.isoformat()


@pytest.fixture
def weekly(client: TestClient, bench: dict, bar: dict) -> dict:  # noqa: F811
    workouts = [
        save_workout(
            client,
            bench["id"],
            (START + timedelta(weeks=week)).isoformat(),
            [working(80 + week, 8)] * 3,
            equipment_id=bar["id"],
        )
        for week in range(WEEKS)
    ]
    return {"bench": bench, "bar": bar, "workouts": workouts}


def goal_payload(history: dict, **changes: object) -> dict:
    return {
        "exercise_id": history["bench"]["id"],
        "equipment_id": history["bar"]["id"],
        "loading_convention": "total",
        "execution": "bilateral",
        "goal_type": "load_for_reps",
        "target_load_kg": 100,
        "target_repetitions": 8,
        "deadline": (LAST + timedelta(days=60)).isoformat(),
        "priority": 1,
        "planned_sessions_per_week": 2,
        "notes": "Synthetic goal",
    } | changes


def create(client: TestClient, payload: dict) -> dict:
    response = client.post(GOALS, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def update_payload(goal: dict, history: dict, **changes: object) -> dict:
    return (
        goal_payload(history) | {"status": goal["status"], "revision": goal["revision"]} | changes
    )


def codes(items: list[dict]) -> list[str]:
    return [item["code"] for item in items]


def count(settings: Settings, model: type) -> int:
    engine = make_engine(settings)
    try:
        with Session(engine) as session:
            return session.scalar(select(func.count()).select_from(model))
    finally:
        engine.dispose()


def test_a_goal_is_created_listed_and_forecast(
    client: TestClient, weekly: dict, set_today: Callable[..., None]
) -> None:
    set_today(LAST, goals)
    goal = create(client, goal_payload(weekly))
    assert goal["group"]["exercise_name"] == "Barbell Bench Press"
    assert goal["group"]["equipment_name"] == "Synthetic progression bar"
    assert (goal["status"], goal["revision"], goal["priority"]) == ("active", 1, 1)
    assert goal["state"] == "active"

    [listed] = get(client, GOALS, as_of=AS_OF)
    assert listed["id"] == goal["id"]
    assert (listed["state"], listed["measurability"], listed["unit"]) == (
        "active",
        "measurable",
        "kg",
    )
    assert listed["best"]["for_target"]["weight_kg"] == 95
    assert listed["level"] == pytest.approx(94 * (1 + 8 / 30 + 36 / 29) / 2, abs=0.01)
    assert listed["required_change"] > 0
    assert listed["stagnation"]["state"] == "not_stalled"

    forecast = get(client, f"{GOALS}/{goal['id']}/forecast", as_of=AS_OF)
    assert forecast["version"] == "ast-forecast-v1"
    assert forecast["goal"]["id"] == goal["id"]
    assert len(forecast["series"]) == WEEKS and all(p["in_range"] for p in forecast["series"])
    assert forecast["rep_range"] == {
        "reference": 8,
        "low": 6,
        "high": 10,
        "changed_on": None,
        "previous_repetitions": None,
    }
    assert forecast["observed_pace"]["per_week"] == pytest.approx(1.25, abs=0.01)
    assert [item["days_ahead"] for item in forecast["forecasts"]] == [28, 56, 60, 84]
    deadline = next(item for item in forecast["forecasts"] if item["is_deadline"])
    # One group cannot pass the gate: the trend is not shown, the no-change forecast is.
    assert deadline["trend"] is None and deadline["no_change"] == forecast["level"]
    assert codes(deadline["reasons"]) == ["gate_no_evidence"]
    # 60 days after the last session fall in the 56-day horizon's window of 56 to 63 days.
    assert deadline["gate_horizon"] == 56
    assert deadline["no_change_error"] is None
    assert forecast["gate_class"] == "normal"
    assert [gate["horizon"] for gate in forecast["gates"]] == [14, 28, 56, 84, 126, 182]
    assert all(
        not gate["evidence"] and gate["naive_error"] is None and gate["median_error"] is None
        for gate in forecast["gates"]
    )
    assert forecast["gates"][0]["per_group"][0]["group"]["exercise_name"] == "Barbell Bench Press"
    assert forecast["gate_rules"] == {
        "forecasts": 20,
        "groups": 3,
        "group_forecasts": 3,
        "target_dates": 10,
        "skill": 0.1,
        "reference_models": ["naive", "median"],
        "target_window_days": 7,
        "fastest_windows": 4,
        "fastest_span_days": 28,
    }
    assert forecast["schedule"]["sessions_left"] == 8
    assert forecast["schedule"]["planned_sessions_left"] == 17
    assert forecast["effectiveness"]["shown"] is False
    assert forecast["trend_line"] is None


def test_a_target_outside_the_repetition_range_shows_the_spread_and_the_best_set(
    client: TestClient, weekly: dict
) -> None:
    goal = create(client, goal_payload(weekly, target_load_kg=110, target_repetitions=1))
    forecast = get(client, f"{GOALS}/{goal['id']}/forecast", as_of=AS_OF)
    [note] = [
        item for item in forecast["notes_codes"] if item["code"] == "target_outside_rep_range"
    ]
    assert note["params"]["repetitions"] == 1
    assert (note["params"]["range_low"], note["params"]["range_high"]) == (6, 10)
    assert forecast["conversion_spread"] == {"low_pct": 1.01, "high_pct": 2.25}
    assert forecast["best"]["for_target"]["weight_kg"] == 95
    assert forecast["best"]["heaviest"]["repetitions"] == 8
    assert forecast["target_value"] == 110
    assert forecast["measurability"] == "measurable"


def test_preview_writes_nothing_and_explains_measurability(
    client: TestClient, settings: Settings, weekly: dict
) -> None:
    response = client.post(f"{GOALS}/preview", json=goal_payload(weekly, as_of="2026-08-24"))
    assert response.status_code == 200, response.text
    preview = response.json()
    assert preview["measurability"] == "partly_measurable"
    assert codes(preview["reasons"]) == ["few_sessions"]
    assert preview["reasons"][0]["params"] == {"points": 4, "required": 6, "days": 84}
    assert preview["best"]["for_target"]["weight_kg"] == 83
    too_many = client.post(
        f"{GOALS}/preview", json=goal_payload(weekly, target_repetitions=12, as_of=AS_OF)
    )
    assert too_many.json()["measurability"] == "not_measurable"
    assert codes(too_many.json()["reasons"]) == ["reps_above_estimation_range"]
    assert count(settings, Goal) == 0


@pytest.mark.parametrize(
    ("changes", "status"),
    [
        ({"target_repetitions": 0}, 422),
        ({"target_repetitions": 101}, 422),
        ({"target_load_kg": None}, 422),
        ({"target_load_kg": 0}, 422),
        ({"target_load_kg": 100.005}, 422),
        ({"priority": 4}, 422),
        ({"planned_sessions_per_week": 0}, 422),
        ({"loading_convention": "bodyweight", "goal_type": "reps_at_load"}, 422),
        ({"loading_convention": "bodyweight", "target_load_kg": None}, 422),
        ({"goal_type": "unknown"}, 422),
        ({"deadline": "2027-02-30"}, 422),
        ({"exercise_id": "00000000-0000-4000-8000-000000000999"}, 404),
        ({"equipment_id": "00000000-0000-4000-8000-000000000999"}, 404),
    ],
)
def test_invalid_goals_are_refused(
    client: TestClient, settings: Settings, weekly: dict, changes: dict, status: int
) -> None:
    response = client.post(GOALS, json=goal_payload(weekly, **changes))
    assert response.status_code == status, response.text
    assert count(settings, Goal) == 0


def test_zero_added_load_and_bodyweight_repetition_goals_are_valid(
    client: TestClient, weekly: dict
) -> None:
    added = goal_payload(weekly, loading_convention="added", target_load_kg=0, equipment_id=None)
    assert create(client, added)["measurability"] == "not_measurable"
    bodyweight = goal_payload(
        weekly,
        loading_convention="bodyweight",
        goal_type="reps_at_load",
        target_load_kg=None,
        target_repetitions=15,
        equipment_id=None,
    )
    created = create(client, bodyweight)
    assert (created["unit"], created["target_value"]) == ("reps", 15)


def test_edits_need_the_current_revision_and_abandon_keeps_the_goal(
    client: TestClient, weekly: dict
) -> None:
    goal = create(client, goal_payload(weekly))
    path = f"{GOALS}/{goal['id']}"
    changed = client.put(path, json=update_payload(goal, weekly, target_load_kg=105))
    assert changed.status_code == 200, changed.text
    assert (changed.json()["revision"], changed.json()["target_load_kg"]) == (2, 105)
    stale = client.put(path, json=update_payload(goal, weekly, target_load_kg=110))
    assert (stale.status_code, stale.json()) == (
        409,
        {"detail": "The goal changed. Reload it and try again."},
    )
    abandoned = client.put(
        path, json=update_payload(changed.json(), weekly, status="abandoned", target_load_kg=105)
    )
    assert (abandoned.json()["status"], abandoned.json()["state"]) == ("abandoned", "abandoned")
    assert get(client, path)["revision"] == 3


def test_reached_and_expired_goals_are_computed(client: TestClient, weekly: dict) -> None:
    reached = create(client, goal_payload(weekly, target_load_kg=90))
    forecast = get(client, f"{GOALS}/{reached['id']}/forecast", as_of=AS_OF)
    assert (forecast["state"], forecast["reached_on"]) == ("reached", "2026-10-12")
    assert forecast["reached_by"]["weight_kg"] == 90
    expired = create(client, goal_payload(weekly, target_load_kg=150, deadline="2026-11-01"))
    summary = get(client, f"{GOALS}/{expired['id']}", as_of=AS_OF)
    assert summary["state"] == "expired"
    assert codes(summary["reasons"]) == ["deadline_passed"]
    # Earlier, the same goal was active and the 90 kg goal not yet reached.
    assert get(client, f"{GOALS}/{expired['id']}", as_of="2026-10-01")["state"] == "active"
    assert get(client, f"{GOALS}/{reached['id']}", as_of="2026-10-01")["state"] == "active"


def test_a_forecast_follows_edits_of_the_history(client: TestClient, weekly: dict) -> None:
    goal = create(client, goal_payload(weekly))
    before = get(client, f"{GOALS}/{goal['id']}/forecast", as_of=AS_OF)
    last = weekly["workouts"][-1]
    entry = last["exercises"][0]
    payload = {
        "title": last["title"],
        "performed_on": last["performed_on"],
        "status": "completed",
        "notes": last["notes"],
        "readiness": last["readiness"],
        "revision": last["revision"],
        "exercises": [
            {
                key: value
                for key, value in entry.items()
                if key not in {"exercise_name", "equipment_name"}
            }
            | {"sets": [item | {"weight_kg": 100} for item in entry["sets"]]}
        ],
    }
    response = client.put(f"{API}/workouts/{last['id']}", json=payload)
    assert response.status_code == 200, response.text
    after = get(client, f"{GOALS}/{goal['id']}/forecast", as_of=AS_OF)
    assert after["state"] == "reached" and before["state"] == "active"
    assert after["series"][-1]["value"] > before["series"][-1]["value"]


def put_last_workout(client: TestClient, workout: dict, weight: float) -> dict:
    entry = workout["exercises"][0]
    payload = {
        "title": workout["title"],
        "performed_on": workout["performed_on"],
        "status": "completed",
        "notes": workout["notes"],
        "readiness": workout["readiness"],
        "revision": workout["revision"],
        "exercises": [
            {
                key: value
                for key, value in entry.items()
                if key not in {"exercise_name", "equipment_name"}
            }
            | {"sets": [item | {"weight_kg": weight} for item in entry["sets"]]}
        ],
    }
    response = client.put(f"{API}/workouts/{workout['id']}", json=payload)
    assert response.status_code == 200, response.text
    return response.json()


def test_lowering_or_deleting_the_reaching_set_makes_the_goal_active_again(
    client: TestClient, weekly: dict
) -> None:
    """Review P3-14: attainment is recomputed from the sets that remain."""
    goal = create(client, goal_payload(weekly))
    path = f"{GOALS}/{goal['id']}"
    raised = put_last_workout(client, weekly["workouts"][-1], 100)
    assert get(client, path, as_of=AS_OF)["state"] == "reached"
    put_last_workout(client, raised, 95)
    assert get(client, path, as_of=AS_OF)["state"] == "active"
    raised = put_last_workout(client, get(client, f"{API}/workouts/{raised['id']}"), 100)
    assert get(client, path, as_of=AS_OF)["reached_on"] == raised["performed_on"]
    assert client.delete(f"{API}/workouts/{raised['id']}").status_code == 204
    after = get(client, path, as_of=AS_OF)
    assert (after["state"], after["reached_on"]) == ("active", None)


def test_snapshots_are_saved_listed_and_deleted_with_their_goal(
    client: TestClient, settings: Settings, weekly: dict
) -> None:
    goal = create(client, goal_payload(weekly))
    path = f"{GOALS}/{goal['id']}/forecast-snapshots"
    first = client.post(path, json={"as_of": "2026-10-01"})
    assert first.status_code == 201, first.text
    second = client.post(path, json={"as_of": AS_OF}).json()
    saved = first.json()
    assert (saved["version"], saved["generated_on"]) == ("ast-forecast-v1", "2026-10-01")
    assert saved["snapshot"]["as_of"] == "2026-10-01"
    assert len(saved["snapshot"]["series"]) == 9
    assert saved["snapshot"]["config_hash"]
    assert [item["id"] for item in get(client, path)] == [second["id"], saved["id"]]

    engine = make_engine(settings)
    try:
        with Session(engine) as session:
            [version] = session.scalars(select(ModelVersion).where(ModelVersion.kind == "forecast"))
            assert version.version == "ast-forecast-v1"
            version.config_hash = "changed"
            session.commit()
    finally:
        engine.dispose()
    refused = client.post(path, json={"as_of": AS_OF})
    assert refused.status_code == 409
    assert "changed without a new version" in refused.json()["detail"]

    assert client.delete(f"{GOALS}/{goal['id']}").status_code == 204
    assert client.get(f"{GOALS}/{goal['id']}").status_code == 404
    assert count(settings, GoalForecastSnapshot) == 0


def test_a_catalog_merge_moves_goals_to_the_surviving_exercise(
    client: TestClient, weekly: dict, set_today: Callable[..., None]
) -> None:
    set_today(LAST, goals)
    submitted = client.post(f"{API}/exercise-requests", json={"name": "Synthetic bench variant"})
    provisional = submitted.json()
    goal = create(client, goal_payload(weekly, exercise_id=provisional["id"]))
    assert goal["measurability"] == "partly_measurable"
    merged = client.post(
        f"{API}/exercises/{provisional['id']}/merge", json={"target_id": weekly["bench"]["id"]}
    )
    assert merged.status_code == 200, merged.text
    moved = get(client, f"{GOALS}/{goal['id']}", as_of=AS_OF)
    assert moved["group"]["exercise_id"] == weekly["bench"]["id"]
    assert (moved["revision"], moved["measurability"]) == (2, "measurable")
    # A goal named by the merged exercise resolves to the survivor.
    again = create(client, goal_payload(weekly, exercise_id=provisional["id"]))
    assert again["group"]["exercise_id"] == weekly["bench"]["id"]


def test_stagnation_lists_active_groups_and_next_session_carries_it(
    client: TestClient, weekly: dict
) -> None:
    result = get(client, f"{API}/analytics/stagnation", as_of=AS_OF)
    assert result["version"] == "ast-forecast-v1"
    [group] = result["groups"]
    assert group["group"]["exercise_name"] == "Barbell Bench Press"
    assert group["stagnation"]["state"] == "not_stalled"
    assert group["stagnation"]["noise_limit_pct"] == 10.0
    assert get(client, f"{API}/analytics/stagnation", as_of="2027-06-01")["groups"] == []
    session = get(client, f"{API}/progression/next-session", as_of=AS_OF)
    [proposal] = session["groups"]
    assert proposal["stagnation"]["state"] == "not_stalled"
    assert proposal["stagnation"]["sessions"] == 8


def test_a_plateau_is_stalled_in_both_places(client: TestClient, bench: dict, bar: dict) -> None:  # noqa: F811
    loads = [100, 101, 102, 103, 104, 105] + [104, 105] * 4
    for week, load in enumerate(loads):
        day = (START + timedelta(weeks=week)).isoformat()
        save_workout(client, bench["id"], day, [working(load, 8)], equipment_id=bar["id"])
    as_of = (START + timedelta(weeks=len(loads) - 1)).isoformat()
    [group] = get(client, f"{API}/analytics/stagnation", as_of=as_of)["groups"]
    assert group["stagnation"]["state"] == "stalled"
    assert group["stagnation"]["sessions_since_best"] == 8
    [proposal] = get(client, f"{API}/progression/next-session", as_of=as_of)["groups"]
    assert proposal["stagnation"] == group["stagnation"]


def test_reference_dates_near_the_calendar_ends_are_refused(client: TestClient) -> None:
    for as_of in ("0001-01-02", "9999-12-01"):
        response = client.get(f"{API}/analytics/stagnation", params={"as_of": as_of})
        assert response.status_code == 422


def test_the_forecast_stays_fast_on_10000_sets(
    client: TestClient,
    bench: dict,
    bar: dict,  # noqa: F811
) -> None:
    """Plan section 10: 10,000 synthetic sets, including the gate's walk-forward."""
    exercises = [
        item["id"] for item in client.get(f"{API}/exercises", params={"limit": 200}).json()[:10]
    ]
    day = date(2023, 1, 2)
    for index in range(250):
        entries = [
            {
                "exercise_id": exercise,
                "loading_convention": "total",
                "execution": "bilateral",
                "sets": [working(40 + index * 0.1 + number, 5 + (index + number) % 5)] * 4,
            }
            for number, exercise in enumerate(exercises)
        ]
        response = client.post(
            f"{API}/workouts",
            json={
                "title": "Synthetic load",
                "performed_on": (day + timedelta(days=3 * index)).isoformat(),
                "status": "completed",
                "exercises": entries,
            },
        )
        assert response.status_code == 201, response.text
    payload = goal_payload({"bench": {"id": exercises[0]}, "bar": bar}, equipment_id=None)
    goal = create(client, payload | {"target_load_kg": 200, "target_repetitions": 5})
    as_of = (day + timedelta(days=3 * 249)).isoformat()
    path = f"{GOALS}/{goal['id']}/forecast"
    forecast = get(client, path, as_of=as_of)
    assert sum(gate["forecasts"] for gate in forecast["gates"]) > 1000
    cost = relative_cost(lambda: get(client, path, as_of=as_of))
    assert cost < FORECAST_COST_LIMIT, cost
