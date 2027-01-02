"""Notebook import API: matching, choices, duplicates and the single transaction (synthetic data)."""

from collections.abc import Callable

import pytest
from ast_app import notebook
from fastapi.testclient import TestClient

API = "/api/v1"
TODAY = "2026-12-20"
BENCH = "Barbell Bench Press"
UNKNOWN_NAME = "Qqzx Wvvy"


@pytest.fixture
def catalog_ids(client: TestClient, run_seed: Callable[[], int]) -> dict[str, str]:
    assert run_seed() > 0
    return {
        item["canonical_name"]: item["id"]
        for item in client.get(f"{API}/exercises", params={"limit": 200}).json()
    }


def body(text: str, *, year: int = 2026, today: str = TODAY, **choices: list) -> dict:
    return {"text": text, "year": year, "today": today, **choices}


def preview(client: TestClient, text: str, **options: object) -> dict:
    response = client.post(f"{API}/notebook/preview", json=body(text, **options))
    assert response.status_code == 200, response.text
    return response.json()


def run_import(client: TestClient, text: str, **options: object) -> dict:
    response = client.post(f"{API}/notebook/import", json=body(text, **options))
    assert response.status_code == 201, response.text
    return response.json()


def names(result: dict) -> dict[str, dict]:
    return {item["name"]: item for item in result["names"]}


def workout_list(client: TestClient) -> list[dict]:
    return client.get(f"{API}/workouts").json()


def read_workout(client: TestClient, workout_id: str) -> dict:
    response = client.get(f"{API}/workouts/{workout_id}")
    assert response.status_code == 200
    return response.json()


def sets_of(exercise: dict) -> list[tuple]:
    return [
        (item["weight_kg"], item["repetitions"], item["rir"], item["set_type"])
        for item in exercise["sets"]
    ]


def test_catalog_names_and_aliases_are_recognized(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    text = "10.12 Synthetic gym\nBench press 80x8, 75x9,9\nFace pull: 20x15(3)"
    result = preview(client, text)
    found = names(result)
    assert found["Bench press"]["match"] == "catalog"
    assert found["Bench press"]["exercise_id"] == catalog_ids[BENCH]
    assert found["Face pull"]["exercise_name"] == "Cable Face Pull"
    [workout] = result["workouts"]
    assert (workout["performed_on"], workout["title"], workout["gym"]) == (
        "2026-12-10",
        "Synthetic gym",
        "Synthetic gym",
    )
    bench, face_pull = workout["exercises"]
    assert [(item["weight_kg"], item["repetitions"]) for item in bench["sets"]] == [
        (80, 8),
        (75, 9),
        (75, 9),
    ]
    assert len(face_pull["sets"]) == 3
    assert result["summary"] == {
        "workouts": 1,
        "included": 1,
        "exercises": 2,
        "sets": 6,
        "errors": 0,
        "warnings": 0,
        "unresolved_names": 0,
        "equipment_questions": 0,
        "same_date": 0,
        "cardio": 0,
        "cardio_included": 0,
        "cardio_questions": 0,
    }
    assert result["can_import"] is True
    assert workout_list(client) == []  # The preview stores nothing.


def test_unresolved_names_block_and_confirmed_names_are_remembered(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    text = f"12.12\nBench pres 80x8\n{UNKNOWN_NAME}: 20x10"
    result = preview(client, text)
    found = names(result)
    uncertain = found["Bench pres"]
    assert (uncertain["match"], uncertain["resolved"]) == ("uncertain", False)
    assert uncertain["candidates"][0]["name"] == BENCH
    assert len(uncertain["candidates"]) <= 3
    assert (found[UNKNOWN_NAME]["match"], found[UNKNOWN_NAME]["candidates"]) == (
        "unrecognized",
        [],
    )
    assert (result["can_import"], result["summary"]["unresolved_names"]) == (False, 2)

    exercises_before = client.get(f"{API}/exercises", params={"limit": 200}).json()
    refused = client.post(f"{API}/notebook/import", json=body(text))
    assert (refused.status_code, refused.json()["detail"]) == (422, notebook.NOT_IMPORTABLE)
    assert workout_list(client) == []
    assert client.get(f"{API}/exercises", params={"limit": 200}).json() == exercises_before

    choices = [
        {"name": "Bench pres", "exercise_id": catalog_ids[BENCH], "remember": True},
        {"name": UNKNOWN_NAME, "new": True},
    ]
    imported = run_import(client, text, names=choices)
    assert (imported["workouts"], imported["new_exercises"], imported["remembered_names"]) == (
        1,
        1,
        1,
    )
    [request] = client.get(f"{API}/exercise-requests").json()
    assert request["original_name"] == UNKNOWN_NAME
    workout = read_workout(client, imported["workout_ids"][0])
    assert workout["status"] == "completed"
    assert [entry["original_name"] for entry in workout["exercises"]] == [
        "Bench pres",
        UNKNOWN_NAME,
    ]
    assert workout["exercises"][0]["exercise_id"] == catalog_ids[BENCH]
    assert workout["exercises"][1]["exercise_id"] == request["exercise_id"]

    # The next paste recognizes both names, and the same workout is a duplicate.
    again = preview(client, text)
    found = names(again)
    assert found["Bench pres"]["match"] == "personal_alias"
    assert found["Bench pres"]["exercise_id"] == catalog_ids[BENCH]
    assert found[UNKNOWN_NAME]["match"] == "catalog"
    [workout] = again["workouts"]
    assert (workout["duplicate"], workout["include"]) == ("existing", False)
    assert again["can_import"] is False


def test_a_name_is_not_remembered_without_remember(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    text = "12.12\nBench pres 80x8"
    choice = [{"name": "Bench pres", "exercise_id": catalog_ids[BENCH]}]
    assert run_import(client, text, names=choice)["remembered_names"] == 0
    assert names(preview(client, text))["Bench pres"]["match"] == "uncertain"


def test_a_remembered_name_can_point_elsewhere_and_is_only_the_owners_choice(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    text = "12.12\nSynthetic press 80x8"
    first = [{"name": "Synthetic press", "exercise_id": catalog_ids[BENCH], "remember": True}]
    run_import(client, text, names=first)
    target = catalog_ids["Smith Machine Bench Press"]
    second = [{"name": "Synthetic press", "exercise_id": target, "remember": True}]
    result = run_import(client, "13.12\nSynthetic press 80x8", names=second)
    assert result["remembered_names"] == 1
    found = names(preview(client, "14.12\nSynthetic press 80x8"))["Synthetic press"]
    assert (found["match"], found["exercise_id"]) == ("personal_alias", target)


def test_supersets_drop_sets_and_marks_are_stored(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    text = (
        "15.12\n"
        "Lat pulldown dropset: 60x10, 50x8(X)\n"
        "Super seria {\n"
        "Triceps pushdown 30x12(!)\n"
        "DB lateral raise 10x15 r2 (BARK!) }\n"
        "Rower 20 min\n"
    )
    result = preview(client, text)
    [workout] = result["workouts"]
    assert workout["issues"] == []
    assert [entry["text"] for entry in result["cardio"]] == ["Rower 20 min"]
    imported = run_import(client, text)
    stored = read_workout(client, imported["workout_ids"][0])
    pulldown, pushdown, raise_ = stored["exercises"]
    assert pulldown["original_name"] == "Lat pulldown dropset"
    assert pulldown["exercise_id"] == catalog_ids["Lat Pulldown"]
    assert sets_of(pulldown) == [(60, 10, None, "working"), (50, 8, 0, "drop")]
    assert pulldown["sets"][1]["muscular_failure"] is True
    assert pulldown["notes"] is None
    assert pushdown["notes"] == "Superset 1 with Dumbbell Lateral Raise"
    assert raise_["notes"] == "Superset 1 with Cable Triceps Pushdown"
    assert sets_of(pushdown) == [(30, 12, 1, "working")]
    assert sets_of(raise_) == [(10, 15, 2, "working")]
    assert raise_["sets"][0]["notes"] == "BARK!"
    assert raise_["loading_convention"] == "per_hand"


def test_assistance_comes_from_the_catalog_and_a_name_line_takes_the_next_sets(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    text = "16.12\nBench press 80x5\nAssissted pull up\n+14 x 8, 9"
    result = preview(
        client,
        text,
        names=[{"name": "Assissted pull up", "exercise_id": catalog_ids["Assisted Pull-Up"]}],
    )
    bench, pull_up = result["workouts"][0]["exercises"]
    assert [item["weight_kg"] for item in bench["sets"]] == [80]
    assert pull_up["loading_convention"] == "assistance"
    assert [(item["weight_kg"], item["repetitions"]) for item in pull_up["sets"]] == [
        (14, 8),
        (14, 9),
    ]


def created(client: TestClient, path: str, payload: dict) -> dict:
    response = client.post(f"{API}{path}", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def bench_session(
    client: TestClient, bench_id: str, day: str, equipment_id: str, loading: str = "total"
) -> None:
    created(
        client,
        "/workouts",
        {
            "title": "Synthetic history",
            "performed_on": day,
            "status": "completed",
            "exercises": [
                {
                    "exercise_id": bench_id,
                    "equipment_id": equipment_id,
                    "loading_convention": loading,
                    "execution": "bilateral",
                    "sets": [
                        {
                            "set_type": "working",
                            "status": "completed",
                            "weight_kg": 50,
                            "repetitions": 5,
                        }
                    ],
                }
            ],
        },
    )


def test_equipment_is_suggested_only_at_the_gym_on_the_date_line(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    north = created(
        client,
        "/equipment",
        {
            "name": "Synthetic north bench",
            "gym_name": "Synthetic North",
            "loading_convention": "per_side",
        },
    )
    loose = created(client, "/equipment", {"name": "Synthetic travel bench"})
    bench_session(client, catalog_ids[BENCH], "2026-11-01", north["id"], "per_side")
    bench_session(client, catalog_ids[BENCH], "2026-11-02", loose["id"])
    text = (
        "05.12 Synthetic North\nBench press 80x5\n"
        "06.12\nBench press 80x5\n"
        "07.12 Synthetic South\nBench press 80x5\n"
    )
    result = preview(client, text)
    groups = {item["gym"]: item for item in result["equipment"]}
    assert groups["Synthetic North"]["equipment_id"] == north["id"]
    assert groups["Synthetic North"]["loading_convention"] == "per_side"
    # Without a gym name nothing is suggested, although the travel bench was used last.
    assert groups[None]["equipment_id"] is None
    assert groups[None]["loading_convention"] == "total"  # The exercise's convention.
    assert groups["Synthetic South"]["equipment_id"] is None
    assert all(group["suggested"] for group in groups.values())

    choices = [
        {"name": "Bench press", "gym": "Synthetic North", "equipment_id": None},
        {"name": "Bench press", "loading_convention": "bodyweight"},
    ]
    result = preview(client, text, equipment=choices)
    groups = {item["gym"]: item for item in result["equipment"]}
    assert (groups["Synthetic North"]["equipment_id"], groups["Synthetic North"]["suggested"]) == (
        None,
        False,
    )
    assert groups["Synthetic North"]["loading_convention"] == "total"
    second = result["workouts"][1]["exercises"][0]
    assert second["loading_convention"] == "bodyweight"
    assert [issue["code"] for issue in second["issues"]] == ["weight_for_bodyweight"]
    assert second["sets"] == []
    assert result["can_import"] is False

    chosen = [choices[0], {"name": "Bench press", "equipment_id": loose["id"]}]
    stored = run_import(client, text, equipment=chosen)
    entries = [
        read_workout(client, workout_id)["exercises"][0] for workout_id in stored["workout_ids"]
    ]
    assert [entry["equipment_id"] for entry in entries] == [None, loose["id"], None]


def test_duplicates_within_the_paste_are_left_out_unless_included(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    text = "10.12\nBench press 80x8 r2\n\n10.12\nBench press 80x8 (felt easy)\n"
    result = preview(client, text)
    assert [(item["duplicate"], item["include"]) for item in result["workouts"]] == [
        (None, True),
        ("paste", False),
    ]
    assert result["summary"]["included"] == 1
    included = preview(client, text, workouts=[{"index": 1, "include": True}])
    assert [item["include"] for item in included["workouts"]] == [True, True]
    assert run_import(client, text)["workouts"] == 1
    assert len(workout_list(client)) == 1


def test_dates_titles_and_years_can_be_changed_in_the_preview(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    text = "25.12 Synthetic gym\nBench press 80x5"
    result = preview(client, text)
    assert [issue["code"] for issue in result["workouts"][0]["issues"]] == ["future_date"]
    assert result["can_import"] is False

    changed = [{"index": 0, "performed_on": "2026-12-15", "title": "Synthetic push day"}]
    result = preview(client, text, workouts=changed)
    [workout] = result["workouts"]
    assert (workout["written_on"], workout["performed_on"], workout["issues"]) == (
        "2026-12-25",
        "2026-12-15",
        [],
    )
    assert (workout["title"], workout["default_title"]) == ("Synthetic push day", "Synthetic gym")
    assert result["can_import"] is True

    future = preview(client, text, workouts=[{"index": 0, "performed_on": "2026-12-21"}])
    assert [issue["code"] for issue in future["workouts"][0]["issues"]] == ["future_date"]

    rollover = preview(client, "28.12\nBench press 80x5\n03.01\nBench press 82.5x5", year=2025)
    assert [item["performed_on"] for item in rollover["workouts"]] == ["2025-12-28", "2026-01-03"]
    assert [issue["code"] for issue in rollover["workouts"][1]["issues"]] == ["year_rollover"]
    assert rollover["summary"]["warnings"] == 1
    assert rollover["can_import"] is True

    stored = run_import(client, text, workouts=changed)
    workout = read_workout(client, stored["workout_ids"][0])
    assert (workout["title"], workout["performed_on"]) == ("Synthetic push day", "2026-12-15")


def test_errors_block_only_included_workouts(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    text = "10.12\nBench press 80x8(3)(!)\n11.12\nBench press 80x8"
    result = preview(client, text)
    assert result["summary"]["errors"] == 1
    assert result["can_import"] is False
    excluded = [{"index": 0, "include": False}]
    result = preview(client, text, workouts=excluded)
    assert (result["summary"]["errors"], result["can_import"]) == (0, True)
    assert run_import(client, text, workouts=excluded)["skipped"] == 1

    outside = preview(client, "Bench press 80x8\n12.12\nBench press 80x8")
    assert [issue["code"] for issue in outside["issues"]] == ["exercise_before_date"]
    assert outside["can_import"] is False


def test_an_import_that_fails_midway_writes_nothing(
    client: TestClient, catalog_ids: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    text = f"10.12\nBench pres 80x8\n{UNKNOWN_NAME} 20x10\n11.12\nBench press 80x8"
    choices = [
        {"name": "Bench pres", "exercise_id": catalog_ids[BENCH], "remember": True},
        {"name": UNKNOWN_NAME, "new": True},
    ]
    original = notebook.workouts.create_workout
    calls = []

    def failing(*args: object, **kwargs: object) -> object:
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError("Synthetic write failure")
        return original(*args, **kwargs)

    monkeypatch.setattr(notebook.workouts, "create_workout", failing)
    with pytest.raises(RuntimeError, match="Synthetic write failure"):
        client.post(f"{API}/notebook/import", json=body(text, names=choices))
    monkeypatch.undo()

    assert workout_list(client) == []
    assert client.get(f"{API}/exercise-requests").json() == []
    found = names(preview(client, text))
    assert (found["Bench pres"]["match"], found[UNKNOWN_NAME]["match"]) == (
        "uncertain",
        "unrecognized",
    )


@pytest.mark.parametrize(
    ("changes", "status"),
    [
        (
            {
                "names": [
                    {"name": "Bench press", "exercise_id": "00000000-0000-4000-8000-0000000000ff"}
                ]
            },
            404,
        ),
        ({"names": [{"name": "Bench press", "new": True}]}, 422),
        (
            {
                "names": [
                    {
                        "name": UNKNOWN_NAME,
                        "new": True,
                        "exercise_id": "00000000-0000-4000-8000-0000000000ff",
                    }
                ]
            },
            422,
        ),
        (
            {
                "equipment": [
                    {"name": "Bench press", "equipment_id": "00000000-0000-4000-8000-0000000000ff"}
                ]
            },
            404,
        ),
        ({"year": 1800}, 422),
        ({"today": "20.12.2026"}, 422),
        ({"workouts": [{"index": -1}]}, 422),
        ({"surprise": True}, 422),
    ],
)
def test_invalid_choices_are_refused(
    client: TestClient, catalog_ids: dict[str, str], changes: dict, status: int
) -> None:
    payload = body("10.12\nBench press 80x8") | changes
    for path in ("preview", "import"):
        assert client.post(f"{API}/notebook/{path}", json=payload).status_code == status
    assert workout_list(client) == []


def test_weak_fuzzy_candidates_are_not_offered(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    found = names(preview(client, "12.12\nSynthetic pres 80x8\nBenchy 80x8"))
    # "Synthetic pres" resembles "press up" with a score of about 66: below the cutoff of 80.
    assert (found["Synthetic pres"]["match"], found["Synthetic pres"]["candidates"]) == (
        "unrecognized",
        [],
    )
    assert found["Benchy"]["match"] == "uncertain"
    assert found["Benchy"]["candidates"][0]["name"] == BENCH


def test_l_with_stroke_is_folded_in_names_and_remembered_names(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    text = "12.12\nŁydki synthetic 50x12\nLydki synthetic 50x10"
    result = preview(client, text)
    [name] = result["names"]
    assert (name["key"], name["exercises"]) == ("lydki synthetic", 2)
    calf = catalog_ids["Machine Standing Calf Raise"]
    choice = [{"name": "Łydki synthetic", "exercise_id": calf, "remember": True}]
    assert run_import(client, text, names=choice)["remembered_names"] == 1
    found = names(preview(client, "13.12\nLYDKI synthetic 50x12"))["LYDKI synthetic"]
    assert (found["match"], found["exercise_id"]) == ("personal_alias", calf)


def test_convention_errors_wait_for_the_name_to_be_resolved(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    text = f"12.12\n{UNKNOWN_NAME} 12, 10\n+14 x 8, 9"
    [exercise] = preview(client, text)["workouts"][0]["exercises"]
    assert exercise["issues"] == []
    chosen = [{"name": UNKNOWN_NAME, "exercise_id": catalog_ids["Pull-Up"]}]
    [exercise] = preview(client, text, names=chosen)["workouts"][0]["exercises"]
    assert exercise["loading_convention"] == "bodyweight"
    assert [issue["code"] for issue in exercise["issues"]] == ["plus_requires_assistance"]
    new = preview(client, text, names=[{"name": UNKNOWN_NAME, "new": True}])
    codes = [issue["code"] for issue in new["workouts"][0]["exercises"][0]["issues"]]
    assert codes == [
        "weight_without_repetitions",
        "weight_without_repetitions",
        "plus_requires_assistance",
    ]


def test_a_different_workout_on_a_stored_date_is_marked(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    run_import(client, "10.12\nBench press 80x8")
    result = preview(client, "10.12\nBench press 80x8\n10.12\nBench press 85x5\n11.12\nSquat 100x5")
    marks = [(w["duplicate"], w["same_date"], w["include"]) for w in result["workouts"]]
    assert marks == [("existing", 0, False), (None, 1, True), (None, 0, True)]
    assert result["summary"]["same_date"] == 1


def test_imported_workouts_have_a_dated_title_and_a_provenance_note(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    stored = run_import(client, "12.12\nBench press 80x8\n13.12 Synthetic gym\nBench press 80x8")
    first, second = (read_workout(client, item) for item in stored["workout_ids"])
    assert (first["title"], first["notes"]) == ("Notebook workout 12.12.2026", notebook.IMPORT_NOTE)
    assert (second["title"], second["notes"]) == ("Synthetic gym", notebook.IMPORT_NOTE)


def test_a_refused_import_says_why(
    client: TestClient, catalog_ids: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    text = "10.12\nBench press 80x8"
    excluded = body(text, workouts=[{"index": 0, "include": False}])
    refused = client.post(f"{API}/notebook/import", json=excluded)
    assert (refused.status_code, refused.json()["detail"]) == (422, notebook.NOTHING_INCLUDED)

    # A workout the preview allowed but the stored model refuses names its date and the field.
    monkeypatch.setattr(notebook, "IMPORT_NOTE", "n" * 5000)
    refused = client.post(f"{API}/notebook/import", json=body(text))
    assert refused.status_code == 422
    detail = refused.json()["detail"]
    assert detail.startswith("The workout of 2026-12-10 (line 1) cannot be saved: notes:")
    assert workout_list(client) == []


def test_a_merge_moves_remembered_names_to_the_target(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    pending = created(client, "/exercise-requests", {"name": "Synthetic Zorb Press"})
    text = "10.12\nZorb thing 80x8"
    choice = [{"name": "Zorb thing", "exercise_id": pending["id"], "remember": True}]
    run_import(client, text, names=choice)
    merged = client.post(
        f"{API}/exercises/{pending['id']}/merge", json={"target_id": catalog_ids[BENCH]}
    )
    assert merged.status_code == 200
    found = names(preview(client, "11.12\nZorb thing 80x8"))["Zorb thing"]
    assert (found["match"], found["exercise_id"]) == ("personal_alias", catalog_ids[BENCH])


def test_the_readiness_line_is_shown_and_stored(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    text = (
        "10.12\nsen 7.5, energia 3, zakwasy 2\nBench press 80x8\n11.12\nenergy 4\nBench press 80x7"
    )
    result = preview(client, f"{text}\n12.12\nBench press 80x6")
    empty = dict.fromkeys(("sleep_hours", "energy", "mood", "soreness", "discomfort"))
    full = empty | {"sleep_hours": 7.5, "energy": 3, "soreness": 2}
    expected = [full, empty | {"energy": 4}, None]
    assert [workout["readiness"] for workout in result["workouts"]] == expected
    assert result["can_import"] is True
    imported = run_import(client, f"{text}\n12.12\nBench press 80x6")
    stored = [read_workout(client, item)["readiness"] for item in imported["workout_ids"]]
    assert stored == expected


def test_a_wrong_readiness_value_blocks_only_its_included_workout(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    text = "10.12\nsen 7, energia 9\nBench press 80x8\n11.12\nBench press 80x7"
    result = preview(client, text)
    first, second = result["workouts"]
    # What could be read is shown beside the problem.
    assert (first["readiness"]["sleep_hours"], first["readiness"]["energy"]) == (7, None)
    assert [(item["code"], item["token"], item["line"]) for item in first["issues"]] == [
        ("invalid_energy", "energia 9", 2)
    ]
    assert (second["issues"], result["summary"]["errors"], result["can_import"]) == ([], 1, False)
    refused = client.post(f"{API}/notebook/import", json=body(text))
    assert (refused.status_code, workout_list(client)) == (422, [])
    without = [{"index": 0, "include": False}]
    assert run_import(client, text, workouts=without)["workouts"] == 1


def test_a_readiness_line_does_not_hide_a_duplicate(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    run_import(client, "10.12\nBench press 80x8")
    [again] = preview(client, "10.12\nsen 7\nBench press 80x8")["workouts"]
    assert (again["duplicate"], again["include"]) == ("existing", False)


def test_the_import_counts_its_working_sets_without_rir(
    client: TestClient, catalog_ids: dict[str, str]
) -> None:
    text = (
        "10.12\nBench press 80x8, 8(!), 7(X), 80x6 r0\nLat pulldown dropset 60x10, 50x8, 40x8\n"
        "11.12\nBench press 80x7(2)"
    )
    # Drop sets are no working sets, and a workout that is left out does not count.
    left_out = [{"index": 1, "include": False}]
    assert run_import(client, text, workouts=left_out)["working_sets_without_rir"] == 2
    assert run_import(client, "11.12\nBench press 80x7(2)")["working_sets_without_rir"] == 2
    assert run_import(client, "12.12\nBench press 80x7 r2")["working_sets_without_rir"] == 0


@pytest.mark.parametrize(
    ("text", "year", "today", "offered"),
    [
        # Notes of December, typed in January with the year of today.
        ("28.12\nBench press 80x5", 2027, "2027-01-02", 2026),
        ("28.12\nBench press 80x5\n01.01\nBench press 80x6", 2027, "2027-01-02", 2026),
        ("30.12\nPool 600m 25 min", 2027, "2027-01-02", 2026),
        # Today is not after today, and nothing is wrong with these.
        ("02.01\nBench press 80x5", 2027, "2027-01-02", None),
        ("28.12\nBench press 80x5", 2026, "2027-01-02", None),
        # A year of its own stays as written.
        ("28.12.2027\nBench press 80x5", 2027, "2027-01-02", None),
        # After today in both years.
        ("28.12\nBench press 80x5", 2029, "2027-01-02", None),
        # The year before has no such day.
        ("29.02\nBench press 80x5", 2028, "2028-01-15", None),
        ("28.12\nBench press 80x5", 1900, "1900-01-02", None),
    ],
)
def test_the_year_before_is_offered_only_when_it_helps(
    client: TestClient, catalog_ids: dict, text: str, year: int, today: str, offered: int | None
) -> None:
    found = preview(client, text, year=year, today=today)
    assert found["suggested_year"] == offered
    if offered is None:
        return
    # It is only an offer: the dates stay as read and block the import until the year is changed.
    assert found["can_import"] is False
    days = [item["performed_on"] for item in found["workouts"] + found["cardio"]]
    assert days[0].startswith(str(year))
    again = preview(client, text, year=offered, today=today)
    assert again["suggested_year"] is None
    days = [item["performed_on"] for item in again["workouts"] + again["cardio"]]
    assert max(days) <= today
    assert again["can_import"] is True


def test_no_year_is_offered_for_a_date_that_was_corrected(
    client: TestClient, catalog_ids: dict
) -> None:
    january = {"year": 2027, "today": "2027-01-02"}
    fixed = [{"index": 0, "performed_on": "2026-12-28"}]
    found = preview(client, "28.12\nBench press 80x5", workouts=fixed, **january)
    assert (found["suggested_year"], found["can_import"]) == (None, True)
    found = preview(client, "30.12\nPool 600m 25 min", cardio=fixed, **january)
    assert (found["suggested_year"], found["can_import"]) == (None, True)
