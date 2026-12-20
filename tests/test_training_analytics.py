"""Pure training analytics: session bests, muscle volume, periods, overview (synthetic data)."""

from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path

import ast_app.analytics as analytics_package
import pytest
from ast_app.analytics import (
    BodyMassMeasurement,
    BodyMassSeries,
    ComparisonKey,
    Difference,
    DifferenceStatus,
    Exclusion,
    MuscleShare,
    Period,
    SetObservation,
    TrainingAnalyticsConfig,
    compare_periods,
    session_bests,
    training_overview,
    volume_exclusion,
    weekly_muscle_volume,
)
from ast_app.domain import Execution, LoadingConvention, MuscleRole, SetStatus, SetType

CENT = D("0.01")
# Thursday. Its Monday-start week runs from 2026-12-07 to 2026-12-13.
THURSDAY = date(2026, 12, 10)
MUSCLES = ("pectorals", "anterior_deltoids", "triceps", "lats", "quadriceps")
PRIMARY, SECONDARY = MuscleRole.PRIMARY, MuscleRole.SECONDARY


def key(
    exercise: str = "bench",
    convention: LoadingConvention = LoadingConvention.TOTAL,
    equipment: str | None = None,
) -> ComparisonKey:
    return ComparisonKey(
        exercise_id=exercise,
        equipment_id=equipment,
        loading_convention=convention,
        execution=Execution.BILATERAL,
    )


COUNTER = iter(range(1, 1_000_000))


def lift(
    weight: str | None,
    reps: int,
    rir: str | None = "0",
    *,
    on: date = THURSDAY,
    workout: str = "w1",
    group: ComparisonKey | None = None,
    set_type: SetType = SetType.WORKING,
    status: SetStatus = SetStatus.COMPLETED,
    set_id: str | None = None,
) -> SetObservation:
    number = next(COUNTER)
    return SetObservation(
        key=group or key(),
        workout_id=workout,
        set_id=set_id or f"set-{number}",
        performed_on=on,
        set_type=set_type,
        status=status,
        weight_kg=D(weight) if weight is not None else None,
        repetitions=reps,
        rir=D(rir) if rir is not None else None,
        order=(0, number),
    )


def mass(*entries: tuple[date, str]) -> BodyMassSeries:
    return BodyMassSeries(
        (BodyMassMeasurement(day, D(value)) for day, value in entries), max_age_days=30
    )


BENCH = {
    "bench": (
        MuscleShare("pectorals", PRIMARY, D(1)),
        MuscleShare("anterior_deltoids", SECONDARY, D("0.5")),
        MuscleShare("triceps", SECONDARY, D("0.5")),
    ),
    "pull_up": (MuscleShare("lats", PRIMARY, D(1)),),
}


def cents(value: D | None) -> D | None:
    return value.quantize(CENT) if value is not None else None


# Session bests


def test_session_bests_follow_the_required_regression() -> None:
    sets = [
        lift("60", 5, None, set_type=SetType.WARM_UP),
        lift("80", 9),
        lift("95", 8, set_id="s95"),
        lift("100", 1, set_id="s100"),
        lift("105", 0, set_type=SetType.FAILED_ATTEMPT, status=SetStatus.FAILED),
    ]
    [group] = session_bests(sets, as_of=THURSDAY).groups
    [session] = group.sessions
    assert session.counted_sets == 3
    assert (session.best_load.value, session.best_load.set_ids) == (D(100), ("s100",))
    assert cents(session.best_raw_e1rm.value) == D("119.13")
    assert session.best_raw_e1rm.set_ids == ("s95",)
    assert session.best_raw_e1rm.estimate.effective_repetitions == D(8)
    assert cents(session.best_rir_adjusted_e1rm.value) == D("119.13")
    # The same counts as the records: without body mass only relative strength is missing.
    assert dict(group.excluded) == {
        Exclusion.WARM_UP: 1,
        Exclusion.FAILED_ATTEMPT: 1,
        Exclusion.NO_BODY_MASS: 3,
    }


def test_failed_sets_never_become_session_bests() -> None:
    sets = [lift("100", 5, set_id="ok"), lift("110", 3, status=SetStatus.FAILED)]
    [group] = session_bests(sets, as_of=THURSDAY).groups
    [session] = group.sessions
    assert session.counted_sets == 1
    assert session.best_load.set_ids == ("ok",)
    assert session.best_raw_e1rm.set_ids == ("ok",)
    assert dict(group.excluded)[Exclusion.FAILED_ATTEMPT] == 1


def test_two_workouts_on_one_date_are_two_sessions_and_ties_keep_the_first_set() -> None:
    sets = [
        lift("100", 5, workout="w-a", set_id="first"),
        lift("100", 5, workout="w-a", set_id="second"),
        lift("90", 5, workout="w-b"),
    ]
    [group] = session_bests(sets, as_of=THURSDAY).groups
    assert [item.workout_id for item in group.sessions] == ["w-a", "w-b"]
    assert group.sessions[0].best_load.set_ids == ("first",)
    assert group.sessions[0].counted_sets == 2


def test_missing_rir_and_low_confidence_give_no_estimated_point() -> None:
    earlier, later = THURSDAY - timedelta(days=7), THURSDAY
    sets = [
        lift("60", 12, None, on=earlier, workout="w-high-reps"),
        lift("80", 5, None, on=later, workout="w-no-rir"),
    ]
    [group] = session_bests(sets, as_of=THURSDAY).groups
    high_reps, no_rir = group.sessions
    # 12 repetitions give only a low-confidence estimate, which is never a session best.
    assert high_reps.best_load.value == D(60)
    assert high_reps.best_raw_e1rm is None and high_reps.best_rir_adjusted_e1rm is None
    # Missing RIR is never treated as 0: raw only. Epley 93.33, Brzycki 90.00.
    assert cents(no_rir.best_raw_e1rm.value) == D("91.67")
    assert no_rir.best_rir_adjusted_e1rm is None
    assert dict(group.excluded)[Exclusion.MISSING_RIR] == 2


def test_bodyweight_sessions_use_body_mass_for_estimates_only() -> None:
    bodyweight = key("pull_up", LoadingConvention.BODYWEIGHT)
    sets = [lift(None, 10, group=bodyweight)]
    [group] = session_bests(
        sets, as_of=THURSDAY, body_mass=mass((THURSDAY - timedelta(days=1), "80"))
    ).groups
    [session] = group.sessions
    # The heaviest load would only track body mass, so it is omitted (as for records).
    assert session.best_load is None
    # Epley and Brzycki agree at n = 10: 80 × 4/3.
    assert cents(session.best_raw_e1rm.value) == D("106.67")
    assert session.best_raw_e1rm.body_mass_kg == D(80)

    [without] = session_bests(sets, as_of=THURSDAY).groups
    assert without.sessions[0].counted_sets == 1
    assert without.sessions[0].best_raw_e1rm is None
    assert dict(without.excluded)[Exclusion.NO_BODY_MASS] == 1


def test_added_load_session_best_is_the_effective_load() -> None:
    added = key("pull_up", LoadingConvention.ADDED)
    [group] = session_bests(
        [lift("20", 5, group=added)],
        as_of=THURSDAY,
        body_mass=mass((THURSDAY, "80")),
    ).groups
    assert group.sessions[0].best_load.value == D(100)
    assert group.sessions[0].best_load.recorded_weight_kg == D(20)


def test_session_bests_respect_the_window() -> None:
    sets = [
        lift("100", 5, on=THURSDAY - timedelta(days=40), workout="old"),
        lift("90", 5, on=THURSDAY - timedelta(days=5), workout="recent"),
        lift("150", 5, on=THURSDAY + timedelta(days=1), workout="future"),
    ]
    history = session_bests(sets, as_of=THURSDAY, window_days=30)
    assert history.window_start == THURSDAY - timedelta(days=29)
    [group] = history.groups
    assert [item.workout_id for item in group.sessions] == ["recent"]
    with pytest.raises(ValueError):
        session_bests(sets, as_of=THURSDAY, window_days=30, start=THURSDAY)


# Volume


@pytest.mark.parametrize(
    ("set_type", "status", "reps", "expected"),
    [
        (SetType.WORKING, SetStatus.COMPLETED, 5, None),
        (SetType.DROP, SetStatus.COMPLETED, 8, None),
        (SetType.AMRAP, SetStatus.COMPLETED, 12, None),
        (SetType.BACK_OFF, SetStatus.FAILED, 3, None),
        (SetType.WORKING, SetStatus.FAILED, 0, Exclusion.FAILED_ATTEMPT),
        (SetType.FAILED_ATTEMPT, SetStatus.FAILED, 1, Exclusion.FAILED_ATTEMPT),
        (SetType.FAILED_ATTEMPT, SetStatus.COMPLETED, 1, Exclusion.FAILED_ATTEMPT),
        (SetType.WARM_UP, SetStatus.COMPLETED, 5, Exclusion.WARM_UP),
        (SetType.WARM_UP, SetStatus.FAILED, 3, Exclusion.WARM_UP),
        (SetType.WORKING, SetStatus.PLANNED, 5, Exclusion.NOT_COMPLETED),
    ],
)
def test_which_sets_count_toward_volume(
    set_type: SetType, status: SetStatus, reps: int, expected: Exclusion | None
) -> None:
    assert volume_exclusion(lift("100", reps, set_type=set_type, status=status)) == expected


def volume(sets, *, as_of: date = THURSDAY, weeks: int = 1, assignments=BENCH, body_mass=None):
    return weekly_muscle_volume(
        sets,
        assignments,
        muscles=MUSCLES,
        as_of=as_of,
        weeks=weeks,
        **({"body_mass": body_mass} if body_mass is not None else {}),
    )


def muscle(result, slug: str):
    return next(row for row in result.muscles if row.muscle == slug)


def test_direct_and_weighted_sets_with_failed_sets_counted() -> None:
    sets = [
        lift("60", 5, set_type=SetType.WARM_UP),
        lift("100", 5),
        lift("100", 5),
        lift("100", 5),
        # Failed with 3 completed repetitions: counts toward volume with those repetitions.
        lift("100", 3, status=SetStatus.FAILED),
        lift("120", 0, set_type=SetType.FAILED_ATTEMPT, status=SetStatus.FAILED),
        lift("100", 0, status=SetStatus.FAILED),
        lift("100", 5, status=SetStatus.PLANNED),
    ]
    result = volume(sets)
    [week] = result.weeks
    assert (week.start, week.end, week.complete) == (date(2026, 12, 7), date(2026, 12, 13), False)
    pectorals, triceps = muscle(result, "pectorals"), muscle(result, "triceps")
    assert (pectorals.weeks[0].direct_sets, pectorals.weeks[0].weighted_sets) == (4, D(4))
    assert (triceps.weeks[0].direct_sets, triceps.weeks[0].weighted_sets) == (0, D(2))
    assert muscle(result, "anterior_deltoids").total.weighted_sets == D(2)
    assert muscle(result, "quadriceps").total.weighted_sets == 0
    assert pectorals.total.sessions == 1
    [group] = result.groups
    # 3 × 100 × 5 + 100 × 3.
    assert group.total.volume_load_kg == D(1800)
    assert group.total.sets == 4
    assert dict(result.excluded) == {
        Exclusion.WARM_UP: 1,
        Exclusion.FAILED_ATTEMPT: 2,
        Exclusion.NOT_COMPLETED: 1,
    }


def test_custom_weights_are_added_as_stored() -> None:
    assignments = {"bench": (MuscleShare("triceps", SECONDARY, D("0.75")),)}
    result = volume([lift("100", 5), lift("100", 5), lift("100", 5)], assignments=assignments)
    assert muscle(result, "triceps").total.weighted_sets == D("2.25")
    assert muscle(result, "triceps").total.direct_sets == 0


def test_week_boundaries_and_the_incomplete_week() -> None:
    sets = [
        lift("100", 5, on=date(2026, 11, 29), workout="before"),
        lift("100", 5, on=date(2026, 11, 30), workout="monday-1"),
        lift("100", 5, on=date(2026, 12, 6), workout="sunday"),
        lift("100", 5, on=date(2026, 12, 7), workout="monday-2"),
        lift("100", 5, on=date(2026, 12, 11), workout="after-as-of"),
    ]
    result = volume(sets, weeks=2)
    assert [(week.start, week.complete) for week in result.weeks] == [
        (date(2026, 11, 30), True),
        (date(2026, 12, 7), False),
    ]
    assert [week.direct_sets for week in muscle(result, "pectorals").weeks] == [2, 1]
    sunday = volume(sets, as_of=date(2026, 12, 13), weeks=1)
    assert sunday.weeks[0].complete is True
    assert muscle(sunday, "pectorals").total.direct_sets == 2


def test_unassigned_exercises_and_unknown_conventions() -> None:
    unknown = key(convention=LoadingConvention.UNKNOWN)
    sets = [
        lift("50", 10, group=key("mystery")),
        lift("50", 10, group=key("mystery")),
        lift("100", 5, group=unknown),
    ]
    result = volume(sets)
    assert result.unassigned_sets == (2,)
    assert result.unassigned_exercises == ("mystery",)
    # A set with an unknown convention still counts as a set, but has no volume load.
    assert muscle(result, "pectorals").total.direct_sets == 1
    unknown_group = next(group for group in result.groups if group.key == unknown)
    assert unknown_group.total.volume_load_kg is None
    assert unknown_group.total.sets_without_load == 1


def test_volume_load_is_reported_per_group_and_never_summed() -> None:
    barbell = key(equipment="bar")
    dumbbells = key(convention=LoadingConvention.PER_HAND, equipment="db")
    result = volume([lift("100", 5, group=barbell), lift("40", 5, group=dumbbells)])
    loads = {group.key: group.total.volume_load_kg for group in result.groups}
    assert loads == {barbell: D(500), dumbbells: D(200)}
    assert muscle(result, "pectorals").total.direct_sets == 2


def test_bodyweight_volume_load_needs_body_mass() -> None:
    pull_up = key("pull_up", LoadingConvention.BODYWEIGHT)
    sets = [lift(None, 8, group=pull_up) for _ in range(3)]
    with_mass = volume(sets, body_mass=mass((THURSDAY - timedelta(days=3), "80")))
    assert with_mass.groups[0].total.volume_load_kg == D(1920)
    without = volume(sets)
    assert without.groups[0].total.volume_load_kg is None
    assert without.groups[0].total.sets_without_load == 3
    assert muscle(without, "lats").total.direct_sets == 3


def test_volume_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        volume([], weeks=0)
    with pytest.raises(ValueError):
        volume([], weeks=53)
    with pytest.raises(ValueError):
        volume([lift("100", 5)], assignments={"bench": (MuscleShare("biceps", PRIMARY, D(1)),)})
    with pytest.raises(ValueError):
        MuscleShare("triceps", SECONDARY, D(0))


# Period comparison

A = Period(date(2026, 11, 2), date(2026, 11, 15))
B = Period(date(2026, 11, 16), date(2026, 11, 29))


def bench_session(day: date, workout: str, weight: str, *extra: SetObservation) -> list:
    return [lift(weight, 5, "2", on=day, workout=workout) for _ in range(3)] + list(extra)


def compare(sets, a: Period = A, b: Period = B, **options):
    return compare_periods(sets, BENCH, muscles=MUSCLES, a=a, b=b, **options)


def test_period_comparison_per_group_muscle_and_total() -> None:
    sets = [
        *bench_session(date(2026, 11, 3), "a1", "100"),
        *bench_session(date(2026, 11, 10), "a2", "100"),
        *bench_session(date(2026, 11, 17), "b1", "105"),
        *bench_session(
            date(2026, 11, 24),
            "b2",
            "105",
            lift("110", 3, on=date(2026, 11, 24), workout="b2", status=SetStatus.FAILED),
        ),
    ]
    result = compare(sets)
    [group] = result.groups
    assert (group.a.sessions, group.a.sets, group.a.sets_per_week) == (2, 6, D(3))
    assert (group.b.sessions, group.b.sets, group.b.sets_per_week) == (2, 7, D("3.5"))
    # The failed 110 × 3 adds volume load but is never a best load.
    assert (group.a.volume_load_kg, group.b.volume_load_kg) == (D(3000), D(3480))
    assert group.volume_load_per_week_kg.value == D(240)
    assert (group.a.best_load.value, group.b.best_load.value) == (D(100), D(105))
    assert group.best_load_kg.value == D(5)
    assert (group.a.load_sessions, group.b.load_sessions) == (2, 2)
    # 100 × 5: Epley 116.67, Brzycki 112.50. 105 × 5: Epley 122.50, Brzycki 118.13.
    assert cents(group.a.best_raw_e1rm.value) == D("114.58")
    assert cents(group.b.best_raw_e1rm.value) == D("120.31")
    # RIR 2 gives n = 7: 100 kg → 121.67, 105 kg → 127.75.
    assert cents(group.a.best_rir_adjusted_e1rm.value) == D("121.67")
    assert cents(group.b.best_rir_adjusted_e1rm.value) == D("127.75")
    assert group.sets_per_week.status == DifferenceStatus.OK
    assert group.sets_per_week.value == D("0.5")

    pectorals = next(item for item in result.muscles if item.muscle == "pectorals")
    assert (pectorals.a.direct_sets_per_week, pectorals.b.direct_sets_per_week) == (D(3), D("3.5"))
    triceps = next(item for item in result.muscles if item.muscle == "triceps")
    assert triceps.weighted_sets_per_week.value == D("0.25")
    quadriceps = next(item for item in result.muscles if item.muscle == "quadriceps")
    # An untrained muscle is an exact 0 in both periods, not missing data (ast-training-v2).
    assert quadriceps.direct_sets_per_week == Difference(value=D(0), status=DifferenceStatus.OK)
    assert (result.totals.a.sets, result.totals.b.sets) == (6, 7)
    assert result.totals.sessions_per_week.value == D(0)


def test_one_session_in_a_period_compares_totals_but_not_bests() -> None:
    sets = [
        *bench_session(date(2026, 11, 3), "a1", "100"),
        *bench_session(date(2026, 11, 10), "a2", "100"),
        *bench_session(date(2026, 11, 17), "b1", "105"),
    ]
    [group] = compare(sets).groups
    assert group.b.sessions == 1 and group.b.best_load.value == D(105)
    # Totals are exact counts, so the session threshold does not apply (DECISIONS 040).
    # A: 6 sets and 3000 kg over 2 weeks. B: 3 sets and 1575 kg over 2 weeks.
    assert group.sets_per_week == Difference(value=D("-1.5"), status=DifferenceStatus.OK)
    assert group.volume_load_per_week_kg == Difference(
        value=D("-712.5"), status=DifferenceStatus.OK
    )
    # A best from one session is one day's form: it needs 2 sessions with that best per period.
    for difference in (
        group.best_load_kg,
        group.best_raw_e1rm_kg,
        group.best_rir_adjusted_e1rm_kg,
    ):
        assert difference.status == DifferenceStatus.INSUFFICIENT_DATA
        assert difference.value is None
    lenient = compare(sets, config=TrainingAnalyticsConfig(min_sessions_for_bests=1))
    assert lenient.groups[0].best_load_kg.value == D(5)


def test_a_key_or_muscle_trained_in_one_period_only_has_a_total_difference() -> None:
    squat = key("squat")
    assignments = {**BENCH, "squat": (MuscleShare("quadriceps", PRIMARY, D(1)),)}
    sets = [
        lift("140", 5, on=date(2026, 11, 17), workout="b1", group=squat),
        lift("140", 5, on=date(2026, 11, 17), workout="b1", group=squat),
    ]
    result = compare_periods(sets, assignments, muscles=MUSCLES, a=A, b=B)
    [group] = result.groups
    assert (group.a.sessions, group.b.sessions) == (0, 1)
    assert group.sets_per_week == Difference(value=D(1), status=DifferenceStatus.OK)
    assert group.volume_load_per_week_kg == Difference(value=D(700), status=DifferenceStatus.OK)
    assert group.best_load_kg.status == DifferenceStatus.INSUFFICIENT_DATA
    quadriceps = next(item for item in result.muscles if item.muscle == "quadriceps")
    assert quadriceps.direct_sets_per_week == Difference(value=D(1), status=DifferenceStatus.OK)
    assert result.totals.sessions_per_week == Difference(value=D("0.5"), status=DifferenceStatus.OK)


def test_an_unknown_volume_load_has_no_data_rather_than_insufficient_data() -> None:
    pull_up = key("pull_up", LoadingConvention.BODYWEIGHT)
    sets = [
        lift(None, 8, on=day, workout=f"w{day.isoformat()}", group=pull_up)
        for day in (date(2026, 11, 3), date(2026, 11, 10), date(2026, 11, 17), date(2026, 11, 24))
    ]
    [group] = compare(sets).groups
    assert (group.a.sessions, group.b.sessions) == (2, 2)
    assert (group.a.volume_load_kg, group.b.volume_load_kg) == (None, None)
    assert group.volume_load_per_week_kg == Difference(value=None, status=DifferenceStatus.NO_DATA)
    assert group.sets_per_week == Difference(value=D(0), status=DifferenceStatus.OK)


def test_periods_of_different_length_are_compared_per_week() -> None:
    week = Period(date(2026, 11, 2), date(2026, 11, 8))
    fortnight = Period(date(2026, 11, 9), date(2026, 11, 22))
    sets = [
        *bench_session(date(2026, 11, 3), "a1", "100"),
        *bench_session(date(2026, 11, 5), "a2", "100"),
        *bench_session(date(2026, 11, 10), "b1", "100"),
        *bench_session(date(2026, 11, 20), "b2", "100"),
    ]
    [group] = compare(sets, a=week, b=fortnight).groups
    assert (group.a.sets_per_week, group.b.sets_per_week) == (D(6), D(3))
    assert group.sets_per_week.value == D(-3)


def test_invalid_periods_are_rejected() -> None:
    with pytest.raises(ValueError):
        Period(date(2026, 11, 10), date(2026, 11, 9))
    for a, b in [
        (A, Period(date(2026, 11, 15), date(2026, 11, 29))),  # overlapping
        (B, A),  # A must come first
        (Period(date(2026, 11, 2), date(2026, 11, 7)), B),  # 6 days
        (Period(date(2025, 11, 1), date(2026, 11, 2)), B),  # 367 days
    ]:
        with pytest.raises(ValueError):
            compare([], a=a, b=b)


# Dashboard overview


def test_overview_tiles_top_muscles_and_latest_groups() -> None:
    as_of = date(2026, 11, 29)
    squat = key("squat")
    assignments = {**BENCH, "squat": (MuscleShare("quadriceps", PRIMARY, D(1)),)}
    sets = [
        # Previous 28 days (2026-11-02 to 2026-11-29 is current): one session only.
        *bench_session(date(2026, 10, 20), "p1", "100"),
        *bench_session(date(2026, 11, 10), "c1", "100"),
        *bench_session(date(2026, 11, 20), "c2", "100"),
        lift("140", 5, on=date(2026, 11, 25), workout="c3", group=squat),
        lift("40", 10, on=date(2026, 11, 26), workout="c4", group=key("pull_up")),
        lift("30", 10, on=date(2026, 5, 1), workout="old", group=key("row")),
        lift("30", 10, on=date(2025, 5, 1), workout="ancient", group=key("press")),
    ]
    result = training_overview(sets, assignments, muscles=MUSCLES, as_of=as_of)
    assert result.current == Period(date(2026, 11, 2), as_of)
    assert result.previous == Period(date(2026, 10, 5), date(2026, 11, 1))
    assert (result.sessions.previous, result.sessions.current) == (1, 4)
    # Counts always have a difference, however few sessions there were (ast-training-v2).
    assert result.sessions.difference == Difference(value=D(3), status=DifferenceStatus.OK)
    assert (result.sets.previous, result.sets.current) == (3, 8)
    assert result.sets.difference == Difference(value=D(5), status=DifferenceStatus.OK)
    assert [item.muscle for item in result.top_muscles] == [
        "pectorals",
        "anterior_deltoids",
        "triceps",
        "lats",
        "quadriceps",
    ]
    assert result.top_muscles[0].weighted_sets == D(6)
    # The three most recently trained keys within a year; "press" is older than 365 days.
    assert [item.key.exercise_id for item in result.recent] == ["pull_up", "squat", "bench"]
    assert result.recent[2].session.workout_id == "c2"
    assert result.recent[2].sessions == 3

    more = training_overview(
        [*sets, *bench_session(date(2026, 10, 25), "p2", "100")],
        assignments,
        muscles=MUSCLES,
        as_of=as_of,
    )
    assert more.sessions.difference.value == D(2)
    assert more.sets.difference.value == D(2)

    # No training in the previous 28 days: the difference is the current count, not missing data.
    restart = training_overview(
        [item for item in sets if item.workout_id != "p1"],
        assignments,
        muscles=MUSCLES,
        as_of=as_of,
    )
    assert (restart.sessions.previous, restart.sessions.current) == (0, 4)
    assert restart.sessions.difference == Difference(value=D(4), status=DifferenceStatus.OK)


def test_new_modules_are_covered_by_the_import_purity_test() -> None:
    names = {path.name for path in Path(analytics_package.__file__).parent.glob("*.py")}
    assert {"sessions.py", "volume.py", "periods.py", "overview.py", "muscle_map.py"} <= names
