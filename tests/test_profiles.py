"""Training profiles (V0.5b, DECISIONS 089): their values, what goes first and what stays as it is.

Synthetic data only. ``data/hybrid_results.json`` holds the results from before the profiles, and
Hybrid must give them again.
"""

import hashlib
import json
import sqlite3
from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from itertools import product
from pathlib import Path

import pytest
from ast_app import next_workout, profile_preview, progression
from ast_app.analytics import (
    DEFAULT_PROGRESSION_CONFIG,
    Action,
    ComparisonKey,
    ExerciseProfile,
    SetObservation,
    recommend_next,
    resolve_rep_range,
)
from ast_app.analytics.loads import harder
from ast_app.analytics.model import HARD_ABDOMINALS, MANY_REPETITIONS
from ast_app.config import Settings
from ast_app.data_file import ADDED_LATER
from ast_app.domain import (
    EquipmentType,
    LoadingConvention,
    Mechanics,
    ProfileName,
    SetStatus,
    SetType,
)
from ast_app.planning import DEFAULT_PLAN_CONFIG, starter_id
from ast_app.planning.profiles import (
    BODYWEIGHT_ABDOMINALS,
    FREE_WEIGHT_COMPOUNDS,
    HEAVY_LIFTS,
    LIGHT_EXERCISES,
    PROFILES,
    TrainingProfile,
    plan_rules,
    progression_rules,
)
from ast_app.starter_catalog import load_catalog
from fastapi.testclient import TestClient
from hybrid_results import LAST, RESULTS, collected
from pydantic import ValidationError

API = "/api/v1"
NEXT, SAVED = "/planning/next-workout", "/planning/proposals"
TARGETS = "/progression/recommendations"
DAY = LAST + timedelta(days=2)
STRENGTH, MAINTENANCE = ProfileName.STRENGTH, ProfileName.MAINTENANCE
OTHERS = [name for name in ProfileName if name != ProfileName.HYBRID]
CATALOG = {record.slug: record for record in load_catalog()}


# The values.


def test_the_lists_of_exercises_follow_the_catalog() -> None:
    """A new catalog exercise needs a decision about its ranges, so this fails for one."""
    loaded = {
        slug
        for slug, item in CATALOG.items()
        if item.loading_convention != LoadingConvention.BODYWEIGHT
    }
    free = {
        slug
        for slug in loaded
        if CATALOG[slug].mechanics == Mechanics.COMPOUND
        and (
            CATALOG[slug].equipment_type in (EquipmentType.BARBELL, EquipmentType.DUMBBELL)
            or CATALOG[slug].loading_convention == LoadingConvention.ADDED
        )
    }
    left_out = {"barbell-behind-the-neck-press", "ez-bar-upright-row", "dumbbell-goblet-squat"}
    assert free == {*HEAVY_LIFTS, *FREE_WEIGHT_COMPOUNDS} | left_out
    light = {slug for slug in loaded if CATALOG[slug].mechanics == Mechanics.ISOLATION}
    assert set(LIGHT_EXERCISES) == light | {"cable-face-pull"}
    assert {*BODYWEIGHT_ABDOMINALS, *MANY_REPETITIONS, *HARD_ABDOMINALS} <= set(CATALOG)
    for listed in (HEAVY_LIFTS, FREE_WEIGHT_COMPOUNDS, LIGHT_EXERCISES):
        assert len(set(listed)) == len(listed)


def test_hybrid_is_the_rules_of_ast_and_nothing_else() -> None:
    hybrid = PROFILES[ProfileName.HYBRID]
    assert hybrid == TrainingProfile(name=ProfileName.HYBRID, version="hybrid-v1")
    assert plan_rules(ProfileName.HYBRID) is DEFAULT_PLAN_CONFIG
    assert progression_rules(ProfileName.HYBRID) is DEFAULT_PROGRESSION_CONFIG


@pytest.mark.parametrize(
    ("name", "plan", "targets"),
    [
        # Hybrid and Maintenance: the hashes of the rules of AST.
        ("hybrid", "7d48dbf413b5e4c0", "6ea72172c1b0baea"),
        ("strength", "ce9dfaba461efacf", "982e6b566a81b576"),
        ("hypertrophy", "ae0935f66b449740", "62c2eba8c7d7f92e"),
        ("maintenance", "7d48dbf413b5e4c0", "6ea72172c1b0baea"),
    ],
)
def test_one_version_has_one_content(name: str, plan: str, targets: str) -> None:
    """Saved results name these rules, so a changed value needs a new version of the profile."""
    profile = ProfileName(name)
    rules = plan_rules(profile), progression_rules(profile)
    assert [item.payload_hash()[:16] for item in rules] == [plan, targets]
    own = f"-{PROFILES[profile].version}" if profile not in ("hybrid", "maintenance") else ""
    # Version 2 of these has ranges for the exercises of version 2 of the catalog.
    assert PROFILES[profile].version == f"{name}-v{2 if own else 1}"
    assert [item.version for item in rules] == [f"ast-plan-v4{own}", f"ast-progression-v3{own}"]


@pytest.mark.parametrize(
    ("slug", "hybrid", "strength", "hypertrophy"),
    [
        ("barbell-bench-press", (5, 8), (3, 6), (6, 10)),
        ("barbell-overhead-press", (8, 10), (5, 8), (8, 12)),
        ("weighted-pull-up", (8, 10), (5, 8), (8, 12)),
        ("barbell-behind-the-neck-press", (8, 10), (8, 10), (8, 12)),
        ("leg-press", (8, 10), (8, 10), (8, 12)),
        ("dumbbell-lateral-raise", (8, 10), (8, 10), (10, 15)),
        ("push-up", (8, 10), (8, 10), (8, 12)),
        ("hanging-knee-raise", (12, 20), (12, 20), (12, 20)),
        ("barbell-sumo-deadlift", (5, 8), (3, 6), (6, 10)),
        ("incline-barbell-bench-press", (8, 10), (5, 8), (8, 12)),
        ("ez-bar-upright-row", (8, 10), (8, 10), (8, 12)),
        ("lying-leg-curl", (8, 10), (8, 10), (10, 15)),
        ("crunch", (12, 20), (12, 20), (12, 20)),
        ("kettlebell-swing", (12, 20), (12, 20), (12, 20)),
        ("hanging-leg-raise", (8, 15), (8, 15), (8, 15)),
        ("an exercise of the owner", (8, 10), (8, 10), (8, 12)),
    ],
)
def test_the_ranges_of_the_profiles(
    slug: str, hybrid: tuple[int, int], strength: tuple[int, int], hypertrophy: tuple[int, int]
) -> None:
    exercise_id = starter_id(slug)
    found = {
        name: resolve_rep_range(exercise_id, {}, progression_rules(name)).bounds
        for name in ProfileName
    }
    assert found == {
        "hybrid": hybrid,
        "strength": strength,
        "hypertrophy": hypertrophy,
        "maintenance": hybrid,
    }
    # An own range of the owner goes first in every profile.
    for name in ProfileName:
        own = resolve_rep_range(exercise_id, {exercise_id: (7, 9)}, progression_rules(name))
        assert (own.bounds, own.source) == ((7, 9), "user")


@pytest.mark.parametrize("to", [STRENGTH, ProfileName.HYPERTROPHY])
@pytest.mark.parametrize("start", list(ProfileName))
def test_a_change_of_the_profile_gives_no_jump_of_the_load(
    start: ProfileName, to: ProfileName
) -> None:
    """The first target is at most 5% or one step above the last load, saved targets or not."""
    day, recalibrated = date(2026, 12, 14), 0
    for slug, item in CATALOG.items():
        if item.loading_convention not in (LoadingConvention.TOTAL, LoadingConvention.PER_HAND):
            continue
        key = ComparisonKey(
            exercise_id=starter_id(slug),
            equipment_id=None,
            loading_convention=item.loading_convention,
            execution=item.execution,
        )
        old, new = (
            resolve_rep_range(key.exercise_id, {}, progression_rules(name)) for name in (start, to)
        )
        # Two repetitions more than the old range are still trained in it without a new load.
        for load, repetitions in product((10, 40, 100, 180), range(old.low, old.high + 3)):
            sets = [
                SetObservation(
                    key=key,
                    workout_id=f"w{back}",
                    set_id=f"w{back}-{number}",
                    performed_on=day - timedelta(days=back),
                    set_type=SetType.WORKING,
                    status=SetStatus.COMPLETED,
                    weight_kg=Decimal(load),
                    repetitions=repetitions,
                    rir=None,
                    order=(0, number),
                )
                for back in (9, 2)
                for number in range(3)
            ]
            for previous in (None, old.bounds):
                found = recommend_next(
                    key,
                    sets,
                    as_of=day,
                    rep_range=new,
                    exercise=ExerciseProfile(
                        equipment_type=item.equipment_type, mechanics=item.mechanics
                    ),
                    previous_range=previous,
                    config=progression_rules(to),
                )
                if found.target is None:
                    # Too many repetitions for an estimate, so there is no load at all.
                    assert repetitions > 15
                    continue
                step = harder(found.scale, Decimal(load), found.min_step_kg).load_kg or 0
                most = max(Decimal(load) * Decimal("1.05"), step)
                assert found.target.load_kg <= most, (slug, load, repetitions, previous)
                recalibrated += found.action == Action.RECALIBRATE
    assert recalibrated


def test_a_profile_sets_its_values_whole() -> None:
    values = {"name": STRENGTH, "version": "strength-v0"}
    for wrong in (
        {"rep_range": (5, 8)},
        {"exercise_rep_ranges": ()},
        {"sets": 0},
        {"map_limits": (Decimal(5), Decimal(4))},
        {"map_limits": (Decimal(0), Decimal(4))},
    ):
        with pytest.raises(ValueError):
            TrainingProfile(**values, **wrong)
    with pytest.raises(ValueError, match="exactly one weight"):
        replace(DEFAULT_PLAN_CONFIG, region_weights=(("chest", 1.0),))


# The demo.


@pytest.fixture
def database(demo_database: Path) -> Path:
    return demo_database


@pytest.fixture
def demo(
    database: Path,
    client_factory: Callable[[Settings], TestClient],
    set_today: Callable[..., None],
) -> TestClient:
    set_today(DAY, next_workout, progression, profile_preview)
    return client_factory(Settings(database_url=f"sqlite:///{database.as_posix()}", _env_file=None))


def get(client: TestClient, path: str, **params: object) -> dict | list:
    response = client.get(f"{API}{path}", params=params)
    assert response.status_code == 200, (path, response.text)
    return response.json()


def send(client: TestClient, method: str, path: str, payload: dict | None = None) -> dict:
    response = client.request(method, f"{API}{path}", json=payload)
    assert response.status_code in (200, 201), (path, response.text)
    return response.json()


def choose(client: TestClient, name: str | None) -> dict:
    return send(client, "PUT", "/settings/profile", {"profile": name})


def stored(path: Path, *left_out: str) -> dict[str, str]:
    """A hash of the rows of every table."""
    connection = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
    try:
        tables = [
            name
            for (name,) in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        ]
        return {
            name: hashlib.sha256(
                repr(sorted(map(repr, connection.execute(f'SELECT * FROM "{name}"')))).encode()
            ).hexdigest()
            for name in tables
            if name not in left_out
        }
    finally:
        connection.close()


def test_hybrid_gives_the_results_from_before_the_profiles(demo: TestClient) -> None:
    expected = json.loads(RESULTS.read_text(encoding="utf-8"))
    assert len(expected) == 63
    for chosen in (None, "hybrid"):
        choose(demo, chosen)
        # Through JSON, so that both sides have the same types.
        found = json.loads(json.dumps(dict(collected(demo))))
        assert found.keys() == expected.keys()
        for key, value in expected.items():
            assert found[key] == value, key


def test_another_profile_changes_proposals_targets_and_levels_but_no_number(
    demo: TestClient,
) -> None:
    def results() -> dict[str, object]:
        return {key: value for key, value in collected(demo) if str(LAST) in key}

    before = results()
    for name in OTHERS:
        choose(demo, name)
        after = results()
        changed = {key.split()[0] for key in before if before[key] != after[key]}
        targets = {"targets"} if name != MAINTENANCE else set()
        assert changed == {"proposal", "map", *targets}, name
        # The map: the same sets of each region, with the levels of the profile.
        [key] = [key for key in before if key.startswith("map") and key.endswith("28")]
        moderate_from, high_above = PROFILES[name].map_limits
        assert [(region, sets) for region, _, sets in before[key][1:]] == [
            (region, sets) for region, _, sets in after[key][1:]
        ]
        for region, level, sets in after[key][1:]:
            expected = (
                "low" if sets < moderate_from else "high" if sets > high_above else "moderate"
            )
            assert level == (expected if sets else "none"), (name, region)


@pytest.mark.parametrize("name", OTHERS)
def test_records_goals_and_analytics_do_not_read_the_profile(
    demo: TestClient, name: ProfileName
) -> None:
    day = LAST.isoformat()
    exercises = {
        item["exercise_id"]
        for workout in get(demo, "/workouts")[:4]
        for item in get(demo, f"/workouts/{workout['id']}")["exercises"]
    }
    goals = [item["id"] for item in get(demo, "/goals", as_of=day)]
    assert exercises and goals
    paths = [
        "/workouts",
        "/goals",
        "/analytics/stagnation",
        "/analytics/overview",
        "/analytics/muscle-volume",
        "/dashboard",
        *(f"/exercises/{item}/{view}" for item in exercises for view in ("records", "strength")),
        *(f"/goals/{item}/forecast" for item in goals),
    ]

    def responses() -> list[object]:
        return [get(demo, path, as_of=day) for path in paths]

    before = responses()
    choose(demo, name)
    assert responses() == before


# What goes first.


def values(client: TestClient) -> tuple[object, ...]:
    found = get(client, "/settings")
    names = ("default_sets", "muscle_map_moderate_from", "muscle_map_high_above")
    used = [found["own"][name] or found["inherited"][name] for name in names]
    sources = ["own" if found["own"][name] else found["inherited_from"][name] for name in names]
    rules = get(client, "/analytics/muscle-map", as_of=LAST.isoformat())["map_rules"]
    assert used[1:] == [rules["moderate_from"], rules["high_above"]]
    size = get(client, NEXT, as_of=DAY.isoformat())["proposal"]["size"]
    assert used[0] in (None, size["sets"])
    assert size["sets_from_profile"] == (sources[0] == "profile")
    assert size["sets_from_settings"] == (sources[0] in ("own", "environment"))
    return (*used, *dict.fromkeys(sources))


def test_the_own_value_goes_before_the_profile_and_that_before_the_default(
    demo: TestClient,
) -> None:
    assert values(demo) == (None, 10, 20, "recent_workouts", "default")
    assert get(demo, "/settings")["profile"] == {"name": "hybrid", "source": "default"}
    assert choose(demo, "strength")["profile"] == {"name": "strength", "source": "own"}
    assert values(demo) == (4, 5, 10, "profile")
    own = {"default_sets": 3, "muscle_map_moderate_from": 7, "muscle_map_high_above": 8}
    send(demo, "PUT", "/settings", own)
    assert values(demo) == (3, 7, 8, "own")
    # The form of the values does not touch the profile, and a cleared value follows it again.
    send(demo, "PUT", "/settings", {"default_sets": 5})
    assert values(demo) == (5, 5, 10, "own", "profile")
    send(demo, "PUT", "/settings", {})
    assert values(demo) == (4, 5, 10, "profile")
    assert choose(demo, "maintenance")["own"] == dict.fromkeys(get(demo, "/settings")["own"])
    assert values(demo) == (2, 3, 9, "profile")
    # A choice for one workout goes before all of them.
    chosen = get(demo, NEXT, as_of=DAY.isoformat(), sets=5)["proposal"]["size"]
    assert (chosen["sets"], chosen["sets_chosen"], chosen["sets_from_profile"]) == (5, True, False)
    choose(demo, None)
    assert values(demo) == (None, 10, 20, "recent_workouts", "default")


def test_the_environment_stands_between_the_profile_and_the_default(
    database: Path,
    client_factory: Callable[[Settings], TestClient],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AST_MUSCLE_MAP_MODERATE_FROM", "6")
    monkeypatch.setenv("AST_MUSCLE_MAP_HIGH_ABOVE", "13")
    monkeypatch.setenv("AST_DEFAULT_SETS", "1")
    url = f"sqlite:///{database.as_posix()}"
    client = client_factory(Settings(database_url=url, _env_file=None))
    # Hybrid holds no value, so an installation with its own values keeps them.
    for name in (None, "hybrid"):
        choose(client, name)
        assert values(client) == (1, 6, 13, "environment")
    choose(client, "hypertrophy")
    assert values(client) == (4, 12, 20, "profile")

    monkeypatch.setenv("AST_TRAINING_PROFILE", "maintenance")
    client = client_factory(Settings(database_url=url, _env_file=None))
    assert values(client) == (4, 12, 20, "profile")
    assert get(client, "/settings")["profile"] == {"name": "hypertrophy", "source": "own"}
    assert choose(client, None)["profile"] == {"name": "maintenance", "source": "environment"}
    assert values(client) == (2, 3, 9, "profile")
    monkeypatch.setenv("AST_TRAINING_PROFILE", "bulk")
    with pytest.raises(ValidationError, match="training_profile"):
        Settings(database_url=url, _env_file=None)


@pytest.mark.parametrize("payload", [{"profile": "bulk"}, {"profile": 1}, {}, {"name": "strength"}])
def test_a_wrong_profile_is_refused_and_changes_nothing(
    demo: TestClient, database: Path, payload: dict
) -> None:
    choose(demo, "strength")
    before = stored(database)
    assert demo.put(f"{API}/settings/profile", json=payload).status_code == 422
    assert demo.get(f"{API}/settings/profiles/bulk/preview").status_code == 422
    assert stored(database) == before


def test_the_ranges_in_use_name_their_source(demo: TestClient) -> None:
    def ranges() -> dict[str, tuple]:
        return {
            item["exercise_name"]: (item["low"], item["high"], item["source"])
            for item in get(demo, "/progression/rep-ranges/in-use")
        }

    # Maintenance sets no range, so the rules of AST stay the source there too.
    for name in (None, "maintenance"):
        choose(demo, name)
        assert {source for _, _, source in ranges().values()} == {"default"}
    assert set(ranges().values()) == {(5, 8, "default"), (8, 10, "default"), (12, 20, "default")}
    bench = starter_id("barbell-bench-press")
    send(demo, "PUT", f"/progression/rep-ranges/{bench}", {"rep_min": 4, "rep_max": 6})
    choose(demo, "strength")
    found = ranges()
    assert found["Barbell Bench Press"] == (4, 6, "own")
    assert found["Barbell Deadlift"] == (3, 6, "profile")
    # The same range as in the rules of AST, but the profile is where it comes from.
    assert found["Dumbbell Lateral Raise"] == (8, 10, "profile")
    targets = get(demo, "/progression/next-session", as_of=DAY.isoformat())
    assert (targets["profile"], targets["version"]) == (
        "strength",
        "ast-progression-v3-strength-v2",
    )
    used = {
        item["group"]["exercise_name"]: tuple(item["rep_range"].values())
        for item in targets["groups"]
    }
    assert used["Barbell Bench Press"] == (4, 6, "user", False)
    assert used["Barbell Deadlift"] == (3, 6, "exercise_default", True)


# Saved results.


def waiting(client: TestClient, **params: object) -> dict:
    return get(client, NEXT, **params)


@pytest.fixture
def saved(demo: TestClient) -> dict:
    """A proposal of Hybrid that waits for its workout."""
    return send(demo, "POST", SAVED, {"accept": True})


@pytest.mark.parametrize("name", OTHERS)
def test_a_saved_proposal_stays_after_a_change_of_the_profile(
    demo: TestClient, database: Path, saved: dict, name: ProfileName
) -> None:
    assert (saved["profile"], saved["version"]) == ("hybrid", "ast-plan-v4")
    before = stored(database, "user_settings")
    choose(demo, name)
    shown = waiting(demo)
    assert shown == {
        "proposal": saved,
        "regenerated": [],
        "changes": [],
        "profile": name,
        "plan": None,
    }
    assert get(demo, f"{SAVED}/{saved['id']}") == saved
    assert get(demo, SAVED)[0] == saved
    assert stored(database, "user_settings") == before

    # A new one is made on request only, and it says why.
    fresh = waiting(demo, profile="current")
    assert fresh["regenerated"] == ["profile_changed"]
    assert (fresh["proposal"]["id"], fresh["proposal"]["profile"]) == (None, name)
    assert fresh["proposal"]["size"]["sets"] == PROFILES[name].sets
    assert stored(database, "user_settings") == before
    # Back to Hybrid, nothing has happened.
    choose(demo, None)
    assert waiting(demo, profile="current") == {**shown, "profile": "hybrid"}


def test_a_saved_proposal_is_swapped_by_the_rules_it_was_made_with(
    demo: TestClient, saved: dict
) -> None:
    choose(demo, "strength")
    index = next(i for i, item in enumerate(saved["items"]) if item["substitutes"])
    item = saved["items"][index]
    payload = {
        "item_id": item["id"],
        "exercise_id": item["substitutes"][0]["group"]["exercise_id"],
    }
    swapped = send(demo, "POST", f"{SAVED}/{saved['id']}/swap", payload)
    assert (swapped["profile"], swapped["version"]) == ("hybrid", "ast-plan-v4")
    new = swapped["items"][index]
    assert new["group"] == item["substitutes"][0]["group"]
    assert (new["sets"], new["rep_low"], new["rep_high"]) == (
        item["substitutes"][0]["sets"],
        item["substitutes"][0]["rep_low"],
        item["substitutes"][0]["rep_high"],
    )
    assert [item for i, item in enumerate(swapped["items"]) if i != index] == [
        item for i, item in enumerate(saved["items"]) if i != index
    ] or swapped["status"] == "modified"
    assert waiting(demo)["proposal"] == swapped


def log_deadlift(client: TestClient, day: date) -> None:
    [group] = [
        item["group"]
        for item in get(client, "/progression/next-session", as_of=LAST.isoformat())["groups"]
        if item["group"]["exercise_name"] == "Barbell Deadlift"
    ]
    entry = {
        name: group[name]
        for name in ("exercise_id", "equipment_id", "loading_convention", "execution")
    }
    one = {"set_type": "working", "status": "completed", "weight_kg": 150, "repetitions": 5}
    workout = {
        "title": "Synthetic workout",
        "performed_on": day.isoformat(),
        "status": "completed",
        "exercises": [entry | {"sets": [one] * 3}],
    }
    send(client, "POST", "/workouts", workout)


def test_after_the_workout_the_new_profile_proposes_the_next_one(
    demo: TestClient, saved: dict, set_today: Callable[..., None]
) -> None:
    choose(demo, "strength")
    log_deadlift(demo, DAY)
    set_today(DAY + timedelta(days=2), next_workout, progression)
    found = waiting(demo)
    assert found["regenerated"] == ["workouts_changed", "profile_changed"]
    assert found["proposal"]["profile"] == "strength"
    assert found["proposal"]["version"] == "ast-plan-v4-strength-v2"
    old = get(demo, f"{SAVED}/{saved['id']}")
    assert {**old, "outcome": None, "items": None} == {**saved, "outcome": None, "items": None}
    second = send(demo, "POST", SAVED, {})
    assert (second["profile"], second["version"]) == ("strength", "ast-plan-v4-strength-v2")
    assert second["size"]["sets_from_profile"] and second["size"]["sets"] == 4
    choose(demo, None)
    assert waiting(demo)["proposal"] == second


def test_saved_targets_keep_their_range_and_their_rules(demo: TestClient, database: Path) -> None:
    send(demo, "POST", TARGETS, {"as_of": DAY.isoformat()})
    before = get(demo, TARGETS)
    rows = stored(database, "user_settings")
    choose(demo, "strength")
    assert get(demo, TARGETS) == before
    assert stored(database, "user_settings") == rows
    live = {
        item["group"]["exercise_name"]: item
        for item in get(demo, "/progression/next-session", as_of=DAY.isoformat())["groups"]
    }
    deadlift = live["Barbell Deadlift"]
    assert deadlift["saved"]["target"]["rep_low"] == 5 and deadlift["target"]["rep_low"] == 3
    assert not deadlift["saved"]["matches_live"]

    log_deadlift(demo, DAY + timedelta(days=1))
    later = send(demo, "POST", TARGETS, {"as_of": (DAY + timedelta(days=1)).isoformat()})
    assert {item["version"] for item in later["saved"]} == {"ast-progression-v3-strength-v2"}
    found = {item["id"]: item for item in get(demo, TARGETS, limit=100)}
    [old] = [item for item in before if item["group"] == deadlift["group"]][:1]
    after = found[old["id"]]
    assert (after["version"], after["target"]) == ("ast-progression-v3", old["target"])
    assert after["outcome"]["status"] == "evaluated"


# The preview.

PLANNED = ("sets", "rep_low", "rep_high", "target_rir", "load_kg", "needs_own_load")


@pytest.mark.parametrize("name", OTHERS)
def test_the_preview_stores_nothing_and_shows_what_happens(
    demo: TestClient, database: Path, name: ProfileName
) -> None:
    def ranges() -> dict[str, tuple[int, int]]:
        return {
            item["exercise_name"]: (item["low"], item["high"])
            for item in get(demo, "/progression/rep-ranges/in-use")
        }

    def exercises() -> list[tuple]:
        found = waiting(demo)["proposal"]["items"]
        return [
            (item["group"]["exercise_name"], item["group"]["loading_convention"])
            + tuple(item[key] for key in PLANNED)
            for item in found
        ]

    def levels() -> dict[str, str]:
        found = get(demo, "/analytics/muscle-map", as_of=DAY.isoformat(), period="28")
        return {item["region"]: item["level"] for item in found["regions"]}

    bench = starter_id("barbell-bench-press")
    send(demo, "PUT", f"/progression/rep-ranges/{bench}", {"rep_min": 4, "rep_max": 6})
    before = stored(database)
    old = ranges(), exercises(), levels()
    preview = get(demo, f"/settings/profiles/{name}/preview")
    assert stored(database) == before

    choose(demo, name)
    new = ranges(), exercises(), levels()

    def listed(items: list[dict]) -> list[tuple]:
        return [
            (item["exercise_name"], item["loading_convention"])
            + tuple(item[key] for key in PLANNED)
            for item in items
        ]

    assert (preview["current"], preview["profile"]) == ("hybrid", name)
    assert (listed(preview["workout_now"]), listed(preview["workout_then"])) == (old[1], new[1])
    assert {
        item["exercise_name"]: (tuple(item["now"].values()), tuple(item["then"].values()))
        for item in preview["ranges"]
    } == {key: (old[0][key], new[0][key]) for key in old[0] if old[0][key] != new[0][key]}
    assert (preview["trained_exercises"], preview["own_ranges"]) == (len(old[0]), 1)
    assert {item["region"]: (item["now"], item["then"]) for item in preview["levels"]} == {
        key: (old[2][key], new[2][key]) for key in old[2] if old[2][key] != new[2][key]
    }
    assert [item["then"]["value"] for item in preview["values"]] == list(values(demo)[:3])
    assert {item["then"]["source"] for item in preview["values"]} == {"profile"}
    assert preview["goals"] == 4


def test_the_preview_names_own_values_and_saved_results_as_staying(
    demo: TestClient, saved: dict
) -> None:
    send(demo, "PUT", "/settings", {"default_sets": 5})
    send(demo, "POST", TARGETS, {"as_of": DAY.isoformat()})
    preview = get(demo, "/settings/profiles/maintenance/preview")
    sets = preview["values"][0]
    assert sets["name"] == "default_sets"
    assert sets["now"] == sets["then"] == {"value": 5, "source": "own"}
    assert preview["waiting_proposals"] == 1 and preview["open_targets"] > 0
    assert preview["ranges"] == []
    # The profile in use changes nothing.
    same = get(demo, "/settings/profiles/hybrid/preview")
    assert same["ranges"] == same["levels"] == []
    assert same["workout_now"] == same["workout_then"]
    assert all(item["now"] == item["then"] for item in same["values"])


# The file with all data.


@pytest.fixture
def empty(
    database_factory: Callable[[str], Settings], client_factory: Callable[[Settings], TestClient]
) -> Iterator[TestClient]:
    yield client_factory(database_factory("empty.sqlite3"))


def upload(client: TestClient, content: dict, status: int = 200) -> dict:
    headers = {"Content-Type": "application/json"}
    response = client.post(f"{API}/transfer/data", content=json.dumps(content), headers=headers)
    assert response.status_code == status, response.text
    return response.json()


def test_the_profile_and_its_results_are_in_the_file(demo: TestClient, empty: TestClient) -> None:
    choose(demo, "strength")
    saved = send(demo, "POST", SAVED, {})
    send(demo, "POST", TARGETS, {"as_of": DAY.isoformat()})
    content = get(demo, "/transfer/data.json")
    assert content["tables"]["user_settings"][0]["training_profile"] == "strength"
    versions = {row["version"] for row in content["tables"]["model_versions"]}
    assert {"ast-plan-v4-strength-v2", "ast-progression-v3-strength-v2"} <= versions
    upload(empty, content)
    assert get(empty, "/settings")["profile"] == {"name": "strength", "source": "own"}
    copied = get(empty, f"{SAVED}/{saved['id']}")
    assert (copied["profile"], copied["version"]) == ("strength", "ast-plan-v4-strength-v2")
    assert get(empty, "/transfer/data.json")["tables"].keys() == content["tables"].keys()
    # Other rules under the same version are refused.
    for row in content["tables"]["model_versions"]:
        if row["version"] == "ast-plan-v4-strength-v2":
            row["config"]["default_sets"] = 6
            text = json.dumps(row["config"], sort_keys=True, separators=(",", ":"))
            row["config_hash"] = hashlib.sha256(text.encode()).hexdigest()
    assert "different here" in upload(empty, content, 409)["detail"]


def test_a_file_from_before_the_profiles_is_read_and_a_wrong_one_refused(
    demo: TestClient, empty: TestClient
) -> None:
    assert ("user_settings", "training_profile") in ADDED_LATER
    send(demo, "PUT", "/settings", {"default_sets": 2})
    content = get(demo, "/transfer/data.json")
    [row] = content["tables"]["user_settings"]
    row["training_profile"] = "bulk"
    assert "training_profile" in upload(empty, content, 422)["detail"]
    del row["training_profile"]
    upload(empty, content)
    found = get(empty, "/settings")
    assert found["profile"] == {"name": "hybrid", "source": "default"}
    assert found["own"]["default_sets"] == 2


def test_only_a_chosen_profile_in_the_settings_is_something_to_import(
    demo: TestClient, empty: TestClient
) -> None:
    choose(demo, "maintenance")
    send(empty, "PUT", "/settings", {})
    upload(empty, get(demo, "/transfer/data.json"))
    assert get(empty, "/settings")["profile"] == {"name": "maintenance", "source": "own"}
