"""Equipment suggested for an exercise at a gym, for the form and the import (synthetic data)."""

from collections.abc import Callable
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

API = "/api/v1"
BENCH = "Barbell Bench Press"
SQUAT = "Barbell Back Squat"
NORTH, SOUTH = "Synthetic North", "Synthetic South"


@pytest.fixture
def catalog_ids(client: TestClient, run_seed: Callable[[], int]) -> dict[str, str]:
    assert run_seed() > 0
    return {
        item["canonical_name"]: item["id"]
        for item in client.get(f"{API}/exercises", params={"limit": 200}).json()
    }


def created(client: TestClient, path: str, payload: dict) -> dict:
    response = client.post(f"{API}{path}", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def device(client: TestClient, name: str, gym: str | None, **fields: object) -> dict:
    payload = {"name": name, "gym_name": gym, "loading_convention": "total", **fields}
    return created(client, "/equipment", payload)


def workout(
    client: TestClient,
    day: str,
    exercise_id: str,
    equipment_id: str | None,
    status: str = "completed",
) -> dict:
    entry = {
        "exercise_id": exercise_id,
        "equipment_id": equipment_id,
        "loading_convention": "total",
        "execution": "bilateral",
        "sets": [{"set_type": "working", "status": "completed", "weight_kg": 50, "repetitions": 5}],
    }
    payload = {"title": "Synthetic", "performed_on": day, "status": status, "exercises": [entry]}
    return created(client, "/workouts", payload)


def suggestions(client: TestClient) -> dict[tuple[str, str], dict]:
    response = client.get(f"{API}/equipment/suggestions")
    assert response.status_code == 200, response.text
    return {(item["exercise_id"], item["gym_id"]): item for item in response.json()}


def notebook(client: TestClient, text: str, path: str = "preview", **fields: object) -> dict:
    payload = {"text": text, "year": 2026, "today": "2026-12-20", **fields}
    response = client.post(f"{API}/notebook/{path}", json=payload)
    assert response.status_code in (200, 201), response.text
    return response.json()


def test_one_device_is_suggested_and_several_are_a_question(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    bench, squat = catalog_ids[BENCH], catalog_ids[SQUAT]
    assert suggestions(client) == {}
    first, second = device(client, "Bench A", NORTH), device(client, "Bench B", NORTH)
    south, loose = device(client, "Bench C", SOUTH), device(client, "Travel bench", None)
    workout(client, "2026-11-01", bench, first["id"])
    workout(client, "2026-11-05", bench, first["id"])
    # None of these is a history of the exercise at the gym.
    workout(client, "2026-11-06", bench, loose["id"])
    workout(client, "2026-11-07", bench, None)
    workout(client, "2026-11-08", bench, second["id"], status="draft")
    workout(client, "2026-11-09", squat, second["id"])
    workout(client, "2026-11-10", bench, south["id"])

    found = suggestions(client)
    assert found[(bench, first["gym_id"])] == {
        "exercise_id": bench,
        "gym_id": first["gym_id"],
        "equipment_id": first["id"],
        "used": [{"equipment_id": first["id"], "last_used_on": "2026-11-05"}],
    }
    assert found[(squat, first["gym_id"])]["equipment_id"] == second["id"]
    assert found[(bench, south["gym_id"])]["equipment_id"] == south["id"]
    assert len(found) == 3

    # One use of another device is enough for a question. The last used comes first.
    workout(client, "2026-10-01", bench, second["id"])
    asked = suggestions(client)[(bench, first["gym_id"])]
    assert asked["equipment_id"] is None
    assert [item["equipment_id"] for item in asked["used"]] == [first["id"], second["id"]]
    workout(client, "2026-11-20", bench, second["id"])
    asked = suggestions(client)[(bench, first["gym_id"])]
    assert [item["equipment_id"] for item in asked["used"]] == [second["id"], first["id"]]


def test_the_import_asks_by_the_same_rule_and_waits_for_the_answer(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    bench = catalog_ids[BENCH]
    first, second = device(client, "Bench A", NORTH), device(client, "Bench B", NORTH)
    workout(client, "2026-11-01", bench, first["id"])
    workout(client, "2026-11-05", bench, second["id"])
    text = f"05.12 {NORTH}\nBench press 80x5\n06.12 {NORTH}\nBench press 82.5x5"
    result = notebook(client, text)
    [group] = result["equipment"]
    assert (group["ask"], group["equipment_id"]) == (True, None)
    assert group["used"] == [
        {"id": second["id"], "name": "Bench B", "last_used_on": "2026-11-05"},
        {"id": first["id"], "name": "Bench A", "last_used_on": "2026-11-01"},
    ]
    assert (result["summary"]["equipment_questions"], result["can_import"]) == (1, False)
    refused = client.post(
        f"{API}/notebook/import", json={"text": text, "year": 2026, "today": "2026-12-20"}
    )
    assert refused.status_code == 422
    assert "equipment" in refused.json()["detail"]
    assert len(client.get(f"{API}/workouts").json()) == 2

    # The loading alone is no answer, a workout that is left out asks nothing.
    loading = {"name": "Bench press", "gym": NORTH, "loading_convention": "per_side"}
    assert notebook(client, text, equipment=[loading])["summary"]["equipment_questions"] == 1
    left_out = [{"index": 0, "include": False}, {"index": 1, "include": False}]
    assert notebook(client, text, workouts=left_out)["summary"]["equipment_questions"] == 0

    # One answer counts for the whole text, and "no equipment" is an answer too.
    for equipment_id in (first["id"], None):
        answer = {"name": "Bench press", "gym": NORTH, "equipment_id": equipment_id}
        answered = notebook(client, text, equipment=[answer])
        assert answered["can_import"] is True
        assert [item["ask"] for item in answered["equipment"]] == [False]
        assert {
            entry["equipment_id"] for item in answered["workouts"] for entry in item["exercises"]
        } == {equipment_id}


def test_a_gym_for_the_whole_text_works_like_one_on_the_date_line(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    bench = catalog_ids[BENCH]
    north, south = device(client, "Bench A", NORTH), device(client, "Bench B", SOUTH)
    workout(client, "2026-11-01", bench, north["id"])
    workout(client, "2026-11-02", bench, south["id"])
    text = (
        "05.12\nBench press 80x5\n"
        f"06.12 {SOUTH.upper()}\nBench press 80x5\n"
        "07.12 Push day\nBench press 80x5\n"
    )

    def shown(**fields: object) -> list[tuple]:
        result = notebook(client, text, **fields)
        return [
            (item["title"], item["gym"], item["gym_id"], item["exercises"][0]["equipment_id"])
            for item in result["workouts"]
        ]

    written = (SOUTH.upper(), SOUTH, south["gym_id"], south["id"])
    # "Push day" is not a known gym. It stays the title and is reported, not replaced.
    unknown = ("Push day", "Push day", None, None)
    assert shown() == [("Notebook workout 05.12.2026", None, None, None), written, unknown]
    chosen = (NORTH, NORTH, north["gym_id"], north["id"])
    assert shown(gym_id=north["gym_id"]) == [chosen, written, unknown]

    # The choice for one workout goes before both, and null means no gym.
    choices = [
        {"index": 0, "gym_id": None},
        {"index": 1, "gym_id": north["gym_id"]},
        {"index": 2, "gym_id": south["gym_id"]},
    ]
    assert shown(gym_id=north["gym_id"], workouts=choices) == [
        ("Notebook workout 05.12.2026", None, None, None),
        (SOUTH.upper(), NORTH, north["gym_id"], north["id"]),
        ("Push day", SOUTH, south["gym_id"], south["id"]),
    ]
    lines = [item["written_gym"] for item in notebook(client, text)["workouts"]]
    assert lines == [None, SOUTH.upper(), "Push day"]

    stored = notebook(client, text, "import", gym_id=north["gym_id"], workouts=choices[2:])
    entries = [client.get(f"{API}/workouts/{item}").json() for item in stored["workout_ids"]]
    assert [(item["title"], item["exercises"][0]["equipment_id"]) for item in entries] == [
        (NORTH, north["id"]),
        (SOUTH.upper(), south["id"]),
        ("Push day", south["id"]),
    ]


def test_an_unknown_gym_is_refused(client: TestClient, catalog_ids: dict[str, str]) -> None:
    payload = {"text": "05.12\nBench press 80x5", "year": 2026, "today": "2026-12-20"}
    for fields in (
        {"gym_id": str(uuid4())},
        {"workouts": [{"index": 0, "gym_id": str(uuid4())}]},
    ):
        response = client.post(f"{API}/notebook/preview", json=payload | fields)
        assert (response.status_code, response.json()) == (404, {"detail": "Gym not found."})
