"""Lighter weeks through the API (DECISIONS 105): the days, the next workout, the plan and the file.

On the synthetic demo, whose last workout is from December 14, and on small synthetic histories.
"""

import json
from collections.abc import Callable
from datetime import date, timedelta
from uuid import uuid4

import pytest
from ast_app import (
    data_progress,
    goals,
    lighter_weeks,
    next_workout,
    own_plan_hints,
    own_plan_progress,
    profile_preview,
    progression,
)
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.models import LighterWeek
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_data_file import exported, upload
from test_own_plan_proposals import (
    DAY,
    NEXT,
    SAVED,
    THREE_DAYS,
    demo,
    demo_settings,
    from_text,
    get,
)
from test_own_plans_api import API, BENCH, send, workout

__all__ = ["demo", "demo_settings"]

WEEKS = "/lighter-weeks"
MODULES = (
    data_progress,
    goals,
    lighter_weeks,
    next_workout,
    own_plan_hints,
    own_plan_progress,
    profile_preview,
    progression,
)
LAST = DAY + timedelta(days=6)


@pytest.fixture
def on_day(demo: TestClient, set_today: Callable[..., None]) -> Callable[[date], None]:
    """Every page sees this day as today."""
    known = [module for module in MODULES if hasattr(module, "date")]

    def set_day(day: date) -> None:
        set_today(day, *known)

    set_day(DAY)
    return set_day


@pytest.fixture
def exercises(client: TestClient, run_seed: Callable[[], int]) -> dict[str, str]:
    assert run_seed() > 0
    found = client.get(f"{API}/exercises", params={"limit": 200}).json()
    return {item["canonical_name"]: item["id"] for item in found}


def start(client: TestClient, first: date = DAY, last: date | None = None, code: int = 201) -> dict:
    days = {"starts_on": first.isoformat(), "ends_on": last.isoformat() if last else None}
    return send(client, "POST", WEEKS, days, code)


def imported(client: TestClient, data: dict) -> dict[str, dict]:
    return {item["table"]: item for item in upload(client, data)["tables"]}


def names(proposal: dict) -> list[str]:
    return [item["group"]["exercise_name"] for item in proposal["items"]]


def ordinary_part(proposal: dict) -> dict:
    """A proposal with the ordinary values back in their place, and without the lighter week."""
    text = json.loads(json.dumps(proposal))
    assert text.pop("lighter") is not None
    entries = [part for item in text["items"] for part in (item, *item["substitutes"])]
    for entry in entries:
        entry |= entry["ordinary"] | {"ordinary": None}
        entry.pop("warm_ups")
    for region in text["regions"]:
        region.pop("planned_sets")
    return text


def without_details(proposal: dict) -> dict:
    text = json.loads(json.dumps(proposal))
    assert text.pop("lighter") is None
    for item in text["items"]:
        for entry in (item, *item["substitutes"]):
            entry.pop("warm_ups")
    for region in text["regions"]:
        region.pop("planned_sets")
    return text


# The days.


def test_a_week_has_seven_days_unless_told_otherwise(demo: TestClient, on_day: Callable) -> None:
    assert get(demo, WEEKS) == {
        "today": DAY.isoformat(),
        "load_percent": 90,
        "sets_percent": 60,
        "weeks": [],
    }
    [week] = start(demo)["weeks"]
    assert (week["starts_on"], week["ends_on"]) == (DAY.isoformat(), LAST.isoformat())
    assert (week["state"], week["workouts"]) == ("current", 0)
    assert (week["can_end"], week["keeps_today"]) == (True, False)
    # The last days of the demo, which lie in the past.
    found = start(demo, date(2026, 12, 8), date(2026, 12, 14))["weeks"]
    assert [item["state"] for item in found] == ["current", "past"]
    assert found[1]["workouts"] == 4 and not found[1]["can_end"]
    later = start(demo, LAST + timedelta(days=1))["weeks"]
    assert [item["state"] for item in later] == ["upcoming", "current", "past"]


@pytest.mark.parametrize(
    ("first", "last"), [("2026-12-18", "2026-12-25"), ("2026-12-18", "2026-12-17")]
)
def test_a_week_has_one_to_seven_days(
    demo: TestClient, on_day: Callable, first: str, last: str
) -> None:
    send(demo, "POST", WEEKS, {"starts_on": first, "ends_on": last}, 422)
    send(demo, "POST", WEEKS, {"starts_on": "9999-12-30"}, 422)
    assert get(demo, WEEKS)["weeks"] == []


def test_two_weeks_can_follow_each_other_and_never_share_a_day(
    demo: TestClient, on_day: Callable
) -> None:
    [week] = start(demo)["weeks"]
    for first in (DAY - timedelta(days=6), DAY, LAST):
        answer = start(demo, first, code=409)
        assert week["starts_on"] in answer["detail"] and week["ends_on"] in answer["detail"]
    assert len(start(demo, LAST + timedelta(days=1))["weeks"]) == 2
    # Changing the days is checked in the same way, but not against the week itself.
    path = f"{WEEKS}/{week['id']}"
    shifted = {"starts_on": (DAY - timedelta(days=2)).isoformat(), "ends_on": LAST.isoformat()}
    send(demo, "PUT", path, shifted, 422)
    shorter = {"starts_on": DAY.isoformat(), "ends_on": (DAY + timedelta(days=2)).isoformat()}
    found = send(demo, "PUT", path, shorter)["weeks"]
    assert found[1]["ends_on"] == shorter["ends_on"]
    overlapping = {"starts_on": (DAY + timedelta(days=3)).isoformat()}
    send(demo, "PUT", path, overlapping, 409)
    assert get(demo, WEEKS)["weeks"] == found


def test_ending_a_week_makes_today_an_ordinary_day(demo: TestClient, on_day: Callable) -> None:
    [week] = start(demo)["weeks"]
    on_day(DAY + timedelta(days=3))
    [ended] = send(demo, "POST", f"{WEEKS}/{week['id']}/end")["weeks"]
    assert ended["ends_on"] == (DAY + timedelta(days=2)).isoformat()
    assert ended["state"] == "past"
    send(demo, "POST", f"{WEEKS}/{week['id']}/end", code=409)


def test_a_week_that_began_today_ends_without_a_trace(demo: TestClient, on_day: Callable) -> None:
    [week] = start(demo)["weeks"]
    assert send(demo, "POST", f"{WEEKS}/{week['id']}/end")["weeks"] == []


@pytest.mark.parametrize("status", ["completed", "draft"])
def test_a_workout_of_today_keeps_today_in_the_week(
    demo: TestClient, on_day: Callable, status: str
) -> None:
    bench = get(demo, "/exercises", q=BENCH)[0]["id"]
    [week] = start(demo)["weeks"]
    workout(demo, DAY.isoformat(), {bench: 60}, status=status)
    [found] = get(demo, WEEKS)["weeks"]
    assert (found["can_end"], found["keeps_today"]) == (True, True)
    assert found["workouts"] == (status == "completed")
    [ended] = send(demo, "POST", f"{WEEKS}/{week['id']}/end")["weeks"]
    assert (ended["ends_on"], ended["state"]) == (DAY.isoformat(), "current")
    assert not ended["can_end"]


# The next workout without a plan.


def test_the_next_workout_is_the_ordinary_one_made_lighter(
    demo: TestClient, on_day: Callable
) -> None:
    before = get(demo, NEXT)["proposal"]
    assert before["lighter"] is None
    assert all(item["ordinary"] is None for item in before["items"])
    start(demo)
    found = get(demo, NEXT)["proposal"]
    assert found["lighter"] == {"load_percent": 90, "sets_percent": 60}
    assert ordinary_part(found) == without_details(before)
    for now, then in zip(found["items"], before["items"], strict=True):
        assert now["sets"] == max(1, min(then["sets"] - 1, int(then["sets"] * 0.6 + 0.5)))
        assert now["target_rir"] >= 4
        if then["load_kg"] is not None and now["group"]["loading_convention"] == "total":
            assert now["load_kg"] <= 0.9 * then["load_kg"]
        assert [w["load_kg"] for w in now["warm_ups"]] == sorted(
            {w["load_kg"] for w in now["warm_ups"]}
        )
        assert all(w["load_kg"] < now["load_kg"] for w in now["warm_ups"])
    lower = [region["planned_sets"] for region in found["regions"]]
    assert sum(lower) < sum(region["planned_sets"] for region in before["regions"])


def test_the_workout_after_the_week_is_an_ordinary_one(demo: TestClient, on_day: Callable) -> None:
    before = get(demo, NEXT)["proposal"]
    after = get(demo, NEXT, as_of=(LAST + timedelta(days=1)).isoformat())["proposal"]
    start(demo)
    assert get(demo, NEXT, as_of=LAST.isoformat())["proposal"]["lighter"] is not None
    assert get(demo, NEXT, as_of=(LAST + timedelta(days=1)).isoformat())["proposal"] == after
    # Undoing the week leaves nothing of it.
    [week] = get(demo, WEEKS)["weeks"]
    send(demo, "DELETE", f"{WEEKS}/{week['id']}")
    assert get(demo, NEXT)["proposal"] == before


def test_the_shares_can_be_changed_in_the_settings(demo: TestClient, on_day: Callable) -> None:
    start(demo)
    usual = get(demo, NEXT)["proposal"]
    send(demo, "PUT", "/settings", {"lighter_load_percent": 70, "lighter_sets_percent": 30})
    found = get(demo, NEXT)["proposal"]
    assert found["lighter"] == {"load_percent": 70, "sets_percent": 30}
    assert get(demo, WEEKS)["load_percent"] == 70
    assert ordinary_part(found) == ordinary_part(usual)
    for now, then in zip(found["items"], usual["items"], strict=True):
        assert now["sets"] <= then["sets"]
        assert now["load_kg"] is None or now["load_kg"] <= then["load_kg"]
    for values in ({"lighter_load_percent": 96}, {"lighter_sets_percent": 29}):
        send(demo, "PUT", "/settings", values, 422)


def test_a_saved_proposal_follows_the_week(demo: TestClient, on_day: Callable) -> None:
    saved = send(demo, "POST", SAVED, {"accept": True})
    assert saved["lighter"] is None
    assert get(demo, NEXT)["proposal"] == saved
    [week] = start(demo)["weeks"]
    found = get(demo, NEXT)
    assert found["regenerated"] == ["lighter_week_changed"]
    assert found["proposal"]["id"] is None and found["proposal"]["lighter"] is not None
    assert names(found["proposal"]) == names(saved)

    lighter = send(demo, "POST", SAVED, {"accept": True})
    assert lighter["lighter"] == {"load_percent": 90, "sets_percent": 60}
    assert get(demo, NEXT) == {
        "proposal": lighter,
        "regenerated": [],
        "changes": [],
        "profile": "hybrid",
        "plan": None,
    }
    # Its values are kept. Other shares give another one.
    send(demo, "PUT", "/settings", {"lighter_load_percent": 80})
    assert get(demo, NEXT)["regenerated"] == ["lighter_week_changed"]
    send(demo, "PUT", "/settings", {})
    assert get(demo, NEXT)["proposal"] == lighter
    # The day after the week the same proposal is an ordinary one again.
    on_day(LAST + timedelta(days=1))
    assert get(demo, NEXT)["regenerated"] == ["lighter_week_changed"]
    on_day(DAY)
    send(demo, "DELETE", f"{WEEKS}/{week['id']}")
    after = get(demo, NEXT)
    assert after["regenerated"] == ["lighter_week_changed"]
    assert after["proposal"]["lighter"] is None
    # The old one still says what it was.
    [first, _second] = get(demo, SAVED)
    assert first["lighter"] is not None and first["items"][0]["ordinary"] is not None


def test_a_week_over_logged_workouts_makes_a_new_proposal(
    demo: TestClient, on_day: Callable
) -> None:
    send(demo, "POST", SAVED, {"accept": True})
    [week] = start(demo, date(2026, 12, 8), date(2026, 12, 14))["weeks"]
    found = get(demo, NEXT)
    assert found["regenerated"] == ["lighter_week_changed"]
    # The workouts are read as lighter ones, and the next one is not in the week.
    assert found["proposal"]["lighter"] is None
    send(demo, "DELETE", f"{WEEKS}/{week['id']}")
    assert get(demo, NEXT)["regenerated"] == []


def test_a_workout_in_the_week_is_only_a_new_workout(demo: TestClient, on_day: Callable) -> None:
    start(demo)
    saved = send(demo, "POST", SAVED, {"accept": True})
    on_day(DAY + timedelta(days=1))
    squat = get(demo, "/exercises", q="Barbell Hip Thrust")[0]["id"]
    # From before the proposal, so it does not answer it.
    workout(demo, (DAY - timedelta(days=1)).isoformat(), {squat: 60})
    assert get(demo, NEXT)["regenerated"] == ["workouts_changed"]
    assert saved["lighter"] is not None


def test_a_swap_in_the_week_stays_lighter(demo: TestClient, on_day: Callable) -> None:
    start(demo)
    saved = send(demo, "POST", SAVED, {"accept": True})
    item = next(entry for entry in saved["items"] if entry["substitutes"])
    other = item["substitutes"][0]
    assert other["ordinary"]["sets"] > other["sets"]
    path = f"{SAVED}/{saved['id']}/swap"
    choice = {"item_id": item["id"], "exercise_id": other["group"]["exercise_id"]}
    found = send(demo, "POST", path, choice)
    new = next(
        entry
        for entry in found["items"]
        if entry["group"]["exercise_id"] == other["group"]["exercise_id"]
    )
    for field in ("sets", "load_kg", "target_rir", "ordinary"):
        assert new[field] == other[field]
    # Taken back meanwhile, the proposal can only be made again.
    [week] = get(demo, WEEKS)["weeks"]
    send(demo, "DELETE", f"{WEEKS}/{week['id']}")
    back = {"item_id": new["id"], "exercise_id": item["group"]["exercise_id"]}
    send(demo, "POST", path, back, 409)


def test_the_preview_of_a_profile_is_as_light_as_the_page(
    demo: TestClient, on_day: Callable
) -> None:
    start(demo)
    preview = get(demo, "/settings/profiles/strength/preview")
    page = get(demo, NEXT)["proposal"]
    assert [
        (item["exercise_name"], item["sets"], item["load_kg"]) for item in preview["workout_now"]
    ] == [(item["group"]["exercise_name"], item["sets"], item["load_kg"]) for item in page["items"]]
    assert all(item["target_rir"] >= 4 for item in preview["workout_then"])


# What the week does to later targets.


def targets(client: TestClient, day: date) -> dict[str, dict]:
    found = get(client, "/progression/next-session", as_of=day.isoformat())["groups"]
    return {
        json.dumps(item["group"], sort_keys=True): {
            name: item[name] for name in ("action", "target", "last_session")
        }
        for item in found
    }


def logged(item: dict) -> dict:
    """The exercise of a proposal as somebody trains it."""
    group = item["group"]
    reps = item["target_reps"] or item["rep_low"]
    done = {"set_type": "working", "status": "completed", "repetitions": reps, "rir": 4}
    done["weight_kg"] = 20 if item["needs_own_load"] else item["load_kg"]
    keys = ("exercise_id", "equipment_id", "loading_convention", "execution")
    return {key: group[key] for key in keys} | {"sets": [done] * item["sets"]}


def follow(client: TestClient, day: date, proposal: dict) -> dict:
    entries = [logged(item) for item in proposal["items"]]
    return send(
        client,
        "POST",
        "/workouts",
        {
            "title": "Synthetic lighter workout",
            "performed_on": day.isoformat(),
            "status": "completed",
            "exercises": entries,
        },
    )


def test_after_the_week_the_targets_are_those_from_before_it(
    demo: TestClient, on_day: Callable
) -> None:
    after = LAST + timedelta(days=1)
    before = targets(demo, after)
    start(demo)
    done = []
    for number in range(3):
        day = DAY + timedelta(days=2 * number)
        on_day(day)
        proposal = get(demo, NEXT, as_of=day.isoformat())["proposal"]
        assert proposal["lighter"] is not None
        done.append(follow(demo, day, proposal))
    on_day(after)
    found = targets(demo, after)
    trained = {entry["exercise_id"] for item in done for entry in item["exercises"]}
    assert len(trained) > 6
    for group, target in before.items():
        # A pause that the light workouts kept short is no longer a gap.
        if target["action"] in ("hold_after_gap", "recalibrate_break"):
            continue
        assert found[group] == target
    # The same workouts in an ordinary week would count, and change the targets.
    [week] = get(demo, WEEKS)["weeks"]
    assert week["workouts"] == 3
    send(demo, "DELETE", f"{WEEKS}/{week['id']}")
    assert targets(demo, after) != found


def test_records_map_and_volume_do_not_read_the_week(demo: TestClient, on_day: Callable) -> None:
    bench = get(demo, "/exercises", q=BENCH)[0]["id"]
    workout(demo, DAY.isoformat(), {bench: 200})
    reads = [
        f"/exercises/{bench}/records",
        f"/exercises/{bench}/strength",
        f"/exercises/{bench}/session-bests",
        "/analytics/muscle-volume",
        "/analytics/muscle-map",
        "/analytics/overview",
        "/dashboard",
        "/workouts",
    ]
    before = [get(demo, path) for path in reads]
    start(demo)
    assert [get(demo, path) for path in reads] == before


def test_moving_a_workout_or_the_week_decides_what_counts(
    client: TestClient, exercises: dict[str, str]
) -> None:
    bench = exercises[BENCH]
    for day in ("2026-10-05", "2026-10-12"):
        workout(client, day, {bench: 100})

    def target() -> tuple[str, float, int]:
        [found] = get(client, "/progression/next-session", as_of="2026-10-26")["groups"]
        return found["action"], found["target"]["load_kg"], found["target"]["target_reps"]

    ordinary = target()
    assert ordinary == ("increase_load", 102.5, 5)
    light = workout(client, "2026-10-19", {bench: 80})
    assert target() == ("increase_load", 82.5, 5)
    # A week entered afterwards.
    [week] = start(client, date(2026, 10, 19))["weeks"]
    assert target() == ordinary
    path = f"{WEEKS}/{week['id']}"
    send(client, "PUT", path, {"starts_on": "2026-10-20"})
    assert target() == ("increase_load", 82.5, 5)
    send(client, "PUT", path, {"starts_on": "2026-10-13", "ends_on": "2026-10-19"})
    assert target() == ordinary

    # A workout with a corrected date leaves the week, and comes back into it.
    entries = [
        {
            key: value
            for key, value in entry.items()
            if key not in ("exercise_name", "equipment_name")
        }
        for entry in light["exercises"]
    ]
    values = {key: light[key] for key in ("title", "status", "notes", "readiness", "revision")}
    moved = values | {"performed_on": "2026-10-20", "exercises": entries}
    revision = send(client, "PUT", f"/workouts/{light['id']}", moved)["revision"]
    assert target() == ("increase_load", 82.5, 5)
    back = moved | {"performed_on": "2026-10-18", "revision": revision}
    send(client, "PUT", f"/workouts/{light['id']}", back)
    assert target() == ordinary
    # One that is logged later for a day in the week is a lighter one too.
    workout(client, "2026-10-14", {bench: 70})
    assert target() == ordinary


def test_a_saved_target_waits_for_the_first_ordinary_workout(
    client: TestClient, exercises: dict[str, str]
) -> None:
    bench = exercises[BENCH]
    for day in ("2026-10-05", "2026-10-12"):
        workout(client, day, {bench: 100})
    [saved] = send(client, "POST", "/progression/recommendations", {"as_of": "2026-10-13"})["saved"]
    path = f"/progression/recommendations/{saved['id']}"
    workout(client, "2026-10-19", {bench: 80})
    assert get(client, path)["outcome"]["decision"] == "not_followed"
    start(client, date(2026, 10, 19))
    assert get(client, path)["outcome"]["status"] == "pending"
    [group] = get(client, "/progression/next-session", as_of="2026-10-20")["groups"]
    assert group["saved"]["matches_live"] is True
    workout(client, "2026-10-26", {bench: 102.5})
    outcome = get(client, path)["outcome"]
    assert (outcome["performed_on"], outcome["decision"]) == ("2026-10-26", "followed")


# With a plan.


def test_a_module_is_made_lighter_and_the_order_goes_on(demo: TestClient, on_day: Callable) -> None:
    plan = from_text(demo, THREE_DAYS)
    before = get(demo, NEXT)["proposal"]
    targets_before = get(demo, f"/plans/{plan['id']}/targets")
    start(demo)
    found = get(demo, NEXT)
    assert ordinary_part(found["proposal"]) == without_details(before)
    assert [item["sets"] for item in found["proposal"]["items"]] == [2, 2, 2, 2]
    # The target load and its steps stay those of an ordinary week.
    assert get(demo, f"/plans/{plan['id']}/targets") == targets_before
    for number, (module, then) in enumerate(["AB", "BC", "CA"]):
        day = DAY + timedelta(days=2 * number)
        on_day(day)
        saved = send(demo, "POST", SAVED, {"module": module, "accept": True})
        assert saved["lighter"] is not None and saved["plan"]["module"] == module
        assert get(demo, NEXT)["proposal"] == saved
        follow(demo, day, saved)
        assert get(demo, NEXT)["plan"]["next"] == then
    # The start load of an exercise that was never done is lighter too.
    press = next(item for item in saved["items"] if "Shoulder Press" in str(item["group"]))
    assert press["load_kg"] < press["ordinary"]["load_kg"]


def test_a_swap_in_a_module_stays_lighter(demo: TestClient, on_day: Callable) -> None:
    from_text(demo, THREE_DAYS)
    start(demo)
    saved = send(demo, "POST", SAVED, {"module": "A", "accept": True})
    item = saved["items"][0]
    other = item["substitutes"][0]
    choice = {"item_id": item["id"], "exercise_id": other["group"]["exercise_id"]}
    found = send(demo, "POST", f"{SAVED}/{saved['id']}/swap", choice)["items"][0]
    for field in ("sets", "load_kg", "target_rir", "ordinary"):
        assert found[field] == other[field]
    assert found["ordinary"]["sets"] == 4 and found["sets"] == 2


# Data for the next stages.


def test_lighter_weeks_are_counted_for_the_next_stages(demo: TestClient, on_day: Callable) -> None:
    def recorded() -> int:
        found = get(demo, "/data-progress")["counts"]
        return next(x["recorded"] for x in found if x["key"] == "lighter_weeks_or_breaks")

    before = recorded()
    start(demo, date(2026, 12, 8), date(2026, 12, 14))
    assert recorded() == before + 1
    start(demo)
    assert recorded() == before + 1


# Owners.


def test_the_weeks_stay_with_their_owner(
    client: TestClient, other_client: TestClient, exercises: dict[str, str]
) -> None:
    bench = exercises[BENCH]
    for owner in (client, other_client):
        for day, load in (("2026-10-05", 100), ("2026-10-12", 100), ("2026-10-19", 80)):
            workout(owner, day, {bench: load})
    reads = ("/progression/next-session", NEXT)

    def snapshot(owner: TestClient) -> list[dict]:
        return [get(owner, path, as_of="2026-10-24") for path in reads]

    before = snapshot(client)
    [week] = start(other_client, date(2026, 10, 19))["weeks"]
    assert snapshot(client) == before != snapshot(other_client)
    assert get(client, WEEKS)["weeks"] == []
    for method, path, payload in (
        ("PUT", f"{WEEKS}/{week['id']}", {"starts_on": "2026-10-20"}),
        ("POST", f"{WEEKS}/{week['id']}/end", None),
        ("DELETE", f"{WEEKS}/{week['id']}", None),
        ("DELETE", f"{WEEKS}/{uuid4()}", None),
    ):
        answer = send(client, method, path, payload, 404)
        assert answer == {"detail": "Lighter week not found."}
    # The same days are free for everybody else.
    start(client, date(2026, 10, 19))
    assert len(get(other_client, WEEKS)["weeks"]) == 1


# Export and import.


def test_the_file_carries_the_weeks_and_the_shares(
    demo: TestClient,
    on_day: Callable,
    database_factory: Callable[[str], Settings],
    client_factory: Callable[[Settings], TestClient],
) -> None:
    start(demo)
    start(demo, date(2026, 12, 8), date(2026, 12, 14))
    send(demo, "PUT", "/settings", {"lighter_load_percent": 85, "lighter_sets_percent": 50})
    send(demo, "POST", SAVED, {"accept": True})
    content = exported(demo)
    other = client_factory(database_factory("second.sqlite3"))
    assert imported(other, content)["lighter_weeks"]["added"] == 2
    for path in (WEEKS, NEXT, SAVED, "/progression/next-session"):
        assert get(other, path) == get(demo, path), path
    assert get(other, "/settings")["own"] == get(demo, "/settings")["own"]
    again = imported(other, content)["lighter_weeks"]
    assert (again["added"], again["present"], again["different"]) == (0, 2, 0)


def test_a_week_of_the_file_that_shares_days_with_one_here_is_left_out(
    client: TestClient,
    database_factory: Callable[[str], Settings],
    client_factory: Callable[[Settings], TestClient],
) -> None:
    for first in ("2026-10-05", "2026-10-19", "2026-11-02"):
        start(client, date.fromisoformat(first))
    other = client_factory(database_factory("second.sqlite3"))
    # The same days, then two weeks around the second one, and nothing near the third.
    for first in ("2026-10-05", "2026-10-14", "2026-10-21"):
        start(other, date.fromisoformat(first))
    before = get(other, WEEKS)["weeks"]
    found = imported(other, exported(client))["lighter_weeks"]
    assert (found["added"], found["present"], found["different"]) == (1, 1, 1)
    after = get(other, WEEKS)["weeks"]
    assert [item["starts_on"] for item in after] == ["2026-11-02"] + [
        item["starts_on"] for item in before
    ]


def test_a_file_from_before_is_read_and_a_wrong_week_is_refused(client: TestClient) -> None:
    start(client, date(2026, 10, 5))
    data = exported(client)
    older = json.loads(json.dumps(data))
    del older["tables"]["lighter_weeks"]
    assert imported(client, older)["lighter_weeks"]["rows"] == 0
    [row] = data["tables"]["lighter_weeks"]
    row["ends_on"] = "2026-10-12"
    response = client.post(
        f"{API}/transfer/data",
        content=json.dumps(data),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert response.json()["detail"].startswith("lighter_weeks, row 1: ")


def test_the_database_refuses_a_longer_week(client: TestClient, settings: Settings) -> None:
    start(client, date(2026, 10, 5))
    engine = make_engine(settings)
    try:
        with Session(engine) as session:
            week = session.scalar(select(LighterWeek))
            week.ends_on = date(2026, 10, 12)
            with pytest.raises(Exception, match="ck_lighter_weeks_days"):
                session.flush()
    finally:
        engine.dispose()
