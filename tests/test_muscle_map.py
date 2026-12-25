"""Muscle map: regions, value per set, levels, effort split, periods and API (synthetic data)."""

import re
from collections.abc import Callable
from datetime import date, timedelta
from decimal import Decimal as D
from itertools import count
from pathlib import Path

import pytest
from ast_app.analytics import (
    BODY_REGIONS,
    DEFAULT_MUSCLE_MAP_CONFIG,
    BodyRegion,
    ComparisonKey,
    EffortSplit,
    Exclusion,
    MapPeriod,
    MuscleMap,
    MuscleMapConfig,
    MuscleShare,
    RegionVolume,
    SetObservation,
    VolumeLevel,
    build_muscle_map,
    volume_level,
    weekly_muscle_volume,
)
from ast_app.analytics.muscle_map import shown_value
from ast_app.config import Settings
from ast_app.domain import (
    Execution,
    LoadingConvention,
    MuscleRole,
    MuscleView,
    SetStatus,
    SetType,
)
from fastapi.testclient import TestClient
from pydantic import ValidationError

API = "/api/v1"
ROOT = Path(__file__).resolve().parents[1]
# Thursday. Its Monday-start week began on 2026-12-07.
THURSDAY = date(2026, 12, 10)
VOCABULARY = tuple(muscle for region in BODY_REGIONS for muscle in region.muscles)
PRIMARY, SECONDARY = MuscleRole.PRIMARY, MuscleRole.SECONDARY
NUMBERS = count(1)

ASSIGNMENTS = {
    "press": (
        MuscleShare("anterior_deltoids", PRIMARY, D(1)),
        MuscleShare("lateral_deltoids", SECONDARY, D("0.5")),
        MuscleShare("triceps", SECONDARY, D("0.5")),
    ),
    "face_pull": (
        MuscleShare("posterior_deltoids", SECONDARY, D("0.5")),
        MuscleShare("rotator_cuff", SECONDARY, D("0.5")),
    ),
    "row": (
        MuscleShare("lats", PRIMARY, D(1)),
        MuscleShare("upper_back", PRIMARY, D(1)),
        MuscleShare("biceps", SECONDARY, D("0.5")),
    ),
    "bench": (MuscleShare("pectorals", PRIMARY, D(1)),),
    "knee_raise": (
        MuscleShare("abdominals", PRIMARY, D(1)),
        MuscleShare("obliques", SECONDARY, D("0.5")),
    ),
}


def lift(
    exercise: str,
    *,
    rir: str | None = "2",
    on: date = THURSDAY,
    workout: str = "w1",
    reps: int = 8,
    set_type: SetType = SetType.WORKING,
    status: SetStatus = SetStatus.COMPLETED,
    convention: LoadingConvention = LoadingConvention.TOTAL,
) -> SetObservation:
    number = next(NUMBERS)
    return SetObservation(
        key=ComparisonKey(
            exercise_id=exercise,
            equipment_id=None,
            loading_convention=convention,
            execution=Execution.BILATERAL,
        ),
        workout_id=workout,
        set_id=f"set-{number}",
        performed_on=on,
        set_type=set_type,
        status=status,
        weight_kg=D(50),
        repetitions=reps,
        rir=D(rir) if rir is not None else None,
        order=(0, number),
    )


def mapped(
    sets: list[SetObservation],
    *,
    as_of: date = THURSDAY,
    kind: MapPeriod = MapPeriod.LAST_7_DAYS,
    config: MuscleMapConfig = DEFAULT_MUSCLE_MAP_CONFIG,
) -> MuscleMap:
    return build_muscle_map(
        sets, ASSIGNMENTS, muscles=VOCABULARY, as_of=as_of, kind=kind, config=config
    )


def region(result: MuscleMap, slug: str) -> RegionVolume:
    [found] = [item for item in result.regions if item.region.slug == slug]
    return found


# Regions


def test_every_vocabulary_muscle_belongs_to_exactly_one_region(client: TestClient) -> None:
    stored = client.get(f"{API}/muscles").json()
    assert len(stored) == 22 and len(BODY_REGIONS) == 16
    assert sorted(VOCABULARY) == sorted(muscle["slug"] for muscle in stored)
    # Each muscle is visible on a view the vocabulary gives it.
    views = {muscle: item.views for item in BODY_REGIONS for muscle in item.muscles}
    for muscle in stored:
        view = MuscleView(muscle["view"])
        assert view == MuscleView.BOTH or view in views[muscle["slug"]], muscle["slug"]


def test_the_drawing_has_exactly_the_regions_and_views_of_the_mapping() -> None:
    source = (ROOT / "frontend/src/body-shapes.ts").read_text(encoding="utf-8")
    [listed] = re.findall(r"bodyRegions = \[(.*?)\] as const", source, re.DOTALL)
    assert re.findall(r"'(\w+)'", listed) == [item.slug for item in BODY_REGIONS]
    shapes = source[source.index("export const regionShapes") :]
    front, back = shapes[: shapes.index("\n  back: [")], shapes[shapes.index("\n  back: [") :]
    for view, text in ((MuscleView.FRONT, front), (MuscleView.BACK, back)):
        drawn = re.findall(r"region: '(\w+)'", text)
        assert len(drawn) == len(set(drawn))
        assert set(drawn) == {item.slug for item in BODY_REGIONS if view in item.views}


@pytest.mark.parametrize(
    "changes",
    [
        {"moderate_from": D(0)},
        {"moderate_from": D(21)},
        {"moderate_from": D("9.995")},
        {"high_above": D("20.001")},
        {"regions": (BODY_REGIONS[0], BODY_REGIONS[0])},
        {
            "regions": (
                BODY_REGIONS[0],
                BodyRegion(slug="again", muscles=("pectorals",), views=(MuscleView.FRONT,)),
            )
        },
    ],
)
def test_invalid_map_configurations_are_refused(changes: dict) -> None:
    with pytest.raises(ValueError):
        MuscleMapConfig(**changes)


@pytest.mark.parametrize("muscles", [(*VOCABULARY, "serratus"), VOCABULARY[1:]])
def test_a_vocabulary_that_differs_from_the_mapping_is_an_error(muscles: tuple[str, ...]) -> None:
    with pytest.raises(ValueError, match="differ"):
        build_muscle_map([], ASSIGNMENTS, muscles=muscles, as_of=THURSDAY)


# Value per set


def test_the_obliques_are_a_region_beside_the_abdominals() -> None:
    result = mapped([lift("knee_raise"), lift("knee_raise")])
    abdominals, obliques = region(result, "abdominals"), region(result, "obliques")
    assert (abdominals.weighted_sets, obliques.weighted_sets) == (2, 1)
    assert (abdominals.level, obliques.level) == (VolumeLevel.LOW, VolumeLevel.LOW)


def test_a_set_adds_the_largest_weight_of_its_muscles_in_the_region() -> None:
    result = mapped([lift("press")])
    shoulders = region(result, "shoulders")
    # Anterior 1.0 and lateral 0.5 in one set give 1.0, not 1.5.
    assert (shoulders.sets, shoulders.weighted_sets) == (1, D(1))
    assert {
        muscle: totals.weighted_sets for muscle, totals in shoulders.muscles if totals.sessions
    } == {"anterior_deltoids": D(1), "lateral_deltoids": D("0.5")}
    assert region(result, "triceps").weighted_sets == D("0.5")


def test_two_secondary_muscles_of_one_region_give_one_half() -> None:
    shoulders = region(mapped([lift("face_pull")]), "shoulders")
    assert (shoulders.sets, shoulders.weighted_sets) == (1, D("0.5"))


def test_exercise_contributions_add_up_and_are_ordered() -> None:
    sets = [
        lift("face_pull"),
        lift("face_pull"),
        lift("press"),
        lift("press"),
        lift("press", workout="w2"),
    ]
    shoulders = region(mapped(sets), "shoulders")
    assert [(item.exercise_id, item.sets, item.weighted_sets) for item in shoulders.exercises] == [
        ("press", 3, D(3)),
        ("face_pull", 2, D(1)),
    ]
    assert sum(item.weighted_sets for item in shoulders.exercises) == shoulders.weighted_sets
    assert (shoulders.sets, shoulders.sessions) == (5, 2)


def test_a_region_with_one_muscle_equals_its_weekly_weighted_sets() -> None:
    sets = [
        *(lift("row") for _ in range(4)),
        lift("bench", status=SetStatus.FAILED, reps=3),
        lift("bench", set_type=SetType.WARM_UP),
        lift("press", on=date(2026, 12, 7), workout="w0"),
    ]
    result = mapped(sets, kind=MapPeriod.CURRENT_WEEK)
    volume = weekly_muscle_volume(sets, ASSIGNMENTS, muscles=VOCABULARY, as_of=THURSDAY, weeks=1)
    weekly = {row.muscle: row.total for row in volume.muscles}
    for item in result.regions:
        for muscle, totals in item.muscles:
            assert totals == weekly[muscle]
        if len(item.region.muscles) == 1:
            assert item.weighted_sets == weekly[item.region.muscles[0]].weighted_sets
    assert region(result, "lats").weighted_sets == region(result, "upper_back").weighted_sets == 4


# Levels


@pytest.mark.parametrize(
    ("value", "level"),
    [
        ("0", VolumeLevel.NONE),
        # Shown as 0, so none, although a set was counted.
        ("0.004", VolumeLevel.NONE),
        ("0.005", VolumeLevel.LOW),
        ("0.5", VolumeLevel.LOW),
        ("9.5", VolumeLevel.LOW),
        ("9.99", VolumeLevel.LOW),
        ("9.994", VolumeLevel.LOW),
        # Shown as 10.
        ("9.995", VolumeLevel.MODERATE),
        ("10", VolumeLevel.MODERATE),
        ("20", VolumeLevel.MODERATE),
        ("20.004", VolumeLevel.MODERATE),
        ("20.005", VolumeLevel.HIGH),
        ("20.01", VolumeLevel.HIGH),
        ("20.5", VolumeLevel.HIGH),
    ],
)
def test_levels_at_the_default_thresholds(value: str, level: VolumeLevel) -> None:
    assert volume_level(D(value), DEFAULT_MUSCLE_MAP_CONFIG) == level


def test_the_level_follows_the_value_as_shown() -> None:
    # In 28 days, 39 sets at 1.0 and 3 at 0.33: 39.99 / 4 = 9.9975 per week, shown as 10.
    assignments = ASSIGNMENTS | {"fly": (MuscleShare("pectorals", SECONDARY, D("0.33")),)}
    sets = [
        lift("bench", on=THURSDAY - timedelta(days=index % 28), workout=f"w{index}")
        for index in range(39)
    ] + [lift("fly") for _ in range(3)]
    month = build_muscle_map(
        sets, assignments, muscles=VOCABULARY, as_of=THURSDAY, kind=MapPeriod.LAST_28_DAYS
    )
    chest = region(month, "chest")
    assert (chest.weighted_sets, chest.weighted_sets_per_week) == (D("39.99"), D("9.9975"))
    assert (shown_value(chest.weighted_sets_per_week), chest.level) == (D(10), VolumeLevel.MODERATE)


def test_levels_follow_configured_thresholds() -> None:
    config = MuscleMapConfig(moderate_from=D(2), high_above=D(3))
    levels = [
        region(mapped([lift("bench") for _ in range(sets)], config=config), "chest").level
        for sets in range(5)
    ]
    assert levels == ["none", "low", "moderate", "moderate", "high"]


# Effort


def test_effort_splits_counted_sets_without_changing_the_level() -> None:
    sets = [
        lift("bench", rir="0"),
        lift("bench", rir="4"),
        lift("bench", rir="4.5"),
        lift("bench", rir=None),
        lift("bench", rir=None, status=SetStatus.FAILED, reps=2),
    ]
    chest = region(mapped(sets), "chest")
    assert chest.effort == EffortSplit(within_limit=2, above_limit=1, not_recorded=2)
    easy = region(mapped([lift("bench", rir="9") for _ in range(5)]), "chest")
    assert (easy.weighted_sets, easy.level) == (chest.weighted_sets, chest.level)


# Periods


def test_period_bounds_and_weekly_rates() -> None:
    days = (0, 3, 4, 6, 7, 27, 28)
    sets = [
        lift("bench", on=THURSDAY - timedelta(days=offset), workout=f"w{offset}") for offset in days
    ]
    sets.append(lift("bench", on=THURSDAY + timedelta(days=1), workout="later"))

    week = mapped(sets)
    assert (week.period.start, week.period.end) == (date(2026, 12, 4), THURSDAY)
    assert (region(week, "chest").weighted_sets_per_week, week.complete) == (D(4), True)

    # Monday to Thursday, not extrapolated to seven days.
    current = mapped(sets, kind=MapPeriod.CURRENT_WEEK)
    assert (current.period.start, current.complete) == (date(2026, 12, 7), False)
    assert region(current, "chest").weighted_sets_per_week == D(2)

    month = mapped(sets, kind=MapPeriod.LAST_28_DAYS)
    assert (month.period.start, month.period.days) == (date(2026, 11, 13), 28)
    chest = region(month, "chest")
    assert (chest.weighted_sets, chest.weighted_sets_per_week) == (D(6), D("1.5"))


def test_the_current_week_is_complete_on_sunday_and_one_day_long_on_monday() -> None:
    sunday = mapped([], as_of=date(2026, 12, 13), kind=MapPeriod.CURRENT_WEEK)
    assert (sunday.complete, sunday.period.days) == (True, 7)
    monday = mapped([], as_of=date(2026, 12, 7), kind=MapPeriod.CURRENT_WEEK)
    assert (monday.complete, monday.period.days) == (False, 1)


def test_sets_count_as_in_muscle_volume() -> None:
    sets = [
        lift("bench"),
        lift("bench", convention=LoadingConvention.UNKNOWN),
        lift("bench", status=SetStatus.FAILED, reps=3),
        lift("bench", status=SetStatus.FAILED, reps=0),
        lift("bench", set_type=SetType.FAILED_ATTEMPT),
        lift("bench", set_type=SetType.WARM_UP),
        lift("bench", status=SetStatus.PLANNED),
        lift("plank"),
    ]
    result = mapped(sets)
    assert region(result, "chest").sets == 3
    assert (result.unassigned_sets, result.unassigned_exercises) == (1, ("plank",))
    assert dict(result.excluded) == {
        Exclusion.WARM_UP: 1,
        Exclusion.FAILED_ATTEMPT: 2,
        Exclusion.NOT_COMPLETED: 1,
    }


# API


def exercise_named(client: TestClient, name: str) -> dict:
    response = client.get(f"{API}/exercises", params={"q": name})
    [exercise] = [item for item in response.json() if item["canonical_name"] == name]
    return exercise


def save(client: TestClient, exercise: dict, rirs: list[float | None], day: str) -> None:
    sets = [
        {
            "set_type": "working",
            "status": "completed",
            "weight_kg": 40,
            "repetitions": 8,
            "rir": rir,
        }
        for rir in rirs
    ]
    entry = {
        "exercise_id": exercise["id"],
        "loading_convention": "total",
        "execution": "bilateral",
        "sets": sets,
    }
    workout = {
        "title": "Synthetic map session",
        "performed_on": day,
        "status": "completed",
        "exercises": [entry],
    }
    response = client.post(f"{API}/workouts", json=workout)
    assert response.status_code == 201, response.text


def read_map(client: TestClient, **params: str) -> dict:
    response = client.get(f"{API}/analytics/muscle-map", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def test_muscle_map_through_the_api(client: TestClient, run_seed: Callable[[], int]) -> None:
    run_seed()
    press = exercise_named(client, "Barbell Overhead Press")
    save(client, press, [1, 4, 4.5, None], "2026-12-08")
    save(client, press, [2, 2], "2026-11-20")

    data = read_map(client, as_of="2026-12-10")
    assert data["period"] == {
        "kind": "7",
        "start": "2026-12-04",
        "end": "2026-12-10",
        "days": 7,
        "complete": True,
    }
    assert data["model"]["version"] == "ast-training-v2"
    assert data["map_rules"] == {
        "version": "ast-muscle-map-v2",
        "moderate_from": 10.0,
        "high_above": 20.0,
        "effort_rir_limit": 4.0,
    }
    regions = {item["region"]: item for item in data["regions"]}
    assert list(regions) == [item.slug for item in BODY_REGIONS]
    shoulders = regions["shoulders"]
    # Two deltoid heads are assigned, but each of the 4 sets counts once.
    assert len([item for item in shoulders["muscles"] if item["sessions"]]) >= 2
    assert (shoulders["sets"], shoulders["weighted_sets"], shoulders["level"]) == (4, 4.0, "low")
    assert shoulders["views"] == ["front", "back"]
    assert shoulders["effort"] == {"within_limit": 2, "above_limit": 1, "not_recorded": 1}
    assert shoulders["exercises"] == [
        {
            "exercise_id": press["id"],
            "exercise_name": "Barbell Overhead Press",
            "sets": 4,
            "weighted_sets": 4.0,
        }
    ]
    assert (regions["calves"]["level"], regions["calves"]["exercises"]) == ("none", [])

    month = read_map(client, as_of="2026-12-10", period="28")
    [shoulders] = [item for item in month["regions"] if item["region"] == "shoulders"]
    assert (shoulders["weighted_sets"], shoulders["weighted_sets_per_week"]) == (6.0, 1.5)
    current = read_map(client, as_of="2026-12-10", period="week")
    assert (current["period"]["start"], current["period"]["complete"]) == ("2026-12-07", False)

    response = client.put(f"{API}/exercises/{press['id']}/muscles", json={"muscles": []})
    assert response.status_code == 200, response.text
    data = read_map(client, as_of="2026-12-10")
    assert data["unassigned"] == {
        "sets": 4,
        "exercises": [{"exercise_id": press["id"], "exercise_name": "Barbell Overhead Press"}],
    }

    params = {"period": "14"}
    assert client.get(f"{API}/analytics/muscle-map", params=params).status_code == 422


def test_thresholds_come_from_the_settings(
    settings: Settings,
    client: TestClient,
    client_factory: Callable[[Settings], TestClient],
    run_seed: Callable[[], int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run_seed()
    save(client, exercise_named(client, "Barbell Bench Press"), [2, 2, 2, 2], "2026-12-08")
    monkeypatch.setenv("AST_MUSCLE_MAP_MODERATE_FROM", "2.5")
    monkeypatch.setenv("AST_MUSCLE_MAP_HIGH_ABOVE", "3.5")
    changed = client_factory(Settings(database_url=settings.database_url))
    data = read_map(changed, as_of="2026-12-10")
    assert (data["map_rules"]["moderate_from"], data["map_rules"]["high_above"]) == (2.5, 3.5)
    levels = {item["region"]: item["level"] for item in data["regions"]}
    # Chest 4 sets at weight 1.0, triceps 4 at 0.5.
    assert (levels["chest"], levels["triceps"]) == ("high", "low")

    monkeypatch.setenv("AST_MUSCLE_MAP_HIGH_ABOVE", "2")
    with pytest.raises(ValidationError, match="AST_MUSCLE_MAP_HIGH_ABOVE"):
        Settings(database_url=settings.database_url)
    # Values are compared as shown, to 0.01, so a limit has at most two decimal places.
    monkeypatch.setenv("AST_MUSCLE_MAP_HIGH_ABOVE", "20.005")
    with pytest.raises(ValidationError, match="decimal places"):
        Settings(database_url=settings.database_url)
