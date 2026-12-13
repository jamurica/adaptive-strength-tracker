"""Body measurement CRUD and validation (synthetic data)."""

import pytest
from fastapi.testclient import TestClient

API = "/api/v1"
URL = f"{API}/body-measurements"
MISSING = f"{URL}/00000000-0000-4000-8000-000000000999"


def measurement(**changes: object) -> dict:
    return {"measured_on": "2026-11-20", "body_mass_kg": 82.4, **changes}


def test_measurements_are_created_listed_updated_and_deleted(client: TestClient) -> None:
    assert client.get(URL).json() == []
    first = client.post(URL, json=measurement(waist_cm=84.5, notes="Synthetic morning weigh-in"))
    assert first.status_code == 201
    created = first.json()
    assert created["body_mass_kg"] == 82.4
    assert created["waist_cm"] == 84.5
    assert created["neck_cm"] is None
    assert created["created_at"] and created["updated_at"]

    later = client.post(URL, json=measurement(measured_on="2026-12-01", body_mass_kg=81))
    assert later.status_code == 201
    assert [row["measured_on"] for row in client.get(URL).json()] == ["2026-12-01", "2026-11-20"]

    item_url = f"{URL}/{created['id']}"
    assert client.get(item_url).json() == created
    updated = client.put(item_url, json=measurement(body_mass_kg=82.0, chest_cm=104))
    assert updated.status_code == 200
    body = updated.json()
    assert body["id"] == created["id"]
    assert body["body_mass_kg"] == 82.0
    assert body["chest_cm"] == 104
    assert body["waist_cm"] is None and body["notes"] is None
    assert body["created_at"] == created["created_at"]

    assert client.delete(item_url).status_code == 204
    assert client.get(item_url).status_code == 404
    assert [row["measured_on"] for row in client.get(URL).json()] == ["2026-12-01"]


def test_one_measurement_per_date(client: TestClient) -> None:
    first = client.post(URL, json=measurement()).json()
    duplicate = client.post(URL, json=measurement(body_mass_kg=90))
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "A body measurement for this date already exists."

    other = client.post(URL, json=measurement(measured_on="2026-11-21")).json()
    moved = client.put(f"{URL}/{other['id']}", json=measurement())
    assert moved.status_code == 409
    # Saving a measurement on its own date is not a conflict.
    assert client.put(f"{URL}/{first['id']}", json=measurement(body_mass_kg=83)).status_code == 200
    assert len(client.get(URL).json()) == 2


def test_circumference_only_measurement_is_allowed(client: TestClient) -> None:
    response = client.post(
        URL, json={"measured_on": "2026-11-20", "arm_cm": 38.5, "thigh_cm": 60, "calf_cm": 39}
    )
    assert response.status_code == 201
    assert response.json()["body_mass_kg"] is None


@pytest.mark.parametrize(
    "payload",
    [
        {"measured_on": "2026-11-20"},
        {"measured_on": "2026-11-20", "notes": "Synthetic note without values"},
        measurement(body_mass_kg=0),
        measurement(body_mass_kg=-1),
        measurement(body_mass_kg=500.5),
        measurement(body_mass_kg="82.4"),
        measurement(body_mass_kg=True),
        measurement(waist_cm=0),
        measurement(waist_cm=-84),
        measurement(waist_cm=301),
        measurement(measured_on="2026-02-30"),
        measurement(measured_on="20.11.2026"),
        measurement(measured_on=None),
        measurement(body_fat_percent=15),
        {"body_mass_kg": 82.4},
    ],
)
def test_invalid_measurements_are_rejected(client: TestClient, payload: dict) -> None:
    assert client.post(URL, json=payload).status_code == 422
    assert client.get(URL).json() == []


def test_non_finite_values_are_rejected(client: TestClient) -> None:
    for raw in ("NaN", "Infinity"):
        response = client.post(
            URL,
            content=f'{{"measured_on": "2026-11-20", "body_mass_kg": {raw}}}',
            headers={"content-type": "application/json"},
        )
        assert response.status_code == 422
    assert client.get(URL).json() == []


def test_upper_bounds_are_inclusive(client: TestClient) -> None:
    response = client.post(URL, json=measurement(body_mass_kg=500, hips_cm=300))
    assert response.status_code == 201


def test_missing_measurements_return_404(client: TestClient) -> None:
    assert client.get(MISSING).status_code == 404
    assert client.put(MISSING, json=measurement()).status_code == 404
    assert client.delete(MISSING).status_code == 404
    assert client.get(f"{URL}/not-a-uuid").status_code == 422
