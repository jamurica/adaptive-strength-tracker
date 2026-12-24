"""V0.4 checkpoint 2: the pure forecasting package (rules ast-forecast-v1) on synthetic histories."""

import ast
import random
import sys
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path

import pytest
from ast_app.analytics import (
    NO_BODY_MASS,
    BodyMassMeasurement,
    BodyMassSeries,
    Decision,
    Result,
    SetObservation,
)
from ast_app.analytics.observations import key_order
from ast_app.domain import LoadingConvention, SetStatus, SetType
from ast_app.forecasting import (
    DEFAULT_FORECAST_CONFIG,
    ForecastConfig,
    Gate,
    Gates,
    GateSet,
    GoalSpec,
    GoalStatus,
    GoalType,
    Measurability,
    PastError,
    Point,
    ScoredForecast,
    StagnationState,
    TargetOutcome,
    assess_stagnation,
    attainment,
    best_measured,
    build_histories,
    conversion_spread,
    current_range,
    e1rm_series,
    e1rm_state,
    eligible,
    evaluate_gates,
    fit_trend,
    forecast_goal,
    gate,
    is_active,
    level,
    origin_forecasts,
    plan_effectiveness,
    repetition_series,
    walk_forward,
)
from processor_time import relative_cost
from test_progression import START, group, session

CFG = DEFAULT_FORECAST_CONFIG
GATES_COST_LIMIT = 1.6  # Measured 0.6 to 0.8, idle and with 12 busy processes.
KEY = group()
ADDED = group(LoadingConvention.ADDED, exercise="exercise-b")
ASSISTED = group(LoadingConvention.ASSISTANCE, exercise="exercise-c")
BODYWEIGHT = group(LoadingConvention.BODYWEIGHT, exercise="exercise-d")
FORECASTING = Path(__file__).resolve().parents[1] / "backend" / "ast_app" / "forecasting"


def sessions(
    loads: list[float],
    reps: int | list[int] = 8,
    *,
    step: int = 7,
    start: date = START,
    key=KEY,
) -> list[SetObservation]:
    """One working set per session, every ``step`` days from ``start``."""
    counts = reps if isinstance(reps, list) else [reps] * len(loads)
    result: list[SetObservation] = []
    for index, (load, count) in enumerate(zip(loads, counts, strict=True)):
        day = start + timedelta(days=step * index)
        result += session(day, f"{load:.2f}", [count], key=key)
    return result


def last_day(observations: list[SetObservation]) -> date:
    return max(item.performed_on for item in observations)


def history_of(observations: list[SetObservation], key=KEY, **kwargs):
    return build_histories(observations, **kwargs).get(key)


def stagnation(observations: list[SetObservation], as_of: date | None = None, **kwargs):
    history = history_of(observations)
    assert history is not None
    return assess_stagnation(history, as_of or last_day(observations), **kwargs)


def past(horizon: int, mae: float = 2.0) -> PastError:
    return PastError(
        horizon=horizon,
        median_pct=mae * 0.8,
        p80_pct=mae * 1.6,
        mae_pct=mae,
        bias_pct=0.1,
        forecasts=30,
        groups=3,
        target_dates=12,
    )


def fixed_gates(
    as_of: date,
    *,
    skill: float | None = 0.5,
    skill_median: float | None = None,
    forecasts: int = 30,
    fallback_skill: float | None = None,
) -> GateSet:
    """Gates with chosen evidence and skill at every horizon, for both confidence classes."""

    def gates(low: bool) -> Gates:
        value = fallback_skill if low and fallback_skill is not None else skill
        return Gates(
            as_of=as_of,
            by_horizon=tuple(
                Gate(
                    horizon=horizon,
                    forecasts=forecasts,
                    groups=3,
                    groups_with_minimum=3,
                    target_dates=12,
                    per_group=(),
                    skill=value,
                    skill_median=value if skill_median is None else skill_median,
                    naive=past(horizon, 3.0),
                    median=past(horizon, 2.5),
                    trend=past(horizon, 1.5),
                    config=CFG,
                    low_confidence=low,
                )
                for horizon in CFG.horizons
            ),
            config=CFG,
            low_confidence=low,
        )

    return GateSet(normal=gates(False), fallback=gates(True))


def load_goal(load: str, reps: int, deadline: date | None = None, key=KEY, **kwargs) -> GoalSpec:
    return GoalSpec(
        key=key,
        goal_type=GoalType.LOAD_FOR_REPS,
        target_load_kg=D(load),
        target_repetitions=reps,
        deadline=deadline,
        **kwargs,
    )


# Configuration.


def test_config_is_versioned_and_hashed_stably() -> None:
    assert CFG.version == "ast-forecast-v1"
    assert CFG.payload()["horizons"] == [14, 28, 56, 84, 126, 182]
    assert CFG.payload_hash() == ForecastConfig().payload_hash()
    assert CFG.payload_hash() != ForecastConfig(stagnation_max_noise_pct=15.0).payload_hash()
    assert CFG.stagnation_max_noise_pct == 10.0


@pytest.mark.parametrize(
    "change",
    [
        {"horizons": (28, 14)},
        {"horizons": ()},
        {"max_horizon_days": 200},
        {"trend_points": 1},
        {"past_error_share": 1.0},
        {"stagnation_max_noise_pct": 0.0},
        {"conversion_curves": ("mayhew",)},
    ],
)
def test_config_rejects_invalid_values(change: dict) -> None:
    with pytest.raises(ValueError):
        ForecastConfig(**change)


# Series.


def test_a_date_gives_its_best_normal_and_low_point_and_skips_excluded_sets() -> None:
    day = START
    observations = session(
        day,
        "100",
        [8, 5],
        extra=(
            (SetType.WARM_UP, SetStatus.COMPLETED, "140", 5),
            (SetType.FAILED_ATTEMPT, SetStatus.FAILED, "150", 1),
            (SetType.WORKING, SetStatus.COMPLETED, "60", 12),
        ),
    )
    history = history_of(observations)
    assert history is not None
    (point,) = history.days
    assert point.normal is not None and point.normal.repetitions == 8
    # The fallback point is the best estimate up to 15 reps: here the 8-rep set again.
    assert point.fallback == point.normal
    assert len(history.sets) == 3  # Two working sets and the 12-rep set; no warm-up or failure.


def test_the_fallback_point_is_the_highest_estimate_up_to_15_reps() -> None:
    """Review P3-12: a weaker normal set does not hide a stronger 12-rep set in the fallback."""
    observations = session(
        START, "26", [8], extra=((SetType.WORKING, SetStatus.COMPLETED, "26", 12),)
    )
    history = history_of(observations)
    assert history is not None
    (point,) = history.days
    assert point.normal is not None and point.normal.repetitions == 8
    assert point.fallback is not None and point.fallback.repetitions == 12 and point.fallback.low
    assert point.fallback.value > point.normal.value
    only_high = session(START, "20", [16, 18])
    assert history_of(only_high) is not None and history_of(only_high).days == ()


def test_low_points_enter_only_as_a_fallback() -> None:
    normal = sessions([100 + i for i in range(6)])
    low = sessions([70 + i for i in range(6)], 12, start=START + timedelta(days=3))
    history = history_of(normal + low)
    assert history is not None
    as_of = last_day(normal + low)
    series = e1rm_series(history.days, as_of)
    assert not series.fallback and not series.low_confidence and len(series.points) == 6
    sparse = e1rm_series(history.days[:-2], history.days[-3].performed_on)
    assert sparse.fallback and sparse.low_confidence


def test_current_range_follows_the_last_three_points() -> None:
    points = [
        Point(START + timedelta(days=7 * i), 100.0 + i, reps)
        for i, reps in enumerate([5, 5, 5, 5, 10, 9, 10])
    ]
    found = current_range(points)
    assert found is not None
    assert (found.reference, found.low, found.high) == (10, 8, 12)
    assert [point.repetitions for point in found.points] == [10, 9, 10]
    assert found.changed_on == points[4].performed_on and found.previous_repetitions == 5
    assert current_range([]) is None


def reps_points(reps: list[int]) -> list[Point]:
    return [Point(START + timedelta(days=7 * i), 100.0, count) for i, count in enumerate(reps)]


@pytest.mark.parametrize(
    ("reps", "changed", "previous"),
    [
        ([6, 8, 4, 1, 4, 8, 6, 6], False, None),  # One single on a test day among sets of 4-8.
        ([10, 12, 12, 13, 12, 12, 10, 9], False, None),  # One 13-rep AMRAP among sets of 8-12.
        ([5, 10, 5, 10, 5, 10], False, None),  # Alternating schemes beyond the tolerance.
        ([12, 12, 12, 12, 8, 8, 8], True, 12),  # A real change from 12 to 8.
        ([3, 3, 12, 12, 8, 8, 8], True, 12),  # The run before the change decides.
    ],
)
def test_only_a_run_outside_the_range_is_a_change_of_range(
    reps: list[int], changed: bool, previous: int | None
) -> None:
    """Review P2-2: isolated sessions outside the range are left out but are not a change."""
    points = reps_points(reps)
    found = current_range(points)
    assert found is not None
    assert (found.changed_on is not None) == changed
    assert found.previous_repetitions == previous
    if previous is not None:
        assert not found.low <= previous <= found.high


def test_level_is_the_median_of_the_last_three_points() -> None:
    points = [Point(START + timedelta(days=i), value) for i, value in enumerate([90, 100, 130, 95])]
    assert level(points) == 100
    assert level(points[:1]) == 90
    assert level([]) is None


def test_trend_needs_six_points_spanning_42_days() -> None:
    as_of = START + timedelta(days=70)
    line = [Point(as_of - timedelta(days=14 * i), 100.0 - 2 * i) for i in range(6)][::-1]
    fit = fit_trend(line, as_of)
    assert fit.line is not None
    assert fit.line.slope_per_week == pytest.approx(1.0)
    assert fit.line.at(as_of) == pytest.approx(100.0)
    assert fit_trend(line[1:], as_of).reason == "few_points"
    dense = [Point(as_of - timedelta(days=i * 5), 100.0) for i in range(6)]
    assert fit_trend(dense, as_of).reason == "short_span"


# Walk-forward evaluation.


def random_history(
    rng: random.Random, *, weeks: int = 40, max_reps: int = 10
) -> tuple[list[SetObservation], list[BodyMassMeasurement]]:
    """Three synthetic groups with irregular sessions and drifting loads; body mass for one."""
    observations: list[SetObservation] = []
    day = START
    loads = {KEY: 80.0, ADDED: 20.0, group(exercise="exercise-e"): 50.0}
    for index in range(weeks):
        day += timedelta(days=rng.choice((3, 4, 7, 7, 7, 10, 14)))
        for key in loads:
            if rng.random() < 0.15:
                continue
            loads[key] += rng.uniform(-1.5, 2.0)
            reps = [rng.randint(3, max_reps) for _ in range(2)]
            observations += session(
                day, f"{loads[key]:.1f}", reps, key=key, workout=f"{key.exercise_id}-{index}"
            )
    measurements = [
        BodyMassMeasurement(START + timedelta(days=7 * week), D(f"{80 + week / 10:.1f}"))
        for week in range(weeks * 2)
    ]
    return observations, measurements


def brute_force_walk_forward(histories, as_of: date) -> list[ScoredForecast]:
    """The walk-forward by its definition: the whole history up to every origin, no windows."""
    result = []
    for key in sorted(histories, key=key_order):
        days = [day for day in histories[key] if day.performed_on <= as_of]
        for day in days:
            state = e1rm_state(days, day.performed_on)
            if not eligible(state):
                continue
            points = [p for d in days if (p := d.fallback if state.fallback else d.normal)]
            result += origin_forecasts(key, state, points)
    return result


@pytest.mark.parametrize("seed", range(12))
def test_the_windowed_walk_forward_equals_its_definition(seed: int) -> None:
    """Reading only each origin's trend window gives what the whole history gives."""
    observations, measurements = random_history(random.Random(seed), max_reps=14)
    body_mass = BodyMassSeries(measurements, max_age_days=30)
    as_of = last_day(observations)
    days = {
        key: item.days for key, item in build_histories(observations, body_mass=body_mass).items()
    }
    ours = walk_forward(days, as_of)
    assert ours
    assert ours == brute_force_walk_forward(days, as_of)


def scored(
    key,
    horizon: int,
    day: int,
    observed: float,
    naive: float,
    median: float,
    trend: float,
    low=False,
):
    return ScoredForecast(
        key=key,
        horizon=horizon,
        origin=START + timedelta(days=day),
        target=START + timedelta(days=day + horizon),
        observed=observed,
        naive=naive,
        median=median,
        trend=trend,
        low_confidence=low,
    )


def evidence_forecasts(
    trend_error: float, median_error: float, *, low=False
) -> list[ScoredForecast]:
    keys = [KEY, ADDED, group(exercise="exercise-e")]
    return [
        scored(key, 14, 7 * i + k, 100.0, 110.0, 100 + median_error, 100 + trend_error, low)
        for i in range(8)
        for k, key in enumerate(keys)
    ]


def test_the_trend_must_beat_naive_and_the_median_of_three() -> None:
    """Review P2-3: the gate needs 10% skill against both reference models."""
    both = gate(evidence_forecasts(5.0, 8.0), 14)
    assert (
        both.evidence
        and both.skill == pytest.approx(0.5)
        and both.skill_median == pytest.approx(0.375)
    )
    assert both.passes
    only_naive = gate(evidence_forecasts(5.0, 5.2), 14)
    assert only_naive.skill == pytest.approx(0.5) and only_naive.skill_median < CFG.gate_skill
    assert not only_naive.passes
    assert only_naive.median is not None and only_naive.median.mae_pct == pytest.approx(5.2)
    naive_only_rule = ForecastConfig(gate_reference_models=("naive",))
    assert gate(evidence_forecasts(5.0, 5.2), 14, naive_only_rule).passes


def test_the_gate_pools_one_confidence_class() -> None:
    """Review P2-5: normal and fallback forecasts never share a gate."""
    mixed = evidence_forecasts(5.0, 8.0) + evidence_forecasts(20.0, 8.0, low=True)
    normal, low = gate(mixed, 14), gate(mixed, 14, low_confidence=True)
    assert normal.forecasts == low.forecasts == 24
    assert normal.passes and not low.passes and low.low_confidence


def test_origins_skip_noisy_groups_and_targets_outside_their_range() -> None:
    """Review P2-5: a band above the limit leaves a group out; naive is the last in-range point."""
    steady_days = build_histories(sessions([100 + i for i in range(20)])).get(KEY)
    assert steady_days is not None
    assert walk_forward({KEY: steady_days.days}, steady_days.training_dates[-1])
    noisy = build_histories(sessions([100, 125, 98, 122, 101, 126, 99, 124, 100, 125] * 2)).get(KEY)
    assert noisy is not None
    assert walk_forward({KEY: noisy.days}, noisy.training_dates[-1]) == []
    # A single outside the range two weeks later is skipped as a target, and the next is used.
    loads = [100 + i for i in range(10)]
    data = sessions(loads) + session(START + timedelta(days=77), "130", [1])
    history = build_histories(data).get(KEY)
    assert history is not None
    state = e1rm_state(history.days, START + timedelta(days=63))
    assert eligible(state) and state.naive == pytest.approx(state.usable[-1].value)
    points = [day.normal for day in history.days if day.normal]
    targets = {item.horizon: item.target for item in origin_forecasts(KEY, state, points)}
    assert START + timedelta(days=77) not in targets.values()


@pytest.mark.parametrize(
    ("days", "horizon"),
    [
        (1, 14),
        (14, 14),
        (21, 14),
        (22, 28),
        (28, 28),
        (35, 28),
        (36, 56),
        (40, 56),
        (63, 56),
        (64, 84),
        (182, 182),
        (189, 182),
        (190, None),
    ],
)
def test_a_forecast_is_judged_at_the_horizon_whose_window_reaches_it(
    days: int, horizon: int | None
) -> None:
    """Review P2-1: horizon h scores targets h to h + 7 days ahead, so it judges them."""
    judged = fixed_gates(START).normal.judged_at(days)
    assert (judged.horizon if judged else None) == horizon


def test_the_gate_needs_evidence_and_skill() -> None:
    weak = fixed_gates(START, forecasts=19).normal.by_horizon[0]
    assert not weak.evidence and not weak.passes
    poor = fixed_gates(START, skill=0.05).normal.by_horizon[0]
    assert poor.evidence and not poor.passes
    assert fixed_gates(START).normal.by_horizon[0].passes
    assert not fixed_gates(START, skill_median=0.05).normal.by_horizon[0].passes


@pytest.mark.parametrize("seed", range(10))
def test_nothing_after_as_of_changes_the_gates_or_a_goal_forecast(seed: int) -> None:
    """Later sessions, other values on later dates and later body mass change nothing."""
    rng = random.Random(seed)
    observations, measurements = random_history(rng, max_reps=14)
    body_mass = BodyMassSeries(measurements, max_age_days=30)
    dates = sorted({item.performed_on for item in observations})
    as_of = dates[rng.randint(15, len(dates) - 8)]
    later = [
        replace(item, weight_kg=item.weight_kg * D("1.3"), repetitions=rng.randint(1, 15))
        if item.performed_on > as_of
        else item
        for item in observations
    ]
    later += sessions([200.0] * 5, 3, start=last_day(observations) + timedelta(days=5))
    more_mass = BodyMassSeries(
        [*measurements, BodyMassMeasurement(as_of + timedelta(days=1), D("60"))],
        max_age_days=30,
    )
    cut = [item for item in observations if item.performed_on <= as_of]
    goals = [
        load_goal("120", 5, as_of + timedelta(days=50)),
        load_goal("30", 3, as_of + timedelta(days=90), key=ADDED),
        GoalSpec(
            key=KEY,
            goal_type=GoalType.REPS_AT_LOAD,
            target_load_kg=cut[-1].weight_kg if cut[-1].key == KEY else D("80"),
            target_repetitions=12,
        ),
    ]
    results = []
    for data, mass in ((cut, body_mass), (later, body_mass), (later, more_mass)):
        histories = build_histories(data, body_mass=mass)
        gates = evaluate_gates({key: item.days for key, item in histories.items()}, as_of)
        results.append(
            (
                gates,
                [
                    forecast_goal(
                        goal, histories.get(goal.key), as_of=as_of, gates=gates, body_mass=body_mass
                    )
                    for goal in goals
                ],
            )
        )
    assert results[0] == results[1]
    assert results[0][0] == results[2][0]


# Stagnation (D9, D10, P8).


def test_steady_gain_is_not_stalled() -> None:
    result = stagnation(sessions([100 * 1.01**i for i in range(14)]))
    assert result.state == StagnationState.NOT_STALLED
    assert result.sessions_since_best == 0
    assert result.change_pct == pytest.approx(4.06, abs=0.05)


def test_a_plateau_is_stalled() -> None:
    loads = [100, 101, 102, 103, 104, 105] + [104, 105] * 4
    result = stagnation(sessions(loads))
    assert result.state == StagnationState.STALLED
    assert result.reason is None
    assert result.sessions_since_best == 8
    assert result.change_pct == 0
    assert result.value_high / result.value_low == pytest.approx(105 / 104)


def test_six_sessions_without_a_new_best_are_needed() -> None:
    loads = [100, 101, 102, 103, 104, 105] + [104, 105] * 2 + [104]
    result = stagnation(sessions(loads))
    assert result.sessions_since_best == 5
    assert result.state == StagnationState.NOT_STALLED


def test_one_weak_session_is_neither_stalled_nor_declining() -> None:
    loads = [100 * 1.01**i for i in range(13)] + [100 * 1.01**12 * 0.9]
    result = stagnation(sessions(loads))
    assert result.state == StagnationState.NOT_STALLED


def test_a_sustained_decline_is_declining() -> None:
    loads = [100 * 1.01**i for i in range(8)] + [108 * 0.985**i for i in range(1, 7)]
    result = stagnation(sessions(loads))
    assert result.state == StagnationState.DECLINING
    assert result.change_pct < -result.noise_band_pct


def test_a_very_noisy_group_is_neither_stalled_nor_declining() -> None:
    """User addition 1: above the noise limit the state is not assessed, inconsistent_history."""
    flat = [100, 125, 98, 122, 101, 126, 99, 124, 100, 125, 99, 123, 100, 124]
    falling = [130, 100, 128, 98, 125, 95, 121, 92, 117, 90, 112, 86, 108, 83]
    for loads in (flat, falling):
        result = stagnation(sessions(loads))
        assert result.state == StagnationState.NOT_ASSESSED
        assert result.state not in {StagnationState.STALLED, StagnationState.DECLINING}
        assert result.reason == "inconsistent_history"
        assert result.noise_band_pct > result.noise_limit_pct == 10.0
    # Without the limit the same histories would be labelled from noise.
    loose = ForecastConfig(stagnation_max_noise_pct=100.0)
    for loads in (flat, falling):
        assert stagnation(sessions(loads), config=loose).state in {
            StagnationState.STALLED,
            StagnationState.DECLINING,
        }


def test_the_noise_limit_comes_from_the_configuration() -> None:
    loads = [100, 106, 100, 106, 100, 106, 100, 106, 100, 106, 100, 106, 100, 106]
    assert stagnation(sessions(loads)).state != StagnationState.NOT_ASSESSED
    strict = ForecastConfig(stagnation_max_noise_pct=5.0)
    assert stagnation(sessions(loads), config=strict).reason == "inconsistent_history"


def test_a_recent_break_suppresses_the_assessment() -> None:
    before = sessions([100 + i for i in range(10)])
    resumed = last_day(before) + timedelta(days=35)
    after = sessions([105, 106, 105, 107, 106, 107], step=3, start=resumed)
    result = stagnation(before + after)
    assert result.state == StagnationState.NOT_ASSESSED
    assert result.reason == "after_break"
    assert result.resumed_on == resumed


def test_a_repetition_change_is_not_assessed_until_the_new_range_has_six_sessions() -> None:
    observations = sessions([120 + i for i in range(10)], 5) + sessions(
        [100, 101, 102], 10, start=START + timedelta(weeks=10)
    )
    result = stagnation(observations)
    assert result.reason == "rep_range_changed"
    assert result.sessions == 3


def test_sparse_history_and_an_old_last_session_are_not_assessed() -> None:
    assert stagnation(sessions([100, 101, 102, 103])).reason == "few_sessions"
    assert stagnation(sessions([100, 101, 102, 103, 104, 105, 106, 107], step=14)).reason == (
        "few_sessions"
    )
    dense = sessions([100 + i for i in range(8)], step=4)
    late = last_day(dense) + timedelta(days=30)
    result = stagnation(dense, late)
    assert result.reason == "no_recent_session"
    assert result.last_session_on == last_day(dense)


def test_a_noise_band_of_zero_is_raised_to_the_configured_floor() -> None:
    """Review P3-8: identical sets give a band of 0, and a 1% dip is not a decline."""
    loads = [100, 101, 102, 103, 104, 105, 105, 105, 105, 105, 105, 104, 104, 104]
    result = stagnation(sessions(loads))
    assert result.noise_band_pct == 0 and result.noise_floor_pct == CFG.stagnation_min_noise_pct
    assert -CFG.stagnation_min_noise_pct < result.change_pct < 0
    assert result.state == StagnationState.STALLED
    no_floor = ForecastConfig(stagnation_min_noise_pct=0.0)
    assert stagnation(sessions(loads), config=no_floor).state == StagnationState.DECLINING


def test_not_stalled_says_which_condition_holds() -> None:
    """Review P3-8: a recent best, or a level that rose by more than the band without a best."""
    rising = stagnation(sessions([100 * 1.01**i for i in range(14)]))
    assert rising.not_stalled_by == "recent_best"
    spike = [100, 101, 102, 103, 104, 120, 104, 105, 106, 107, 108, 109, 110]
    level_rise = stagnation(sessions(spike))
    assert level_rise.state == StagnationState.NOT_STALLED
    assert level_rise.sessions_since_best >= CFG.stagnation_no_best_sessions
    assert level_rise.change_pct > max(level_rise.noise_band_pct, CFG.stagnation_min_noise_pct)
    assert level_rise.not_stalled_by == "level_rise"
    assert stagnation(sessions([104, 105] * 7)).not_stalled_by is None


def test_without_points_28_days_back_in_the_window_there_is_no_earlier_level() -> None:
    """Review P3-2: the earlier level is never read from before the stagnation window."""
    # Six sessions within 20 days: enough sessions, but none 28 days before as_of.
    result = stagnation(sessions([110, 111, 110, 111, 110, 111], step=4))
    assert result.reason == "no_level_before"
    assert result.state == StagnationState.NOT_ASSESSED


def test_an_active_group_was_trained_within_42_days_or_three_rhythms() -> None:
    history = history_of(sessions([100 + i for i in range(6)]))
    assert history is not None
    end = history.training_dates[-1]
    assert is_active(history, end + timedelta(days=42))
    assert not is_active(history, end + timedelta(days=43))
    assert not is_active(history, START - timedelta(days=1))


# Goals: validation, attainment and the best measured result (D2).


def test_goal_definitions_are_validated() -> None:
    with pytest.raises(ValueError):
        load_goal("100", 0)
    with pytest.raises(ValueError):
        load_goal("0", 5)
    with pytest.raises(ValueError):
        GoalSpec(
            key=KEY, goal_type=GoalType.LOAD_FOR_REPS, target_load_kg=None, target_repetitions=5
        )
    with pytest.raises(ValueError):
        load_goal("10", 5, key=BODYWEIGHT)
    with pytest.raises(ValueError):
        load_goal("-5", 5, key=ADDED)
    assert load_goal("0", 5, key=ADDED).target_load_kg == 0


def test_only_completed_working_amrap_or_back_off_sets_reach_a_goal() -> None:
    day = START
    observations = session(
        day,
        "90",
        [5],
        extra=(
            (SetType.WARM_UP, SetStatus.COMPLETED, "110", 5),
            (SetType.DROP, SetStatus.COMPLETED, "110", 5),
            (SetType.FAILED_ATTEMPT, SetStatus.FAILED, "110", 5),
            (SetType.WORKING, SetStatus.FAILED, "110", 5),
        ),
    )
    goal = load_goal("100", 5)
    assert attainment(goal, history_of(observations), day) == (None, None)
    best = best_measured(goal, history_of(observations), day)
    assert best.for_target is not None and best.for_target.weight_kg == 90
    observations += session(day + timedelta(days=7), "100", [6])
    reached_on, by = attainment(goal, history_of(observations), day + timedelta(days=7))
    assert reached_on == day + timedelta(days=7)
    assert by is not None and by.weight_kg == 100 and by.repetitions == 6
    amrap = session(day, "100", [], extra=((SetType.AMRAP, SetStatus.COMPLETED, "100", 5),))
    assert attainment(goal, history_of(amrap), day)[0] == day


def test_less_assistance_and_any_bodyweight_set_count_as_harder() -> None:
    assisted = sessions([30, 20, 10], 8, key=ASSISTED)
    goal = load_goal("20", 8, key=ASSISTED)
    reached_on, by = attainment(goal, history_of(assisted, ASSISTED), last_day(assisted))
    assert by is not None and by.weight_kg == 20 and reached_on == START + timedelta(days=7)
    best = best_measured(goal, history_of(assisted, ASSISTED), last_day(assisted))
    assert best.heaviest is not None and best.heaviest.weight_kg == 10
    bodyweight = sessions([0, 0], [9, 12], key=BODYWEIGHT)
    reps_goal = GoalSpec(
        key=BODYWEIGHT, goal_type=GoalType.REPS_AT_LOAD, target_load_kg=None, target_repetitions=10
    )
    history = history_of(bodyweight, BODYWEIGHT)
    assert attainment(reps_goal, history, last_day(bodyweight))[0] == last_day(bodyweight)
    assert [p.value for p in repetition_series(reps_goal, history, last_day(bodyweight))] == [9, 12]


def test_a_repetition_series_reads_sets_at_exactly_the_goal_load() -> None:
    observations = sessions([80, 80, 82.5, 80], [8, 9, 10, 10])
    goal = GoalSpec(
        key=KEY, goal_type=GoalType.REPS_AT_LOAD, target_load_kg=D("80"), target_repetitions=12
    )
    series = repetition_series(goal, history_of(observations), last_day(observations))
    assert [point.value for point in series] == [8, 9, 10]
    best = best_measured(goal, history_of(observations), last_day(observations))
    assert best.for_target is not None and best.for_target.weight_kg == D("82.50")


# Goal forecasts.


def steady(weeks: int = 20, reps: int | list[int] = 8, start_load: float = 80.0):
    return sessions([start_load + i for i in range(weeks)], reps)


def test_a_reached_goal_keeps_its_date_and_whether_it_was_late() -> None:
    observations = steady()
    as_of = last_day(observations)
    goal = load_goal("90", 8, deadline=START + timedelta(days=14))
    result = forecast_goal(goal, history_of(observations), as_of=as_of, gates=fixed_gates(as_of))
    assert result.status == GoalStatus.REACHED
    assert result.reached_on == START + timedelta(weeks=10)
    assert result.reached_late


def test_an_expired_goal_is_not_measurable() -> None:
    observations = steady()
    as_of = last_day(observations)
    goal = load_goal("150", 8, deadline=as_of - timedelta(days=1))
    result = forecast_goal(goal, history_of(observations), as_of=as_of, gates=fixed_gates(as_of))
    assert result.status == GoalStatus.EXPIRED
    assert result.measurability == Measurability.NOT_MEASURABLE
    assert "deadline_passed" in {item.code for item in result.reasons}
    assert result.schedule is None


def test_a_measurable_goal_shows_both_forecasts_where_the_gate_passes() -> None:
    observations = steady()
    as_of = last_day(observations)
    deadline = as_of + timedelta(days=60)
    goal = load_goal("105", 8, deadline=deadline, planned_sessions_per_week=3)
    result = forecast_goal(goal, history_of(observations), as_of=as_of, gates=fixed_gates(as_of))
    assert result.measurability == Measurability.MEASURABLE and not result.reasons
    assert result.notes == ()
    assert result.level == pytest.approx(level(list(result.rep_range.points)))
    assert result.observed_pace is not None
    assert result.observed_pace.per_week == pytest.approx(result.level / 99, rel=0.02)
    at_deadline = next(item for item in result.forecasts if item.is_deadline)
    assert at_deadline.gate_horizon == 56  # 60 days after the last point: the 56-63 window.
    assert at_deadline.no_change == result.level
    assert at_deadline.trend == pytest.approx(
        result.level + 60 / 7 * result.observed_pace.per_week, rel=0.01
    )
    # The no-change line's past error is that of the median of the last points (P2-3).
    assert at_deadline.no_change_error == past(56, 2.5)
    assert at_deadline.trend_error == past(56, 1.5)
    assert [item.days_ahead for item in result.forecasts] == [28, 56, 60, 84]
    assert result.trend_line is not None and result.trend_line[2] == as_of + timedelta(days=84)
    assert result.schedule is not None
    assert (result.schedule.days_left, result.schedule.sessions_left) == (60, 8)
    assert result.schedule.planned_sessions_left == 25
    assert result.schedule.change_per_session == pytest.approx(result.required_change / 8)
    assert result.required_pace is not None
    assert result.required_pace.per_week == pytest.approx(result.required_change / (60 / 7))


@pytest.mark.parametrize(
    ("gates", "code"),
    [
        (lambda day: fixed_gates(day, forecasts=10), "gate_no_evidence"),
        (lambda day: fixed_gates(day, skill=0.02), "gate_not_passed"),
    ],
)
def test_the_trend_is_hidden_without_a_passing_gate(gates, code: str) -> None:
    observations = steady()
    as_of = last_day(observations)
    result = forecast_goal(
        load_goal("110", 8, as_of + timedelta(days=60)),
        history_of(observations),
        as_of=as_of,
        gates=gates(as_of),
    )
    for item in result.forecasts:
        assert item.trend is None and item.no_change == result.level
        assert item.reasons[0].code == code
        assert (item.no_change_error is None) == (code == "gate_no_evidence")
    assert result.trend_line is None


def test_no_forecast_beyond_the_history_span() -> None:
    observations = steady(weeks=10)  # 63 days of history.
    as_of = last_day(observations)
    result = forecast_goal(
        load_goal("110", 8, as_of + timedelta(days=70)),
        history_of(observations),
        as_of=as_of,
        gates=fixed_gates(as_of),
    )
    assert result.longest_horizon_days == 63
    by_days = {item.days_ahead: item for item in result.forecasts}
    assert by_days[56].trend is not None
    for days in (70, 84):
        assert by_days[days].trend is None and by_days[days].no_change is None
        assert by_days[days].reasons[0].code == "beyond_longest_horizon"


def test_a_repetition_goal_shows_no_change_but_no_trend() -> None:
    observations = sessions([80] * 14, [6, 6, 6, 7, 7, 7, 8, 8, 8, 9, 9, 9, 10, 9])
    as_of = last_day(observations)
    goal = GoalSpec(
        key=KEY,
        goal_type=GoalType.REPS_AT_LOAD,
        target_load_kg=D("80"),
        target_repetitions=12,
        deadline=as_of + timedelta(days=28),
    )
    result = forecast_goal(goal, history_of(observations), as_of=as_of, gates=fixed_gates(as_of))
    assert result.unit == "reps"
    assert result.level == 9 and result.required_change == 3
    assert result.observed_pace is not None and result.observed_pace.per_week > 0
    for item in result.forecasts:
        assert item.no_change == 9 and item.trend is None
        assert item.reasons[0].code == "trend_not_validated"
        assert item.no_change_error is None


@pytest.mark.parametrize(
    ("goal", "data", "code"),
    [
        (load_goal("100", 12), steady(), "reps_above_estimation_range"),
        (load_goal("20", 5, key=ADDED), sessions([10] * 8, 5, key=ADDED), "no_body_mass"),
        (
            load_goal("100", 5, key=group(LoadingConvention.UNKNOWN)),
            sessions([100] * 8, 5, key=group(LoadingConvention.UNKNOWN)),
            "unknown_convention",
        ),
    ],
)
def test_goals_that_cannot_be_measured(goal: GoalSpec, data, code: str) -> None:
    as_of = last_day(data)
    result = forecast_goal(goal, history_of(data, goal.key), as_of=as_of, gates=fixed_gates(as_of))
    assert result.measurability == Measurability.NOT_MEASURABLE
    assert code in {item.code for item in result.reasons}
    assert all(item.trend is None for item in result.forecasts)


def test_body_mass_conventions_use_the_mass_on_the_reference_date() -> None:
    data = sessions([10 + i for i in range(10)], 5, key=ADDED)
    mass = BodyMassSeries([BodyMassMeasurement(START, D("80"))], max_age_days=400)
    as_of = last_day(data)
    goal = load_goal("25", 5, as_of + timedelta(days=30), key=ADDED)
    result = forecast_goal(
        goal,
        history_of(data, ADDED, body_mass=mass),
        as_of=as_of,
        gates=fixed_gates(as_of),
        body_mass=mass,
    )
    assert result.target_load_kg == D("105")
    assert result.body_mass is not None and result.body_mass.body_mass_kg == 80
    assert result.measurability == Measurability.MEASURABLE


@pytest.mark.parametrize(
    ("data", "code"),
    [
        (steady(weeks=5), "few_sessions"),
        (
            steady(weeks=12, reps=5)
            + sessions([60, 61, 62], 10, start=START + timedelta(weeks=12)),
            "rep_range_changed",
        ),
    ],
)
def test_partly_measurable_goals(data, code: str) -> None:
    as_of = last_day(data)
    result = forecast_goal(
        load_goal("150", 8, as_of + timedelta(days=60)),
        history_of(data),
        as_of=as_of,
        gates=fixed_gates(as_of),
    )
    assert result.measurability == Measurability.PARTLY_MEASURABLE
    assert result.reasons[0].code == code
    assert result.level is not None
    assert all(item.trend is None for item in result.forecasts)


def test_an_old_last_session_makes_a_goal_partly_measurable() -> None:
    data = sessions([80 + i for i in range(10)], step=4)
    as_of = last_day(data) + timedelta(days=30)
    result = forecast_goal(
        load_goal("150", 8, as_of + timedelta(days=60)),
        history_of(data),
        as_of=as_of,
        gates=fixed_gates(as_of),
    )
    assert "no_recent_session" in {item.code for item in result.reasons}


def test_a_break_within_the_measurement_window_is_a_note() -> None:
    before = sessions([80 + i for i in range(10)])
    after = sessions([90 + i for i in range(6)], start=last_day(before) + timedelta(days=40))
    data = before + after
    as_of = last_day(data)
    result = forecast_goal(
        load_goal("150", 8, as_of + timedelta(days=60)),
        history_of(data),
        as_of=as_of,
        gates=fixed_gates(as_of),
    )
    assert result.measurability == Measurability.MEASURABLE
    assert "recent_break" in {item.code for item in result.notes}


def test_a_required_pace_beyond_the_fastest_observed_is_a_note() -> None:
    observations = steady()
    as_of = last_day(observations)
    goal = load_goal("140", 8, deadline=as_of + timedelta(days=28))
    result = forecast_goal(goal, history_of(observations), as_of=as_of, gates=fixed_gates(as_of))
    note = next(item for item in result.notes if item.code == "faster_than_history")
    params = dict(note.params)
    assert params["required_pct"] > params["fastest_pct"]
    assert result.fastest_pace is not None and result.fastest_pace.comparable
    assert result.fastest_pace.pace.pct_per_week == pytest.approx(params["fastest_pct"], abs=0.01)
    assert params["windows"] == result.fastest_pace.windows >= CFG.fastest_min_windows


def test_a_single_session_gives_no_forecast_and_says_why() -> None:
    """Review P3-3: one session has no span, so there is no longest horizon to count from."""
    data = sessions([100])
    as_of = last_day(data) + timedelta(days=3)
    result = forecast_goal(
        load_goal("120", 8, as_of + timedelta(days=30)),
        history_of(data),
        as_of=as_of,
        gates=fixed_gates(as_of),
    )
    assert result.longest_horizon_days == 0
    assert result.forecasts
    for item in result.forecasts:
        assert item.no_change is None and item.reasons[0].code == "single_session"


def test_beyond_the_longest_horizon_counts_from_the_last_session() -> None:
    """Review P3-3: the reason names the last session and the days from it."""
    data = steady(weeks=10)
    as_of = last_day(data) + timedelta(days=5)
    result = forecast_goal(
        load_goal("120", 8, as_of + timedelta(days=70)),
        history_of(data),
        as_of=as_of,
        gates=fixed_gates(as_of),
    )
    beyond = next(
        item
        for item in result.forecasts
        if item.reasons and item.reasons[0].code == "beyond_longest_horizon"
    )
    params = dict(beyond.reasons[0].params)
    assert params["last_on"] == last_day(data).isoformat()
    assert params["days_from_last"] == beyond.days_ahead + 5
    assert params["longest_days"] == result.longest_horizon_days == 63


def test_assistance_above_body_mass_is_not_measurable() -> None:
    """Review P3-14: assistance heavier than the body leaves no load to lift."""
    data = sessions([30, 28, 26, 24, 22, 20, 18, 16], 8, key=ASSISTED)
    mass = BodyMassSeries([BodyMassMeasurement(START, D("80"))], max_age_days=400)
    as_of = last_day(data)
    goal = load_goal("90", 8, as_of + timedelta(days=30), key=ASSISTED)
    result = forecast_goal(
        goal,
        history_of(data, ASSISTED, body_mass=mass),
        as_of=as_of,
        gates=fixed_gates(as_of),
        body_mass=mass,
    )
    assert result.measurability == Measurability.NOT_MEASURABLE
    assert "assistance_above_body_mass" in {item.code for item in result.reasons}
    assert all(item.trend is None for item in result.forecasts)


def test_a_reached_goal_has_no_rep_range_note() -> None:
    """Review P3-5: a reached goal needs no advice about its repetitions."""
    observations = six_to_eight()
    as_of = last_day(observations)
    result = forecast_goal(
        load_goal("80", 1, as_of + timedelta(days=56)),
        history_of(observations),
        as_of=as_of,
        gates=fixed_gates(as_of),
    )
    assert result.status == GoalStatus.REACHED
    assert "target_outside_rep_range" not in {item.code for item in result.notes}


def test_the_fastest_pace_needs_enough_windows_to_compare() -> None:
    """Review P2-4: one or two early fits are not a fastest pace to compare with."""
    observations = steady(weeks=8)
    as_of = last_day(observations)
    goal = load_goal("140", 8, deadline=as_of + timedelta(days=28))
    result = forecast_goal(goal, history_of(observations), as_of=as_of, gates=fixed_gates(as_of))
    assert result.fastest_pace is not None
    assert result.fastest_pace.windows < CFG.fastest_min_windows
    assert not result.fastest_pace.comparable
    assert "faster_than_history" not in {item.code for item in result.notes}


def test_walk_forward_and_gates_stay_fast_on_10000_sets() -> None:
    """Twenty groups with 100 sessions of five sets each."""
    rng = random.Random(7)
    observations: list[SetObservation] = []
    for number in range(20):
        key = group(exercise=f"exercise-{number}")
        for index in range(100):
            day = START + timedelta(days=3 * index)
            load = 60 + 0.2 * index + rng.uniform(-2, 2)
            observations += session(
                day, f"{load:.2f}", [8, 8, 7, 7, 6], key=key, workout=f"w-{number}-{index}"
            )
    assert len(observations) == 10_000
    as_of = last_day(observations)

    def work() -> object:
        histories = build_histories(observations)
        return evaluate_gates({key: item.days for key, item in histories.items()}, as_of)

    assert work().normal.by_horizon[0].forecasts > 0
    cost = relative_cost(work)
    assert cost < GATES_COST_LIMIT, cost


# User addition 2: a target outside the group's current repetition range.


def six_to_eight(weeks: int = 14) -> list[SetObservation]:
    """Sets of 6–8 repetitions around 90 kg; the last three are 6, 7 and 8."""
    reps = [(6, 7, 8)[i % 3] for i in range(weeks)][-weeks:]
    reps = reps[: weeks - 3] + [6, 7, 8]
    loads = [84 + 0.5 * i + (8 - count) * 2.5 for i, count in enumerate(reps)]
    return sessions(loads, reps)


def test_target_outside_rep_range_has_the_spread_and_the_best_measured_result() -> None:
    observations = six_to_eight()
    as_of = last_day(observations)
    goal = load_goal("105", 1, as_of + timedelta(days=56))
    result = forecast_goal(goal, history_of(observations), as_of=as_of, gates=fixed_gates(as_of))
    assert result.rep_range is not None
    assert (result.rep_range.reference, result.rep_range.low, result.rep_range.high) == (7, 5, 9)
    note = next(item for item in result.notes if item.code == "target_outside_rep_range")
    params = dict(note.params)
    assert (params["repetitions"], params["range_low"], params["range_high"]) == (1, 5, 9)
    assert (params["spread_low_pct"], params["spread_high_pct"]) == (0.2, 1.9)
    assert result.conversion_spread == pytest.approx((0.152, 1.900), abs=0.001)
    # The remaining difference is still shown, and the best measured result beside it.
    assert result.target_value == pytest.approx(105.0)
    assert result.required_change is not None
    assert result.best.for_target is not None and result.best.heaviest is not None
    heaviest = max(observations, key=lambda item: item.weight_kg)
    assert result.best.for_target.weight_kg == heaviest.weight_kg
    assert result.best.heaviest == result.best.for_target
    # The note does not change measurability by itself.
    assert result.measurability == Measurability.MEASURABLE


def test_targets_within_the_tolerance_have_no_spread_note() -> None:
    observations = six_to_eight()
    as_of = last_day(observations)
    for reps in (5, 7, 9):
        result = forecast_goal(
            load_goal("100", reps, as_of + timedelta(days=56)),
            history_of(observations),
            as_of=as_of,
            gates=fixed_gates(as_of),
        )
        assert "target_outside_rep_range" not in {item.code for item in result.notes}
        assert result.conversion_spread is None
    above = forecast_goal(
        load_goal("80", 10, as_of + timedelta(days=56)),
        history_of(observations),
        as_of=as_of,
        gates=fixed_gates(as_of),
    )
    assert "target_outside_rep_range" in {item.code for item in above.notes}


def test_best_measured_result_for_a_far_target_uses_sets_with_enough_repetitions() -> None:
    observations = sessions([100, 90, 80], [3, 6, 10])
    as_of = last_day(observations)
    best = best_measured(load_goal("90", 8), history_of(observations), as_of)
    assert best.for_target is not None and best.for_target.weight_kg == 80
    assert best.heaviest is not None and best.heaviest.weight_kg == 100
    none_yet = best_measured(load_goal("90", 12), history_of(observations), as_of)
    assert none_yet.for_target is None and none_yet.heaviest is not None


@pytest.mark.parametrize(
    ("reference", "target", "low", "high"),
    [(7, 1, 0.15, 1.90), (12, 8, -2.44, 8.03), (8, 1, 1.01, 2.25), (6, 10, -7.31, 1.64)],
)
def test_conversion_spread_matches_the_published_curves(
    reference: int, target: int, low: float, high: float
) -> None:
    spread = conversion_spread(reference, target)
    assert spread is not None
    assert spread == pytest.approx((low, high), abs=0.01)
    assert conversion_spread(reference, reference) == pytest.approx((0.0, 0.0), abs=1e-9)


def test_conversion_spread_needs_estimable_repetitions() -> None:
    assert conversion_spread(8, 16) is None


# Plan effectiveness (D11).


def outcome(day: date, decision: Decision | None, result: Result | None) -> TargetOutcome:
    return TargetOutcome(
        generated_on=day,
        performed_on=day + timedelta(days=2) if decision else None,
        decision=decision,
        result=result,
    )


def test_effectiveness_needs_five_evaluated_targets() -> None:
    points = [Point(START + timedelta(days=7 * i), 100.0 + i) for i in range(12)]
    as_of = points[-1].performed_on
    outcomes = [
        outcome(START + timedelta(days=7 * i), Decision.FOLLOWED, Result.MET) for i in range(4)
    ] + [outcome(START + timedelta(days=40), None, None)]
    few = plan_effectiveness(outcomes, points, as_of)
    assert not few.shown and few.evaluated == 4
    outcomes.append(outcome(START + timedelta(days=50), Decision.NOT_FOLLOWED, Result.MISSED))
    outcomes.append(outcome(START + timedelta(days=55), Decision.FOLLOWED, Result.MISSED))
    enough = plan_effectiveness(outcomes, points, as_of)
    assert enough.shown
    assert (enough.evaluated, enough.followed, enough.met_when_followed) == (6, 5, 4)
    assert enough.start == START
    assert enough.level_start == 100.0 and enough.level_now == 110.0
    assert enough.level_change_pct == pytest.approx(10.0)


def test_effectiveness_ignores_targets_after_the_reference_date() -> None:
    points = [Point(START + timedelta(days=7 * i), 100.0) for i in range(4)]
    late = [outcome(START + timedelta(days=60), Decision.FOLLOWED, Result.MET)]
    assert plan_effectiveness(late, points, START + timedelta(days=21)).evaluated == 0


# Package purity.


def test_forecasting_package_has_no_framework_or_orm_imports() -> None:
    allowed = ("ast_app.forecasting", "ast_app.analytics")
    for path in sorted(FORECASTING.glob("*.py")):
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
                    assert module.startswith(allowed) or module == "ast_app.domain", (
                        f"{path.name} imports {module}"
                    )
                else:
                    assert root in sys.stdlib_module_names, f"{path.name} imports {module}"


def test_no_body_mass_is_the_default() -> None:
    observations = steady(weeks=8)
    as_of = last_day(observations)
    result = forecast_goal(
        load_goal("100", 8), history_of(observations), as_of=as_of, gates=fixed_gates(as_of)
    )
    assert result.body_mass is None and NO_BODY_MASS.on(as_of) is None
    assert result.schedule is None and result.required_pace is None
