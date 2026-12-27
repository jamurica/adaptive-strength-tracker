from collections.abc import Callable
from uuid import NAMESPACE_URL, uuid5

from ast_app.seed import CATALOG_SOURCE
from ast_app.starter_catalog import load_catalog
from fastapi.testclient import TestClient

API = "/api/v1"
METADATA = (
    "category",
    "movement_pattern",
    "equipment_type",
    "mechanics",
    "execution",
    "loading_convention",
)


def test_seed_adds_the_whole_starter_catalog_with_ids_from_slugs(
    client: TestClient, run_seed: Callable[[], int]
) -> None:
    catalog = load_catalog()
    assert len(catalog) == 121
    assert run_seed() == 121
    assert run_seed() == 0
    seeded = {item["id"]: item for item in client.get(f"{API}/exercises").json()}
    assert len(seeded) == 121
    for record in catalog:
        # Imports refer to these identifiers, so a slug must never change.
        exercise = seeded[str(uuid5(NAMESPACE_URL, f"urn:ast:exercise:{record.slug}"))]
        assert exercise["canonical_name"] == record.canonical_name
        assert exercise["source"] == CATALOG_SOURCE
        for field in METADATA:
            assert exercise[field] == getattr(record, field), (record.slug, field)
        assert {*record.other_names} == {alias["name"] for alias in exercise["aliases"]}
        assert exercise["description"] == record.description
        roles = {(item["muscle"], item["role"]) for item in exercise["muscles"]}
        assert roles == {(slug, "primary") for slug in record.primary_muscles} | {
            (slug, "secondary") for slug in record.secondary_muscles
        }


def test_seed_idempotency_fuzzy_search_and_alias_lifecycle(
    client: TestClient, bench: dict, run_seed: Callable[[], int]
) -> None:
    typo = client.get(f"{API}/exercises", params={"q": "barbel benc press", "limit": 1})
    assert typo.status_code == 200
    assert [exercise["id"] for exercise in typo.json()] == [bench["id"]]

    alias = client.post(f"{API}/exercises/{bench['id']}/aliases", json={"name": "Bánk Press V1"})
    assert alias.status_code in {200, 201}, alias.text
    alias_id = next(
        item["id"] for item in alias.json()["aliases"] if item["name"] == "Bánk Press V1"
    )
    matches = client.get(f"{API}/exercises", params={"q": "bank press-v1"}).json()
    assert matches[0]["id"] == bench["id"]
    assert run_seed() == 0
    duplicate = client.post(f"{API}/exercise-requests", json={"name": "bank press-v1"})
    assert duplicate.status_code == 409, duplicate.text
    assert client.get(f"{API}/exercise-requests").json() == []

    deleted = client.delete(f"{API}/exercises/{bench['id']}/aliases/{alias_id}")
    assert deleted.status_code == 200, deleted.text
    assert all(item["id"] != alias_id for item in deleted.json()["aliases"])
    submitted = client.post(f"{API}/exercise-requests", json={"name": "Bank Press V1"})
    assert submitted.status_code == 201, submitted.text
    assert submitted.json()["status"] == "pending"


def test_explicit_merge_keeps_original_spelling_and_set_ids(
    client: TestClient, bench: dict, workout_payload: dict
) -> None:
    original_name = "Synthetic Bench Press Variant"
    submitted = client.post(f"{API}/exercise-requests", json={"name": original_name})
    assert submitted.status_code == 201, submitted.text
    provisional = submitted.json()
    assert provisional["status"] == "pending"
    assert provisional["id"] != bench["id"]
    pending = client.get(f"{API}/exercise-requests").json()
    assert [item["exercise_id"] for item in pending] == [provisional["id"]]

    entry = workout_payload["exercises"][0]
    entry["exercise_id"] = provisional["id"]
    entry["original_name"] = original_name
    workout = client.post(f"{API}/workouts", json=workout_payload)
    assert workout.status_code == 201, workout.text
    saved = workout.json()

    merge = client.post(
        f"{API}/exercises/{provisional['id']}/merge", json={"target_id": bench["id"]}
    )
    assert merge.status_code == 200, merge.text
    assert merge.json()["id"] == bench["id"]
    assert client.get(f"{API}/exercise-requests").json() == []
    resolved = client.get(f"{API}/exercise-requests", params={"status": "merged"}).json()
    assert resolved[0]["id"] == pending[0]["id"]
    assert resolved[0]["resolved_exercise_id"] == bench["id"]
    assert resolved[0]["resolved_at"] is not None

    matches = client.get(f"{API}/exercises", params={"q": original_name}).json()
    assert matches[0]["id"] == bench["id"]
    assert all(match["id"] != provisional["id"] for match in matches)
    current = client.get(f"{API}/workouts/{saved['id']}").json()
    assert current["exercises"][0]["exercise_id"] == bench["id"]
    assert current["exercises"][0]["exercise_name"] == bench["canonical_name"]
    assert current["exercises"][0]["id"] == saved["exercises"][0]["id"]
    assert current["exercises"][0]["original_name"] == original_name
    assert current["exercises"][0]["sets"] == saved["exercises"][0]["sets"]


def test_approve_provisional_exercise_preserves_identity(client: TestClient) -> None:
    submitted = client.post(f"{API}/exercise-requests", json={"name": "Synthetic step"})
    assert submitted.status_code == 201, submitted.text
    provisional = submitted.json()
    [request] = client.get(f"{API}/exercise-requests").json()
    payload = {
        "canonical_name": "Synthetic Step-up",
        "category": "strength",
        "movement_pattern": "step-up",
        "muscles": [
            {"muscle": "quadriceps", "role": "primary"},
            {"muscle": "glutes", "role": "secondary"},
        ],
        "equipment_type": "bodyweight",
        "mechanics": "compound",
        "execution": "unilateral",
        "loading_convention": "bodyweight",
    }

    response = client.post(f"{API}/exercise-requests/{request['id']}/approve", json=payload)
    assert response.status_code == 200, response.text
    approved = response.json()
    assert approved["id"] == provisional["id"]
    assert approved["status"] == "active"
    assert approved["canonical_name"] == payload["canonical_name"]
    assert [(row["muscle"], row["role"], row["weight"]) for row in approved["muscles"]] == [
        ("quadriceps", "primary", 1.0),
        ("glutes", "secondary", 0.5),
    ]
    assert approved["unmapped_muscle_labels"] == []
    assert client.get(f"{API}/exercise-requests").json() == []
    resolved = client.get(f"{API}/exercise-requests", params={"status": "approved"}).json()
    assert resolved[0]["resolved_exercise_id"] == approved["id"]


def test_equipment_list_and_validation(client: TestClient, equipment_payload: dict) -> None:
    invalid = {**equipment_payload, "mechanical_ratio": 0}
    assert client.post(f"{API}/equipment", json=invalid).status_code == 422
    assert client.get(f"{API}/equipment").json() == []

    created = client.post(f"{API}/equipment", json=equipment_payload)
    assert created.status_code == 201, created.text
    item = created.json()
    assert item["gym_id"]
    assert item["gym_name"] == equipment_payload["gym_name"]
    assert item["available_loads_kg"] == equipment_payload["available_loads_kg"]

    revised = client.put(
        f"{API}/equipment/{item['id']}",
        json={**equipment_payload, "manufacturer": "Synthetic manufacturer", "mechanical_ratio": 2},
    )
    assert revised.status_code == 200, revised.text
    assert revised.json()["gym_id"] == item["gym_id"]
    assert revised.json()["mechanical_ratio"] == 2
    assert client.get(f"{API}/equipment").json() == [revised.json()]
