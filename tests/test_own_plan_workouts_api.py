"""The place in an own plan through the API: counted workouts, what is next, and corrections.

Synthetic data only (DECISIONS 093). The rules themselves are tested in test_own_plan_order.py.
"""

from collections.abc import Callable
from datetime import date, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from test_own_plans_api import API, BENCH, CURL, PULL_UP, ROW, SQUAT, line, send, workout

CALF, LEG_PRESS = "Machine Standing Calf Raise", "Leg Press"
START = date(2026, 6, 1)


@pytest.fixture
def exercises(client: TestClient, run_seed: Callable[[], int]) -> dict[str, str]:
    assert run_seed() > 0
    found = client.get(f"{API}/exercises", params={"limit": 200}).json()
    return {item["canonical_name"]: item["id"] for item in found}


def plan(exercises: dict[str, str], **changes: object) -> dict:
    return {
        "name": "Synthetic plan",
        "activate": True,
        "order": ["A", "B", "C"],
        "modules": [
            {
                "label": "A",
                "name": "Bench day",
                "items": [line(exercises[BENCH], 3, "5-8"), line(exercises[ROW], 3, "8-12")],
            },
            {
                "label": "B",
                "name": "Leg day",
                "items": [
                    line(exercises[SQUAT], 3, "5-8"),
                    line(muscle="calves"),
                    line(muscle="abdominals"),
                ],
            },
            {"label": "C", "items": [line(exercises[PULL_UP]), line(exercises[CURL])]},
        ],
    } | changes


def done(client: TestClient, exercises: dict[str, str], day: int, *names: str) -> str:
    """A workout ``day`` days after the start, with three sets of each exercise."""
    loads = {exercises[name]: None if name == PULL_UP else 40.0 for name in names}
    return workout(client, (START + timedelta(days=day)).isoformat(), loads)["id"]


def progress(client: TestClient) -> dict:
    return send(client, "GET", "/plans/progress")


def test_there_is_no_place_without_a_plan(client: TestClient, exercises: dict[str, str]) -> None:
    assert client.get(f"{API}/plans/progress").json() is None
    off = send(client, "POST", "/plans", plan(exercises, activate=False))
    assert client.get(f"{API}/plans/progress").json() is None
    assert send(client, "GET", f"/plans/{off['id']}/progress")["next"] == "A"
    send(client, "GET", f"/plans/{uuid4()}/progress", None, 404)


def test_the_place_follows_the_workouts(client: TestClient, exercises: dict[str, str]) -> None:
    done(client, exercises, -7, SQUAT, CALF)
    saved = send(client, "POST", "/plans", plan(exercises))
    found = progress(client)
    assert (found["plan_id"], found["plan_name"]) == (saved["id"], "Synthetic plan")
    assert (found["next"], found["next_name"], found["next_place"]) == ("A", "Bench day", 0)
    assert (found["last"], found["skipped"]) == (None, [])
    # Leg day was trained before the plan, which counts for "last done" only.
    assert {item["label"]: item["last_done"] for item in found["modules"]} == {
        "A": None,
        "B": "2026-05-25",
        "C": None,
    }

    first = done(client, exercises, 0, BENCH, ROW)
    found = progress(client)
    assert (found["next"], found["last"]["workout_id"]) == ("B", first)
    assert (found["last"]["module"], found["last"]["module_name"]) == ("A", "Bench day")
    assert (found["last"]["trained"], found["last"]["lines"]) == (2, 2)
    assert {item["label"]: item["then"] for item in found["modules"]} == {
        "A": "B",
        "B": "C",
        "C": "A",
    }

    # C instead of B: the order goes on with A and says that B was skipped.
    done(client, exercises, 2, PULL_UP, CURL)
    found = progress(client)
    assert found["next"] == "A"
    assert found["skipped"] == [{"label": "B", "name": "Leg day", "last_done": "2026-05-25"}]


def test_imported_notes_count_and_say_what_they_were(
    client: TestClient, exercises: dict[str, str]
) -> None:
    done(client, exercises, 0, SQUAT, CALF)
    saved = send(client, "POST", "/plans", plan(exercises))
    text = f"""30.05
{LEG_PRESS} 100x8

03.06
{BENCH} 60x8
{ROW} 50x10

05.06
{SQUAT} 80x8
{CALF} 60x12"""
    # The first is from before the plan, so it is not one of its workouts.
    imported = send(
        client,
        "POST",
        "/notebook/import",
        {"text": text, "year": 2026, "today": "2026-06-10"},
    )
    asked = "&".join(f"workout={name}" for name in imported["workout_ids"])
    found = send(client, "GET", f"/plans/{saved['id']}/workouts?{asked}")
    assert [(item["performed_on"], item["module"], item["verdict"]) for item in found] == [
        ("2026-06-05", "B", "counted"),
        ("2026-06-03", "A", "counted"),
    ]
    assert progress(client)["next"] == "C"


def test_a_correction_moves_the_place_and_can_be_taken_back(
    client: TestClient, exercises: dict[str, str]
) -> None:
    saved = send(client, "POST", "/plans", plan(exercises))
    done(client, exercises, 0, BENCH, ROW)
    # One line of three is less than half.
    broken = done(client, exercises, 2, CALF)
    found = progress(client)
    assert (found["next"], found["not_counted"]["workout_id"]) == ("B", broken)
    assert (found["not_counted"]["verdict"], found["not_counted"]["module"]) == ("outside", "B")
    assert found["not_counted"]["missing"] == [
        {"exercise_name": SQUAT, "muscle": None},
        {"exercise_name": None, "muscle": "abdominals"},
    ]
    path = f"/plans/{saved['id']}/workouts/{broken}"
    counted = send(client, "PUT", path, {"module": "B"})
    assert (counted["verdict"], counted["decided_by"], counted["module"]) == (
        "counted",
        "owner",
        "B",
    )
    assert (progress(client)["next"], progress(client)["not_counted"]) == ("C", None)
    assert send(client, "PUT", path, {"module": None})["verdict"] == "outside"
    # The owner has said so, and is not asked again.
    assert (progress(client)["next"], progress(client)["not_counted"]) == ("B", None)
    assert send(client, "DELETE", path)["decided_by"] == "content"
    assert progress(client)["not_counted"]["workout_id"] == broken
    assert send(client, "DELETE", path)["decided_by"] == "content"
    send(client, "PUT", path, {"module": "D"}, 422)
    send(client, "PUT", path, {"module": "b"}, 422)


def test_a_pull_up_alone_is_not_the_day_with_the_row(
    client: TestClient, exercises: dict[str, str]
) -> None:
    """The row is similar to the pull-up, and the plan names the pull-up in another module."""
    modules = plan(exercises)["modules"]
    modules[2]["items"].append(line(muscle="abdominals"))
    saved = send(client, "POST", "/plans", plan(exercises, modules=modules))
    alone = done(client, exercises, 0, PULL_UP)
    found = progress(client)
    assert (found["next"], found["last"], found["question"]) == ("A", None, None)
    assert (found["not_counted"]["workout_id"], found["not_counted"]["module"]) == (alone, "C")
    assert (found["not_counted"]["trained"], found["not_counted"]["lines"]) == (1, 3)
    # Without the pull-up in the plan it is a similar exercise as before.
    modules[2]["items"].pop(0)
    changed = plan(exercises, modules=modules, revision=1)
    changed.pop("activate")
    send(client, "PUT", f"/plans/{saved['id']}", changed)
    done(client, exercises, 2, PULL_UP)
    assert progress(client)["last"]["module"] == "A"


def test_every_workout_that_is_asked_for_is_answered(
    client: TestClient, exercises: dict[str, str]
) -> None:
    """The result of an import asks for all its workouts, however many they are."""
    saved = send(client, "POST", "/plans", plan(exercises))
    days = [START + timedelta(days=day) for day in range(24)]
    text = "\n\n".join(f"{day:%d.%m}\n{BENCH} 60x8\n{ROW} 50x10" for day in days)
    body = {"text": text, "year": 2026, "today": "2026-06-30"}
    names = send(client, "POST", "/notebook/import", body)["workout_ids"]
    path = f"/plans/{saved['id']}/workouts"
    asked = "&".join(f"workout={name}" for name in names)
    assert {item["workout_id"] for item in send(client, "GET", f"{path}?{asked}")} == set(names)
    assert len(send(client, "GET", path)) == 20


def test_two_modules_that_fit_equally_are_a_question(
    client: TestClient, exercises: dict[str, str]
) -> None:
    same = [line(exercises[BENCH], 4, "4-6"), line(exercises[ROW])]
    modules = [
        {"label": "A", "items": same},
        {"label": "B", "items": [line(exercises[BENCH], 3, "10-15"), line(exercises[ROW])]},
    ]
    saved = send(client, "POST", "/plans", plan(exercises, order=["A", "B"], modules=modules))
    asked = done(client, exercises, 0, BENCH, ROW)
    found = progress(client)
    assert (found["next"], found["last"], found["question"]["workout_id"]) == ("A", None, asked)
    assert (found["question"]["choices"], found["question"]["module"]) == (["A", "B"], None)
    send(client, "PUT", f"/plans/{saved['id']}/workouts/{asked}", {"module": "A"})
    assert (progress(client)["next"], progress(client)["question"]) == ("B", None)


def test_the_workouts_of_a_plan_with_the_revision_of_their_time(
    client: TestClient, exercises: dict[str, str]
) -> None:
    before = done(client, exercises, -3, BENCH, ROW)
    saved = send(client, "POST", "/plans", plan(exercises))
    first = done(client, exercises, 0, BENCH, ROW)
    changed = plan(exercises, order=["A", "B"], revision=1)
    changed.pop("activate")
    send(client, "PUT", f"/plans/{saved['id']}", changed)
    second = done(client, exercises, 2, SQUAT, CALF)
    path = f"/plans/{saved['id']}/workouts"
    found = send(client, "GET", path)
    assert [(item["workout_id"], item["module"], item["revision"]) for item in found] == [
        (second, "B", 2),
        (first, "A", 1),
    ]
    assert send(client, "GET", f"{path}?limit=1") == found[:1]
    assert send(client, "GET", f"{path}?workout={first}&workout={before}") == found[1:]
    # From before the plan, a draft, and none at all.
    assert (
        "from before the plan"
        in send(client, "PUT", f"{path}/{before}", {"module": "A"}, 409)["detail"]
    )
    draft = workout(client, "2026-06-05", {exercises[BENCH]: 40}, status="draft")["id"]
    send(client, "PUT", f"{path}/{draft}", {"module": "A"}, 409)
    send(client, "PUT", f"{path}/{uuid4()}", {"module": "A"}, 404)
    # A deleted workout takes its correction with it.
    send(client, "PUT", f"{path}/{second}", {"module": None})
    send(client, "DELETE", f"/workouts/{second}")
    assert [item["workout_id"] for item in send(client, "GET", path)] == [first]
    assert progress(client)["next"] == "B"


def test_another_owner_never_reaches_a_plan_or_its_workouts(
    client: TestClient, other_client: TestClient, exercises: dict[str, str]
) -> None:
    mine = send(client, "POST", "/plans", plan(exercises))
    trained = done(client, exercises, 0, BENCH, ROW)
    theirs = send(other_client, "POST", "/plans", plan(exercises))
    foreign = done(other_client, exercises, 0, SQUAT, CALF)
    assert progress(other_client)["last"]["workout_id"] == foreign
    mark = {"module": "A"}
    for method, path, payload in (
        ("GET", f"/plans/{mine['id']}/progress", None),
        ("GET", f"/plans/{mine['id']}/workouts", None),
        ("PUT", f"/plans/{mine['id']}/workouts/{trained}", mark),
        ("PUT", f"/plans/{mine['id']}/workouts/{foreign}", mark),
        ("DELETE", f"/plans/{mine['id']}/workouts/{trained}", None),
        # An own plan does not open the workout of another owner either.
        ("PUT", f"/plans/{theirs['id']}/workouts/{trained}", mark),
        ("DELETE", f"/plans/{theirs['id']}/workouts/{trained}", None),
    ):
        send(other_client, method, path, payload, 404)
    assert send(other_client, "GET", f"/plans/{theirs['id']}/workouts?workout={trained}") == []
    assert progress(client)["last"]["workout_id"] == trained
