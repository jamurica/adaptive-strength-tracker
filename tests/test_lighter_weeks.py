"""A lighter week in the pure rules (DECISIONS 105): what is set aside, and how a workout is lowered.

Synthetic sets only. ``light`` marks the sessions that lie in a lighter week, as the loader does by
their dates.
"""

import random
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal as D

import pytest
from ast_app.analytics import (
    Action,
    BodyMassMeasurement,
    BodyMassSeries,
    ExerciseProfile,
    Result,
    SetObservation,
    evaluate_outcome,
    snapshot,
)
from ast_app.analytics.loads import load_scale
from ast_app.analytics.observations import NO_BODY_MASS
from ast_app.analytics.progression import (
    build_sessions,
    group_rhythm,
    set_lighter_aside,
    workouts_set_aside,
)
from ast_app.data_progress import lighter_weeks_and_breaks
from ast_app.domain import EquipmentType, Execution, LoadingConvention, Mechanics
from ast_app.forecasting import GoalSpec, GoalType, build_histories, forecast_goal
from ast_app.forecasting.evaluation import GateSet
from ast_app.forecasting.goals import repetition_series
from ast_app.forecasting.stagnation import StagnationState, assess_stagnation
from ast_app.observation_store import LighterDays
from ast_app.planning import DEFAULT_PLAN_CONFIG, RegionMap, counted_sets, typical_size
from ast_app.planning.candidates import Candidate, CatalogExercise, Source, make_candidate
from ast_app.planning.lighter import LighterShares, lighter_sets, lighter_target
from ast_app.planning.regions import WorkoutSize
from test_progression import BARBELL, CONFIG, RANGE, START, group, recommend, session, weekly

SHARES = LighterShares(load_percent=90, sets_percent=60)
ADDED, ASSISTANCE = LoadingConvention.ADDED, LoadingConvention.ASSISTANCE
MASS = BodyMassSeries([BodyMassMeasurement(START, D(80))], max_age_days=365)


def light(sets: list[SetObservation]) -> list[SetObservation]:
    return [replace(item, lighter=True) for item in sets]


def week(number: int) -> date:
    return START + timedelta(weeks=number)


# What the progression reads.

# The state before the lighter week, and the action that it leads to.
BEFORE = {
    "top": ([("100", [9, 9, 9]), ("100", [10, 10, 10])], Action.INCREASE_LOAD),
    "inside": ([("100", [8, 8, 8]), ("100", [9, 9, 8])], Action.INCREASE_REPS),
    "one weaker": ([("100", [9, 9, 9]), ("100", [7, 7, 6])], Action.HOLD_SINGLE_WEAKER),
    "two weaker": ([("100", [7, 7, 6]), ("100", [7, 6, 6])], Action.DECREASE_LOAD),
    "far above": ([("60", [15, 15, 15]), ("60", [15, 15, 15])], Action.RECALIBRATE),
    "far below": ([("120", [3, 3, 2]), ("120", [3, 2, 2])], Action.RECALIBRATE),
    "one session": ([("100", [9, 9, 9])], Action.INSUFFICIENT_DATA),
}


@pytest.mark.parametrize("state", BEFORE)
@pytest.mark.parametrize("weeks", [1, 2])
def test_the_target_after_a_lighter_week_is_the_one_from_before_it(state: str, weeks: int) -> None:
    before, action = BEFORE[state]
    history = weekly(*before)
    done = [
        item
        for number in range(weeks)
        for item in light(session(week(len(before) + number), "90", [8, 8]))
    ]
    then = recommend(history, days=7)
    after = recommend(history + done, days=7)
    assert then.action == after.action == action
    assert after.target == then.target
    assert after.sessions == then.sessions
    assert [item.lighter for item in after.aside] == [True] * weeks
    # The same rules for the same reasons, and one line about what was left out.
    assert after.reasons[:-1] == then.reasons
    assert after.reasons[-1].code == "lighter_sessions"
    assert after.reasons[-1].values == {"sessions": weeks}
    # Without the marks the same workouts would count.
    unmarked = [replace(item, lighter=False) for item in history + done]
    assert recommend(unmarked, days=7).target != then.target or state == "one session"


def test_without_a_mark_nothing_is_set_aside_or_said() -> None:
    history = weekly(("100", [9, 9, 9]), ("90", [8, 8]), ("100", [10, 10, 10]))
    found = recommend(history)
    assert found.aside == ()
    assert "set_aside" not in snapshot(found)
    assert "lighter_sessions" not in [item.code for item in found.reasons]
    sessions = build_sessions(history, week(9))
    assert set_lighter_aside(sessions, CONFIG) == (sessions, ())
    assert workouts_set_aside(history) == frozenset()


def test_a_later_ordinary_session_goes_on_without_a_word_about_the_week() -> None:
    history = weekly(("100", [9, 9, 9]), ("100", [10, 10, 10]))
    done = light(session(week(2), "90", [8, 8]))
    later = session(week(3), "102.5", [8, 8, 8])
    found = recommend(history + done + later)
    assert (found.action, found.target.load_kg, found.target.target_reps) == (
        Action.INCREASE_REPS,
        D("102.5"),
        9,
    )
    assert found.target.sets == 3
    assert "lighter_sessions" not in [item.code for item in found.reasons]


@pytest.mark.parametrize(
    ("convention", "load", "reps", "counts"),
    [
        # At least the usual three sets, and more than in the last ordinary session.
        (LoadingConvention.TOTAL, "102.5", [8, 8, 8], True),
        (LoadingConvention.TOTAL, "100", [10, 10, 9], True),
        (LoadingConvention.TOTAL, "100", [9, 9, 9, 9], True),
        (LoadingConvention.TOTAL, "100", [8, 8, 8, 8], False),
        (LoadingConvention.TOTAL, "100", [8, 8, 8], False),
        (LoadingConvention.TOTAL, "102.5", [8, 8], False),
        (LoadingConvention.TOTAL, "90", [12, 12, 12], False),
        # Less assistance is harder.
        (ASSISTANCE, "95", [8, 8, 8], True),
        (ASSISTANCE, "105", [8, 8, 8], False),
        (ADDED, "105", [8, 8, 8], True),
        (LoadingConvention.BODYWEIGHT, None, [9, 9, 9], True),
        (LoadingConvention.BODYWEIGHT, None, [8, 8, 8], False),
    ],
)
def test_a_heavier_session_in_spite_of_the_week_counts(
    convention: LoadingConvention, load: str | None, reps: list[int], counts: bool
) -> None:
    key = group(convention)
    base = None if convention == LoadingConvention.BODYWEIGHT else "100"
    history = weekly((base, [8, 8, 8]), (base, [8, 8, 8]), key=key)
    done = light(session(week(2), load, reps, key=key))
    found = recommend(history + done, key=key)
    assert (len(found.sessions), len(found.aside)) == ((3, 0) if counts else (2, 1))
    assert (found.last_session.performed_on == week(2)) is counts


def test_a_heavier_session_raises_the_next_load_and_never_lowers_one() -> None:
    history = weekly(("100", [9, 9, 9]), ("100", [10, 10, 10]))
    better = light(session(week(2), "105", [10, 10, 10]))
    assert recommend(history + better).target.load_kg == D("107.5")
    # Below the range both times, and still no decline: one of the two is of the lighter week.
    weaker = weekly(("100", [8, 8, 8]), ("100", [6, 6, 6]))
    more = light(session(week(2), "100", [7, 7, 7]))
    assert recommend(weaker + more).action == Action.HOLD_SINGLE_WEAKER
    after = session(week(3), "100", [7, 7, 6])
    assert recommend(weaker + more + after).action == Action.HOLD_SINGLE_WEAKER
    ordinary = [replace(item, lighter=False) for item in weaker + more]
    assert recommend(ordinary).action == Action.DECREASE_LOAD
    # The same for a load that would be worked out again because of two sessions far below.
    far = weekly(("100", [8, 8, 8]), ("120", [3, 3, 3]))
    again = light(session(week(2), "120", [4, 4, 4]))
    assert recommend(far + again).action == Action.HOLD_SINGLE_WEAKER
    ordinary = [replace(item, lighter=False) for item in far + again]
    assert recommend(ordinary).action == Action.RECALIBRATE


def test_a_second_lighter_session_is_compared_with_the_last_ordinary_one() -> None:
    history = weekly(("100", [9, 9, 9]), ("100", [10, 10, 10]))
    first = light(session(week(2), "80", [8, 8]))
    # More than in the first lighter session, and still less than an ordinary one.
    second = light(session(week(3), "90", [10, 10, 10]))
    found = recommend(history + first + second)
    assert found.target.load_kg == D("102.5")
    assert [item.performed_on for item in found.aside] == [week(3), week(2)]


# Breaks and gaps.


def test_a_long_break_right_after_the_week_is_a_break() -> None:
    history = weekly(("100", [9, 9, 9]), ("100", [10, 10, 10]))
    done = light(session(week(2), "90", [8, 8]))
    found = recommend(history + done, days=40)
    assert found.action == Action.RECALIBRATE_BREAK
    # From the ordinary load, not from the lighter one.
    assert found.target.load_kg == D("90")
    assert found.target.load_kg == recommend(history, days=40).target.load_kg
    [why] = [item for item in found.reasons if item.code == "break_days"]
    assert why.values["days"] == found.days_since_last == 40


def test_a_lighter_session_makes_no_break_and_hides_none() -> None:
    history = weekly(("100", [9, 9, 9]), ("100", [10, 10, 10]))
    # Three weeks since the last ordinary session, but trained in between: the load may rise.
    two = [
        *light(session(week(2), "90", [8, 8])),
        *light(session(week(3), "90", [8, 8])),
    ]
    assert recommend(history + two, days=7).action == Action.INCREASE_LOAD
    assert recommend(history, days=21).action == Action.HOLD_AFTER_GAP
    # Six weeks without training, then a lighter session: the break is still one.
    longer = weekly(*[("100", [8, 8, 8])] * 5)
    late = light(session(week(10), "90", [8, 8]))
    found = recommend(longer + late, days=3)
    assert found.days_since_last == 3
    assert found.action == Action.RECALIBRATE_BREAK


def test_a_lighter_session_after_a_break_does_not_stretch_the_rhythm() -> None:
    # Gaps of 10, 14 and 30 days: the rhythm is 14 days and a break is more than 28.
    history = [
        item
        for day in (0, 10, 24, 54)
        for item in session(START + timedelta(days=day), "100", [9, 9, 9])
    ]
    before = recommend(history, days=36)
    assert before.action == Action.RECALIBRATE_BREAK
    assert before.rhythm.break_after == 28
    done = light(session(START + timedelta(days=95), "80", [8, 8]))
    after = recommend(history + done, days=7)
    # Counted as a gap of its own rhythm, 41 days without the exercise would be no break any more.
    every = build_sessions(history + done, week(99))
    assert group_rhythm(every, week(99), CONFIG).break_after == 60
    assert after.rhythm == before.rhythm
    assert after.action == before.action
    assert after.target == before.target
    # The next ordinary session counts again, and so do the days before it.
    back = session(START + timedelta(days=102), "90", [9, 9, 9])
    assert recommend(history + done + back, days=7).rhythm.gaps == (30, 41, 7)


# Discomfort.


def test_discomfort_in_the_week_holds_the_load() -> None:
    history = weekly(("100", [9, 9, 9]), ("100", [10, 10, 10]))
    hurt = light(session(week(2), "90", [8, 8], discomfort=3))
    found = recommend(history + hurt)
    assert found.action == Action.HOLD_DISCOMFORT
    # The ordinary load is held, not the lighter one.
    assert (found.target.load_kg, found.target.sets) == (D("100"), 3)
    assert found.reasons[0].values["discomfort"] == 3
    fine = light(session(week(3), "90", [8, 8], discomfort=0))
    assert recommend(history + hurt + fine).action == Action.INCREASE_LOAD
    # What was reported before the week is no better after it.
    before = [replace(item, discomfort=2) for item in session(week(1), "100", [10, 10, 10])]
    assert recommend(history[:3] + before + fine).action == Action.HOLD_DISCOMFORT


# The first session of all.


def test_the_first_session_of_all_is_a_beginning_also_in_a_lighter_week() -> None:
    first = light(session(START, "60", [8, 8]))
    assert recommend(first).action == Action.INSUFFICIENT_DATA
    assert len(recommend(first).sessions) == 1
    assert recommend(first, from_first=True).target is not None
    second = session(week(1), "60", [9, 9])
    assert recommend(first + second).target.target_reps == 10


# Random histories.


def random_history(rng: random.Random, sessions: int) -> list[SetObservation]:
    found: list[SetObservation] = []
    day = START
    for number in range(sessions):
        load = str(rng.choice([80, 90, "92.5", 95, 100, "102.5"]))
        reps = [rng.randint(4, 14) for _ in range(rng.randint(1, 4))]
        discomfort = rng.choice([None, None, None, 0, 1, 2])
        found += session(day, load, reps, discomfort=discomfort, workout=f"w{number:02}")
        day += timedelta(days=rng.choice([3, 4, 7, 7, 10, 20, 35]))
    return found


def test_lighter_sessions_never_make_the_next_target_lower() -> None:
    rng = random.Random(20261227)
    compared = 0
    for _ in range(400):
        history = random_history(rng, rng.randint(2, 6))
        end = max(item.performed_on for item in history)
        done = []
        for number in range(rng.randint(1, 3)):
            load = str(rng.choice([60, 70, 80, 90, 100, 105]))
            reps = [rng.randint(3, 14) for _ in range(rng.randint(1, 4))]
            day = end + timedelta(days=2 * number + 2)
            done += light(session(day, load, reps, workout=f"x{number}"))
        found = recommend(history + done, days=2)
        without = recommend(history, days=2)
        if without.target is None or found.target is None:
            continue
        compared += 1
        if not [item for item in found.sessions if item.lighter]:
            assert found.target == without.target
        elif without.action != Action.RECALIBRATE and found.action != Action.RECALIBRATE:
            assert found.target.load_kg >= without.target.load_kg - D("7.5")
        # Every session is read or set aside, and only one of a lighter week can be.
        every = build_sessions(history + done, week(99))
        assert sorted((*found.sessions, *found.aside), key=lambda x: x.order, reverse=True) == list(
            every
        )
        assert all(item.lighter for item in found.aside)
    assert compared > 300


# Saved targets.


def test_a_saved_target_waits_for_the_next_ordinary_session() -> None:
    history = weekly(("100", [9, 9, 9]), ("100", [10, 10, 10]))
    saved = recommend(history)
    done = light(session(week(2), "90", [8, 8]))

    def outcome(sets: list[SetObservation]):
        return evaluate_outcome(
            group(),
            sets,
            generated_on=saved.as_of,
            input_workout_ids=saved.input_workout_ids,
            target=saved.target,
        )

    assert outcome(history + done) is None
    unmarked = [replace(item, lighter=False) for item in done]
    assert outcome(history + unmarked).performed_on == week(2)
    after = session(week(3), "102.5", [8, 8, 8])
    found = outcome(history + done + after)
    assert (found.performed_on, found.result) == (week(3), Result.MET)
    # The target itself, done in spite of the week, is its outcome.
    heavy = light(session(week(2), "102.5", [8, 8, 8]))
    assert outcome(history + heavy).result == Result.MET


def test_a_session_of_the_day_of_the_target_is_never_its_outcome() -> None:
    """Also when the lighter week is taken back later."""
    history = weekly(("100", [9, 9, 9]), ("100", [10, 10, 10]))
    today = light(session(week(2), "90", [8, 8]))
    saved = recommend(history + today, days=0)
    assert today[0].workout_id in saved.input_workout_ids
    taken_back = [replace(item, lighter=False) for item in history + today]
    found = evaluate_outcome(
        group(),
        taken_back,
        generated_on=saved.as_of,
        input_workout_ids=saved.input_workout_ids,
        target=saved.target,
    )
    assert found is None


# Goals, pace and stagnation.


def rising(weeks: int, *, lighter: tuple[int, ...] = (), dip: str = "0.8") -> list[SetObservation]:
    found: list[SetObservation] = []
    for number in range(weeks):
        load = D(100) + D("2.5") * number
        if number in lighter:
            load = (load * D(dip) / D("2.5")).to_integral_value() * D("2.5")
            found += light(session(week(number), str(load), [8, 8]))
        else:
            found += session(week(number), str(load), [8, 8, 8])
    return found


def test_the_pace_and_the_level_leave_the_lighter_week_out() -> None:
    goal = GoalSpec(
        key=group(),
        goal_type=GoalType.LOAD_FOR_REPS,
        target_load_kg=D(150),
        target_repetitions=8,
        deadline=week(30),
    )

    def read(sets: list[SetObservation]):
        [history] = build_histories(sets).values()
        as_of = week(10) + timedelta(days=1)
        gates = GateSet.empty(as_of)
        return history, forecast_goal(goal, history, as_of=as_of, gates=gates)

    marked = rising(11, lighter=(9, 10))
    history, found = read(marked)
    _, without = read([item for item in marked if not item.lighter])
    _, spoiled = read([replace(item, lighter=False) for item in marked])
    assert found.observed_pace == without.observed_pace
    assert found.level == without.level
    assert spoiled.observed_pace.per_week < found.observed_pace.per_week
    assert [item.code for item in found.notes] == ["lighter_sessions"]
    assert found.notes[0].values == {"sessions": 2}
    assert without.notes == ()
    # The workouts were done: they count for the training days and for the best set.
    assert len(history.training_dates) == 11
    assert len(history.sets) == 9 * 3 + 2 * 2
    assert history.lighter_dates(week(10), 84) == [week(9), week(10)]


def test_a_goal_reached_in_a_lighter_week_is_reached() -> None:
    goal = GoalSpec(
        key=group(), goal_type=GoalType.LOAD_FOR_REPS, target_load_kg=D(110), target_repetitions=5
    )
    sets = weekly(("100", [8, 8, 8]), ("100", [8, 8, 8]))
    # One set is no ordinary session, so it is set aside. It was lifted all the same.
    sets += light(session(week(2), "110", [5]))
    [history] = build_histories(sets).values()
    as_of = week(2)
    found = forecast_goal(goal, history, as_of=as_of, gates=GateSet.empty(as_of))
    assert found.reached_on == week(2)


def test_the_repetitions_of_a_lighter_session_are_no_point_of_a_goal() -> None:
    key = group(LoadingConvention.BODYWEIGHT)
    goal = GoalSpec(
        key=key, goal_type=GoalType.REPS_AT_LOAD, target_load_kg=None, target_repetitions=15
    )
    sets = weekly((None, [10, 10, 10]), (None, [11, 10, 10]), key=key)
    sets += light(session(week(2), None, [8, 8], key=key))
    [history] = build_histories(sets).values()
    points = repetition_series(goal, history, week(3))
    assert [item.value for item in points] == [10, 11]


def test_a_lighter_week_is_no_decline_and_no_stagnation() -> None:
    steady = [("100", [8, 8, 8]), ("100", [9, 8, 8])]
    sets = weekly(*(steady[number % 2] for number in range(11)))
    down = [item for n in (11, 12) for item in session(week(n), "80", [8, 8])]

    def state(items: list[SetObservation]):
        [history] = build_histories(items).values()
        return assess_stagnation(history, week(12) + timedelta(days=1))

    assert state(sets + down).state == StagnationState.DECLINING
    assert state(sets + light(down)).state == StagnationState.STALLED
    # The same after a steady rise.
    up = rising(11)
    pause = [item for n in (11, 12) for item in session(week(n), "95", [8, 8, 8])]
    assert state(up + pause).state == StagnationState.DECLINING
    assert state(up + light(pause)).state == StagnationState.NOT_STALLED


# The usual size of a workout.


def test_the_usual_size_is_that_of_ordinary_workouts() -> None:
    def workout(day: date, exercises: int, sets: int) -> list[SetObservation]:
        return [
            item
            for number in range(exercises)
            for item in session(
                day,
                "50",
                [8] * sets,
                key=group(exercise=f"exercise-{number}"),
                workout=f"w-{day.isoformat()}",
            )
        ]

    ordinary = [item for n in range(4) for item in workout(week(n), 5, 4)]
    # The set identities of the exercises of one workout have to differ.
    ordinary = [replace(item, set_id=f"{item.key.exercise_id}-{item.set_id}") for item in ordinary]
    lighter = [item for n in range(4, 9) for item in workout(week(n), 3, 2)]
    lighter = [replace(item, set_id=f"{item.key.exercise_id}-{item.set_id}") for item in lighter]
    usual = typical_size(counted_sets(ordinary, week(9)), DEFAULT_PLAN_CONFIG)
    assert (usual.exercises, usual.sets, usual.workouts) == (5, 4, 4)
    found = typical_size(counted_sets(ordinary + light(lighter), week(9)), DEFAULT_PLAN_CONFIG)
    assert (found.exercises, found.sets, found.workouts) == (5, 4, 4)
    assert found.sessions_per_week == pytest.approx(1)
    unmarked = typical_size(counted_sets(ordinary + lighter, week(9)), DEFAULT_PLAN_CONFIG)
    assert (unmarked.exercises, unmarked.sets) == (3, 3)


# The lighter workout.


def candidate(
    load: str | None,
    *,
    sets: int = 3,
    convention: LoadingConvention = LoadingConvention.TOTAL,
    profile: ExerciseProfile = BARBELL,
    logged: bool = True,
    body_mass: BodyMassSeries = NO_BODY_MASS,
) -> Candidate:
    """An exercise as the rules give it after two sessions at this load, or a start load."""
    key = group(convention)
    found = None
    if logged:
        # Inside the range, so the ordinary target keeps the load.
        found = recommend(
            weekly((load, [8, 8, 8]), (load, [8, 8, 8]), key=key),
            key=key,
            exercise=profile,
            body_mass=body_mass,
        )
        assert found.target.load_kg == (D(load) if load is not None else None)
    ordinary = make_candidate(
        CatalogExercise(
            exercise_id=key.exercise_id,
            movement_pattern=None,
            equipment_type=profile.equipment_type,
            mechanics=profile.mechanics,
            execution=Execution.BILATERAL,
            loading_convention=convention,
            muscles=(),
        ),
        key,
        found,
        source=Source.HISTORY,
        eligible=True,
        in_history=logged,
        logged_elsewhere=False,
        recent_workouts=2,
        blocked=None,
        starts=(),
        primary=(),
        size=WorkoutSize(exercises=5, sets=sets, sessions_per_week=3),
        regions=RegionMap(DEFAULT_PLAN_CONFIG),
        rep_range=RANGE.bounds,
        usual_rir=D(2),
    )
    return ordinary if logged else replace(ordinary, load_kg=D(load) if load else None)


def test_the_sets_are_about_sixty_percent_and_at_least_one_less() -> None:
    assert [lighter_sets(sets, SHARES) for sets in range(1, 9)] == [1, 1, 2, 2, 3, 4, 4, 5]
    most = LighterShares(load_percent=95, sets_percent=80)
    assert [lighter_sets(sets, most) for sets in range(1, 7)] == [1, 1, 2, 3, 4, 5]
    least = LighterShares(load_percent=50, sets_percent=30)
    assert [lighter_sets(sets, least) for sets in range(1, 7)] == [1, 1, 1, 1, 2, 2]


DUMBBELL = ExerciseProfile(equipment_type=EquipmentType.DUMBBELL, mechanics=Mechanics.ISOLATION)
CABLE = ExerciseProfile(equipment_type=EquipmentType.CABLE, mechanics=Mechanics.ISOLATION)


@pytest.mark.parametrize(
    ("load", "expected", "options"),
    [
        ("100", "90", {}),
        # Rounded down to a load that exists.
        ("82.5", "72.5", {}),
        # At least one step less.
        ("20", "17.5", {}),
        ("12", "10", {"profile": DUMBBELL}),
        ("5", "4", {"profile": DUMBBELL}),
        # With the body mass of 80 kg: 90% of 100 kg, and of 60 kg.
        ("20", "10", {"convention": ADDED, "body_mass": MASS}),
        ("20", "27.5", {"convention": ASSISTANCE, "body_mass": MASS}),
        # Added weight ends at nothing.
        ("5", "0", {"convention": ADDED, "body_mass": MASS}),
        # Without a body mass one step.
        ("20", "17.5", {"convention": ADDED}),
        ("20", "22.5", {"convention": ASSISTANCE}),
        # The start load of a plan, before the first session.
        ("40", "35", {"logged": False}),
        ("14", "12", {"logged": False, "profile": DUMBBELL}),
    ],
)
def test_the_load_is_ninety_percent_of_what_is_lifted(
    load: str, expected: str, options: dict
) -> None:
    ordinary = candidate(load, **options)
    found = lighter_target(ordinary, SHARES, body_mass=options.get("body_mass", NO_BODY_MASS))
    assert found.candidate.load_kg == D(expected)
    assert found.ordinary is ordinary
    assert found.candidate.target_reps == ordinary.target_reps
    assert (found.candidate.sets, found.candidate.target_rir) == (2, D(4))
    # Nothing else is touched, also not what the choice of exercises reads.
    same = replace(
        found.candidate,
        load_kg=ordinary.load_kg,
        sets=ordinary.sets,
        target_rir=ordinary.target_rir,
    )
    assert same == ordinary


@pytest.mark.parametrize(
    ("last", "planned", "load", "sets"),
    [
        # Three sets as usual and five in the plan. The load is worked out again and rises to
        # 117.5, so 90% of it is above the last 100: with three sets it would be an ordinary workout.
        ([15, 15, 15], 5, "105", 2),
        ([15, 15, 15], 8, "105", 2),
        # Fewer sets than usual anyway.
        ([15, 15, 15], 3, "105", 2),
        # With one usual set there is none to take away.
        ([15], 2, "100", 1),
        ([15], 1, "100", 1),
        # Below the last load the number of sets says nothing.
        ([9, 9, 9], 5, "90", 3),
    ],
)
def test_a_lighter_workout_is_never_an_ordinary_one_when_it_is_done_as_it_says(
    last: list[int], planned: int, load: str, sets: int
) -> None:
    history = weekly(("100", last), ("100", last))
    before = recommend(history, days=7)
    ordinary = replace(
        candidate("100", sets=planned),
        recommendation=before,
        load_kg=before.target.load_kg,
        target_reps=before.target.target_reps,
        sets=planned,
    )
    found = lighter_target(ordinary, SHARES).candidate
    assert (found.load_kg, found.sets) == (D(load), sets)
    assert found.load_kg < ordinary.load_kg
    done = light(session(week(2), load, [found.target_reps] * found.sets))
    after = recommend(history + done, days=7)
    assert len(after.aside) == 1
    assert after.target == before.target


def test_without_a_lighter_load_the_repetitions_go_down() -> None:
    bodyweight = candidate(None, convention=LoadingConvention.BODYWEIGHT)
    assert bodyweight.target_reps == 9
    found = lighter_target(bodyweight, SHARES).candidate
    assert (found.load_kg, found.sets, found.target_reps) == (None, 2, 8)
    # The smallest load there is stays.
    smallest = candidate("2.5", profile=CABLE)
    found = lighter_target(smallest, SHARES).candidate
    assert (found.load_kg, found.sets, found.target_reps) == (D("2.5"), 2, 8)
    # No added weight is the least of it.
    nothing = candidate("0", convention=ADDED, body_mass=MASS)
    found = lighter_target(nothing, SHARES, body_mass=MASS).candidate
    assert (found.load_kg, found.target_reps) == (D(0), 8)


def test_an_exercise_without_a_load_gets_only_fewer_sets_and_more_reserve() -> None:
    unknown = candidate(None, logged=False)
    found = lighter_target(unknown, SHARES)
    assert found.candidate.load_kg is None and found.candidate.target_reps is None
    assert (found.candidate.sets, found.candidate.target_rir) == (2, D(4))
    assert found.warm_ups == ()


def test_the_warm_ups_belong_to_the_lighter_load() -> None:
    ordinary = candidate("100")
    assert [item.load_kg for item in ordinary.recommendation.target.warm_ups][-1] < 100
    found = lighter_target(ordinary, SHARES)
    fresh = candidate("90").recommendation.target.warm_ups
    assert found.warm_ups == fresh and found.warm_ups != ordinary.recommendation.target.warm_ups
    # A careful start has none, and a light bar needs none.
    assert lighter_target(replace(ordinary, load_kg=D(80)), SHARES).warm_ups == ()
    assert lighter_target(candidate("20"), SHARES).warm_ups == ()


def test_every_share_gives_an_available_load_that_is_lighter() -> None:
    rng = random.Random(7)
    for _ in range(300):
        load = D(rng.randint(2, 80)) * D("2.5")
        shares = LighterShares(load_percent=rng.randint(50, 95), sets_percent=rng.randint(30, 80))
        sets = rng.randint(1, 6)
        ordinary = candidate(str(load), sets=sets)
        found = lighter_target(ordinary, shares).candidate
        scale = load_scale(
            convention=LoadingConvention.TOTAL,
            exercise_type=EquipmentType.BARBELL,
            device=None,
            history_kg=(),
            config=CONFIG,
        )
        assert found.load_kg < load and scale.at_most(found.load_kg) == found.load_kg
        assert found.load_kg <= load * shares.load_percent / 100
        assert 1 <= found.sets <= max(1, sets - 1)


# What is counted for the next stages.


def test_lighter_weeks_and_breaks_are_counted() -> None:
    today = date(2026, 12, 27)

    def count(days: list[int], *weeks: tuple[int, int]) -> int:
        first = date(2026, 10, 1)
        return lighter_weeks_and_breaks(
            [first + timedelta(days=n) for n in days],
            [LighterDays(first + timedelta(days=a), first + timedelta(days=b)) for a, b in weeks],
            today,
        )

    assert count([]) == 0
    # Six days without training between two weekly workouts are no break, seven are one.
    assert count([0, 7, 14]) == 0
    assert count([0, 8, 9, 30]) == 2
    assert count([0, 3, 7, 10], (3, 9)) == 1
    # Two in a row are two.
    assert count([0, 3, 10, 14], (3, 9), (10, 16)) == 2
    # A week without a workout is only the break that it makes.
    assert count([0, 3, 14], (4, 10)) == 1
    assert count([0, 3, 9], (4, 8)) == 0
    # The present week is not over yet.
    assert count([80, 83, 86], (83, 89)) == 0
