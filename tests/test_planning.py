"""The next workout rules (ast-plan-v1): limits, determinism, stability, untrained regions."""

import ast
import importlib.util
import itertools
import json
import random
import sys
from collections import Counter
from collections.abc import Iterable
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path
from types import ModuleType

import pytest
from ast_app.analytics import ComparisonKey, SetObservation, next_session
from ast_app.analytics.progression import Action, ExerciseProfile
from ast_app.analytics.volume import MuscleShare
from ast_app.config import ROOT_DIR
from ast_app.domain import (
    DEFAULT_MUSCLE_WEIGHTS,
    EquipmentType,
    Execution,
    LoadingConvention,
    Mechanics,
    MuscleRole,
    SetStatus,
    SetType,
)
from ast_app.planning import (
    DEFAULT_PLAN_CONFIG,
    Blocked,
    Candidate,
    CatalogExercise,
    Change,
    Gym,
    ItemOutcome,
    Place,
    PlanConfig,
    PlannedExercise,
    Problem,
    Regeneration,
    RegionMap,
    Source,
    WorkoutProposal,
    WorkoutSize,
    build_proposal,
    compare_proposals,
    needs_own_load,
    prepare,
    proposal_basis,
    propose_workout,
    regeneration_reasons,
    resolve_places,
    select,
    selection_problem,
    starter_id,
    swap_exercise,
    typical_size,
    workout_outcome,
)
from ast_app.planning.regions import counted_sets

DAY = date(2026, 6, 1)
CONFIG = DEFAULT_PLAN_CONFIG
# For tests of other rules on a history that repeats the same workout every time.
NO_VARIETY = replace(CONFIG, variety_max=3)
PLANNING = ROOT_DIR / "backend" / "ast_app" / "planning"


@pytest.fixture(scope="module")
def tools() -> ModuleType:
    """The replay script, for its independent checker and the exact optimum."""
    spec = importlib.util.spec_from_file_location(
        "planning_replay", ROOT_DIR / "research" / "planning_replay.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["planning_replay"] = module
    spec.loader.exec_module(module)
    return module


def starter_catalog() -> tuple[CatalogExercise, ...]:
    records = json.loads((ROOT_DIR / "data/exercises/starter.json").read_text(encoding="utf-8"))
    return tuple(
        CatalogExercise(
            exercise_id=starter_id(item["slug"]),
            movement_pattern=item["movement_pattern"],
            equipment_type=EquipmentType(item["equipment_type"]),
            mechanics=Mechanics(item["mechanics"]),
            execution=Execution(item["execution"]),
            loading_convention=LoadingConvention(item["loading_convention"]),
            muscles=tuple(
                MuscleShare(muscle, role, D(str(DEFAULT_MUSCLE_WEIGHTS[role])))
                for role, names in (
                    (MuscleRole.PRIMARY, item["primary_muscles"]),
                    (MuscleRole.SECONDARY, item["secondary_muscles"]),
                )
                for muscle in names
            ),
        )
        for item in records
    )


CATALOG = starter_catalog()
BY_ID = {item.exercise_id: item for item in CATALOG}
SLUGS = {
    starter_id(item["slug"]): item["slug"]
    for item in json.loads((ROOT_DIR / "data/exercises/starter.json").read_text(encoding="utf-8"))
}


def workout(
    day: date,
    entries: dict[str, tuple[str | None, list[int]]],
    *,
    discomfort: dict[str, int] | None = None,
    equipment: dict[str, str] | None = None,
    set_type: SetType = SetType.WORKING,
    label: str = "",
) -> list[SetObservation]:
    """One workout: slug → (load, repetitions per set)."""
    found = []
    for position, (slug, (load, reps)) in enumerate(entries.items()):
        exercise = BY_ID[starter_id(slug)]
        key = ComparisonKey(
            exercise_id=exercise.exercise_id,
            equipment_id=(equipment or {}).get(slug),
            loading_convention=exercise.loading_convention,
            execution=exercise.execution,
        )
        for index, count in enumerate(reps):
            found.append(
                SetObservation(
                    key=key,
                    workout_id=f"w-{day.isoformat()}{label}",
                    set_id=f"{day.isoformat()}{label}-{position}-{index}",
                    performed_on=day,
                    set_type=set_type,
                    status=SetStatus.COMPLETED,
                    weight_kg=D(load) if load is not None else None,
                    repetitions=count,
                    rir=None,
                    order=(position, index),
                    discomfort=(discomfort or {}).get(slug),
                )
            )
    return found


UPPER = {
    "barbell-bench-press": ("80", [6, 6, 6]),
    "seated-cable-row": ("50", [10, 10, 10]),
    "barbell-overhead-press": ("40", [8, 8, 8]),
    "dumbbell-biceps-curl": ("12", [10, 10, 10]),
    "cable-triceps-pushdown": ("25", [10, 10, 10]),
}


def upper_history(weeks: int = 6, end: date = DAY - timedelta(days=3)) -> list[SetObservation]:
    """The same upper-body workout every third day. No leg work at all."""
    return [
        item
        for number in range(weeks * 7 // 3)
        for item in workout(end - timedelta(days=3 * number), UPPER)
    ]


def slugs(proposal: WorkoutProposal) -> list[str]:
    return [SLUGS[item] for item in proposal.exercise_ids]


def item_of(proposal: WorkoutProposal, slug: str):
    return next(item for item in proposal.items if item.exercise_id == starter_id(slug))


# Size and regions.


def test_the_size_is_the_median_of_the_last_workouts() -> None:
    entries = list(UPPER.items())
    history = []
    for number, count in enumerate((5, 1, 3, 4, 4, 5, 5, 4, 3)):
        day = DAY - timedelta(days=2 * (9 - number))
        history += workout(day, dict(entries[:count]))
    size = typical_size(counted_sets(history, DAY), CONFIG)
    # The oldest of the nine is outside the last eight: 1, 3, 4, 4, 5, 5, 4, 3 → 4.
    assert (size.exercises, size.sets, size.workouts) == (4, 3, 8)
    assert (size.median_gap_days, size.sessions_per_week) == (2, 3.5)


def test_a_half_median_rounds_up_and_warm_ups_do_not_count() -> None:
    history = []
    for number, count in enumerate((4, 5, 4, 5)):
        day = DAY - timedelta(days=3 * (4 - number))
        history += workout(day, dict(list(UPPER.items())[:count]))
        history += workout(
            day, {"leg-press": ("60", [10])}, set_type=SetType.WARM_UP, label="-warm"
        )
    assert typical_size(counted_sets(history, DAY), CONFIG).exercises == 5


def test_the_frequency_counts_rest_days_and_caps_breaks() -> None:
    def frequency(gaps: tuple[int, ...]) -> float:
        day, history = DAY, workout(DAY, UPPER)
        for gap in gaps:
            day -= timedelta(days=gap)
            history += workout(day, UPPER)
        return typical_size(counted_sets(history, DAY), CONFIG).sessions_per_week

    # Two days on, two days off is 3.5 a week, not the 7 of the median gap.
    assert frequency((1, 3, 1, 3, 1, 3, 1)) == pytest.approx(49 / 13)
    # A break of 40 days counts as 7.
    assert frequency((2, 2, 40, 2)) == pytest.approx(28 / 13)


def test_a_short_history_uses_the_default_size() -> None:
    size = typical_size(counted_sets(workout(DAY - timedelta(days=2), UPPER), DAY), CONFIG)
    assert (size.exercises, size.sets, size.workouts) == (5, 3, 0)


def test_very_many_usual_sets_still_give_a_whole_workout() -> None:
    history = []
    for number in range(6):
        entries = {slug: (load, [8] * 10) for slug, (load, _) in FULL_A.items()}
        history += workout(DAY - timedelta(days=3 + 3 * number), entries)
    proposal = propose_workout(history, CATALOG, as_of=DAY, config=NO_VARIETY)
    # The limit per region is 8 sets, so 10 sets would leave no exercise at all.
    assert (proposal.size.sets, proposal.size.exercises) == (8, 4)
    assert {"legs_glutes", "chest", "back"} <= set(places(proposal))


def test_weekly_targets_share_the_usual_sets_by_weight() -> None:
    proposal = propose_workout(upper_history(), CATALOG, as_of=DAY)
    targets = {slug: state.weekly_target for slug, state in proposal.states.items()}
    assert sum(targets.values()) == pytest.approx(proposal.size.weekly_sets * 2)
    assert targets["forearms"] == pytest.approx(targets["chest"] / 4)


def test_hip_flexors_give_no_credit_to_the_quadriceps() -> None:
    regions = RegionMap(CONFIG)
    raise_ = BY_ID[starter_id("hanging-knee-raise")]
    assert dict(regions.credits(raise_.muscles)) == {"abdominals": 1.0, "forearms": 0.5}
    assert regions.primary(raise_.muscles) == ("abdominals",)


def test_a_region_gets_the_largest_weight_of_its_muscles_not_their_sum() -> None:
    arnold = BY_ID[starter_id("dumbbell-arnold-press")]
    assert dict(RegionMap(CONFIG).credits(arnold.muscles)) == {"shoulders": 1.0, "triceps": 0.5}


def test_the_value_of_a_set_falls_with_each_set_and_stays_positive() -> None:
    state = propose_workout(upper_history(), CATALOG, as_of=DAY).states["chest"]
    steps = [state.value(count + 1) - state.value(count) for count in range(30)]
    assert all(value > 0 for value in steps)
    assert steps == sorted(steps, reverse=True)
    assert state.value(0.001) / 0.001 == pytest.approx(state.need, rel=1e-2)


# Untrained regions (decision 11).


@pytest.mark.parametrize(("days", "starts"), [(28, False), (29, True)])
def test_a_region_starts_again_after_more_than_28_days(days: int, starts: bool) -> None:
    history = upper_history()
    for extra in (days, days + 7):
        history += workout(
            DAY - timedelta(days=extra), {"leg-press": ("100", [10, 10, 10])}, label="-legs"
        )
    item = item_of(propose_workout(history, CATALOG, as_of=DAY), "leg-press").candidate
    assert bool(item.starts) is starts
    assert (item.sets, item.target_rir) == ((2, 3) if starts else (3, 2))


def test_a_start_without_history_has_no_load() -> None:
    proposal = propose_workout(upper_history(), CATALOG, as_of=DAY)
    legs = [item.candidate for item in proposal.items if item.candidate.area.slug == "legs_glutes"]
    assert len(legs) == 2
    for item in legs:
        assert (item.sets, item.target_rir, item.load_kg) == (2, 3, None)
        assert needs_own_load(item) and item.exercise.mechanics == Mechanics.COMPOUND


def test_a_start_with_history_never_gets_more_load_than_last_time() -> None:
    # Every three weeks, so V0.3 sees no break at 36 days and would add load after the top.
    history = upper_history()
    for number in range(4):
        history += workout(
            DAY - timedelta(days=36 + 21 * number),
            {"leg-press": ("100", [10, 10, 10])},
            label="-legs",
        )
    item = item_of(propose_workout(history, CATALOG, as_of=DAY), "leg-press").candidate
    assert item.recommendation is not None and item.recommendation.target is not None
    assert item.starts == ("quadriceps", "glutes")
    assert item.load_kg is not None and item.load_kg <= 100
    assert (item.sets, item.target_rir) == (2, 3)


def test_compound_exercises_start_a_region_before_isolation() -> None:
    # Isolation leg exercises are in the history but old; the compound ones are only basic.
    history = upper_history()
    for number in range(3):
        history += workout(
            DAY - timedelta(days=40 + 3 * number),
            {"leg-extension": ("50", [10] * 3), "seated-leg-curl": ("40", [10] * 3)},
            label="-legs",
        )
    proposal = propose_workout(history, CATALOG, as_of=DAY)
    legs = [item.candidate for item in proposal.items if item.candidate.starts]
    assert legs and all(item.exercise.mechanics == Mechanics.COMPOUND for item in legs)


def test_a_calf_raise_has_no_penalty_because_no_compound_trains_the_calves() -> None:
    history = upper_history()
    legs = {"barbell-back-squat": ("100", [5] * 3), "barbell-romanian-deadlift": ("80", [8] * 3)}
    for number in range(12):
        history += workout(DAY - timedelta(days=3 + 3 * number), legs, label="-legs")
    history += workout(
        DAY - timedelta(days=40), {"machine-standing-calf-raise": ("50", [12] * 3)}, label="-calf"
    )
    proposal = propose_workout(history, CATALOG, as_of=DAY)
    item = item_of(proposal, "machine-standing-calf-raise").candidate
    assert item.starts == ("calves",) and item.sets == 2


# Limits.


def test_at_most_two_exercises_for_legs_and_glutes_and_the_limit_is_configurable() -> None:
    history = upper_history()
    size = WorkoutSize(exercises=6, sets=3, sessions_per_week=2.5)
    proposal = propose_workout(history, CATALOG, as_of=DAY, size=size)
    assert sum(i.candidate.area.slug == "legs_glutes" for i in proposal.items) == 2
    one = replace(
        CONFIG,
        areas=tuple(
            replace(area, max_exercises=1) if area.slug == "legs_glutes" else area
            for area in CONFIG.areas
        ),
    )
    proposal = propose_workout(history, CATALOG, as_of=DAY, size=size, config=one)
    assert sum(i.candidate.area.slug == "legs_glutes" for i in proposal.items) == 1


def test_the_rest_is_spread_over_the_upper_body() -> None:
    proposal = propose_workout(upper_history(), CATALOG, as_of=DAY)
    upper = [i.candidate.area.slug for i in proposal.items if not i.candidate.starts]
    assert len(proposal.items) == 5
    assert len(set(upper)) == len(upper)


def test_an_impossible_size_gives_a_shorter_proposal_and_says_so() -> None:
    size = WorkoutSize(exercises=12, sets=3, sessions_per_week=2.5)
    proposal = propose_workout(upper_history(), CATALOG, as_of=DAY, size=size)
    # Two for legs and glutes and one in each of the six other areas.
    assert len(proposal.items) == 8
    note = next(item for item in proposal.notes if item.code == "fewer_exercises")
    assert note.values == {"exercises": 8, "wanted": 12}


def test_a_region_trained_directly_yesterday_rests() -> None:
    history = upper_history(end=DAY - timedelta(days=4))
    history += workout(DAY - timedelta(days=1), {"barbell-bench-press": ("80", [6, 6, 6])})
    inputs = prepare(history, CATALOG, as_of=DAY)
    blocked = {
        SLUGS[item.exercise_id]
        for item in inputs.candidates
        if item.blocked == Blocked.TRAINED_RECENTLY
    }
    assert {"barbell-bench-press", "push-up", "machine-chest-fly"} <= blocked
    # The triceps were only a secondary muscle.
    assert "cable-triceps-pushdown" not in blocked
    proposal = build_proposal(inputs)
    assert all(item.candidate.main_region != "chest" for item in proposal.items)


@pytest.mark.parametrize(("days", "held"), [(14, True), (15, False)])
def test_discomfort_holds_an_exercise_for_14_days(days: int, held: bool) -> None:
    history = [
        item
        for item in upper_history()
        if item.key.exercise_id != starter_id("barbell-bench-press")
    ]
    for back, level in ((days + 7, None), (days, 2)):
        history += workout(
            DAY - timedelta(days=back),
            {"barbell-bench-press": ("80", [6, 6, 6])},
            discomfort={"barbell-bench-press": level} if level else None,
            label="-bench",
        )
    inputs = prepare(history, CATALOG, as_of=DAY)
    bench = next(i for i in inputs.candidates if i.exercise_id == starter_id("barbell-bench-press"))
    assert (bench.blocked == Blocked.DISCOMFORT) is held
    assert bench.recommendation is not None
    assert bench.recommendation.action == Action.HOLD_DISCOMFORT


# The skeleton (DECISIONS 069).

# Two alternating full-body workouts, so no exercise is in two workouts in a row.
FULL_A = {
    "leg-press": ("100", [10] * 3),
    "barbell-bench-press": ("80", [6] * 3),
    "seated-cable-row": ("50", [10] * 3),
    "dumbbell-biceps-curl": ("12", [10] * 3),
}
FULL_B = {
    "barbell-romanian-deadlift": ("80", [10] * 3),
    "incline-dumbbell-press": ("26", [10] * 3),
    "lat-pulldown": ("60", [10] * 3),
    "cable-triceps-pushdown": ("25", [10] * 3),
}


def full_history(workouts: int = 12, end: date = DAY - timedelta(days=3)) -> list[SetObservation]:
    """Alternating workouts every third day; the last one is FULL_A."""
    return [
        item
        for number in range(workouts)
        for item in workout(end - timedelta(days=3 * number), (FULL_A, FULL_B)[number % 2])
    ]


def places(proposal: WorkoutProposal) -> Counter[str]:
    return Counter(item.place for item in proposal.items)


@pytest.mark.parametrize("exercises", range(1, 8))
def test_the_skeleton_fills_its_places_from_the_front(exercises: int) -> None:
    size = WorkoutSize(exercises=exercises, sets=3, sessions_per_week=2.5)
    proposal = propose_workout(full_history(), CATALOG, as_of=DAY, size=size)
    order = ["legs_glutes", "chest", "back", "arms_shoulders", "free", "arms_shoulders", "free"]
    assert places(proposal) == Counter(order[:exercises])
    direct = [i.candidate.main_region for i in proposal.items if i.place == "arms_shoulders"]
    assert len(set(direct)) == len(direct) and set(direct) <= {"biceps", "triceps", "shoulders"}


def test_arms_and_shoulders_take_turns_by_the_last_direct_work() -> None:
    size = WorkoutSize(exercises=5, sets=3, sessions_per_week=2.5)
    history = full_history()
    # Biceps 3 days ago, triceps 6 days ago, shoulders never as the main region.
    turns = []
    day = DAY
    for number in range(6):
        proposal = propose_workout(history, CATALOG, as_of=day, size=size)
        item = next(i for i in proposal.items if i.place == "arms_shoulders")
        turns.append(item.candidate.main_region)
        assert item.reasons[0].code == "direct_rotation"
        assert item.reasons[0].values["region"] == turns[-1]
        entries = {SLUGS[item.exercise_id]: ("20", [10] * 3)}
        history += workout(day, entries, label=f"-{number}")
        day += timedelta(days=3)
    assert turns == ["shoulders", "triceps", "biceps"] * 2


def test_a_press_that_also_trains_the_triceps_is_a_turn_of_the_shoulders_only() -> None:
    history = full_history() + workout(
        DAY - timedelta(days=2), {"barbell-overhead-press": ("40", [8] * 3)}, label="-ohp"
    )
    states = propose_workout(history, CATALOG, as_of=DAY).states
    assert states["triceps"].last_direct == DAY - timedelta(days=2)
    assert states["triceps"].last_main == DAY - timedelta(days=6)


def test_a_place_without_a_painless_exercise_is_free_and_says_why() -> None:
    history = [
        item
        for item in full_history()
        if item.key.exercise_id != starter_id("incline-dumbbell-press")
    ]
    history = [
        replace(item, discomfort=3)
        if item.key.exercise_id == starter_id("barbell-bench-press")
        else item
        for item in history
    ]
    size = WorkoutSize(exercises=5, sets=3, sessions_per_week=2.5)
    proposal = propose_workout(history, CATALOG, as_of=DAY, size=size)
    assert places(proposal) == Counter(
        {"legs_glutes": 1, "back": 1, "arms_shoulders": 1, "free": 2}
    )
    note = next(item for item in proposal.notes if item.code == "place_unfilled")
    assert note.values == {"place": "chest", "why": "discomfort"}


def test_a_place_without_equipment_at_the_gym_is_free_and_says_why() -> None:
    gym = Gym(gym_id="gym", equipment_types=frozenset({EquipmentType.KETTLEBELL}))
    size = WorkoutSize(exercises=4, sets=3, sessions_per_week=2.5)
    proposal = propose_workout(full_history(), CATALOG, as_of=DAY, gym=gym, size=size)
    assert slugs(proposal) == ["kettlebell-goblet-squat"]
    empty = [item.values for item in proposal.notes if item.code == "place_unfilled"]
    assert empty == [
        {"place": place, "why": "not_available"} for place in ("chest", "back", "arms_shoulders")
    ]


def test_a_passed_over_turn_is_noted_next_to_an_unrelated_empty_place() -> None:
    # The shoulders were never trained directly, so it is their turn, but every exercise for them
    # is gone from the catalog. The chest hurts.
    history = [
        replace(item, discomfort=3)
        if item.key.exercise_id
        in {starter_id("barbell-bench-press"), starter_id("incline-dumbbell-press")}
        else item
        for item in full_history()
    ]
    regions = RegionMap(CONFIG)
    catalog = [item for item in CATALOG if regions.primary(item.muscles)[0] != "shoulders"]
    size = WorkoutSize(exercises=5, sets=3, sessions_per_week=2.5)
    proposal = propose_workout(history, catalog, as_of=DAY, size=size)
    notes = {note.code: note.values for note in proposal.notes}
    assert notes["place_unfilled"] == {"place": "chest", "why": "discomfort"}
    assert notes["rotation_passed"] == {"region": "shoulders", "why": "not_available"}


def test_a_substitute_keeps_its_place_filled() -> None:
    size = WorkoutSize(exercises=6, sets=3, sessions_per_week=2.5)
    proposal = propose_workout(full_history(), CATALOG, as_of=DAY, size=size)
    regions = {place.slug: place.regions for place in CONFIG.skeleton}
    for item in proposal.items:
        if item.place in {"chest", "back"}:
            assert item.substitutes
            assert all(s.candidate.trains(regions[item.place]) for s in item.substitutes)


# Variety (DECISIONS 069).


def twice(entries: dict[str, tuple[str | None, list[int]]]) -> list[SetObservation]:
    """An older full history, then the same exercises in each of the last two workouts."""
    return [
        *full_history(end=DAY - timedelta(days=12)),
        *workout(DAY - timedelta(days=6), entries),
        *workout(DAY - timedelta(days=3), entries),
    ]


def test_an_exercise_of_the_last_two_workouts_rests_for_one_of_the_history() -> None:
    history = twice({"barbell-bench-press": ("80", [6] * 3)})
    inputs = prepare(history, CATALOG, as_of=DAY)
    found = {SLUGS[item.exercise_id]: item for item in inputs.candidates}
    assert found["barbell-bench-press"].blocked == Blocked.REPEATED
    # The history has another chest exercise, so no new one is brought in.
    assert not found["push-up"].eligible and not found["machine-chest-fly"].eligible
    proposal = build_proposal(inputs)
    assert "incline-dumbbell-press" in slugs(proposal)
    offered = {s.candidate.exercise_id for item in proposal.items for s in item.substitutes}
    assert starter_id("barbell-bench-press") not in offered
    assert {"left_out_repeated"} <= {note.code for note in proposal.notes}


def test_once_in_the_last_two_workouts_is_no_reason_to_rest() -> None:
    history = full_history()
    assert not any(
        item.blocked == Blocked.REPEATED for item in prepare(history, CATALOG, as_of=DAY).candidates
    )


def test_without_an_own_alternative_basic_exercises_and_then_the_catalog_open() -> None:
    def candidates(
        slug: str, load: str | None, config: PlanConfig = CONFIG
    ) -> dict[str, Candidate]:
        history = twice({slug: (load, [12] * 3)})
        return {
            SLUGS[item.exercise_id]: item
            for item in prepare(history, CATALOG, as_of=DAY, config=config).candidates
        }

    raises = candidates("captains-chair-leg-raise", None)
    assert raises["captains-chair-leg-raise"].blocked == Blocked.REPEATED
    assert raises["hanging-knee-raise"].eligible
    other = starter_id("dumbbell-standing-calf-raise")
    without = tuple(item for item in CONFIG.basic_exercises if item != other)
    for config, source in (
        (CONFIG, Source.BASIC),
        (replace(CONFIG, basic_exercises=without), Source.OUTSIDE),
    ):
        calves = candidates("machine-standing-calf-raise", "50", config)
        assert calves["machine-standing-calf-raise"].blocked == Blocked.REPEATED
        assert calves["dumbbell-standing-calf-raise"].source == source
        assert calves["dumbbell-standing-calf-raise"].eligible


def test_an_exercise_without_an_alternative_does_not_rest() -> None:
    history = twice({"machine-standing-calf-raise": ("50", [12] * 3)})
    catalog = [
        item for item in CATALOG if item.exercise_id != starter_id("dumbbell-standing-calf-raise")
    ]
    inputs = prepare(history, catalog, as_of=DAY)
    raises = next(
        i for i in inputs.candidates if i.exercise_id == starter_id("machine-standing-calf-raise")
    )
    assert raises.blocked is None and raises.eligible


def test_simulated_workouts_never_repeat_an_exercise_three_times(tools: ModuleType) -> None:
    source = tools.History(tuple(upper_history()), CATALOG)
    workouts, _ = tools.simulate(source, start=DAY, workouts=15)
    assert [text for item in workouts for text in item.broken] == []
    done = [set(item.proposal.exercise_ids) for item in workouts]
    for first, second, third in zip(done, done[1:], done[2:], strict=False):
        assert not first & second & third
    # Each of the three takes its turn, so all are trained directly.
    direct = Counter(
        item.candidate.main_region
        for entry in workouts
        for item in entry.proposal.items
        if item.place == "arms_shoulders"
    )
    assert direct == {"biceps": 5, "triceps": 5, "shoulders": 5}


# Candidates and targets.


def test_a_new_basic_exercise_does_not_replace_a_compound_of_the_history() -> None:
    inputs = prepare(upper_history(), CATALOG, as_of=DAY, config=NO_VARIETY)
    found = {SLUGS[item.exercise_id]: item for item in inputs.candidates}
    assert found["barbell-bench-press"].eligible
    assert found["push-up"].source == Source.BASIC and not found["push-up"].eligible
    # The history has no leg exercise, so the basic ones fill in.
    assert found["barbell-back-squat"].eligible
    # A machine without history is neither: it can only substitute.
    assert found["leg-press"].source == Source.OUTSIDE and not found["leg-press"].eligible


def test_without_any_history_only_basic_exercises_are_proposed() -> None:
    proposal = propose_workout([], CATALOG, as_of=DAY)
    assert len(proposal.items) == 5
    assert all(item.candidate.source == Source.BASIC for item in proposal.items)
    assert all(item.candidate.load_kg is None for item in proposal.items)
    assert "default_size" in {note.code for note in proposal.notes}


def test_the_target_is_the_v03_target_of_the_group() -> None:
    history = upper_history()
    proposal = propose_workout(history, CATALOG, as_of=DAY, config=NO_VARIETY)
    targets = {
        item.key: item.target
        for item in next_session(
            history,
            as_of=DAY,
            exercises={
                item.exercise_id: ExerciseProfile(
                    equipment_type=item.equipment_type, mechanics=item.mechanics
                )
                for item in CATALOG
            },
            devices={},
            user_ranges={},
            previous_ranges={},
        )
    }
    checked = 0
    for item in proposal.items:
        target = targets.get(item.candidate.key)
        if target is not None:
            checked += 1
            assert item.candidate.load_kg == target.load_kg
            assert item.candidate.target_reps == target.target_reps
            assert item.candidate.target_rir == target.target_rir
    assert checked >= 2


def test_a_lower_number_of_sets_from_v03_is_kept() -> None:
    history = [
        item for item in upper_history() if item.key.exercise_id != starter_id("seated-cable-row")
    ]
    # Two sessions in a row below the range at the same load, the last with two sets.
    for days, reps in ((9, [10, 10, 10]), (6, [6, 6, 6]), (3, [5, 5])):
        history += workout(
            DAY - timedelta(days=days), {"seated-cable-row": ("50", reps)}, label="-row"
        )
    inputs = prepare(history, CATALOG, as_of=DAY)
    row = next(i for i in inputs.candidates if i.exercise_id == starter_id("seated-cable-row"))
    assert row.recommendation is not None
    assert row.recommendation.action == Action.DECREASE_LOAD
    assert row.sets == 2


def test_a_gym_limits_the_candidates_to_what_is_there() -> None:
    history = upper_history()
    history += workout(
        DAY - timedelta(days=10),
        {"leg-press": ("100", [10] * 3)},
        equipment={"leg-press": "press-here"},
        label="-a",
    )
    history += workout(
        DAY - timedelta(days=9),
        {"machine-row": ("70", [10] * 3)},
        equipment={"machine-row": "row-elsewhere"},
        label="-b",
    )
    gym = Gym(
        gym_id="gym",
        equipment_ids=frozenset({"press-here"}),
        equipment_types=frozenset({EquipmentType.DUMBBELL, EquipmentType.BODYWEIGHT}),
    )
    size = WorkoutSize(exercises=5, sets=3, sessions_per_week=2.5)
    proposal = propose_workout(history, CATALOG, as_of=DAY, gym=gym, size=size)
    offered = [i.candidate for i in proposal.items]
    offered += [s.candidate for i in proposal.items for s in i.substitutes if s.candidate.eligible]
    assert starter_id("leg-press") in proposal.exercise_ids
    for candidate in offered:
        assert (
            candidate.key.equipment_id == "press-here"
            or candidate.exercise.equipment_type in gym.equipment_types
        )


FREE_WEIGHTS = frozenset({EquipmentType.BARBELL, EquipmentType.DUMBBELL, EquipmentType.BODYWEIGHT})


def test_a_gym_keeps_the_preference_for_the_history() -> None:
    # The user's decision of 2026-12-24: new exercises stay substitutes at a gym too.
    size = WorkoutSize(exercises=6, sets=3, sessions_per_week=2.5)
    everything = Gym(gym_id="gym", equipment_types=frozenset(EquipmentType))
    anywhere = propose_workout(full_history(), CATALOG, as_of=DAY, size=size)
    there = propose_workout(full_history(), CATALOG, as_of=DAY, size=size, gym=everything)
    assert there.items == anywhere.items
    # The bench press covers the chest, so push-ups and dumbbells are only substitutes.
    gym = Gym(gym_id="gym", equipment_types=FREE_WEIGHTS)
    history = [
        item
        for item in full_history()
        if item.key.exercise_id != starter_id("incline-dumbbell-press")
    ]
    inputs = prepare(history, CATALOG, as_of=DAY, size=size, gym=gym)
    found = {SLUGS[item.exercise_id]: item for item in inputs.candidates}
    assert found["barbell-bench-press"].eligible and not found["push-up"].eligible
    proposal = build_proposal(inputs)
    chest = item_of(proposal, "barbell-bench-press")
    assert {item.candidate.source for item in chest.substitutes} <= {Source.BASIC, Source.OUTSIDE}
    # The leg press is not there, so a basic exercise may stand in for the quadriceps.
    assert found["leg-press"].source == Source.UNAVAILABLE
    assert found["barbell-back-squat"].eligible


def test_only_a_gym_without_own_and_basic_exercises_opens_the_catalog() -> None:
    gym = Gym(gym_id="gym", equipment_types=frozenset({EquipmentType.MACHINE}))
    size = WorkoutSize(exercises=5, sets=3, sessions_per_week=2.5)
    inputs = prepare(full_history(), CATALOG, as_of=DAY, size=size, gym=gym)
    found = {SLUGS[item.exercise_id]: item for item in inputs.candidates}
    # The leg press is the owner's own exercise, so the leg extension waits as a substitute.
    assert found["leg-press"].source == Source.HISTORY
    assert not found["leg-extension"].eligible
    for slug in ("machine-chest-fly", "machine-row", "machine-preacher-curl"):
        assert found[slug].source == Source.OUTSIDE and found[slug].eligible, slug
    proposal = build_proposal(inputs)
    assert Counter(places(proposal)) == Counter(
        ["legs_glutes", "chest", "back", "arms_shoulders", "free"]
    )
    # Without a gym, forearms, traps and adductors have no own or basic exercise; they stay out.
    bands = Gym(gym_id="gym", equipment_types=frozenset({EquipmentType.DUMBBELL}))
    shrug = next(
        item
        for item in prepare(full_history(), CATALOG, as_of=DAY, gym=bands).candidates
        if item.exercise_id == starter_id("dumbbell-shrug")
    )
    assert shrug.source == Source.OUTSIDE and not shrug.eligible


@pytest.mark.parametrize("block", range(4))
def test_no_limit_is_broken_at_a_gym(tools: ModuleType, block: int) -> None:
    """Also: every exercise and substitute is available there."""
    for seed in range(block * 25, (block + 1) * 25):
        history, day = random_history(seed)
        source = random.Random(seed)
        types = source.sample(sorted(EquipmentType), source.randint(1, 5))
        moved = [
            replace(item, key=replace(item.key, equipment_id=source.choice((None, "here", "away"))))
            for item in history
        ]
        gym = Gym(gym_id="gym", equipment_ids=frozenset({"here"}), equipment_types=frozenset(types))
        size = WorkoutSize(exercises=source.randint(1, 8), sets=3, sessions_per_week=2.5)
        proposal = propose_workout(moved, CATALOG, as_of=day, gym=gym, size=size)
        assert tools.violations(proposal, moved, CATALOG, gym=gym) == [], f"seed {seed}"


def test_an_exercise_logged_only_elsewhere_is_not_called_new() -> None:
    history = [
        item
        for number in range(3)
        for item in workout(
            DAY - timedelta(days=3 + 3 * number),
            {"barbell-bench-press": ("80", [6] * 3)},
            equipment={"barbell-bench-press": "bar-elsewhere"},
        )
    ]
    gym = Gym(gym_id="gym", equipment_types=FREE_WEIGHTS)
    size = WorkoutSize(exercises=5, sets=3, sessions_per_week=2.5)
    proposal = propose_workout(history, CATALOG, as_of=DAY, gym=gym, size=size, config=NO_VARIETY)
    bench = item_of(proposal, "barbell-bench-press")
    assert bench.candidate.load_kg is None
    assert "no_history_here" in {reason.code for reason in bench.reasons}
    others = {reason.code for item in proposal.items if item != bench for reason in item.reasons}
    assert "no_history" in others and "no_history_here" not in others


def test_the_most_recent_group_of_an_exercise_is_proposed() -> None:
    history = upper_history(end=DAY - timedelta(days=6))
    for days in (9, 3):
        history += workout(
            DAY - timedelta(days=days),
            {"seated-cable-row": ("30", [10] * 3)},
            equipment={"seated-cable-row": "cable-b"},
            label="-b",
        )
    inputs = prepare(history, CATALOG, as_of=DAY)
    row = next(i for i in inputs.candidates if i.exercise_id == starter_id("seated-cable-row"))
    assert row.key.equipment_id == "cable-b" and row.load_kg is not None and row.load_kg < 40


def test_regular_exercises_win_between_equal_ones() -> None:
    history = upper_history()
    # Same muscles as the bench press, logged once.
    history += workout(
        DAY - timedelta(days=20), {"incline-dumbbell-press": ("24", [10] * 3)}, label="-x"
    )
    found = slugs(propose_workout(history, CATALOG, as_of=DAY, config=NO_VARIETY))
    assert "barbell-bench-press" in found and "incline-dumbbell-press" not in found


def test_a_rejection_fades_and_is_never_a_ban() -> None:
    history = upper_history()
    inputs = prepare(history, CATALOG, as_of=DAY)
    first = build_proposal(inputs)
    legs = next(item.exercise_id for item in first.items if item.candidate.starts)

    def term(rejected: date | None) -> float:
        problem = selection_problem(
            inputs, CONFIG, rejections={legs: rejected} if rejected else None
        )
        index = [item.exercise_id for item in problem.candidates].index(legs)
        return problem.terms[index]

    assert term(DAY) == pytest.approx(term(None) - 0.5)
    assert term(DAY - timedelta(days=14)) == pytest.approx(term(None) - 0.25)
    assert term(DAY - timedelta(days=28)) == term(None)


def test_a_rejected_exercise_without_an_alternative_returns_with_substitutes() -> None:
    # The penalty lowers a value; it opens no exercise outside the history. The dialog says so.
    chest = {starter_id("barbell-bench-press"), starter_id("incline-dumbbell-press")}
    size = WorkoutSize(exercises=5, sets=3, sessions_per_week=2.5)
    for own in (chest, {starter_id("incline-dumbbell-press")}):
        history = [
            item
            for item in full_history()
            if item.key.exercise_id not in chest or item.key.exercise_id in own
        ]
        inputs = prepare(history, CATALOG, as_of=DAY, size=size)
        first = next(item for item in build_proposal(inputs).items if item.place == "chest")
        after = build_proposal(inputs, rejections={first.exercise_id: DAY})
        second = next(item for item in after.items if item.place == "chest")
        assert (second.exercise_id == first.exercise_id) == (len(own) == 1)
        assert second.substitutes


# Substitutes (S3).


def test_every_item_with_a_similar_exercise_has_one_or_two_substitutes() -> None:
    proposal = propose_workout(upper_history(), CATALOG, as_of=DAY)
    for item in proposal.items:
        assert 1 <= len(item.substitutes) <= 2
        for substitute in item.substitutes:
            assert substitute.similarity >= CONFIG.min_similarity
            assert substitute.candidate.exercise_id not in proposal.exercise_ids


def test_a_machine_gets_a_substitute_with_other_equipment() -> None:
    history = upper_history()
    for days in (3, 6):
        history += workout(
            DAY - timedelta(days=days + 30), {"leg-press": ("100", [10] * 3)}, label="-legs"
        )
    size = WorkoutSize(exercises=5, sets=3, sessions_per_week=2.5)
    item = item_of(propose_workout(history, CATALOG, as_of=DAY, size=size), "leg-press")
    assert any(
        found.candidate.exercise.equipment_type != EquipmentType.MACHINE
        for found in item.substitutes
    )


def test_a_substitute_never_takes_the_load_of_the_exercise_it_replaces() -> None:
    proposal = propose_workout(upper_history(), CATALOG, as_of=DAY)
    without_history = [
        found.candidate
        for item in proposal.items
        for found in item.substitutes
        if found.candidate.recommendation is None
    ]
    assert without_history
    assert all(item.load_kg is None and item.target_reps is None for item in without_history)


def test_a_missing_substitute_is_said_not_invented() -> None:
    history = upper_history()
    legs = {"barbell-back-squat": ("100", [5] * 3), "barbell-romanian-deadlift": ("80", [8] * 3)}
    for number in range(12):
        history += workout(DAY - timedelta(days=3 + 3 * number), legs, label="-legs")
    history += workout(
        DAY - timedelta(days=40), {"machine-standing-calf-raise": ("50", [12] * 3)}, label="-calf"
    )
    catalog = [
        item for item in CATALOG if item.exercise_id != starter_id("dumbbell-standing-calf-raise")
    ]
    proposal = propose_workout(history, catalog, as_of=DAY)
    assert item_of(proposal, "machine-standing-calf-raise").substitutes == ()
    assert "no_substitute" in {note.code for note in proposal.notes}


# Stability (S2).


def test_the_same_history_gives_the_same_proposal_and_basis() -> None:
    history = upper_history()
    first, second = (prepare(history, CATALOG, as_of=DAY) for _ in range(2))
    assert build_proposal(first) == build_proposal(second)
    assert proposal_basis(first) == proposal_basis(second)
    reasons = regeneration_reasons(
        proposal_basis(first), proposal_basis(second), generated_for=DAY, today=DAY
    )
    assert reasons == ()


def test_a_saved_proposal_is_made_again_only_for_a_listed_reason() -> None:
    history = upper_history()
    basis = proposal_basis(prepare(history, CATALOG, as_of=DAY))
    later = DAY + timedelta(days=2)

    def reasons(today: date = later, **changes: object) -> tuple[Regeneration, ...]:
        return regeneration_reasons(
            basis, replace(basis, **changes), generated_for=DAY, today=today
        )

    assert reasons() == ()
    logged = proposal_basis(prepare([*history, *workout(later, UPPER)], CATALOG, as_of=later))
    assert regeneration_reasons(basis, logged, generated_for=DAY, today=later) == (
        Regeneration.WORKOUTS_CHANGED,
    )
    # An edited repetition of an old set counts, the order of reading does not.
    edited = [replace(history[0], repetitions=12), *history[1:]]
    # So does an edit of a set that counts toward no volume, because the hold and targets read it.
    warm = workout(DAY - timedelta(days=3), {"leg-press": ("40", [8])}, set_type=SetType.WARM_UP)
    with_warm = proposal_basis(prepare([*history, *warm], CATALOG, as_of=DAY))
    hurt = [*history, *(replace(item, discomfort=3) for item in warm)]
    assert regeneration_reasons(
        with_warm,
        proposal_basis(prepare(hurt, CATALOG, as_of=DAY)),
        generated_for=DAY,
        today=DAY,
    ) == (Regeneration.WORKOUTS_CHANGED,)
    for changed, expected in ((edited, (Regeneration.WORKOUTS_CHANGED,)), (history[::-1], ())):
        found = proposal_basis(prepare(changed, CATALOG, as_of=DAY))
        assert regeneration_reasons(basis, found, generated_for=DAY, today=DAY) == expected
    assert reasons(gym_id="gym") == (Regeneration.GYM_CHANGED,)
    assert reasons(sets=4) == (Regeneration.SIZE_CHANGED,)
    changed = replace(CONFIG, falloff=1.5).payload_hash()
    assert reasons(config_hash=changed) == (Regeneration.RULES_CHANGED,)
    # The last workout was three days before DAY, so the 28 days pass on DAY + 26.
    assert reasons(today=DAY + timedelta(days=25)) == ()
    assert reasons(today=DAY + timedelta(days=26)) == (Regeneration.BREAK_PASSED,)


def test_the_previous_proposal_decides_between_equal_exercises() -> None:
    history = upper_history()
    inputs = prepare(history, CATALOG, as_of=DAY)
    problem = selection_problem(inputs, CONFIG)
    first = build_proposal(inputs)
    again = build_proposal(inputs, previous=first.exercise_ids)
    assert again.exercise_ids == first.exercise_ids
    assert all(
        "in_previous_proposal" in {reason.code for reason in item.reasons} for item in again.items
    )
    with_previous = selection_problem(inputs, CONFIG, previous=first.exercise_ids)
    changed = [
        round(after - before, 9)
        for before, after in zip(problem.terms, with_previous.terms, strict=True)
    ]
    assert sorted(set(changed)) == [0, CONFIG.continuity_bonus]
    assert changed.count(CONFIG.continuity_bonus) == len(first.items)


def test_changes_against_the_previous_proposal_have_reasons() -> None:
    history = upper_history()
    before = propose_workout(history, CATALOG, as_of=DAY)
    trained = workout(DAY, {"barbell-bench-press": ("80", [6] * 3)}, label="-new")
    day = DAY + timedelta(days=1)
    inputs = prepare([*history, *trained], CATALOG, as_of=day)
    after = build_proposal(inputs, previous=before.exercise_ids)
    changes = {
        SLUGS[item.exercise_id]: item
        for item in compare_proposals(before.exercise_ids, after, inputs, since=DAY)
    }
    if "barbell-bench-press" in slugs(before):
        assert changes["barbell-bench-press"].change == Change.REMOVED
        assert changes["barbell-bench-press"].why == Blocked.TRAINED_RECENTLY.value
    kept = {slug for slug, item in changes.items() if item.change == Change.KEPT}
    assert kept == set(slugs(before)) & set(slugs(after))
    assert {i for i, item in changes.items() if item.change != Change.REMOVED} == set(slugs(after))


def test_an_exercise_swapped_in_from_the_catalog_is_gone_as_a_substitute() -> None:
    inputs = prepare(upper_history(), CATALOG, as_of=DAY)
    proposal = build_proposal(inputs)
    swapped_in = starter_id("leg-press")
    [change] = [
        item
        for item in compare_proposals((swapped_in,), proposal, inputs, since=DAY)
        if item.change == Change.REMOVED
    ]
    assert change.why == "only_substitute"
    gym = Gym(gym_id="gym", equipment_types=FREE_WEIGHTS)
    inputs = prepare(upper_history(), CATALOG, as_of=DAY, gym=gym)
    [change] = [
        item
        for item in compare_proposals((swapped_in,), build_proposal(inputs), inputs, since=DAY)
        if item.change == Change.REMOVED
    ]
    assert change.why == "unavailable"


# A swap and the outcome of a proposal.


def test_every_offered_substitute_can_be_swapped_in_and_out(tools: ModuleType) -> None:
    swaps = 0
    for seed in range(20):
        history, day = random_history(seed)
        inputs = prepare(history, CATALOG, as_of=day)
        proposal = build_proposal(inputs)
        for position, item in enumerate(proposal.items):
            for offered in item.substitutes:
                new = offered.candidate.exercise_id
                result = swap_exercise(inputs, proposal.exercise_ids, position, new)
                assert result is not None, (seed, SLUGS[item.exercise_id], SLUGS[new])
                expected = list(proposal.exercise_ids)
                expected[position] = new
                assert list(result.exercise_ids) == expected
                assert result.items[position].candidate == offered.candidate
                assert Counter(places(result)) == Counter(places(proposal))
                # The source rules limit the automatic choice only: the owner may pick a substitute
                # from the rest of the catalog. Every other limit holds.
                source_rules = (
                    f"{new} is neither in the history nor a basic exercise",
                    f"{new} replaces a compound exercise of the history",
                )
                found = [
                    text
                    for text in tools.violations(result, history, CATALOG)
                    if text not in source_rules
                ]
                assert found == [], (seed, SLUGS[new])
                back = swap_exercise(inputs, result.exercise_ids, position, item.exercise_id)
                assert back is not None and back.exercise_ids == proposal.exercise_ids
                swaps += 1
    assert swaps > 60


def test_a_swap_that_breaks_the_workout_is_refused() -> None:
    inputs = prepare(full_history(), CATALOG, as_of=DAY)
    proposal = build_proposal(inputs)
    chosen = proposal.exercise_ids
    chest = next(i for i, item in enumerate(proposal.items) if item.place == "chest")
    for new in ("unknown", starter_id("leg-extension"), chosen[chest - 1]):
        assert swap_exercise(inputs, chosen, chest, new) is None


def planned_bench() -> list[PlannedExercise]:
    return [
        PlannedExercise(
            starter_id("barbell-bench-press"), (starter_id("smith-machine-bench-press"),)
        ),
        PlannedExercise(starter_id("lat-pulldown")),
        PlannedExercise(starter_id("leg-press")),
    ]


def outcome_of(after: list[SetObservation], last: date | None = DAY) -> object:
    known = workout(DAY, UPPER)
    return workout_outcome(
        planned_bench(),
        [*known, *after],
        known_workouts={known[0].workout_id},
        last_known=last,
        main_regions={
            starter_id("incline-dumbbell-press"): "chest",
            starter_id("barbell-bench-press"): "chest",
            starter_id("lat-pulldown"): "upper-back",
            starter_id("seated-cable-row"): "upper-back",
        },
    )


def test_the_outcome_compares_the_first_new_workout() -> None:
    three = [10] * 3
    first = workout(
        DAY + timedelta(days=2),
        {
            "incline-dumbbell-press": ("20", three),
            "smith-machine-bench-press": ("40", three),
            "seated-cable-row": ("50", three),
            "leg-press": ("100", three),
        },
    )
    second = workout(DAY + timedelta(days=4), {"lat-pulldown": ("60", three)})
    result = outcome_of([*second, *first])
    assert result is not None and result.performed_on == DAY + timedelta(days=2)
    found = [
        (item.outcome, item.trained_instead and SLUGS[item.trained_instead])
        for item in result.items
    ]
    # The listed substitute wins over another exercise for the same region.
    assert found == [
        (ItemOutcome.SUBSTITUTED, "smith-machine-bench-press"),
        (ItemOutcome.SUBSTITUTED, "seated-cable-row"),
        (ItemOutcome.TRAINED, None),
    ]
    assert [SLUGS[item] for item in result.added] == ["incline-dumbbell-press"]


def test_one_exercise_stands_in_for_one_planned_exercise_only() -> None:
    result = outcome_of(workout(DAY + timedelta(days=1), {"dumbbell-shrug": ("20", [10])}))
    assert result is not None
    assert {item.outcome for item in result.items} == {ItemOutcome.NOT_TRAINED}
    assert [SLUGS[item] for item in result.added] == ["dumbbell-shrug"]


def test_a_workout_entered_later_for_an_earlier_date_is_no_outcome() -> None:
    assert outcome_of([]) is None
    old = workout(DAY - timedelta(days=1), {"leg-press": ("100", [10])})
    assert outcome_of(old) is None
    assert outcome_of(old, last=None) is not None


# Determinism, limits and the gap on random histories.


def random_history(seed: int) -> tuple[list[SetObservation], date]:
    """A synthetic history with gaps, short and long workouts, breaks and some discomfort."""
    source = random.Random(seed)
    day = DAY - timedelta(days=source.randint(20, 150))
    pool = source.sample(CATALOG, source.randint(3, 30))
    found: list[SetObservation] = []
    while day <= DAY:
        chosen = source.sample(pool, min(len(pool), source.randint(1, 7)))
        entries = {
            SLUGS[item.exercise_id]: (
                None
                if item.loading_convention == LoadingConvention.BODYWEIGHT
                else str(source.randint(4, 40) * 2.5),
                [source.randint(4, 15) for _ in range(source.randint(1, 4))],
            )
            for item in chosen
        }
        hurt = {slug: source.randint(0, 4) for slug in entries if source.random() < 0.15}
        found += workout(day, entries, discomfort=hurt)
        day += timedelta(days=source.choice((1, 2, 2, 3, 3, 4, 7, 30)))
    return found, DAY


@pytest.mark.parametrize("block", range(6))
def test_no_limit_is_broken_on_random_histories(tools: ModuleType, block: int) -> None:
    for seed in range(block * 25, (block + 1) * 25):
        history, day = random_history(seed)
        source = random.Random(seed)
        size = WorkoutSize(
            exercises=source.randint(1, 9),
            sets=source.randint(1, 5),
            sessions_per_week=source.choice((1.0, 2.5, 5.0)),
        )
        proposal = propose_workout(
            history, CATALOG, as_of=day, size=size if source.random() < 0.5 else None
        )
        assert tools.violations(proposal, history, CATALOG) == [], f"seed {seed}"
        assert proposal.items or not any(
            item.eligible and item.blocked is None
            for item in prepare(history, CATALOG, as_of=day).candidates
        )


def test_the_order_of_the_inputs_does_not_matter() -> None:
    for seed in range(12):
        history, day = random_history(seed)
        expected = propose_workout(history, CATALOG, as_of=day)
        source = random.Random(seed)
        shuffled, catalog = list(history), list(CATALOG)
        source.shuffle(shuffled)
        source.shuffle(catalog)
        assert propose_workout(shuffled, catalog, as_of=day) == expected, f"seed {seed}"


def test_later_sets_are_never_read() -> None:
    history, _ = random_history(5)
    day = DAY - timedelta(days=30)
    earlier = [item for item in history if item.performed_on <= day]
    assert propose_workout(history, CATALOG, as_of=day) == propose_workout(
        earlier, CATALOG, as_of=day
    )


def small_problem(seed: int, candidates: int, exercises: int) -> Problem:
    history, day = random_history(seed)
    problem = selection_problem(prepare(history, CATALOG, as_of=day), CONFIG, outside=True)
    source = random.Random(seed)
    kept = sorted(source.sample(range(len(problem.candidates)), candidates))
    small = replace(
        problem,
        candidates=tuple(problem.candidates[index] for index in kept),
        terms=tuple(problem.terms[index] for index in kept),
        exercises=exercises,
    )
    return resolve_places(small, CONFIG)


def feasible(problem, chosen: Iterable[int]) -> bool:
    built: list[int] = []
    for index in chosen:
        if not problem.fits(built, index):
            return False
        built.append(index)
    return True


def test_the_exact_optimum_equals_trying_every_combination(tools: ModuleType) -> None:
    for seed in range(12):
        problem = small_problem(seed, candidates=12, exercises=4)
        found = [
            chosen
            for size in range(4, 0, -1)
            for chosen in itertools.combinations(range(12), size)
            if feasible(problem, chosen) and not problem.open_places(chosen)
        ]
        largest = max(len(item) for item in found)
        best = max(problem.value(item) for item in found if len(item) == largest)
        value, chosen = tools.exact_optimum(problem)
        assert len(chosen) == largest, f"seed {seed}"
        assert value == pytest.approx(best), f"seed {seed}"


def test_the_heuristic_stays_close_to_the_optimum(tools: ModuleType) -> None:
    gaps = []
    for seed in range(40):
        history, day = random_history(seed)
        problem = selection_problem(prepare(history, CATALOG, as_of=day), CONFIG)
        chosen = select(problem)
        assert problem.open_places(chosen) == []
        optimum, best = tools.exact_optimum(problem)
        assert problem.value(chosen) <= optimum + 1e-9 or len(chosen) < len(best)
        gaps.append(1 - problem.value(chosen) / optimum)
    # Decision 4: a gap above 5% on more than 10% of the cases would reopen the method.
    assert sum(gap > 0.05 for gap in gaps) <= 4


# Configuration and package purity.


def test_the_configuration_hash_follows_every_value() -> None:
    assert PlanConfig().payload_hash() == CONFIG.payload_hash()
    weights = tuple(
        (slug, 0.5) if slug == "calves" else (slug, w) for slug, w in CONFIG.region_weights
    )
    for changed in (replace(CONFIG, falloff=1.9), replace(CONFIG, region_weights=weights)):
        assert changed.payload_hash() != CONFIG.payload_hash()
    assert json.loads(json.dumps(CONFIG.payload())) == CONFIG.payload()


@pytest.mark.parametrize(
    "values",
    [
        {"region_weights": CONFIG.region_weights[1:]},
        {"region_weights": tuple((slug, 0.0) for slug, _ in CONFIG.region_weights)},
        {"areas": CONFIG.areas[1:]},
        {"short_days": 28},
        {"falloff": 0.0},
        {"min_similarity": 0.0},
        {"start_sets": 0},
        {"variety_max": 4},
        {"skeleton": (Place("chest", ("pecs",)),)},
    ],
)
def test_an_invalid_configuration_is_refused(values: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        replace(CONFIG, **values)


def test_the_basic_exercises_are_in_the_starter_catalog() -> None:
    types = {BY_ID[item].equipment_type for item in CONFIG.basic_exercises}
    assert types == {EquipmentType.BARBELL, EquipmentType.DUMBBELL, EquipmentType.BODYWEIGHT}


def test_planning_package_has_no_framework_or_orm_imports() -> None:
    allowed = ("ast_app.planning", "ast_app.analytics")
    for path in sorted(Path(PLANNING).glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                modules = [node.module or ""]
            else:
                continue
            for module in modules:
                root = module.split(".")[0]
                if root == "ast_app":
                    assert module.startswith(allowed) or module == "ast_app.domain", path.name
                else:
                    assert root in sys.stdlib_module_names, f"{path.name} imports {module}"
