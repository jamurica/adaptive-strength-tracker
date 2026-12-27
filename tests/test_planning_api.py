"""The next workout through the API: live and saved proposals, decisions, outcomes and gyms.

Synthetic history only. The two workouts alternate every third day, so nothing is repeated.
"""

from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, date, datetime, time, timedelta

import pytest
from ast_app import next_workout
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.models import ModelVersion, PlanProposal, PlanProposalItem
from ast_app.planning import DEFAULT_PLAN_CONFIG
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

API = "/api/v1"
NEXT = "/planning/next-workout"
SAVED = "/planning/proposals"
DAY = date(2026, 11, 30)
UPPER_A = {
    "Leg Press": (100, 10),
    "Barbell Bench Press": (80, 6),
    "Seated Cable Row": (50, 10),
    "Dumbbell Biceps Curl": (12, 10),
}
UPPER_B = {
    "Barbell Romanian Deadlift": (80, 10),
    "Incline Dumbbell Press": (26, 10),
    "Lat Pulldown": (60, 10),
    "Cable Triceps Pushdown": (25, 10),
}


@pytest.fixture
def catalog(client: TestClient, run_seed: Callable[[], int]) -> dict[str, dict]:
    assert run_seed() == 121
    found = client.get(f"{API}/exercises", params={"limit": 200}).json()
    return {item["canonical_name"]: item for item in found}


def log(
    client: TestClient,
    catalog: dict[str, dict],
    day: date,
    entries: dict[str, tuple[float | None, int]],
    *,
    equipment: dict[str, str] | None = None,
    set_type: str = "working",
) -> dict:
    response = client.post(
        f"{API}/workouts",
        json={
            "title": f"Synthetic {day.isoformat()}",
            "performed_on": day.isoformat(),
            "status": "completed",
            "exercises": [
                {
                    "exercise_id": catalog[name]["id"],
                    "equipment_id": (equipment or {}).get(name),
                    "loading_convention": catalog[name]["loading_convention"],
                    "execution": catalog[name]["execution"],
                    "sets": [
                        {
                            "set_type": set_type,
                            "status": "completed",
                            "weight_kg": weight,
                            "repetitions": reps,
                        }
                    ]
                    * 3,
                }
                for name, (weight, reps) in entries.items()
            ],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def history(client: TestClient, catalog: dict[str, dict]) -> list[dict]:
    """Ten workouts, the last one three days before DAY."""
    return [
        log(client, catalog, DAY - timedelta(days=3 * n), (UPPER_A, UPPER_B)[n % 2])
        for n in range(10, 0, -1)
    ]


def get(client: TestClient, path: str, **params: object) -> dict | list:
    response = client.get(f"{API}{path}", params=params)
    assert response.status_code == 200, (path, response.text)
    return response.json()


def post(client: TestClient, path: str, payload: dict | None = None, status: int = 200) -> dict:
    response = client.post(f"{API}{path}", json=payload)
    assert response.status_code == status, (path, response.text)
    return response.json()


def upcoming(client: TestClient, **params: object) -> dict:
    return get(client, NEXT, **({"as_of": DAY.isoformat()} | params))


def save(client: TestClient, day: date = DAY, **payload: object) -> dict:
    return post(client, SAVED, {"as_of": day.isoformat(), **payload}, 201)


def names(proposal: dict) -> list[str]:
    return [item["group"]["exercise_name"] for item in proposal["items"]]


def ids(proposal: dict) -> list[str]:
    return [item["group"]["exercise_id"] for item in proposal["items"]]


def count(settings: Settings, model: type) -> int:
    engine = make_engine(settings)
    try:
        with Session(engine) as session:
            return session.scalar(select(func.count()).select_from(model))
    finally:
        engine.dispose()


def set_saved(settings: Settings, proposal: dict, day: date, at: time = time(12)) -> None:
    """Pretend that a proposal was saved at this local time. The history lies in the past."""
    engine = make_engine(settings)
    try:
        with Session(engine) as session:
            session.execute(
                update(PlanProposal)
                .where(PlanProposal.id == proposal["id"])
                .values(created_at=datetime.combine(day, at).astimezone(UTC))
            )
            session.commit()
    finally:
        engine.dispose()


def outcome_day(client: TestClient, proposal: dict) -> str | None:
    outcome = get(client, f"{SAVED}/{proposal['id']}")["outcome"]
    return outcome and outcome["performed_on"]


def test_a_live_proposal_fills_the_skeleton_and_writes_nothing(
    client: TestClient, settings: Settings, history: list[dict]
) -> None:
    result = upcoming(client, exercises=5)
    proposal = result["proposal"]
    assert (proposal["id"], proposal["status"], proposal["outcome"]) == (None, None, None)
    assert (proposal["as_of"], proposal["version"]) == ("2026-11-30", "ast-plan-v3")
    assert (result["regenerated"], result["changes"]) == ([], [])
    assert proposal["size"] == {
        "exercises": 5,
        "sets": 3,
        "sessions_per_week": 2.3,
        "workouts": 8,
        "exercises_chosen": True,
        "sets_chosen": False,
        "exercises_from_settings": False,
        "sets_from_settings": False,
        "sets_from_profile": False,
    }
    assert sorted(item["place"] for item in proposal["items"]) == [
        "arms_shoulders",
        "back",
        "chest",
        "free",
        "legs_glutes",
    ]
    for item in proposal["items"]:
        assert item["reasons"] and len(item["substitutes"]) <= 2
        # A load comes from the history of the same exercise or not at all.
        known = item["group"]["exercise_name"] in UPPER_A | UPPER_B
        assert known == (item["load_kg"] is not None)
    regions = {item["slug"]: item for item in proposal["regions"]}
    assert len(regions) == 15 and regions["chest"]["planned_sets"] == 3
    assert regions["chest"]["weekly_sets"] > 0 < regions["chest"]["weekly_target"]
    assert count(settings, PlanProposal) == count(settings, ModelVersion) == 0


def test_the_target_equals_next_session(client: TestClient, history: list[dict]) -> None:
    groups = get(client, "/progression/next-session", as_of=DAY.isoformat())["groups"]
    targets = {item["group"]["exercise_id"]: item["target"] for item in groups}
    checked = 0
    for item in upcoming(client)["proposal"]["items"]:
        target = targets.get(item["group"]["exercise_id"])
        if target:
            checked += 1
            assert {key: item[key] for key in target} == target
    assert checked >= 2


def test_without_any_history_the_default_size_and_basic_exercises_are_used(
    client: TestClient, catalog: dict[str, dict]
) -> None:
    proposal = get(client, NEXT)["proposal"]
    assert proposal["as_of"] == date.today().isoformat()
    assert len(proposal["items"]) == 5 and proposal["size"]["workouts"] == 0
    assert all(item["load_kg"] is None for item in proposal["items"])
    assert "default_size" in {note["code"] for note in proposal["notes"]}


def test_a_day_with_a_workout_moves_the_default_date_on(
    client: TestClient, catalog: dict[str, dict]
) -> None:
    today = date.today()
    for days in (6, 3, 0):
        log(client, catalog, today - timedelta(days=days), UPPER_A)
    assert get(client, NEXT)["proposal"]["as_of"] == (today + timedelta(days=3)).isoformat()


def test_a_date_before_the_first_weeks_of_the_calendar_is_refused(client: TestClient) -> None:
    for call in (
        client.get(f"{API}{NEXT}", params={"as_of": "0001-01-02"}),
        client.post(f"{API}{SAVED}", json={"as_of": "0001-01-02"}),
    ):
        assert call.status_code == 422 and "reference date" in call.json()["detail"]
    for day in ("0001-02-01", "9999-12-31"):
        assert client.get(f"{API}{NEXT}", params={"as_of": day}).status_code == 200


@pytest.mark.parametrize(
    "params",
    [{"exercises": 0}, {"exercises": 11}, {"sets": 0}, {"sets": 7}, {"gym": "x"}, {"as_of": "x"}],
)
def test_invalid_choices_are_refused(client: TestClient, params: dict) -> None:
    assert client.get(f"{API}{NEXT}", params=params).status_code == 422


def test_a_saved_proposal_is_shown_again_with_its_size(
    client: TestClient,
    settings: Settings,
    history: list[dict],
    set_today: Callable[..., None],
) -> None:
    set_today(DAY, next_workout)
    live = upcoming(client, exercises=6)["proposal"]
    saved = save(client, exercises=6, expected=ids(live))
    assert (saved["status"], saved["decided_at"]) == ("proposed", None)
    for key in ("as_of", "version", "gym", "size", "notes", "regions"):
        assert saved[key] == live[key], key
    unsaved = {"id": None}
    assert [item | unsaved for item in saved["items"]] == live["items"]
    # A visit without choices, today or on the same date, returns the same record.
    for result in (get(client, NEXT), upcoming(client)):
        assert (result["proposal"]["id"], result["regenerated"]) == (saved["id"], [])
        assert result["proposal"] == saved
    assert get(client, f"{SAVED}/{saved['id']}") == saved
    assert count(settings, ModelVersion) == 1


def test_a_proposal_is_made_again_for_a_new_size_date_or_edited_workout(
    client: TestClient, history: list[dict]
) -> None:
    saved = save(client)
    result = upcoming(client, exercises=6)
    assert result["proposal"]["id"] is None and result["regenerated"] == ["size_changed"]
    kept = {item["exercise_name"] for item in result["changes"] if item["change"] == "kept"}
    assert kept == set(names(saved)) & set(names(result["proposal"]))
    later = (DAY + timedelta(days=1)).isoformat()
    assert get(client, NEXT, as_of=later)["regenerated"] == ["date_changed"]
    # An edit of an old workout changes the history, although no workout is new.
    old = get(client, f"/workouts/{history[-1]['id']}")
    old["exercises"][0]["sets"][0]["repetitions"] = 12
    for key in ("id", "created_at", "updated_at"):
        old.pop(key, None)
    payload = {
        key: old[key] for key in ("title", "performed_on", "status", "notes", "revision")
    } | {
        "exercises": [
            {
                "id": entry["id"],
                "exercise_id": entry["exercise_id"],
                "loading_convention": entry["loading_convention"],
                "execution": entry["execution"],
                "sets": [
                    {
                        name: value
                        for name, value in item.items()
                        if name in {"id", "set_type", "status", "weight_kg", "repetitions", "rir"}
                    }
                    for item in entry["sets"]
                ],
            }
            for entry in old["exercises"]
        ]
    }
    response = client.put(f"{API}/workouts/{history[-1]['id']}", json=payload)
    assert response.status_code == 200, response.text
    assert upcoming(client)["regenerated"] == ["workouts_changed"]
    item = saved["items"][0]
    swap = {
        "item_id": item["id"],
        "exercise_id": item["substitutes"][0]["group"]["exercise_id"],
    }
    assert "Make a new one" in post(client, f"{SAVED}/{saved['id']}/swap", swap, 409)["detail"]


def test_a_changed_result_or_a_later_workout_refuses_the_save(
    client: TestClient, settings: Settings, history: list[dict]
) -> None:
    expected = ids(upcoming(client)["proposal"])
    body = {"as_of": DAY.isoformat(), "expected": expected[::-1]}
    assert "changed meanwhile" in post(client, SAVED, body, 409)["detail"]
    early = {"as_of": (DAY - timedelta(days=5)).isoformat()}
    assert "already logged on 2026-11-27" in post(client, SAVED, early, 422)["detail"]
    assert count(settings, PlanProposal) == 0


def test_a_new_save_replaces_a_proposal_that_was_not_trained(
    client: TestClient, history: list[dict]
) -> None:
    first, second = save(client), save(client, exercises=6, accept=True)
    assert second["status"] == "accepted" and second["decided_at"]
    listed = get(client, SAVED)
    assert [(item["id"], item["status"]) for item in listed] == [
        (second["id"], "accepted"),
        (first["id"], "superseded"),
    ]
    assert (
        "replaced by a later one"
        in post(client, f"{SAVED}/{first['id']}/accept", status=409)["detail"]
    )


def test_accepting_twice_changes_nothing(client: TestClient, history: list[dict]) -> None:
    saved = save(client)
    accepted = post(client, f"{SAVED}/{saved['id']}/accept")
    assert accepted["status"] == "accepted" and accepted["decided_at"]
    assert post(client, f"{SAVED}/{saved['id']}/accept") == accepted


def test_a_swap_keeps_the_rest_and_can_be_taken_back(
    client: TestClient, settings: Settings, history: list[dict]
) -> None:
    saved = save(client, exercises=5)
    path = f"{SAVED}/{saved['id']}/swap"
    index = next(i for i, item in enumerate(saved["items"]) if item["place"] == "chest")
    chest = saved["items"][index]
    offered = chest["substitutes"][0]
    changed = post(
        client, path, {"item_id": chest["id"], "exercise_id": offered["group"]["exercise_id"]}
    )
    assert changed["status"] == "modified"
    now = changed["items"][index]
    assert now["place"] == "chest" and now["id"] != chest["id"]
    # The substitute brings its own target, never the load of the exercise it replaces.
    for key in ("group", "sets", "rep_low", "rep_high", "target_reps", "load_kg"):
        assert now[key] == offered[key], key
    assert [item["exercise_name"] for item in now["replaced"]] == [chest["group"]["exercise_name"]]
    others = [i for i in range(5) if i != index]
    assert [names(changed)[i] for i in others] == [names(saved)[i] for i in others]
    offered_now = {
        found["group"]["exercise_id"] for item in changed["items"] for found in item["substitutes"]
    }
    assert offered_now.isdisjoint(ids(changed))

    back = post(client, path, {"item_id": now["id"], "exercise_id": chest["group"]["exercise_id"]})
    assert names(back) == names(saved)
    assert back["items"][index]["load_kg"] == chest["load_kg"]
    assert count(settings, PlanProposalItem) == 7
    assert upcoming(client)["proposal"] == back

    curl = {"item_id": back["items"][index]["id"], "exercise_id": ids(saved)[others[0]]}
    assert "offered substitutes" in post(client, path, curl, 422)["detail"]
    gone = {"item_id": chest["id"], "exercise_id": offered["group"]["exercise_id"]}
    assert post(client, path, gone, 404)["detail"] == "Exercise not found in this proposal."


def test_a_rejection_with_exercises_to_avoid_changes_the_next_proposal(
    client: TestClient, history: list[dict]
) -> None:
    saved = save(client, exercises=5)
    chest = next(item for item in saved["items"] if item["place"] == "chest")
    path = f"{SAVED}/{saved['id']}/reject"
    foreign = {"avoid": ["00000000-0000-4000-8000-00000000aaaa"]}
    assert "Only exercises of this proposal" in post(client, path, foreign, 422)["detail"]
    body = {"reason": "  The bench is always taken  ", "avoid": [chest["group"]["exercise_id"]]}
    rejected = post(client, path, body)
    assert (rejected["status"], rejected["decision_reason"], rejected["outcome"]) == (
        "rejected",
        "The bench is always taken",
        None,
    )
    assert [item["place"] for item in rejected["items"] if item["avoided"]] == ["chest"]
    result = upcoming(client, exercises=5)
    assert result["proposal"]["id"] is None and result["regenerated"] == []
    assert chest["group"]["exercise_name"] not in names(result["proposal"])
    post(client, path, {}, 409)


def test_rejecting_the_only_own_exercise_brings_a_basic_one_and_then_the_catalog(
    client: TestClient, catalog: dict[str, dict]
) -> None:
    own = {name: entry for name, entry in UPPER_A.items() if name != "Barbell Bench Press"}
    for n in range(8, 0, -1):
        entries = UPPER_B if n % 2 else own
        log(client, catalog, DAY - timedelta(days=3 * n), entries)
    primary = {
        name
        for name, entry in catalog.items()
        if any(m["muscle"] == "pectorals" and m["role"] == "primary" for m in entry["muscles"])
    }
    seen = []
    for _ in range(6):
        saved = save(client, exercises=5)
        chest = next(item for item in saved["items"] if item["place"] == "chest")
        seen.append(chest["group"]["exercise_name"])
        body = {"avoid": [chest["group"]["exercise_id"]]}
        post(client, f"{SAVED}/{saved['id']}/reject", body)
    # Six different exercises: the own one, the three basic ones, then two of the catalog.
    basic = {
        "Barbell Bench Press",
        "Flat Dumbbell Bench Press",
        "Push-Up",
    }
    assert seen[0] == "Incline Dumbbell Press"
    assert set(seen[1:4]) == basic
    assert not set(seen[4:]) & {*basic, seen[0]} and len(set(seen)) == 6
    assert set(seen) <= primary


def test_the_first_workout_after_a_proposal_gives_its_outcome(
    client: TestClient, settings: Settings, catalog: dict[str, dict], history: list[dict]
) -> None:
    saved = save(client, exercises=5, accept=True)
    set_saved(settings, saved, DAY - timedelta(days=2))
    items = {item["place"]: item for item in saved["items"]}
    # Entered later for an earlier date: the proposal keeps waiting.
    log(client, catalog, DAY - timedelta(days=40), {"Barbell Bench Press": (70, 6)})
    assert get(client, f"{SAVED}/{saved['id']}")["outcome"] is None
    # Two as planned, the chest exercise by its substitute, one more that nobody planned.
    substitute = items["chest"]["substitutes"][0]["group"]["exercise_name"]
    done = {
        items["legs_glutes"]["group"]["exercise_name"]: (100, 10),
        items["back"]["group"]["exercise_name"]: (50, 10),
        substitute: (20, 10),
        "Dumbbell Shrug": (20, 10),
    }
    # A day earlier than proposed is still the workout after the proposal.
    workout = log(client, catalog, DAY - timedelta(days=1), done)
    shown = get(client, f"{SAVED}/{saved['id']}")
    outcome = shown["outcome"]
    assert (outcome["workout_id"], outcome["workout_title"]) == (workout["id"], workout["title"])
    assert (outcome["trained"], outcome["substituted"], outcome["not_trained"]) == (2, 1, 2)
    assert outcome["added"] == ["Dumbbell Shrug"]
    found = {item["place"]: (item["outcome"], item["trained_instead"]) for item in shown["items"]}
    assert found["legs_glutes"] == ("trained", None)
    assert found["chest"] == ("substituted", substitute)
    assert found["arms_shoulders"] == ("not_trained", None)
    # It is history now: nothing can be decided, and a new proposal explains what changed.
    for action, body in (("accept", None), ("reject", {})):
        detail = post(client, f"{SAVED}/{saved['id']}/{action}", body, 409)["detail"]
        assert detail == "A workout already followed this proposal."
    result = get(client, NEXT, as_of=(DAY + timedelta(days=2)).isoformat())
    assert result["proposal"]["id"] is None
    assert "workouts_changed" in result["regenerated"]
    gone = {item["exercise_name"]: item["why"] for item in result["changes"] if item["why"]}
    assert set(gone.values()) <= {"trained", "replaced", "trained_recently", "repeated"}
    # A new save keeps the trained one as it is.
    save(client, DAY + timedelta(days=2))
    assert [item["status"] for item in get(client, SAVED)] == ["proposed", "accepted"]
    # Without the workout, the proposal waits again.
    assert client.delete(f"{API}/workouts/{workout['id']}").status_code == 204
    assert get(client, f"{SAVED}/{saved['id']}")["outcome"] is None


def test_the_usual_way_from_a_proposal_to_pasted_notes_and_the_next_proposal(
    client: TestClient, settings: Settings, history: list[dict]
) -> None:
    """The main use (DECISIONS 078): look the proposal up, train with a notebook, paste the notes."""
    saved = save(client, exercises=5, accept=True)
    set_saved(settings, saved, DAY)
    lines = {
        item["group"]["exercise_name"]: "8, 8, 7"
        if item["group"]["loading_convention"] == "bodyweight"
        else "40x8, 40x8, 40x7"
        for item in saved["items"][:-1]
    }
    day = DAY + timedelta(days=1)
    notes = "\n".join([f"{day:%d.%m} Synthetic gym", *(f"{a}: {b}" for a, b in lines.items())])
    text = {"text": notes, "year": day.year, "today": (day + timedelta(days=1)).isoformat()}
    assert post(client, "/notebook/preview", text)["can_import"] is True
    assert post(client, "/notebook/import", text, 201)

    shown = get(client, f"{SAVED}/{saved['id']}")
    assert shown["outcome"]["performed_on"] == day.isoformat()
    assert (shown["outcome"]["trained"], shown["outcome"]["not_trained"]) == (4, 1)
    result = get(client, NEXT, as_of=(day + timedelta(days=2)).isoformat())
    assert result["proposal"]["id"] is None
    assert "workouts_changed" in result["regenerated"]


def test_a_workout_entered_late_counts_by_its_date_not_by_its_entry(
    client: TestClient, settings: Settings, catalog: dict[str, dict], history: list[dict]
) -> None:
    # The last known workout was on DAY - 3 and the proposal for DAY is saved on DAY - 1.
    saved = save(client, exercises=5, accept=True)
    set_saved(settings, saved, DAY - timedelta(days=1))
    # A forgotten workout from before the day of saving is history, not an outcome.
    log(client, catalog, DAY - timedelta(days=2), {"Dumbbell Shrug": (20, 10)})
    assert outcome_day(client, saved) is None
    result = upcoming(client)
    assert result["regenerated"] == ["workouts_changed"]
    # The proposal still waits, so its size stays and a new one may replace it.
    assert result["proposal"]["size"]["exercises_chosen"] is True
    # A workout that followed the proposal counts, although it is entered after a later one.
    log(client, catalog, DAY + timedelta(days=3), UPPER_A)
    assert outcome_day(client, saved) == (DAY + timedelta(days=3)).isoformat()
    log(client, catalog, DAY, UPPER_B)
    assert outcome_day(client, saved) == DAY.isoformat()


@pytest.mark.parametrize("better_first", [True, False])
def test_of_two_workouts_of_one_day_the_better_fit_is_the_outcome(
    client: TestClient,
    settings: Settings,
    catalog: dict[str, dict],
    history: list[dict],
    better_first: bool,
) -> None:
    saved = save(client, exercises=5, accept=True)
    set_saved(settings, saved, DAY)
    as_proposed = {
        item["group"]["exercise_name"]: (
            None if item["group"]["loading_convention"] == "bodyweight" else 20,
            10,
        )
        for item in saved["items"][:3]
    }
    small = {"Dumbbell Shrug": (20, 10)}

    def outcome() -> dict:
        return get(client, f"{SAVED}/{saved['id']}")["outcome"]

    entries = (as_proposed, small) if better_first else (small, as_proposed)
    done = [log(client, catalog, DAY, item) for item in entries]
    better = done[0 if better_first else 1]
    assert (outcome()["workout_id"], outcome()["trained"]) == (better["id"], 3)
    # Another one that fits as well is no reason to change: the first one entered stays.
    log(client, catalog, DAY, as_proposed)
    assert outcome()["workout_id"] == better["id"]
    # The day goes before the fit.
    log(client, catalog, DAY + timedelta(days=1), as_proposed)
    assert client.delete(f"{API}/workouts/{better['id']}").status_code == 204
    assert outcome()["performed_on"] == DAY.isoformat()


def test_a_workout_of_the_day_of_saving_counts_in_local_time(
    client: TestClient, settings: Settings, catalog: dict[str, dict], history: list[dict]
) -> None:
    saved = save(client)
    log(client, catalog, DAY, UPPER_A)
    # Just after midnight and just before it: the local day decides, not the stored UTC instant.
    for day, at, counts in (
        (DAY, time(0, 5), True),
        (DAY, time(23, 55), True),
        (DAY + timedelta(days=1), time(0, 5), False),
    ):
        set_saved(settings, saved, day, at)
        assert (outcome_day(client, saved) == DAY.isoformat()) is counts, (day, at)


def test_a_late_entry_can_change_the_outcome_of_an_older_proposal_only_after_it_was_saved(
    client: TestClient, settings: Settings, catalog: dict[str, dict], history: list[dict]
) -> None:
    def day(number: int) -> date:
        return DAY + timedelta(days=number)

    older = save(client, day(0), accept=True)
    set_saved(settings, older, day(0))
    log(client, catalog, day(2), UPPER_A)
    newer = save(client, day(6), accept=True)
    set_saved(settings, newer, day(4))
    log(client, catalog, day(6), UPPER_B)

    def outcomes() -> list[str | None]:
        return [outcome_day(client, older), outcome_day(client, newer)]

    assert outcomes() == [day(2).isoformat(), day(6).isoformat()]
    # Between the outcome of the older one and the saving of the newer one: neither changes.
    log(client, catalog, day(3), {"Dumbbell Shrug": (20, 10)})
    assert outcomes() == [day(2).isoformat(), day(6).isoformat()]
    # Each proposal is followed by the first workout from its day of saving on.
    log(client, catalog, day(5), {"Dumbbell Shrug": (20, 10)})
    assert outcomes() == [day(2).isoformat(), day(5).isoformat()]
    log(client, catalog, day(1), {"Dumbbell Shrug": (20, 10)})
    assert outcomes() == [day(1).isoformat(), day(5).isoformat()]
    assert [item["status"] for item in get(client, SAVED)] == ["accepted", "accepted"]


def test_a_proposal_of_the_first_rules_stays_readable_and_gets_an_outcome(
    client: TestClient,
    settings: Settings,
    catalog: dict[str, dict],
    history: list[dict],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # ast-plan-v1 had calves and adductors in the place for legs.
    legs, *rest = DEFAULT_PLAN_CONFIG.skeleton
    legs = replace(legs, regions=(*legs.regions, "adductors", "calves"))
    first = replace(DEFAULT_PLAN_CONFIG, version="ast-plan-v1", skeleton=(legs, *rest))
    with monkeypatch.context() as patch:
        patch.setattr(next_workout, "CONFIG", first)
        saved = save(client, exercises=5)
    set_saved(settings, saved, DAY - timedelta(days=1))
    assert saved["version"] == "ast-plan-v1"
    assert get(client, f"{SAVED}/{saved['id']}")["version"] == "ast-plan-v1"
    result = upcoming(client)
    assert result["regenerated"] == ["rules_changed"]
    assert result["proposal"]["version"] == "ast-plan-v3"
    # Its exercises cannot be exchanged under other rules, but it can still be decided.
    item = saved["items"][0]
    swap = {
        "item_id": item["id"],
        "exercise_id": item["substitutes"][0]["group"]["exercise_id"],
    }
    assert "the rules changed" in post(client, f"{SAVED}/{saved['id']}/swap", swap, 409)["detail"]
    assert post(client, f"{SAVED}/{saved['id']}/accept")["status"] == "accepted"
    # A saved proposal of the current rules stands next to the first rules version.
    log(client, catalog, DAY, UPPER_A)
    assert outcome_day(client, saved) == DAY.isoformat()
    assert save(client, DAY + timedelta(days=2))["version"] == "ast-plan-v3"
    assert count(settings, ModelVersion) == 2


def test_a_gym_limits_the_exercises_to_its_equipment(
    client: TestClient, catalog: dict[str, dict], history: list[dict]
) -> None:
    press = post(
        client,
        "/equipment",
        {
            "name": "Synthetic press",
            "gym_name": "Synthetic gym",
            "equipment_type": "machine",
            "loading_convention": "total",
            "execution": "bilateral",
        },
        201,
    )
    log(
        client,
        catalog,
        DAY - timedelta(days=40),
        {"Leg Press": (90, 10)},
        equipment={"Leg Press": press["id"]},
    )
    [gym] = get(client, "/planning/gyms")
    assert (gym["name"], gym["assumed"], gym["devices"]) == ("Synthetic gym", True, 1)
    assert gym["equipment_types"] == ["barbell", "dumbbell", "bodyweight"]
    proposal = upcoming(client, gym=gym["id"])["proposal"]
    assert proposal["gym"] == {"id": gym["id"], "name": "Synthetic gym"}
    types = {item["id"]: item["equipment_type"] for item in catalog.values()}
    for item in proposal["items"]:
        group = item["group"]
        here = group["equipment_id"] == press["id"]
        assert here or types[group["exercise_id"]] in gym["equipment_types"]

    saved = save(client, gym_id=gym["id"])
    assert upcoming(client)["proposal"]["id"] == saved["id"]
    assert upcoming(client, gym="any")["regenerated"] == ["gym_changed"]
    # A substitute does not need equipment that the gym lacks, so no cable exercise is offered.
    for item in proposal["items"]:
        for found in item["substitutes"]:
            group = found["group"]
            here = group["equipment_id"] == press["id"]
            assert here or types[group["exercise_id"]] in gym["equipment_types"]
    # The owner's chest exercises are there, so no new one is proposed.
    [chest] = [item for item in proposal["items"] if item["place"] == "chest"]
    assert chest["group"]["exercise_name"] in UPPER_A | UPPER_B

    path = f"{API}/planning/gyms/{gym['id']}/equipment-types"
    changed = client.put(path, json={"equipment_types": ["dumbbell", "cable", "dumbbell"]})
    assert changed.status_code == 200, changed.text
    assert (changed.json()["equipment_types"], changed.json()["assumed"]) == (
        ["dumbbell", "cable"],
        False,
    )
    assert client.put(path, json={"equipment_types": []}).status_code == 422
    # Another list of the same gym makes a new proposal, without barbell exercises.
    result = upcoming(client)
    assert result["regenerated"] == ["gym_changed"]
    offered = {types[i] for i in ids(result["proposal"])}
    assert offered <= {"dumbbell", "cable", "machine"}


def test_a_merge_moves_the_exercises_of_saved_proposals(
    client: TestClient, catalog: dict[str, dict], history: list[dict]
) -> None:
    saved = save(client)
    [source] = [item for item in saved["items"] if item["place"] == "chest"]
    target = catalog["Smith Machine Bench Press"]
    post(
        client,
        f"/exercises/{source['group']['exercise_id']}/merge",
        {"target_id": target["id"]},
    )
    shown = get(client, f"{SAVED}/{saved['id']}")
    assert target["id"] in ids(shown) and source["group"]["exercise_id"] not in ids(shown)


def test_a_merged_substitute_can_still_be_swapped_in(
    client: TestClient, catalog: dict[str, dict], history: list[dict]
) -> None:
    saved = save(client, exercises=5)
    index, item = next(
        (index, item) for index, item in enumerate(saved["items"]) if item["place"] == "back"
    )
    source, other = item["substitutes"]
    # Neither was logged, so the history and with it the saved proposal stay as they are.
    assert source["load_kg"] is None
    target = catalog["Dumbbell Seal Row"]
    assert target["id"] not in {found["group"]["exercise_id"] for found in item["substitutes"]}
    path = f"/exercises/{source['group']['exercise_id']}/merge"
    post(client, path, {"target_id": target["id"]})
    shown = upcoming(client)["proposal"]
    assert shown["id"] == saved["id"]
    offered = [found["group"]["exercise_id"] for found in shown["items"][index]["substitutes"]]
    assert offered == [target["id"], other["group"]["exercise_id"]]
    swap = {"item_id": item["id"], "exercise_id": target["id"]}
    assert target["id"] in ids(post(client, f"{SAVED}/{saved['id']}/swap", swap))
    # A substitute merged into the exercise itself, or into the other substitute, is dropped.
    path = f"/exercises/{other['group']['exercise_id']}/merge"
    post(client, path, {"target_id": target["id"]})
    for entry in get(client, f"{SAVED}/{saved['id']}")["items"]:
        found = [entry["group"], *(substitute["group"] for substitute in entry["substitutes"])]
        listed = [group["exercise_id"] for group in found]
        assert len(set(listed)) == len(listed)
        assert other["group"]["exercise_id"] not in listed


def test_two_exercises_merged_into_one_make_a_new_proposal(
    client: TestClient, catalog: dict[str, dict]
) -> None:
    # Without a history the merge changes no logged set, only the proposal.
    saved = save(client, exercises=5)
    first, second = (item["group"]["exercise_id"] for item in saved["items"][:2])
    post(client, f"/exercises/{first}/merge", {"target_id": second})
    result = upcoming(client)
    assert result["regenerated"] == ["exercises_merged"]
    assert len(set(ids(result["proposal"]))) == 5
    # Rejecting the old one marks the exercise in both places.
    rejected = post(client, f"{SAVED}/{saved['id']}/reject", {"avoid": [second]})
    assert [item["avoided"] for item in rejected["items"]] == [True, True, False, False, False]


def test_a_swap_renews_the_notes(client: TestClient, catalog: dict[str, dict]) -> None:
    # Two calf raises in the catalog: after one is swapped in, the other is its substitute.
    calves = {"Dumbbell Standing Calf Raise": (20, 12), "Machine Standing Calf Raise": (40, 12)}
    for n, (name, value) in enumerate(calves.items()):
        log(client, catalog, DAY - timedelta(days=30 + n), {name: value})
    saved = save(client, exercises=8)
    engine_notes = {note["code"] for note in saved["notes"]}
    for index, item in enumerate(saved["items"]):
        if not item["substitutes"]:
            continue
        swap = {
            "item_id": item["id"],
            "exercise_id": item["substitutes"][0]["group"]["exercise_id"],
        }
        changed = post(client, f"{SAVED}/{saved['id']}/swap", swap)
        without = sum(not entry["substitutes"] for entry in changed["items"])
        noted = [
            note["params"]["exercises"]
            for note in changed["notes"]
            if note["code"] == "no_substitute"
        ]
        assert noted == ([without] if without else []), (index, engine_notes)
        saved = changed


def test_a_changed_rules_configuration_under_the_same_version_is_refused(
    client: TestClient, history: list[dict], monkeypatch: pytest.MonkeyPatch
) -> None:
    save(client)
    monkeypatch.setattr(next_workout, "CONFIG", replace(DEFAULT_PLAN_CONFIG, falloff=1.5))
    assert "rules_changed" in upcoming(client)["regenerated"]
    body = {"as_of": DAY.isoformat()}
    assert "changed without a new version" in post(client, SAVED, body, 409)["detail"]
