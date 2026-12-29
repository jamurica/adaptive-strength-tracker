"""Pure progression rules ast-progression-v6: deterministic scenarios on synthetic sets."""

import json
import random
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal as D

import pytest
from ast_app.analytics import (
    Action,
    BodyMassMeasurement,
    BodyMassSeries,
    ComparisonKey,
    DeviceProfile,
    ExerciseProfile,
    ProgressionConfig,
    RangeSource,
    RepRange,
    SavedRange,
    SetObservation,
    next_session,
    recommend_next,
    resolve_rep_range,
    snapshot,
)
from ast_app.analytics.loads import (
    at_or_easier,
    easier,
    harder,
    load_scale,
    min_step,
)
from ast_app.analytics.model import (
    BARBELL_BACK_SQUAT_ID,
    BARBELL_BENCH_PRESS_ID,
    BARBELL_DEADLIFT_ID,
    CAPTAINS_CHAIR_LEG_RAISE_ID,
    DEFAULT_PROGRESSION_CONFIG,
    HANGING_KNEE_RAISE_ID,
)
from ast_app.analytics.progression import group_rhythm
from ast_app.domain import (
    EquipmentType,
    Execution,
    LoadingConvention,
    Mechanics,
    SetStatus,
    SetType,
)

START = date(2026, 10, 5)
RANGE = RepRange(8, 10)
CONFIG = DEFAULT_PROGRESSION_CONFIG
BARBELL = ExerciseProfile(equipment_type=EquipmentType.BARBELL, mechanics=Mechanics.COMPOUND)
TOTAL = LoadingConvention.TOTAL


def group(
    convention: LoadingConvention = TOTAL,
    equipment: str | None = None,
    exercise: str = "exercise-a",
) -> ComparisonKey:
    return ComparisonKey(
        exercise_id=exercise,
        equipment_id=equipment,
        loading_convention=convention,
        execution=Execution.BILATERAL,
    )


def session(
    day: date,
    load: str | None,
    reps: list[int],
    *,
    key: ComparisonKey | None = None,
    rir: list[str | None] | None = None,
    failure: list[bool | None] | None = None,
    discomfort: int | None = None,
    workout: str | None = None,
    extra: tuple[tuple[SetType, SetStatus, str | None, int], ...] = (),
) -> list[SetObservation]:
    """Working sets at one load, then optional extra sets (type, status, load, reps)."""
    key = key or group()
    workout = workout or f"w-{day.isoformat()}-{key.equipment_id}-{key.loading_convention}"
    sets = []
    for index, count in enumerate(reps):
        sets.append(
            SetObservation(
                key=key,
                workout_id=workout,
                set_id=f"{workout}-{index}",
                performed_on=day,
                set_type=SetType.WORKING,
                status=SetStatus.COMPLETED,
                weight_kg=D(load) if load is not None else None,
                repetitions=count,
                rir=D(rir[index]) if rir and rir[index] is not None else None,
                order=(0, index),
                muscular_failure=failure[index] if failure else None,
                discomfort=discomfort,
            )
        )
    for offset, (set_type, status, weight, count) in enumerate(extra, start=len(reps)):
        sets.append(
            SetObservation(
                key=key,
                workout_id=workout,
                set_id=f"{workout}-{offset}",
                performed_on=day,
                set_type=set_type,
                status=status,
                weight_kg=D(weight) if weight is not None else None,
                repetitions=count,
                rir=None,
                order=(0, offset),
                discomfort=discomfort,
            )
        )
    return sets


def weekly(*specs: tuple[str | None, list[int]], key: ComparisonKey | None = None, **kwargs):
    """One session a week from START, each (load, reps)."""
    sets = []
    for week, (load, reps) in enumerate(specs):
        sets += session(START + timedelta(weeks=week), load, reps, key=key, **kwargs)
    return sets


def last_day(sets: list[SetObservation]) -> date:
    return max(item.performed_on for item in sets)


def recommend(sets, *, days: int = 2, key: ComparisonKey | None = None, **kwargs):
    kwargs.setdefault("rep_range", RANGE)
    kwargs.setdefault("exercise", BARBELL)
    return recommend_next(key or group(), sets, as_of=last_day(sets) + timedelta(days), **kwargs)


def codes(recommendation) -> list[str]:
    return [item.code for item in recommendation.reasons]


def target_tuple(recommendation):
    target = recommendation.target
    return target.load_kg, target.target_reps, target.sets


# Progress and stagnation


def test_regular_double_progression() -> None:
    sets = weekly(("80", [8, 8, 8]), ("80", [9, 9, 8]))
    first = recommend(sets)
    assert first.action == Action.INCREASE_REPS
    assert target_tuple(first) == (D(80), 9, 3)
    assert (first.target.rep_low, first.target.rep_high, first.target.target_rir) == (8, 10, D(2))

    sets += session(START + timedelta(weeks=2), "80", [10, 10, 10])
    second = recommend(sets)
    assert second.action == Action.INCREASE_LOAD
    assert target_tuple(second) == (D("82.5"), 8, 3)
    assert codes(second)[:2] == ["top_reached", "next_load"]
    assert [(w.load_kg, w.repetitions) for w in second.target.warm_ups] == [
        (D(40), 5),
        (D("57.5"), 3),
    ]


def test_stagnation_holds_the_load_and_asks_for_one_more_repetition() -> None:
    sets = weekly(*[("80", [9, 9, 8])] * 4)
    result = recommend(sets)
    assert result.action == Action.INCREASE_REPS
    assert target_tuple(result) == (D(80), 9, 3)
    assert result.reasons[0].values == {"aim": 9, "high": 10, "sessions_at_load": 4}


# Decline


def test_one_weaker_session_changes_nothing() -> None:
    result = recommend(weekly(("80", [9, 9, 9]), ("80", [7, 6, 6])))
    assert result.action == Action.HOLD_SINGLE_WEAKER
    assert target_tuple(result) == (D(80), 8, 3)


def test_sustained_decline_cuts_about_five_percent_once_per_load() -> None:
    sets = weekly(("80", [9, 9, 9]), ("80", [7, 7, 6]), ("80", [7, 6, 6]))
    first = recommend(sets)
    assert first.action == Action.DECREASE_LOAD
    # 80 x 0.95 = 76, at most 77.5 (one step below), on the 2.5 kg grid: 75.
    assert target_tuple(first) == (D(75), 8, 3)

    # Below at 75 after below at 80: different loads, so no second cut yet.
    sets += session(START + timedelta(weeks=3), "75", [7, 7, 7])
    assert recommend(sets).action == Action.HOLD_SINGLE_WEAKER

    sets += session(START + timedelta(weeks=4), "75", [7, 6, 6])
    second = recommend(sets)
    assert second.action == Action.DECREASE_LOAD
    # 75 x 0.95 = 71.25 -> 70.
    assert target_tuple(second) == (D(70), 8, 3)


def test_sustained_decline_follows_fewer_sets_but_never_adds_sets() -> None:
    sets = weekly(("80", [9, 9, 9]), ("80", [7, 7, 6]), ("80", [7, 6]))
    result = recommend(sets)
    assert result.action == Action.DECREASE_LOAD
    assert result.target.sets == 2
    assert "sets_reduced" in codes(result)


# Equipment


def test_equipment_change_starts_a_new_group() -> None:
    old = group(equipment="device-a")
    new = group(equipment="device-b")
    sets = weekly(("80", [9, 9, 8]), ("80", [9, 9, 9]), key=old)
    sets += session(START + timedelta(weeks=2), "60", [10, 10, 10], key=new)
    found = next_session(
        sets,
        as_of=START + timedelta(weeks=2, days=1),
        exercises={"exercise-a": BARBELL},
        devices={},
        user_ranges={},
        saved_ranges={},
    )
    by_device = {item.key.equipment_id: item.action for item in found}
    assert by_device == {"device-a": Action.INCREASE_REPS, "device-b": Action.INSUFFICIENT_DATA}


def test_machines_with_different_ratios_and_increments_stay_separate() -> None:
    first = group(equipment="ratio-1")
    second = group(equipment="ratio-2")
    sets = weekly(("50", [10, 10, 10]), ("50", [10, 10, 10]), key=first)
    sets += weekly(("50", [10, 10, 10]), ("50", [10, 10, 10]), key=second)
    found = next_session(
        sets,
        as_of=START + timedelta(weeks=1, days=2),
        exercises={},
        devices={
            "ratio-1": DeviceProfile(equipment_type=EquipmentType.MACHINE, load_increment_kg=D(5)),
            "ratio-2": DeviceProfile(
                equipment_type=EquipmentType.MACHINE, load_increment_kg=D("1.25")
            ),
        },
        user_ranges={},
        saved_ranges={},
    )
    loads = {item.key.equipment_id: item.target.load_kg for item in found}
    # Minimum step 2 kg for machines: 52 or more, on each device's own grid. No conversion.
    assert loads == {"ratio-1": D(55), "ratio-2": D("52.5")}


# Gaps and breaks relative to the group's rhythm


def test_weekly_group_gap_and_break_thresholds() -> None:
    sets = weekly(*[("80", [9, 9, 8])] * 4)
    assert recommend(sets, days=14).action == Action.INCREASE_REPS
    for days in (15, 28):
        held = recommend(sets, days=days)
        assert held.action == Action.HOLD_AFTER_GAP
        assert target_tuple(held) == (D(80), 9, 3)
        assert held.reasons[0].code == "break_days"
        assert held.reasons[0].values == {
            "days": days,
            "rhythm_days": D(7),
            "gap_after": D(14),
            "break_after": D(28),
        }
    broken = recommend(sets, days=29)
    assert broken.action == Action.RECALIBRATE_BREAK
    # 80 x 0.90 = 72, rounded down: 70.
    assert target_tuple(broken) == (D(70), 8, 3)


def test_group_trained_every_four_weeks_is_judged_by_its_own_rhythm() -> None:
    days = (0, 28, 39, 68)
    sets = []
    for offset in days:
        sets += session(START + timedelta(days=offset), "80", [9, 9, 8])
    rhythm = group_rhythm(recommend(sets).sessions, last_day(sets) + timedelta(days=1), CONFIG)
    assert (rhythm.gaps, rhythm.days) == ((28, 11, 29), D(28))
    assert recommend(sets, days=29).action == Action.INCREASE_REPS
    assert recommend(sets, days=42).action == Action.INCREASE_REPS
    assert recommend(sets, days=43).action == Action.HOLD_AFTER_GAP
    assert recommend(sets, days=56).action == Action.HOLD_AFTER_GAP
    broken = recommend(sets, days=57)
    assert broken.action == Action.RECALIBRATE_BREAK
    assert broken.active
    assert snapshot(broken)["rhythm"] == {
        "gaps": [28, 11, 29],
        "days": "28",
        "gap_after": "42",
        "break_after": "56",
        "active_until": "84",
        "days_since_last": 57,
    }


def test_fewer_than_two_gaps_use_the_default_rhythm() -> None:
    sets = weekly(("80", [9, 9, 8]))
    sets += session(START + timedelta(days=40), "80", [9, 9, 8])
    result = recommend(sets, days=15)
    assert result.rhythm.days == D(7)
    assert result.rhythm.gaps == (40,)
    assert result.action == Action.HOLD_AFTER_GAP


def test_rhythm_ignores_same_day_workouts_and_sessions_on_the_reference_date() -> None:
    sets = session(START, "80", [9, 9, 8])
    sets += session(START + timedelta(days=20), "80", [9, 9, 8], workout="w-a")
    sets += session(START + timedelta(days=20), "80", [9, 9, 8], workout="w-b")
    sets += session(START + timedelta(days=21), "80", [9, 9, 8])
    # Distinct dates give gaps 20 and 1, so T = 10.5; a gap of 0 would make it 1.
    assert recommend(sets, days=1).rhythm.days == D("10.5")

    on_reference = session(START, "80", [9, 9, 8]) + session(
        START + timedelta(days=10), "80", [9, 9, 8]
    )
    on_reference += session(START + timedelta(days=20), "80", [9, 9, 8])
    # The session on the reference date is not used for T: one gap, so the default.
    assert recommend(on_reference, days=0).rhythm.days == D(7)


def test_active_window_follows_the_rhythm() -> None:
    weekly_sets = weekly(*[("80", [9, 9, 8])] * 4)

    def listed(sets, days: int) -> bool:
        found = next_session(
            sets,
            as_of=last_day(sets) + timedelta(days),
            exercises={},
            devices={},
            user_ranges={},
            saved_ranges={},
        )
        return bool(found)

    assert listed(weekly_sets, 42)
    assert not listed(weekly_sets, 43)
    monthly = []
    for offset in (0, 28, 39, 68):
        monthly += session(START + timedelta(days=offset), "80", [9, 9, 8])
    assert listed(monthly, 57)


def test_gap_override_keeps_reps_progress_cuts_and_caps_recalibration() -> None:
    top = recommend(weekly(("80", [9, 9, 9]), ("80", [10, 10, 10])), days=15)
    assert top.action == Action.HOLD_AFTER_GAP
    assert target_tuple(top) == (D(80), 10, 3)

    decline = recommend(weekly(("80", [9, 9, 9]), ("80", [7, 7, 6]), ("80", [7, 6, 6])), days=15)
    assert decline.action == Action.DECREASE_LOAD
    assert decline.target.load_kg == D(75)
    assert decline.reasons[0].code == "break_days"

    above = recommend(weekly(("60", [12, 12, 12]), ("60", [12, 12, 12])), days=15)
    assert above.action == Action.RECALIBRATE
    assert above.target.load_kg == D(60)
    assert "capped_at_working_load" in codes(above)


def test_a_break_restarts_below_the_working_load_after_high_repetitions() -> None:
    # Review P2-1: the base is the lower of W and the e1RM load, so history far above the range
    # never lifts a restart to or above W. 90 % of 60 kg is 54 kg, on the 2.5 kg grid 52.5 kg.
    for reps in (12, 14, 15):
        found = recommend(weekly(("60", [reps] * 3), ("60", [reps] * 3)), days=30)
        assert found.action == Action.RECALIBRATE_BREAK
        assert target_tuple(found) == (D("52.5"), 8, 3), reps
        # No estimate is named, because none decides (v4).
        assert codes(found) == ["break_days", "break_reduction"]
        assert found.reasons[-1].values == {"share": D("0.10"), "base": "load"}


def test_a_break_after_history_far_below_restarts_from_the_e1rm_load() -> None:
    # 80 x 5 gives an e1RM of 91.67 kg and 68.75 kg for 10 repetitions; 90 % is 61.88, so 60 kg.
    found = recommend(weekly(("80", [5, 5, 5]), ("80", [5, 5, 5])), days=30)
    assert (found.action, target_tuple(found)) == (Action.RECALIBRATE_BREAK, (D(60), 8, 3))
    assert found.reasons[-1].values == {"share": D("0.10"), "base": "estimate"}


def test_a_break_cut_is_at_least_one_minimum_step() -> None:
    # 90 % of 15 kg is 13.5 kg on a 0.5 kg grid, but a cut goes at least 2 kg below W.
    cable = group(equipment="cable")
    device = DeviceProfile(equipment_type=EquipmentType.CABLE, load_increment_kg=D("0.5"))
    sets = weekly(("15", [9, 9]), ("15", [9, 9]), key=cable)
    found = recommend(sets, days=30, key=cable, device=device, exercise=ExerciseProfile())
    assert (found.action, found.target.load_kg) == (Action.RECALIBRATE_BREAK, D(13))


# Minimum step and available loads


def scale(
    exercise_type: EquipmentType,
    *,
    convention: LoadingConvention = TOTAL,
    device: DeviceProfile | None = None,
    history: tuple[str, ...] = (),
):
    return load_scale(
        convention=convention,
        exercise_type=exercise_type,
        device=device,
        history_kg=[D(item) for item in history],
        config=CONFIG,
    )


def step_up(found, load: str) -> D | None:
    step = min_step(found.equipment_type, D(load), CONFIG)
    return harder(found, D(load), step).load_kg


def test_minimum_step_beats_a_nearby_history_load() -> None:
    cable = scale(EquipmentType.CABLE, history=("29.5", "30"))
    assert step_up(cable, "29.5") == D("32.5")
    assert step_up(scale(EquipmentType.MACHINE, history=("81.4",)), "81.4") == D(85)
    assert step_up(scale(EquipmentType.BARBELL), "100") == D("102.5")
    dumbbells = scale(EquipmentType.DUMBBELL)
    assert step_up(dumbbells, "9") == D(10)
    assert step_up(dumbbells, "10") == D(12)
    assert step_up(dumbbells, "12") == D(14)


def test_history_loads_join_default_ladders_but_not_device_lists() -> None:
    assert step_up(scale(EquipmentType.DUMBBELL, history=("21", "23")), "21") == D(23)
    listed = DeviceProfile(
        equipment_type=EquipmentType.MACHINE,
        available_loads_kg=(D(5), D(10), D(15), D("22.5")),
    )
    found = scale(EquipmentType.MACHINE, device=listed, history=("16",))
    assert found.loads_kg == (D(5), D(10), D(15), D("22.5"))
    assert step_up(found, "15") == D("22.5")
    assert step_up(found, "22.5") is None
    increment = DeviceProfile(equipment_type=EquipmentType.MACHINE, load_increment_kg=D("1.25"))
    assert step_up(scale(EquipmentType.CABLE, device=increment), "50") == D("52.5")


def test_cuts_are_at_least_one_minimum_step_and_round_down() -> None:
    barbell = scale(EquipmentType.BARBELL)
    assert easier(barbell, D(80), D(79), D("2.5")).load_kg == D("77.5")
    assert easier(barbell, D(80), D(76), D("2.5")).load_kg == D(75)
    below = at_or_easier(barbell, D(1))
    assert (below.load_kg, below.note) == (D("2.5"), "below_smallest_available")


def test_assistance_mirrors_every_direction() -> None:
    assisted = scale(EquipmentType.MACHINE, convention=LoadingConvention.ASSISTANCE)
    assert step_up(assisted, "20") == D("17.5")
    assert step_up(assisted, "2") == D(0)
    assert step_up(assisted, "0") is None
    assert easier(assisted, D(20), D(19), D(2)).load_kg == D("22.5")
    assert at_or_easier(assisted, D("21.2")).load_kg == D("22.5")


def test_added_load_and_assistance_stop_at_zero() -> None:
    # Review P3-5: a step that passes 0 stops there.
    plain = ExerciseProfile()
    added = group(LoadingConvention.ADDED)
    decline = recommend(weekly(("1", [7, 7]), ("1", [7, 7]), key=added), key=added, exercise=plain)
    assert (decline.action, decline.target.load_kg) == (Action.DECREASE_LOAD, D(0))
    # Ten percent of 0 kg is 0, so the outcome band is the lightest load a step above 0.
    assert decline.zero_margin_kg == D("2.5")
    assert snapshot(decline)["zero_margin_kg"] == "2.5"
    assisted = group(LoadingConvention.ASSISTANCE)
    top = recommend(
        weekly(("1", [10, 10]), ("1", [10, 10]), key=assisted), key=assisted, exercise=plain
    )
    assert (top.action, top.target.load_kg) == (Action.INCREASE_LOAD, D(0))
    unassisted = recommend(
        weekly(("0", [10, 10]), ("0", [10, 10]), key=assisted), key=assisted, exercise=plain
    )
    assert (unassisted.action, unassisted.target.load_kg) == (Action.TOP_NO_LOAD, D(0))
    assert recommend(weekly(("80", [9, 9]), ("80", [10, 10]))).zero_margin_kg is None


# RIR


def test_missing_rir_is_never_zero() -> None:
    without = recommend(weekly(("80", [9, 9, 9]), ("80", [10, 10, 10])))
    with_none = recommend(weekly(("80", [9, 9, 9]), ("80", [10, 10, 10]), rir=[None, None, None]))
    assert without.action == with_none.action == Action.INCREASE_LOAD
    one_missing = recommend(weekly(("80", [9, 9, 9]), ("80", [10, 10, 10]), rir=["1", "1", None]))
    assert one_missing.action == Action.INCREASE_LOAD


def test_top_at_rir_one_or_failure_holds_once() -> None:
    sets = weekly(("80", [9, 9, 9]), ("80", [10, 10, 10]), rir=["1", "0.5", "0"])
    held = recommend(sets)
    assert held.action == Action.HOLD_EFFORT
    assert target_tuple(held) == (D(80), 10, 3)
    sets += session(START + timedelta(weeks=2), "80", [10, 10, 10], rir=["0", "0", "0"])
    released = recommend(sets)
    assert released.action == Action.INCREASE_LOAD
    assert "effort_caution_repeated" in codes(released)

    failure = weekly(("80", [9, 9, 9]), ("80", [10, 10, 10]), failure=[True, True, True])
    assert recommend(failure).action == Action.HOLD_EFFORT


def test_invalid_or_contradictory_rir_is_ignored() -> None:
    invalid = recommend(weekly(("80", [9, 9, 9]), ("80", [10, 10, 10]), rir=["1", "1", "2.3"]))
    assert invalid.action == Action.INCREASE_LOAD
    assert "rir_ignored" in codes(invalid)
    assert len(invalid.ignored_rir_sets) == 2

    contradictory = recommend(
        weekly(
            ("80", [9, 9, 9]),
            ("80", [10, 10, 10]),
            rir=["2", "2", "2"],
            failure=[True, True, True],
        )
    )
    # RIR 2 on a failed set is ignored, and the failure flag counts as low effort.
    assert contradictory.action == Action.HOLD_EFFORT
    assert "rir_ignored" in codes(contradictory)


# History


def test_no_history_and_a_single_session() -> None:
    nothing = recommend_next(group(), [], as_of=START, rep_range=RANGE)
    assert nothing.action == Action.INSUFFICIENT_DATA
    assert not nothing.active
    assert (
        next_session([], as_of=START, exercises={}, devices={}, user_ranges={}, saved_ranges={})
        == ()
    )
    single = recommend(session(START, "80", [9, 9, 8]))
    assert single.action == Action.INSUFFICIENT_DATA
    assert single.target is None
    assert single.reasons[0].values == {"sessions": 1, "required": 2}


def test_failed_maximum_attempt_is_ignored() -> None:
    attempt = ((SetType.FAILED_ATTEMPT, SetStatus.FAILED, "110", 0),)
    sets = weekly(("80", [9, 9, 9]), ("80", [10, 10, 10]), extra=attempt)
    result = recommend(sets)
    assert result.action == Action.INCREASE_LOAD
    assert result.last_session.working_load == D(80)
    assert len(result.last_session.at_load) == 3


def test_warm_ups_and_back_off_sets_are_not_judged() -> None:
    extra = (
        (SetType.WARM_UP, SetStatus.COMPLETED, "40", 5),
        (SetType.BACK_OFF, SetStatus.COMPLETED, "60", 6),
    )
    result = recommend(weekly(("80", [9, 9, 8]), ("80", [9, 9, 9]), extra=extra))
    assert target_tuple(result) == (D(80), 10, 3)


def test_unknown_convention_is_unavailable() -> None:
    key = group(LoadingConvention.UNKNOWN)
    result = recommend(weekly(("80", [9, 9, 8]), ("80", [9, 9, 9]), key=key), key=key)
    assert result.action == Action.UNAVAILABLE
    assert result.target is None


# Body-mass conventions


def mass(kg: str = "80") -> BodyMassSeries:
    return BodyMassSeries([BodyMassMeasurement(START, D(kg))], max_age_days=60)


def test_bodyweight_progresses_in_repetitions_only() -> None:
    key = group(LoadingConvention.BODYWEIGHT)
    reps = recommend(weekly((None, [8, 8, 8]), (None, [9, 8, 8]), key=key), key=key)
    assert (reps.action, reps.target.load_kg, reps.target.target_reps) == (
        Action.INCREASE_REPS,
        None,
        9,
    )
    top = recommend(weekly((None, [9, 9, 9]), (None, [10, 10, 10]), key=key), key=key)
    assert (top.action, top.target.target_reps) == (Action.TOP_NO_LOAD, 10)
    assert "bodyweight_top" in codes(top)
    decline = recommend(weekly((None, [9, 9]), (None, [7, 6]), (None, [7, 5]), key=key), key=key)
    assert (decline.action, decline.target.target_reps) == (Action.HOLD_DECLINE, 8)


def test_added_load_steps_on_the_added_kg() -> None:
    key = group(LoadingConvention.ADDED)
    profile = ExerciseProfile(equipment_type=EquipmentType.BODYWEIGHT)
    top = recommend(
        weekly(("10", [9, 9, 9]), ("10", [10, 10, 10]), key=key), key=key, exercise=profile
    )
    assert top.target.load_kg == D("12.5")
    declining = weekly(("10", [9, 9, 9]), ("10", [7, 7, 6]), ("10", [7, 6, 6]), key=key)
    with_mass = recommend(declining, key=key, exercise=profile, body_mass=mass())
    # Effective 90 x 0.95 = 85.5, so 5.5 kg added, rounded down to 5.
    assert with_mass.target.load_kg == D(5)
    assert with_mass.body_mass.body_mass_kg == D(80)
    without = recommend(declining, key=key, exercise=profile)
    assert without.target.load_kg == D("7.5")
    assert "no_body_mass_step" in codes(without)


def test_assistance_progress_means_less_assistance() -> None:
    key = group(LoadingConvention.ASSISTANCE)
    profile = ExerciseProfile(equipment_type=EquipmentType.MACHINE)
    top = recommend(
        weekly(("20", [9, 9, 9]), ("20", [10, 10, 10]), key=key), key=key, exercise=profile
    )
    assert (top.action, top.target.load_kg) == (Action.INCREASE_LOAD, D("17.5"))
    declining = weekly(("20", [9, 9, 9]), ("20", [7, 7, 6]), ("20", [7, 6, 6]), key=key)
    # Effective 60 x 0.95 = 57, so 23 kg assistance, rounded up to 25.
    assert recommend(declining, key=key, exercise=profile, body_mass=mass()).target.load_kg == D(25)
    assert recommend(declining, key=key, exercise=profile).target.load_kg == D("22.5")
    floor = recommend(
        weekly(("0", [9, 9, 9]), ("0", [10, 10, 10]), key=key), key=key, exercise=profile
    )
    assert (floor.action, floor.target.load_kg) == (Action.TOP_NO_LOAD, D(0))
    assert "no_heavier_load" in codes(floor)


def test_the_aim_never_falls_below_the_range() -> None:
    # Review P3-1: one set of three under L is not a weaker session; the aim is still L.
    sets = weekly(("80", [9, 9, 9]), ("80", [9, 9, 6]))
    found = recommend(sets)
    assert (found.action, target_tuple(found)) == (Action.INCREASE_REPS, (D(80), 8, 3))
    assert found.reasons[0].values["aim"] == 8
    held = recommend(sets, days=20)
    assert (held.action, target_tuple(held)) == (Action.HOLD_AFTER_GAP, (D(80), 8, 3))


# Discomfort


def test_discomfort_of_two_holds_the_group() -> None:
    sets = weekly(("80", [9, 9, 9]))
    sets += session(START + timedelta(weeks=1), "80", [10, 10, 9], discomfort=2)
    held = recommend(sets)
    assert held.action == Action.HOLD_DISCOMFORT
    assert target_tuple(held) == (D(80), 9, 3)
    assert held.reasons[0].values == {"discomfort": 2, "threshold": 2}

    mild = weekly(("80", [9, 9, 9]))
    mild += session(START + timedelta(weeks=1), "80", [10, 10, 10], discomfort=1)
    assert recommend(mild).action == Action.INCREASE_LOAD

    earlier = session(START, "80", [9, 9, 9], discomfort=3)
    earlier += session(START + timedelta(weeks=1), "80", [10, 10, 10])
    assert recommend(earlier).action == Action.INCREASE_LOAD


# Recalibration


def test_sets_of_twelve_recalibrate_into_eight_to_ten() -> None:
    result = recommend(weekly(("60", [12, 12, 12]), ("60", [12, 12, 12])))
    assert result.action == Action.RECALIBRATE
    # e1RM 85.2 (Epley 84, Brzycki 86.4); the load for 10 repetitions is 63.9, so 62.5.
    assert target_tuple(result) == (D("62.5"), 8, 3)
    assert result.estimate.e1rm_kg == D("85.2")
    assert result.estimate.confidence == "low"
    assert codes(result)[:2] == ["history_above_range", "e1rm_estimate"]


def test_changed_range_recalibrates_unless_the_last_session_fits_it() -> None:
    sets = weekly(("80", [9, 9, 8]), ("80", [9, 9, 9]))
    changed = recommend(sets, rep_range=RepRange(10, 12, RangeSource.USER), previous_range=(8, 10))
    assert changed.action == Action.RECALIBRATE
    # e1RM 103.43 from 80 x 9; the load for 12 repetitions is 72.84, so 72.5.
    assert target_tuple(changed) == (D("72.5"), 10, 3)
    assert changed.reasons[0].values == {
        "previous_low": 8,
        "previous_high": 10,
        "low": 10,
        "high": 12,
    }
    fits = recommend(sets, rep_range=RepRange(9, 12, RangeSource.USER), previous_range=(8, 10))
    assert fits.action == Action.INCREASE_REPS


def saved_range(low: int, high: int, on: date, *known: str) -> SavedRange:
    return SavedRange(bounds=(low, high), generated_on=on, input_workout_ids=frozenset(known))


def test_the_range_of_a_session_comes_from_the_target_saved_before_it() -> None:
    sets = weekly(("80", [9, 9, 8]), ("80", [9, 9, 9]))
    first, last = START, START + timedelta(weeks=1)
    known = sets[-1].workout_id
    wide = RepRange(10, 12, RangeSource.USER)
    old, new = saved_range(8, 10, first), saved_range(10, 12, last, known)

    def found(*saved: SavedRange):
        result = recommend(sets, rep_range=wide, saved_ranges=saved)
        return result.action, target_tuple(result)

    again = (Action.RECALIBRATE, (D("72.5"), 10, 3))
    assert found(old) == again
    # Saving the new range after the session changes nothing until the exercise is trained.
    assert found(old, new) == found(old, new, new) == again
    # Without a target from before the session, the first one after it tells the range.
    late = saved_range(8, 10, last, known)
    assert found(late) == found(late, new) == again
    # A target that was saved on the day of the session, before it was logged, is an earlier one.
    assert found(old, saved_range(10, 12, last)) == found() == found(new)
    assert found()[0] == Action.DECREASE_LOAD


def test_recalibration_without_an_estimate_is_insufficient_data() -> None:
    key = group(LoadingConvention.ADDED)
    result = recommend(weekly(("10", [4, 4, 4]), ("10", [4, 4, 4]), key=key), key=key)
    assert result.action == Action.INSUFFICIENT_DATA
    assert result.reasons[-1].values == {"why": "no_body_mass"}


# Above the range (DECISIONS 109)


def dumbbell(*parts, **options):
    return recommend(
        weekly(*parts), exercise=ExerciseProfile(equipment_type=EquipmentType.DUMBBELL), **options
    )


@pytest.mark.parametrize("many", [10, 11, 12, 13, 14, 15, 16, 25])
def test_more_repetitions_than_the_range_has_never_give_less(many: int) -> None:
    # 12 kg x 13 was worked out again to 12.9 kg, so to 12. From 16 on there was no target at all.
    found = dumbbell(("12", [9, 9, 9]), ("12", [many] * 3))
    assert found.action in (Action.INCREASE_LOAD, Action.RECALIBRATE)
    assert target_tuple(found) == (D(14), 8, 3)


def test_an_estimate_that_gives_more_stays() -> None:
    # e1RM 94.1; the load for 10 repetitions is 70.6.
    found = recommend(weekly(("60", [10, 10, 10]), ("60", [15, 15, 15])))
    assert (found.action, target_tuple(found)) == (Action.RECALIBRATE, (D(70), 8, 3))
    assert found.estimate is not None and "top_reached" not in codes(found)


def test_the_usual_rule_above_the_range_says_only_its_own_reasons() -> None:
    found = dumbbell(("12", [9, 9, 9]), ("12", [13, 13, 13]))
    assert codes(found) == ["top_reached", "next_load", "large_step", "sets_typical"]
    assert found.estimate is None and found.body_mass is None
    assert found.reasons[2].values == {"share": D("0.17")}


def test_above_the_range_the_exceptions_of_the_top_apply() -> None:
    def last(repetitions: list[int], *, days: int = 7, before: str = "12", **options):
        sets = weekly((before, [9, 9, 9]))
        sets += session(START + timedelta(weeks=1), "12", repetitions, **options)
        found = recommend(
            sets, days=days, exercise=ExerciseProfile(equipment_type=EquipmentType.DUMBBELL)
        )
        return found.action, target_tuple(found)

    for many in ([10, 10, 10], [13, 13, 13], [18, 18, 18]):
        # A low RIR holds once, discomfort holds, a gap allows no rise, a break starts lower.
        assert last(many, rir=["1"] * 3) == (Action.HOLD_EFFORT, (D(12), 10, 3))
        assert last(many, rir=["2"] * 3) == (Action.INCREASE_LOAD, (D(14), 8, 3))
        assert last(many, discomfort=2) == (Action.HOLD_DISCOMFORT, (D(12), many[0], 3))
        assert last(many, days=20) == (Action.HOLD_AFTER_GAP, (D(12), 10, 3))
        assert last(many, days=40) == (Action.RECALIBRATE_BREAK, (D(10), 8, 3))


def test_a_low_rir_above_the_range_holds_the_step_but_not_the_estimate() -> None:
    def last(load: str, many: int) -> tuple:
        sets = weekly((load, [9, 9, 9]))
        sets += session(START + timedelta(weeks=1), load, [many] * 3, rir=["0"] * 3)
        found = recommend(sets)
        return found.action, target_tuple(found)

    # 60 kg x 11 allows 61.9 kg for 10 repetitions, so 60: only the step of the top would rise.
    assert last("60", 11) == (Action.HOLD_EFFORT, (D(60), 10, 3))
    # 60 kg x 12 allows 63.9 kg. The estimate counts no repetition as left, so it holds at RIR 0 too.
    assert last("60", 12) == (Action.RECALIBRATE, (D("62.5"), 8, 3))
    # Above 15 repetitions there is no estimate.
    assert last("60", 16) == (Action.HOLD_EFFORT, (D(60), 10, 3))


def test_a_rise_that_a_gap_holds_keeps_the_repetitions_of_the_top() -> None:
    sets = weekly(("60", [10, 10, 10]), ("60", [15, 15, 15]))
    found = recommend(sets, days=20)
    assert (found.action, target_tuple(found)) == (Action.RECALIBRATE, (D(60), 10, 3))
    assert "large_step" not in codes(dumbbell(("12", [9, 9, 9]), ("12", [10, 10, 10]), days=20))


def test_one_weak_set_among_many_repetitions_adds_repetitions() -> None:
    # Capped at the top these are 10, 10 and 9, which would aim for 10.
    found = dumbbell(("12", [9, 9, 9]), ("12", [13, 13, 9]))
    assert (found.action, target_tuple(found)) == (Action.INCREASE_REPS, (D(12), 10, 3))


def test_a_large_step_is_named_from_a_tenth_on() -> None:
    top = [10, 10, 10]
    # 10 to 12 kg is a fifth, 30 to 32 kg is less than a tenth.
    assert "large_step" in codes(dumbbell(("10", top), ("10", top)))
    assert "large_step" not in codes(dumbbell(("30", top), ("30", top)))


def test_a_result_above_the_range_gives_at_least_what_its_top_gives() -> None:
    """Random histories, with everything above the top cut off and without."""
    rng = random.Random(109)
    rises = 0
    for _ in range(3000):
        low = rng.randint(3, 12)
        high = low + rng.randint(0, 5)
        load = rng.choice(["6", "12", "22", "40"])
        before = [rng.randint(max(1, low - 3), high + 4) for _ in range(3)]
        last = [rng.randint(max(1, low - 2), high + 8) for _ in range(3)]
        if min(last) < low:
            # A set of more than 15 has no estimate, so beside a weak one it is left out.
            last = [min(count, 15) for count in last]
        options = {
            "days": rng.choice([3, 7, 7, 20, 40]),
            "rep_range": RepRange(low, high, RangeSource.USER),
            "exercise": ExerciseProfile(equipment_type=rng.choice([EquipmentType.DUMBBELL, None])),
            "previous_range": rng.choice([None, None, (low + 2, high + 2), (low - 1, high - 1)]),
            "config": rng.choice([CONFIG, LIMITED]),
        }
        rir = rng.choice([None, None, ["0"] * 3, ["2"] * 3])

        def found(counts: list[int], *, rir=rir, load=load, before=before, options=options):
            sets = weekly((load, before))
            sets += session(START + timedelta(weeks=1), load, counts, rir=rir)
            return recommend(sets, **options)

        full, cut = found(last), found([min(count, high) for count in last])
        case = (low, high, load, before, last, rir, options)
        if cut.target is None:
            continue
        assert full.target is not None, case
        more, less = full.target, cut.target
        assert more.load_kg >= less.load_kg, case
        if more.load_kg == less.load_kg:
            assert more.target_reps >= less.target_reps, case
        rises += more.load_kg > less.load_kg
    assert rises > 100


LIMITED = replace(CONFIG, version="ast-progression-test", recalibration_max_rise=D("0.05"))


def test_a_recalibrated_load_can_rise_by_a_limited_share_at_a_time() -> None:
    sets = weekly(("100", [8, 8, 8]), ("100", [8, 8, 8]))
    heavy = RepRange(3, 6, RangeSource.EXERCISE_DEFAULT)
    # e1RM 125.4; the load for 5 repetitions is 109.4.
    assert target_tuple(recommend(sets, rep_range=heavy)) == (D("107.5"), 3, 3)
    for previous in (None, (5, 8)):
        found = recommend(sets, rep_range=heavy, previous_range=previous, config=LIMITED)
        assert (found.action, target_tuple(found)) == (Action.RECALIBRATE, (D(105), 3, 3))
        assert codes(found)[1:] == ["e1rm_estimate", "rise_limited"]
        assert found.reasons[-1].values == {"load_kg": D(105), "share": D("0.05")}
    # A load that rises less than that, or falls, is the same as without the limit.
    near = weekly(("60", [12, 12, 12]), ("60", [12, 12, 12]))
    assert target_tuple(recommend(near, config=LIMITED)) == (D("62.5"), 8, 3)
    lighter = {"rep_range": RepRange(10, 12, RangeSource.USER), "previous_range": (8, 10)}
    sets = weekly(("80", [9, 9, 8]), ("80", [9, 9, 9]))
    found = recommend(sets, config=LIMITED, **lighter)
    assert target_tuple(found) == target_tuple(recommend(sets, **lighter)) == (D("72.5"), 10, 3)
    assert "rise_limited" not in codes(found)


def test_a_limited_rise_is_at_least_one_step() -> None:
    sets = weekly(("20", [15, 15, 15]), ("20", [15, 15, 15]))
    five = RepRange(5, 8, RangeSource.EXERCISE_DEFAULT)
    assert recommend(sets, rep_range=five).target.load_kg == D(25)
    # 5% more is 21 kg, which is less than the next load.
    found = recommend(sets, rep_range=five, config=LIMITED)
    assert found.target.load_kg == D("22.5") and codes(found)[-1] == "rise_limited"


@pytest.mark.parametrize(
    ("convention", "recorded", "free", "limited"),
    [
        # 80 kg of body mass: 90 kg becomes 94.5 kg and not 105, 60 kg becomes 63 and not 70.
        (LoadingConvention.ADDED, "10", D(25), D("12.5")),
        (LoadingConvention.ASSISTANCE, "20", D(10), D("17.5")),
    ],
)
def test_the_limit_of_a_rise_counts_the_body_mass(
    convention: LoadingConvention, recorded: str, free: D, limited: D
) -> None:
    key = group(convention)
    sets = weekly((recorded, [12, 12, 12]), (recorded, [12, 12, 12]), key=key)
    options = {
        "key": key,
        "rep_range": RepRange(5, 8, RangeSource.EXERCISE_DEFAULT),
        "body_mass": mass(),
    }
    assert recommend(sets, **options).target.load_kg == free
    assert recommend(sets, config=LIMITED, **options).target.load_kg == limited


def test_after_a_gap_a_limited_rise_is_no_rise() -> None:
    sets = weekly(("100", [8, 8, 8]), ("100", [8, 8, 8]))
    found = recommend(
        sets,
        days=20,
        rep_range=RepRange(3, 6, RangeSource.EXERCISE_DEFAULT),
        config=LIMITED,
    )
    assert (found.action, found.target.load_kg) == (Action.RECALIBRATE, D(100))
    assert codes(found)[-1] == "capped_at_working_load" and "rise_limited" not in codes(found)


def test_the_limit_of_a_rise_is_a_part_of_the_rules_only_when_it_is_set() -> None:
    assert "recalibration_max_rise" not in CONFIG.payload()
    assert LIMITED.payload()["recalibration_max_rise"] == "0.05"
    for wrong in ("0", "1", "-0.05"):
        with pytest.raises(ValueError, match="largest rise"):
            replace(CONFIG, recalibration_max_rise=D(wrong))


# Warm-ups, sets and ranges


def test_warm_ups_only_for_heavy_barbell_compound_lifts() -> None:
    heavy = recommend(weekly(("97.5", [9, 9, 9]), ("97.5", [10, 10, 10])))
    assert heavy.target.load_kg == D(100)
    assert [(w.load_kg, w.repetitions) for w in heavy.target.warm_ups] == [
        (D(50), 5),
        (D(70), 3),
        (D(85), 1),
    ]
    light = recommend(weekly(("35", [9, 9, 9]), ("35", [10, 10, 10])))
    assert light.target.load_kg == D("37.5")
    assert light.target.warm_ups == ()
    isolation = ExerciseProfile(equipment_type=EquipmentType.BARBELL, mechanics=Mechanics.ISOLATION)
    curl = recommend(weekly(("40", [9, 9, 9]), ("40", [9, 9, 9])), exercise=isolation)
    assert curl.target.warm_ups == ()
    dumbbell = ExerciseProfile(equipment_type=EquipmentType.DUMBBELL, mechanics=Mechanics.COMPOUND)
    press = recommend(weekly(("40", [9, 9, 9]), ("40", [9, 9, 9])), exercise=dumbbell)
    assert press.target.warm_ups == ()


def test_set_count_is_the_most_common_recent_count() -> None:
    assert (
        recommend(weekly(("80", [9, 9, 9]), ("80", [9, 9, 9]), ("80", [9, 9, 9, 9]))).target.sets
        == 3
    )
    assert (
        recommend(weekly(("80", [9, 9, 9, 9]), ("80", [9, 9, 9, 9]), ("80", [9, 9, 9]))).target.sets
        == 4
    )
    assert (
        recommend(weekly(("80", [9, 9]), ("80", [9, 9, 9, 9]), ("80", [9, 9, 9]))).target.sets == 3
    )


def test_rep_ranges_from_the_user_the_exercise_or_the_default() -> None:
    assert resolve_rep_range(BARBELL_BENCH_PRESS_ID, {}) == RepRange(
        5, 8, RangeSource.EXERCISE_DEFAULT
    )
    assert resolve_rep_range(BARBELL_BENCH_PRESS_ID, {BARBELL_BENCH_PRESS_ID: (6, 10)}) == RepRange(
        6, 10, RangeSource.USER
    )
    # Back squat and deadlift also default to 5–8 (user decision).
    for exercise_id in (BARBELL_BACK_SQUAT_ID, BARBELL_DEADLIFT_ID):
        assert resolve_rep_range(exercise_id, {}) == RepRange(5, 8, RangeSource.EXERCISE_DEFAULT)
    # Bodyweight abdominals default to 12–20 since v2 (user decision, DECISIONS 069).
    for exercise_id in (CAPTAINS_CHAIR_LEG_RAISE_ID, HANGING_KNEE_RAISE_ID):
        assert resolve_rep_range(exercise_id, {}) == RepRange(12, 20, RangeSource.EXERCISE_DEFAULT)
        assert resolve_rep_range(exercise_id, {exercise_id: (8, 12)}).source == RangeSource.USER
    assert resolve_rep_range("other", {}) == RepRange(8, 10, RangeSource.DEFAULT)
    with pytest.raises(ValueError):
        ProgressionConfig(default_rep_range=(10, 8))


# A next load that is a third heavier or more (v5, DECISIONS 113)


def stack(*loads: str) -> DeviceProfile:
    return DeviceProfile(
        equipment_type=EquipmentType.MACHINE, available_loads_kg=tuple(D(load) for load in loads)
    )


def light(*parts, loads: tuple[str, ...] = ("5", "10", "15", "20"), **options):
    """An isolation exercise on a stack with few plates."""
    return recommend(weekly(*parts), device=stack(*loads), exercise=ExerciseProfile(), **options)


@pytest.mark.parametrize(
    ("loads", "low_high", "needed", "estimated"),
    [
        # Half as much again: 15 kg x 8 is as hard as 10 kg x 20 (18.81 and 18.92 kg at once).
        (("10", "15"), (8, 10), 20, True),
        # Exactly a third: 20 kg x 8 (25.08) is less than 15 kg x 17 (25.25), more than x 16 (24.36).
        (("15", "20"), (8, 10), 17, True),
        (("10", "15"), (3, 5), 16, True),
        # Twice as much: no number of repetitions up to 20 is enough, so 20 end the wait.
        (("10", "20"), (8, 10), 20, False),
        # 6 kg x 10 are exactly 8 kg for one repetition, and not a rounding error less.
        (("6", "8"), (1, 9), 10, True),
    ],
)
def test_a_far_step_waits_for_the_repetitions_that_the_estimate_needs(
    loads: tuple[str, str], low_high: tuple[int, int], needed: int, estimated: bool
) -> None:
    low, high = low_high
    options = {"loads": loads, "rep_range": RepRange(low, high)}
    for weakest in range(high, needed):
        # The weakest set decides, however many the others have.
        found = light((loads[0], [high] * 3), (loads[0], [20, 20, weakest]), **options)
        if found.action == Action.RECALIBRATE:
            # Only far above the range, where the middle set allows the next load for two
            # repetitions more than the lower end needs.
            assert found.target.load_kg == D(loads[1])
            assert found.estimate.load_kg >= D(loads[1]) and needed < 20
            continue
        assert (found.action, target_tuple(found)) == (
            Action.INCREASE_REPS,
            (D(loads[0]), weakest + 1, 3),
        )
        assert codes(found) == ["top_reached", "next_load_far", "add_reps", "sets_typical"]
        said = found.reasons[1].values
        assert (said["load_kg"], said["low"]) == (D(loads[1]), low)
        assert (said["repetitions"], said["estimated"]) == (needed, estimated)
        assert (found.target.rep_low, found.target.rep_high) == low_high
    found = light((loads[0], [high] * 3), (loads[0], [needed] * 3), **options)
    assert (found.action, target_tuple(found)) == (Action.INCREASE_LOAD, (D(loads[1]), low, 3))
    assert "large_step" in codes(found)


def test_a_smaller_step_than_a_third_works_as_before() -> None:
    top = [10, 10, 10]
    # 20 to 26.5 kg is 32.5%, 7.5 to 10 kg is a third, 30 to 40 kg too.
    for low, high, far in (("20", "26.5", False), ("7.5", "10", True), ("30", "40", True)):
        found = light((low, top), (low, top), loads=(low, high))
        assert ("next_load_far" in codes(found)) == far
        assert target_tuple(found) == ((D(low), 11, 3) if far else (D(high), 8, 3))


def test_the_load_rises_when_the_page_said_and_never_later_than_at_20() -> None:
    """A person who does one repetition more every week, with ranges and loads of every kind."""
    rng = random.Random(113)
    waited = 0
    for _ in range(300):
        low = rng.randint(3, 15)
        high = low + rng.randint(1, 5)
        first, second = (D("2.5") * step for step in sorted(rng.sample(range(1, 17), 2)))
        history = [(str(first), [high] * 3), (str(first), [high] * 3)]
        said: set[object] = set()
        for repetitions in range(high, 22):
            history[-1] = (str(first), [repetitions] * 3)
            found = light(*history, loads=(str(first), str(second)), rep_range=RepRange(low, high))
            if found.target.load_kg > first:
                break
            waited += 1
            [far] = [item.values for item in found.reasons if item.code == "next_load_far"]
            assert far["repetitions"] > repetitions == found.target.target_reps - 1
            said.add(far["repetitions"])
        assert repetitions <= max(20, high)
        assert said in (set(), {repetitions})
        assert not said or second * 3 >= first * 4
    assert waited > 300


def test_the_load_rises_when_the_page_said_also_after_one_session_and_a_gap() -> None:
    """The promise of the page, kept by a line of a plan with one session and over a gap."""
    rng = random.Random(115)
    seen = 0
    for _ in range(400):
        low = rng.randint(1, 15)
        high = low + rng.randint(0, 5)
        first, second = (D("2.5") * step for step in sorted(rng.sample(range(1, 17), 2)))
        options = {"loads": (str(first), str(second)), "rep_range": RepRange(low, high)}

        def after(*reps: int, _first=str(first), _options=options, **more):
            return light(*((_first, [n] * 3) for n in reps), from_first=True, **_options, **more)

        waits = [item for item in after(high, high).reasons if item.code == "next_load_far"]
        if not waits:
            continue
        seen += 1
        needed = waits[0].values["repetitions"]
        for reps in ((needed,), (high, needed), (needed - 1, needed)):
            assert after(*reps).target.load_kg == second
            # Held after a gap, the load asks for the same again, and then it rises.
            held = after(*reps, days=20)
            assert (held.target.load_kg, held.target.target_reps) == (first, needed)
        # On the way the gap costs nothing either.
        if needed - 1 >= high:
            assert after(high, needed - 1, days=20).target.target_reps == needed - 1
    assert seen > 100


def test_a_low_rir_does_not_hold_a_step_that_the_page_has_promised() -> None:
    def last(*before: tuple[str, list[int]]) -> tuple:
        sets = weekly(*before, ("10", [20] * 3), rir=["1"] * 3)
        found = recommend(sets, device=stack("10", "15"), exercise=ExerciseProfile())
        return found.action, *target_tuple(found)[:2]

    # A session with another load in between, as the heavy day from before a plan.
    assert last(("10", [19] * 3), ("15", [3] * 3)) == (Action.INCREASE_LOAD, 15, 8)
    # Without a promise it is held once, with the same repetitions and not back at the top.
    assert last(("10", [9] * 3), ("15", [3] * 3)) == (Action.HOLD_EFFORT, 10, 20)


def test_a_far_step_waits_before_the_rir_and_not_after_it() -> None:
    top = [10, 10, 10]

    def hard(before: list[int], last: list[int]) -> Action:
        sets = weekly(("10", before), ("10", last), rir=["0"] * 3)
        return recommend(sets, device=stack("10", "15"), exercise=ExerciseProfile()).action

    # The load would not rise anyway, so there is nothing to hold.
    assert hard(top, top) == Action.INCREASE_REPS
    # The wait is over. The session before was at the top too, so the RIR holds nothing.
    assert hard([19] * 3, [20] * 3) == Action.INCREASE_LOAD
    # The first session at the top is held once, as with every step.
    assert hard([9] * 3, [20] * 3) == Action.HOLD_EFFORT


def test_a_far_step_changes_nothing_about_discomfort_a_gap_and_a_break() -> None:
    def last(repetitions: int, days: int = 7, **options):
        sets = weekly(("10", [10, 10, 10]))
        sets += session(START + timedelta(weeks=1), "10", [repetitions] * 3, **options)
        return recommend(sets, days=days, device=stack("5", "10", "15"), exercise=ExerciseProfile())

    for many in (10, 12, 14):
        found = last(many, discomfort=2)
        assert (found.action, target_tuple(found)) == (Action.HOLD_DISCOMFORT, (D(10), many, 3))
        # After a gap the repetitions stay as they are, and the page still says when the load rises.
        found = last(many, days=20)
        assert (found.action, target_tuple(found)) == (Action.HOLD_AFTER_GAP, (D(10), many, 3))
        assert "next_load_far" in codes(found) and "add_reps" not in codes(found)
        found = last(many, days=40)
        assert (found.action, target_tuple(found)) == (Action.RECALIBRATE_BREAK, (D(5), 8, 3))


def test_a_far_step_counts_the_body_mass_and_needs_a_known_weight() -> None:
    top = [10, 10, 10]

    def found(convention: LoadingConvention, load: str, *loads: str, **options):
        key = group(convention)
        sets = weekly((load, top), (load, top), key=key)
        return recommend(
            sets, key=key, device=stack(load, *loads), exercise=ExerciseProfile(), **options
        )

    added, per_side = LoadingConvention.ADDED, LoadingConvention.PER_SIDE
    # 80 kg and 5 or 20 kg added: 18% more. With 40 kg added it is 41%.
    assert found(added, "5", "20", body_mass=mass()).target.load_kg == D(20)
    heavy = found(added, "5", "40", body_mass=mass())
    assert target_tuple(heavy) == (D(5), 11, 3)
    assert heavy.reasons[1].values["share"] == D("0.41")
    # Without a body mass nobody knows how much more it is, so the load rises as before.
    assert found(added, "5", "40").target.load_kg == D(40)
    # The same for a load per side: the bar or the sled is not in it.
    assert found(per_side, "5", "10").target.load_kg == D(10)
    assert found(LoadingConvention.PER_HAND, "5", "10").target.load_kg == D(5)


def test_a_first_result_above_15_repetitions_waits_too() -> None:
    # Without an estimate the rule for the second session decides by the top of the range.
    options = {"device": stack("10", "15"), "exercise": ExerciseProfile(), "from_first": True}
    found = recommend(weekly(("10", [16, 16, 17])), **options)
    assert (found.action, target_tuple(found)) == (Action.INCREASE_REPS, (D(10), 17, 3))
    assert [item.values.get("repetitions") for item in found.reasons][-2:] == [20, None]
    assert recommend(weekly(("10", [20, 20])), **options).target.load_kg == D(15)


@pytest.mark.parametrize("reps", [10, 12, 15])
def test_a_first_result_at_the_top_waits_for_a_far_load_and_says_so(reps: int) -> None:
    options = {"device": stack("5", "10", "15"), "exercise": ExerciseProfile(), "from_first": True}
    found = recommend(weekly(("10", [reps] * 3)), **options)
    assert (found.action, target_tuple(found)) == (Action.INCREASE_REPS, (D(10), reps + 1, 3))
    assert codes(found) == ["first_result", "top_reached", "next_load_far", "add_reps"]
    # As after two sessions, in a gap too.
    twice = recommend(weekly(*[("10", [reps] * 3)] * 2), **options)
    assert target_tuple(twice) == target_tuple(found)
    held = recommend(weekly(("10", [reps] * 3)), days=20, **options)
    assert (held.action, target_tuple(held)) == (Action.HOLD_AFTER_GAP, (D(10), reps, 3))


@pytest.mark.parametrize(("load", "needed"), [("7", 19), ("9", 18), ("4.5", 20)])
def test_no_load_closer_than_a_step_comes_while_a_far_one_waits(load: str, needed: int) -> None:
    """7 kg beside a grid of 2.5 kg: 7.5 kg is no step of its own, and the page said 19."""
    options = {"exercise": ExerciseProfile(equipment_type=EquipmentType.CABLE)}
    for reps in range(10, needed):
        for sets in (weekly(*[(load, [reps] * 3)] * 2), weekly((load, [reps] * 3))):
            found = recommend(sets, from_first=True, **options)
            assert target_tuple(found) == (D(load), reps + 1, 3)
            [far] = [item.values for item in found.reasons if item.code == "next_load_far"]
            assert far["repetitions"] == needed
    found = recommend(weekly(*[(load, [needed] * 3)] * 2), **options)
    assert found.action == Action.INCREASE_LOAD and found.target.load_kg == far["load_kg"]


def test_the_lightest_load_of_a_list_is_no_step_that_the_estimate_allows() -> None:
    """3 kg beside a list from 5 kg on: an estimate of 3.5 kg is below the whole list."""
    options = {"device": stack("5", "10", "15"), "exercise": ExerciseProfile(), "from_first": True}
    for reps in range(10, 20):
        for sets in (weekly(("3", [9] * 3), ("3", [reps] * 3)), weekly(("3", [reps] * 3))):
            assert target_tuple(recommend(sets, **options)) == (D(3), reps + 1, 3)
    assert recommend(weekly(*[("3", [20] * 3)] * 2), **options).target.load_kg == D(5)


@pytest.mark.parametrize(
    ("done", "options", "expected"),
    [
        # 5 kg x 9 allow 4.9 kg for ten repetitions, and a better result is no reason for less.
        ([[9] * 3], {"from_first": True}, (5, 10)),
        ([[12] * 3], {"from_first": True}, (5, 13)),
        ([[5] * 3], {"from_first": True}, (5, 8)),
        ([[12] * 3, [12] * 3, [4] * 3, [4] * 3], {}, (5, 8)),
        ([[8] * 3, [9, 9, 7]], {"previous_range": (5, 8)}, (5, 8)),
    ],
)
def test_a_load_below_the_whole_list_never_rises_by_an_estimate_below_it(
    done: list[list[int]], options: dict, expected: tuple[int, int]
) -> None:
    sets = weekly(*[("5", reps) for reps in done])
    found = recommend(
        sets,
        device=stack("10", "15", "20"),
        exercise=ExerciseProfile(),
        rep_range=RepRange(8, 12),
        **options,
    )
    assert target_tuple(found) == (*expected, 3)
    assert "below_smallest_available" not in codes(found)


def test_the_lightest_load_of_a_list_still_replaces_a_heavier_one() -> None:
    # 11 kg x 4 allow about 9 kg: nothing that light is there, and 10 kg are lighter than 11 kg.
    sets = weekly(("11", [4] * 3), ("11", [4] * 3))
    found = recommend(
        sets, device=stack("10", "15"), exercise=ExerciseProfile(), rep_range=RepRange(8, 12)
    )
    assert target_tuple(found) == (10, 8, 3) and "below_smallest_available" in codes(found)


def test_a_low_rir_holds_a_large_step_that_never_waited() -> None:
    # The range itself ends at 20, so no page has promised the step from 5 to 10 kg.
    sets = weekly(("5", [20] * 3), ("10", [5] * 3), ("5", [20] * 3), rir=["1"] * 3)
    found = recommend(
        sets, device=stack("5", "10"), exercise=ExerciseProfile(), rep_range=RepRange(8, 20)
    )
    assert (found.action, target_tuple(found)) == (Action.HOLD_EFFORT, (D(5), 20, 3))


def test_without_a_heavier_load_a_gap_says_what_it_said_before() -> None:
    # The heaviest plate, and no estimate above 15 repetitions: nothing waits for a next load.
    options = {"device": stack("5", "10"), "exercise": ExerciseProfile(), "from_first": True}
    found = recommend(weekly(("10", [18, 18, 17])), days=20, **options)
    assert (found.action, target_tuple(found)) == (Action.HOLD_AFTER_GAP, (D(10), 10, 3))
    assert codes(found) == ["break_days", "first_result", "no_estimate", "add_reps"]


@pytest.mark.parametrize(
    ("load", "reps", "bounds", "expected"),
    [
        # The estimate alone gives 75 and 77.5 kg for these.
        ("80", [8, 8, 8], (8, 12), (80, 9)),
        ("80", [9, 9, 9], (8, 12), (80, 10)),
        ("80", [12, 9, 8], (8, 12), (80, 9)),
        # At the top of a narrow range too: 100 kg x 5 allow 95 kg for 7.
        ("100", [5, 5, 5], (5, 5), (100, 5)),
        # The estimate gives the same load, or a hair more. A better result never has a lower aim.
        ("80", [10, 10, 10], (8, 12), (80, 11)),
        ("40", [11, 11, 11], (8, 12), (40, 12)),
        ("80", [10, 10, 10], (8, 10), (80, 10)),
        # From here on it gives more.
        ("80", [11, 11, 11], (8, 12), (D("82.5"), 8)),
        # One set below the range: as before, by the middle one.
        ("80", [9, 9, 7], (8, 12), (D("77.5"), 8)),
        ("80", [6, 6, 5], (8, 12), (70, 8)),
        # Far above the range, where only the weak set has an estimate.
        ("80", [18, 18, 5], (8, 12), (80, 8)),
    ],
)
def test_a_first_result_in_the_range_never_lowers_the_load(load, reps, bounds, expected) -> None:
    options = {"rep_range": RepRange(*bounds), "from_first": True}
    found = recommend(weekly((load, reps)), **options)
    assert target_tuple(found) == (*expected, 3)
    held = found.action == Action.INCREASE_REPS
    assert codes(found) == ["first_result", "add_reps" if held else "e1rm_estimate"]
    assert (found.estimate is None) == held
    # Assistance: more of it is the easier load.
    if held:
        helped = group(LoadingConvention.ASSISTANCE)
        sets = weekly(("20", reps), key=helped)
        found = recommend(sets, key=helped, body_mass=mass(), exercise=ExerciseProfile(), **options)
        assert target_tuple(found) == (20, expected[1], 3)


def test_a_load_that_is_exactly_the_estimate_is_not_rounded_down_by_a_step() -> None:
    """80 kg x 10 are 80 kg for 10 repetitions, whatever rest the divisions leave."""
    grid = DeviceProfile(equipment_type=EquipmentType.BARBELL, load_increment_kg=D("0.5"))
    for low in range(1, 14):
        bounds = RepRange(low, low + 4)
        for half_kilos in range(5, 500, 3):
            load, reps = D(half_kilos) / 2, [low + 2] * 3
            first = recommend(
                weekly((str(load), reps)), device=grid, rep_range=bounds, from_first=True
            )
            assert (first.action, first.target.load_kg) == (Action.INCREASE_REPS, load)
    # Also where V0.3 works the load out after a change of the range.
    sets = weekly(("80", [10, 10, 7]), ("80", [10, 10, 7]))
    changed = recommend(sets, rep_range=RepRange(8, 12), previous_range=(5, 7))
    assert (changed.action, target_tuple(changed)) == (Action.RECALIBRATE, (D(80), 8, 3))


def test_after_nothing_but_zeros_the_reason_says_so() -> None:
    def why(*sessions_of_reps: list[int], **options) -> object:
        found = recommend(weekly(*(("80", reps) for reps in sessions_of_reps)), **options)
        return next(item.values["why"] for item in found.reasons if item.code == "no_estimate")

    # One session, or a second one with a repetition somewhere before it. Two of zeros: see below.
    changed = {"previous_range": (5, 7)}
    assert why([8, 8, 8], [0, 0], **changed) == "no_repetitions"
    assert why([0, 0, 0], from_first=True) == "no_repetitions"
    assert why([0, 0, 0], [0, 0], days=40) == "no_repetitions"
    # One set with too many is a reason of its own, also beside a zero.
    assert why([16, 16, 16], from_first=True) == "above_estimation_range"
    assert why([0, 0, 16], from_first=True) == "above_estimation_range"
    # Added weight without a body mass: with zeros the repetitions are what is missing.
    added = group(LoadingConvention.ADDED)
    for reps, expected in ((0, "no_repetitions"), (9, "no_body_mass")):
        found = recommend(
            weekly(("10", [reps] * 3), key=added),
            key=added,
            exercise=ExerciseProfile(),
            from_first=True,
        )
        assert found.reasons[1].values["why"] == expected


def test_later_sessions_of_another_range_only_tell_a_discomfort() -> None:
    heavy, day = ("80", [5, 5, 5]), START + timedelta(weeks=2)
    sets = weekly(("60", [9, 9, 9]), ("60", [10, 9, 9])) + session(day, *heavy)
    options = {"start_from": f"w-{(START + timedelta(weeks=1)).isoformat()}-None-total"}
    found = recommend(sets, **options)
    assert (found.action, target_tuple(found)) == (Action.INCREASE_REPS, (D(60), 10, 3))
    assert [item.workout_id for item in found.passed_over] == [sets[-1].workout_id]
    assert sets[-1].workout_id not in {item.workout_id for item in found.sessions}
    # A break counts from the last day with the exercise, in whatever range: 28 days, then 29.
    assert recommend(sets, days=28, **options).action == Action.HOLD_AFTER_GAP
    assert recommend(sets, days=29, **options).action == Action.RECALIBRATE_BREAK
    hurt = sets[:-3] + session(day, *heavy, discomfort=3)
    assert recommend(hurt, **options).action == Action.HOLD_DISCOMFORT
    # Only the newest one: an old discomfort says nothing after a session without one.
    old = [replace(item, discomfort=3) for item in sets[3:6]]
    assert recommend(sets[:3] + old, **options).action == Action.HOLD_DISCOMFORT
    assert recommend(sets[:3] + old + sets[6:], **options).action == Action.INCREASE_REPS


def test_the_days_of_another_line_divide_a_break_and_nothing_else() -> None:
    sets = weekly(("60", [9, 9, 9]), ("60", [10, 9, 9]))
    last = last_day(sets)
    light = {"as_of": last + timedelta(days=40), "rep_range": RANGE, "exercise": BARBELL}

    def found(*others: list[SetObservation]):
        sets_of_others = [item for entry in others for item in entry]
        return recommend_next(group(), sets, elsewhere=sets_of_others, **light)

    def days(recommendation) -> object:
        return next((i.values["days"] for i in recommendation.reasons if i.code == "break_days"), 0)

    alone = found()
    assert (alone.action, days(alone)) == (Action.RECALIBRATE_BREAK, 40)
    heavy = ("80", [3, 3, 3])

    def trained(*after: int, **more):
        return found(*(session(last + timedelta(days=day), *heavy, **more) for day in after))

    regular = trained(10, 20, 30, 37)
    assert (regular.action, target_tuple(regular)) == (Action.INCREASE_REPS, (D(60), 10, 3))
    # Nothing else is read from them, also no discomfort.
    assert regular == trained(10, 20, 30, 37, discomfort=4)
    assert regular.sessions == alone.sessions and regular.rhythm == alone.rhythm
    # The longest time without the exercise counts, wherever it lies.
    for after, off, action in (
        ((13, 26), 0, Action.INCREASE_REPS),
        ((14, 25), 15, Action.HOLD_AFTER_GAP),
        ((12,), 28, Action.HOLD_AFTER_GAP),
        ((11,), 29, Action.RECALIBRATE_BREAK),
        # Five weeks off, and then one or two days in other ranges: this line still starts lighter.
        ((35,), 35, Action.RECALIBRATE_BREAK),
        ((35, 38), 35, Action.RECALIBRATE_BREAK),
        # From the third day on the exercise is back, and the time off is over.
        ((35, 37, 39), 0, Action.INCREASE_REPS),
    ):
        assert (days(trained(*after)), trained(*after).action) == (off, action)
    # A plan whose round has the exercise on four days needs four.
    entry = [session(last + timedelta(days=day), *heavy) for day in (34, 35, 37, 39)]
    for much, off in ((entry[1:], 35), (entry, 0)):
        sets_of_others = [item for each in much for item in each]
        assert (
            days(recommend_next(group(), sets, elsewhere=sets_of_others, back_after=4, **light))
            == off
        )
    # Lighter days are none of the three.
    easy = [
        [replace(item, lighter=True) for item in session(last + timedelta(days=day), "50", [9])]
        for day in (35, 37, 39)
    ]
    assert days(found(*easy)) == 35
    # A lighter session divides the time as well, as in one line.
    lighter = [
        replace(item, lighter=True) for item in session(last + timedelta(days=38), "50", [9, 9])
    ]
    assert days(found(lighter)) == 38
    assert days(found(session(last + timedelta(days=20), *heavy), lighter)) == 20
    # Another group is another exercise here.
    dumbbells = session(last + timedelta(days=37), *heavy, key=group(LoadingConvention.PER_HAND))
    assert found(dumbbells) == alone


# Determinism and the snapshot


def test_same_inputs_in_any_order_give_the_same_snapshot() -> None:
    sets = weekly(("80", [9, 9, 9]), ("80", [10, 10, 10]), rir=["2", None, "1.5"])
    expected = snapshot(recommend(sets))
    shuffled = list(sets)
    random.Random(7).shuffle(shuffled)
    assert snapshot(recommend(shuffled)) == expected
    text = json.dumps(expected, sort_keys=True)
    assert json.loads(text) == expected
    assert expected["target"] == {
        "load_kg": "82.5",
        "sets": 3,
        "rep_low": 8,
        "rep_high": 10,
        "target_reps": 8,
        "target_rir": "2",
        "warm_ups": [{"load_kg": "40", "repetitions": 5}, {"load_kg": "57.5", "repetitions": 3}],
    }
    assert expected["version"] == "ast-progression-v6"
    assert len(expected["sessions"]) == 2
    assert expected["loads"]["source"] == "default_grid"


def test_config_payload_hash_is_stable_and_changes_with_a_parameter() -> None:
    assert ProgressionConfig().payload_hash() == CONFIG.payload_hash()
    assert ProgressionConfig(target_rir=D(1)).payload_hash() != CONFIG.payload_hash()
    json.dumps(CONFIG.payload())


# v6: the lightest load of a list, and two sessions of nothing but zeros (DECISIONS 117).


@pytest.mark.parametrize(
    ("load", "loads", "following"),
    [
        ("9", ("10", "15", "20"), "10"),
        ("9.5", ("10", "15", "20"), "10"),
        # Far below the list, on its lightest load and above it: as before.
        ("7.5", ("10", "15", "20"), "10"),
        ("10", ("10", "15", "20"), "15"),
        ("11", ("10", "12", "15"), "15"),
        ("14", ("10", "15", "20"), "20"),
    ],
)
def test_the_lightest_load_of_a_list_is_the_next_one_however_close(
    load: str, loads: tuple[str, ...], following: str
) -> None:
    options = {"device": stack(*loads), "exercise": ExerciseProfile()}
    found = recommend(weekly(*[(load, [20] * 3)] * 2), **options)
    assert (found.action, found.target.load_kg) == (Action.INCREASE_LOAD, D(following))
    step = next((i.values for i in found.reasons if i.code == "next_load"), None)
    # The page names the lightest load only where the smallest step would contradict it.
    close = D(following) - D(load) < 2
    assert step is None or step.get("lightest") == (True if close else None)


def test_the_step_to_the_lightest_load_of_a_list_does_not_wait_any_more() -> None:
    # 9 to 10 kg are 11%. In v5 the next load was 15 kg, two thirds more, and waited for 18.
    options = {"device": stack("10", "15", "20"), "exercise": ExerciseProfile()}
    found = recommend(weekly(*[("9", [10] * 3)] * 2), **options)
    assert (found.action, target_tuple(found)) == (Action.INCREASE_LOAD, (D(10), 8, 3))
    assert codes(found) == ["top_reached", "next_load", "large_step", "sets_typical"]
    # Below the top of the range nothing rises, and the estimate still raises nothing.
    assert target_tuple(recommend(weekly(*[("9", [9] * 3)] * 2), **options)) == (D(9), 10, 3)


def test_only_a_list_has_a_lightest_load_that_comes_closer_than_a_step() -> None:
    config = CONFIG
    grid = DeviceProfile(equipment_type=EquipmentType.CABLE, load_increment_kg=D(10))
    for device, kind in ((grid, EquipmentType.CABLE), (None, EquipmentType.KETTLEBELL)):
        scale = load_scale(
            convention=TOTAL, exercise_type=kind, device=device, history_kg=(), config=config
        )
        lightest = scale.smallest()
        assert harder(scale, lightest - 1, D(2)).load_kg > lightest
    # Less assistance is harder, so its easiest load is the largest one.
    scale = load_scale(
        convention=LoadingConvention.ASSISTANCE,
        exercise_type=EquipmentType.MACHINE,
        device=stack("10", "20", "30"),
        history_kg=(),
        config=config,
    )
    assert [harder(scale, D(load), D(2)).load_kg for load in (31, 30, 11)] == [30, 20, None]


@pytest.mark.parametrize("low", [1, 2, 5, 8])
def test_two_sessions_of_nothing_but_zeros_take_one_step_off(low: int) -> None:
    options = {"rep_range": RepRange(low, low + 3)}
    found = recommend(weekly(("80", [0, 0, 0]), ("80", [0, 0, 0])), **options)
    assert (found.action, target_tuple(found)) == (Action.DECREASE_LOAD, (D("77.5"), low, 3))
    assert codes(found) == ["only_zeros", "sets_typical"]
    assert found.reasons[0].values == {"from_kg": D(80), "to_kg": D("77.5")}
    # Also after another load, with another range before, in a plan, and after a gap.
    zeros = weekly(("82.5", [0, 0, 0]), ("80", [0, 0, 0]))
    for more in ({}, {"previous_range": (12, 15)}, {"from_first": True}, {"days": 20}):
        assert recommend(zeros, **options, **more).target.load_kg == D("77.5")
    assert codes(recommend(zeros, days=20, **options))[:2] == ["break_days", "only_zeros"]


def test_zeros_take_nothing_off_in_every_other_case() -> None:
    def action(*specs: tuple[str, list[int]], **options) -> Action:
        found = recommend(weekly(*specs, **options))
        assert "only_zeros" not in codes(found)
        return found.action

    zeros = ("80", [0, 0, 0])
    assert action(zeros) == Action.INSUFFICIENT_DATA
    assert action(("80", [8, 8, 8]), zeros) == Action.HOLD_SINGLE_WEAKER
    assert action(zeros, ("80", [1, 0, 0])) == Action.RECALIBRATE
    assert action(zeros, zeros, discomfort=3) == Action.HOLD_DISCOMFORT
    # A lighter set with repetitions: the session was not nothing but zeros.
    back_off = ((SetType.WORKING, SetStatus.COMPLETED, "60", 8),)
    assert action(zeros, zeros, extra=back_off) == Action.INSUFFICIENT_DATA
    # Sets that nobody judges, such as warm-ups, say nothing.
    warm_up = ((SetType.WARM_UP, SetStatus.COMPLETED, "40", 8),)
    found = recommend(weekly(zeros, zeros, extra=warm_up))
    assert found.action == Action.DECREASE_LOAD
    assert recommend(weekly(zeros, zeros), days=40).action == Action.RECALIBRATE_BREAK


@pytest.mark.parametrize(
    ("load", "loads", "expected"),
    [
        ("15", ("5", "10", "15"), "10"),
        # 10 kg are there, although 11 kg are less than one smallest step above them.
        ("11", ("10", "15"), "10"),
        ("10", ("10", "15"), None),
        ("9", ("10", "15"), None),
    ],
)
def test_after_zeros_the_page_says_when_nothing_lighter_is_there(
    load: str, loads: tuple[str, ...], expected: str | None
) -> None:
    sets = weekly(*[(load, [0, 0])] * 2)
    found = recommend(sets, device=stack(*loads), exercise=ExerciseProfile())
    lighter = D(expected) if expected else None
    assert found.action == (Action.DECREASE_LOAD if lighter else Action.HOLD_DECLINE)
    assert found.target.load_kg == (lighter or D(load))
    assert found.reasons[0].values == {"from_kg": D(load), "to_kg": lighter}


def test_zeros_with_added_weight_assistance_and_body_weight() -> None:
    def after(convention: LoadingConvention, load: str | None) -> tuple:
        key = group(convention)
        found = recommend(
            weekly(*[(load, [0, 0, 0])] * 2, key=key), key=key, exercise=ExerciseProfile()
        )
        assert codes(found)[0] == "only_zeros"
        return found.action, found.target.load_kg

    # No body mass is needed for one step, and added weight ends at none.
    assert after(LoadingConvention.ADDED, "1") == (Action.DECREASE_LOAD, D(0))
    assert after(LoadingConvention.ADDED, "0") == (Action.HOLD_DECLINE, D(0))
    assert after(LoadingConvention.ASSISTANCE, "20") == (Action.DECREASE_LOAD, D("22.5"))
    assert after(LoadingConvention.BODYWEIGHT, None) == (Action.HOLD_DECLINE, None)
