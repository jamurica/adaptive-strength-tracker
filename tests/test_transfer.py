import csv
import io
from collections.abc import Callable
from uuid import uuid4

import pytest
from ast_app.config import Settings
from fastapi.testclient import TestClient

API = "/api/v1"
TRANSFER = f"{API}/transfer/workouts.csv"
CSV_HEADERS = {"Content-Type": "text/csv"}


def test_transfer_round_trip_preserves_history_and_protects_spreadsheet_cells(
    client: TestClient,
    database_factory: Callable[[str], Settings],
    client_factory: Callable[[Settings], TestClient],
    workout_payload: dict,
    equipment_payload: dict,
) -> None:
    equipment = client.post(f"{API}/equipment", json=equipment_payload)
    assert equipment.status_code == 201, equipment.text
    provisional = client.post(f"{API}/exercise-requests", json={"name": "Synthetic wiosłowanie"})
    assert provisional.status_code == 201, provisional.text

    workout_payload["title"] = "=1+2"
    workout_payload["notes"] = "Synthetic quoted note, with Unicode: żółć\nand line breaks."
    workout_payload["status"] = "completed"
    workout_payload["exercises"][0].update(
        exercise_id=provisional.json()["id"],
        equipment_id=equipment.json()["id"],
        original_name="Synthetic wiosłowanie",
        notes="'Synthetic note with an apostrophe",
    )
    workout_payload["exercises"][0]["sets"][0]["notes"] = "@synthetic"
    create = client.post(f"{API}/workouts", json=workout_payload)
    assert create.status_code == 201, create.text
    saved = create.json()

    # Drafts and exercise entries with zero sets are still part of the archive.
    empty_draft = client.post(
        f"{API}/workouts",
        json={
            "title": "Synthetic draft with no sets",
            "performed_on": "2026-02-20",
            "status": "draft",
            "exercises": [
                {
                    "exercise_id": provisional.json()["id"],
                    "loading_convention": "unknown",
                    "execution": "unknown",
                    "sets": [],
                }
            ],
        },
    )
    assert empty_draft.status_code == 201, empty_draft.text

    exported = client.get(TRANSFER)
    assert exported.status_code == 200, exported.text
    assert exported.headers["content-type"].startswith("text/csv")
    assert "attachment" in exported.headers["content-disposition"]
    rows = list(csv.DictReader(io.StringIO(exported.content.decode("utf-8-sig"), newline="")))
    title_cells = [row["workout_title"] for row in rows if row["record"] == "workout"]
    assert "'=1+2" in title_cells

    target = client_factory(database_factory("synthetic-restored.sqlite3"))
    imported = target.post(TRANSFER, content=exported.content, headers=CSV_HEADERS)
    assert imported.status_code == 200, imported.text
    assert imported.json() == {"created": 2, "skipped": 0}

    restored = target.get(f"{API}/workouts/{saved['id']}")
    assert restored.status_code == 200
    result = restored.json()
    assert result["title"] == "=1+2"
    assert result["notes"] == saved["notes"]
    assert result["performed_on"] == saved["performed_on"]
    assert result["status"] == saved["status"]
    assert result["readiness"] == saved["readiness"]
    source_entry, restored_entry = saved["exercises"][0], result["exercises"][0]
    assert restored_entry["id"] == source_entry["id"]
    assert restored_entry["original_name"] == source_entry["original_name"]
    assert restored_entry["loading_convention"] == source_entry["loading_convention"]
    assert restored_entry["notes"] == source_entry["notes"]
    assert restored_entry["sets"] == source_entry["sets"]
    [restored_equipment] = target.get(f"{API}/equipment").json()
    assert restored_entry["equipment_id"] == restored_equipment["id"]
    assert restored_equipment["available_loads_kg"] == equipment_payload["available_loads_kg"]
    assert restored_equipment["gym_name"] == equipment_payload["gym_name"]

    restored_draft = target.get(f"{API}/workouts/{empty_draft.json()['id']}").json()
    assert restored_draft["status"] == "draft"
    assert restored_draft["exercises"][0]["sets"] == []

    repeated = target.post(TRANSFER, content=exported.content, headers=CSV_HEADERS)
    assert repeated.status_code == 200, repeated.text
    assert repeated.json() == {"created": 0, "skipped": 2}
    assert len(target.get(f"{API}/workouts").json()) == 2


@pytest.mark.parametrize(
    ("record", "field", "invalid_value"),
    [("set", "repetitions", "-1"), ("exercise", "exercise_name", "!!!")],
)
def test_invalid_import_rolls_back_every_workout(
    client: TestClient,
    database_factory: Callable[[str], Settings],
    client_factory: Callable[[Settings], TestClient],
    workout_payload: dict,
    record: str,
    field: str,
    invalid_value: str,
) -> None:
    for day in ("2026-02-16", "2026-02-19"):
        workout = client.post(f"{API}/workouts", json={**workout_payload, "performed_on": day})
        assert workout.status_code == 201, workout.text
    exported = client.get(TRANSFER)
    source = io.StringIO(exported.content.decode("utf-8-sig"), newline="")
    reader = csv.DictReader(source)
    rows = list(reader)
    invalid_row = next(row for row in reversed(rows) if row["record"] == record)
    invalid_row[field] = invalid_value
    if record == "exercise":
        invalid_row["exercise_id"] = str(uuid4())
    damaged = io.StringIO(newline="")
    assert reader.fieldnames is not None
    writer = csv.DictWriter(damaged, fieldnames=reader.fieldnames)
    writer.writeheader()
    writer.writerows(rows)

    target = client_factory(database_factory("synthetic-rejected.sqlite3"))
    rejected = target.post(TRANSFER, content=damaged.getvalue().encode(), headers=CSV_HEADERS)
    assert rejected.status_code == 422, rejected.text
    assert target.get(f"{API}/workouts").json() == []
    assert target.get(f"{API}/exercise-requests").json() == []


def test_empty_history_export_import(client: TestClient) -> None:
    exported = client.get(TRANSFER)
    assert exported.status_code == 200, exported.text
    imported = client.post(TRANSFER, content=exported.content, headers=CSV_HEADERS)
    assert imported.status_code == 200, imported.text
    assert imported.json() == {"created": 0, "skipped": 0}
