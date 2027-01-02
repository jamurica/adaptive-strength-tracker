"""Two synthetic owners in one database: neither sees or changes the other's data (DECISIONS 039)."""

import csv
import io
import json
from collections.abc import Callable, Iterator
from copy import deepcopy
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from uuid import uuid4

import ast_app
import pytest
from ast_app import profile_preview, progression
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.identity import current_user_id
from ast_app.main import create_app
from ast_app.models import Equipment, WorkoutExercise
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

API = "/api/v1"
DAY = "2026-11-20"
AS_OF = "2026-11-25"
YEAR = {"as_of": AS_OF, "year": 2026}
WORKOUT_CSV = "/transfer/workouts.csv"
BODY_CSV = "/transfer/body-measurements.csv"
CSV_HEADERS = {"Content-Type": "text/csv"}
BENCH = "Barbell Bench Press"
SQUAT = "Barbell Back Squat"
PULL_UP = "Pull-Up"

# Endpoints without personal data: process health, the shared catalog and the muscle vocabulary.
# The access rules of the shared catalog are an open decision for V0.6 (DECISIONS 039). The rules
# versions in model_versions are reference data too (DECISIONS 052); only a scoped save writes them.
# Quick entry only parses the text it is given and reads no stored data.
UNSCOPED = {
    ("POST", "/notation/sets"),
    ("GET", "/health"),
    ("GET", "/muscles"),
    ("POST", "/exercises"),
    ("GET", "/exercise-requests"),
    ("POST", "/exercise-requests"),
    ("POST", "/exercise-requests/{request_id}/approve"),
    ("PUT", "/exercises/{exercise_id}/muscles"),
    ("POST", "/exercises/{exercise_id}/aliases"),
    ("DELETE", "/exercises/{exercise_id}/aliases/{alias_id}"),
    ("POST", "/exercises/{source_id}/merge"),
}


@dataclass
class Owner:
    client: TestClient
    label: str
    equipment: dict
    workout: dict
    measurement: dict

    def get(self, path: str, **params: object) -> dict | list:
        response = self.client.get(f"{API}{path}", params=params)
        assert response.status_code == 200, (path, response.text)
        return response.json()

    def private_values(self) -> set[str]:
        """Identities and texts that must never reach the other owner."""
        return {
            self.label,
            self.equipment["id"],
            self.equipment["gym_id"],
            self.workout["id"],
            self.measurement["id"],
            *(entry["id"] for entry in self.workout["exercises"]),
            *(item["id"] for entry in self.workout["exercises"] for item in entry["sets"]),
        }


@pytest.fixture
def exercises(client: TestClient, run_seed: Callable[[], int]) -> dict[str, str]:
    assert run_seed() > 0
    return {
        item["canonical_name"]: item["id"]
        for item in client.get(f"{API}/exercises", params={"limit": 200}).json()
    }


def created(client: TestClient, path: str, payload: dict) -> dict:
    response = client.post(f"{API}{path}", json=payload)
    assert response.status_code == 201, (path, response.text)
    return response.json()


def working(weight: float | None, reps: int) -> dict:
    return {
        "set_type": "working",
        "status": "completed",
        "weight_kg": weight,
        "repetitions": reps,
        "rir": 1,
    }


def add_owner(
    client: TestClient,
    exercises: dict[str, str],
    *,
    label: str,
    weight: float,
    body_mass: float,
    other_exercise: str,
) -> Owner:
    """One session with equipment. Both owners share names of equipment and gym, and the dates."""
    equipment = created(
        client,
        "/equipment",
        {
            "name": "Synthetic shared-name bar",
            "gym_name": "Synthetic shared-name gym",
            "manufacturer": label,
            "equipment_type": "barbell",
            "loading_convention": "total",
            "execution": "bilateral",
        },
    )
    measurement = created(
        client,
        "/body-measurements",
        {"measured_on": DAY, "body_mass_kg": body_mass, "notes": label},
    )
    workout = created(
        client,
        "/workouts",
        {
            "title": label,
            "performed_on": DAY,
            "status": "completed",
            "readiness": {"energy": 3},
            "exercises": [
                {
                    "exercise_id": exercises[BENCH],
                    "equipment_id": equipment["id"],
                    "loading_convention": "total",
                    "execution": "bilateral",
                    "discomfort": 1,
                    "sets": [working(weight, 5), working(weight, 4)],
                },
                {
                    "exercise_id": exercises[PULL_UP],
                    "loading_convention": "bodyweight",
                    "execution": "bilateral",
                    "sets": [working(None, 8)],
                },
                {
                    "exercise_id": exercises[other_exercise],
                    "loading_convention": "total",
                    "execution": "bilateral",
                    "sets": [working(weight, 5)],
                },
            ],
        },
    )
    return Owner(client, label, equipment, workout, measurement)


def add_local_owner(client: TestClient, exercises: dict[str, str]) -> Owner:
    return add_owner(
        client,
        exercises,
        label="Synthetic local owner",
        weight=100,
        body_mass=80,
        other_exercise=BENCH,
    )


def add_second_owner(client: TestClient, exercises: dict[str, str]) -> Owner:
    return add_owner(
        client,
        exercises,
        label="Synthetic second owner",
        weight=212.5,
        body_mass=111,
        other_exercise=SQUAT,
    )


@pytest.fixture(params=["local", "second"])
def owners(
    request: pytest.FixtureRequest,
    client: TestClient,
    other_client: TestClient,
    exercises: dict[str, str],
) -> tuple[Owner, Owner]:
    """The viewer and the foreign owner, in both directions."""
    local, second = add_local_owner(client, exercises), add_second_owner(other_client, exercises)
    return (local, second) if request.param == "local" else (second, local)


def personal_reads(exercises: dict[str, str]) -> list[tuple[str, dict]]:
    """Every collection, dashboard, analytics and export endpoint with personal data."""
    per_exercise = [
        (f"/exercises/{exercises[name]}/{view}", {"as_of": AS_OF, "window": window})
        for name in (BENCH, PULL_UP, SQUAT)
        for view in ("records", "strength", "session-bests")
        for window in ("all", "30")
    ]
    return [
        # The shared catalog, with the marks of what this owner has logged.
        ("/exercises", {}),
        ("/workouts", {}),
        ("/equipment", {}),
        ("/equipment/history", {}),
        ("/body-measurements", {}),
        ("/dashboard", {"as_of": AS_OF}),
        *per_exercise,
        ("/analytics/muscle-volume", {"as_of": AS_OF}),
        *(
            ("/analytics/muscle-map", {"as_of": DAY, "period": period})
            for period in ("7", "week", "28")
        ),
        (
            "/analytics/period-comparison",
            {
                "a_start": "2026-10-19",
                "a_end": "2026-11-15",
                "b_start": "2026-11-16",
                "b_end": "2026-12-13",
            },
        ),
        ("/analytics/overview", {"as_of": AS_OF}),
        ("/analytics/month", {"as_of": AS_OF, "month": "2026-11"}),
        ("/analytics/year", YEAR),
        ("/progression/next-session", {"as_of": AS_OF}),
        ("/progression/rep-ranges/in-use", {}),
        ("/goals", {"as_of": AS_OF}),
        ("/analytics/stagnation", {"as_of": AS_OF}),
        ("/planning/next-workout", {"as_of": AS_OF}),
        ("/planning/proposals", {}),
        ("/planning/gyms", {}),
        ("/settings", {}),
        ("/settings/profiles/strength/preview", {}),
        ("/notebook/names", {}),
        ("/plans", {}),
        ("/plans/progress", {}),
        ("/data-progress", {}),
        ("/lighter-weeks", {}),
        ("/cardio", {}),
        ("/cardio/summary", {"as_of": AS_OF}),
        (WORKOUT_CSV, {}),
        (BODY_CSV, {}),
    ]


def snapshot(client: TestClient, reads: list[tuple[str, dict]]) -> dict[str, str]:
    result = {}
    for path, params in reads:
        response = client.get(f"{API}{path}", params=params)
        assert response.status_code == 200, (path, response.text)
        result[f"{path} {params}"] = response.text
    return result


def own_records(owner: Owner) -> dict[str, dict]:
    """The owner's records, read back through the API."""
    return {
        path: owner.get(path)
        for path in (
            f"/workouts/{owner.workout['id']}",
            f"/body-measurements/{owner.measurement['id']}",
        )
    } | {"/equipment": owner.get("/equipment")}


def workout_update(workout: dict, **changes: object) -> dict:
    fields = ("title", "performed_on", "status", "notes", "readiness", "revision")
    entries = [
        {
            key: value
            for key, value in entry.items()
            if key not in {"exercise_name", "equipment_name"}
        }
        for entry in deepcopy(workout["exercises"])
    ]
    return {name: workout[name] for name in fields} | {"exercises": entries} | changes


def iter_dependencies(dependant: Dependant) -> Iterator[object]:
    for item in dependant.dependencies:
        yield item.call
        yield from iter_dependencies(item)


def test_every_personal_data_endpoint_depends_on_the_current_owner(settings: Settings) -> None:
    unscoped = set()
    scoped = set()
    for route in create_app(settings).routes:
        if not isinstance(route, APIRoute):
            continue
        calls = set(iter_dependencies(route.dependant))
        for method in route.methods:
            endpoint = (method, route.path.removeprefix(API))
            (scoped if current_user_id in calls else unscoped).add(endpoint)
    # A new endpoint must take CurrentUserId or be added to UNSCOPED on purpose.
    assert unscoped == UNSCOPED
    assert len(scoped) == 102


def test_the_local_owner_constant_is_read_only_by_the_dependency() -> None:
    package = Path(ast_app.__file__).parent
    users = {
        path.relative_to(package).as_posix()
        for path in package.rglob("*.py")
        if "LOCAL_USER_ID" in path.read_text(encoding="utf-8")
    }
    assert users == {"identity.py", "models.py"}


def test_a_second_owner_changes_no_response_of_the_first(
    client: TestClient, other_client: TestClient, exercises: dict[str, str]
) -> None:
    reads = personal_reads(exercises)
    add_local_owner(client, exercises)
    before = snapshot(client, reads)
    second = add_second_owner(other_client, exercises)
    assert snapshot(client, reads) == before
    # The second owner's data is really there, for the second owner only.
    foreign = snapshot(other_client, reads)
    assert second.workout["id"] in foreign["/workouts {}"]
    # Neither owner has goals, saved proposals, settings, remembered names or plans here, so these
    # are empty, and both have as much data for the next stages; their own tests cover them.
    empty = ("/goals ", "/planning/proposals ", "/settings ", "/notebook/names ", "/data-progress ")
    empty += ("/plans ", "/plans/progress ", "/lighter-weeks ", "/cardio ", "/cardio/summary ")
    # The year only counts, and each has one such workout on the same day.
    empty += ("/analytics/year ",)
    assert len(json.loads(foreign[f"/analytics/year {YEAR}"])["days"]) == 1
    assert all(foreign[key] != text for key, text in before.items() if not key.startswith(empty))


def test_no_list_analytics_dashboard_or_export_reveals_foreign_data(
    owners: tuple[Owner, Owner], exercises: dict[str, str]
) -> None:
    viewer, foreign = owners
    for key, text in snapshot(viewer.client, personal_reads(exercises)).items():
        leaked = {value for value in foreign.private_values() if value in text}
        assert not leaked, (key, leaked)


def test_lists_dashboard_and_analytics_count_only_own_data(
    owners: tuple[Owner, Owner], exercises: dict[str, str]
) -> None:
    viewer, foreign = owners
    assert [item["id"] for item in viewer.get("/workouts")] == [viewer.workout["id"]]
    assert [item["id"] for item in viewer.get("/equipment")] == [viewer.equipment["id"]]
    assert [item["id"] for item in viewer.get("/body-measurements")] == [viewer.measurement["id"]]

    dashboard = viewer.get("/dashboard", as_of=AS_OF)
    assert (dashboard["completed_workouts"], dashboard["logged_sets"]) == (1, 4)
    assert [item["id"] for item in dashboard["recent_workouts"]] == [viewer.workout["id"]]
    assert sum(week["workouts"] for week in dashboard["weekly_activity"]) == 1

    weight = viewer.workout["exercises"][0]["sets"][0]["weight_kg"]
    body_mass = viewer.measurement["body_mass_kg"]
    bench = viewer.get(f"/exercises/{exercises[BENCH]}/records", as_of=AS_OF)
    heaviest = {
        record["value"]
        for group in bench["groups"]
        for record in group["records"]
        if record["metric"] == "weight"
    }
    assert heaviest == {weight}
    pull_up = viewer.get(f"/exercises/{exercises[PULL_UP]}/strength", as_of=AS_OF)
    [pull_up_set] = pull_up["groups"][0]["sets"]
    assert pull_up_set["body_mass_kg"] == body_mass

    overview = viewer.get("/analytics/overview", as_of=AS_OF)
    assert (overview["sessions"]["current"], overview["sets"]["current"]) == (1, 4)
    comparison = viewer.get(
        "/analytics/period-comparison",
        a_start="2026-10-19",
        a_end="2026-11-15",
        b_start="2026-11-16",
        b_end="2026-12-13",
    )
    assert (comparison["totals"]["b"]["sessions"], comparison["totals"]["b"]["sets"]) == (1, 4)
    volume = viewer.get("/analytics/muscle-volume", as_of=AS_OF)
    assert sum(group["total"]["sets"] for group in volume["load_groups"]) == 4
    regions = viewer.get("/analytics/muscle-map", as_of=AS_OF, period="28")["regions"]
    trained = {
        exercise["exercise_id"]: exercise["sets"]
        for region in regions
        for exercise in region["exercises"]
    }
    assert sum(trained.values()) == 4
    # Only one owner trained the squat.
    squat = viewer.get(f"/exercises/{exercises[SQUAT]}/session-bests", as_of=AS_OF)
    assert bool(squat["groups"]) == (viewer.label == "Synthetic second owner")
    assert foreign.get("/workouts") != viewer.get("/workouts")


def test_foreign_records_are_not_found_and_stay_unchanged(owners: tuple[Owner, Owner]) -> None:
    viewer, foreign = owners
    before = own_records(foreign)
    measurement = {"measured_on": "2026-11-21", "body_mass_kg": 70}
    equipment = {"name": "Synthetic takeover bar", "equipment_type": "barbell"}

    def responses(workout_id: str, measurement_id: str, equipment_id: str) -> list[tuple]:
        workout_path = f"{API}/workouts/{workout_id}"
        measurement_path = f"{API}/body-measurements/{measurement_id}"
        calls = [
            ("GET", workout_path, None),
            ("GET", f"{workout_path}/records", None),
            ("PUT", workout_path, workout_update(foreign.workout, title="Synthetic takeover")),
            ("DELETE", workout_path, None),
            ("POST", f"{workout_path}/copy", {"performed_on": DAY}),
            ("GET", measurement_path, None),
            ("PUT", measurement_path, measurement),
            ("DELETE", measurement_path, None),
            ("PUT", f"{API}/equipment/{equipment_id}", equipment),
        ]
        result = []
        for method, url, body in calls:
            response = viewer.client.request(method, url, json=body)
            result.append((method, response.status_code, response.json()))
        return result

    attempted = responses(foreign.workout["id"], foreign.measurement["id"], foreign.equipment["id"])
    assert [status for _method, status, _body in attempted] == [404] * 9
    # The answer is the same as for an ID that does not exist, so it confirms nothing.
    assert attempted == responses(str(uuid4()), str(uuid4()), str(uuid4()))
    assert own_records(foreign) == before


def add_second_session(owner: Owner, exercises: dict[str, str]) -> None:
    """A second bench session, so the bench group has a next-session target."""
    weight = owner.workout["exercises"][0]["sets"][0]["weight_kg"]
    created(
        owner.client,
        "/workouts",
        {
            "title": owner.label,
            "performed_on": "2026-11-23",
            "status": "completed",
            "exercises": [
                {
                    "exercise_id": exercises[BENCH],
                    "equipment_id": owner.equipment["id"],
                    "loading_convention": "total",
                    "execution": "bilateral",
                    "sets": [working(weight, 5), working(weight, 5)],
                }
            ],
        },
    )


def test_saved_targets_and_rep_ranges_stay_with_their_owner(
    owners: tuple[Owner, Owner], exercises: dict[str, str]
) -> None:
    viewer, foreign = owners
    for owner in owners:
        add_second_session(owner, exercises)
    range_path = f"{API}/progression/rep-ranges/{exercises[BENCH]}"
    assert foreign.client.put(range_path, json={"rep_min": 3, "rep_max": 6}).status_code == 200
    [target] = created(foreign.client, "/progression/recommendations", {"as_of": AS_OF})["saved"]

    # The viewer's save uses the viewer's range and supersedes nothing of the other owner.
    mine = created(viewer.client, "/progression/recommendations", {"as_of": AS_OF})
    [own_target] = mine["saved"]
    assert mine["superseded"] == 0
    assert own_target["rep_range"] == {
        "low": 5,
        "high": 8,
        "source": "exercise_default",
        "from_profile": False,
    }
    assert [item["id"] for item in viewer.get("/progression/recommendations")] == [own_target["id"]]
    assert viewer.get("/progression/rep-ranges") == []
    for path, params in (
        ("/progression/next-session", {"as_of": AS_OF}),
        ("/progression/recommendations", {}),
        (f"/progression/recommendations/{own_target['id']}", {}),
    ):
        text = viewer.client.get(f"{API}{path}", params=params).text
        leaked = {value for value in (*foreign.private_values(), target["id"]) if value in text}
        assert not leaked, (path, leaked)

    def attempts(recommendation_id: str) -> list[tuple[int, dict]]:
        path = f"{API}/progression/recommendations/{recommendation_id}"
        responses = [
            viewer.client.get(path),
            viewer.client.put(f"{path}/decision", json={"decision": "followed"}),
        ]
        return [(item.status_code, item.json()) for item in responses]

    found = attempts(target["id"])
    assert [status for status, _body in found] == [404, 404]
    assert found == attempts(str(uuid4()))
    # The viewer has no range of their own to delete, whatever the other owner set.
    assert viewer.client.delete(range_path).status_code == 404
    assert viewer.client.put(range_path, json={"rep_min": 10, "rep_max": 12}).status_code == 200

    stored = foreign.get(f"/progression/recommendations/{target['id']}")
    assert (stored["status"], stored["outcome"]["manual_decision"]) == ("open", None)
    [foreign_range] = foreign.get("/progression/rep-ranges")
    assert (foreign_range["rep_min"], foreign_range["rep_max"]) == (3, 6)
    [own_range] = viewer.get("/progression/rep-ranges")
    assert (own_range["rep_min"], own_range["rep_max"]) == (10, 12)


def test_settings_stay_with_their_owner(owners: tuple[Owner, Owner]) -> None:
    viewer, foreign = owners
    before = viewer.get("/settings")
    own = {
        "muscle_map_moderate_from": 1.5,
        "muscle_map_high_above": 2.5,
        "body_mass_max_age_days": 3,
        "default_exercises": 2,
        "default_sets": 1,
    }
    assert foreign.client.put(f"{API}/settings", json=own).status_code == 200
    assert viewer.get("/settings") == before
    assert viewer.get("/analytics/muscle-map", as_of=AS_OF)["map_rules"]["moderate_from"] == 10
    assert foreign.get("/analytics/muscle-map", as_of=AS_OF)["map_rules"]["moderate_from"] == 1.5
    size = viewer.get("/planning/next-workout", as_of=AS_OF)["proposal"]["size"]
    assert not size["exercises_from_settings"] and not size["sets_from_settings"]


def test_the_profile_stays_with_its_owner(
    owners: tuple[Owner, Owner], exercises: dict[str, str], set_today: Callable[..., None]
) -> None:
    set_today(date.fromisoformat(AS_OF), progression, profile_preview)
    viewer, foreign = owners
    reads = personal_reads(exercises)
    before = snapshot(viewer.client, reads)
    chosen = foreign.client.put(f"{API}/settings/profile", json={"profile": "maintenance"})
    assert chosen.status_code == 200
    assert snapshot(viewer.client, reads) == before
    assert viewer.get("/settings")["profile"] == {"name": "hybrid", "source": "default"}
    assert foreign.get("/settings")["profile"] == {"name": "maintenance", "source": "own"}
    # The preview counts and compares only what is the owner's.
    trained = []
    for owner, current in ((viewer, "hybrid"), (foreign, "maintenance")):
        preview = owner.get("/settings/profiles/strength/preview")
        trained.append({entry["exercise_id"] for entry in owner.workout["exercises"]})
        assert (preview["current"], preview["trained_exercises"]) == (current, len(trained[-1]))
    assert len(trained[0]) != len(trained[1])


def bench_goal(owner: Owner, exercises: dict[str, str], **changes: object) -> dict:
    return {
        "exercise_id": exercises[BENCH],
        "equipment_id": owner.equipment["id"],
        "loading_convention": "total",
        "execution": "bilateral",
        "goal_type": "load_for_reps",
        "target_load_kg": 250,
        "target_repetitions": 3,
        "deadline": "2027-03-01",
        "notes": owner.label,
    } | changes


def test_goals_and_saved_forecasts_stay_with_their_owner(
    owners: tuple[Owner, Owner], exercises: dict[str, str]
) -> None:
    viewer, foreign = owners
    goal = created(foreign.client, "/goals", bench_goal(foreign, exercises))
    snapshot_path = f"/goals/{goal['id']}/forecast-snapshots"
    saved = created(foreign.client, snapshot_path, {"as_of": AS_OF})
    assert viewer.get("/goals") == []

    # The viewer's own goal: its forecast, gates and preview hold nothing of the other owner.
    own = created(viewer.client, "/goals", bench_goal(viewer, exercises))
    forecast = viewer.get(f"/goals/{own['id']}/forecast", as_of=AS_OF)
    preview = viewer.client.post(f"{API}/goals/preview", json=bench_goal(viewer, exercises))
    for text in (str(forecast), preview.text, str(viewer.get("/goals"))):
        leaked = {value for value in (*foreign.private_values(), goal["id"]) if value in text}
        assert not leaked
    assert (
        forecast["best"]["heaviest"]["weight_kg"]
        == viewer.workout["exercises"][0]["sets"][0]["weight_kg"]
    )

    def attempts(goal_id: str) -> list[tuple[int, dict]]:
        path = f"{API}/goals/{goal_id}"
        update = bench_goal(foreign, exercises, status="abandoned", revision=1)
        update["equipment_id"] = None
        responses = [
            viewer.client.get(path),
            viewer.client.put(path, json=update),
            viewer.client.get(f"{path}/forecast", params={"as_of": AS_OF}),
            viewer.client.post(f"{path}/forecast-snapshots", json={"as_of": AS_OF}),
            viewer.client.get(f"{path}/forecast-snapshots"),
            viewer.client.delete(path),
        ]
        return [(item.status_code, item.json()) for item in responses]

    found = attempts(goal["id"])
    assert [status for status, _body in found] == [404] * 6
    assert found == attempts(str(uuid4()))
    # A goal cannot name the other owner's equipment.
    for path in ("/goals", "/goals/preview"):
        response = viewer.client.post(f"{API}{path}", json=bench_goal(foreign, exercises))
        assert (response.status_code, response.json()) == (404, {"detail": "Equipment not found."})

    [stored] = foreign.get("/goals")
    assert (stored["id"], stored["status"], stored["revision"]) == (goal["id"], "active", 1)
    assert [item["id"] for item in foreign.get(snapshot_path)] == [saved["id"]]


def test_workout_proposals_and_gyms_stay_with_their_owner(owners: tuple[Owner, Owner]) -> None:
    viewer, foreign = owners
    [gym] = foreign.get("/planning/gyms")
    types_path = f"{API}/planning/gyms/{gym['id']}/equipment-types"
    types = {"equipment_types": ["cable", "bodyweight"]}
    assert foreign.client.put(types_path, json=types).status_code == 200
    saved = created(
        foreign.client,
        "/planning/proposals",
        {"as_of": AS_OF, "gym_id": foreign.equipment["gym_id"]},
    )
    first = saved["items"][0]

    # The viewer's own proposal reads the viewer's history and replaces nothing of the other owner.
    assert viewer.get("/planning/proposals") == []
    assert viewer.get("/planning/next-workout", as_of=AS_OF)["regenerated"] == []
    own = created(viewer.client, "/planning/proposals", {"as_of": AS_OF})
    assert [item["id"] for item in viewer.get("/planning/proposals")] == [own["id"]]
    [own_gym] = viewer.get("/planning/gyms")
    assert (own_gym["id"], own_gym["assumed"]) == (viewer.equipment["gym_id"], True)
    private = {*foreign.private_values(), saved["id"], *(item["id"] for item in saved["items"])}
    for path in ("next-workout", "proposals", f"proposals/{own['id']}", "gyms"):
        text = viewer.client.get(f"{API}/planning/{path}").text
        assert not {value for value in private if value in text}, path

    def attempts(proposal_id: str, item_id: str, gym_id: str) -> list[tuple[int, dict]]:
        path = f"{API}/planning/proposals/{proposal_id}"
        swap = {
            "item_id": item_id,
            "exercise_id": first["substitutes"][0]["group"]["exercise_id"],
        }
        responses = [
            viewer.client.get(path),
            viewer.client.post(f"{path}/accept"),
            viewer.client.post(f"{path}/reject", json={"avoid": []}),
            viewer.client.post(f"{path}/swap", json=swap),
            viewer.client.get(f"{API}/planning/next-workout", params={"gym": gym_id}),
            viewer.client.post(f"{API}/planning/proposals", json={"gym_id": gym_id}),
            viewer.client.put(
                f"{API}/planning/gyms/{gym_id}/equipment-types",
                json={"equipment_types": ["barbell"]},
            ),
            # An item of another proposal is not found through the viewer's own one.
            viewer.client.post(f"{API}/planning/proposals/{own['id']}/swap", json=swap),
        ]
        return [(item.status_code, item.json()) for item in responses]

    found = attempts(saved["id"], first["id"], gym["id"])
    assert [status for status, _body in found] == [404] * 8
    assert found == attempts(str(uuid4()), str(uuid4()), str(uuid4()))
    assert foreign.get(f"/planning/proposals/{saved['id']}") == saved
    [stored] = foreign.get("/planning/gyms")
    assert stored["equipment_types"] == ["cable", "bodyweight"]


def notebook_text(owner: Owner) -> str:
    """The owner's workout written as a notebook page."""
    lines = ["20.11 Synthetic shared-name gym"]
    for entry in owner.workout["exercises"]:
        written = ", ".join(
            f"{item['weight_kg']:g}x{item['repetitions']}"
            if item["weight_kg"] is not None
            else str(item["repetitions"])
            for item in entry["sets"]
        )
        lines.append(f"{entry['exercise_name']}: {written}")
    return "\n".join(lines)


def notebook_preview(owner: Owner, text: str, **choices: list) -> dict:
    payload = {"text": text, "year": 2026, "today": AS_OF, **choices}
    response = owner.client.post(f"{API}/notebook/preview", json=payload)
    assert response.status_code == 200, response.text
    return response.json()


def test_notebook_import_uses_only_the_owners_names_equipment_and_workouts(
    owners: tuple[Owner, Owner], exercises: dict[str, str]
) -> None:
    viewer, foreign = owners
    secret = "Synthetic secret name"
    remembered = {"name": secret, "exercise_id": exercises[BENCH], "remember": True}
    payload = {"text": f"10.11\n{secret} 50x5", "year": 2026, "today": AS_OF, "names": [remembered]}
    assert foreign.client.post(f"{API}/notebook/import", json=payload).status_code == 201

    # Only the foreign owner's page is a duplicate, and only for that owner.
    text = notebook_text(foreign)
    [own_copy] = notebook_preview(foreign, text)["workouts"]
    assert own_copy["duplicate"] == "existing"
    result = notebook_preview(viewer, f"{text}\n{secret} 50x5")
    [workout] = result["workouts"]
    assert (workout["duplicate"], workout["include"]) == (None, True)
    [name] = [item for item in result["names"] if item["name"] == secret]
    assert name["match"] != "personal_alias"
    devices = {item["equipment_id"] for item in result["equipment"]} - {None}
    assert devices == {viewer.equipment["id"]}
    leaked = {value for value in foreign.private_values() if value in str(result)}
    assert not leaked

    choice = [
        {"name": BENCH, "gym": "Synthetic shared-name gym", "equipment_id": foreign.equipment["id"]}
    ]
    for path in ("preview", "import"):
        response = viewer.client.post(
            f"{API}/notebook/{path}",
            json={"text": text, "year": 2026, "today": AS_OF, "equipment": choice},
        )
        assert (response.status_code, response.json()) == (404, {"detail": "Equipment not found."})
        # Another owner's gym is not told apart from one that does not exist.
        for gym_id in (foreign.equipment["gym_id"], str(uuid4())):
            for fields in ({"gym_id": gym_id}, {"workouts": [{"index": 0, "gym_id": gym_id}]}):
                response = viewer.client.post(
                    f"{API}/notebook/{path}",
                    json={"text": text, "year": 2026, "today": AS_OF, **fields},
                )
                assert (response.status_code, response.json()) == (
                    404,
                    {"detail": "Gym not found."},
                )
    assert [item["id"] for item in viewer.get("/workouts")] == [viewer.workout["id"]]


def test_remembered_names_stay_with_their_owner(
    owners: tuple[Owner, Owner], exercises: dict[str, str]
) -> None:
    viewer, foreign = owners
    for owner, name in ((foreign, "Synthetic secret name"), (viewer, "Synthetic own name")):
        payload = {
            "text": f"10.11\n{name} 50x5",
            "year": 2026,
            "today": AS_OF,
            "names": [{"name": name, "exercise_id": exercises[BENCH], "remember": True}],
        }
        assert owner.client.post(f"{API}/notebook/import", json=payload).status_code == 201
    [secret] = foreign.get("/notebook/names")
    assert [item["name"] for item in viewer.get("/notebook/names")] == ["Synthetic own name"]
    path = f"{API}/notebook/names/{secret['id']}"
    for response in (
        viewer.client.put(path, json={"exercise_id": exercises[SQUAT]}),
        viewer.client.delete(path),
    ):
        assert (response.status_code, response.json()) == (
            404,
            {"detail": "Remembered name not found."},
        )
    assert foreign.get("/notebook/names") == [secret]


def test_a_workout_cannot_use_foreign_equipment(owners: tuple[Owner, Owner]) -> None:
    viewer, foreign = owners
    payload = workout_update(viewer.workout)
    payload["exercises"][0]["equipment_id"] = foreign.equipment["id"]
    path = f"{API}/workouts/{viewer.workout['id']}"
    response = viewer.client.put(path, json=payload)
    assert (response.status_code, response.json()) == (404, {"detail": "Equipment not found."})

    del payload["revision"]
    for entry in payload["exercises"]:
        del entry["id"]
        for item in entry["sets"]:
            del item["id"]
    response = viewer.client.post(f"{API}/workouts", json=payload)
    assert (response.status_code, response.json()) == (404, {"detail": "Equipment not found."})
    assert viewer.get(f"/workouts/{viewer.workout['id']}") == viewer.workout


# Audit gap 3 (docs/handoff-archive.md, "Multi-user readiness audit"): current behavior, to be
# decided in V0.6.


def test_the_database_accepts_a_foreign_equipment_reference(
    settings: Settings, owners: tuple[Owner, Owner], exercises: dict[str, str]
) -> None:
    """Only the API prevents a cross-owner reference. Analytics and the export hide its content."""
    viewer, foreign = owners
    secret = "Synthetic private device"
    engine = make_engine(settings)
    try:
        with Session(engine) as session, session.begin():
            session.get(Equipment, foreign.equipment["id"]).name = secret
            entry = session.get(WorkoutExercise, viewer.workout["exercises"][0]["id"])
            entry.equipment_id = foreign.equipment["id"]
    finally:
        engine.dispose()

    for path, params in personal_reads(exercises):
        text = viewer.client.get(f"{API}{path}", params=params).text
        assert secret not in text and foreign.label not in text, path
    records = viewer.get(f"/exercises/{exercises[BENCH]}/records", as_of=AS_OF)
    [group] = [item["group"] for item in records["groups"] if item["group"]["equipment_id"]]
    assert (group["equipment_id"], group["equipment_name"]) == (foreign.equipment["id"], None)

    # The export omits the reference but keeps the entry and its sets, so the file still imports.
    content = viewer.client.get(f"{API}{WORKOUT_CSV}").text
    rows = list(csv.DictReader(io.StringIO(content, newline="")))
    entry_id = viewer.workout["exercises"][0]["id"]
    [exported] = [
        row
        for row in rows
        if row["record"] == "exercise" and row["workout_exercise_id"] == entry_id
    ]
    assert exported["equipment_id"] == exported["equipment_name"] == ""
    assert sum(row["record"] == "set" for row in rows) == 4
    workout_path = f"{API}/workouts/{viewer.workout['id']}"
    assert viewer.client.delete(workout_path).status_code == 204
    imported = viewer.client.post(f"{API}{WORKOUT_CSV}", content=content, headers=CSV_HEADERS)
    assert imported.json() == {"created": 1, "skipped": 0}


def test_a_stored_foreign_reference_is_shown_by_direct_reads(
    settings: Settings, owners: tuple[Owner, Owner]
) -> None:
    """Workout and equipment reads follow the stored relationship without an owner check."""
    viewer, foreign = owners
    engine = make_engine(settings)
    try:
        with Session(engine) as session, session.begin():
            device = session.get(Equipment, foreign.equipment["id"])
            device.name = "Synthetic private device"
            device.gym.name = "Synthetic private gym"
            entry = session.get(WorkoutExercise, viewer.workout["exercises"][0]["id"])
            entry.equipment_id = device.id
            session.get(Equipment, viewer.equipment["id"]).gym_id = device.gym_id
    finally:
        engine.dispose()
    workout = viewer.get(f"/workouts/{viewer.workout['id']}")
    assert workout["exercises"][0]["equipment_name"] == "Synthetic private device"
    [equipment] = viewer.get("/equipment")
    assert equipment["gym_name"] == "Synthetic private gym"


# Audit gap 6: current behavior, to be decided in V0.6.


def replace_ids(content: str, kept: set[str], known: set[str]) -> str:
    """Give every known identity except the kept ones a new UUID."""
    for identifier in known - kept:
        content = content.replace(identifier, str(uuid4()))
    return content


@pytest.mark.parametrize(
    ("kept", "detail"),
    [
        ("workout", "An imported workout identity is unavailable."),
        ("equipment", "An imported equipment identity is unavailable."),
        ("entry", "The change conflicts with existing data."),
        ("set", "The change conflicts with existing data."),
    ],
)
def test_importing_a_foreign_workout_identity_conflicts_and_writes_nothing(
    owners: tuple[Owner, Owner], kept: str, detail: str
) -> None:
    """The 409 confirms that the ID exists, unlike the 404 of a lookup."""
    viewer, foreign = owners
    identity = {
        "workout": foreign.workout["id"],
        "equipment": foreign.equipment["id"],
        "entry": foreign.workout["exercises"][0]["id"],
        "set": foreign.workout["exercises"][0]["sets"][0]["id"],
    }[kept]
    content = foreign.client.get(f"{API}{WORKOUT_CSV}").text
    known = foreign.private_values() - {foreign.label}
    content = replace_ids(content, {identity}, known).replace(
        "Synthetic shared-name bar", "Synthetic imported bar"
    )
    before = own_records(foreign), viewer.get("/workouts"), viewer.get("/equipment")
    response = viewer.client.post(f"{API}{WORKOUT_CSV}", content=content, headers=CSV_HEADERS)
    assert (response.status_code, response.json()) == (409, {"detail": detail})
    assert (own_records(foreign), viewer.get("/workouts"), viewer.get("/equipment")) == before

    # The same file with only new identities imports, so the conflict came from the kept ID.
    renamed = replace_ids(content, set(), {identity})
    response = viewer.client.post(f"{API}{WORKOUT_CSV}", content=renamed, headers=CSV_HEADERS)
    assert response.json() == {"created": 1, "skipped": 0}


def test_importing_a_foreign_measurement_identity_conflicts_and_writes_nothing(
    owners: tuple[Owner, Owner],
) -> None:
    viewer, foreign = owners
    content = foreign.client.get(f"{API}{BODY_CSV}").text.replace(DAY, "2026-11-01")
    before = own_records(foreign), viewer.get("/body-measurements")
    response = viewer.client.post(f"{API}{BODY_CSV}", content=content, headers=CSV_HEADERS)
    assert (response.status_code, response.json()) == (
        409,
        {"detail": "An imported body measurement identity is unavailable."},
    )
    assert (own_records(foreign), viewer.get("/body-measurements")) == before


def test_importing_an_own_export_skips_known_identities(owners: tuple[Owner, Owner]) -> None:
    viewer, _foreign = owners
    for path in (WORKOUT_CSV, BODY_CSV):
        content = viewer.client.get(f"{API}{path}").content
        response = viewer.client.post(f"{API}{path}", content=content, headers=CSV_HEADERS)
        assert response.json() == {"created": 0, "skipped": 1}
