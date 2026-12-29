"""Everything of one owner in one file: complete, without a loss, and never over what is here.

Synthetic data only (DECISIONS 086).
"""

import json
from collections.abc import Callable
from copy import deepcopy
from datetime import date, timedelta
from uuid import uuid4

import pytest
from ast_app import data_file
from ast_app.config import Settings
from ast_app.data_file import (
    LEFT_OUT,
    NOT_IN_FILE,
    PERSONAL,
    TABLE_ORDER,
    file_columns,
    reference,
)
from ast_app.database import make_engine
from ast_app.models import Base, PlanWorkoutMark, TrainingPlan, Workout, WorkoutExercise
from ast_app.seed import seed_catalog
from fastapi.testclient import TestClient
from sqlalchemy import Column, Integer, MetaData, Table, func, select
from sqlalchemy.orm import Session

API = "/api/v1"
FILE = f"{API}/transfer/data.json"
IMPORT = f"{API}/transfer/data"
PREVIEW = f"{API}/transfer/data/preview"
DAY = date(2026, 11, 30)
BENCH = "Barbell Bench Press"
OWN = "Synthetic own press"
MERGED = "Synthetic merged press"
NOTE = "Synthetic name of a page"
UPPER = {BENCH: 80, "Seated Cable Row": 50, "Leg Press": 100, "Dumbbell Biceps Curl": 12}
LOWER = {"Barbell Romanian Deadlift": 80, "Incline Dumbbell Press": 26, "Lat Pulldown": 60, OWN: 30}


# Which tables are in the file.


def forgotten_tables(metadata: MetaData) -> set[str]:
    """Tables of the database that nobody decided about."""
    return set(metadata.tables) - set(TABLE_ORDER) - set(NOT_IN_FILE)


def test_every_table_is_in_the_file_or_left_out_with_a_reason() -> None:
    # A new table fails here. Add it to PERSONAL or SHARED in data_file.py, or, with a reason, to
    # NOT_IN_FILE when it holds nothing of an owner.
    assert forgotten_tables(Base.metadata) == set()
    assert len(set(TABLE_ORDER)) == len(TABLE_ORDER)
    assert not set(TABLE_ORDER) & set(NOT_IN_FILE)
    assert set(TABLE_ORDER) | set(NOT_IN_FILE) == set(Base.metadata.tables)
    assert all(NOT_IN_FILE.values())


def test_a_new_table_is_noticed() -> None:
    copied = MetaData()
    for table in Base.metadata.tables.values():
        table.to_metadata(copied)
    assert forgotten_tables(copied) == set()
    Table("training_profiles", copied, Column("id", Integer, primary_key=True))
    assert forgotten_tables(copied) == {"training_profiles"}


def test_no_table_with_an_owner_is_left_out_or_called_shared() -> None:
    owned = {name for name, table in Base.metadata.tables.items() if "user_id" in table.c}
    assert owned <= {item.name for item in PERSONAL}
    for item in PERSONAL:
        # Each row has an owner, or belongs to a row that has one.
        table = Base.metadata.tables[item.name]
        assert item.parent is not None or "user_id" in table.c
        assert set(item.twin) <= set(table.c.keys())


def test_only_named_columns_are_left_out() -> None:
    left = {
        column.name
        for name in TABLE_ORDER
        for column in Base.metadata.tables[name].c
        if column.name not in file_columns(name)
    }
    assert left == set(LEFT_OUT)


def test_a_row_only_points_to_rows_that_come_before_it() -> None:
    for position, name in enumerate(TABLE_ORDER):
        for column in file_columns(name).values():
            target = reference(column)
            assert target is None or target in TABLE_ORDER[: position + (name == "exercises")]


# A database with something in every table.


def send(client: TestClient, method: str, path: str, payload: dict | None = None) -> dict:
    response = client.request(method, f"{API}{path}", json=payload)
    assert response.status_code in (200, 201), (path, response.text)
    return response.json()


def seeded(settings: Settings) -> None:
    engine = make_engine(settings)
    try:
        with Session(engine) as session, session.begin():
            seed_catalog(session)
    finally:
        engine.dispose()


def library(client: TestClient) -> dict[str, dict]:
    found = client.get(f"{API}/exercises", params={"limit": 200}).json()
    return {item["canonical_name"]: item for item in found}


def fill(client: TestClient) -> None:
    exercises = library(client)
    own = send(
        client,
        "POST",
        "/exercises",
        {
            "canonical_name": OWN,
            "loading_convention": "total",
            "execution": "bilateral",
            "equipment_type": "machine",
            "muscles": [{"muscle": "pectorals", "role": "primary", "weight": 0.8}],
        },
    )
    exercises[OWN] = own
    send(client, "POST", f"/exercises/{own['id']}/aliases", {"name": "Synthetic second name"})
    device = send(
        client,
        "POST",
        "/equipment",
        {
            "name": "Synthetic bar",
            "gym_name": "Synthetic gym",
            "equipment_type": "barbell",
            "loading_convention": "total",
            "execution": "bilateral",
            "load_increment_kg": 2.5,
            "available_loads_kg": [20, 40],
        },
    )
    send(client, "POST", "/equipment", {"name": "Synthetic loose device"})
    types = {"equipment_types": ["barbell", "dumbbell", "machine", "cable"]}
    send(client, "PUT", f"/planning/gyms/{device['gym_id']}/equipment-types", types)
    for number in range(8, 0, -1):
        loads = (UPPER, LOWER)[number % 2]
        entries = [
            {
                "exercise_id": exercises[name]["id"],
                "equipment_id": device["id"] if name == BENCH else None,
                "loading_convention": exercises[name]["loading_convention"],
                "execution": exercises[name]["execution"],
                "discomfort": 1 if number == 1 else None,
                "notes": "Synthetic note, ąę" if number == 2 else None,
                "sets": [
                    {
                        "set_type": "working",
                        "status": "completed",
                        "weight_kg": load + number / 2,
                        "repetitions": 8,
                        "rir": 1.5 if number % 3 else None,
                        "muscular_failure": False if number == 3 else None,
                    }
                ]
                * 3,
            }
            for name, load in loads.items()
        ]
        send(
            client,
            "POST",
            "/workouts",
            {
                "title": "Synthetic workout",
                "performed_on": (DAY - timedelta(days=3 * number)).isoformat(),
                "status": "completed",
                "readiness": {"sleep_hours": 7.5, "energy": 4} if number % 2 else None,
                "exercises": entries,
            },
        )
    send(client, "POST", "/workouts", {"title": "Synthetic draft", "performed_on": "2026-01-02"})
    measured = {"measured_on": "2026-11-20", "body_mass_kg": 80.5, "waist_cm": 81}
    send(client, "POST", "/body-measurements", measured)
    bench = exercises[BENCH]["id"]
    send(client, "PUT", f"/progression/rep-ranges/{bench}", {"rep_min": 6, "rep_max": 9})
    page = {
        "text": f"3.02\n{NOTE} 40x5",
        "year": 2026,
        "today": "2026-12-20",
        "names": [{"name": NOTE, "exercise_id": own["id"], "remember": True}],
    }
    send(client, "POST", "/notebook/import", page)
    goal = send(
        client,
        "POST",
        "/goals",
        {
            "exercise_id": bench,
            "equipment_id": device["id"],
            "loading_convention": "total",
            "execution": "bilateral",
            "goal_type": "load_for_reps",
            "target_load_kg": 100,
            "target_repetitions": 5,
            "deadline": "2027-06-01",
            "notes": "Synthetic goal",
        },
    )
    send(client, "POST", f"/goals/{goal['id']}/forecast-snapshots", {"as_of": "2026-11-28"})
    # Targets with an outcome, a decision by hand and a set that still waits.
    send(client, "POST", "/progression/recommendations", {"as_of": "2026-11-27"})
    client.post(f"{API}/progression/recommendations", json={"as_of": "2026-11-30"})
    listed = client.get(f"{API}/progression/recommendations").json()
    path = f"/progression/recommendations/{listed[0]['id']}/decision"
    send(client, "PUT", path, {"decision": "modified"})
    # A rejected proposal, one with a swap, and settings of the owner.
    first = send(client, "POST", "/planning/proposals", {"as_of": DAY.isoformat()})
    avoided = first["items"][0]["group"]["exercise_id"]
    rejection = {"reason": "Synthetic reason", "avoid": [avoided]}
    send(client, "POST", f"/planning/proposals/{first['id']}/reject", rejection)
    second = {"as_of": DAY.isoformat(), "gym_id": device["gym_id"], "exercises": 4}
    second = send(client, "POST", "/planning/proposals", second)
    item = next(item for item in second["items"] if item["substitutes"])
    swap = {"item_id": item["id"], "exercise_id": item["substitutes"][0]["group"]["exercise_id"]}
    send(client, "POST", f"/planning/proposals/{second['id']}/swap", swap)
    shares = {"lighter_load_percent": 85, "lighter_sets_percent": 50}
    send(client, "PUT", "/settings", {"body_mass_max_age_days": 40, "default_sets": 2} | shares)
    send(client, "POST", "/lighter-weeks", {"starts_on": (DAY + timedelta(days=30)).isoformat()})
    for entry in (
        {"kind": "pool", "duration_s": 1500, "distance_m": 600, "notes": "Synthetic swim"},
        {"kind": "bike", "duration_s": 3600},
    ):
        send(client, "POST", "/cardio", {"performed_on": DAY.isoformat()} | entry)
    # An own plan with two revisions. It is switched off, so the pages above stay as they are.
    target = {"target_load_kg": 100, "target_by": "2027-03-31"}
    lines = [{"exercise_id": bench, "sets": 4} | target, {"muscle": "shoulders"}]
    plan = {
        "name": "Synthetic plan",
        "order": ["A", "B"],
        "modules": [{"label": "A", "items": lines}, {"label": "B", "items": lines[1:]}],
    }
    saved = send(client, "POST", "/plans", plan)
    # A hint of each kind is hidden in its last revision.
    send(client, "PUT", f"/plans/{saved['id']}", plan | {"order": ["B", "A"], "revision": 1})
    hidden = [{"muscle": "calves"}, {"module": "A", "exercise_id": bench}]
    hints = {"revision": 2, "hidden": hidden}
    send(client, "PUT", f"/plans/{saved['id']}/hidden-hints", hints)


def add_mark(settings: Settings) -> None:
    """A corrected workout of the plan, straight into the table."""
    engine = make_engine(settings)
    try:
        with Session(engine) as session, session.begin():
            plan = session.scalar(select(TrainingPlan))
            workout = session.scalar(select(Workout).order_by(Workout.performed_on.desc()))
            session.add(PlanWorkoutMark(plan_id=plan.id, workout_id=workout.id, module="B"))
    finally:
        engine.dispose()


def pages(client: TestClient) -> dict[str, object]:
    """What the pages show. The time of a change in the library is not the owner's data."""
    paths = [
        "/workouts",
        "/equipment",
        "/equipment/history",
        "/body-measurements",
        "/dashboard?as_of=2026-11-30",
        "/analytics/muscle-volume?as_of=2026-11-30",
        "/analytics/muscle-map?as_of=2026-11-30&period=28",
        "/analytics/overview?as_of=2026-11-30",
        "/analytics/stagnation?as_of=2026-11-30",
        "/progression/next-session?as_of=2026-11-30",
        "/progression/recommendations",
        "/progression/rep-ranges",
        "/progression/rep-ranges/in-use",
        "/goals?as_of=2026-11-30",
        "/planning/next-workout?as_of=2026-11-30",
        "/planning/proposals",
        "/planning/gyms",
        "/settings",
        "/notebook/names",
        "/plans",
        "/lighter-weeks",
        "/cardio",
        "/cardio/summary?as_of=2026-11-30",
    ]
    result = {}
    for path in paths:
        response = client.get(f"{API}{path}")
        assert response.status_code == 200, (path, response.text)
        result[path] = response.json()
    # The values of the profiles name the exercises of the library, which is shared.
    del result["/settings"]["profiles"]
    for workout in result["/workouts"]:
        path = f"/workouts/{workout['id']}"
        result[path] = client.get(f"{API}{path}").json()
    for goal in result["/goals?as_of=2026-11-30"]:
        path = f"/goals/{goal['id']}/forecast-snapshots"
        result[path] = client.get(f"{API}{path}").json()
    for item in client.get(f"{API}/exercises", params={"limit": 200}).json():
        if item["canonical_name"] in {BENCH, OWN}:
            path = f"/exercises/{item['id']}/records?as_of=2026-11-30"
            result[path] = client.get(f"{API}{path}").json()
    return result


def exported(client: TestClient) -> dict:
    response = client.get(FILE)
    assert response.status_code == 200, response.text
    assert response.headers["content-disposition"] == 'attachment; filename="ast-data.json"'
    assert response.headers["cache-control"] == "no-store"
    return response.json()


def upload(client: TestClient, data: object, path: str = IMPORT) -> dict:
    response = client.post(path, content=json.dumps(data), headers=JSON_HEADERS)
    assert response.status_code == 200, response.text
    return response.json()


JSON_HEADERS = {"Content-Type": "application/json"}


def counted(result: dict) -> dict[str, tuple[int, int, int, int]]:
    """The rows of each table: in the file, added, here with the same content, here but different."""
    names = ("rows", "added", "present", "different")
    found = {item["table"]: tuple(item[name] for name in names) for item in result["tables"]}
    assert all(rows == sum(parts) for rows, *parts in found.values())
    return found


def row_counts(settings: Settings) -> dict[str, int]:
    engine = make_engine(settings)
    try:
        with engine.connect() as connection:
            return {
                name: connection.scalar(select(func.count()).select_from(table))
                for name, table in Base.metadata.tables.items()
            }
    finally:
        engine.dispose()


@pytest.fixture
def full(settings: Settings, client: TestClient) -> TestClient:
    seeded(settings)
    fill(client)
    add_mark(settings)
    return client


@pytest.fixture
def target(
    database_factory: Callable[[str], Settings], client_factory: Callable[[Settings], TestClient]
) -> tuple[Settings, TestClient]:
    """Another, empty database with the library, as on a new computer."""
    settings = database_factory("synthetic-target.sqlite3")
    seeded(settings)
    return settings, client_factory(settings)


# Out and in again.


def test_everything_arrives_and_every_page_shows_the_same(
    full: TestClient, target: tuple[Settings, TestClient]
) -> None:
    data = exported(full)
    assert (data["format"], data["version"]) == ("AST data", 1)
    # The test is worth something only with a row in every table.
    assert [name for name in TABLE_ORDER if not data["tables"][name]] == []
    settings, other = target
    before = row_counts(settings)

    result = upload(other, data, PREVIEW)
    assert row_counts(settings) == before
    assert upload(other, data) == result
    for item in PERSONAL:
        rows = len(data["tables"][item.name])
        assert counted(result)[item.name] == (rows, rows, 0, 0)
    assert result["other_muscles"] == result["other_names"] == [] and result["exported_at"]
    assert pages(other) == pages(full)
    again = exported(other)["tables"]
    for item in PERSONAL:
        assert again[item.name] == data["tables"][item.name], item.name

    # A second time everything is here already, and nothing is said to differ.
    after = row_counts(settings)
    assert all(rows == present for rows, _, present, _ in counted(upload(other, data)).values())
    assert row_counts(settings) == after


def test_an_empty_library_gets_the_used_exercises_and_can_be_filled_later(
    full: TestClient,
    database_factory: Callable[[str], Settings],
    client_factory: Callable[[Settings], TestClient],
) -> None:
    settings = database_factory("synthetic-bare.sqlite3")
    other = client_factory(settings)
    result = upload(other, exported(full))
    assert result["other_muscles"] == []
    mine, theirs = library(full), library(other)
    assert OWN in theirs and len(theirs) < len(mine)
    for name, item in theirs.items():
        ids = [alias.pop("id") for alias in (*item["aliases"], *mine[name]["aliases"])]
        assert len(set(ids)) == len(ids)
        assert item == mine[name]
    assert pages(other) == pages(full)
    seeded(settings)
    assert set(library(other)) == set(mine)


def test_a_merged_exercise_in_a_stored_document_becomes_what_it_is_now(
    full: TestClient, target: tuple[Settings, TestClient]
) -> None:
    [waiting, *_rest] = full.get(f"{API}/planning/proposals").json()
    chosen = {item["group"]["exercise_id"] for item in waiting["items"]}
    source = next(
        found["group"]
        for item in waiting["items"]
        for found in item["substitutes"]
        if found["group"]["exercise_id"] not in chosen
    )
    own = library(full)[OWN]["id"]
    send(full, "POST", f"/exercises/{source['exercise_id']}/merge", {"target_id": own})
    data = exported(full)
    merged = [row["id"] for row in data["tables"]["exercises"] if row["merged_into_id"]]
    assert merged == [source["exercise_id"]]
    other = target[1]
    upload(other, data)
    # In the other library the exercise is one of its own, and stays one.
    assert source["exercise_name"] in library(other)
    assert other.get(f"{API}/planning/proposals").status_code == 200


def test_the_hidden_hints_stay_hidden_in_the_other_database(
    full: TestClient, target: tuple[Settings, TestClient]
) -> None:
    upload(target[1], exported(full))
    for client in (full, target[1]):
        [plan] = client.get(f"{API}/plans").json()
        found = client.get(f"{API}/plans/{plan['id']}/hints").json()
        # An own exercise can have another identity here. The bench is of the library.
        assert [(key["muscle"], key["module"]) for key in found["hidden"]] == [
            ("calves", None),
            (None, "A"),
        ]
        assert found["hidden"][1]["exercise_id"] == library(client)[BENCH]["id"]


def test_a_file_from_before_the_second_stage_of_the_plans_is_read(
    full: TestClient, target: tuple[Settings, TestClient]
) -> None:
    """A file of 0.6.0a4 has plans without dates and without hidden hints."""
    data = exported(full)
    for row in data["tables"]["training_plan_items"]:
        del row["target_by"]
    for row in data["tables"]["training_plan_revisions"]:
        del row["hidden_hints"]
    other = target[1]
    upload(other, data)
    [plan] = other.get(f"{API}/plans").json()
    lines = [item for module in plan["modules"] for item in module["items"]]
    assert [item["target_load_kg"] for item in lines] == [100, None, None]
    assert {item["target_by"] for item in lines} == {None}


# What is here already stays.


def test_the_same_things_under_other_identities_are_used_and_not_doubled(
    full: TestClient, target: tuple[Settings, TestClient]
) -> None:
    other = target[1]
    own = send(
        other,
        "POST",
        "/exercises",
        {"canonical_name": OWN.upper(), "loading_convention": "total", "execution": "bilateral"},
    )
    device = send(
        other,
        "POST",
        "/equipment",
        {"name": "SYNTHETIC BAR", "gym_name": "synthetic gym", "equipment_type": "barbell"},
    )
    measured = {"measured_on": "2026-11-20", "body_mass_kg": 70}
    send(other, "POST", "/body-measurements", measured)
    send(other, "PUT", f"/progression/rep-ranges/{own['id']}", {"rep_min": 3, "rep_max": 5})
    bench = library(other)[BENCH]["id"]
    send(other, "PUT", f"/progression/rep-ranges/{bench}", {"rep_min": 3, "rep_max": 5})
    send(other, "PUT", "/settings", {"default_exercises": 7})

    data = exported(full)
    result = upload(other, data)
    counts = counted(result)
    # Another spelling of the name is no difference. The increment of the bar and the values are.
    assert counts["gyms"] == (1, 0, 1, 0)
    assert counts["equipment"] == (2, 1, 0, 1)
    # The gym here had no list of its equipment, so the one of the file joins it.
    assert counts["gym_equipment_types"] == (4, 4, 0, 0)
    assert counts["body_measurements"] == (1, 0, 0, 1)
    assert counts["progression_rep_ranges"] == (1, 0, 0, 1)
    assert counts["user_settings"] == (1, 0, 0, 1)
    assert result["other_muscles"] == [OWN.upper()]

    # Own values stay, and the imported rows use what is here, also inside the proposals.
    assert other.get(f"{API}/body-measurements").json()[0]["body_mass_kg"] == 70
    ranges = other.get(f"{API}/progression/rep-ranges").json()
    assert {(item["rep_min"], item["rep_max"]) for item in ranges} == {(3, 5)}
    assert other.get(f"{API}/settings").json()["own"]["default_exercises"] == 7
    [name] = other.get(f"{API}/notebook/names").json()
    assert name["exercise"]["id"] == own["id"]
    again = json.dumps(exported(other)["tables"])
    assert device["id"] in again and own["id"] in again
    old = next(row["id"] for row in data["tables"]["exercises"] if row["canonical_name"] == OWN)
    old_gym = data["tables"]["gyms"][0]["id"]
    old_device = next(row["id"] for row in data["tables"]["equipment"] if row["gym_id"])
    assert not [item for item in (old, old_gym, old_device) if item in again]
    assert len(other.get(f"{API}/planning/gyms").json()) == 1


def test_a_workout_that_is_here_stays_with_all_its_sets(
    full: TestClient, target: tuple[Settings, TestClient]
) -> None:
    other = target[1]
    data = exported(full)
    upload(other, data)
    workout = next(
        item for item in other.get(f"{API}/workouts").json() if item["status"] == "completed"
    )
    path = f"{API}/workouts/{workout['id']}"
    changed = other.get(path).json()
    changed["title"] = "Synthetic change"
    changed["exercises"] = changed["exercises"][:1]
    changed["exercises"][0]["sets"] = changed["exercises"][0]["sets"][:1]
    fields = ("title", "performed_on", "status", "notes", "readiness", "exercises", "revision")
    payload = {name: changed[name] for name in fields}
    for entry in payload["exercises"]:
        del entry["exercise_name"], entry["equipment_name"]
    saved = other.put(path, json=payload)
    assert saved.status_code == 200, saved.text
    # A deleted workout comes back; the changed one is not touched.
    draft = next(item for item in other.get(f"{API}/workouts").json() if item["status"] == "draft")
    assert other.delete(f"{API}/workouts/{draft['id']}").status_code == 204
    counts = counted(upload(other, data))
    # The result says that one workout is not the one of the file, with what it lost here.
    assert counts["workouts"] == (10, 1, 8, 1)
    entries, sets = len(changed["exercises"]), len(data["tables"]["workout_sets"])
    assert entries == 1
    # Its first exercise counts too, because it lost sets here.
    assert counts["workout_exercises"] == (33, 0, 29, 4)
    assert counts["workout_sets"] == (sets, 0, sets - 11, 11)
    assert other.get(path).json() == saved.json()


def under_other_identities(data: dict, *tables: str) -> dict:
    """The file as if the same things had been entered in another database."""
    text = json.dumps(data)
    for name in tables:
        for row in data["tables"][name]:
            text = text.replace(row["id"], str(uuid4()))
    return json.loads(text)


def test_the_same_workouts_entered_in_both_databases_are_not_there_twice(
    full: TestClient, target: tuple[Settings, TestClient]
) -> None:
    """As after the same page of a notebook was imported on two computers."""
    settings, other = target
    data = exported(full)
    parts = ("workouts", "workout_exercises", "workout_sets")
    upload(other, under_other_identities(data, *parts))
    # Here one of them has another title, and one set another RIR.
    workout = next(
        item for item in other.get(f"{API}/workouts").json() if item["status"] == "completed"
    )
    path = f"{API}/workouts/{workout['id']}"
    changed = other.get(path).json()
    changed["title"] = "Synthetic other title"
    changed["exercises"][0]["sets"][0]["rir"] = 4
    fields = ("title", "performed_on", "status", "notes", "readiness", "exercises", "revision")
    payload = {name: changed[name] for name in fields}
    for entry in payload["exercises"]:
        del entry["exercise_name"], entry["equipment_name"]
    assert other.put(path, json=payload).status_code == 200
    before = pages(other)["/workouts"]

    counts = counted(upload(other, data))
    # Only the draft without a set is added: nothing in it tells that it is the same.
    assert counts["workouts"] == (10, 1, 8, 1)
    assert counts["workout_exercises"][1:] == (0, 32, 1)
    assert counts["workout_sets"][1] == 0 and counts["workout_sets"][3] == 1
    after = pages(other)["/workouts"]
    assert [item for item in after if item["status"] == "completed"] == [
        item for item in before if item["status"] == "completed"
    ]
    # What pointed to a workout of the file points to the one that is here.
    known = {row["id"] for row in exported(other)["tables"]["workouts"]}
    outcomes = exported(other)["tables"]["recommendation_outcomes"]
    assert {row["workout_id"] for row in outcomes if row["workout_id"]} <= known


def test_the_same_cardio_in_both_databases_is_not_there_twice(
    full: TestClient, target: tuple[Settings, TestClient]
) -> None:
    """Two databases with the same page of a notebook, and one value corrected here."""
    settings, other = target
    text = "20.11\nBasen 400m x20 min\nBasen 400m x20 min\nBieg 5 km 30 min\n"
    page = {"text": text, "year": 2026, "today": "2026-12-01"}
    for client in (full, other):
        assert client.post(f"{API}/notebook/import", json=page).json()["cardio"] == 3
    run = next(item for item in other.get(f"{API}/cardio").json() if item["kind"] == "run")
    corrected = {"performed_on": "2026-11-20", "kind": "run", "duration_s": 1799}
    assert other.put(f"{API}/cardio/{run['id']}", json=corrected).status_code == 200
    data = exported(full)
    # Two of the five come from the forms of the other database.
    assert counted(upload(other, data))["cardio_entries"] == (5, 2, 2, 1)
    assert counted(upload(other, data))["cardio_entries"] == (5, 0, 4, 1)
    assert row_counts(settings)["cardio_entries"] == 5


def test_a_file_from_before_the_cardio_is_read(
    full: TestClient, target: tuple[Settings, TestClient]
) -> None:
    data = exported(full)
    del data["tables"]["cardio_entries"]
    upload(target[1], data)
    assert target[1].get(f"{API}/cardio").json() == []


def test_two_equal_workouts_of_one_day_both_arrive(
    full: TestClient, target: tuple[Settings, TestClient]
) -> None:
    data = exported(full)
    copied = under_other_identities(data, "workouts", "workout_exercises", "workout_sets")
    names = ("workouts", "readiness_logs", "workout_exercises", "workout_sets")
    for name in names:
        data["tables"][name] += copied["tables"][name]
    counts = counted(upload(target[1], data))
    assert counts["workouts"] == (20, 20, 0, 0)
    # One of the two is here already, and stands for one of them only.
    assert target[1].delete(f"{API}/workouts/{copied['tables']['workouts'][1]['id']}").is_success
    assert counted(upload(target[1], data))["workouts"] == (20, 1, 19, 0)


def test_a_later_forecast_of_a_goal_that_is_here_is_added(
    full: TestClient, target: tuple[Settings, TestClient]
) -> None:
    other = target[1]
    upload(other, exported(full))
    [goal] = full.get(f"{API}/goals").json()
    path = f"/goals/{goal['id']}/forecast-snapshots"
    send(full, "POST", path, {"as_of": "2026-11-29"})
    counts = counted(upload(other, exported(full)))
    assert counts["goal_forecast_snapshots"] == (2, 1, 1, 0)
    assert counts["goals"] == (1, 0, 1, 0)
    assert other.get(f"{API}{path}").json() == full.get(f"{API}{path}").json()


def test_settings_that_were_cleared_here_do_not_stop_the_settings_of_the_file(
    full: TestClient, target: tuple[Settings, TestClient]
) -> None:
    other = target[1]
    send(other, "PUT", "/settings", {"default_sets": 5})
    send(other, "PUT", "/settings", {})
    assert counted(upload(other, exported(full)))["user_settings"] == (1, 1, 0, 0)
    own = full.get(f"{API}/settings").json()["own"]
    assert other.get(f"{API}/settings").json()["own"] == own
    # Cleared in the file, they are nothing to add and nothing that differs.
    send(full, "PUT", "/settings", {})
    assert counted(upload(other, exported(full)))["user_settings"] == (0, 0, 0, 0)
    assert other.get(f"{API}/settings").json()["own"] == own


def test_an_exercise_that_joins_another_one_is_named(
    full: TestClient, target: tuple[Settings, TestClient]
) -> None:
    """In this library the name of the own exercise is a second name of the bench press."""
    other = target[1]
    bench = library(other)[BENCH]["id"]
    send(other, "POST", f"/exercises/{bench}/aliases", {"name": OWN})
    result = upload(other, exported(full), PREVIEW)
    assert result["other_names"] == [{"name": OWN, "here": BENCH}]
    # A renamed exercise of the same identity is the same exercise.
    send(
        other, "POST", f"/exercises/{bench}/merge", {"target_id": library(other)["Leg Press"]["id"]}
    )
    names = upload(other, exported(full), PREVIEW)["other_names"]
    assert names == [{"name": item, "here": "Leg Press"} for item in (BENCH, OWN)]


# A file that is not right.


def first(data: dict, table: str) -> dict:
    return data["tables"][table][0]


def damage(table: str, **values: object) -> Callable[[dict], None]:
    return lambda data: first(data, table).update(values)


def without(table: str, column: str) -> Callable[[dict], None]:
    return lambda data: first(data, table).pop(column)


def twice(data: dict) -> None:
    data["tables"]["workout_sets"].append(first(data, "workout_sets"))


def in_one_place(data: dict) -> None:
    """Two sets of one exercise in the same place. The note has an exercise with a single set."""
    second = next(row for row in data["tables"]["workout_sets"] if row["position"] == 1)
    second["position"] = 0


def without_basis(data: dict) -> None:
    for row in data["tables"]["plan_proposals"]:
        row["inputs"].pop("basis")


def another_profile(data: dict) -> None:
    for row in data["tables"]["plan_proposals"]:
        row["inputs"]["profile"] = "bulk"


def in_a_circle(data: dict) -> None:
    one, two = data["tables"]["exercises"][:2]
    one.update(status="merged", merged_into_id=two["id"])
    two.update(status="merged", merged_into_id=one["id"])


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda data: data.update(format="Other"), "not a file of the export of all data"),
        (lambda data: data.update(version=2), "has version 2, and AST reads 1. The file may come"),
        (lambda data: data.update(version=0), "The version of this file cannot be read"),
        (lambda data: data.update(version="1"), "The version of this file cannot be read"),
        (lambda data: data.pop("version"), "The version of this file cannot be read"),
        (lambda data: data.update(tables={}), "The table exercises is missing. The file is not"),
        (lambda data: data["tables"].pop("goals"), "The table goals is missing. The file is not"),
        (without("workout_sets", "rir"), "workout_sets, row 1: rir is missing. The file is not"),
        (damage("goal_forecast_snapshots", snapshot=[1]), "row 1: the forecast cannot be read"),
        (damage("goal_forecast_snapshots", snapshot={}), "row 1: the forecast cannot be read"),
        (lambda data: data.update(exported_at="yesterday"), "time of the export"),
        (lambda data: data.pop("tables"), "has no tables"),
        (lambda data: data["tables"].update(diets=[]), "table diets is unknown"),
        (lambda data: data["tables"].update(goals={}), "goals must be a list"),
        (lambda data: data["tables"].update(goals=[1]), "goals, row 1: is no row"),
        (damage("goals", colour="red"), "goals, row 1: colour is unknown"),
        (without("goals", "goal_type"), "goals, row 1: goal_type is missing"),
        (damage("goals", status=None), "goals, row 1: status a value is missing"),
        (damage("goals", id="7"), "goals, row 1: id"),
        (damage("goals", status="won"), "goals, row 1: the database refuses it"),
        (damage("goals", priority=9), "goals, row 1: priority is invalid"),
        (damage("goals", target_load_kg="100"), "target_load_kg must be a number"),
        (damage("goals", exercise_id=str(uuid4())), "exercise_id points to a row that is not"),
        (damage("workouts", performed_on="2026-2-3"), "workouts, row 1: performed_on"),
        (damage("workouts", title=" "), "workouts, row 1: title is invalid"),
        (damage("workouts", title="x" * 121), "title is longer than 120 characters"),
        (damage("workouts", created_at="2026-02-03T10:00:00"), "must be a time with a zone"),
        (damage("workout_sets", repetitions=2.5), "repetitions must be a whole number"),
        (damage("workout_sets", rir=0.3), "RIR must be a whole number or end in .5"),
        (damage("workout_sets", weight_kg=10**12), "weight_kg is too large"),
        (in_one_place, "workout_sets, row"),
        (damage("equipment", mechanical_ratio=-1), "equipment, row 1: mechanical_ratio is invalid"),
        (damage("body_measurements", body_mass_kg=900), "body_mass_kg is invalid"),
        (damage("progression_rep_ranges", rep_min=9), "lower bound must be below"),
        (damage("user_settings", default_sets=9), "user_settings, row 1: default_sets is invalid"),
        (damage("user_settings", training_profile="bulk"), "training_profile is invalid"),
        (damage("training_plan_revisions", hidden_hints=[{"muscle": "wings"}]), "hidden_hints is"),
        (damage("training_plan_revisions", hidden_hints={"muscle": "calves"}), "hidden_hints is"),
        (damage("user_exercise_aliases", name="..."), "must contain a letter or number"),
        (damage("recommendations", sets=0), "recommendations, row 1: the database refuses it"),
        (damage("model_versions", config={}), "do not match their checksum"),
        (damage("exercise_muscles", muscle="wings"), "Unknown muscle: wings"),
        (twice, "appears twice"),
        (without_basis, "A saved target or proposal in this file cannot be read"),
        (another_profile, "A saved target or proposal in this file cannot be read"),
        (in_a_circle, "point to each other"),
    ],
)
def test_a_wrong_file_is_refused_as_a_whole(
    file_of_everything: dict,
    database_factory: Callable[[str], Settings],
    client_factory: Callable[[Settings], TestClient],
    change: Callable[[dict], object],
    message: str,
) -> None:
    settings = database_factory("synthetic-bare.sqlite3")
    other = client_factory(settings)
    before = row_counts(settings)
    data = deepcopy(file_of_everything)
    change(data)
    for path in (PREVIEW, IMPORT):
        response = other.post(path, content=json.dumps(data), headers=JSON_HEADERS)
        assert response.status_code == 422, response.text
        assert message in response.json()["detail"]
    assert row_counts(settings) == before


@pytest.mark.parametrize("content", [b"", b"title;reps", b"[1]", b'{"format": NaN}', b"\xff\xfe"])
def test_another_kind_of_file_is_refused(client: TestClient, content: bytes) -> None:
    response = client.post(IMPORT, content=content, headers=JSON_HEADERS)
    assert response.status_code == 422
    assert response.json()["detail"].startswith("This is not a")


def test_the_type_and_the_size_are_checked(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    refused = client.post(IMPORT, content=b"{}", headers={"Content-Type": "text/csv"})
    assert (refused.status_code, refused.json()["detail"]) == (
        415,
        "Send the file as application/json.",
    )
    monkeypatch.setattr("ast_app.transfer.MAX_FILE_BYTES", 10)
    assert client.post(IMPORT, content=b" " * 11, headers=JSON_HEADERS).status_code == 413


def test_other_rules_of_the_same_version_are_refused(
    full: TestClient, target: tuple[Settings, TestClient], monkeypatch: pytest.MonkeyPatch
) -> None:
    data = exported(full)
    version = first(data, "model_versions")["version"]
    monkeypatch.setattr(data_file, "rules_here", lambda: {version: "0" * 64})
    response = target[1].post(IMPORT, content=json.dumps(data), headers=JSON_HEADERS)
    assert response.status_code == 409
    assert f"The rules {version} are different here" in response.json()["detail"]


# Owners.


def test_the_file_holds_only_the_owners_rows_and_foreign_identities_are_refused(
    full: TestClient, other_client: TestClient
) -> None:
    empty = exported(other_client)["tables"]
    assert not any(empty.values())
    data = exported(full)
    send(
        other_client,
        "POST",
        "/body-measurements",
        {"measured_on": "2026-01-01", "body_mass_kg": 61, "notes": "Synthetic secret"},
    )
    assert exported(full)["tables"] == data["tables"]
    [secret] = exported(other_client)["tables"]["body_measurements"]
    before = pages(full)
    # The second owner cannot take the rows of the first, in whole or in part.
    parts = {
        "gyms": (),
        "equipment": ("gyms",),
        "workouts": ("workout_exercises", "workout_sets"),
        "goals": (),
        "plan_proposals": (),
        "body_measurements": (),
        "user_exercise_aliases": (),
    }
    for name, more in parts.items():
        part = deepcopy(data)
        for item in PERSONAL:
            if item.name not in (name, *more):
                part["tables"][item.name] = []
        if name != "equipment":
            for row in (*part["tables"][name], *part["tables"]["workout_exercises"]):
                row.update({key: None for key in ("gym_id", "equipment_id") if key in row})
        for path in (PREVIEW, IMPORT):
            response = other_client.post(path, content=json.dumps(part), headers=JSON_HEADERS)
            assert response.status_code == 409, (name, response.text)
            assert "is unavailable" in response.json()["detail"]
    assert exported(other_client)["tables"]["body_measurements"] == [secret]
    assert pages(full) == before


def test_a_device_of_another_owner_is_left_out(
    full: TestClient, other_client: TestClient, settings: Settings
) -> None:
    foreign = send(other_client, "POST", "/equipment", {"name": "Synthetic secret device"})
    data = exported(full)
    [entry] = [row for row in data["tables"]["workout_exercises"] if row["notes"]][:1]
    engine = make_engine(settings)
    try:
        # The database does not check that both have one owner (DECISIONS 039, gap 3).
        with Session(engine) as session, session.begin():
            session.get(WorkoutExercise, entry["id"]).equipment_id = foreign["id"]
    finally:
        engine.dispose()
    again = exported(full)
    assert foreign["id"] not in json.dumps(again)
    [same] = [row for row in again["tables"]["workout_exercises"] if row["id"] == entry["id"]]
    assert same == entry | {"equipment_id": None}


@pytest.fixture(scope="module")
def file_of_everything(tmp_path_factory: pytest.TempPathFactory) -> dict:
    """One export for all the wrong files, since filling a database takes a few seconds."""
    from alembic import command
    from alembic.config import Config
    from ast_app.main import create_app
    from conftest import LOCAL_CLIENT, LOCAL_URL, ROOT

    path = tmp_path_factory.mktemp("synthetic") / "synthetic-full.sqlite3"
    settings = Settings(database_url=f"sqlite:///{path.as_posix()}")
    migration = Config(str(ROOT / "alembic.ini"))
    migration.attributes["settings"] = settings
    command.upgrade(migration, "head")
    seeded(settings)
    with TestClient(create_app(settings), base_url=LOCAL_URL, client=LOCAL_CLIENT) as client:
        fill(client)
        return exported(client)
