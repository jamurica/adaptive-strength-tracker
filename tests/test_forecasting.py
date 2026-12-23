"""V0.4 checkpoint 2: the pure forecasting package (rules ast-forecast-v1) on synthetic histories."""

import ast
import importlib.util
import random
import sys
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path
from types import ModuleType

import pytest
from ast_app.analytics import (
    NO_BODY_MASS,
    BodyMassMeasurement,
    BodyMassSeries,
    Decision,
    Result,
    SetObservation,
)
from ast_app.config import ROOT_DIR
from ast_app.domain import LoadingConvention, SetStatus, SetType
from ast_app.forecasting import (
    DEFAULT_FORECAST_CONFIG,
    ForecastConfig,
    Gate,
    Gates,
    GoalSpec,
    GoalStatus,
    GoalType,
    Measurability,
    PastError,
    Point,
    StagnationState,
    TargetOutcome,
    assess_stagnation,
    attainment,
    best_measured,
    build_histories,
    conversion_spread,
    current_range,
    e1rm_series,
    evaluate_gates,
    fit_trend,
    forecast_goal,
    gate,
    is_active,
    level,
    plan_effectiveness,
    repetition_series,
    walk_forward,
)
from test_progression import START, group, session

CFG = DEFAULT_FORECAST_CONFIG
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


def fixed_gates(as_of: date, *, skill: float | None = 0.5, forecasts: int = 30) -> Gates:
    """Gates with chosen evidence and skill at every horizon."""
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
                skill=skill,
                naive=past(horizon, 3.0),
                trend=past(horizon, 1.5),
                config=CFG,
            )
            for horizon in CFG.horizons
        ),
        config=CFG,
    )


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
    assert point.low is not None and point.low.repetitions == 12 and point.low.low
    assert len(history.sets) == 3  # Two working sets and the 12-rep set; no warm-up or failure.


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


# Walk-forward evaluation, against the research replay.


@pytest.fixture(scope="module")
def fr() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "forecast_replay", ROOT_DIR / "research" / "forecast_replay.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["forecast_replay"] = module
    spec.loader.exec_module(module)
    return module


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


@pytest.mark.parametrize("seed", range(12))
def test_walk_forward_equals_the_research_naive_and_linear_84_range(
    fr: ModuleType, seed: int
) -> None:
    """Without low-confidence points the accepted trend is the replay's linear_84_range."""
    observations, measurements = random_history(random.Random(seed))
    body_mass = BodyMassSeries(measurements, max_age_days=30)
    as_of = last_day(observations)
    histories = build_histories(observations, body_mass=body_mass)
    ours = walk_forward({key: item.days for key, item in histories.items()}, as_of)
    theirs = fr.replay(fr.session_points(observations, body_mass=body_mass), variant=fr.N10)
    assert ours
    assert len(ours) == len(theirs)
    for mine, other in zip(ours, theirs, strict=True):
        assert (mine.key, mine.horizon, mine.origin, mine.target) == (
            other.key,
            other.horizon,
            other.origin,
            other.target,
        )
        assert mine.observed == other.observed
        assert mine.naive == other.predictions["naive"]
        expected = other.predictions["linear_84_range"]
        assert (mine.trend is None) == (expected is None)
        if expected is not None:
            assert mine.trend == pytest.approx(expected, rel=1e-12)
    for horizon in CFG.horizons:
        mine, other = gate(ours, horizon), fr.gate(theirs, horizon)
        assert (mine.forecasts, mine.groups_with_minimum, mine.target_dates) == (
            other.forecasts,
            other.groups_with_minimum,
            other.target_dates,
        )
        assert mine.evidence == other.evidence and mine.passes == other.passes
        if other.skill is None:
            assert mine.skill is None
        else:
            assert mine.skill == pytest.approx(other.skill, rel=1e-9)


def test_gates_are_judged_at_the_nearest_longer_horizon() -> None:
    gates = fixed_gates(START)
    assert gates.judged_at(1).horizon == 14
    assert gates.judged_at(14).horizon == 14
    assert gates.judged_at(40).horizon == 56
    assert gates.judged_at(182).horizon == 182
    assert gates.judged_at(183) is None


def test_the_gate_needs_evidence_and_skill() -> None:
    weak = fixed_gates(START, forecasts=19).by_horizon[0]
    assert not weak.evidence and not weak.passes
    poor = fixed_gates(START, skill=0.05).by_horizon[0]
    assert poor.evidence and not poor.passes
    assert fixed_gates(START).by_horizon[0].passes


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
    assert at_deadline.gate_horizon == 84
    assert at_deadline.no_change == result.level
    assert at_deadline.trend == pytest.approx(
        result.level + 60 / 7 * result.observed_pace.per_week, rel=0.01
    )
    assert at_deadline.naive_error == past(84, 3.0)
    assert at_deadline.trend_error == past(84, 1.5)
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
        assert (item.naive_error is None) == (code == "gate_no_evidence")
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
        assert item.naive_error is None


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
    assert result.fastest_pace is not None
    assert result.fastest_pace.pct_per_week == pytest.approx(params["fastest_pct"], abs=0.01)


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
