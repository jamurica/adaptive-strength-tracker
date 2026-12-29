"""Cardio: the entries, the weeks, the best ones, the owner and the notebook import (synthetic)."""

from collections.abc import Callable

import pytest
from ast_app.config import Settings
from fastapi.testclient import TestClient
from test_data_file import fill, pages, seeded

API = "/api/v1"
URL = f"{API}/cardio"
TODAY = "2026-12-20"


def add(
    client: TestClient, day: str, kind: str, duration: int | None, distance: int | None
) -> dict:
    payload = {"performed_on": day, "kind": kind, "duration_s": duration, "distance_m": distance}
    response = client.post(URL, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def summary(client: TestClient, **options: str) -> dict:
    response = client.get(f"{URL}/summary", params={"as_of": TODAY} | options)
    assert response.status_code == 200, response.text
    return response.json()


def test_an_entry_is_added_changed_and_deleted(client: TestClient) -> None:
    swim = add(client, "2026-12-01", "pool", 1500, 600)
    assert swim["pace"] == {"value": 250, "unit": "per_100_m"}
    assert (swim["notes"], swim["original_text"]) == (None, None)
    ride = add(client, "2026-12-03", "bike", 3600, None)
    assert ride["pace"] is None
    assert [item["id"] for item in client.get(URL).json()] == [ride["id"], swim["id"]]
    changed = {"performed_on": "2026-12-04", "kind": "bike", "distance_m": 20000, "notes": "Wind"}
    result = client.put(f"{URL}/{ride['id']}", json=changed)
    assert result.status_code == 200
    assert (result.json()["duration_s"], result.json()["notes"]) == (None, "Wind")
    assert client.delete(f"{URL}/{swim['id']}").status_code == 204
    assert client.get(URL).json() == [result.json()]


@pytest.mark.parametrize(
    "change",
    [
        {"duration_s": None, "distance_m": None},
        {"duration_s": 0},
        {"duration_s": 86_401},
        {"distance_m": 1_000_001},
        {"distance_m": 1.5},
        {"kind": "chess"},
        {"performed_on": "2026-13-01"},
        {"pace": 3},
    ],
)
def test_a_wrong_entry_is_refused(client: TestClient, change: dict) -> None:
    payload = {"performed_on": "2026-12-01", "kind": "run", "duration_s": 60, "distance_m": 100}
    assert client.post(URL, json=payload | change).status_code == 422
    assert client.get(URL).json() == []


def test_the_weeks_add_up_and_count_what_they_cannot_add(client: TestClient) -> None:
    add(client, "2026-12-14", "pool", 1500, 600)
    add(client, "2026-12-20", "run", 1800, None)
    add(client, "2026-12-13", "run", None, 5000)
    # Outside the 12 weeks, and after today.
    add(client, "2026-09-27", "run", 1800, 5000)
    add(client, "2026-12-21", "run", 1800, 5000)
    weeks = summary(client)["weeks"]
    assert [week["week_start"] for week in weeks][::11] == ["2026-09-28", "2026-12-14"]
    assert len(weeks) == 12
    assert weeks[-1] == {
        "week_start": "2026-12-14",
        "entries": 2,
        "duration_s": 3300,
        "distance_m": 600,
        "without_duration": 0,
        "without_distance": 1,
    }
    assert (weeks[-2]["duration_s"], weeks[-2]["without_duration"]) == (0, 1)
    assert all(week["entries"] == 0 for week in weeks[:-2])
    assert summary(client, kind="pool")["weeks"][-1]["entries"] == 1
    assert client.get(f"{URL}/summary?as_of=0001-01-05").status_code == 422


def test_the_longest_and_the_fastest_entry_of_each_kind(client: TestClient) -> None:
    long_run = add(client, "2026-12-01", "run", 3600, 10000)
    fast_run = add(client, "2026-12-02", "run", 1500, 5000)
    add(client, "2026-12-03", "run", 1500, 5000)  # As fast, but later.
    add(client, "2026-12-04", "run", 9000, None)
    long_ride = add(client, "2026-12-05", "bike", 5400, None)
    add(client, "2026-12-06", "bike", 3600, None)
    bests = {item["kind"]: item for item in summary(client, kind="bike")["bests"]}
    assert list(bests) == ["run", "bike"]
    assert bests["run"]["longest"]["id"] == long_run["id"]
    assert bests["run"]["fastest"]["id"] == fast_run["id"]
    assert (bests["run"]["entries"], bests["run"]["longest_by"]) == (4, "distance")
    assert bests["bike"]["longest"]["id"] == long_ride["id"]
    assert (bests["bike"]["longest_by"], bests["bike"]["fastest"]) == ("duration", None)


def test_another_owner_sees_and_changes_nothing(
    client: TestClient, other_client: TestClient
) -> None:
    mine = add(client, "2026-12-01", "pool", 1500, 600)
    assert other_client.get(URL).json() == []
    assert summary(other_client)["bests"] == []
    assert (
        other_client.get(f"{API}/dashboard?as_of={TODAY}").json()["weekly_activity"][-3]["cardio"]
        == 0
    )
    changed = {"performed_on": "2026-12-01", "kind": "run", "duration_s": 60}
    assert other_client.put(f"{URL}/{mine['id']}", json=changed).status_code == 404
    assert other_client.delete(f"{URL}/{mine['id']}").status_code == 404
    # The import of the same line is a new entry for them, not one that is stored already.
    page = {"text": "1.12\nBasen 600m 25 min", "year": 2026, "today": TODAY}
    [entry] = other_client.post(f"{API}/notebook/preview", json=page).json()["cardio"]
    assert (entry["duplicate"], entry["include"]) == (None, True)
    assert client.get(URL).json() == [mine]


def test_cardio_changes_nothing_but_the_activity(settings: Settings, client: TestClient) -> None:
    """Every page of the strength side, before and after cardio on many days (DECISIONS 118)."""
    seeded(settings)
    fill(client)
    for entry in client.get(URL).json():
        client.delete(f"{URL}/{entry['id']}")
    extra = [
        f"{API}/data-progress",
        f"{API}/plans/progress",
        f"{API}/transfer/workouts.csv",
        f"{API}/settings/profiles/strength/preview",
    ]

    def everything() -> dict:
        result = pages(client) | {path: client.get(path).text for path in extra}
        for path in [path for path in result if path.startswith("/cardio")]:
            del result[path]
        return result

    before = everything()
    for day in range(1, 31):
        add(client, f"2026-11-{day:02}", "run", 7200, 20000)
        add(client, f"2026-10-{day:02}", "pool", 3600, None)
    after = everything()
    dashboard = "/dashboard?as_of=2026-11-30"
    weeks = after[dashboard]["weekly_activity"]
    assert sum(week.pop("cardio") for week in weeks) > 40
    assert sum(week.pop("cardio_distance_m") for week in weeks) == 600_000
    assert sum(week.pop("cardio_duration_s") for week in weeks) > 200_000
    for week in before[dashboard]["weekly_activity"]:
        assert (week.pop("cardio"), week.pop("cardio_duration_s")) == (0, 0)
        assert week.pop("cardio_distance_m") == 0
    assert after == before


# The notebook import.

NOTES = """14.12
Barbell Bench Press 80x8, 80x8
Bieżnia 1.5 km 8:15 min
15.12
Basen 800m x30 min
"""


@pytest.fixture
def library(client: TestClient, run_seed: Callable[[], int]) -> TestClient:
    assert run_seed() > 0
    return client


def body(text: str = NOTES, **choices: object) -> dict:
    return {"text": text, "year": 2026, "today": TODAY, **choices}


def preview(client: TestClient, text: str = NOTES, **choices: object) -> dict:
    response = client.post(f"{API}/notebook/preview", json=body(text, **choices))
    assert response.status_code == 200, response.text
    return response.json()


def run_import(client: TestClient, text: str = NOTES, **choices: object) -> dict:
    response = client.post(f"{API}/notebook/import", json=body(text, **choices))
    assert response.status_code == 201, response.text
    return response.json()


def test_the_preview_shows_and_the_import_stores_what_was_read(library: TestClient) -> None:
    result = preview(library)
    treadmill, pool = result["cardio"]
    assert (treadmill["performed_on"], treadmill["kind"]) == ("2026-12-14", "treadmill")
    assert (treadmill["duration_s"], treadmill["distance_m"]) == (495, 1500)
    assert treadmill["pace"] == {"value": 330, "unit": "per_km"}
    assert (pool["performed_on"], pool["pace"]["value"]) == ("2026-12-15", 225)
    # The day with only cardio is no workout.
    assert [item["performed_on"] for item in result["workouts"]] == ["2026-12-14"]
    assert result["can_import"] is True
    assert library.get(URL).json() == []
    done = run_import(library)
    assert (done["workouts"], done["cardio"], done["cardio_skipped"]) == (1, 2, 0)
    stored = library.get(URL).json()
    assert [(item["kind"], item["original_text"]) for item in stored] == [
        ("pool", "Basen 800m x30 min"),
        ("treadmill", "Bieżnia 1.5 km 8:15 min"),
    ]


def test_the_same_notes_again_double_nothing(library: TestClient) -> None:
    run_import(library)
    [entry] = [item for item in library.get(URL).json() if item["kind"] == "pool"]
    # Corrected here since, and still the same line.
    corrected = {"performed_on": "2026-12-15", "kind": "pool", "duration_s": 1700}
    library.put(f"{URL}/{entry['id']}", json=corrected)
    again = preview(library)
    assert [(item["duplicate"], item["include"]) for item in again["cardio"]] == [
        ("existing", False)
    ] * 2
    assert again["can_import"] is False
    refused = library.post(f"{API}/notebook/import", json=body())
    assert refused.status_code == 422 and "Nothing is included" in refused.json()["detail"]
    assert len(library.get(URL).json()) == 2


def test_only_the_cardio_is_added_to_a_day_that_is_stored(library: TestClient) -> None:
    run_import(library, "14.12\nBarbell Bench Press 80x8, 80x8\n")
    [workout] = library.get(f"{API}/workouts").json()
    before = library.get(f"{API}/workouts/{workout['id']}").json()
    result = preview(library)
    assert [item["duplicate"] for item in result["workouts"]] == ["existing"]
    assert [item["include"] for item in result["cardio"]] == [True, True]
    assert result["can_import"] is True
    done = run_import(library)
    assert (done["workouts"], done["cardio"]) == (0, 2)
    assert library.get(f"{API}/workouts").json() == [workout]
    assert library.get(f"{API}/workouts/{workout['id']}").json() == before


def test_equal_lines_of_a_day_are_two_entries_and_a_day_pasted_twice_is_not(
    library: TestClient,
) -> None:
    day = "15.12\nBasen 400m 20 min\nBasen 400m 20 min\n"
    assert [item["duplicate"] for item in preview(library, day)["cardio"]] == [None, None]
    twice = [item["duplicate"] for item in preview(library, day + day)["cardio"]]
    assert twice == [None, None, "paste", "paste"]
    run_import(library, "15.12\nBasen 400m 20 min\n")
    # One is stored, so one of the two is new.
    assert [item["duplicate"] for item in preview(library, day)["cardio"]] == ["existing", None]


def test_an_entry_typed_before_is_recognized_by_its_values(library: TestClient) -> None:
    add(library, "2026-12-15", "pool", 1800, 800)
    assert [item["duplicate"] for item in preview(library)["cardio"]] == [None, "existing"]


def test_a_question_waits_for_an_answer_or_the_tick(library: TestClient) -> None:
    text = "15.12\nRower 20 km 1:20\n"
    [entry] = preview(library, text)["cardio"]
    assert (entry["question"], entry["pace"]) == ("time_without_unit", None)
    assert [item["pace"]["value"] for item in entry["readings"]] == [900, 15]
    assert library.post(f"{API}/notebook/import", json=body(text)).status_code == 422
    left_out = preview(library, text, cardio=[{"index": 0, "include": False}])
    assert left_out["summary"]["cardio_questions"] == 0
    answer = [{"index": 0, "duration_s": 4800, "distance_m": 20000}]
    answered = preview(library, text, cardio=answer)
    assert (answered["cardio"][0]["question"], answered["can_import"]) == (None, True)
    run_import(library, text, cardio=answer)
    [stored] = library.get(URL).json()
    assert (stored["duration_s"], stored["pace"]["value"]) == (4800, 15)
    # The answer is known the next time by the line.
    assert preview(library, text)["cardio"][0]["duplicate"] == "existing"


@pytest.mark.parametrize(
    ("line", "choice", "question"),
    [
        ("Basen, rower 30 min", {"kind": "pool"}, None),
        ("Basen, rower 30 min", {"duration_s": 1800}, "kind_unclear"),
        ("Bieg 5 km 30 min 5:20/km", {"kind": "run"}, "pace_differs"),
        ("Bieg 5 km 30 min 5:20/km", {"duration_s": 1800, "distance_m": 5000}, None),
        ("Bieg 5 km 5 min", {"kind": "bike"}, None),
        ("Bieg 5 km 5 min", {"kind": "pool"}, "unlikely_speed"),
        ("Bieg 5 km 30 min", {"duration_s": None, "distance_m": None}, "no_values"),
        ("Bieg 5 km 30 min", {"distance_m": 4900}, None),
    ],
)
def test_what_an_answer_settles(
    library: TestClient, line: str, choice: dict, question: str | None
) -> None:
    [entry] = preview(library, f"15.12\n{line}\n", cardio=[{"index": 0} | choice])["cardio"]
    assert entry["question"] == question


def test_a_wrong_or_future_date_is_corrected_for_the_entry(library: TestClient) -> None:
    text = "31.02\nBasen 400m 20 min\n24.12\nRower 20 min\n"
    result = preview(library, text)
    assert [[issue["code"] for issue in item["issues"]] for item in result["cardio"]] == [
        ["invalid_date"],
        ["future_date"],
    ]
    assert (result["issues"], result["can_import"]) == ([], False)
    dates = [{"index": 0, "performed_on": "2026-03-01"}, {"index": 1, "include": False}]
    assert preview(library, text, cardio=dates)["can_import"] is True
    # A date corrected for a workout holds for the cardio of its day.
    moved = preview(library, workouts=[{"index": 0, "performed_on": "2026-12-13"}])
    assert [item["performed_on"] for item in moved["cardio"]] == ["2026-12-13", "2026-12-15"]


def test_a_failed_import_stores_no_cardio(library: TestClient, monkeypatch) -> None:
    def broken(*_args: object, **_options: object) -> int:
        raise RuntimeError("synthetic")

    monkeypatch.setattr("ast_app.notebook.remember_names", broken)
    with pytest.raises(RuntimeError):
        library.post(f"{API}/notebook/import", json=body())
    assert library.get(URL).json() == []
    assert library.get(f"{API}/workouts").json() == []
