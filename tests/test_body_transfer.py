"""AST body-measurement CSV v1 export and import (synthetic data)."""

import csv
import io

import pytest
from fastapi.testclient import TestClient

API = "/api/v1"
URL = f"{API}/transfer/body-measurements.csv"
HEADER = (
    "version,measurement_id,measured_on,body_mass_kg,neck_cm,chest_cm,waist_cm,hips_cm,arm_cm,"
    "thigh_cm,calf_cm,notes"
)
MEASUREMENTS = [
    {"measured_on": "2026-11-20", "body_mass_kg": 82.4, "waist_cm": 84.5, "notes": "=synthetic"},
    {"measured_on": "2026-11-01", "body_mass_kg": 80},
    {"measured_on": "2026-11-10", "arm_cm": 38.25, "notes": "Circumference only"},
]


def upload(client: TestClient, content: str | bytes, content_type: str = "text/csv"):
    body = content.encode() if isinstance(content, str) else content
    return client.post(URL, content=body, headers={"Content-Type": content_type})


def stored(client: TestClient) -> list[dict]:
    rows = client.get(f"{API}/body-measurements").json()
    return [
        {key: value for key, value in row.items() if key not in {"created_at", "updated_at"}}
        for row in rows
    ]


def record_measurements(client: TestClient) -> None:
    for payload in MEASUREMENTS:
        response = client.post(f"{API}/body-measurements", json=payload)
        assert response.status_code == 201, response.text


def row(measurement_id: str, day: str, mass: str = "80", notes: str = "") -> str:
    return f"1,{measurement_id},{day},{mass},,,,,,,,{notes}"


def test_export_import_round_trip_and_repeat(client: TestClient) -> None:
    record_measurements(client)
    original = stored(client)
    response = client.get(URL)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert 'filename="ast-body-measurements.csv"' in response.headers["content-disposition"]
    text = response.text
    assert text.splitlines()[0] == HEADER
    rows = list(csv.DictReader(io.StringIO(text)))
    # Oldest first, numbers as recorded, formula-like notes protected for spreadsheets.
    assert [item["measured_on"] for item in rows] == ["2026-11-01", "2026-11-10", "2026-11-20"]
    assert [item["body_mass_kg"] for item in rows] == ["80.0", "", "82.4"]
    assert rows[2]["notes"] == "'=synthetic"

    for measurement in original:
        assert client.delete(f"{API}/body-measurements/{measurement['id']}").status_code == 204
    assert stored(client) == []
    result = upload(client, text)
    assert result.status_code == 200, result.text
    assert result.json() == {"created": 3, "skipped": 0}
    assert stored(client) == original

    repeat = upload(client, text)
    assert repeat.json() == {"created": 0, "skipped": 3}
    assert stored(client) == original


def test_empty_export_imports_nothing(client: TestClient) -> None:
    text = client.get(URL).text
    assert text.strip() == HEADER
    assert upload(client, text).json() == {"created": 0, "skipped": 0}


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ([row("00000000-0000-4000-8000-000000000b01", "2026-11-01", "８０")], "body_mass_kg"),
        ([row("00000000-0000-4000-8000-000000000b01", "2026-11-01", "0")], "body_mass_kg"),
        ([row("00000000-0000-4000-8000-000000000b01", "2026-11-01", "")], "Record body mass"),
        ([row("00000000-0000-4000-8000-000000000b01", "2026-02-30")], "measured_on"),
        ([row("not-a-uuid", "2026-11-01")], "measurement_id must be a UUID"),
        (
            [
                row("00000000-0000-4000-8000-000000000b01", "2026-11-01"),
                row("00000000-0000-4000-8000-000000000b02", "2026-11-01"),
            ],
            "measured_on appears more than once",
        ),
        (
            [
                row("00000000-0000-4000-8000-000000000b01", "2026-11-01"),
                row("00000000-0000-4000-8000-000000000b01", "2026-11-02"),
            ],
            "measurement_id appears more than once",
        ),
        (
            [row("00000000-0000-4000-8000-000000000b01", "2026-11-01").replace("1,", "2,", 1)],
            "version 1",
        ),
    ],
)
def test_invalid_rows_are_rejected_and_nothing_is_written(
    client: TestClient, rows: list[str], message: str
) -> None:
    valid_first = row("00000000-0000-4000-8000-000000000b09", "2026-10-01")
    response = upload(client, "\n".join([HEADER, valid_first, *rows]) + "\n")
    assert response.status_code == 422, response.text
    assert response.json()["detail"].startswith("CSV line ")
    assert message in response.json()["detail"]
    assert stored(client) == []


def test_a_different_measurement_on_an_existing_date_aborts_the_import(client: TestClient) -> None:
    record_measurements(client)
    before = stored(client)
    content = "\n".join(
        [
            HEADER,
            row("00000000-0000-4000-8000-000000000b01", "2026-10-01"),
            row("00000000-0000-4000-8000-000000000b02", "2026-11-01", "79"),
        ]
    )
    response = upload(client, content + "\n")
    assert response.status_code == 409
    assert response.json()["detail"].startswith("CSV line 3.")
    assert "2026-11-01" in response.json()["detail"]
    assert stored(client) == before


def test_headers_and_media_type_are_checked(client: TestClient) -> None:
    workouts_header = client.get(f"{API}/transfer/workouts.csv").text
    assert upload(client, workouts_header).status_code == 422
    assert "body-measurement CSV v1" in upload(client, "version,measured_on\n").json()["detail"]
    assert upload(client, HEADER + "\n", content_type="application/json").status_code == 415
    assert upload(client, b"\xff\xfe").status_code == 422
