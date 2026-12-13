"""Read-only records and strength API over saved workouts (synthetic data)."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

API = "/api/v1"
AS_OF = "2026-12-13"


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
    exercise: dict,
    sets: list[dict],
    *,
    day: str = "2026-11-20",
    convention: str = "total",
    equipment_id: str | None = None,
    status: str = "completed",
) -> dict:
    response = client.post(
        f"{API}/workouts",
        json={
            "title": f"Synthetic {exercise['canonical_name']} session",
            "performed_on": day,
            "status": status,
            "exercises": [
                {
                    "exercise_id": exercise["id"],
                    "equipment_id": equipment_id,
                    "loading_convention": convention,
                    "execution": "bilateral",
                    "sets": sets,
                }
            ],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def get_records(client: TestClient, exercise: dict, **params: str) -> dict:
    response = client.get(
        f"{API}/exercises/{exercise['id']}/records", params={"as_of": AS_OF, **params}
    )
    assert response.status_code == 200, response.text
    return response.json()


def by_metric(group: dict) -> dict:
    return {
        (row["metric"], row["at_weight_kg"], row["at_repetitions"]): row for row in group["records"]
    }


REGRESSION_SETS = [
    {**working(60, 5, None), "set_type": "warm_up"},
    working(80, 9),
    working(95, 8),
    working(100, 1),
    {
        **working(105, 0),
        "set_type": "failed_attempt",
        "status": "failed",
        "muscular_failure": True,
    },
]


def test_required_regression_case_through_the_api(
    client: TestClient, catalog: Callable[[str], dict]
) -> None:
    bench = catalog("Barbell Bench Press")
    workout = save_workout(client, bench, REGRESSION_SETS)
    data = get_records(client, bench)
    assert data["exercise_name"] == "Barbell Bench Press"
    assert data["window"] == "all" and data["window_start"] is None
    assert data["model"] == {
        "version": "ast-strength-v1",
        "formulas": ["epley", "brzycki"],
        "ensemble": "mean",
        "normal_max_effective_reps": 10.0,
        "low_confidence_max_effective_reps": 15.0,
        "body_mass_max_age_days": 30,
    }
    [group] = data["groups"]
    assert group["group"]["equipment_id"] is None
    assert group["group"]["load_basis"] == "recorded"
    records = by_metric(group)
    weight = records[("weight", None, None)]
    assert (weight["value"], weight["kind"], weight["unit"]) == (100.0, "measured", "kg")
    assert weight["performed_on"] == "2026-11-20"
    assert weight["previous"] is None and weight["improvement"] is None
    [holder] = weight["holders"]
    assert holder["workout_id"] == workout["id"]
    assert holder["set_ids"] == [workout["exercises"][0]["sets"][3]["id"]]
    e1rm = records[("raw_e1rm", None, None)]
    assert (e1rm["value"], e1rm["kind"]) == (119.13, "estimated")
    estimate = e1rm["holders"][0]["estimate"]
    assert estimate == {
        "load_kg": 95.0,
        "effective_repetitions": 8.0,
        "epley_kg": 120.33,
        "brzycki_kg": 117.93,
        "ensemble_kg": 119.13,
        "model_divergence_kg": 2.4,
        "confidence": "normal",
    }
    assert records[("set_volume", None, None)]["value"] == 760.0
    assert records[("reps_at_weight", 80.0, None)]["unit"] == "reps"
    assert ("relative_strength", None, None) not in records
    assert {row["reason"]: row["sets"] for row in group["excluded"]} == {
        "warm_up": 1,
        "failed_attempt": 1,
        "no_body_mass": 3,
    }


def test_strength_lists_each_set_newest_first(
    client: TestClient, catalog: Callable[[str], dict]
) -> None:
    bench = catalog("Barbell Bench Press")
    save_workout(client, bench, [working(80, 9), working(95, 8, None)], day="2026-11-01")
    save_workout(client, bench, [working(90, 12, 1.5), working(50, 20, None)], day="2026-11-10")
    response = client.get(f"{API}/exercises/{bench['id']}/strength", params={"as_of": AS_OF})
    assert response.status_code == 200
    [group] = response.json()["groups"]
    rows = [(row["performed_on"], row["recorded_weight_kg"]) for row in group["sets"]]
    assert rows == [
        ("2026-11-10", 90.0),
        ("2026-11-10", 50.0),
        ("2026-11-01", 80.0),
        ("2026-11-01", 95.0),
    ]
    twelve, twenty, _eighty, ninety_five = group["sets"]
    assert twelve["raw"]["confidence"] == "low"
    assert twelve["rir_adjusted"]["effective_repetitions"] == 13.5
    assert twenty["raw"] is None and "above_estimation_range" in twenty["notes"]
    assert ninety_five["rir_adjusted"] is None and "missing_rir" in ninety_five["notes"]


def test_editing_and_deleting_workouts_changes_records(
    client: TestClient, catalog: Callable[[str], dict]
) -> None:
    bench = catalog("Barbell Bench Press")
    early = save_workout(client, bench, [working(90, 5)], day="2026-11-01")
    later = save_workout(client, bench, [working(100, 5)], day="2026-11-15")
    weight = by_metric(get_records(client, bench)["groups"][0])[("weight", None, None)]
    assert (weight["value"], weight["previous"]) == (
        100.0,
        {"value": 90.0, "performed_on": "2026-11-01"},
    )
    assert weight["improvement"] == 10.0

    edited = {**later, "revision": later["revision"]}
    edited["exercises"][0]["sets"][0]["weight_kg"] = 85
    payload = {
        key: edited[key]
        for key in (
            "title",
            "performed_on",
            "status",
            "notes",
            "readiness",
            "exercises",
            "revision",
        )
    }
    for entry in payload["exercises"]:
        for name in ("exercise_name", "equipment_name"):
            entry.pop(name)
    assert client.put(f"{API}/workouts/{later['id']}", json=payload).status_code == 200
    weight = by_metric(get_records(client, bench)["groups"][0])[("weight", None, None)]
    assert (weight["value"], weight["performed_on"], weight["previous"]) == (
        90.0,
        "2026-11-01",
        None,
    )

    assert client.delete(f"{API}/workouts/{early['id']}").status_code == 204
    weight = by_metric(get_records(client, bench)["groups"][0])[("weight", None, None)]
    assert (weight["value"], weight["performed_on"]) == (85.0, "2026-11-15")


def test_drafts_and_later_workouts_are_ignored(
    client: TestClient, catalog: Callable[[str], dict]
) -> None:
    bench = catalog("Barbell Bench Press")
    save_workout(client, bench, [working(80, 5)], day="2026-11-01")
    save_workout(client, bench, [working(200, 5)], day="2026-11-05", status="draft")
    save_workout(client, bench, [working(150, 5)], day="2026-12-20")
    weight = by_metric(get_records(client, bench)["groups"][0])[("weight", None, None)]
    assert weight["value"] == 80.0
    future = get_records(client, bench, as_of="2026-12-31")
    assert by_metric(future["groups"][0])[("weight", None, None)]["value"] == 150.0


def test_windows_use_the_reference_date(client: TestClient, catalog: Callable[[str], dict]) -> None:
    bench = catalog("Barbell Bench Press")
    save_workout(client, bench, [working(120, 3)], day="2026-08-01")
    save_workout(client, bench, [working(100, 3)], day="2026-11-14")
    save_workout(client, bench, [working(95, 3)], day="2026-12-13")
    assert (
        by_metric(get_records(client, bench)["groups"][0])[("weight", None, None)]["value"] == 120
    )
    window = get_records(client, bench, window="30")
    assert window["window_start"] == "2026-11-14"
    assert by_metric(window["groups"][0])[("weight", None, None)]["value"] == 100.0
    assert get_records(client, bench, window="30", as_of="2026-07-31")["groups"] == []
    for invalid in ({"window": "7"}, {"as_of": "2026-02-30"}):
        response = client.get(f"{API}/exercises/{bench['id']}/records", params=invalid)
        assert response.status_code == 422


def test_equipment_and_conventions_form_separate_groups(
    client: TestClient,
    catalog: Callable[[str], dict],
    equipment_payload: dict,
) -> None:
    bench = catalog("Barbell Bench Press")
    bar = client.post(f"{API}/equipment", json=equipment_payload).json()
    save_workout(client, bench, [working(100, 5)])
    save_workout(client, bench, [working(140, 5)], equipment_id=bar["id"])
    save_workout(client, bench, [working(40, 8)], convention="per_hand")
    data = get_records(client, bench)
    weights = {
        (row["group"]["equipment_name"], row["group"]["loading_convention"]): by_metric(row)[
            ("weight", None, None)
        ]["value"]
        for row in data["groups"]
    }
    assert weights == {
        (None, "total"): 100.0,
        (equipment_payload["name"], "total"): 140.0,
        (None, "per_hand"): 40.0,
    }


def test_bodyweight_records_follow_body_measurements(
    client: TestClient, catalog: Callable[[str], dict]
) -> None:
    pull_up = catalog("Pull-Up")
    save_workout(client, pull_up, [working(None, 10, 1)], convention="bodyweight")
    [group] = get_records(client, pull_up)["groups"]
    assert group["group"]["load_basis"] == "effective"
    records = by_metric(group)
    assert records[("reps_at_weight", None, None)]["value"] == 10.0
    assert ("raw_e1rm", None, None) not in records
    assert ("set_volume", None, None) not in records

    too_old = client.post(
        f"{API}/body-measurements", json={"measured_on": "2026-10-20", "body_mass_kg": 78}
    )
    assert too_old.status_code == 201
    assert ("set_volume", None, None) not in by_metric(get_records(client, pull_up)["groups"][0])

    measured = client.post(
        f"{API}/body-measurements", json={"measured_on": "2026-11-18", "body_mass_kg": 80}
    ).json()
    records = by_metric(get_records(client, pull_up)["groups"][0])
    assert records[("set_volume", None, None)]["value"] == 800.0
    assert records[("raw_e1rm", None, None)]["holders"][0]["body_mass_kg"] == 80.0
    assert ("weight", None, None) not in records
    assert client.delete(f"{API}/body-measurements/{measured['id']}").status_code == 204
    assert ("set_volume", None, None) not in by_metric(get_records(client, pull_up)["groups"][0])


def test_assisted_and_weighted_variants_use_effective_load(
    client: TestClient, catalog: Callable[[str], dict]
) -> None:
    assisted = catalog("Assisted Pull-Up")
    weighted = catalog("Weighted Pull-Up")
    client.post(f"{API}/body-measurements", json={"measured_on": "2026-11-20", "body_mass_kg": 80})
    save_workout(client, assisted, [working(30, 8), working(20, 6)], convention="assistance")
    save_workout(client, weighted, [working(20, 5)], convention="added")
    assisted_records = by_metric(get_records(client, assisted)["groups"][0])
    assert assisted_records[("weight", None, None)]["value"] == 60.0
    assert assisted_records[("reps_at_weight", 30.0, None)]["value"] == 8.0
    weighted_records = by_metric(get_records(client, weighted)["groups"][0])
    assert weighted_records[("weight", None, None)]["value"] == 100.0
    assert weighted_records[("relative_strength", None, None)]["value"] == 1.25
    assert weighted_records[("relative_strength", None, None)]["unit"] == "ratio"


def test_relative_strength_needs_a_measurement_and_unknown_exercises_404(
    client: TestClient, catalog: Callable[[str], dict]
) -> None:
    bench = catalog("Barbell Bench Press")
    save_workout(client, bench, [working(100, 3)])
    client.post(f"{API}/body-measurements", json={"measured_on": "2026-11-20", "waist_cm": 85})
    assert ("relative_strength", None, None) not in by_metric(
        get_records(client, bench)["groups"][0]
    )
    client.post(f"{API}/body-measurements", json={"measured_on": "2026-11-19", "body_mass_kg": 80})
    records = by_metric(get_records(client, bench)["groups"][0])
    assert records[("relative_strength", None, None)]["value"] == 1.25
    missing = client.get(f"{API}/exercises/00000000-0000-4000-8000-000000000999/records")
    assert missing.status_code == 404
