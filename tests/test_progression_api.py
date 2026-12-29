"""Next-session targets, saved targets, outcomes and repetition ranges through the API.

Synthetic history only. Bench press uses its default range 5–8 (as do back squat and deadlift);
a barbell with a 2.5 kg increment.
"""

from collections.abc import Callable

import pytest
from ast_app.analytics import DEFAULT_PROGRESSION_CONFIG
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.models import ModelVersion, Recommendation, RecommendationOutcome
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

API = "/api/v1"
NEXT = f"{API}/progression/next-session"
SAVED = f"{API}/progression/recommendations"
RANGES = f"{API}/progression/rep-ranges"


def working(weight: float | None, reps: int, rir: float | None = 2) -> dict:
    return {
        "set_type": "working",
        "status": "completed",
        "weight_kg": weight,
        "repetitions": reps,
        "rir": rir,
    }


def save_workout(
    client: TestClient,
    exercise_id: str,
    day: str,
    sets: list[dict],
    *,
    equipment_id: str | None = None,
    status: str = "completed",
    title: str = "Synthetic upper",
) -> dict:
    response = client.post(
        f"{API}/workouts",
        json={
            "title": title,
            "performed_on": day,
            "status": status,
            "exercises": [
                {
                    "exercise_id": exercise_id,
                    "equipment_id": equipment_id,
                    "loading_convention": "total",
                    "execution": "bilateral",
                    "sets": sets,
                }
            ],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def save_targets(client: TestClient, as_of: str) -> dict:
    response = client.post(SAVED, json={"as_of": as_of})
    assert response.status_code == 201, response.text
    return response.json()


def get(client: TestClient, url: str, **params: object) -> dict | list:
    response = client.get(url, params=params)
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def bar(client: TestClient) -> dict:
    response = client.post(
        f"{API}/equipment",
        json={
            "name": "Synthetic progression bar",
            "equipment_type": "barbell",
            "loading_convention": "total",
            "execution": "bilateral",
            "load_increment_kg": 2.5,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def history(client: TestClient, bench: dict, bar: dict) -> dict:
    """Two bench sessions, the last at the top of 5–8, and a draft that must be ignored."""
    first = save_workout(
        client, bench["id"], "2026-11-02", [working(80, 7)] * 3, equipment_id=bar["id"]
    )
    last = save_workout(
        client, bench["id"], "2026-11-09", [working(80, 8)] * 3, equipment_id=bar["id"]
    )
    save_workout(
        client,
        bench["id"],
        "2026-11-10",
        [working(100, 10)] * 3,
        equipment_id=bar["id"],
        status="draft",
    )
    return {"first": first, "last": last, "bench": bench, "bar": bar}


def model_versions(settings: Settings) -> list[ModelVersion]:
    engine = make_engine(settings)
    try:
        with Session(engine) as session:
            return list(session.scalars(select(ModelVersion)))
    finally:
        engine.dispose()


def stored_outcome(settings: Settings, recommendation_id: str) -> RecommendationOutcome | None:
    engine = make_engine(settings)
    try:
        with Session(engine) as session:
            return session.get(RecommendationOutcome, recommendation_id)
    finally:
        engine.dispose()


def test_next_session_gives_a_rounded_target_and_writes_nothing(
    client: TestClient, settings: Settings, history: dict
) -> None:
    result = get(client, NEXT, as_of="2026-11-12")
    assert (result["as_of"], result["version"], result["strength_version"]) == (
        "2026-11-12",
        "ast-progression-v6",
        "ast-strength-v1",
    )
    [group] = result["groups"]
    assert group["group"]["exercise_name"] == "Barbell Bench Press"
    assert group["group"]["equipment_name"] == "Synthetic progression bar"
    assert group["action"] == "increase_load"
    assert group["target"] == {
        "load_kg": 82.5,
        "sets": 3,
        "rep_low": 5,
        "rep_high": 8,
        "target_reps": 5,
        "target_rir": 2.0,
        "warm_ups": [{"load_kg": 40.0, "repetitions": 5}, {"load_kg": 57.5, "repetitions": 3}],
    }
    assert group["rep_range"] == {
        "low": 5,
        "high": 8,
        "source": "exercise_default",
        "from_profile": False,
    }
    assert [item["code"] for item in group["reasons"]][:1] == ["top_reached"]
    step = next(item for item in group["reasons"] if item["code"] == "next_load")
    assert step["params"] == {"from_kg": 80.0, "to_kg": 82.5, "min_step_kg": 2.5}
    # The draft of 2026-11-10 is not the last session.
    last = group["last_session"]
    assert (last["workout_id"], last["performed_on"], last["workout_title"]) == (
        history["last"]["id"],
        "2026-11-09",
        "Synthetic upper",
    )
    assert [item["repetitions"] for item in last["sets"]] == [8, 8, 8]
    assert group["rhythm"] == {
        "gaps": [7],
        "rhythm_days": 7.0,
        "gap_after_days": 14.0,
        "break_after_days": 28.0,
        "active_until_days": 42.0,
        "days_since_last": 3,
    }
    assert group["saved"] is None
    assert get(client, SAVED) == []
    assert model_versions(settings) == []


def test_insufficient_history_is_listed_but_cannot_be_saved(
    client: TestClient, bench: dict
) -> None:
    save_workout(client, bench["id"], "2026-11-09", [working(80, 8)] * 3)
    [group] = get(client, NEXT, as_of="2026-11-12")["groups"]
    assert (group["action"], group["target"]) == ("insufficient_data", None)
    assert group["reasons"] == [
        {"code": "insufficient_sessions", "params": {"sessions": 1, "required": 2}}
    ]
    response = client.post(SAVED, json={"as_of": "2026-11-12"})
    assert response.status_code == 422
    assert response.json() == {"detail": "No exercise has a target to save for this date."}


def test_groups_follow_the_oldest_last_workout_and_its_exercise_order(
    client: TestClient, bench: dict
) -> None:
    exercises = {
        item["canonical_name"]: item["id"]
        for item in get(client, f"{API}/exercises", limit=200)  # type: ignore[union-attr]
    }
    squat, row = exercises["Barbell Back Squat"], exercises["Barbell Bent-Over Row"]

    def session(day: str, title: str, order: list[str]) -> None:
        response = client.post(
            f"{API}/workouts",
            json={
                "title": title,
                "performed_on": day,
                "status": "completed",
                "exercises": [
                    {
                        "exercise_id": exercise_id,
                        "loading_convention": "total",
                        "execution": "bilateral",
                        "sets": [working(60, 8)] * 2,
                    }
                    for exercise_id in order
                ],
            },
        )
        assert response.status_code == 201, response.text

    session("2026-11-02", "Synthetic lower", [squat])
    session("2026-11-03", "Synthetic upper", [row, bench["id"]])
    session("2026-11-09", "Synthetic lower", [squat])
    session("2026-11-05", "Synthetic upper", [row, bench["id"]])
    groups = get(client, NEXT, as_of="2026-11-12")["groups"]
    assert [
        (item["last_session"]["workout_title"], item["group"]["exercise_name"]) for item in groups
    ] == [
        ("Synthetic upper", "Barbell Bent-Over Row"),
        ("Synthetic upper", "Barbell Bench Press"),
        ("Synthetic lower", "Barbell Back Squat"),
    ]
    assert [item["last_session"]["position"] for item in groups] == [0, 1, 0]


def test_saving_stores_targets_and_evaluates_them_at_the_next_save(
    client: TestClient, settings: Settings, history: dict
) -> None:
    bench, bar = history["bench"], history["bar"]
    saved = save_targets(client, "2026-11-12")
    assert (saved["generated_on"], saved["superseded"], saved["evaluated"]) == ("2026-11-12", 0, 0)
    [target] = saved["saved"]
    assert (target["status"], target["action"], target["version"]) == (
        "open",
        "increase_load",
        "ast-progression-v6",
    )
    assert target["target"]["load_kg"] == 82.5
    assert target["outcome"]["status"] == "pending"
    [version] = model_versions(settings)
    assert version.config_hash == DEFAULT_PROGRESSION_CONFIG.payload_hash()
    assert version.config == DEFAULT_PROGRESSION_CONFIG.payload()

    detail = get(client, f"{SAVED}/{target['id']}")
    assert detail["inputs"]["version"] == "ast-progression-v6"
    assert detail["inputs"]["input_workout_ids"] == [history["last"]["id"], history["first"]["id"]]
    assert detail["inputs"]["rhythm"]["days"] == "7"
    assert [item["working_load_kg"] for item in detail["inputs"]["sessions"]] == ["80", "80"]
    [group] = get(client, NEXT, as_of="2026-11-12")["groups"]
    assert group["saved"]["id"] == target["id"] and group["saved"]["matches_live"] is True

    # The next session follows the target. The outcome is live before any save.
    done = save_workout(
        client, bench["id"], "2026-11-16", [working(82.5, 5)] * 3, equipment_id=bar["id"]
    )
    [listed] = get(client, SAVED)
    assert listed["status"] == "evaluated"
    outcome = listed["outcome"]
    assert {key: outcome[key] for key in ("status", "workout_id", "decision", "result")} == {
        "status": "evaluated",
        "workout_id": done["id"],
        "decision": "followed",
        "result": "met",
    }
    assert (outcome["load_kg"], outcome["sets"], outcome["repetitions"]) == (82.5, 3, [5, 5, 5])
    assert (outcome["rir"], outcome["stored_at"]) == ([2.0, 2.0, 2.0], None)
    assert stored_outcome(settings, target["id"]) is None
    # A target that has its next session is no longer shown as awaiting.
    [group] = get(client, NEXT, as_of="2026-11-19")["groups"]
    assert group["saved"] is None
    assert (group["action"], group["target"]["target_reps"]) == ("increase_reps", 6)

    second = save_targets(client, "2026-11-19")
    assert (second["evaluated"], second["superseded"]) == (1, 0)
    stored = stored_outcome(settings, target["id"])
    assert stored is not None
    assert (stored.workout_id, stored.computed_decision, stored.result) == (
        done["id"],
        "followed",
        "met",
    )
    assert stored.actual == {
        "load_kg": 82.5,
        "sets": 3,
        "repetitions": [5, 5, 5],
        "rir": [2.0, 2.0, 2.0],
        "discomfort": None,
    }
    assert len(model_versions(settings)) == 1
    assert [item["generated_on"] for item in get(client, SAVED)] == ["2026-11-19", "2026-11-12"]

    # Deleting the session keeps the stored row without its workout; the live outcome is pending.
    assert client.delete(f"{API}/workouts/{done['id']}").status_code == 204
    assert stored_outcome(settings, target["id"]).workout_id is None  # type: ignore[union-attr]
    reread = get(client, f"{SAVED}/{target['id']}")
    assert (reread["status"], reread["outcome"]["status"]) == ("open", "pending")


def test_a_target_saved_under_the_previous_rules_stays_readable(
    client: TestClient, settings: Settings, history: dict
) -> None:
    [old] = save_targets(client, "2026-11-12")["saved"]
    # The row as V0.3 stored it: another version with its own configuration.
    engine = make_engine(settings)
    with Session(engine) as session, session.begin():
        version = session.scalars(select(ModelVersion)).one()
        version.version, version.config_hash = "ast-progression-v1", "0" * 64
        version.config = {**version.config, "version": "ast-progression-v1"}
        row = session.get(Recommendation, old["id"])
        row.inputs = {**row.inputs, "version": "ast-progression-v1"}
    engine.dispose()
    [listed] = get(client, SAVED)
    assert (listed["version"], listed["target"]) == ("ast-progression-v1", old["target"])
    [group] = get(client, NEXT, as_of="2026-11-12")["groups"]
    assert group["saved"]["id"] == old["id"]
    assert get(client, f"{SAVED}/{old['id']}")["inputs"]["version"] == "ast-progression-v1"
    # A new save adds the current rules next to them, and the old target gets its outcome.
    save_workout(
        client,
        history["bench"]["id"],
        "2026-11-16",
        [working(82.5, 5)] * 3,
        equipment_id=history["bar"]["id"],
    )
    save_targets(client, "2026-11-19")
    assert [item["version"] for item in get(client, SAVED)] == [
        "ast-progression-v6",
        "ast-progression-v1",
    ]
    assert get(client, f"{SAVED}/{old['id']}")["outcome"]["decision"] == "followed"
    assert len(model_versions(settings)) == 2


def test_saving_is_refused_when_a_later_session_would_judge_the_target(
    client: TestClient, history: dict
) -> None:
    # Review P3-3: a session after the reference date would judge a target saved for it at once.
    bench, bar = history["bench"], history["bar"]
    latest = save_workout(
        client, bench["id"], "2026-11-16", [working(82.5, 6)] * 3, equipment_id=bar["id"]
    )
    response = client.post(SAVED, json={"as_of": "2026-11-12"})
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert "already have a session after 2026-11-12: Barbell Bench Press." in detail
    assert get(client, SAVED) == []
    # A session on the reference date is an input, so the target waits for the next one.
    [target] = save_targets(client, "2026-11-16")["saved"]
    assert latest["id"] in get(client, f"{SAVED}/{target['id']}")["inputs"]["input_workout_ids"]
    assert (target["status"], target["outcome"]["status"]) == ("open", "pending")


def test_a_new_save_supersedes_an_open_target_of_the_same_group(
    client: TestClient, history: dict
) -> None:
    [first] = save_targets(client, "2026-11-12")["saved"]
    again = save_targets(client, "2026-11-13")
    assert (again["superseded"], again["evaluated"]) == (1, 0)
    [second] = again["saved"]
    superseded = get(client, f"{SAVED}/{first['id']}")
    assert (superseded["status"], superseded["outcome"]) == ("superseded", None)
    response = client.put(f"{SAVED}/{first['id']}/decision", json={"decision": "followed"})
    assert response.status_code == 409
    [group] = get(client, NEXT, as_of="2026-11-13")["groups"]
    assert group["saved"]["id"] == second["id"]
    statuses = {item["id"]: item["status"] for item in get(client, SAVED)}
    assert statuses == {first["id"]: "superseded", second["id"]: "open"}
    assert get(client, SAVED, limit=1)[0]["id"] == second["id"]  # type: ignore[index]


def test_a_manual_decision_overrides_the_computed_one_and_can_be_cleared(
    client: TestClient, settings: Settings, history: dict
) -> None:
    bench, bar = history["bench"], history["bar"]
    [target] = save_targets(client, "2026-11-12")["saved"]
    path = f"{SAVED}/{target['id']}/decision"

    # Before the next session: the mark is stored, the computed decision stays empty.
    marked = client.put(path, json={"decision": "not_followed"})
    assert marked.status_code == 200, marked.text
    outcome = marked.json()["outcome"]
    assert (outcome["status"], outcome["computed_decision"], outcome["decision"]) == (
        "pending",
        None,
        "not_followed",
    )
    save_workout(client, bench["id"], "2026-11-16", [working(80, 6)] * 2, equipment_id=bar["id"])
    marked = client.put(path, json={"decision": "modified"}).json()
    assert marked["outcome"]["computed_decision"] == "modified"
    assert marked["outcome"]["result"] == "not_comparable"
    assert marked["outcome"]["decision"] == "modified"
    stored = stored_outcome(settings, target["id"])
    assert (stored.manual_decision, stored.computed_decision) == ("modified", "modified")  # type: ignore[union-attr]

    cleared = client.put(path, json={"decision": None}).json()["outcome"]
    assert (cleared["manual_decision"], cleared["decision"]) == (None, "modified")
    assert client.put(path, json={}).status_code == 422
    assert client.put(path, json={"decision": "skipped"}).status_code == 422
    missing = "00000000-0000-4000-8000-00000000dead"
    assert client.get(f"{SAVED}/{missing}").status_code == 404
    assert client.put(f"{SAVED}/{missing}/decision", json={"decision": None}).status_code == 404


def test_rep_ranges_are_validated_and_a_changed_range_recalibrates(
    client: TestClient, history: dict
) -> None:
    bench = history["bench"]
    save_targets(client, "2026-11-12")
    path = f"{RANGES}/{bench['id']}"
    for invalid in (
        {"rep_min": 8, "rep_max": 8},
        {"rep_min": 0, "rep_max": 5},
        {"rep_min": 10, "rep_max": 21},
        {"rep_min": 6.5, "rep_max": 10},
        {"rep_min": 6},
    ):
        assert client.put(path, json=invalid).status_code == 422, invalid
    unknown = client.put(
        f"{RANGES}/00000000-0000-4000-8000-00000000dead", json={"rep_min": 6, "rep_max": 10}
    )
    assert (unknown.status_code, unknown.json()) == (404, {"detail": "Exercise not found."})

    response = client.put(path, json={"rep_min": 10, "rep_max": 12})
    assert response.status_code == 200, response.text
    assert {key: response.json()[key] for key in ("exercise_name", "rep_min", "rep_max")} == {
        "exercise_name": "Barbell Bench Press",
        "rep_min": 10,
        "rep_max": 12,
    }
    [group] = get(client, NEXT, as_of="2026-11-12")["groups"]
    assert group["rep_range"] == {
        "low": 10,
        "high": 12,
        "source": "user",
        "from_profile": False,
    }
    assert group["action"] == "recalibrate"
    assert "range_changed" in [item["code"] for item in group["reasons"]]
    assert group["saved"]["matches_live"] is False
    # Saving alone changes nothing: the saved target is the one that was shown.
    shown = group["action"], group["target"], group["reasons"]
    for day in ("2026-11-12", "2026-11-12", "2026-11-13"):
        save_targets(client, day)
        [group] = get(client, NEXT, as_of=day)["groups"]
        assert (group["action"], group["target"], group["reasons"]) == shown
        assert group["saved"]["matches_live"] is True

    assert client.put(path, json={"rep_min": 6, "rep_max": 10}).status_code == 200
    [listed] = get(client, RANGES)
    assert (listed["rep_min"], listed["rep_max"]) == (6, 10)
    assert client.delete(path).status_code == 204
    assert client.delete(path).status_code == 404
    assert get(client, RANGES) == []
    [group] = get(client, NEXT, as_of="2026-11-12")["groups"]
    assert group["rep_range"]["source"] == "exercise_default"


def test_a_merge_moves_saved_targets_and_ranges_and_keeps_the_targets_range(
    client: TestClient,
) -> None:
    created = {}
    for name in ("Synthetic Row A", "Synthetic Row B", "Synthetic Row C", "Synthetic Row D"):
        response = client.post(f"{API}/exercises", json={"canonical_name": name})
        assert response.status_code == 201, response.text
        created[name[-1]] = response.json()["id"]
    for day, reps in (("2026-11-02", 8), ("2026-11-09", 9)):
        save_workout(client, created["A"], day, [working(50, reps)] * 3)
    [target] = save_targets(client, "2026-11-12")["saved"]
    for exercise, low, high in (("A", 6, 9), ("B", 12, 15), ("C", 5, 7)):
        response = client.put(
            f"{RANGES}/{created[exercise]}", json={"rep_min": low, "rep_max": high}
        )
        assert response.status_code == 200, response.text

    for source, merged_into in (("A", "B"), ("C", "D")):
        response = client.post(
            f"{API}/exercises/{created[source]}/merge", json={"target_id": created[merged_into]}
        )
        assert response.status_code == 200, response.text

    moved = get(client, f"{SAVED}/{target['id']}")
    assert moved["group"]["exercise_id"] == created["B"]
    assert moved["group"]["exercise_name"] == "Synthetic Row B"
    assert moved["inputs"]["key"]["exercise_id"] == created["A"]
    assert [item["id"] for item in get(client, SAVED, exercise_id=created["B"])] == [target["id"]]
    assert get(client, SAVED, exercise_id=created["A"]) == []
    ranges = {
        item["exercise_name"]: (item["rep_min"], item["rep_max"]) for item in get(client, RANGES)
    }
    assert ranges == {"Synthetic Row B": (12, 15), "Synthetic Row D": (5, 7)}
    merged = client.put(f"{RANGES}/{created['A']}", json={"rep_min": 6, "rep_max": 9})
    assert merged.status_code == 404


def test_a_changed_rules_configuration_under_the_same_version_is_refused(
    client: TestClient, settings: Settings, history: dict
) -> None:
    engine = make_engine(settings)
    try:
        with Session(engine) as session, session.begin():
            session.add(
                ModelVersion(
                    version=DEFAULT_PROGRESSION_CONFIG.version,
                    kind="progression",
                    config={"version": DEFAULT_PROGRESSION_CONFIG.version},
                    config_hash="0" * 64,
                )
            )
    finally:
        engine.dispose()
    response = client.post(SAVED, json={"as_of": "2026-11-12"})
    assert response.status_code == 409
    assert "changed without a new version" in response.json()["detail"]
    assert get(client, SAVED) == []


@pytest.mark.parametrize("as_of", ["2026-13-01", "not-a-date"])
def test_an_invalid_reference_date_is_rejected(
    client: TestClient, run_seed: Callable[[], int], as_of: str
) -> None:
    assert client.get(NEXT, params={"as_of": as_of}).status_code == 422
    assert client.post(SAVED, json={"as_of": as_of}).status_code == 422
    assert client.get(SAVED, params={"limit": 0}).status_code == 422
