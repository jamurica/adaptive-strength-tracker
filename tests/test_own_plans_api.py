"""Own training plans through the API: revisions, switching on, owners, the file and a merge.

Synthetic data only (DECISIONS 093).
"""

from collections.abc import Callable
from copy import deepcopy
from datetime import date

import pytest
from ast_app import data_file
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.models import TrainingPlan, TrainingPlanItem, TrainingPlanRevision
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

API = "/api/v1"
BENCH, ROW, SQUAT = "Barbell Bench Press", "Seated Cable Row", "Barbell Back Squat"
CURL, PULL_UP = "Dumbbell Biceps Curl", "Pull-Up"


@pytest.fixture
def exercises(client: TestClient, run_seed: Callable[[], int]) -> dict[str, str]:
    assert run_seed() > 0
    found = client.get(f"{API}/exercises", params={"limit": 200}).json()
    return {item["canonical_name"]: item["id"] for item in found}


def line(exercise_id: str | None = None, sets: int | None = None, reps: str = "", **values) -> dict:
    low, high = (int(part) for part in reps.split("-")) if reps else (None, None)
    values = {"sets": sets, "rep_min": low, "rep_max": high} | values
    return values | ({"exercise_id": exercise_id} if exercise_id else {})


def three_days(exercises: dict[str, str], **changes: object) -> dict:
    return {
        "name": "Synthetic three days",
        "order": ["A", "B", "C"],
        "modules": [
            {
                "label": "A",
                "name": "Bench day",
                "items": [
                    line(exercises[BENCH], 4, "5-8", target_load_kg=100),
                    line(exercises[ROW], 3, "8-12"),
                    line(None, 3, "10-15", muscle="shoulders"),
                ],
            },
            {"label": "B", "name": "", "items": [line(exercises[SQUAT], 4, "5-8")]},
            {"label": "C", "items": [line(exercises[CURL], start_load_kg=14), line(muscle="back")]},
        ],
    } | changes


def send(client: TestClient, method: str, path: str, payload: object = None, code: int = 0) -> dict:
    response = client.request(method, f"{API}{path}", json=payload)
    expected = {code} if code else {200, 201, 204}
    assert response.status_code in expected, (path, response.text)
    return response.json() if response.content else {}


def workout(client: TestClient, day: str, names: dict[str, float | None], **values: object) -> dict:
    """A workout of three sets of eight for each exercise ID."""
    library = {
        item["id"]: item for item in client.get(f"{API}/exercises", params={"limit": 200}).json()
    }
    return send(
        client,
        "POST",
        "/workouts",
        {
            "title": "Synthetic workout",
            "performed_on": day,
            "status": "completed",
            "exercises": [
                {
                    "exercise_id": identity,
                    "loading_convention": library[identity]["loading_convention"],
                    "execution": library[identity]["execution"],
                    "sets": [
                        {
                            "set_type": "working",
                            "status": "completed",
                            "weight_kg": load,
                            "repetitions": 8,
                            "rir": 2,
                        }
                    ]
                    * 3,
                }
                for identity, load in names.items()
            ],
        }
        | values,
    )


def rows(settings: Settings, model: type, *order) -> list:
    engine = make_engine(settings)
    try:
        with Session(engine) as session:
            return list(session.scalars(select(model).order_by(*order)))
    finally:
        engine.dispose()


def test_a_plan_is_saved_with_what_it_leaves_open(
    client: TestClient, exercises: dict[str, str]
) -> None:
    plan = send(client, "POST", "/plans", three_days(exercises))
    assert (plan["name"], plan["revision"], plan["active"]) == ("Synthetic three days", 1, False)
    assert plan["order"] == ["A", "B", "C"]
    assert [(module["label"], module["name"]) for module in plan["modules"]] == [
        ("A", "Bench day"),
        ("B", None),
        ("C", None),
    ]
    bench, row, shoulders = plan["modules"][0]["items"]
    assert (bench["exercise_name"], bench["sets"], bench["rep_min"], bench["rep_max"]) == (
        BENCH,
        4,
        5,
        8,
    )
    assert (bench["target_load_kg"], bench["loading_convention"]) == (100, "total")
    assert (row["target_load_kg"], row["loading_convention"]) == (None, None)
    assert (shoulders["muscle"], shoulders["exercise_id"]) == ("shoulders", None)
    curl, back = plan["modules"][2]["items"]
    assert (curl["start_load_kg"], curl["loading_convention"], curl["sets"]) == (
        14,
        "per_hand",
        None,
    )
    assert (back["muscle"], back["sets"], back["rep_min"]) == ("back", None, None)
    assert client.get(f"{API}/plans").json() == [plan]
    assert client.get(f"{API}/plans/{plan['id']}").json() == plan


def test_a_load_is_saved_as_the_owner_logs_the_exercise(
    client: TestClient, exercises: dict[str, str]
) -> None:
    entry = {
        "exercise_id": exercises[BENCH],
        "loading_convention": "per_side",
        "execution": "bilateral",
        "sets": [{"set_type": "working", "status": "completed", "weight_kg": 30, "repetitions": 8}],
    }
    workout(client, "2026-12-01", {}, exercises=[entry])
    modules = [{"label": "A", "items": [line(exercises[BENCH], target_load_kg=40)]}]
    plan = {"name": "Synthetic plan", "order": ["A"], "modules": modules}
    saved = send(client, "POST", "/plans", plan)
    assert saved["modules"][0]["items"][0]["loading_convention"] == "per_side"
    # An exercise without a load of its own takes none.
    modules[0]["items"] = [line(exercises[PULL_UP], start_load_kg=5)]
    assert "logged without a load" in send(client, "POST", "/plans", plan, 422)["detail"]


def test_a_repeated_round_is_one_round(client: TestClient, exercises: dict[str, str]) -> None:
    for order, stored in (
        (["A", "B", "A", "B"], ["A", "B"]),
        (["A", "B", "A", "C"], ["A", "B", "A", "C"]),
        (["A", "A"], ["A"]),
        (["A", "A", "B"], ["A", "A", "B"]),
        (["A", "B", "C", "A", "B", "C"], ["A", "B", "C"]),
    ):
        payload = three_days(exercises, order=order)
        assert send(client, "POST", "/plans", payload)["order"] == stored


MISTAKES: list[tuple[dict, str]] = [
    ({"modules": []}, "at least 1 item"),
    ({"order": []}, "at least 1 item"),
    ({"order": ["A", "D"]}, "The order names D"),
    ({"order": ["A"] * 15}, "at most 14 items"),
    ({"next_place": 3}, "not in the order"),
    ({"name": "  "}, "at least 1 character"),
    ({"modules": [{"label": "a", "items": [line(muscle="back")]}]}, "pattern"),
    ({"modules": [{"label": "A", "items": []}]}, "at least 1 item"),
    ({"modules": [{"label": "A", "items": [line(muscle="back")]}] * 2}, "same letter"),
    ({"modules": [{"label": "A", "items": [line()]}]}, "an exercise or a muscle"),
    ({"modules": [{"label": "A", "items": [line(muscle="wings")]}]}, "should be"),
    ({"modules": [{"label": "A", "items": [line(None, 11, muscle="back")]}]}, "less than"),
    ({"modules": [{"label": "A", "items": [line(None, 3, "8-8", muscle="back")]}]}, "lower"),
    (
        {"modules": [{"label": "A", "items": [line(muscle="back", start_load_kg=5)]}]},
        "A load needs an exercise",
    ),
    ({"modules": [{"label": "A", "items": [line(muscle="back", rep_max=5)]}]}, "both ends"),
    ({"user_id": "00000000-0000-4000-8000-000000000002"}, "Extra inputs"),
]


def test_a_plan_that_makes_no_sense_is_refused(
    client: TestClient, exercises: dict[str, str]
) -> None:
    for change, message in MISTAKES:
        payload = three_days(exercises) | {"order": ["A"]} | change
        detail = send(client, "POST", "/plans", payload, 422)["detail"]
        assert message in str(detail), change
    assert client.get(f"{API}/plans").json() == []


def test_an_unknown_or_doubled_exercise_is_refused(
    client: TestClient, exercises: dict[str, str]
) -> None:
    unknown = [{"label": "A", "items": [line("00000000-0000-4000-8000-00000000dead")]}]
    payload = {"name": "Synthetic plan", "order": ["A"], "modules": unknown}
    assert send(client, "POST", "/plans", payload, 404)["detail"] == "Exercise not found."
    twice = [{"label": "A", "items": [line(exercises[BENCH]), line(exercises[BENCH], 3)]}]
    detail = send(client, "POST", "/plans", payload | {"modules": twice}, 422)["detail"]
    assert detail == "Module A has the same exercise twice."


def test_every_change_is_a_revision_and_an_old_one_never_changes(
    client: TestClient, exercises: dict[str, str], settings: Settings
) -> None:
    payload = three_days(exercises)
    plan = send(client, "POST", "/plans", payload)
    path = f"/plans/{plan['id']}"
    done = workout(client, "2026-12-01", {exercises[BENCH]: 80})
    workout(client, "2026-11-20", {exercises[BENCH]: 80})
    workout(client, "2026-12-09", {exercises[BENCH]: 80}, status="draft")

    # The same content, or a new name alone, needs no revision.
    same = send(client, "PUT", path, payload | {"revision": 1})
    assert same == plan
    renamed = send(client, "PUT", path, payload | {"revision": 1, "name": "Synthetic other name"})
    assert (renamed["name"], renamed["revision"]) == ("Synthetic other name", 1)

    changed = send(client, "PUT", path, payload | {"revision": 1, "order": ["A", "B", "A", "B"]})
    assert (changed["revision"], changed["order"]) == (2, ["A", "B"])
    assert len(changed["modules"]) == 3
    # A change made from an older revision is refused and changes nothing.
    detail = send(client, "PUT", path, payload | {"revision": 1}, 409)["detail"]
    assert "changed in the meantime" in detail
    placed = send(client, "PUT", path, changed_input(changed) | {"revision": 2, "next_place": 1})
    assert placed["revision"] == 3

    first, second, third = rows(settings, TrainingPlanRevision, TrainingPlanRevision.number)
    assert (first.places, first.first_place) == (["A", "B", "C"], None)
    assert (first.known_on, first.known_workouts) == (None, [])
    # The last day with a completed workout, and the workouts of that day. Drafts do not count.
    assert (second.known_on, second.known_workouts) == (date(2026, 12, 1), [done["id"]])
    assert (second.first_place, third.first_place) == (None, 1)


def changed_input(plan: dict) -> dict:
    """A plan as it was read, as the form sends it back."""
    fields = ("exercise_id", "muscle", "sets", "rep_min", "rep_max", "target_load_kg")
    fields += ("start_load_kg", "loading_convention")
    return {
        "name": plan["name"],
        "order": plan["order"],
        "modules": [
            {
                "label": module["label"],
                "name": module["name"],
                "items": [{name: item[name] for name in fields} for item in module["items"]],
            }
            for module in plan["modules"]
        ],
    }


def test_a_read_plan_can_be_sent_back_without_a_change(
    client: TestClient, exercises: dict[str, str]
) -> None:
    plan = send(client, "POST", "/plans", three_days(exercises))
    sent = changed_input(plan) | {"revision": 1}
    assert send(client, "PUT", f"/plans/{plan['id']}", sent) == plan


def test_one_plan_is_on_and_it_can_be_switched_off(
    client: TestClient, exercises: dict[str, str]
) -> None:
    first = send(client, "POST", "/plans", three_days(exercises, activate=True))
    second = send(client, "POST", "/plans", three_days(exercises, name="Synthetic second"))

    def active() -> list[str]:
        return [plan["name"] for plan in client.get(f"{API}/plans").json() if plan["active"]]

    assert (first["active"], second["active"]) == (True, False)
    switched = send(client, "POST", f"/plans/{second['id']}/activate")
    assert switched["active"] and active() == ["Synthetic second"]
    # A second click changes nothing, also not the time.
    assert send(client, "POST", f"/plans/{second['id']}/activate") == switched
    third = send(client, "POST", "/plans", three_days(exercises, name="Third", activate=True))
    assert active() == ["Third"]
    off = send(client, "POST", f"/plans/{third['id']}/deactivate")
    assert (off["active"], off["activated_at"], active()) == (False, None, [])
    send(client, "DELETE", f"/plans/{third['id']}")
    assert len(client.get(f"{API}/plans").json()) == 2
    send(client, "GET", f"/plans/{third['id']}", None, 404)


def test_another_owner_never_sees_or_changes_a_plan(
    client: TestClient, other_client: TestClient, exercises: dict[str, str], settings: Settings
) -> None:
    mine = send(client, "POST", "/plans", three_days(exercises, activate=True))
    theirs = send(other_client, "POST", "/plans", three_days(exercises, activate=True))
    # Each owner has a plan that is on.
    assert client.get(f"{API}/plans").json() == [mine]
    assert other_client.get(f"{API}/plans").json() == [theirs]
    path = f"/plans/{mine['id']}"
    for method, address, payload in (
        ("GET", path, None),
        ("GET", f"{path}/text", None),
        ("PUT", path, three_days(exercises, name="Synthetic theft", revision=1)),
        ("DELETE", path, None),
        ("POST", f"{path}/activate", None),
        ("POST", f"{path}/deactivate", None),
    ):
        answer = send(other_client, method, address, payload, 404)
        assert answer == {"detail": "Plan not found."}
    assert client.get(f"{API}/plans").json() == [mine]
    # The workouts of another owner are none that a revision knows.
    workout(other_client, "2026-12-05", {exercises[BENCH]: 50})
    send(client, "POST", "/plans", three_days(exercises))
    assert {row.known_on for row in rows(settings, TrainingPlanRevision)} == {None}


def test_a_merge_moves_the_lines_of_a_plan(
    client: TestClient, exercises: dict[str, str], settings: Settings
) -> None:
    payload = three_days(exercises)
    payload["modules"][1]["items"].append(line(exercises["Leg Press"], 3))
    plan = send(client, "POST", "/plans", payload)
    merge = {"target_id": exercises[SQUAT]}
    send(client, "POST", f"/exercises/{exercises['Leg Press']}/merge", merge)
    # Two lines of one exercise count as the first of them, and nothing is deleted.
    after = client.get(f"{API}/plans/{plan['id']}").json()
    [squat] = after["modules"][1]["items"]
    assert (squat["exercise_name"], squat["sets"]) == (SQUAT, 4)
    stored = [row for row in rows(settings, TrainingPlanItem) if row.exercise_id]
    assert [row.exercise_id for row in stored].count(exercises[SQUAT]) == 2
    assert exercises["Leg Press"] not in {row.exercise_id for row in stored}


# The file of all data.


FILE, IMPORT = f"{API}/transfer/data.json", f"{API}/transfer/data"


@pytest.fixture
def elsewhere(
    database_factory: Callable[[str], Settings],
    client_factory: Callable[[Settings], TestClient],
) -> tuple[Settings, TestClient]:
    settings = database_factory("synthetic-elsewhere.sqlite3")
    return settings, client_factory(settings)


def imported(client: TestClient, data: dict, code: int = 200) -> dict:
    response = client.post(IMPORT, json=data)
    assert response.status_code == code, response.text
    if code != 200:
        return response.json()
    return {
        item["table"]: (item["rows"], item["added"], item["present"], item["different"])
        for item in response.json()["tables"]
        if item["table"].startswith(("training_plan", "plan_workout"))
    }


def test_the_file_carries_every_revision_and_one_plan_stays_on(
    client: TestClient,
    exercises: dict[str, str],
    elsewhere: tuple[Settings, TestClient],
) -> None:
    done = workout(client, "2026-12-01", {exercises[BENCH]: 80})
    plan = send(client, "POST", "/plans", three_days(exercises, activate=True))
    path = f"/plans/{plan['id']}"
    changed = three_days(exercises, order=["A", "B"], revision=1)
    plan = send(client, "PUT", path, changed)
    data = client.get(FILE).json()
    assert data["tables"]["training_plan_revisions"][0]["known_workouts"] == [done["id"]]
    settings, other = elsewhere
    counted = imported(other, data)
    assert counted["training_plans"] == (1, 1, 0, 0)
    assert counted["training_plan_revisions"] == (2, 2, 0, 0)
    assert counted["training_plan_modules"] == (6, 6, 0, 0)
    assert other.get(f"{API}/plans").json() == [plan]
    assert (
        other.get(FILE).json()["tables"]["training_plan_items"]
        == (data["tables"]["training_plan_items"])
    )
    assert all(row[0] == row[2] for row in imported(other, data).values())

    # Where another plan is on, the one of the file comes in switched off.
    send(other, "DELETE", path)
    mine = send(other, "POST", "/plans", three_days(exercises, name="Here", activate=True))
    imported(other, data)
    listed = {item["name"]: item["active"] for item in other.get(f"{API}/plans").json()}
    assert listed == {"Here": True, plan["name"]: False}
    # Which one is on is chosen here, so it is no difference.
    assert all(row[0] == row[2] for row in imported(other, data).values())
    assert other.get(f"{API}/plans/{mine['id']}").json()["active"]

    # A revision made elsewhere does not join a plan that is here: it is said to differ.
    send(client, "PUT", path, three_days(exercises, order=["C", "A"], revision=2))
    counted = imported(other, client.get(FILE).json())
    assert counted["training_plans"] == (1, 0, 0, 1)
    assert counted["training_plan_revisions"] == (3, 0, 2, 1)
    assert len(rows(settings, TrainingPlan)) == 2


def test_a_file_from_before_the_plans_is_still_read(
    client: TestClient, exercises: dict[str, str], elsewhere: tuple[Settings, TestClient]
) -> None:
    workout(client, "2026-12-01", {exercises[BENCH]: 80})
    data = client.get(FILE).json()
    names = [name for name in data["tables"] if name.startswith(("training_plan", "plan_work"))]
    assert len(names) == 5 and set(names) <= data_file.ADDED_LATER
    for name in names:
        assert data["tables"].pop(name) == []
    assert set(imported(elsewhere[1], data).values()) == {(0, 0, 0, 0)}
    assert len(elsewhere[1].get(f"{API}/workouts").json()) == 1


def test_a_broken_plan_in_a_file_is_refused_and_named(
    client: TestClient, exercises: dict[str, str], elsewhere: tuple[Settings, TestClient]
) -> None:
    send(client, "POST", "/plans", three_days(exercises))
    good = client.get(FILE).json()

    def broken(change: Callable[[dict], None]) -> str:
        data = deepcopy(good)
        change(data["tables"])
        return imported(elsewhere[1], data, 422)["detail"]

    for change, message in (
        (lambda t: t["training_plans"][0].update(name=" "), "training_plans, row 1"),
        (lambda t: t["training_plan_revisions"][0].update(places=["D"]), "The order names D"),
        (lambda t: t["training_plan_revisions"][0].update(places="A"), "valid list"),
        (lambda t: t["training_plan_revisions"][0].update(first_place=3), "first_place"),
        (lambda t: t["training_plan_revisions"][0].update(known_workouts=[1]), "known_workouts"),
        (lambda t: t["training_plan_revisions"][0].update(number=2), "revisions are not complete"),
        (lambda t: t["training_plan_items"].clear(), "at least 1 item"),
        (lambda t: t["training_plan_items"][0].update(muscle="chest"), "an exercise or a muscle"),
        (lambda t: t["training_plan_items"][0].update(sets=80), "less than or equal to 10"),
        (lambda t: t.pop("workouts"), "The table workouts is missing"),
    ):
        assert message in broken(change)
    assert elsewhere[1].get(f"{API}/plans").json() == []


def test_a_plan_of_the_file_is_never_given_to_another_owner(
    client: TestClient, other_client: TestClient, exercises: dict[str, str]
) -> None:
    mine = send(client, "POST", "/plans", three_days(exercises))
    data = client.get(FILE).json()
    detail = imported(other_client, data, 409)["detail"]
    assert detail == "An imported identity in training_plans is unavailable."
    assert client.get(f"{API}/plans").json() == [mine]
    assert other_client.get(f"{API}/plans").json() == []


def test_proposals_of_a_plan_do_not_count_for_the_next_stages(
    client: TestClient, exercises: dict[str, str], settings: Settings
) -> None:
    """The plan chose the exercises, so they say nothing about the choice of AST."""
    from ast_app.data_progress import accepted_proposals
    from ast_app.models import LOCAL_USER_ID, PlanProposal

    for day in ("2026-12-01", "2026-12-03", "2026-12-05"):
        workout(client, day, {exercises[BENCH]: 80, exercises[ROW]: 60})
    saved = send(client, "POST", "/planning/proposals", {"as_of": "2026-12-07"})
    send(client, "POST", f"/planning/proposals/{saved['id']}/accept")
    engine = make_engine(settings)
    try:
        with Session(engine) as session, session.begin():
            assert len(accepted_proposals(session, user_id=LOCAL_USER_ID)) == 1
            session.execute(update(PlanProposal).values(plan_module="A"))
            assert accepted_proposals(session, user_id=LOCAL_USER_ID) == []
            assert session.scalar(select(func.count()).select_from(PlanProposal)) == 1
    finally:
        engine.dispose()
