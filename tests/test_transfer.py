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
# A genuine AST CSV v1 export, written by the unmodified V0.1 application from synthetic history.
# Kept as a constant because CSV files are excluded from Git.
V01_EXPORT = """\
version,record,workout_id,workout_title,performed_on,workout_status,workout_notes,sleep_hours,energy,mood,soreness,discomfort,workout_exercise_id,exercise_id,exercise_name,original_name,exercise_notes,loading_convention,execution,equipment_id,equipment_name,equipment_gym_name,equipment_manufacturer,equipment_model,equipment_type,equipment_mechanical_ratio,equipment_load_increment_kg,equipment_available_loads_kg,equipment_loading_convention,equipment_execution,set_id,set_type,set_status,weight_kg,repetitions,rir,muscular_failure,set_notes
1,workout,f0da5a7d-d7aa-49a0-b69d-cca5ca714581,Synthetic V0.1 planned draft,2026-11-25,draft,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,
1,exercise,f0da5a7d-d7aa-49a0-b69d-cca5ca714581,,,,,,,,,,105e19de-8379-435e-88d2-0b1437d91313,d06956b3-ebe7-5ffb-8868-b10803f8b085,Barbell Bench Press,Barbell Bench Press,,total,bilateral,,,,,,,,,,,,,,,,,,,
1,set,f0da5a7d-d7aa-49a0-b69d-cca5ca714581,,,,,,,,,,105e19de-8379-435e-88d2-0b1437d91313,,,,,,,,,,,,,,,,,,f883ef7d-5fb0-4827-ab9c-82a6e665cba6,working,planned,,5,,,
1,workout,9c3b8220-d1b5-47a7-a985-1cc115993432,Synthetic V0.1 pull session,2026-11-22,completed,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,
1,exercise,9c3b8220-d1b5-47a7-a985-1cc115993432,,,,,,,,,,0d7961bc-8666-4012-9590-d8667970b824,308532d0-cbb1-51c9-9493-67b7ca3270ab,Pull-Up,Pull-Up,,bodyweight,bilateral,,,,,,,,,,,,,,,,,,,
1,set,9c3b8220-d1b5-47a7-a985-1cc115993432,,,,,,,,,,0d7961bc-8666-4012-9590-d8667970b824,,,,,,,,,,,,,,,,,,82251346-efe3-4b91-8b57-6eafc4b14f82,working,completed,,8,2,,
1,exercise,9c3b8220-d1b5-47a7-a985-1cc115993432,,,,,,,,,,8c440290-625b-4c95-a954-71ad748b56d2,2ee54c99-b84b-5433-8b84-4d4c9fc354cd,Assisted Pull-Up,Assisted Pull-Up,,assistance,bilateral,5889db61-f423-4856-b282-e97f89498484,Synthetic assist machine,,,,machine,1.0,,[],assistance,bilateral,,,,,,,,
1,set,9c3b8220-d1b5-47a7-a985-1cc115993432,,,,,,,,,,8c440290-625b-4c95-a954-71ad748b56d2,,,,,,,,,,,,,,,,,,bdd86fee-3822-41a2-b0fa-3caa7fb6c5d6,working,completed,20.0,8,2,,
1,exercise,9c3b8220-d1b5-47a7-a985-1cc115993432,,,,,,,,,,d7878e73-7d92-4acb-b366-1f51ba1ea369,9954d973-ac8f-5a8d-a3d7-28f9fa42d4fa,Weighted Pull-Up,Weighted Pull-Up,,added,bilateral,,,,,,,,,,,,,,,,,,,
1,set,9c3b8220-d1b5-47a7-a985-1cc115993432,,,,,,,,,,d7878e73-7d92-4acb-b366-1f51ba1ea369,,,,,,,,,,,,,,,,,,5a85da4b-b82d-44ed-bd3f-4ce7fcc0a121,working,completed,10.0,5,,,
1,exercise,9c3b8220-d1b5-47a7-a985-1cc115993432,,,,,,,,,,1a23df8a-656b-482e-af9f-86149da49b73,867eb286-f871-42c8-8818-880c02df3bac,Synthetic Cossack Squat,Synthetic Cossack Squat,,bodyweight,unilateral,,,,,,,,,,,,,,,,,,,
1,set,9c3b8220-d1b5-47a7-a985-1cc115993432,,,,,,,,,,1a23df8a-656b-482e-af9f-86149da49b73,,,,,,,,,,,,,,,,,,3f32026a-a2fa-45c3-b829-67733a420c6d,working,completed,,6,3,,
1,workout,73983428-7589-4efe-a9c1-e5c1802a68e7,Synthetic V0.1 bench session,2026-11-20,completed,Synthetic reference data,7.5,4,,,1,,,,,,,,,,,,,,,,,,,,,,,,,,
1,exercise,73983428-7589-4efe-a9c1-e5c1802a68e7,,,,,,,,,,33a24249-95b0-40de-a3fe-f909db4d40a3,d06956b3-ebe7-5ffb-8868-b10803f8b085,Barbell Bench Press,Barbell Bench Press,Synthetic,total,bilateral,7df25467-2136-4a76-a032-0e2e56f92756,Synthetic reference bar,Synthetic reference gym,,,barbell,,2.5,"[20.0,40.0]",total,bilateral,,,,,,,,
1,set,73983428-7589-4efe-a9c1-e5c1802a68e7,,,,,,,,,,33a24249-95b0-40de-a3fe-f909db4d40a3,,,,,,,,,,,,,,,,,,c4c7ac00-3649-48d3-9d47-06495b281e66,warm_up,completed,60.0,5,,,
1,set,73983428-7589-4efe-a9c1-e5c1802a68e7,,,,,,,,,,33a24249-95b0-40de-a3fe-f909db4d40a3,,,,,,,,,,,,,,,,,,52229d01-cd3b-4a5d-a22b-47fc889d6249,working,completed,80.0,9,0,,
1,set,73983428-7589-4efe-a9c1-e5c1802a68e7,,,,,,,,,,33a24249-95b0-40de-a3fe-f909db4d40a3,,,,,,,,,,,,,,,,,,e2751846-e0cc-4a0c-bc70-7df6aeebdd78,working,completed,95.0,8,0,,
1,set,73983428-7589-4efe-a9c1-e5c1802a68e7,,,,,,,,,,33a24249-95b0-40de-a3fe-f909db4d40a3,,,,,,,,,,,,,,,,,,230036e0-01f1-4e16-9169-8aeda03d4f30,working,completed,100.0,1,0,,
1,set,73983428-7589-4efe-a9c1-e5c1802a68e7,,,,,,,,,,33a24249-95b0-40de-a3fe-f909db4d40a3,,,,,,,,,,,,,,,,,,502381c6-4d49-400d-8412-ee9db9fd635a,failed_attempt,failed,105.0,0,0,,
"""
V01_BENCH_SESSION = "73983428-7589-4efe-a9c1-e5c1802a68e7"


def csv_rows(content: bytes) -> tuple[list[str], list[dict[str, str]]]:
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig"), newline=""))
    rows = list(reader)
    assert reader.fieldnames is not None
    return list(reader.fieldnames), rows


def csv_bytes(fieldnames: list[str], rows: list[dict[str, str]]) -> bytes:
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode()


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
    header, rows = csv_rows(exported.content)
    assert header[-9:] == ["exercise_discomfort", *SET_COLUMNS] and rows == []


SET_COLUMNS = [
    "set_id",
    "set_type",
    "set_status",
    "weight_kg",
    "repetitions",
    "rir",
    "muscular_failure",
    "set_notes",
]


def test_v2_round_trip_keeps_exercise_discomfort_and_half_step_rir(
    client: TestClient,
    database_factory: Callable[[str], Settings],
    client_factory: Callable[[Settings], TestClient],
    workout_payload: dict,
) -> None:
    workout_payload["status"] = "completed"
    entry = workout_payload["exercises"][0]
    entry["discomfort"] = 0
    entry["sets"] = [
        {
            "set_type": "working",
            "status": "completed",
            "weight_kg": 80,
            "repetitions": 8,
            "rir": 2.5,
        },
        {"set_type": "working", "status": "completed", "weight_kg": 85, "repetitions": 6, "rir": 0},
        {"set_type": "working", "status": "completed", "weight_kg": 85, "repetitions": 5},
    ]
    workout_payload["exercises"].append({**entry, "discomfort": 3, "sets": []})
    created = client.post(f"{API}/workouts", json=workout_payload)
    assert created.status_code == 201, created.text
    saved = created.json()

    exported = client.get(TRANSFER)
    header, rows = csv_rows(exported.content)
    assert header.index("exercise_discomfort") == header.index("equipment_execution") + 1
    assert {row["version"] for row in rows} == {"2"}
    assert [row["exercise_discomfort"] for row in rows if row["record"] == "exercise"] == ["0", "3"]
    assert [row["rir"] for row in rows if row["record"] == "set"] == ["2.5", "0", ""]

    target = client_factory(database_factory("synthetic-v2-restored.sqlite3"))
    imported = target.post(TRANSFER, content=exported.content, headers=CSV_HEADERS)
    assert imported.json() == {"created": 1, "skipped": 0}, imported.text
    restored = target.get(f"{API}/workouts/{saved['id']}").json()
    assert [item["discomfort"] for item in restored["exercises"]] == [0, 3]
    assert restored["exercises"][0]["sets"] == saved["exercises"][0]["sets"]
    assert [item["rir"] for item in restored["exercises"][0]["sets"]] == [2.5, 0, None]
    # Re-exporting the restored history yields the same file.
    assert target.get(TRANSFER).content == exported.content
    repeated = target.post(TRANSFER, content=exported.content, headers=CSV_HEADERS)
    assert repeated.json() == {"created": 0, "skipped": 1}


def test_v01_export_imports_into_v011_and_re_exports_as_v2(
    client: TestClient,
    run_seed: Callable[[], int],
    database_factory: Callable[[str], Settings],
    client_factory: Callable[[Settings], TestClient],
) -> None:
    assert run_seed() > 0
    imported = client.post(TRANSFER, content=V01_EXPORT.encode(), headers=CSV_HEADERS)
    assert imported.status_code == 200, imported.text
    assert imported.json() == {"created": 3, "skipped": 0}

    bench = client.get(f"{API}/workouts/{V01_BENCH_SESSION}").json()
    assert bench["readiness"]["discomfort"] == 1
    [entry] = bench["exercises"]
    assert entry["discomfort"] is None
    assert [
        (item["set_type"], item["weight_kg"], item["repetitions"], item["rir"])
        for item in entry["sets"]
    ] == [
        ("warm_up", 60, 5, None),
        ("working", 80, 9, 0),
        ("working", 95, 8, 0),
        ("working", 100, 1, 0),
        ("failed_attempt", 105, 0, 0),
    ]
    # The unknown V0.1 exercise arrives as a pending catalog entry with its original identity.
    pending = client.get(f"{API}/exercise-requests").json()
    assert [request["original_name"] for request in pending] == ["Synthetic Cossack Squat"]
    assert pending[0]["exercise_id"] == "867eb286-f871-42c8-8818-880c02df3bac"

    assert client.post(TRANSFER, content=V01_EXPORT.encode(), headers=CSV_HEADERS).json() == {
        "created": 0,
        "skipped": 3,
    }

    exported = client.get(TRANSFER)
    _header, rows = csv_rows(exported.content)
    assert {row["version"] for row in rows} == {"2"}
    assert len(rows) == V01_EXPORT.count("\n") - 1
    target = client_factory(database_factory("synthetic-v01-reexport.sqlite3"))
    restored = target.post(TRANSFER, content=exported.content, headers=CSV_HEADERS)
    assert restored.json() == {"created": 3, "skipped": 0}, restored.text
    assert (
        target.get(f"{API}/workouts/{V01_BENCH_SESSION}").json()["exercises"] == bench["exercises"]
    )


@pytest.mark.parametrize(
    ("version", "column", "value", "message"),
    [
        ("1", "rir", "1.5", "rir must be a whole number in AST CSV v1."),
        ("1", "rir", "-1", "rir must be a whole number in AST CSV v1."),
        ("1", "rir", "٣", "rir must be a whole number in AST CSV v1."),
        ("1", "repetitions", "1_0", "repetitions must be numeric."),
        ("1", "version", "2", "Every row of an AST CSV v1 file must have version 1."),
        ("2", "rir", "2.25", "is invalid"),
        ("2", "rir", "10.5", "is invalid"),
        ("2", "rir", "nan", "rir must be numeric."),
        ("2", "rir", "2.0000000001", "is invalid"),
        ("2", "rir", "1e-10", "is invalid"),
        ("2", "rir", " 3", "rir must be numeric."),
        ("2", "weight_kg", "٦٠", "weight_kg must be numeric."),
        ("2", "exercise_discomfort", "6", "is invalid"),
        ("2", "exercise_discomfort", "2.5", "exercise_discomfort must be numeric."),
        ("2", "version", "1", "Every row of an AST CSV v2 file must have version 2."),
    ],
)
def test_versioned_import_validation_rolls_back(
    client: TestClient,
    database_factory: Callable[[str], Settings],
    client_factory: Callable[[Settings], TestClient],
    workout_payload: dict,
    version: str,
    column: str,
    value: str,
    message: str,
) -> None:
    if version == "1":
        header, rows = csv_rows(V01_EXPORT.encode())
    else:
        workout_payload["exercises"][0]["discomfort"] = 1
        assert client.post(f"{API}/workouts", json=workout_payload).status_code == 201
        header, rows = csv_rows(client.get(TRANSFER).content)
    if column == "exercise_discomfort":
        changed = next(row for row in reversed(rows) if row["record"] == "exercise")
    else:
        changed = next(row for row in reversed(rows) if row["record"] == "set" and row["rir"])
    changed[column] = value

    target = client_factory(database_factory("synthetic-versioned-rejected.sqlite3"))
    rejected = target.post(TRANSFER, content=csv_bytes(header, rows), headers=CSV_HEADERS)
    assert rejected.status_code == 422, rejected.text
    assert message in rejected.json()["detail"]
    assert target.get(f"{API}/workouts").json() == []
    assert target.get(f"{API}/exercise-requests").json() == []


def test_unknown_or_misplaced_headers_are_rejected(client: TestClient) -> None:
    header, rows = csv_rows(V01_EXPORT.encode())
    for row in rows:
        row["exercise_discomfort"] = ""
    misplaced = [*header, "exercise_discomfort"]
    for fieldnames in (misplaced, header[:-1], [*header, "notes"]):
        content = csv_bytes(
            fieldnames, [{name: row.get(name, "") for name in fieldnames} for row in rows]
        )
        response = client.post(TRANSFER, content=content, headers=CSV_HEADERS)
        assert response.status_code == 422
        assert "Use the header from an AST CSV v1 or v2 export." in response.json()["detail"]
    assert client.get(f"{API}/workouts").json() == []
