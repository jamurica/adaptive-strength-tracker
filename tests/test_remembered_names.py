"""Remembered notebook names: the list, another exercise and forgetting (synthetic data)."""

from collections.abc import Callable
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

API = "/api/v1"
NAMES = f"{API}/notebook/names"
BENCH = "Barbell Bench Press"
SQUAT = "Barbell Back Squat"
INCLINE = "Incline Dumbbell Press"
UNKNOWN = "Qqzx Wvvy"


@pytest.fixture
def ids(client: TestClient, run_seed: Callable[[], int]) -> dict[str, str]:
    run_seed()
    found = client.get(f"{API}/exercises", params={"limit": 200}).json()
    return {item["canonical_name"]: item["id"] for item in found}


def page(client: TestClient, action: str, name: str, *choices: dict) -> dict:
    payload = {
        "text": f"10.12\n{name} 50x5",
        "year": 2026,
        "today": "2026-12-20",
        "names": list(choices),
    }
    response = client.post(f"{API}/notebook/{action}", json=payload)
    assert response.status_code in (200, 201), response.text
    return response.json()


def remember(client: TestClient, name: str, exercise_id: str) -> None:
    choice = {"name": name, "exercise_id": exercise_id, "remember": True}
    assert page(client, "import", name, choice)["remembered_names"] == 1


def listed(client: TestClient) -> list[dict]:
    response = client.get(NAMES)
    assert response.status_code == 200, response.text
    return response.json()


def recognized(client: TestClient, name: str) -> tuple[str, str | None]:
    [found] = page(client, "preview", name)["names"]
    return found["match"], found["exercise_name"]


def test_the_list_is_empty_at_first_and_then_sorted(
    client: TestClient, ids: dict[str, str]
) -> None:
    assert listed(client) == []
    remember(client, "Zz press", ids[BENCH])
    remember(client, UNKNOWN, ids[SQUAT])
    first, second = listed(client)
    assert (first["name"], first["exercise"]) == (UNKNOWN, {"id": ids[SQUAT], "name": SQUAT})
    assert (second["name"], second["exercise"]["name"]) == ("Zz press", BENCH)
    assert first["catalog_exercise"] is None and first["updated_at"]


def test_another_exercise_applies_to_later_imports_only(
    client: TestClient, ids: dict[str, str]
) -> None:
    remember(client, UNKNOWN, ids[BENCH])
    before = client.get(f"{API}/workouts").json()
    [name] = listed(client)
    response = client.put(f"{NAMES}/{name['id']}", json={"exercise_id": ids[SQUAT]})
    assert response.status_code == 200, response.text
    assert response.json()["exercise"] == {"id": ids[SQUAT], "name": SQUAT}
    assert response.json()["id"] == name["id"]
    assert recognized(client, UNKNOWN) == ("personal_alias", SQUAT)
    assert client.get(f"{API}/workouts").json() == before


def test_a_removed_name_is_asked_again_and_workouts_stay(
    client: TestClient, ids: dict[str, str]
) -> None:
    remember(client, UNKNOWN, ids[BENCH])
    before = client.get(f"{API}/workouts").json()
    [name] = listed(client)
    assert client.delete(f"{NAMES}/{name['id']}").status_code == 204
    assert listed(client) == []
    assert recognized(client, UNKNOWN)[0] == "unrecognized"
    assert client.get(f"{API}/workouts").json() == before
    assert client.delete(f"{NAMES}/{name['id']}").status_code == 404
    # The same name can be remembered again.
    remember(client, UNKNOWN, ids[SQUAT])
    assert [item["exercise"]["name"] for item in listed(client)] == [SQUAT]


def test_a_name_of_the_catalog_says_what_it_would_be_without_the_own_choice(
    client: TestClient, ids: dict[str, str]
) -> None:
    remember(client, BENCH, ids[INCLINE])
    [name] = listed(client)
    assert name["exercise"]["name"] == INCLINE
    assert name["catalog_exercise"] == {"id": ids[BENCH], "name": BENCH}
    assert recognized(client, BENCH) == ("personal_alias", INCLINE)
    client.delete(f"{NAMES}/{name['id']}")
    assert recognized(client, BENCH) == ("catalog", BENCH)


def test_a_merged_exercise_stands_for_the_one_it_became(
    client: TestClient, ids: dict[str, str]
) -> None:
    request = client.post(f"{API}/exercise-requests", json={"name": "Synthetic press"}).json()
    remember(client, UNKNOWN, request["id"])
    merged = client.post(f"{API}/exercises/{request['id']}/merge", json={"target_id": ids[BENCH]})
    assert merged.status_code == 200, merged.text
    [name] = listed(client)
    assert name["exercise"]["name"] == BENCH
    client.put(f"{NAMES}/{name['id']}", json={"exercise_id": ids[SQUAT]})
    response = client.put(f"{NAMES}/{name['id']}", json={"exercise_id": request["id"]})
    assert response.json()["exercise"]["name"] == BENCH


def test_unknown_identities_and_fields_are_refused(client: TestClient, ids: dict[str, str]) -> None:
    remember(client, UNKNOWN, ids[BENCH])
    [name] = listed(client)
    one = f"{NAMES}/{name['id']}"
    missing = client.put(one, json={"exercise_id": str(uuid4())})
    assert (missing.status_code, missing.json()) == (404, {"detail": "Exercise not found."})
    assert client.put(f"{NAMES}/{uuid4()}", json={"exercise_id": ids[BENCH]}).status_code == 404
    assert client.put(one, json={}).status_code == 422
    assert client.put(one, json={"exercise_id": ids[SQUAT], "name": "Other"}).status_code == 422
    assert listed(client) == [name]
