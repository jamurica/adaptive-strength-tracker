"""The owner's own settings: which value applies, what it changes and what it leaves alone.

Synthetic data only. A value of the owner goes before the environment variable, and that one before
the default (DECISIONS 084).
"""

from collections.abc import Callable
from datetime import date, timedelta

import pytest
from ast_app.config import Settings
from ast_app.domain import ProfileName
from fastapi.testclient import TestClient

API = "/api/v1"
DAY = date(2026, 11, 30)
UNSET = {
    "muscle_map_moderate_from": None,
    "muscle_map_high_above": None,
    "body_mass_max_age_days": None,
    "default_exercises": None,
    "default_sets": None,
    "lighter_load_percent": None,
    "lighter_sets_percent": None,
}
DEFAULTS = UNSET | {
    "muscle_map_moderate_from": 10,
    "muscle_map_high_above": 20,
    "body_mass_max_age_days": 30,
    "lighter_load_percent": 90,
    "lighter_sets_percent": 60,
}
DAY_A = {"Leg Press": 100, "Barbell Bench Press": 80, "Seated Cable Row": 50}
DAY_B = {"Barbell Romanian Deadlift": 80, "Incline Dumbbell Press": 26, "Lat Pulldown": 60}


def get(client: TestClient, path: str, **params: object) -> dict:
    response = client.get(f"{API}{path}", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def put(client: TestClient, **values: object) -> dict:
    response = client.put(f"{API}/settings", json=values)
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def catalog(client: TestClient, run_seed: Callable[[], int]) -> dict[str, dict]:
    run_seed()
    found = client.get(f"{API}/exercises", params={"limit": 200}).json()
    return {item["canonical_name"]: item for item in found}


def log(client: TestClient, catalog: dict[str, dict], day: date, loads: dict[str, float]) -> None:
    exercises = [
        {
            "exercise_id": catalog[name]["id"],
            "loading_convention": catalog[name]["loading_convention"],
            "execution": catalog[name]["execution"],
            "sets": [
                {
                    "set_type": "working",
                    "status": "completed",
                    "weight_kg": load,
                    "repetitions": 8,
                }
            ]
            * 3,
        }
        for name, load in loads.items()
    ]
    payload = {
        "title": "Synthetic workout",
        "performed_on": day.isoformat(),
        "status": "completed",
        "exercises": exercises,
    }
    response = client.post(f"{API}/workouts", json=payload)
    assert response.status_code == 201, response.text


@pytest.fixture
def history(client: TestClient, catalog: dict[str, dict]) -> None:
    for number in range(8, 0, -1):
        log(client, catalog, DAY - timedelta(days=3 * number), (DAY_A, DAY_B)[number % 2])


def test_nothing_is_set_at_first_and_reading_stores_nothing(client: TestClient) -> None:
    first = get(client, "/settings")
    profiles = first.pop("profiles")
    assert [item["name"] for item in profiles] == list(ProfileName)
    sources = dict.fromkeys(UNSET, "default") | {
        "default_exercises": "recent_workouts",
        "default_sets": "recent_workouts",
    }
    assert first == {
        "own": UNSET,
        "inherited": DEFAULTS,
        "inherited_from": sources,
        "profile": {"name": "hybrid", "source": "default"},
        "updated_at": None,
    }
    assert get(client, "/settings") == first | {"profiles": profiles}


def test_own_values_replace_all_earlier_ones_and_can_be_unset(client: TestClient) -> None:
    saved = put(client, body_mass_max_age_days=0, default_sets=4)
    assert saved["own"] == UNSET | {"body_mass_max_age_days": 0, "default_sets": 4}
    assert saved["inherited"] == DEFAULTS and saved["updated_at"]
    limits = {"muscle_map_moderate_from": 7.25, "muscle_map_high_above": 7.25}
    assert put(client, **limits)["own"] == UNSET | limits
    assert put(client)["own"] == UNSET


@pytest.mark.parametrize(
    ("values", "message"),
    [
        ({"muscle_map_moderate_from": 5}, "Set both limits"),
        ({"muscle_map_high_above": 5}, "Set both limits"),
        ({"muscle_map_moderate_from": 6, "muscle_map_high_above": 5}, "cannot be lower"),
        ({"muscle_map_moderate_from": 1.005, "muscle_map_high_above": 5}, "decimal places"),
        ({"muscle_map_moderate_from": 0, "muscle_map_high_above": 5}, "greater than 0"),
        ({"body_mass_max_age_days": 366}, "less than or equal to 365"),
        ({"body_mass_max_age_days": 1.5}, "valid integer"),
        ({"default_exercises": 0}, "greater than or equal to 1"),
        ({"default_exercises": 11}, "less than or equal to 10"),
        ({"default_sets": 7}, "less than or equal to 6"),
        ({"default_sets": True}, "valid integer"),
        ({"lighter_load_percent": 49}, "greater than or equal to 50"),
        ({"lighter_load_percent": 96}, "less than or equal to 95"),
        ({"lighter_sets_percent": 29}, "greater than or equal to 30"),
        ({"lighter_sets_percent": 81}, "less than or equal to 80"),
        ({"default_sets": "3"}, "valid integer"),
        ({"theme": "light"}, "Extra inputs"),
    ],
)
def test_wrong_values_are_refused_and_change_nothing(
    client: TestClient, values: dict[str, object], message: str
) -> None:
    put(client, default_sets=2)
    before = get(client, "/settings")
    response = client.put(f"{API}/settings", json=values)
    assert response.status_code == 422
    assert message in response.text
    assert get(client, "/settings") == before


def test_an_own_value_goes_before_the_environment_and_that_before_the_default(
    settings: Settings,
    client_factory: Callable[[Settings], TestClient],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AST_MUSCLE_MAP_MODERATE_FROM", "4")
    monkeypatch.setenv("AST_MUSCLE_MAP_HIGH_ABOVE", "6")
    monkeypatch.setenv("AST_BODY_MASS_MAX_AGE_DAYS", "12")
    monkeypatch.setenv("AST_DEFAULT_SETS", "2")
    client = client_factory(Settings(database_url=settings.database_url, _env_file=None))
    environment = DEFAULTS | {
        "muscle_map_moderate_from": 4,
        "muscle_map_high_above": 6,
        "body_mass_max_age_days": 12,
        "default_sets": 2,
    }
    assert get(client, "/settings")["inherited"] == environment
    rules = get(client, "/analytics/muscle-map")["map_rules"]
    assert (rules["moderate_from"], rules["high_above"]) == (4, 6)

    size = get(client, "/planning/next-workout")["proposal"]["size"]
    assert (size["exercises"], size["sets"]) == (5, 2)
    assert not size["exercises_from_settings"] and size["sets_from_settings"]

    # Own limits hold even where the installation has others that would contradict one of them.
    put(client, muscle_map_moderate_from=8, muscle_map_high_above=9)
    rules = get(client, "/analytics/muscle-map")["map_rules"]
    assert (rules["moderate_from"], rules["high_above"]) == (8, 9)
    assert get(client, "/settings")["inherited"] == environment
    put(client)
    rules = get(client, "/analytics/muscle-map")["map_rules"]
    assert (rules["moderate_from"], rules["high_above"]) == (4, 6)


@pytest.mark.usefixtures("history")
def test_the_map_limits_change_the_levels_and_no_number(client: TestClient) -> None:
    def regions() -> dict[str, dict]:
        found = get(client, "/analytics/muscle-map", as_of=DAY.isoformat(), period="28")
        return {item["region"]: item for item in found["regions"]}

    before = regions()
    assert before["chest"]["level"] == "low"
    put(client, muscle_map_moderate_from=1, muscle_map_high_above=2)
    after = regions()
    assert after["chest"]["level"] == "high"
    assert {name: item | {"level": None} for name, item in after.items()} == {
        name: item | {"level": None} for name, item in before.items()
    }


def test_the_age_of_a_measurement_applies_to_every_view(
    client: TestClient, catalog: dict[str, dict]
) -> None:
    measured = {"measured_on": (DAY - timedelta(days=20)).isoformat(), "body_mass_kg": 80}
    assert client.post(f"{API}/body-measurements", json=measured).status_code == 201
    for days in (4, 1):
        log(client, catalog, DAY - timedelta(days=days), {"Pull-Up": None})
    pull_up = f"/exercises/{catalog['Pull-Up']['id']}/records"

    def estimated() -> tuple[int, str]:
        found = get(client, pull_up, as_of=DAY.isoformat())
        return found["model"]["body_mass_max_age_days"], str(found["groups"])

    default = estimated()
    assert default[0] == 30 and "e1rm" in default[1]
    put(client, body_mass_max_age_days=5)
    short = estimated()
    assert short[0] == 5 and short[1] != default[1]
    put(client)
    assert estimated() == default


@pytest.mark.usefixtures("history")
def test_the_default_size_applies_until_another_one_is_chosen(client: TestClient) -> None:
    def proposed(**params: object) -> dict:
        found = get(client, "/planning/next-workout", as_of=DAY.isoformat(), **params)
        return found["proposal"]

    usual = proposed()
    assert (usual["size"]["exercises"], usual["size"]["sets"]) == (3, 3)
    assert not usual["size"]["exercises_from_settings"] and not usual["size"]["sets_from_settings"]

    put(client, default_exercises=5)
    size = proposed()["size"]
    assert (size["exercises"], size["sets"]) == (5, 3)
    assert (size["exercises_from_settings"], size["sets_from_settings"]) == (True, False)
    assert not size["exercises_chosen"] and size["workouts"] == 8
    size = proposed(exercises=2, sets=4)["size"]
    assert (size["exercises"], size["sets"], size["exercises_chosen"]) == (2, 4, True)
    assert not size["exercises_from_settings"]
    put(client)
    assert proposed() == usual


@pytest.mark.usefixtures("history")
def test_a_waiting_proposal_follows_a_changed_default_and_says_why(client: TestClient) -> None:
    put(client, default_exercises=4, default_sets=2)
    saved = client.post(f"{API}/planning/proposals", json={"as_of": DAY.isoformat()})
    assert saved.status_code == 201, saved.text
    size = saved.json()["size"]
    assert (size["exercises"], size["sets"]) == (4, 2)
    assert size["exercises_from_settings"] and size["sets_from_settings"]
    again = get(client, "/planning/next-workout", as_of=DAY.isoformat())
    assert again["proposal"]["id"] == saved.json()["id"] and again["regenerated"] == []

    put(client, default_exercises=3, default_sets=2)
    changed = get(client, "/planning/next-workout", as_of=DAY.isoformat())
    assert changed["regenerated"] == ["size_changed"]
    assert changed["proposal"]["id"] is None and changed["proposal"]["size"]["exercises"] == 3


def test_a_default_without_a_history_replaces_the_general_one(
    client: TestClient, catalog: dict[str, dict]
) -> None:
    put(client, default_sets=5)
    size = get(client, "/planning/next-workout", as_of=DAY.isoformat())["proposal"]["size"]
    assert (size["exercises"], size["sets"], size["workouts"]) == (5, 5, 0)
