"""Read-only training analytics API: session bests, muscle volume, periods (synthetic data)."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

API = "/api/v1"


def find_exercise(client: TestClient, name: str) -> dict:
    [exercise] = [
        item
        for item in client.get(f"{API}/exercises", params={"q": name}).json()
        if item["canonical_name"] == name
    ]
    return exercise


@pytest.fixture
def catalog(client: TestClient, run_seed: Callable[[], int]) -> Callable[[str], dict]:
    assert run_seed() > 0
    return lambda name: find_exercise(client, name)


def working(weight: float | None, reps: int, rir: float | None = 0, **changes: object) -> dict:
    return {
        "set_type": "working",
        "status": "completed",
        "weight_kg": weight,
        "repetitions": reps,
        "rir": rir,
        **changes,
    }


def save_workout(
    client: TestClient,
    entries: list[tuple[dict, list[dict]]],
    *,
    day: str,
    convention: str = "total",
    status: str = "completed",
) -> dict:
    response = client.post(
        f"{API}/workouts",
        json={
            "title": "Synthetic analytics session",
            "performed_on": day,
            "status": status,
            "exercises": [
                {
                    "exercise_id": exercise["id"],
                    "loading_convention": convention,
                    "execution": "bilateral",
                    "sets": sets,
                }
                for exercise, sets in entries
            ],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def get(client: TestClient, path: str, **params: object) -> dict:
    response = client.get(f"{API}{path}", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def edit_first_set(client: TestClient, workout: dict, **changes: object) -> None:
    payload = {
        key: workout[key]
        for key in ("title", "performed_on", "status", "notes", "readiness", "exercises")
    }
    payload["revision"] = workout["revision"]
    for entry in payload["exercises"]:
        entry.pop("exercise_name")
        entry.pop("equipment_name")
    payload["exercises"][0]["sets"][0].update(changes)
    response = client.put(f"{API}/workouts/{workout['id']}", json=payload)
    assert response.status_code == 200, response.text


REGRESSION_SETS = [
    {**working(60, 5, None), "set_type": "warm_up"},
    working(80, 9),
    working(95, 8),
    working(100, 1),
    {**working(105, 0), "set_type": "failed_attempt", "status": "failed"},
]


def test_session_bests_through_the_api(client: TestClient, catalog: Callable[[str], dict]) -> None:
    bench = catalog("Barbell Bench Press")
    first = save_workout(client, [(bench, REGRESSION_SETS)], day="2026-11-20")
    save_workout(client, [(bench, [working(100, 3, 1)])], day="2026-11-27")
    save_workout(client, [(bench, [working(150, 1)])], day="2026-11-28", status="draft")
    data = get(client, f"/exercises/{bench['id']}/session-bests", as_of="2026-12-13")
    assert data["exercise_name"] == "Barbell Bench Press"
    assert data["model"]["version"] == "ast-strength-v1"
    assert data["training_model"]["version"] == "ast-training-v2"
    assert data["training_model"]["min_sessions_for_bests"] == 2
    [group] = data["groups"]
    assert group["group"]["load_basis"] == "recorded"
    regression, later = group["sessions"]
    assert regression["workout_id"] == first["id"]
    assert regression["counted_sets"] == 3
    load = regression["best_load"]
    assert (load["kind"], load["value_kg"], load["recorded_weight_kg"], load["repetitions"]) == (
        "measured",
        100.0,
        100.0,
        1,
    )
    raw = regression["best_raw_e1rm"]
    assert (raw["kind"], raw["value_kg"]) == ("estimated", 119.13)
    assert raw["estimate"]["epley_kg"] == 120.33 and raw["estimate"]["brzycki_kg"] == 117.93
    assert raw["estimate"]["model_divergence_kg"] == 2.4
    # 100 × 3 at RIR 1: raw n = 3 (Epley 110.00, Brzycki 105.88), adjusted n = 4 (Epley
    # 113.33, Brzycki 109.09).
    assert later["best_raw_e1rm"]["value_kg"] == 107.94
    assert later["best_rir_adjusted_e1rm"]["value_kg"] == 111.21
    excluded = {item["reason"]: item["sets"] for item in group["excluded"]}
    assert (excluded["warm_up"], excluded["failed_attempt"]) == (1, 1)

    windowed = get(
        client,
        f"/exercises/{bench['id']}/session-bests",
        as_of="2026-11-25",
        window="30",
    )
    assert windowed["window_start"] == "2026-10-27"
    assert [item["performed_on"] for item in windowed["groups"][0]["sessions"]] == ["2026-11-20"]

    edit_first_set(client, first, set_type="working", rir=0, weight_kg=90, repetitions=10)
    data = get(client, f"/exercises/{bench['id']}/session-bests", as_of="2026-12-13")
    assert data["groups"][0]["sessions"][0]["counted_sets"] == 4

    missing = "00000000-0000-4000-8000-00000000abcd"
    assert client.get(f"{API}/exercises/{missing}/session-bests").status_code == 404


def test_session_bests_of_a_merged_exercise_return_404_and_move_to_the_target(
    client: TestClient,
) -> None:
    exercises = {}
    for name in ("Synthetic Press A", "Synthetic Press B"):
        response = client.post(f"{API}/exercises", json={"canonical_name": name})
        assert response.status_code == 201, response.text
        exercises[name] = response.json()
    source, target = exercises["Synthetic Press A"], exercises["Synthetic Press B"]
    save_workout(client, [(source, [working(100, 5)])], day="2026-11-01")
    save_workout(client, [(target, [working(90, 5)])], day="2026-11-15")
    merge = client.post(f"{API}/exercises/{source['id']}/merge", json={"target_id": target["id"]})
    assert merge.status_code == 200, merge.text

    response = client.get(
        f"{API}/exercises/{source['id']}/session-bests", params={"as_of": "2026-12-13"}
    )
    assert response.status_code == 404
    data = get(client, f"/exercises/{target['id']}/session-bests", as_of="2026-12-13")
    [group] = data["groups"]
    assert [
        (item["performed_on"], item["best_load"]["value_kg"]) for item in group["sessions"]
    ] == [("2026-11-01", 100.0), ("2026-11-15", 90.0)]


@pytest.mark.parametrize(
    ("path", "params"),
    [
        ("/analytics/muscle-volume", {"as_of": "0001-01-10", "weeks": 8}),
        # The week of 9999-12-31 would end in the year 10000.
        ("/analytics/muscle-volume", {"as_of": "9999-12-31", "weeks": 1}),
        ("/analytics/overview", {"as_of": "0001-01-10"}),
        ("/analytics/muscle-map", {"as_of": "0001-01-10", "period": "28"}),
        ("/exercises/{id}/session-bests", {"as_of": "0001-01-10", "window": "365"}),
        ("/exercises/{id}/records", {"as_of": "0001-01-10", "window": "365"}),
        ("/exercises/{id}/strength", {"as_of": "0001-01-10", "window": "30"}),
    ],
)
def test_reference_dates_at_the_ends_of_the_calendar_return_422(
    client: TestClient, catalog: Callable[[str], dict], path: str, params: dict
) -> None:
    bench = catalog("Barbell Bench Press")
    response = client.get(f"{API}{path.format(id=bench['id'])}", params=params)
    assert response.status_code == 422, response.text
    assert "reference date" in response.json()["detail"]


def test_early_reference_dates_that_fit_the_calendar_still_work(
    client: TestClient, catalog: Callable[[str], dict]
) -> None:
    bench = catalog("Barbell Bench Press")
    # 0001-01-01 is a Monday, so one week ending on Sunday 0001-01-07 fits.
    volume = get(client, "/analytics/muscle-volume", as_of="0001-01-07", weeks=1)
    assert volume["weeks"][0]["week_start"] == "0001-01-01"
    bests = get(client, f"/exercises/{bench['id']}/session-bests", as_of="0001-01-10", window="all")
    assert bests["groups"] == []


def test_muscle_volume_through_the_api(client: TestClient, catalog: Callable[[str], dict]) -> None:
    bench = catalog("Barbell Bench Press")
    curl = catalog("Dumbbell Biceps Curl")
    sets = [
        {**working(60, 5, None), "set_type": "warm_up"},
        working(100, 5),
        working(100, 5),
        working(100, 5),
        # Failed after 3 repetitions: counts toward volume, never toward records.
        working(100, 3, status="failed", muscular_failure=True),
        {**working(120, 0), "set_type": "failed_attempt", "status": "failed"},
    ]
    save_workout(
        client, [(bench, sets), (curl, [working(12, 10), working(12, 10)])], day="2026-12-08"
    )
    save_workout(client, [(bench, [working(140, 5)])], day="2026-12-09", status="draft")
    save_workout(client, [(bench, [working(140, 5)])], day="2026-12-11")

    data = get(client, "/analytics/muscle-volume", as_of="2026-12-10", weeks=2)
    assert data["model"]["version"] == "ast-training-v2"
    assert data["weeks"] == [
        {"week_start": "2026-11-30", "week_end": "2026-12-06", "complete": True},
        {"week_start": "2026-12-07", "week_end": "2026-12-13", "complete": False},
    ]
    assert len(data["muscles"]) == 21 and data["muscles"][0]["muscle"] == "pectorals"
    rows = {row["muscle"]: row for row in data["muscles"]}
    assert rows["pectorals"]["weeks"][1] == {"direct_sets": 4, "weighted_sets": 4.0, "sessions": 1}
    assert rows["pectorals"]["weeks"][0]["direct_sets"] == 0
    assert rows["triceps"]["total"]["weighted_sets"] == 2.0
    assert rows["biceps"]["total"]["direct_sets"] == 2
    assert (rows["pectorals"]["group"], rows["pectorals"]["view"]) == ("chest", "front")
    groups = {item["group"]["exercise_name"]: item for item in data["load_groups"]}
    bench_load = groups["Barbell Bench Press"]
    assert bench_load["total"] == {
        "sets": 4,
        "sessions": 1,
        "sets_without_load": 0,
        "volume_load_kg": 1800.0,
    }
    assert [(item["muscle"], item["role"], item["weight"]) for item in bench_load["muscles"]] == [
        ("pectorals", "primary", 1.0),
        ("anterior_deltoids", "secondary", 0.5),
        ("triceps", "secondary", 0.5),
    ]
    # Dumbbell loads stay in their own group and are never added to the barbell group.
    assert groups["Dumbbell Biceps Curl"]["total"]["volume_load_kg"] == 240.0
    excluded = {item["reason"]: item["sets"] for item in data["excluded"]}
    assert excluded == {"warm_up": 1, "failed_attempt": 1}

    # Assignments are read on each request: a changed weight or a removed assignment applies.
    response = client.put(
        f"{API}/exercises/{bench['id']}/muscles",
        json={"muscles": [{"muscle": "triceps", "role": "secondary", "weight": 0.75}]},
    )
    assert response.status_code == 200, response.text
    data = get(client, "/analytics/muscle-volume", as_of="2026-12-10", weeks=2)
    rows = {row["muscle"]: row for row in data["muscles"]}
    assert rows["triceps"]["total"]["weighted_sets"] == 3.0
    assert rows["pectorals"]["total"]["direct_sets"] == 0
    response = client.put(f"{API}/exercises/{curl['id']}/muscles", json={"muscles": []})
    assert response.status_code == 200, response.text
    data = get(client, "/analytics/muscle-volume", as_of="2026-12-10", weeks=2)
    assert data["unassigned"]["weeks"] == [0, 2]
    assert data["unassigned"]["exercises"] == [
        {"exercise_id": curl["id"], "exercise_name": "Dumbbell Biceps Curl"}
    ]

    for weeks in (0, 53):
        assert (
            client.get(f"{API}/analytics/muscle-volume", params={"weeks": weeks}).status_code == 422
        )


def test_bodyweight_volume_load_follows_body_measurements(
    client: TestClient, catalog: Callable[[str], dict]
) -> None:
    push_up = catalog("Push-Up")
    save_workout(
        client,
        [(push_up, [working(None, 10), working(None, 10)])],
        day="2026-12-08",
        convention="bodyweight",
    )

    def push_up_load() -> dict:
        data = get(client, "/analytics/muscle-volume", as_of="2026-12-10", weeks=1)
        [group] = data["load_groups"]
        assert group["group"]["load_basis"] == "effective"
        return group["total"]

    assert push_up_load() == {
        "sets": 2,
        "sessions": 1,
        "sets_without_load": 2,
        "volume_load_kg": None,
    }
    response = client.post(
        f"{API}/body-measurements", json={"measured_on": "2026-12-01", "body_mass_kg": 80.5}
    )
    assert response.status_code == 201, response.text
    assert push_up_load()["volume_load_kg"] == 1610.0


def test_period_comparison_through_the_api(
    client: TestClient, catalog: Callable[[str], dict]
) -> None:
    bench = catalog("Barbell Bench Press")
    extension = catalog("Leg Extension")

    def bench_sets(weight: float) -> list[dict]:
        return [working(weight, 5, 2) for _ in range(3)]

    save_workout(client, [(bench, bench_sets(100))], day="2026-11-03")
    save_workout(client, [(bench, bench_sets(100))], day="2026-11-10")
    save_workout(
        client, [(bench, bench_sets(105)), (extension, [working(50, 12)])], day="2026-11-17"
    )
    save_workout(
        client,
        [(bench, [*bench_sets(105), working(110, 3, status="failed")])],
        day="2026-11-24",
    )
    data = get(
        client,
        "/analytics/period-comparison",
        a_start="2026-11-02",
        a_end="2026-11-15",
        b_start="2026-11-16",
        b_end="2026-11-29",
    )
    assert data["a"] == {"start": "2026-11-02", "end": "2026-11-15", "days": 14}
    assert data["model"]["version"] == "ast-training-v2"
    assert data["strength_model"]["version"] == "ast-strength-v1"
    groups = {item["group"]["exercise_name"]: item for item in data["groups"]}
    pressed = groups["Barbell Bench Press"]
    assert (pressed["a"]["sessions"], pressed["a"]["sets"], pressed["a"]["sets_per_week"]) == (
        2,
        6,
        3.0,
    )
    assert (pressed["b"]["sets"], pressed["b"]["volume_load_per_week_kg"]) == (7, 1740.0)
    assert pressed["a"]["best_load"]["value_kg"] == 100.0
    assert pressed["b"]["best_load"]["value_kg"] == 105.0
    assert pressed["a"]["best_raw_e1rm"]["kind"] == "estimated"
    assert pressed["difference"]["best_load_kg"] == {"value": 5.0, "status": "ok"}
    assert pressed["difference"]["volume_load_per_week_kg"] == {"value": 240.0, "status": "ok"}
    # 114.58 and 120.31 after rounding: the difference adds up with the displayed values.
    assert pressed["a"]["best_raw_e1rm"]["value_kg"] == 114.58
    assert pressed["b"]["best_raw_e1rm"]["value_kg"] == 120.31
    assert pressed["difference"]["best_raw_e1rm_kg"]["value"] == pytest.approx(5.73)
    leg = groups["Leg Extension"]
    assert (leg["a"]["sessions"], leg["b"]["sessions"]) == (0, 1)
    # No sets: no best load, and a volume load of 0 kg rather than "no data".
    assert leg["a"]["best_load"] is None and leg["a"]["volume_load_kg"] == 0.0
    # Totals compare without a session threshold (ast-training-v2): 0 → 1 set in two weeks, and
    # 0 → 600 kg. The best needs 2 sessions with a best in each period.
    assert leg["difference"]["sets_per_week"] == {"value": 0.5, "status": "ok"}
    assert leg["difference"]["volume_load_per_week_kg"] == {"value": 300.0, "status": "ok"}
    assert leg["difference"]["best_load_kg"] == {"value": None, "status": "insufficient_data"}
    muscles = {item["muscle"]: item for item in data["muscles"]}
    assert len(muscles) == 21
    assert muscles["pectorals"]["a"]["direct_sets_per_week"] == 3.0
    assert muscles["pectorals"]["difference"]["direct_sets_per_week"] == {
        "value": 0.5,
        "status": "ok",
    }
    assert muscles["quadriceps"]["b"]["direct_sets"] == 1
    assert muscles["quadriceps"]["difference"]["direct_sets_per_week"] == {
        "value": 0.5,
        "status": "ok",
    }
    totals = data["totals"]
    assert (totals["a"]["sets"], totals["b"]["sets"]) == (6, 8)
    assert totals["difference"]["sets_per_week"] == {"value": 1.0, "status": "ok"}


def test_unknown_volume_load_difference_is_no_data(
    client: TestClient, catalog: Callable[[str], dict]
) -> None:
    push_up = catalog("Push-Up")
    for day in ("2026-11-03", "2026-11-10", "2026-11-17", "2026-11-24"):
        save_workout(client, [(push_up, [working(None, 10)])], day=day, convention="bodyweight")
    data = get(
        client,
        "/analytics/period-comparison",
        a_start="2026-11-02",
        a_end="2026-11-15",
        b_start="2026-11-16",
        b_end="2026-11-29",
    )
    [group] = data["groups"]
    assert (group["a"]["sessions"], group["b"]["sessions"]) == (2, 2)
    assert group["a"]["volume_load_per_week_kg"] is None
    # Enough sessions, but no body mass: the volume load is unknown, not "insufficient".
    assert group["difference"]["volume_load_per_week_kg"] == {"value": None, "status": "no_data"}
    assert group["difference"]["sets_per_week"] == {"value": 0.0, "status": "ok"}


@pytest.mark.parametrize(
    "params",
    [
        # Overlapping periods
        {"a_start": "2026-11-02", "a_end": "2026-11-16", "b_start": "2026-11-16"},
        # Period A after period B
        {"a_start": "2026-11-16", "a_end": "2026-11-29", "b_start": "2026-11-02"},
        # Period A shorter than 7 days
        {"a_start": "2026-11-10", "a_end": "2026-11-15", "b_start": "2026-11-16"},
        # Start after end
        {"a_start": "2026-11-15", "a_end": "2026-11-02", "b_start": "2026-11-16"},
    ],
)
def test_invalid_periods_return_422(client: TestClient, params: dict) -> None:
    query = {"b_end": "2026-11-29", **params}
    if query["b_start"] == "2026-11-02":
        query["b_end"] = "2026-11-15"
    response = client.get(f"{API}/analytics/period-comparison", params=query)
    assert response.status_code == 422, response.text
    assert client.get(f"{API}/analytics/period-comparison").status_code == 422


def test_overview_through_the_api(client: TestClient, catalog: Callable[[str], dict]) -> None:
    bench = catalog("Barbell Bench Press")
    squat = catalog("Barbell Back Squat")
    save_workout(client, [(bench, [working(100, 5)] * 3)], day="2026-10-20")
    save_workout(client, [(bench, [working(100, 5)] * 3)], day="2026-10-27")
    save_workout(client, [(bench, [working(100, 5)] * 3)], day="2026-11-10")
    save_workout(client, [(bench, [working(102.5, 5)] * 3)], day="2026-11-20")
    save_workout(client, [(squat, [working(140, 5)])], day="2026-11-25")
    data = get(client, "/analytics/overview", as_of="2026-11-29")
    assert data["current"] == {"start": "2026-11-02", "end": "2026-11-29", "days": 28}
    assert data["previous"] == {"start": "2026-10-05", "end": "2026-11-01", "days": 28}
    assert data["sessions"] == {
        "previous": 2,
        "current": 3,
        "difference": {"value": 1.0, "status": "ok"},
    }
    assert data["sets"]["difference"] == {"value": 1.0, "status": "ok"}
    assert [item["muscle"] for item in data["top_muscles"]] == [
        "pectorals",
        "anterior_deltoids",
        "triceps",
        # A tie keeps the vocabulary order.
        "glutes",
        "quadriceps",
    ]
    assert data["top_muscles"][0] == {
        "muscle": "pectorals",
        "name": "Pectorals",
        "direct_sets": 6,
        "weighted_sets": 6.0,
    }
    recent = [item["group"]["exercise_name"] for item in data["recent"]]
    assert recent == ["Barbell Back Squat", "Barbell Bench Press"]
    bench_recent = data["recent"][1]
    assert bench_recent["sessions"] == 4
    assert bench_recent["session"]["performed_on"] == "2026-11-20"
    assert bench_recent["session"]["best_load"]["value_kg"] == 102.5

    # No sessions in the previous 28 days: the difference is the current count (ast-training-v2).
    early = get(client, "/analytics/overview", as_of="2026-11-05")
    assert early["previous"] == {"start": "2026-09-11", "end": "2026-10-08", "days": 28}
    assert early["sessions"] == {
        "previous": 0,
        "current": 2,
        "difference": {"value": 2.0, "status": "ok"},
    }
