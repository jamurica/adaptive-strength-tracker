"""Goals: attainment, measurability, level, paces, forecasts, schedule and plan effectiveness.

Everything is computed from the group's history up to the reference date, the owner's gates and the
rules of ``ast-forecast-v1`` (METHODOLOGY "V0.4 goal forecasting"). Nothing is a probability.
"""

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum

from ast_app.analytics import (
    DEFAULT_MODEL,
    NO_BODY_MASS,
    BodyMassMeasurement,
    BodyMassSeries,
    ComparisonKey,
    Decision,
    ModelConfig,
    Result,
)
from ast_app.analytics.estimation import estimate_e1rm
from ast_app.analytics.observations import BODY_MASS_CONVENTIONS
from ast_app.analytics.progression import Reason, reason
from ast_app.domain import LoadingConvention, SetStatus, SetType
from ast_app.forecasting.config import DEFAULT_FORECAST_CONFIG, ForecastConfig
from ast_app.forecasting.evaluation import Gates, PastError, TrendFit, fit_trend
from ast_app.forecasting.series import (
    CountedSet,
    CurrentRange,
    GroupHistory,
    Point,
    break_threshold,
    current_range,
    e1rm_series,
    in_window,
    last_break,
    level,
    rhythm_days,
)
from ast_app.forecasting.stagnation import Stagnation, assess_stagnation

# Set types that can reach a goal (D2): not warm-ups, drop sets or failed attempts.
ATTAINMENT_TYPES = frozenset({SetType.WORKING, SetType.AMRAP, SetType.BACK_OFF})
# Recorded loads within this distance count as the same load in a repetition series.
SAME_LOAD_KG = Decimal("0.01")

CURVES = {
    "epley": lambda n: 1 + n / 30,
    "brzycki": lambda n: 36 / (37 - n),
    "lombardi": lambda n: n**0.10,
}


class GoalType(StrEnum):
    LOAD_FOR_REPS = "load_for_reps"
    REPS_AT_LOAD = "reps_at_load"


class GoalStatus(StrEnum):
    ACTIVE = "active"
    REACHED = "reached"
    EXPIRED = "expired"


class Measurability(StrEnum):
    MEASURABLE = "measurable"
    PARTLY_MEASURABLE = "partly_measurable"
    NOT_MEASURABLE = "not_measurable"


@dataclass(frozen=True, slots=True, kw_only=True)
class GoalSpec:
    """A goal's definition. The load is in the group's recorded convention."""

    key: ComparisonKey
    goal_type: GoalType
    target_load_kg: Decimal | None
    target_repetitions: int
    deadline: date | None = None
    planned_sessions_per_week: int | None = None

    def __post_init__(self) -> None:
        convention = self.key.loading_convention
        if self.target_repetitions < 1:
            raise ValueError("A goal needs at least one repetition.")
        if convention == LoadingConvention.BODYWEIGHT:
            if self.goal_type != GoalType.REPS_AT_LOAD or self.target_load_kg is not None:
                raise ValueError("A bodyweight group has only repetition goals, without a load.")
            return
        if self.target_load_kg is None:
            raise ValueError("This goal needs a load.")
        floor = Decimal(0)
        if convention in {LoadingConvention.ADDED, LoadingConvention.ASSISTANCE}:
            if self.target_load_kg < floor:
                raise ValueError("Added load or assistance cannot be negative.")
        elif self.target_load_kg <= floor:
            raise ValueError("The load must be positive.")

    @property
    def is_load_goal(self) -> bool:
        return self.goal_type == GoalType.LOAD_FOR_REPS


@dataclass(frozen=True, slots=True, kw_only=True)
class MeasuredSet:
    """A logged set: recorded weight in the group's convention and the comparable load."""

    performed_on: date
    workout_id: str
    set_id: str
    weight_kg: Decimal | None
    repetitions: int
    load_kg: Decimal | None


@dataclass(frozen=True, slots=True, kw_only=True)
class BestMeasured:
    # Load goal: the heaviest set with at least R repetitions. Repetition goal: the most
    # repetitions at W or harder. None when no such set exists.
    for_target: MeasuredSet | None
    # The heaviest set at any repetitions (most repetitions on a tie).
    heaviest: MeasuredSet | None


@dataclass(frozen=True, slots=True, kw_only=True)
class SeriesPoint:
    performed_on: date
    value: float
    repetitions: int | None
    low_confidence: bool
    in_range: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class Pace:
    """Change per week in the series' unit (kg or repetitions) and in percent of a level."""

    per_week: float
    pct_per_week: float | None
    origin: date | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class ForecastAt:
    """The two forecasts at one date, with the reasons for what is missing."""

    on: date
    is_deadline: bool
    days_ahead: int
    # Days after the series' last point; the gate is judged at the next evaluated horizon.
    days_from_last: int | None
    gate_horizon: int | None
    no_change: float | None
    trend: float | None
    naive_error: PastError | None
    trend_error: PastError | None
    reasons: tuple[Reason, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class Schedule:
    days_left: int
    rhythm_days: float
    sessions_left: int
    change_per_session: float | None
    planned_sessions_left: int | None
    change_per_planned_session: float | None


@dataclass(frozen=True, slots=True, kw_only=True)
class TargetOutcome:
    """A saved V0.3 target of the group and its evaluated outcome (None while pending)."""

    generated_on: date
    performed_on: date | None
    decision: Decision | None
    result: Result | None


@dataclass(frozen=True, slots=True, kw_only=True)
class Effectiveness:
    shown: bool
    evaluated: int
    followed: int
    met_when_followed: int
    start: date | None
    level_start: float | None
    level_now: float | None
    level_change: float | None
    level_change_pct: float | None
    required: int


@dataclass(frozen=True, slots=True, kw_only=True)
class GoalForecast:
    goal: GoalSpec
    as_of: date
    version: str
    status: GoalStatus
    reached_on: date | None
    reached_late: bool
    reached_by: MeasuredSet | None
    best: BestMeasured
    measurability: Measurability
    reasons: tuple[Reason, ...]
    unit: str
    series: tuple[SeriesPoint, ...]
    low_confidence: bool
    rep_range: CurrentRange | None
    level: float | None
    target_load_kg: Decimal | None
    target_value: float | None
    required_change: float | None
    required_change_pct: float | None
    required_pace: Pace | None
    observed_pace: Pace | None
    pace_reasons: tuple[Reason, ...]
    fastest_pace: Pace | None
    trend_line: tuple[date, float, date, float] | None
    longest_horizon_days: int | None
    forecasts: tuple[ForecastAt, ...]
    gates: Gates
    stagnation: Stagnation
    schedule: Schedule | None
    effectiveness: Effectiveness
    conversion_spread: tuple[float, float] | None = None
    body_mass: BodyMassMeasurement | None = None
    notes: tuple[Reason, ...] = field(default=())


def _hardness(convention: LoadingConvention, weight: Decimal | None) -> Decimal:
    """Larger is harder: less assistance is harder, any bodyweight set is the same."""
    if convention == LoadingConvention.BODYWEIGHT:
        return Decimal(0)
    value = weight if weight is not None else Decimal(0)
    return -value if convention == LoadingConvention.ASSISTANCE else value


def attainment_sets(history: GroupHistory | None, as_of: date) -> list[CountedSet]:
    if history is None:
        return []
    return [
        item
        for item in history.sets
        if item.performed_on <= as_of
        and item.observation.set_type in ATTAINMENT_TYPES
        and item.observation.status == SetStatus.COMPLETED
        and item.observation.repetitions >= 1
    ]


def _measured(item: CountedSet) -> MeasuredSet:
    observation = item.observation
    return MeasuredSet(
        performed_on=observation.performed_on,
        workout_id=observation.workout_id,
        set_id=observation.set_id,
        weight_kg=observation.weight_kg,
        repetitions=observation.repetitions,
        load_kg=item.load.load_kg,
    )


def _at_or_harder(goal: GoalSpec, item: CountedSet) -> bool:
    convention = goal.key.loading_convention
    if convention == LoadingConvention.BODYWEIGHT:
        return True
    assert goal.target_load_kg is not None
    weight = item.observation.weight_kg
    return _hardness(convention, weight) >= _hardness(convention, goal.target_load_kg)


def meets(goal: GoalSpec, item: CountedSet) -> bool:
    """A counted set meets the goal: enough repetitions at the goal's load or harder (D2)."""
    return item.observation.repetitions >= goal.target_repetitions and _at_or_harder(goal, item)


def attainment(
    goal: GoalSpec, history: GroupHistory | None, as_of: date
) -> tuple[date | None, MeasuredSet | None]:
    """The first set that reached the goal on or before as_of."""
    for item in attainment_sets(history, as_of):
        if meets(goal, item):
            return item.performed_on, _measured(item)
    return None, None


def best_measured(goal: GoalSpec, history: GroupHistory | None, as_of: date) -> BestMeasured:
    convention = goal.key.loading_convention
    sets = attainment_sets(history, as_of)

    def heavier(item: CountedSet) -> tuple[Decimal, int, int]:
        return (
            _hardness(convention, item.observation.weight_kg),
            item.observation.repetitions,
            -item.performed_on.toordinal(),
        )

    def more_reps(item: CountedSet) -> tuple[int, Decimal, int]:
        return (
            item.observation.repetitions,
            _hardness(convention, item.observation.weight_kg),
            -item.performed_on.toordinal(),
        )

    if goal.is_load_goal:
        chosen = [item for item in sets if item.observation.repetitions >= goal.target_repetitions]
        target = max(chosen, key=heavier, default=None)
    else:
        chosen = [item for item in sets if _at_or_harder(goal, item)]
        target = max(chosen, key=more_reps, default=None)
    heaviest = max(sets, key=heavier, default=None)
    return BestMeasured(
        for_target=_measured(target) if target else None,
        heaviest=_measured(heaviest) if heaviest else None,
    )


def repetition_series(goal: GoalSpec, history: GroupHistory | None, as_of: date) -> list[Point]:
    """The most repetitions per training date in counted sets at exactly the goal's load."""
    best: dict[date, int] = {}
    for item in attainment_sets(history, as_of):
        if goal.key.loading_convention != LoadingConvention.BODYWEIGHT:
            assert goal.target_load_kg is not None
            weight = item.observation.weight_kg
            weight = weight if weight is not None else Decimal(0)
            if abs(weight - goal.target_load_kg) > SAME_LOAD_KG:
                continue
        day = item.performed_on
        best[day] = max(best.get(day, 0), item.observation.repetitions)
    return [Point(day, float(reps)) for day, reps in sorted(best.items())]


def effective_target_load(goal: GoalSpec, mass: BodyMassMeasurement | None) -> Decimal | None:
    """The comparable load of the target set: recorded, or derived from the body mass."""
    convention = goal.key.loading_convention
    load = goal.target_load_kg
    if load is None:
        return None
    if convention not in BODY_MASS_CONVENTIONS:
        return load
    if mass is None:
        return None
    if convention == LoadingConvention.ADDED:
        return mass.body_mass_kg + load
    value = mass.body_mass_kg - load
    return value if value > 0 else None


def conversion_spread(
    reference: int,
    target: int,
    *,
    strength: ModelConfig = DEFAULT_MODEL,
    curves: Iterable[str] = DEFAULT_FORECAST_CONFIG.conversion_curves,
) -> tuple[float, float] | None:
    """How far a difference between an estimate at ``target`` and one at ``reference`` repetitions
    can be off, in percent of the level, under published repetition curves (P9).

    Under a curve, a person of constant true strength 1 lifts 1 / curve(n) for n repetitions to
    failure. AST's e1RM of that set at the target and at the reference repetitions differ by an
    offset; the remaining difference shown is then off by minus that offset. A positive value
    means the true difference is larger than shown. Returns the lowest and highest over the curves.
    """
    shifts = []
    for name in curves:
        curve = CURVES[name]
        values = []
        for reps in (target, reference):
            estimate = estimate_e1rm(Decimal(1 / curve(reps)), Decimal(reps), strength)
            if estimate is None:
                return None
            values.append(float(estimate.ensemble_kg))
        shifts.append(-100 * (values[0] / values[1] - 1))
    return min(shifts), max(shifts)


def _series_points(
    points: Sequence[Point], found: CurrentRange | None, repetition_goal: bool
) -> tuple[SeriesPoint, ...]:
    return tuple(
        SeriesPoint(
            performed_on=point.performed_on,
            value=point.value,
            repetitions=point.repetitions,
            low_confidence=point.low,
            in_range=repetition_goal or (found is not None and found.contains(point)),
        )
        for point in points
    )


def _fastest_pace(
    points: Sequence[Point], as_of: date, repetition_goal: bool, config: ForecastConfig
) -> Pace | None:
    """The largest trend slope fitted at any training date up to as_of, in percent per week.

    Each fit reads only its trend window: with a fitted line the window holds the last points of
    the current range, so the range and the level come out as from the whole history.
    """
    best: Pace | None = None
    for index, point in enumerate(points):
        if point.performed_on > as_of:
            break
        history = in_window(points[: index + 1], point.performed_on, config.trend_days)
        if repetition_goal:
            usable: Sequence[Point] = history
        else:
            found = current_range(history, config)
            usable = found.points if found else ()
        fit = fit_trend(usable, point.performed_on, config).line
        base = level(usable, config)
        if fit is None or not base:
            continue
        pace = Pace(
            per_week=fit.slope_per_week,
            pct_per_week=100 * fit.slope_per_week / base,
            origin=point.performed_on,
        )
        if best is None or (pace.pct_per_week or 0) > (best.pct_per_week or 0):
            best = pace
    return best


def _pace_reasons(fit: TrendFit, config: ForecastConfig) -> tuple[Reason, ...]:
    if fit.line is not None:
        return ()
    if fit.reason == "short_span":
        return (reason("short_span", span_days=fit.span_days, required=config.trend_span_days),)
    return (
        reason(
            "few_points",
            points=fit.points,
            required=config.trend_points,
            days=config.trend_days,
        ),
    )


def plan_effectiveness(
    outcomes: Iterable[TargetOutcome],
    points: Sequence[Point],
    as_of: date,
    config: ForecastConfig = DEFAULT_FORECAST_CONFIG,
) -> Effectiveness:
    """Saved targets with an evaluated outcome beside the level change over the same period (D11)."""
    evaluated = [
        item
        for item in outcomes
        if item.generated_on <= as_of
        and item.performed_on is not None
        and item.performed_on <= as_of
        and item.decision is not None
    ]
    followed = [item for item in evaluated if item.decision == Decision.FOLLOWED]
    met = sum(item.result == Result.MET for item in followed)
    start = min((item.generated_on for item in evaluated), default=None)
    dated = [point for point in points if point.performed_on <= as_of]
    now = level(dated, config)
    before = level([p for p in dated if p.performed_on <= start], config) if start else None
    change = now - before if now is not None and before is not None else None
    return Effectiveness(
        shown=len(evaluated) >= config.effectiveness_min_targets,
        evaluated=len(evaluated),
        followed=len(followed),
        met_when_followed=met,
        start=start,
        level_start=before,
        level_now=now,
        level_change=change,
        level_change_pct=100 * change / before if change is not None and before else None,
        required=config.effectiveness_min_targets,
    )


def _forecast_dates(goal: GoalSpec, as_of: date, config: ForecastConfig) -> list[tuple[date, bool]]:
    dates = {as_of + timedelta(days=days): False for days in config.display_days}
    if goal.deadline is not None and goal.deadline > as_of:
        dates[goal.deadline] = True
    return sorted(dates.items())


def forecast_goal(
    goal: GoalSpec,
    history: GroupHistory | None,
    *,
    as_of: date,
    gates: Gates,
    body_mass: BodyMassSeries = NO_BODY_MASS,
    outcomes: Iterable[TargetOutcome] = (),
    config: ForecastConfig = DEFAULT_FORECAST_CONFIG,
    strength: ModelConfig = DEFAULT_MODEL,
) -> GoalForecast:
    """Everything the goal page shows, from the group's history up to as_of."""
    if history is not None and history.key != goal.key:
        raise ValueError("The history belongs to another group.")
    key = goal.key
    load_goal = goal.is_load_goal
    reached_on, reached_by = attainment(goal, history, as_of)
    late = bool(reached_on and goal.deadline and reached_on > goal.deadline)
    if reached_on is not None:
        status = GoalStatus.REACHED
    elif goal.deadline is not None and goal.deadline < as_of:
        status = GoalStatus.EXPIRED
    else:
        status = GoalStatus.ACTIVE
    best = best_measured(goal, history, as_of)
    training_dates = history.training_dates if history else ()

    # The series, the points that may enter the level and the trend, and the current range.
    found: CurrentRange | None = None
    low_confidence = False
    if load_goal:
        e1rm = e1rm_series(history.days if history else (), as_of, config)
        points = list(e1rm.points)
        found = current_range(points, config)
        usable = list(found.points) if found else []
        low_confidence = e1rm.low_confidence
    else:
        points = repetition_series(goal, history, as_of)
        usable = list(points)
    current = level(usable, config)

    # Measurability (P7).
    blocking: list[Reason] = []
    partial: list[Reason] = []
    notes: list[Reason] = []
    if key.loading_convention == LoadingConvention.UNKNOWN:
        blocking.append(reason("unknown_convention"))
    max_reps = int(strength.normal_max_effective_reps)
    if load_goal and goal.target_repetitions > max_reps:
        blocking.append(
            reason("reps_above_estimation_range", repetitions=goal.target_repetitions, max=max_reps)
        )
    mass = body_mass.on(as_of)
    if load_goal and key.loading_convention in BODY_MASS_CONVENTIONS and mass is None:
        blocking.append(reason("no_body_mass", max_age_days=body_mass.max_age_days))
    if status == GoalStatus.EXPIRED:
        blocking.append(reason("deadline_passed", deadline=goal.deadline.isoformat()))  # type: ignore[union-attr]
    recent = in_window(usable, as_of, config.measurable_days)
    if len(recent) < config.measurable_points:
        every = in_window(points, as_of, config.measurable_days)
        if load_goal and found is not None and len(every) >= config.measurable_points:
            partial.append(
                reason(
                    "rep_range_changed",
                    changed_on=found.changed_on.isoformat() if found.changed_on else None,
                    previous_repetitions=found.previous_repetitions,
                    repetitions=found.reference,
                    points=len(recent),
                    required=config.measurable_points,
                )
            )
        else:
            partial.append(
                reason(
                    "few_sessions",
                    points=len(recent),
                    required=config.measurable_points,
                    days=config.measurable_days,
                )
            )
    rhythm = rhythm_days(training_dates, as_of, config)
    threshold = break_threshold(rhythm, config)
    if usable and (as_of - usable[-1].performed_on).days > threshold:
        partial.append(
            reason(
                "no_recent_session",
                last_on=usable[-1].performed_on.isoformat(),
                days=(as_of - usable[-1].performed_on).days,
                break_after_days=round(threshold, 2),
            )
        )
    if blocking:
        measurability = Measurability.NOT_MEASURABLE
    elif partial:
        measurability = Measurability.PARTLY_MEASURABLE
    else:
        measurability = Measurability.MEASURABLE

    if low_confidence:
        notes.append(reason("low_confidence_series"))
    gap = last_break(training_dates, as_of, threshold)
    if gap is not None and (as_of - gap[1]).days < config.measurable_days:
        notes.append(
            reason(
                "recent_break",
                last_before=gap[0].isoformat(),
                resumed_on=gap[1].isoformat(),
                days=(gap[1] - gap[0]).days,
            )
        )
    spread = None
    if (
        load_goal
        and found is not None
        and abs(goal.target_repetitions - found.reference) > config.rep_tolerance
    ):
        spread = conversion_spread(
            found.reference,
            goal.target_repetitions,
            strength=strength,
            curves=config.conversion_curves,
        )
        notes.append(
            reason(
                "target_outside_rep_range",
                repetitions=goal.target_repetitions,
                range_low=found.low,
                range_high=found.high,
                reference=found.reference,
                spread_low_pct=round(spread[0], 1) if spread else None,
                spread_high_pct=round(spread[1], 1) if spread else None,
            )
        )

    # Target, required change and paces.
    target_load = None
    target_value: float | None = None
    if load_goal:
        target_load = effective_target_load(goal, mass)
        if target_load is not None and goal.target_repetitions <= max_reps:
            estimate = estimate_e1rm(target_load, Decimal(goal.target_repetitions), strength)
            target_value = float(estimate.ensemble_kg) if estimate else None
    else:
        target_value = float(goal.target_repetitions)
    required = required_pct = None
    if target_value is not None and current is not None:
        required = target_value - current
        required_pct = 100 * required / current if current else None
    required_pace = None
    if required is not None and goal.deadline is not None and goal.deadline > as_of:
        weeks = (goal.deadline - as_of).days / 7
        required_pace = Pace(
            per_week=required / weeks,
            pct_per_week=100 * required / weeks / current if current else None,
        )
    fit = fit_trend(usable, as_of, config)
    observed = None
    if fit.line is not None:
        observed = Pace(
            per_week=fit.line.slope_per_week,
            pct_per_week=100 * fit.line.slope_per_week / current if current else None,
        )
    fastest = _fastest_pace(points, as_of, not load_goal, config)
    if (
        required_pace is not None
        and required_pace.pct_per_week is not None
        and required_pace.pct_per_week > 0
        and fastest is not None
        and fastest.pct_per_week is not None
        and required_pace.pct_per_week > fastest.pct_per_week
    ):
        notes.append(
            reason(
                "faster_than_history",
                required_pct=round(required_pace.pct_per_week, 2),
                fastest_pct=round(fastest.pct_per_week, 2),
            )
        )

    # Forecasts at the deadline and at the display dates.
    longest = None
    if usable:
        span = (usable[-1].performed_on - usable[0].performed_on).days
        longest = min(config.max_horizon_days, span)
    forecasts = []
    for on, is_deadline in _forecast_dates(goal, as_of, config):
        forecasts.append(
            _forecast_at(
                on,
                is_deadline,
                as_of=as_of,
                usable=usable,
                current=current,
                longest=longest,
                fit=fit,
                gates=gates,
                load_goal=load_goal,
                measurable=measurability == Measurability.MEASURABLE,
                config=config,
            )
        )
    trend_line = None
    shown = [item for item in forecasts if item.trend is not None]
    if fit.line is not None and shown:
        end = max(item.on for item in shown)
        trend_line = (fit.line.first, fit.line.at(fit.line.first), end, fit.line.at(end))

    schedule = None
    if goal.deadline is not None and goal.deadline >= as_of:
        days_left = (goal.deadline - as_of).days
        sessions = math.floor(days_left / rhythm)
        planned = goal.planned_sessions_per_week
        planned_left = math.floor(days_left * planned / 7) if planned else None
        schedule = Schedule(
            days_left=days_left,
            rhythm_days=rhythm,
            sessions_left=sessions,
            change_per_session=required / sessions if required is not None and sessions else None,
            planned_sessions_left=planned_left,
            change_per_planned_session=(
                required / planned_left if required is not None and planned_left else None
            ),
        )

    stagnation = assess_stagnation(
        history or GroupHistory(key=key, days=(), training_dates=(), sets=()), as_of, config
    )
    return GoalForecast(
        goal=goal,
        as_of=as_of,
        version=config.version,
        status=status,
        reached_on=reached_on,
        reached_late=late,
        reached_by=reached_by,
        best=best,
        measurability=measurability,
        reasons=tuple(blocking + partial),
        unit="kg" if load_goal else "reps",
        series=_series_points(points, found, not load_goal),
        low_confidence=low_confidence,
        rep_range=found,
        level=current,
        target_load_kg=target_load,
        target_value=target_value,
        required_change=required,
        required_change_pct=required_pct,
        required_pace=required_pace,
        observed_pace=observed,
        pace_reasons=_pace_reasons(fit, config),
        fastest_pace=fastest,
        trend_line=trend_line,
        longest_horizon_days=longest,
        forecasts=tuple(forecasts),
        gates=gates,
        stagnation=stagnation,
        schedule=schedule,
        effectiveness=plan_effectiveness(outcomes, usable, as_of, config),
        conversion_spread=spread,
        body_mass=mass if load_goal and key.loading_convention in BODY_MASS_CONVENTIONS else None,
        notes=tuple(notes),
    )


def _forecast_at(
    on: date,
    is_deadline: bool,
    *,
    as_of: date,
    usable: Sequence[Point],
    current: float | None,
    longest: int | None,
    fit: TrendFit,
    gates: Gates,
    load_goal: bool,
    measurable: bool,
    config: ForecastConfig,
) -> ForecastAt:
    days_ahead = (on - as_of).days
    if not usable or current is None or longest is None:
        return ForecastAt(
            on=on,
            is_deadline=is_deadline,
            days_ahead=days_ahead,
            days_from_last=None,
            gate_horizon=None,
            no_change=None,
            trend=None,
            naive_error=None,
            trend_error=None,
            reasons=(reason("no_points"),),
        )
    from_last = (on - usable[-1].performed_on).days
    judged = gates.judged_at(from_last)
    base = {
        "on": on,
        "is_deadline": is_deadline,
        "days_ahead": days_ahead,
        "days_from_last": from_last,
        "gate_horizon": judged.horizon if judged else None,
    }
    if from_last > longest:
        return ForecastAt(
            **base,
            no_change=None,
            trend=None,
            naive_error=None,
            trend_error=None,
            reasons=(reason("beyond_longest_horizon", longest_days=longest),),
        )
    naive_error = judged.naive if load_goal and judged and judged.evidence else None
    why: Reason | None = None
    if not load_goal:
        why = reason("trend_not_validated")
    elif not measurable:
        why = reason("goal_not_measurable")
    elif fit.line is None:
        why = reason("no_trend", why=fit.reason)
    elif judged is None:
        why = reason("beyond_evaluated_horizons", longest_days=config.horizons[-1])
    elif not judged.evidence:
        why = reason(
            "gate_no_evidence",
            horizon=judged.horizon,
            forecasts=judged.forecasts,
            groups=judged.groups_with_minimum,
            target_dates=judged.target_dates,
        )
    elif not judged.passes:
        why = reason(
            "gate_not_passed",
            horizon=judged.horizon,
            skill=round(judged.skill, 3) if judged.skill is not None else None,
            required=config.gate_skill,
        )
    if why is not None:
        return ForecastAt(
            **base,
            no_change=current,
            trend=None,
            naive_error=naive_error,
            trend_error=None,
            reasons=(why,),
        )
    assert fit.line is not None and judged is not None
    return ForecastAt(
        **base,
        no_change=current,
        trend=fit.line.at(on),
        naive_error=naive_error,
        trend_error=judged.trend,
    )
