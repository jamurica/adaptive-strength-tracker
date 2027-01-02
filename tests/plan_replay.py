"""The workouts of a preview, really done: each one is proposed, accepted and saved in a database.

Every answer of Next workout on the way has to be the workout of the preview (DECISIONS 127). What is
trained is worked out here again from the text of the plan, without the code of the preview.
"""

from collections import Counter
from datetime import date, timedelta

from ast_app.config import Settings
from ast_app.database import make_engine
from fastapi.testclient import TestClient
from sqlalchemy import MetaData, select
from sqlalchemy.orm import Session
from test_own_plan_proposals import NEXT, SAVED, get, set_saved
from test_own_plans_api import send

DAYS = {2: [0, 3], 3: [0, 2, 4], 4: [0, 1, 3, 4]}
SCENARIOS = ("as_aimed", "missed_reps", "week_off")
PLACE = ("group", "sets", "rep_low", "rep_high")
TARGET = (*PLACE, "target_reps", "target_rir", "load_kg", "needs_own_load", "above_range")
ITEM = (
    *("exercise_id", "muscle", "sets", "rep_min", "rep_max"),
    *("target_load_kg", "target_by", "start_load_kg", "loading_convention"),
)


def content(plan: dict) -> dict:
    """What the form sends for a saved plan, or for one that was never saved."""
    return {
        "order": plan["order"],
        "modules": [
            {
                "label": module["label"],
                "name": module.get("name"),
                "items": [{key: item.get(key) for key in ITEM} for item in module["items"]],
            }
            for module in plan["modules"]
        ],
    }


def preview(client: TestClient, plan: dict, code: int = 200, **choices: object) -> dict:
    known = {"plan_id": plan["id"]} if "id" in plan else {}
    return send(client, "POST", "/plans/preview", content(plan) | known | choices, code)


def rows(settings: Settings) -> dict[str, list]:
    """Everything that the database holds."""
    engine = make_engine(settings)
    try:
        tables = MetaData()
        tables.reflect(engine)
        with Session(engine) as session:
            return {
                name: sorted(map(repr, session.execute(select(table)).all()))
                for name, table in tables.tables.items()
            }
    finally:
        engine.dispose()


def expected_days(per_week: int, scenario: str) -> list[tuple[int, int]]:
    """The week and the day of every workout, from the plan of this stage."""
    weeks = [week for week in range(1, 9) if not (scenario == "week_off" and week == 5)]
    return [(week, 7 * (week - 1) + day) for week in weeks for day in DAYS[per_week]]


def same_exercises(answer: list[dict], found: list[dict]) -> bool:
    """Whether Next workout and the preview say the same.

    Somebody who trains an exercise without a known load enters some number, and AST goes on from it.
    The preview has none to go on from, so there only the exercise, its sets and its range are equal.
    """
    return len(answer) == len(found) and all(
        {key: real[key] for key in fields} == {key: item[key] for key in fields}
        for real, item in zip(answer, found, strict=True)
        for fields in [PLACE if item["needs_own_load"] else TARGET]
    )


def check_replay(
    settings: Settings,
    client: TestClient,
    plan: dict,
    *,
    per_week: int,
    scenario: str,
    accept: bool = True,
    gym: str | None = None,
    own_load: float = 20,
    today: date | None = None,
) -> dict:
    """``plan`` is saved and on. The result is its preview.

    ``own_load`` is what the owner takes where no load is known. Nothing else may depend on it.
    ``today`` is the first day when a proposal of an earlier day waits. It is trained today.
    """
    before = rows(settings)
    found = preview(client, plan, per_week=per_week, scenario=scenario)
    assert rows(settings) == before
    days = expected_days(per_week, scenario)
    assert [(item["week"], item["day"]) for item in found["workouts"]] == days
    assert [item["number"] for item in found["workouts"]] == list(range(1, len(days) + 1))

    choice = {"gym": gym} if gym else {}
    first = get(client, NEXT, plan="on", **choice)["proposal"]
    start = today or date.fromisoformat(first["as_of"])
    times: Counter[str] = Counter()
    for workout in found["workouts"]:
        day = start + timedelta(days=workout["day"])
        asked = {} if workout["number"] == 1 else {"as_of": str(day)}
        answer = get(client, NEXT, plan="on", **asked, **choice)["proposal"]
        at = (scenario, per_week, workout["number"])
        assert answer["plan"]["module"] == workout["module"], at
        assert (answer["lighter"] is not None) == workout["lighter"], at
        assert same_exercises(answer["items"], workout["items"]), at
        if accept and answer["id"] is None:
            body = {"as_of": str(day), "module": workout["module"], "accept": True, "gym_id": gym}
            answer = send(client, "POST", SAVED, body, 201)
            set_saved(settings, answer, day)
        send(client, "POST", "/workouts", trained(answer, day, times, scenario, own_load), 201)
    check_targets(client, plan, found, start)
    return found


def trained(proposal: dict, day: date, times: Counter[str], scenario: str, own_load: float) -> dict:
    exercises = []
    for item in proposal["items"]:
        group = item["group"]
        times[group["exercise_id"]] += 1
        aim = item["target_reps"] or item["rep_low"]
        sets = [
            {
                "set_type": "working",
                "status": "completed",
                "weight_kg": own_load if item["needs_own_load"] else item["load_kg"],
                "repetitions": aim,
                "rir": item["target_rir"],
            }
            for _ in range(item["sets"])
        ]
        if scenario == "missed_reps" and times[group["exercise_id"]] % 3 == 0:
            sets[-1] |= {"repetitions": max(0, aim - 2), "rir": 0}
        keys = ("exercise_id", "equipment_id", "loading_convention", "execution")
        exercises.append({key: group[key] for key in keys} | {"sets": sets})
    return {
        "title": "Synthetic workout",
        "performed_on": str(day),
        "status": "completed",
        "exercises": exercises,
    }


def check_targets(client: TestClient, plan: dict, found: dict, start: date) -> None:
    """The steps to the targets, after all workouts are saved, name the same workout."""
    last = start + timedelta(days=found["workouts"][-1]["day"])
    days = {str(start + timedelta(days=item["day"])): item for item in found["workouts"]}
    steps = send(client, "GET", f"/plans/{plan['id']}/targets?as_of={last}")["targets"]
    assert [(x["module"], x["line"]) for x in steps] == [
        (x["module"], x["line"]) for x in found["targets"]
    ]
    for real, shown_target in zip(steps, found["targets"], strict=True):
        reached = real["reached"] and days.get(real["reached"]["performed_on"])
        assert (shown_target["workout"], shown_target["week"]) == (
            (reached["number"], reached["week"]) if reached else (None, None)
        )
        assert shown_target["result"] == (
            "not_comparable"
            if real["state"] == "not_comparable"
            else "not_in_preview"
            if real["reached"] is None
            else "in_preview"
            if reached
            else "done_already"
        )
