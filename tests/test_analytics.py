"""Pure analytics: estimation, comparability, body mass, records and windows (synthetic data)."""

import ast
import sys
from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path

import ast_app.analytics as analytics_package
import pytest
from ast_app.analytics import (
    BodyMassMeasurement,
    BodyMassSeries,
    ComparisonKey,
    Confidence,
    Exclusion,
    ModelConfig,
    RecordKind,
    RecordMetric,
    SetObservation,
    analyze,
    brzycki,
    epley,
    estimate_e1rm,
)
from ast_app.analytics.model import DEFAULT_MODEL
from ast_app.domain import Execution, LoadingConvention, SetStatus, SetType

ANALYTICS = Path(analytics_package.__file__).resolve().parent
AS_OF = date(2026, 12, 13)
DAY = date(2026, 11, 20)
CENT = D("0.01")


def key(convention: LoadingConvention = LoadingConvention.TOTAL, equipment: str | None = None):
    return ComparisonKey(
        exercise_id="synthetic-exercise",
        equipment_id=equipment,
        loading_convention=convention,
        execution=Execution.BILATERAL,
    )


def observation(
    set_id: str,
    weight: str | None,
    reps: int,
    rir: str | None = "0",
    *,
    on: date = DAY,
    workout: str = "workout-1",
    group: ComparisonKey | None = None,
    set_type: SetType = SetType.WORKING,
    status: SetStatus = SetStatus.COMPLETED,
    position: int = 0,
) -> SetObservation:
    return SetObservation(
        key=group or key(),
        workout_id=workout,
        set_id=set_id,
        performed_on=on,
        set_type=set_type,
        status=status,
        weight_kg=D(weight) if weight is not None else None,
        repetitions=reps,
        rir=D(rir) if rir is not None else None,
        order=(0, position),
    )


def records_by_metric(group) -> dict:
    return {(r.metric, r.at_weight_kg, r.at_repetitions): r for r in group.records}


def record(group, metric: RecordMetric, *, weight: str | None = None, reps: int | None = None):
    return records_by_metric(group).get((metric, D(weight) if weight else None, reps))


def mass(*entries: tuple[date, str], max_age_days: int = 30) -> BodyMassSeries:
    return BodyMassSeries(
        (BodyMassMeasurement(day, D(value)) for day, value in entries), max_age_days=max_age_days
    )


def test_formulas_return_the_load_at_one_effective_repetition() -> None:
    assert epley(D(100), D(1)) == D(100)
    assert brzycki(D(100), D(1)) == D(100)
    assert epley(D(95), D(8)).quantize(CENT) == D("120.33")
    assert brzycki(D(95), D(8)).quantize(CENT) == D("117.93")
    estimate = estimate_e1rm(D(95), D(8), DEFAULT_MODEL)
    assert estimate is not None
    assert estimate.ensemble_kg.quantize(CENT) == D("119.13")
    assert estimate.model_divergence_kg.quantize(CENT) == D("2.40")
    assert estimate.confidence == Confidence.NORMAL


@pytest.mark.parametrize(
    ("reps", "confidence"),
    [
        ("1", Confidence.NORMAL),
        ("10", Confidence.NORMAL),
        ("10.5", Confidence.LOW),
        ("15", Confidence.LOW),
        ("15.5", None),
        ("16", None),
        ("0.5", None),
    ],
)
def test_effective_repetition_ranges(reps: str, confidence: Confidence | None) -> None:
    estimate = estimate_e1rm(D(50), D(reps), DEFAULT_MODEL)
    assert (estimate.confidence if estimate else None) == confidence


def test_no_estimate_for_non_positive_load() -> None:
    assert estimate_e1rm(D(0), D(5), DEFAULT_MODEL) is None


def test_required_regression_case() -> None:
    """RIR 0: 80×9, 95×8, 100×1 → Weight PR 100 kg, e1RM ≈ 119.13 kg from 95×8, volume 760."""
    analysis = analyze(
        [
            observation("warm", "60", 5, None, set_type=SetType.WARM_UP, position=0),
            observation("s80", "80", 9, position=1),
            observation("s95", "95", 8, position=2),
            observation("s100", "100", 1, position=3),
            observation(
                "fail",
                "105",
                0,
                set_type=SetType.FAILED_ATTEMPT,
                status=SetStatus.FAILED,
                position=4,
            ),
        ],
        as_of=AS_OF,
    )
    [group] = analysis.groups
    weight = record(group, RecordMetric.WEIGHT)
    assert weight.value == D(100) and weight.kind == RecordKind.MEASURED
    assert [h.set_ids for h in weight.holders] == [("s100",)]
    assert record(group, RecordMetric.SINGLE).value == D(100)
    e1rm = record(group, RecordMetric.RAW_E1RM)
    assert e1rm.kind == RecordKind.ESTIMATED
    assert e1rm.value.quantize(CENT) == D("119.13")
    assert e1rm.holders[0].set_ids == ("s95",)
    assert e1rm.holders[0].estimate.effective_repetitions == D(8)
    assert record(group, RecordMetric.RIR_ADJUSTED_E1RM).value.quantize(CENT) == D("119.13")
    assert record(group, RecordMetric.SET_VOLUME).value == D(760)
    assert record(group, RecordMetric.WORKOUT_EXERCISE_VOLUME).value == D(1580)
    assert record(group, RecordMetric.REPS_AT_WEIGHT, weight="80").value == D(9)
    assert record(group, RecordMetric.WEIGHT_AT_REPS, reps=8).value == D(95)
    # No body mass: relative strength is "no data", not zero.
    assert record(group, RecordMetric.RELATIVE_STRENGTH) is None
    assert dict(group.excluded) == {
        Exclusion.WARM_UP: 1,
        Exclusion.FAILED_ATTEMPT: 1,
        Exclusion.NO_BODY_MASS: 3,
    }


def test_missing_rir_gives_raw_but_no_adjusted_estimate() -> None:
    [group] = analyze([observation("a", "95", 8, None)], as_of=AS_OF).groups
    [strength] = group.strength
    assert strength.raw is not None and strength.rir_adjusted is None
    assert record(group, RecordMetric.RAW_E1RM) is not None
    assert record(group, RecordMetric.RIR_ADJUSTED_E1RM) is None
    assert dict(group.excluded)[Exclusion.MISSING_RIR] == 1


def test_half_step_rir_adjusts_effective_repetitions() -> None:
    [group] = analyze([observation("a", "95", 8, "0.5")], as_of=AS_OF).groups
    [strength] = group.strength
    assert strength.raw.effective_repetitions == D(8)
    adjusted = strength.rir_adjusted
    assert adjusted.effective_repetitions == D("8.5")
    assert adjusted.epley_kg.quantize(CENT) == D("121.92")
    assert adjusted.brzycki_kg.quantize(CENT) == D("120.00")
    assert record(group, RecordMetric.RIR_ADJUSTED_E1RM).value.quantize(CENT) == D("120.96")
    assert record(group, RecordMetric.RAW_E1RM).value.quantize(CENT) == D("119.13")


def test_low_confidence_estimates_are_listed_but_not_records() -> None:
    [group] = analyze(
        [observation("high", "70", 12, "0"), observation("edge", "60", 10, "1")], as_of=AS_OF
    ).groups
    raw = {item.observation.set_id: item.raw for item in group.strength}
    assert raw["high"].confidence == Confidence.LOW
    # 10 reps with RIR 1 is 11 effective repetitions: low confidence for the adjusted estimate.
    adjusted = {item.observation.set_id: item.rir_adjusted for item in group.strength}
    assert adjusted["edge"].confidence == Confidence.LOW
    assert record(group, RecordMetric.RAW_E1RM).holders[0].set_ids == ("edge",)
    assert record(group, RecordMetric.RIR_ADJUSTED_E1RM) is None


def test_sets_above_fifteen_repetitions_have_no_estimate() -> None:
    [group] = analyze([observation("long", "40", 16, None)], as_of=AS_OF).groups
    [strength] = group.strength
    assert strength.raw is None
    assert Exclusion.ABOVE_ESTIMATION_RANGE in strength.notes
    assert record(group, RecordMetric.REPS_AT_WEIGHT, weight="40").value == D(16)


def test_equipment_and_conventions_are_never_compared() -> None:
    per_hand = key(LoadingConvention.PER_HAND)
    machine = key(equipment="machine-a")
    analysis = analyze(
        [
            observation("bar", "100", 5),
            observation("db", "40", 8, group=per_hand),
            observation("machine", "150", 5, group=machine),
        ],
        as_of=AS_OF,
    )
    weights = {
        (g.key.loading_convention, g.key.equipment_id): record(g, RecordMetric.WEIGHT).value
        for g in analysis.groups
    }
    assert weights == {
        (LoadingConvention.TOTAL, None): D(100),
        (LoadingConvention.PER_HAND, None): D(40),
        (LoadingConvention.TOTAL, "machine-a"): D(150),
    }


def test_unknown_convention_is_excluded() -> None:
    [group] = analyze(
        [observation("x", "50", 5, group=key(LoadingConvention.UNKNOWN))], as_of=AS_OF
    ).groups
    assert group.records == () and group.strength == ()
    assert dict(group.excluded) == {Exclusion.UNKNOWN_CONVENTION: 1}


def test_failed_max_attempt_never_becomes_a_record() -> None:
    [group] = analyze(
        [
            observation("ok", "100", 1),
            observation("miss", "110", 1, status=SetStatus.FAILED),
            observation("typed", "115", 1, set_type=SetType.FAILED_ATTEMPT),
            observation("plan", "120", 1, status=SetStatus.PLANNED),
        ],
        as_of=AS_OF,
    ).groups
    assert record(group, RecordMetric.WEIGHT).value == D(100)
    assert record(group, RecordMetric.SINGLE).value == D(100)
    assert dict(group.excluded)[Exclusion.FAILED_ATTEMPT] == 2
    assert dict(group.excluded)[Exclusion.NOT_COMPLETED] == 1


def test_bodyweight_exercise_without_measurement_reports_no_data() -> None:
    pull_up = key(LoadingConvention.BODYWEIGHT)
    [group] = analyze([observation("p", None, 10, "1", group=pull_up)], as_of=AS_OF).groups
    assert record(group, RecordMetric.REPS_AT_WEIGHT).value == D(10)
    assert record(group, RecordMetric.SET_VOLUME) is None
    assert record(group, RecordMetric.RAW_E1RM) is None
    [strength] = group.strength
    assert strength.load.load_kg is None and strength.raw is None
    assert dict(group.excluded)[Exclusion.NO_BODY_MASS] == 1


def test_bodyweight_exercise_with_measurement_uses_body_mass() -> None:
    pull_up = key(LoadingConvention.BODYWEIGHT)
    body = mass((DAY - timedelta(days=30), "80"))
    [group] = analyze(
        [observation("p", None, 10, "0", group=pull_up)], as_of=AS_OF, body_mass=body
    ).groups
    assert record(group, RecordMetric.SET_VOLUME).value == D(800)
    expected = (epley(D(80), D(10)) + brzycki(D(80), D(10))) / 2
    assert record(group, RecordMetric.RAW_E1RM).value == expected
    # Heaviest-load and relative records would only track body mass for this convention.
    for metric in (RecordMetric.WEIGHT, RecordMetric.SINGLE, RecordMetric.RELATIVE_STRENGTH):
        assert record(group, metric) is None


def test_body_mass_matching_policy() -> None:
    body = mass((date(2026, 11, 1), "80"), (date(2026, 11, 25), "82"))
    assert body.on(date(2026, 10, 31)) is None
    assert body.on(date(2026, 11, 1)).body_mass_kg == D(80)
    assert body.on(date(2026, 11, 24)).body_mass_kg == D(80)
    # A later measurement is never used for an earlier training date.
    assert body.on(date(2026, 11, 25)).body_mass_kg == D(82)
    assert body.on(date(2026, 12, 25)).body_mass_kg == D(82)
    assert body.on(date(2026, 12, 26)) is None
    same_day = mass((date(2026, 11, 1), "80"), max_age_days=0)
    assert same_day.on(date(2026, 11, 1)) is not None
    assert same_day.on(date(2026, 11, 2)) is None
    with pytest.raises(ValueError):
        mass((DAY, "80"), (DAY, "81"))


def test_added_load_uses_body_mass_plus_added_weight() -> None:
    weighted = key(LoadingConvention.ADDED)
    body = mass((DAY, "80"))
    [group] = analyze(
        [observation("w20", "20", 5, group=weighted), observation("w10", "10", 8, group=weighted)],
        as_of=AS_OF,
        body_mass=body,
    ).groups
    assert record(group, RecordMetric.WEIGHT).value == D(100)
    assert record(group, RecordMetric.RELATIVE_STRENGTH).value == D("1.25")
    assert record(group, RecordMetric.REPS_AT_WEIGHT, weight="20").value == D(5)
    assert record(group, RecordMetric.SET_VOLUME).value == D(720)
    holder = record(group, RecordMetric.WEIGHT).holders[0]
    assert (holder.recorded_weight_kg, holder.body_mass_kg) == (D(20), D(80))


def test_assisted_machine_uses_body_mass_minus_assistance() -> None:
    assisted = key(LoadingConvention.ASSISTANCE, "assist-machine")
    body = mass((DAY, "80"))
    [group] = analyze(
        [
            observation("a30", "30", 8, group=assisted),
            observation("a20", "20", 6, group=assisted),
            observation("a90", "90", 10, group=assisted),
        ],
        as_of=AS_OF,
        body_mass=body,
    ).groups
    # Less assistance is more load: the 20 kg assisted set is the heaviest.
    assert record(group, RecordMetric.WEIGHT).value == D(60)
    assert record(group, RecordMetric.REPS_AT_WEIGHT, weight="30").value == D(8)
    # Assistance above body mass leaves no positive load.
    notes = {item.observation.set_id: item.notes for item in group.strength}
    assert Exclusion.NON_POSITIVE_LOAD in notes["a90"]
    assert record(group, RecordMetric.WORKOUT_EXERCISE_VOLUME) is None


def test_relative_strength_for_external_load() -> None:
    [group] = analyze([observation("a", "100", 3)], as_of=AS_OF, body_mass=mass((DAY, "80"))).groups
    assert record(group, RecordMetric.RELATIVE_STRENGTH).value == D("1.25")


def test_windows_previous_results_and_ties() -> None:
    sets = [
        observation("old", "90", 5, on=AS_OF - timedelta(days=200), workout="w-old"),
        observation("mid", "95", 5, on=AS_OF - timedelta(days=60), workout="w-mid"),
        observation("edge", "92", 5, on=AS_OF - timedelta(days=29), workout="w-edge"),
        observation("out", "99", 5, on=AS_OF - timedelta(days=30), workout="w-out"),
        observation("tie1", "100", 5, on=AS_OF - timedelta(days=10), workout="w-a"),
        observation("tie2", "100", 5, on=AS_OF - timedelta(days=3), workout="w-b"),
        observation("future", "140", 5, on=AS_OF + timedelta(days=1), workout="w-future"),
    ]
    [all_time] = analyze(sets, as_of=AS_OF).groups
    weight = record(all_time, RecordMetric.WEIGHT)
    assert weight.value == D(100)
    assert weight.performed_on == AS_OF - timedelta(days=10)
    assert [h.set_ids for h in weight.holders] == [("tie1",), ("tie2",)]
    assert weight.previous.value == D(99)
    assert weight.previous.performed_on == AS_OF - timedelta(days=30)
    assert weight.improvement == D(1)

    analysis = analyze(sets, as_of=AS_OF, window_days=30)
    assert analysis.window_start == AS_OF - timedelta(days=29)
    [window] = analysis.groups
    windowed = record(window, RecordMetric.WEIGHT)
    assert windowed.value == D(100)
    assert windowed.previous.value == D(92)
    assert {item.observation.set_id for item in window.strength} == {"edge", "tie1", "tie2"}

    [earlier] = analyze(sets, as_of=AS_OF - timedelta(days=30), window_days=90).groups
    assert record(earlier, RecordMetric.WEIGHT).value == D(99)


def test_record_without_earlier_result_has_no_previous() -> None:
    [group] = analyze([observation("a", "60", 5)], as_of=AS_OF).groups
    weight = record(group, RecordMetric.WEIGHT)
    assert weight.previous is None and weight.improvement is None


def test_workout_volume_sums_entries_of_the_same_workout() -> None:
    [group] = analyze(
        [
            observation("a", "100", 5, workout="w1", position=0),
            observation("b", "100", 5, workout="w1", position=1),
            observation("c", "120", 5, workout="w2"),
        ],
        as_of=AS_OF,
    ).groups
    volume = record(group, RecordMetric.WORKOUT_EXERCISE_VOLUME)
    assert volume.value == D(1000)
    assert volume.holders[0].set_ids == ("a", "b")
    assert record(group, RecordMetric.SET_VOLUME).value == D(600)


def test_invalid_inputs_are_rejected() -> None:
    with pytest.raises(ValueError):
        analyze([observation("a", "1", 1), observation("a", "1", 1)], as_of=AS_OF)
    with pytest.raises(ValueError):
        analyze([], as_of=AS_OF, window_days=0)
    with pytest.raises(ValueError):
        ModelConfig(normal_max_effective_reps=D(16))
    with pytest.raises(ValueError):
        ModelConfig(low_confidence_max_effective_reps=D(37))


def test_model_config_is_versioned() -> None:
    assert DEFAULT_MODEL.version == "ast-strength-v1"
    assert (
        DEFAULT_MODEL.normal_max_effective_reps,
        DEFAULT_MODEL.low_confidence_max_effective_reps,
    ) == (D(10), D(15))


def test_analytics_package_has_no_framework_or_orm_imports() -> None:
    allowed_local = {"ast_app.domain"}
    for path in sorted(ANALYTICS.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                modules = [node.module or ""]
            else:
                continue
            for module in modules:
                root = module.split(".")[0]
                if root == "ast_app":
                    assert module.startswith("ast_app.analytics") or module in allowed_local, (
                        f"{path.name} imports {module}"
                    )
                else:
                    assert root in sys.stdlib_module_names, f"{path.name} imports {module}"
