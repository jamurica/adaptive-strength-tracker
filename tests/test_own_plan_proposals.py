"""The next workout from an own plan through the API: modules, swaps and what stays without a plan.

On the synthetic demo (DECISIONS 093). The rules are tested in test_own_plan_order.py and
test_own_plan_workout.py.
"""

from collections.abc import Callable
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

import pytest
from ast_app import data_file, next_workout, profile_preview, progression
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.models import PlanProposal
from fastapi.testclient import TestClient
from sqlalchemy import update
from sqlalchemy.orm import Session
from test_own_plans_api import API, BENCH, ROW, send

NEXT, SAVED = "/planning/next-workout", "/planning/proposals"
PLAN_DOCUMENT = Path(__file__).resolve().parents[1] / "docs/plans/own-plan.md"
# The last workout of the demo is from December 14.
DAY = date(2026, 12, 18)
INCLINE, FLAT = "Incline Dumbbell Press", "Flat Dumbbell Bench Press"

THREE_DAYS = """Plan: Three days
Order: A, B, C

A: Bench day
Barbell Bench Press 4x5-8 target 100
Seated Cable Row 3x8-12
shoulders 3x10-15
triceps 3x10-15

B: Leg day
Barbell Back Squat 4x5-8
Barbell Romanian Deadlift 3x6-10
calves 3x10-15
abs 3x12-20

C: Pull-up day
Pull-Up 3x6-12
Flat Dumbbell Bench Press 3x8-12
Seated Dumbbell Shoulder Press 3x8-12 start 14
biceps 3x8-12
"""
FULL_BODY = """Plan: Full body
Order: A, B, A, B

A: Squat day
Barbell Back Squat 3x5-8
chest 3x6-10
back 3x8-12
triceps 2x10-15

B: Hinge day
hamstrings 3x6-10
Incline Dumbbell Press 3x8-12
back 3x8-12
biceps 2x10-15
abs 3x12-20
"""


@pytest.fixture
def demo_settings(demo_database: Path) -> Settings:
    return Settings(database_url=f"sqlite:///{demo_database.as_posix()}", _env_file=None)


@pytest.fixture
def demo(
    demo_settings: Settings,
    client_factory: Callable[[Settings], TestClient],
    set_today: Callable[..., None],
) -> TestClient:
    set_today(DAY, next_workout, progression, profile_preview)
    return client_factory(demo_settings)


def get(client: TestClient, path: str, code: int = 200, **params: object) -> dict:
    response = client.get(f"{API}{path}", params=params)
    assert response.status_code == code, (path, response.text)
    return response.json()


def from_text(client: TestClient, text: str, *, activate: bool = True) -> dict:
    """A plan as the page makes it: the text is read, confirmed and saved."""
    read = send(client, "POST", "/plans/parse", {"text": text})
    assert read["issues"] == []
    assert all(
        item["match"] in ("catalog", "muscle") for m in read["modules"] for item in m["items"]
    )
    fields = ("exercise_id", "muscle", "sets", "rep_min", "rep_max")
    fields += ("target_load_kg", "target_by", "start_load_kg")
    return send(
        client,
        "POST",
        "/plans",
        {
            "name": read["name"],
            "order": read["order"],
            "activate": activate,
            "modules": [
                {
                    "label": module["label"],
                    "name": module["name"],
                    "items": [{key: item[key] for key in fields} for item in module["items"]],
                }
                for module in read["modules"]
            ],
        },
    )


def change(client: TestClient, plan: dict, **changes: object) -> dict:
    """Save the plan with a change, as the form does."""
    modules = [
        module
        | {
            "items": [
                {key: value for key, value in item.items() if key != "exercise_name"}
                for item in module["items"]
            ]
        }
        for module in plan["modules"]
    ]
    body = {"name": plan["name"], "order": plan["order"], "revision": plan["revision"]}
    return send(client, "PUT", f"/plans/{plan['id']}", body | {"modules": modules} | changes)


def names(proposal: dict) -> list[str]:
    return [item["group"]["exercise_name"] for item in proposal["items"]]


def codes(item: dict) -> list[str]:
    return [reason["code"] for reason in item["reasons"]]


def save(client: TestClient, module: str | None, day: date = DAY, **values: object) -> dict:
    payload = {"as_of": day.isoformat(), "module": module, **values}
    return send(client, "POST", SAVED, payload, 201)


def swap(
    client: TestClient, proposal: dict, position: int, exercise_id: str, scope: str = "once"
) -> dict:
    payload = {
        "item_id": proposal["items"][position]["id"],
        "exercise_id": exercise_id,
        "scope": scope,
    }
    return send(client, "POST", f"{SAVED}/{proposal['id']}/swap", payload)


def busy(client: TestClient, proposal: dict, position: int) -> dict:
    """The next substitute, as the button takes it."""
    first = proposal["items"][position]["substitutes"][0]["group"]["exercise_id"]
    return swap(client, proposal, position, first)


def set_saved(settings: Settings, proposal: dict, day: date) -> None:
    """Pretend that a proposal was saved on this day. The demo lies in the past."""
    engine = make_engine(settings)
    try:
        with Session(engine) as session, session.begin():
            session.execute(
                update(PlanProposal)
                .where(PlanProposal.id == proposal["id"])
                .values(created_at=datetime.combine(day, time(12)).astimezone(UTC))
            )
    finally:
        engine.dispose()


def train(client: TestClient, proposal: dict, day: date, *, own_load: float = 20) -> dict:
    """The workout exactly as proposed. Where the owner chooses the load, it is ``own_load``."""
    exercises = [
        {
            "exercise_id": item["group"]["exercise_id"],
            "equipment_id": item["group"]["equipment_id"],
            "loading_convention": item["group"]["loading_convention"],
            "execution": item["group"]["execution"],
            "sets": [
                {
                    "set_type": "working",
                    "status": "completed",
                    "weight_kg": own_load if item["needs_own_load"] else item["load_kg"],
                    "repetitions": item["target_reps"] or item["rep_high"],
                    "rir": item["target_rir"],
                }
            ]
            * item["sets"],
        }
        for item in proposal["items"]
    ]
    payload = {
        "title": "Synthetic workout",
        "performed_on": day.isoformat(),
        "status": "completed",
        "exercises": exercises,
    }
    return send(client, "POST", "/workouts", payload, 201)


# Without a plan.


def test_without_a_plan_that_is_on_nothing_changes(demo: TestClient) -> None:
    before = get(demo, NEXT)
    assert (before["plan"], before["proposal"]["plan"]) == (None, None)
    assert all(item["plan"] is None for item in before["proposal"]["items"])
    get(demo, NEXT, 404, module="A")
    send(demo, "POST", SAVED, {"module": "A"}, 409)

    saved = from_text(demo, THREE_DAYS, activate=False)
    assert get(demo, NEXT) == before
    send(demo, "POST", f"/plans/{saved['id']}/activate")
    assert get(demo, NEXT)["proposal"]["plan"]["module"] == "A"
    # Without the plan for once: the same workout as ever, with the way back to the plan.
    off = get(demo, NEXT, plan="off")
    assert off | {"plan": None} == before
    assert off["plan"]["next"] == "A"
    # A saved module takes no part in it either.
    save(demo, "A", accept=True)
    assert get(demo, NEXT, plan="off") | {"plan": None} == before
    send(demo, "POST", f"/plans/{saved['id']}/deactivate")
    assert get(demo, NEXT) == before


def test_a_workout_without_the_plan_stays_until_the_plan_is_asked_for(demo: TestClient) -> None:
    from_text(demo, THREE_DAYS)
    ordinary = save(demo, None, accept=True)
    assert ordinary["plan"] is None
    shown = get(demo, NEXT)
    assert (shown["proposal"]["id"], shown["plan"]["next"]) == (ordinary["id"], "A")
    back = get(demo, NEXT, plan="on")
    assert (back["proposal"]["id"], back["proposal"]["plan"]["module"]) == (None, "A")
    assert get(demo, NEXT, module="B")["proposal"]["plan"]["module"] == "B"
    # Saving the module replaces it, as every later proposal does.
    save(demo, "A", accept=True)
    assert get(demo, NEXT)["proposal"]["plan"]["module"] == "A"
    assert get(demo, f"{SAVED}/{ordinary['id']}")["status"] == "superseded"


def test_a_proposal_from_before_the_plan_makes_room_for_it(demo: TestClient) -> None:
    earlier = save(demo, None, accept=True)
    saved = from_text(demo, THREE_DAYS)
    assert get(demo, NEXT)["proposal"]["plan"]["module"] == "A"
    # It is still there when the plan is switched off again.
    send(demo, "POST", f"/plans/{saved['id']}/deactivate")
    assert get(demo, NEXT)["proposal"]["id"] == earlier["id"]


# A module.


def test_the_next_module_is_the_next_workout(demo: TestClient) -> None:
    plan = from_text(demo, THREE_DAYS)
    found = get(demo, NEXT)
    proposal = found["proposal"]
    assert proposal["plan"] == {
        "plan_id": plan["id"],
        "plan_name": "Three days",
        "revision": 1,
        "module": "A",
        "module_name": "Bench day",
        "then": "B",
        "then_name": "Leg day",
    }
    assert proposal["version"] == "ast-own-plan-v5"
    assert (found["regenerated"], found["changes"]) == ([], [])
    assert names(proposal)[:2] == [BENCH, ROW]
    size = proposal["size"]
    assert (size["exercises"], size["exercises_chosen"], size["exercises_from_settings"]) == (
        4,
        False,
        False,
    )
    bench, _row, shoulders, _triceps = proposal["items"]
    assert (bench["sets"], bench["rep_low"], bench["rep_high"], bench["load_kg"]) == (4, 5, 8, 92.5)
    assert bench["plan"] == {
        "planned_id": bench["group"]["exercise_id"],
        "planned_name": BENCH,
        "muscle": None,
        "swapped": False,
        "similar": [],
    }
    assert (shoulders["plan"]["muscle"], codes(shoulders)[0]) == ("shoulders", "plan_muscle_chosen")
    # Nothing was written, and every module can be looked at.
    assert get(demo, SAVED) == []
    third = get(demo, NEXT, module="C")["proposal"]
    assert (third["plan"]["module"], third["plan"]["then"]) == ("C", "A")
    flat = third["items"][1]
    assert (flat["group"]["exercise_name"], flat["load_kg"], flat["needs_own_load"]) == (
        FLAT,
        None,
        True,
    )
    # Results as they were recorded, and no load made of them.
    assert [item["group"]["exercise_name"] for item in flat["plan"]["similar"]] == [BENCH, INCLINE]
    assert all(item["sets"][0]["weight_kg"] > 0 for item in flat["plan"]["similar"])
    press = third["items"][2]
    assert (press["load_kg"], codes(press)[-1]) == (14, "plan_start_load")
    get(demo, NEXT, 404, module="D")
    get(demo, NEXT, 422, module="b")


def test_a_light_line_of_a_new_plan_begins_from_the_last_light_day(demo: TestClient) -> None:
    [group] = [
        item["group"]
        for item in get(demo, "/progression/next-session")["groups"]
        if item["group"]["exercise_name"] == BENCH
    ]
    keys = ("exercise_id", "equipment_id", "loading_convention", "execution")
    for day, load, repetitions in ((15, 70, 11), (17, 92.5, 6)):
        done = {"set_type": "working", "status": "completed", "rir": 2}
        done |= {"weight_kg": load, "repetitions": repetitions}
        exercise = {key: group[key] for key in keys} | {"sets": [done] * 3}
        workout = {"title": "Synthetic workout", "performed_on": f"2026-12-{day}"}
        workout |= {"status": "completed", "exercises": [exercise]}
        send(demo, "POST", "/workouts", workout, 201)
    text = (
        f"Plan: Two benches\nOrder: A, B\n\nA\n{BENCH} 3x5-8\n\nB\n{BENCH} 3x10-12\n{ROW} 3x8-12\n"
    )
    from_text(demo, text)
    [heavy] = get(demo, NEXT, module="A")["proposal"]["items"]
    assert (heavy["load_kg"], heavy["target_reps"]) == (92.5, 7)
    assert "plan_line_start" not in codes(heavy)
    light = get(demo, NEXT, module="B")["proposal"]["items"][0]
    assert (light["load_kg"], light["target_reps"]) == (70, 12)
    # A saved proposal keeps the reason with its day.
    saved = save(demo, "B", accept=True)["items"][0]
    for item in (light, saved):
        assert item["reasons"][-1] == {
            "code": "plan_line_start",
            "params": {"performed_on": "2026-12-15"},
        }


OBLIQUES = {"Cable Woodchop", "Dumbbell Side Bend", "Russian Twist", "Machine Torso Rotation"}


def test_a_line_for_the_obliques_gets_an_exercise_as_every_other_muscle(
    demo_settings: Settings, demo: TestClient
) -> None:
    """The plan asks for them, so it goes before their missing share (DECISIONS 120)."""
    before = get(demo, NEXT)
    assert OBLIQUES.isdisjoint(names(before["proposal"]))
    text = "Plan: Trunk\nOrder: A, B\n\nA\nobliques 3x10-15\nchest 3x6-10\n\nB\nobliques 2x12-15\n"
    from_text(demo, text)
    waist, chest = get(demo, NEXT, module="A")["proposal"]["items"]
    found = waist["group"]["exercise_name"]
    assert found in OBLIQUES
    assert (waist["plan"]["muscle"], codes(waist)[0]) == ("obliques", "plan_muscle_chosen")
    assert (waist["sets"], waist["rep_low"], waist["rep_high"], waist["load_kg"]) == (
        3,
        10,
        15,
        None,
    )
    assert OBLIQUES & {item["group"]["exercise_name"] for item in waist["substitutes"]}
    assert chest["plan"]["muscle"] == "chest"
    # Another module gets another exercise.
    [other] = get(demo, NEXT, module="B")["proposal"]["items"]
    assert other["group"]["exercise_name"] in OBLIQUES - {found}
    assert get(demo, NEXT, plan="off") | {"plan": None} == before

    # The workout counts for the line, which then keeps the exercise with its load.
    saved = save(demo, "A", accept=True)
    set_saved(demo_settings, saved, DAY)
    train(demo, saved, DAY, own_load=10)
    after = get(demo, NEXT, as_of=(DAY + timedelta(days=3)).isoformat(), module="A")
    kept = after["proposal"]["items"][0]
    assert (kept["group"]["exercise_name"], codes(kept)[-2]) == (found, "plan_muscle_kept")
    assert after["plan"]["next"] == "B"
    assert OBLIQUES.isdisjoint(names(get(demo, NEXT, plan="off")["proposal"]))


def test_the_obliques_of_a_plan_follow_the_equipment_of_the_gym(demo: TestClient) -> None:
    gym = send(demo, "POST", "/equipment", dumbbells())["gym_id"]
    send(demo, "PUT", f"/planning/gyms/{gym}/equipment-types", {"equipment_types": ["dumbbell"]})
    from_text(demo, "Plan: Trunk\nOrder: A\n\nA\nobliques 3x10-15\n")
    [item] = get(demo, NEXT, module="A", gym=gym)["proposal"]["items"]
    assert item["group"]["exercise_name"] == "Dumbbell Side Bend"


def test_another_exercise_for_the_obliques_stands_in_for_the_planned_one(
    demo_settings: Settings, demo: TestClient
) -> None:
    from_text(demo, "Plan: Trunk\nOrder: A, B\n\nA\nobliques 3x10-15\n\nB\nchest 3x6-10\n")
    saved = save(demo, "A", accept=True)
    set_saved(demo_settings, saved, DAY)
    planned = saved["items"][0]["group"]["exercise_name"]
    offered = {item["group"]["exercise_name"] for item in saved["items"][0]["substitutes"]}
    # One that was not offered, so only its main muscle says that it stands in.
    [name] = sorted(OBLIQUES - offered - {planned})[:1]
    library = {item["canonical_name"]: item for item in get(demo, "/exercises", limit=200)}
    trained = {**saved, "items": [dict(saved["items"][0])]}
    trained["items"][0]["group"] = trained["items"][0]["group"] | {
        "exercise_id": library[name]["id"],
    }
    train(demo, trained, DAY, own_load=10)
    outcome = get(demo, f"{SAVED}/{saved['id']}")["outcome"]
    assert (outcome["trained"], outcome["substituted"], outcome["added"]) == (0, 1, [])
    assert get(demo, NEXT, as_of=(DAY + timedelta(days=2)).isoformat())["plan"]["next"] == "B"


def test_a_chosen_module_stays_until_another_one_is_next(demo: TestClient) -> None:
    from_text(demo, THREE_DAYS)
    chosen = save(demo, "C", accept=True)
    assert (chosen["status"], chosen["plan"]["module"]) == ("accepted", "C")
    assert get(demo, NEXT)["proposal"] == chosen
    # Another one can be looked at, and the saved one is still there.
    other = get(demo, NEXT, module="A")
    assert (other["proposal"]["id"], other["regenerated"]) == (None, ["module_changed"])
    assert get(demo, NEXT)["proposal"]["id"] == chosen["id"]
    # An own size belongs to a workout that AST chooses.
    assert save(demo, "A", exercises=2, sets=6)["size"]["exercises"] == 4


def test_a_change_of_the_plan_makes_a_new_proposal(demo: TestClient) -> None:
    plan = from_text(demo, THREE_DAYS)
    save(demo, "A", accept=True)
    assert change(demo, plan, name="Another name")["revision"] == 1
    shown = get(demo, NEXT)["proposal"]
    assert (shown["status"], shown["plan"]["plan_name"]) == ("accepted", "Another name")

    plan["modules"][0]["items"].pop()
    plan = change(demo, plan)
    assert plan["revision"] == 2
    shown = get(demo, NEXT)
    assert (shown["proposal"]["id"], shown["regenerated"]) == (None, ["plan_changed"])
    assert len(shown["proposal"]["items"]) == 3
    # Where the owner puts the next workout is a change too.
    change(demo, plan, next_place=2)
    assert get(demo, NEXT)["proposal"]["plan"]["module"] == "C"


def test_a_target_or_its_date_leaves_an_accepted_workout_alone(demo: TestClient) -> None:
    """A target decides nothing (DECISIONS 097), so nothing that was accepted is lost."""
    plan = from_text(demo, THREE_DAYS)
    accepted = save(demo, "A", accept=True)
    bench, row = plan["modules"][0]["items"][:2]
    bench["target_by"] = "2027-06-30"
    row |= {"target_load_kg": 90, "loading_convention": "total"}
    plan = change(demo, plan)
    bench = plan["modules"][0]["items"][0]
    bench |= {"target_load_kg": 105, "target_by": None}
    plan = change(demo, plan)
    assert plan["revision"] == 3
    shown = get(demo, NEXT)
    assert (shown["proposal"], shown["regenerated"]) == (accepted, [])
    # It can still be changed on its page, for this workout and in the plan.
    swapped = busy(demo, accepted, 1)
    assert swapped["status"] == "modified" and get(demo, NEXT)["proposal"] == swapped
    new = swapped["items"][2]["substitutes"][0]["group"]["exercise_id"]
    assert swap(demo, swapped, 2, new, scope="plan")["plan"]["revision"] == 4
    [plan] = get(demo, "/plans")
    assert [item["target_load_kg"] for item in plan["modules"][0]["items"][:2]] == [105, 90]
    # A first load is another workout, also beside a target.
    plan["modules"][0]["items"][0]["start_load_kg"] = 60
    change(demo, plan)
    assert get(demo, NEXT)["regenerated"] == ["plan_changed"]


def test_a_place_after_a_target_is_a_change_of_the_plan(demo: TestClient) -> None:
    plan = from_text(demo, THREE_DAYS)
    save(demo, "A", accept=True)
    plan["modules"][0]["items"][0]["target_load_kg"] = 110
    plan = change(demo, plan, next_place=0)
    assert get(demo, NEXT)["regenerated"] == ["plan_changed"]


def test_a_chosen_module_of_one_plan_says_nothing_about_another_plan(demo: TestClient) -> None:
    first = from_text(demo, THREE_DAYS)
    chosen = save(demo, "C", accept=True)
    other = from_text(demo, THREE_DAYS.replace("Three days", "Another plan"))
    # Both have the letter C, and both begin with A.
    shown = get(demo, NEXT)
    assert (shown["proposal"]["plan"]["plan_name"], shown["proposal"]["plan"]["module"]) == (
        "Another plan",
        "A",
    )
    assert (shown["proposal"]["id"], shown["regenerated"]) == (None, ["plan_changed"])
    # Back in its own plan it still waits. When that plan is gone, it says nothing either.
    send(demo, "POST", f"/plans/{first['id']}/activate")
    assert get(demo, NEXT)["proposal"] == chosen
    send(demo, "DELETE", f"/plans/{first['id']}")
    assert get(demo, NEXT)["proposal"]["plan"] is None
    send(demo, "POST", f"/plans/{other['id']}/activate")
    assert get(demo, NEXT)["proposal"]["plan"]["module"] == "A"


def test_the_gym_of_a_waiting_module_stays_and_a_missing_exercise_is_replaced(
    demo: TestClient,
) -> None:
    gym = send(demo, "POST", "/equipment", dumbbells())["gym_id"]
    send(demo, "PUT", f"/planning/gyms/{gym}/equipment-types", {"equipment_types": ["dumbbell"]})
    plan = from_text(demo, THREE_DAYS)
    shown = get(demo, NEXT, gym=gym)["proposal"]
    bench = shown["items"][0]
    assert (bench["group"]["exercise_name"], bench["plan"]["planned_name"]) == (INCLINE, BENCH)
    assert (codes(bench)[0], bench["plan"]["swapped"]) == ("plan_instead", False)
    saved = save(demo, "A", gym_id=gym, accept=True)
    assert get(demo, NEXT)["proposal"] == saved
    assert get(demo, NEXT, gym="any")["proposal"]["items"][0]["group"]["exercise_name"] == BENCH
    assert send(demo, "GET", f"/plans/{plan['id']}")["revision"] == 1
    # A choice of the owner and back to what stood in for the plan.
    other = busy(demo, saved, 0)
    assert other["items"][0]["plan"]["swapped"]
    back = swap(demo, other, 0, bench["group"]["exercise_id"])
    assert (names(back), back["items"][0]["plan"]["swapped"]) == (names(saved), False)


def dumbbells() -> dict:
    return {
        "name": "Synthetic dumbbells",
        "gym_name": "Synthetic small gym",
        "equipment_type": "dumbbell",
        "loading_convention": "per_hand",
        "execution": "bilateral",
    }


# Swaps.


def test_busy_goes_through_the_substitutes_and_leaves_the_plan(demo: TestClient) -> None:
    plan = from_text(demo, THREE_DAYS)
    saved = save(demo, "A")
    choices = [
        BENCH,
        *(item["group"]["exercise_name"] for item in saved["items"][0]["substitutes"]),
    ]
    assert len(choices) == 3
    shown = saved
    for turn in (1, 2, 0):
        shown = busy(demo, shown, 0)
        first = shown["items"][0]
        assert first["group"]["exercise_name"] == choices[turn]
        assert first["plan"]["planned_name"] == BENCH
        assert first["plan"]["swapped"] is (turn != 0)
        assert ("plan_instead" in codes(first)) is (turn != 0)
        # Sets and range are those of the line; the load is the one of the exercise itself.
        assert (first["sets"], first["rep_low"], first["rep_high"]) == (4, 5, 8)
    assert shown["items"][0]["load_kg"] == saved["items"][0]["load_kg"]
    assert names(shown) == names(saved)
    assert (shown["status"], send(demo, "GET", f"/plans/{plan['id']}")["revision"]) == (
        "modified",
        1,
    )
    offered = {
        item["group"]["exercise_name"] for row in shown["items"] for item in row["substitutes"]
    }
    assert offered.isdisjoint(names(shown))
    # It says nothing about later workouts: no exercise is avoided.
    assert get(demo, NEXT, plan="off")["proposal"]["items"]


def test_a_swap_in_the_plan_is_a_new_revision_with_the_same_sets_and_range(
    demo: TestClient,
) -> None:
    plan = from_text(demo, THREE_DAYS)
    saved = save(demo, "A", accept=True)
    once = busy(demo, saved, 0)
    kept = swap(demo, once, 0, once["items"][0]["group"]["exercise_id"], "plan")
    now = send(demo, "GET", f"/plans/{plan['id']}")
    line = now["modules"][0]["items"][0]
    assert (now["revision"], line["exercise_name"]) == (2, INCLINE)
    assert (line["sets"], line["rep_min"], line["rep_max"], line["target_load_kg"]) == (
        4,
        5,
        8,
        None,
    )
    assert now["modules"][1:] == plan["modules"][1:]
    item = kept["items"][0]
    assert (item["plan"]["planned_name"], item["plan"]["swapped"]) == (INCLINE, False)
    assert "plan_instead" not in codes(item)
    assert item["load_kg"] == once["items"][0]["load_kg"]
    # The saved workout goes on with the new revision.
    shown = get(demo, NEXT)
    assert (shown["proposal"], shown["regenerated"]) == (kept, [])
    assert (kept["plan"]["revision"], shown["plan"]["next"]) == (2, "A")
    # A muscle becomes the exercise that is written there.
    row = kept["items"][2]
    named = swap(demo, kept, 2, row["group"]["exercise_id"], "plan")
    line = send(demo, "GET", f"/plans/{plan['id']}")["modules"][0]["items"][2]
    assert (line["exercise_id"], line["muscle"]) == (row["group"]["exercise_id"], None)
    assert (named["items"][2]["plan"]["muscle"], named["plan"]["revision"]) == (None, 3)
    # Straight from the substitutes, and what the plan already has is no change.
    other = named["items"][1]["substitutes"][0]["group"]["exercise_id"]
    assert swap(demo, named, 1, other, "plan")["items"][1]["group"]["exercise_id"] == other
    path = f"{SAVED}/{named['id']}/swap"
    same = {"item_id": named["items"][0]["id"], "exercise_id": item["group"]["exercise_id"]}
    send(demo, "POST", path, same | {"scope": "plan"}, 422)
    send(demo, "POST", path, same, 422)


def test_a_swap_is_refused_when_it_no_longer_fits(demo: TestClient) -> None:
    ordinary = save(demo, None)
    first = ordinary["items"][0]
    body = {"item_id": first["id"], "scope": "plan"}
    body["exercise_id"] = first["substitutes"][0]["group"]["exercise_id"]
    send(demo, "POST", f"{SAVED}/{ordinary['id']}/swap", body, 422)

    plan = from_text(demo, THREE_DAYS)
    saved = save(demo, "A")
    first = saved["items"][0]
    body = {"item_id": first["id"]}
    body["exercise_id"] = first["substitutes"][0]["group"]["exercise_id"]
    change(demo, plan, order=["B", "A"])
    refused = send(demo, "POST", f"{SAVED}/{saved['id']}/swap", body, 409)
    assert "plan changed" in refused["detail"]
    send(demo, "DELETE", f"/plans/{plan['id']}")
    refused = send(demo, "POST", f"{SAVED}/{saved['id']}/swap", body, 409)
    assert "deleted" in refused["detail"]
    # What was saved can still be read.
    left = get(demo, f"{SAVED}/{saved['id']}")["plan"]
    assert (left["plan_id"], left["plan_name"], left["module"]) == (None, "Three days", "A")


# From the text to the second workout of every module.


def test_a_swap_once_does_not_change_what_a_muscle_keeps(
    demo: TestClient, demo_settings: Settings
) -> None:
    from_text(demo, THREE_DAYS)
    saved = save(demo, "A", accept=True)
    planned = names(saved)[2]
    swapped = busy(demo, saved, 2)
    assert names(swapped)[2] != planned
    set_saved(demo_settings, swapped, DAY)
    train(demo, swapped, DAY)
    again = get(demo, NEXT, module="A", as_of=(DAY + timedelta(days=2)).isoformat())["proposal"]
    assert (names(again)[2], codes(again["items"][2])[-2]) == (planned, "plan_muscle_kept")


def test_a_busy_exercise_counts_for_its_line_also_when_another_module_names_it(
    demo: TestClient, demo_settings: Settings
) -> None:
    from_text(demo, THREE_DAYS)
    saved = save(demo, "C", accept=True)
    shown = busy(demo, busy(demo, saved, 0), 0)
    # Module A names the row, and here it stands in for the pull-up.
    assert names(shown)[0] == ROW
    set_saved(demo_settings, shown, DAY)
    done = train(demo, shown, DAY)
    last = get(demo, "/plans/progress")["last"]
    assert (last["workout_id"], last["module"], last["trained"], last["missing"]) == (
        done["id"],
        "C",
        4,
        [],
    )
    # The same workout without a proposal: the row belongs to A, so the pull-up is missing.
    train(demo, shown, DAY + timedelta(days=1))
    last = get(demo, "/plans/progress")["last"]
    assert (last["module"], last["trained"]) == ("C", 3)
    assert [line["exercise_name"] for line in last["missing"]] == ["Pull-Up"]


def test_each_of_two_modules_of_one_day_has_its_own_workout(
    demo: TestClient, demo_settings: Settings
) -> None:
    from_text(demo, THREE_DAYS)
    expected = {}
    # Several rounds, because the order of two random identities is right half of the time.
    for turn in range(4):
        day = DAY + timedelta(days=turn)
        for label in ("A", "B"):
            saved = save(demo, label, day, accept=True)
            set_saved(demo_settings, saved, day)
            expected[saved["id"]] = train(demo, saved, day)["id"]
    found = {item["id"]: item["outcome"]["workout_id"] for item in get(demo, SAVED)}
    assert found == expected
    assert get(demo, "/plans/progress")["next"] == "C"


@pytest.mark.parametrize(("text", "order"), [(THREE_DAYS, "ABC"), (FULL_BODY, "AB")])
def test_an_example_works_from_the_text_to_the_second_workout_of_every_module(
    demo: TestClient, demo_settings: Settings, text: str, order: str
) -> None:
    from_text(demo, text)
    groups = {
        item["group"]["exercise_id"]: item["group"]
        for item in get(demo, "/progression/next-session")["groups"]
    }
    first: dict[str, dict] = {}
    day = DAY
    for label in order * 2:
        shown = get(demo, NEXT, as_of=day.isoformat())
        assert (shown["plan"]["next"], shown["proposal"]["plan"]["module"]) == (label, label)
        saved = save(demo, label, day, accept=True)
        assert names(saved) == names(shown["proposal"])
        for item in saved["items"]:
            group = item["group"]
            before = first.get(label, {}).get(group["exercise_id"])
            if before is None:
                # An exercise of the history goes on in its group, and no load is invented.
                if group["exercise_id"] in groups:
                    assert group == groups[group["exercise_id"]]
                elif group["loading_convention"] != "bodyweight":
                    start = "plan_start_load" in codes(item)
                    second = "plan_second_session" in codes(item)
                    assert item["needs_own_load"] is not (start or second)
            else:
                # The second workout of the module: the same exercise and group, now with a load.
                assert group == before["group"]
                assert not item["needs_own_load"]
                assert group["loading_convention"] == "bodyweight" or item["load_kg"] is not None
        if label in first:
            assert {item["group"]["exercise_id"] for item in saved["items"]} == set(first[label])
        first.setdefault(label, {i["group"]["exercise_id"]: i for i in saved["items"]})
        set_saved(demo_settings, saved, day)
        done = train(demo, saved, day)
        last = get(demo, "/plans/progress")["last"]
        assert (last["workout_id"], last["module"], last["missing"]) == (done["id"], label, [])
        assert last["trained"] == last["lines"] == len(saved["items"])
        day += timedelta(days=2)
    assert get(demo, "/plans/progress")["next"] == "A"


def written_load(target: dict) -> str:
    """A load as the plan document writes it."""
    if target["needs_own_load"]:
        return "choose a load"
    if target["load_kg"] is None:
        return "body weight"
    convention = target["group"]["loading_convention"]
    if convention == "added":
        return f"+{target['load_kg']:g} kg" if target["load_kg"] else "no added load"
    return f"{target['load_kg']:g} kg" + (" per hand" if convention == "per_hand" else "")


def table_row(label: str, written: str, item: dict) -> str:
    """One row of the tables in section 6 of the plan document."""
    name = item["group"]["exercise_name"]
    start = "plan_start_load" in codes(item)
    parts = [f"{item['sets']} × {item['rep_low']}–{item['rep_high']}"]
    if (load := written_load(item)) != "body weight":
        parts.append(load + (" (from the plan)" if start else ""))
    if item["needs_own_load"] or start:
        parts.append(f"{item['target_rir']:g} in reserve")
    else:
        parts.append(f"aim {item['target_reps']}")
    proposed = ", ".join(parts)
    if similar := item["plan"]["similar"]:
        proposed += f"; last results in {', '.join(s['group']['exercise_name'] for s in similar)}"
    substitutes = " · ".join(
        f"{other['group']['exercise_name']}, {written_load(other)}" for other in item["substitutes"]
    )
    what = proposed if name == written else f"{name} {proposed}"
    return f"| {label} | {written} | {what} | {substitutes} |"


@pytest.mark.parametrize(("text", "order"), [(THREE_DAYS, "ABC"), (FULL_BODY, "AB")])
def test_the_document_shows_what_an_example_gives(demo: TestClient, text: str, order: str) -> None:
    document = PLAN_DOCUMENT.read_text(encoding="utf-8")
    assert f"```text\n{text}```" in document
    saved = from_text(demo, text)
    lines = {
        part.splitlines()[0][0]: [
            line.split(" start ")[0].split(" target ")[0].rsplit(" ", 1)[0]
            for line in part.splitlines()[1:]
        ]
        for part in text.strip().split("\n\n")[1:]
    }
    rows = [
        table_row(label, written, item)
        for label in order
        for written, item in zip(
            lines[label], get(demo, NEXT, module=label)["proposal"]["items"], strict=True
        )
    ]
    assert len(rows) == sum(len(module["items"]) for module in saved["modules"])
    missing = [row for row in rows if row not in document]
    assert missing == []


# The rest of AST.


def test_a_correction_that_moves_the_place_makes_a_new_proposal(
    demo: TestClient, demo_settings: Settings
) -> None:
    plan = from_text(demo, THREE_DAYS)
    first = save(demo, "A", accept=True)
    set_saved(demo_settings, first, DAY)
    done = train(demo, first, DAY)
    later = (DAY + timedelta(days=2)).isoformat()
    second = save(demo, "B", DAY + timedelta(days=2), accept=True)
    assert get(demo, NEXT, as_of=later)["proposal"] == second
    send(demo, "PUT", f"/plans/{plan['id']}/workouts/{done['id']}", {"module": None})
    shown = get(demo, NEXT, as_of=later)
    assert (shown["proposal"]["plan"]["module"], shown["regenerated"]) == ("A", ["module_changed"])


def test_a_merge_moves_the_exercises_that_the_plan_names(
    demo: TestClient, demo_settings: Settings
) -> None:
    from_text(demo, THREE_DAYS)
    saved = save(demo, "C", accept=True)
    flat, bench = saved["items"][1], saved["items"][1]["plan"]["similar"][0]
    swapped = busy(demo, saved, 1)
    target = send(demo, "GET", "/exercises?q=Machine Chest Press")[0]
    for source in (flat, bench):
        path = f"/exercises/{source['group']['exercise_id']}/merge"
        send(demo, "POST", path, {"target_id": target["id"]})
    moved = get(demo, f"{SAVED}/{saved['id']}")
    item = moved["items"][1]
    assert item["plan"]["planned_id"] == target["id"]
    assert names(moved)[1] in {names(swapped)[1], target["canonical_name"]}
    assert flat["group"]["exercise_id"] not in str(moved)
    assert bench["group"]["exercise_id"] not in str(moved)
    assert get(demo, NEXT)["proposal"]["plan"]["module"] in ("A", "C")


def test_the_preview_of_a_profile_shows_the_module(demo: TestClient) -> None:
    ordinary = get(demo, "/settings/profiles/strength/preview")
    from_text(demo, THREE_DAYS)
    found = get(demo, "/settings/profiles/strength/preview")
    assert [item["exercise_name"] for item in found["workout_now"]][:2] == [BENCH, ROW]
    # The plan sets the range and the sets, and the profile the repetitions in reserve.
    now, then = found["workout_now"][0], found["workout_then"][0]
    assert (now["rep_low"], now["sets"]) == (then["rep_low"], then["sets"]) == (5, 4)
    assert ordinary["values"] == found["values"]


def test_a_module_that_waits_moves_with_the_data_file(
    demo: TestClient,
    database_factory: Callable[[str], Settings],
    client_factory: Callable[[Settings], TestClient],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from_text(demo, THREE_DAYS)
    saved = busy(demo, save(demo, "C", accept=True), 1)
    data = get(demo, "/transfer/data.json")
    [row] = [row for row in data["tables"]["plan_proposals"] if row["plan_module"]]
    row["inputs"]["plan"]["next"] = None
    empty = client_factory(database_factory("synthetic-target.sqlite3"))
    refused = send(empty, "POST", "/transfer/data", data, 422)
    assert "saved target or proposal in this file cannot be read" in refused["detail"]
    row["inputs"]["plan"]["next"] = "A"
    # The rules of a plan are compared like all others.
    known = data_file.rules_here()
    assert "ast-own-plan-v5" in known
    changed = known | {"ast-own-plan-v5": "0" * 64}
    monkeypatch.setattr(data_file, "rules_here", lambda: changed)
    assert "ast-own-plan-v5" in send(empty, "POST", "/transfer/data", data, 409)["detail"]
    monkeypatch.setattr(data_file, "rules_here", lambda: known)
    send(empty, "POST", "/transfer/data", data)
    assert get(empty, NEXT) == get(demo, NEXT)
    assert get(empty, NEXT)["proposal"] == saved
