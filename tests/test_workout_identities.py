"""Identities chosen by the client (V0.6a): a repeated request never records anything twice."""

from collections.abc import Callable
from copy import deepcopy
from uuid import uuid4

import pytest
from ast_app.config import Settings
from fastapi.testclient import TestClient

API = "/api/v1"
CONFLICT = {"detail": "The change conflicts with existing data."}


@pytest.fixture
def device_workout(workout_payload: dict) -> dict:
    """A workout as a device sends it: every identity is chosen before the first request."""
    payload = deepcopy(workout_payload)
    payload["id"] = str(uuid4())
    for entry in payload["exercises"]:
        entry["id"] = str(uuid4())
        for item in entry["sets"]:
            item["id"] = str(uuid4())
    return payload


def identities(workout: dict) -> list:
    return [
        workout["id"],
        *((entry["id"], [item["id"] for item in entry["sets"]]) for entry in workout["exercises"]),
    ]


def update_of(payload: dict, revision: int) -> dict:
    return {**{key: value for key, value in payload.items() if key != "id"}, "revision": revision}


def new_set(weight: float = 82.5) -> dict:
    return {
        "id": str(uuid4()),
        "set_type": "working",
        "status": "completed",
        "weight_kg": weight,
        "repetitions": 7,
    }


def test_a_new_workout_keeps_the_identities_of_the_client(
    client: TestClient, device_workout: dict
) -> None:
    response = client.post(f"{API}/workouts", json=device_workout)
    assert response.status_code == 201, response.text
    assert identities(response.json()) == identities(device_workout)
    assert response.json()["revision"] == 1


def test_sending_a_new_workout_twice_stores_it_once(
    client: TestClient, device_workout: dict
) -> None:
    first = client.post(f"{API}/workouts", json=device_workout)
    device_workout["title"] = "Synthetic second request"
    second = client.post(f"{API}/workouts", json=device_workout)
    assert (second.status_code, second.json()) == (409, CONFLICT)
    assert len(client.get(f"{API}/workouts").json()) == 1
    assert client.get(f"{API}/workouts/{device_workout['id']}").json() == first.json()


def test_an_update_adds_sets_with_new_identities_once(
    client: TestClient, device_workout: dict
) -> None:
    url = f"{API}/workouts/{device_workout['id']}"
    created = client.post(f"{API}/workouts", json=device_workout).json()
    device_workout["exercises"][0]["sets"].append(new_set())
    entry = {**deepcopy(device_workout["exercises"][0]), "id": str(uuid4()), "sets": [new_set(60)]}
    device_workout["exercises"].append(entry)
    change = {**update_of(device_workout, created["revision"]), "new_ids": True}

    saved = client.put(url, json=change)
    assert saved.status_code == 200, saved.text
    assert identities(saved.json()) == identities(device_workout)
    # The answer was lost and the device repeats the request.
    assert client.put(url, json=change).status_code == 409
    assert client.get(url).json() == saved.json()


def test_a_workout_of_another_log_is_refused(
    client: TestClient,
    other_client: TestClient,
    client_factory: Callable[[Settings], TestClient],
    database_factory: Callable[[str], Settings],
    device_workout: dict,
) -> None:
    """The demo and the own database run at one address, so the browser keeps their workouts together."""
    own = client.get(f"{API}/log").json()["id"]
    demo = client_factory(database_factory("synthetic-demo.sqlite3"))
    assert client.get(f"{API}/log").json() == {"id": own}
    assert (
        len({own, demo.get(f"{API}/log").json()["id"], other_client.get(f"{API}/log").json()["id"]})
        == 3
    )

    url = f"{API}/workouts/{device_workout['id']}"
    headers = {"X-AST-Log": own}
    refused = demo.post(f"{API}/workouts", json=device_workout, headers=headers)
    assert (refused.status_code, refused.json()) == (
        412,
        {"detail": "This workout belongs to another training log."},
    )
    created = client.post(f"{API}/workouts", json=device_workout, headers=headers)
    assert created.status_code == 201
    change = update_of(device_workout, 1)
    # Not 404: that would make the workout look deleted.
    assert demo.get(url, headers=headers).status_code == 412
    assert demo.put(url, json=change, headers=headers).status_code == 412
    assert demo.delete(url, headers=headers).status_code == 412
    assert other_client.get(url, headers=headers).status_code == 412
    assert client.get(url, headers=headers).json() == created.json()
    assert client.get(url, headers={"X-AST-Log": "own"}).status_code == 422
    assert client.put(url, json=change, headers=headers).status_code == 200
    assert client.delete(url, headers=headers).status_code == 204


def test_unknown_identities_need_the_explicit_field(
    client: TestClient, device_workout: dict
) -> None:
    url = f"{API}/workouts/{device_workout['id']}"
    created = client.post(f"{API}/workouts", json=device_workout).json()
    device_workout["exercises"][0]["sets"].append(new_set())
    change = update_of(device_workout, created["revision"])
    assert client.put(url, json=change).status_code == 422
    assert client.put(url, json={**change, "new_ids": "true"}).status_code == 422
    assert client.get(url).json() == created


def test_an_identity_of_the_same_workout_cannot_move_or_repeat(
    client: TestClient, device_workout: dict
) -> None:
    url = f"{API}/workouts/{device_workout['id']}"
    created = client.post(f"{API}/workouts", json=device_workout).json()
    taken = device_workout["exercises"][0]["sets"][0]["id"]
    other = {**deepcopy(device_workout["exercises"][0]), "id": str(uuid4())}
    for identity in (taken, device_workout["exercises"][0]["id"]):
        other["sets"] = [{**new_set(), "id": identity}]
        change = update_of(device_workout, created["revision"])
        change |= {"new_ids": True, "exercises": [*device_workout["exercises"], other]}
        assert client.put(url, json=change).status_code == 422
    repeated = new_set()
    other["sets"] = [repeated, repeated]
    assert client.put(url, json=change).status_code == 422
    assert client.get(url).json() == created


def test_used_identities_give_the_same_answer_for_every_owner(
    client: TestClient, other_client: TestClient, device_workout: dict
) -> None:
    """The workout, exercise or set may belong to this owner or to another one (audit gap 6)."""
    foreign = other_client.post(f"{API}/workouts", json=device_workout).json()
    own_payload = deepcopy(device_workout)
    own_payload["id"] = str(uuid4())
    for entry in own_payload["exercises"]:
        entry["id"] = str(uuid4())
        for item in entry["sets"]:
            item["id"] = str(uuid4())
    own = client.post(f"{API}/workouts", json=own_payload).json()

    target = deepcopy(own_payload)
    target["id"] = str(uuid4())
    for entry in target["exercises"]:
        entry["id"] = str(uuid4())
        entry["sets"] = [new_set()]
    saved = client.post(f"{API}/workouts", json=target).json()

    for used in (own, foreign):
        assert (
            client.post(
                f"{API}/workouts", json={**target, "id": used["id"], "exercises": []}
            ).json()
            == CONFLICT
        )
        for identity, place in (
            (used["exercises"][0]["id"], "exercise"),
            (used["exercises"][0]["sets"][0]["id"], "set"),
        ):
            change = update_of(deepcopy(target), saved["revision"]) | {"new_ids": True}
            if place == "set":
                change["exercises"][0]["sets"].append({**new_set(), "id": identity})
            else:
                entry = {**change["exercises"][0], "id": identity, "sets": [new_set()]}
                change["exercises"].append(entry)
            response = client.put(f"{API}/workouts/{saved['id']}", json=change)
            assert (response.status_code, response.json()) == (409, CONFLICT)
            fresh = {**change, "id": str(uuid4())}
            del fresh["revision"], fresh["new_ids"]
            response = client.post(f"{API}/workouts", json=fresh)
            assert (response.status_code, response.json()) == (409, CONFLICT)
    assert client.get(f"{API}/workouts/{saved['id']}").json() == saved
    assert client.get(f"{API}/workouts/{own['id']}").json() == own
    assert other_client.get(f"{API}/workouts/{foreign['id']}").json() == foreign
    assert client.get(f"{API}/workouts/{foreign['id']}").status_code == 404


def test_child_identities_of_a_new_workout_need_its_own_identity(
    client: TestClient, device_workout: dict
) -> None:
    del device_workout["id"]
    assert client.post(f"{API}/workouts", json=device_workout).status_code == 422
    assert client.get(f"{API}/workouts").json() == []
