import json
from collections.abc import Callable
from copy import deepcopy
from uuid import uuid4

import pytest
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.main import create_app
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

API = "/api/v1"


def test_draft_progress_edit_copy_and_delete(
    client: TestClient, workout_payload: dict, equipment_payload: dict
) -> None:
    equipment = client.post(f"{API}/equipment", json=equipment_payload)
    assert equipment.status_code == 201, equipment.text
    workout_payload["exercises"][0]["equipment_id"] = equipment.json()["id"]

    draft = client.post(f"{API}/workouts", json=workout_payload)
    assert draft.status_code == 201, draft.text
    saved = draft.json()
    workout_url = f"{API}/workouts/{saved['id']}"
    saved_entry = saved["exercises"][0]
    first, failed, planned = saved_entry["sets"]
    assert saved["status"] == "draft"
    assert saved["readiness"]["sleep_hours"] == 7.5
    assert saved_entry["equipment_name"] == equipment_payload["name"]
    assert first["rir"] is None
    assert failed["muscular_failure"] is True
    assert failed["repetitions"] == 1
    assert failed["rir"] == 0
    assert planned["status"] == "planned"

    changes = deepcopy(workout_payload)
    changes["status"] = "completed"
    changes["revision"] = saved["revision"]
    changes["title"] = "Synthetic completed bench session"
    entry_changes = changes["exercises"][0]
    entry_changes["id"] = saved_entry["id"]
    for update, original in zip(entry_changes["sets"], saved_entry["sets"], strict=True):
        update["id"] = original["id"]
    entry_changes["sets"][0]["repetitions"] = 9

    complete = client.put(workout_url, json=changes)
    assert complete.status_code == 200, complete.text
    saved_completed = complete.json()
    assert saved_completed["status"] == "completed"
    assert saved_completed["revision"] > saved["revision"]
    assert saved_completed["exercises"][0]["id"] == saved_entry["id"]
    assert saved_completed["exercises"][0]["sets"][0]["id"] == first["id"]
    assert saved_completed["exercises"][0]["sets"][0]["repetitions"] == 9
    assert client.put(workout_url, json=changes).status_code == 409

    history = client.get(f"{API}/workouts").json()
    assert len(history) == 1
    assert history[0]["id"] == saved["id"]
    assert history[0]["title"] == changes["title"]
    assert history[0]["exercise_count"] == 1
    assert history[0]["set_count"] == 3

    copy = client.post(f"{workout_url}/copy", json={"performed_on": "2026-02-19"})
    assert copy.status_code == 201, copy.text
    duplicate = copy.json()
    assert duplicate["id"] != saved["id"]
    assert duplicate["status"] == "draft"
    assert duplicate["performed_on"] == "2026-02-19"
    assert duplicate["readiness"] is None
    copied_entry = duplicate["exercises"][0]
    assert copied_entry["id"] != saved_entry["id"]
    assert copied_entry["equipment_id"] == saved_entry["equipment_id"]
    for copied, original in zip(copied_entry["sets"], saved_entry["sets"], strict=True):
        assert copied["id"] != original["id"]
        assert copied["status"] == "planned"
        assert copied["muscular_failure"] is None
        assert copied["weight_kg"] == original["weight_kg"]
    assert [item["id"] for item in client.get(f"{API}/workouts").json()] == [
        duplicate["id"],
        saved["id"],
    ]

    activity = client.get(f"{API}/dashboard", params={"as_of": "2026-02-19"}).json()
    assert activity["completed_workouts"] == 1
    assert activity["draft_workouts"] == 1
    assert activity["logged_sets"] == 2
    assert len(activity["weekly_activity"]) == 8
    assert activity["weekly_activity"][-1] == {
        "week_start": "2026-02-16",
        "workouts": 1,
        "cardio": 0,
        "cardio_duration_s": 0,
        "cardio_distance_m": 0,
    }
    assert {item["id"] for item in activity["recent_workouts"]} == {duplicate["id"], saved["id"]}

    assert client.delete(workout_url).status_code == 204
    assert client.get(workout_url).status_code == 404
    assert len(client.get(f"{API}/workouts").json()) == 1
    assert client.get(f"{API}/dashboard").json()["completed_workouts"] == 0


def test_saved_history_survives_app_restart(settings: Settings, workout_payload: dict) -> None:
    with TestClient(
        create_app(settings), base_url="http://127.0.0.1", client=("127.0.0.1", 50000)
    ) as first_run:
        response = first_run.post(f"{API}/workouts", json=workout_payload)
        assert response.status_code == 201, response.text
        saved = response.json()

    with TestClient(
        create_app(settings), base_url="http://127.0.0.1", client=("127.0.0.1", 50000)
    ) as later_run:
        restored = later_run.get(f"{API}/workouts/{saved['id']}")
        assert restored.status_code == 200
        assert restored.json() == saved


@pytest.mark.parametrize(
    "change",
    [
        {"rir": -1},
        {"rir": 11},
        {"rir": 10.5},
        {"rir": 1.25},
        {"rir": 0.1},
        # Within Pydantic's multiple_of tolerance, but not exact half steps.
        {"rir": 2.0000000001},
        {"rir": 1e-10},
        {"rir": 7.4999999999},
        {"rir": "2"},
        {"rir": True},
        {"weight_kg": -0.5},
        {"weight_kg": None},
        {"repetitions": 0},
        {"set_type": "unrecognized"},
        {"unexpected_field": True},
    ],
)
def test_invalid_set_rejected_atomically(
    client: TestClient, workout_payload: dict, change: dict
) -> None:
    workout_payload["exercises"][0]["sets"][0].update(change)
    response = client.post(f"{API}/workouts", json=workout_payload)
    assert response.status_code == 422, response.text
    assert client.get(f"{API}/workouts").json() == []


@pytest.mark.parametrize("rir", [0, 0.5, 2, 2.5, 9.5, 10])
def test_half_step_rir_is_stored_exactly(
    client: TestClient, workout_payload: dict, rir: float
) -> None:
    workout_payload["exercises"][0]["sets"][0]["rir"] = rir
    response = client.post(f"{API}/workouts", json=workout_payload)
    assert response.status_code == 201, response.text
    saved = client.get(f"{API}/workouts/{response.json()['id']}").json()
    assert saved["exercises"][0]["sets"][0]["rir"] == rir
    # A missing RIR stays null and is never stored as zero.
    assert saved["exercises"][0]["sets"][2]["rir"] is None


def test_exercise_discomfort_is_optional_listed_and_reset_on_copy(
    client: TestClient, workout_payload: dict, bench: dict
) -> None:
    second = deepcopy(workout_payload["exercises"][0])
    workout_payload["exercises"][0]["discomfort"] = 0
    second["discomfort"] = 3
    third = deepcopy(second)
    third.pop("discomfort")
    workout_payload["exercises"] += [second, third]
    created = client.post(f"{API}/workouts", json=workout_payload)
    assert created.status_code == 201, created.text
    saved = created.json()
    assert [entry["discomfort"] for entry in saved["exercises"]] == [0, 3, None]
    # Workout-level readiness keeps its own discomfort field.
    assert saved["readiness"]["discomfort"] == 0

    [summary] = client.get(f"{API}/workouts").json()
    assert summary["discomfort"] == [
        {"exercise_name": bench["canonical_name"], "discomfort": 0},
        {"exercise_name": bench["canonical_name"], "discomfort": 3},
    ]

    copy = client.post(f"{API}/workouts/{saved['id']}/copy", json={"performed_on": "2026-02-20"})
    assert copy.status_code == 201, copy.text
    assert [entry["discomfort"] for entry in copy.json()["exercises"]] == [None, None, None]

    for invalid in (-1, 6, 2.5, "2"):
        workout_payload["exercises"][0]["discomfort"] = invalid
        assert client.post(f"{API}/workouts", json=workout_payload).status_code == 422
    assert len(client.get(f"{API}/workouts").json()) == 2


def test_database_rejects_invalid_rir_and_discomfort(
    client: TestClient, settings: Settings, workout_payload: dict
) -> None:
    saved = client.post(f"{API}/workouts", json=workout_payload).json()
    set_id = saved["exercises"][0]["sets"][0]["id"]
    entry_id = saved["exercises"][0]["id"]
    engine = make_engine(settings)
    try:
        with engine.begin() as connection:
            connection.execute(
                text("UPDATE workout_sets SET rir = 4.5 WHERE id = :id"), {"id": set_id}
            )
        for statement, value in (
            ("UPDATE workout_sets SET rir = :value WHERE id = :id", 4.25),
            ("UPDATE workout_sets SET rir = :value WHERE id = :id", 10.5),
            ("UPDATE workout_exercises SET discomfort = :value WHERE id = :id", 6),
        ):
            row_id = entry_id if "workout_exercises" in statement else set_id
            with pytest.raises(IntegrityError), engine.begin() as connection:
                connection.execute(text(statement), {"value": value, "id": row_id})
    finally:
        engine.dispose()
    assert (
        client.get(f"{API}/workouts/{saved['id']}").json()["exercises"][0]["sets"][0]["rir"] == 4.5
    )


def test_non_finite_load_returns_validation_error(
    client: TestClient, workout_payload: dict
) -> None:
    # 1e309 is valid JSON syntax and overflows the decoder's finite float range.
    body = json.dumps(workout_payload).replace('"weight_kg": 60,', '"weight_kg": 1e309,', 1)
    response = client.post(
        f"{API}/workouts", content=body, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422, response.text
    assert response.json()["detail"]
    assert client.get(f"{API}/workouts").json() == []


def test_empty_draft_and_finalization_boundary(client: TestClient) -> None:
    body = {
        "title": "Synthetic interrupted session",
        "performed_on": "2026-02-18",
        "status": "draft",
        "exercises": [],
    }
    draft = client.post(f"{API}/workouts", json=body)
    assert draft.status_code == 201, draft.text
    workout_url = f"{API}/workouts/{draft.json()['id']}"
    body.update(status="completed", revision=draft.json()["revision"])
    assert client.put(workout_url, json=body).status_code == 422
    assert client.get(workout_url).json()["status"] == "draft"


def test_distinct_loading_conventions_keep_raw_data(
    client: TestClient, workout_payload: dict, equipment_payload: dict
) -> None:
    machine_input = {
        **equipment_payload,
        "name": "Synthetic assisted machine",
        "equipment_type": "machine",
        "loading_convention": "assistance",
        "mechanical_ratio": 2.0,
    }
    response = client.post(f"{API}/equipment", json=machine_input)
    assert response.status_code == 201, response.text
    equipment_id = response.json()["id"]

    observations = [
        ("bodyweight", None, None),
        ("added", 12.5, None),
        ("assistance", 45.0, equipment_id),
        ("unknown", None, None),
    ]
    exercise_id = workout_payload["exercises"][0]["exercise_id"]
    workout_payload["exercises"] = [
        {
            "exercise_id": exercise_id,
            "equipment_id": equipment,
            "loading_convention": convention,
            "execution": "bilateral",
            "sets": [
                {
                    "set_type": "working",
                    "status": "completed",
                    "weight_kg": weight,
                    "repetitions": 5,
                }
            ],
        }
        for convention, weight, equipment in observations
    ]
    workout_payload["status"] = "completed"
    workout = client.post(f"{API}/workouts", json=workout_payload)
    assert workout.status_code == 201, workout.text
    measured = workout.json()["exercises"]
    assert [
        (entry["loading_convention"], entry["sets"][0]["weight_kg"], entry["equipment_id"])
        for entry in measured
    ] == observations

    change = {**machine_input, "mechanical_ratio": 1.0, "loading_convention": "per_side"}
    assert client.put(f"{API}/equipment/{equipment_id}", json=change).status_code == 200
    reloaded = client.get(f"{API}/workouts/{workout.json()['id']}").json()
    assert reloaded["exercises"][2]["loading_convention"] == "assistance"
    assert reloaded["exercises"][2]["sets"][0]["weight_kg"] == 45.0

    workout_payload["exercises"][0]["sets"][0]["weight_kg"] = 5
    assert client.post(f"{API}/workouts", json=workout_payload).status_code == 422


def test_foreign_references_and_nested_identity_validation(
    client: TestClient, workout_payload: dict
) -> None:
    original = client.post(f"{API}/workouts", json=workout_payload)
    assert original.status_code == 201, original.text
    saved = original.json()
    workout_url = f"{API}/workouts/{saved['id']}"

    changes = deepcopy(workout_payload)
    changes["revision"] = saved["revision"]
    changes["exercises"][0]["id"] = str(uuid4())
    assert client.put(workout_url, json=changes).status_code == 422
    assert client.get(workout_url).json() == saved

    changes["exercises"][0].pop("id")
    changes["exercises"][0]["equipment_id"] = str(uuid4())
    assert client.put(workout_url, json=changes).status_code in {404, 422}
    assert client.get(workout_url).json() == saved


def test_local_access_and_database_enforcement(
    client: TestClient, settings: Settings, run_seed: Callable[[], int]
) -> None:
    assert client.get(f"{API}/health").json() == {"status": "ok"}
    assert client.get("/openapi.json").status_code == 200
    assert client.get(f"{API}/health", headers={"Host": "invalid.example"}).status_code == 400
    response = client.post(
        f"{API}/exercise-requests",
        json={"name": "Synthetic request"},
        headers={"Origin": "https://invalid.example"},
    )
    assert response.status_code == 403
    assert run_seed() > 0
    engine = make_engine(settings)
    try:
        with engine.connect() as connection:
            assert connection.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
            assert connection.execute(text("PRAGMA integrity_check")).scalar_one() == "ok"
            assert connection.execute(text("PRAGMA foreign_key_check")).all() == []
            assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    finally:
        engine.dispose()
