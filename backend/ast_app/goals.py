"""Goals, goal forecasts, saved forecasts and stagnation (V0.4, rules ``ast-forecast-v1``).

GET responses compute everything from the owner's current history and write nothing
(DECISIONS 013). A forecast is saved only on request (D13). The rules live in the pure
``ast_app.forecasting`` package; values are rounded only here. Nothing is a probability.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal, Self
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from ast_app.analytics import NO_BODY_MASS, BodyMassSeries, ComparisonKey, ModelConfig, Result
from ast_app.analytics import Decision as TargetDecision
from ast_app.catalog import resolve_exercise
from ast_app.config import Settings
from ast_app.database import get_session
from ast_app.domain import Execution, GoalRecordStatus, LoadingConvention
from ast_app.equipment import find_equipment
from ast_app.forecasting import (
    DEFAULT_FORECAST_CONFIG,
    Effectiveness,
    FastestPace,
    ForecastAt,
    ForecastConfig,
    Gate,
    GateSet,
    GoalForecast,
    GoalSpec,
    GoalType,
    GroupHistory,
    Measurability,
    MeasuredSet,
    Pace,
    PastError,
    TargetOutcome,
    assess_stagnation,
    build_histories,
    evaluate_gates,
    forecast_goal,
    is_active,
)
from ast_app.identity import CurrentUserId
from ast_app.models import Goal, GoalForecastSnapshot, Recommendation
from ast_app.observation_store import (
    equipment_names,
    exercise_names,
    load_body_mass,
    load_observations,
)
from ast_app.progression import (
    ReasonRead,
    StagnationRead,
    live_outcome,
    model_version,
    observations_by_key,
    optional_round,
    reasons_read,
    stagnation_read,
    stored_key,
)
from ast_app.schemas import APIModel, CalendarDate, LoadKg, Note, Revision
from ast_app.strength import get_settings, optional_kg, require_calendar_span, strength_model
from ast_app.training import NamedGroupRead, named_key_read

router = APIRouter(tags=["Goals"])
DatabaseSession = Annotated[Session, Depends(get_session)]
AppSettings = Annotated[Settings, Depends(get_settings)]
CONFIG: ForecastConfig = DEFAULT_FORECAST_CONFIG
GoalRepetitions = Annotated[int, Field(strict=True, ge=1, le=100)]
Priority = Annotated[int, Field(strict=True, ge=1, le=3)]
SessionsPerWeek = Annotated[int, Field(strict=True, ge=1, le=14)]
RECORDED = {LoadingConvention.TOTAL, LoadingConvention.PER_HAND, LoadingConvention.PER_SIDE}
# The walk-forward looks up to the longest horizon and its target window after an origin.
DAYS_AFTER = CONFIG.horizons[-1] + CONFIG.target_window_days
GoalState = Literal["active", "reached", "expired", "abandoned"]


# Input.


class GoalInput(APIModel):
    """A goal of one comparison group. The load is in the group's recorded convention."""

    exercise_id: UUID
    equipment_id: UUID | None = None
    loading_convention: LoadingConvention
    execution: Execution
    goal_type: GoalType
    target_load_kg: LoadKg | None = None
    target_repetitions: GoalRepetitions
    deadline: CalendarDate | None = None
    priority: Priority = 2
    planned_sessions_per_week: SessionsPerWeek | None = None
    notes: Note | None = None

    @model_validator(mode="after")
    def check_target(self) -> Self:
        convention = self.loading_convention
        if convention == LoadingConvention.BODYWEIGHT:
            if self.goal_type != GoalType.REPS_AT_LOAD:
                raise ValueError("A bodyweight group has only repetition goals.")
            if self.target_load_kg is not None:
                raise ValueError("A bodyweight goal has no load.")
        elif self.target_load_kg is None:
            raise ValueError("Enter the load of the goal.")
        elif convention not in {LoadingConvention.ADDED, LoadingConvention.ASSISTANCE}:
            if self.target_load_kg <= 0:
                raise ValueError("The load must be above 0 kg.")
        if self.target_load_kg is not None and not (self.target_load_kg * 100).is_integer():
            raise ValueError("Enter the load in steps of 0.01 kg.")
        return self


class GoalPreviewInput(GoalInput):
    as_of: CalendarDate | None = None


class GoalUpdate(GoalInput):
    status: GoalRecordStatus
    revision: Revision


class SnapshotInput(APIModel):
    as_of: CalendarDate | None = None


# Output.


class GoalRead(APIModel):
    id: UUID
    group: NamedGroupRead
    goal_type: GoalType
    target_load_kg: float | None
    target_repetitions: int
    deadline: date | None
    priority: int
    planned_sessions_per_week: int | None
    status: GoalRecordStatus
    notes: str | None
    created_at: datetime
    updated_at: datetime
    revision: int


class MeasuredSetRead(APIModel):
    """A logged set: measured, never estimated."""

    performed_on: date
    workout_id: UUID
    set_id: UUID
    weight_kg: float | None
    repetitions: int
    # The comparable load: recorded, or derived from body mass for bodyweight conventions.
    load_kg: float | None


class BestRead(APIModel):
    for_target: MeasuredSetRead | None
    heaviest: MeasuredSetRead | None


class RepRangeRead(APIModel):
    reference: int
    low: int
    high: int
    changed_on: date | None
    previous_repetitions: int | None


class SeriesPointRead(APIModel):
    performed_on: date
    value: float
    repetitions: int | None
    low_confidence: bool
    in_range: bool


class PaceRead(APIModel):
    per_week: float
    pct_per_week: float | None
    origin: date | None


class FastestPaceRead(PaceRead):
    """The fastest fitted pace so far, with the windows it is taken from (review P2-4)."""

    windows: int
    first_origin: date
    last_origin: date
    # Enough windows to compare a required pace with it.
    comparable: bool


class PastErrorRead(APIModel):
    """How wrong past forecasts at this horizon were, in percent of the observed value."""

    horizon: int
    median_pct: float
    p80_pct: float
    mae_pct: float
    bias_pct: float
    forecasts: int
    groups: int
    target_dates: int


class GateGroupRead(APIModel):
    group: NamedGroupRead
    forecasts: int


class GateRead(APIModel):
    horizon: int
    forecasts: int
    groups: int
    groups_with_minimum: int
    target_dates: int
    per_group: list[GateGroupRead]
    # Skill of the trend against naive and against the median of the last points (P2-3).
    skill: float | None
    skill_median: float | None
    evidence: bool
    passes: bool
    naive_error: PastErrorRead | None
    median_error: PastErrorRead | None
    trend_error: PastErrorRead | None


class GateRulesRead(APIModel):
    forecasts: int
    groups: int
    group_forecasts: int
    target_dates: int
    skill: float
    reference_models: list[str]
    target_window_days: int
    # The fastest observed pace is compared only with this many windows over this span (P2-4).
    fastest_windows: int
    fastest_span_days: int


class ForecastAtRead(APIModel):
    on: date
    is_deadline: bool
    days_ahead: int
    days_from_last: int | None
    gate_horizon: int | None
    no_change: float | None
    trend: float | None
    # Past error of the no-change line (the median of the last points) and of the trend.
    no_change_error: PastErrorRead | None
    trend_error: PastErrorRead | None
    reasons: list[ReasonRead]


class TrendLineRead(APIModel):
    start_on: date
    start_value: float
    end_on: date
    end_value: float


class ScheduleRead(APIModel):
    days_left: int
    rhythm_days: float
    rhythm_default: bool
    sessions_left: int
    change_per_session: float | None
    planned_sessions_left: int | None
    change_per_planned_session: float | None


class EffectivenessRead(APIModel):
    """Saved targets beside the level change: an association in the owner's history (D11)."""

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


class SpreadRead(APIModel):
    """How far the remaining difference may be off under published repetition curves (P9)."""

    low_pct: float
    high_pct: float


class GoalSummaryRead(GoalRead):
    as_of: date
    state: GoalState
    reached_on: date | None
    reached_late: bool
    measurability: Measurability
    reasons: list[ReasonRead]
    notes_codes: list[ReasonRead]
    unit: Literal["kg", "reps"]
    best: BestRead
    level: float | None
    level_points: int
    target_value: float | None
    required_change: float | None
    required_change_pct: float | None
    required_pace: PaceRead | None
    observed_pace: PaceRead | None
    stagnation: StagnationRead


class GoalPreviewRead(APIModel):
    as_of: date
    state: GoalState
    reached_on: date | None
    measurability: Measurability
    reasons: list[ReasonRead]
    notes_codes: list[ReasonRead]
    unit: Literal["kg", "reps"]
    best: BestRead
    level: float | None
    level_points: int
    target_value: float | None
    required_change: float | None
    required_change_pct: float | None
    rep_range: RepRangeRead | None
    low_confidence: bool
    conversion_spread: SpreadRead | None


class GoalForecastRead(APIModel):
    goal: GoalRead
    as_of: date
    version: str
    strength_version: str
    state: GoalState
    reached_on: date | None
    reached_late: bool
    reached_by: MeasuredSetRead | None
    measurability: Measurability
    reasons: list[ReasonRead]
    notes_codes: list[ReasonRead]
    unit: Literal["kg", "reps"]
    best: BestRead
    low_confidence: bool
    series: list[SeriesPointRead]
    rep_range: RepRangeRead | None
    level: float | None
    level_points: int
    target_load_kg: float | None
    target_value: float | None
    required_change: float | None
    required_change_pct: float | None
    required_pace: PaceRead | None
    observed_pace: PaceRead | None
    pace_reasons: list[ReasonRead]
    fastest_pace: FastestPaceRead | None
    trend_line: TrendLineRead | None
    longest_horizon_days: int | None
    forecasts: list[ForecastAtRead]
    # The confidence class whose forecasts the gates pool (P2-5).
    gate_class: Literal["normal", "low_confidence"]
    gates: list[GateRead]
    gate_rules: GateRulesRead
    stagnation: StagnationRead
    schedule: ScheduleRead | None
    effectiveness: EffectivenessRead
    conversion_spread: SpreadRead | None
    body_mass_kg: float | None


class SnapshotRead(APIModel):
    id: UUID
    goal_id: UUID
    generated_on: date
    created_at: datetime
    version: str
    snapshot: dict


class StagnationGroupRead(APIModel):
    group: NamedGroupRead
    stagnation: StagnationRead


class StagnationResponse(APIModel):
    as_of: date
    version: str
    groups: list[StagnationGroupRead]


# Conversion.


def r2(value: float | None) -> float | None:
    return optional_round(value, 2)


def measured_read(item: MeasuredSet | None) -> MeasuredSetRead | None:
    if item is None:
        return None
    return MeasuredSetRead(
        performed_on=item.performed_on,
        workout_id=item.workout_id,
        set_id=item.set_id,
        weight_kg=optional_kg(item.weight_kg),
        repetitions=item.repetitions,
        load_kg=optional_kg(item.load_kg),
    )


def pace_read(item: Pace | None) -> PaceRead | None:
    if item is None:
        return None
    return PaceRead(
        per_week=round(item.per_week, 3),
        pct_per_week=r2(item.pct_per_week),
        origin=item.origin,
    )


def fastest_read(item: FastestPace | None) -> FastestPaceRead | None:
    if item is None:
        return None
    return FastestPaceRead(
        per_week=round(item.pace.per_week, 3),
        pct_per_week=r2(item.pace.pct_per_week),
        origin=item.pace.origin,
        windows=item.windows,
        first_origin=item.first_origin,
        last_origin=item.last_origin,
        comparable=item.comparable,
    )


def past_error_read(item: PastError | None) -> PastErrorRead | None:
    if item is None:
        return None
    return PastErrorRead(
        horizon=item.horizon,
        median_pct=round(item.median_pct, 2),
        p80_pct=round(item.p80_pct, 2),
        mae_pct=round(item.mae_pct, 2),
        bias_pct=round(item.bias_pct, 2),
        forecasts=item.forecasts,
        groups=item.groups,
        target_dates=item.target_dates,
    )


def gate_read(item: Gate, names: "Names") -> GateRead:
    return GateRead(
        horizon=item.horizon,
        forecasts=item.forecasts,
        groups=item.groups,
        groups_with_minimum=item.groups_with_minimum,
        target_dates=item.target_dates,
        per_group=[
            GateGroupRead(group=names.group(key), forecasts=count) for key, count in item.per_group
        ],
        skill=optional_round(item.skill, 3),
        skill_median=optional_round(item.skill_median, 3),
        evidence=item.evidence,
        passes=item.passes,
        naive_error=past_error_read(item.naive) if item.evidence else None,
        median_error=past_error_read(item.median) if item.evidence else None,
        trend_error=past_error_read(item.trend) if item.evidence else None,
    )


def forecast_at_read(item: ForecastAt) -> ForecastAtRead:
    return ForecastAtRead(
        on=item.on,
        is_deadline=item.is_deadline,
        days_ahead=item.days_ahead,
        days_from_last=item.days_from_last,
        gate_horizon=item.gate_horizon,
        no_change=r2(item.no_change),
        trend=r2(item.trend),
        no_change_error=past_error_read(item.no_change_error),
        trend_error=past_error_read(item.trend_error),
        reasons=reasons_read(item.reasons),
    )


def effectiveness_read(item: Effectiveness) -> EffectivenessRead:
    return EffectivenessRead(
        shown=item.shown,
        evaluated=item.evaluated,
        followed=item.followed,
        met_when_followed=item.met_when_followed,
        start=item.start,
        level_start=r2(item.level_start),
        level_now=r2(item.level_now),
        level_change=r2(item.level_change),
        level_change_pct=r2(item.level_change_pct),
        required=item.required,
    )


def state_of(row_status: str | None, result: GoalForecast) -> GoalState:
    if row_status == GoalRecordStatus.ABANDONED:
        return "abandoned"
    return result.status.value


def spread_read(result: GoalForecast) -> SpreadRead | None:
    if result.conversion_spread is None:
        return None
    low, high = result.conversion_spread
    return SpreadRead(low_pct=round(low, 2), high_pct=round(high, 2))


def range_read(result: GoalForecast) -> RepRangeRead | None:
    found = result.rep_range
    if found is None:
        return None
    return RepRangeRead(
        reference=found.reference,
        low=found.low,
        high=found.high,
        changed_on=found.changed_on,
        previous_repetitions=found.previous_repetitions,
    )


def common_fields(result: GoalForecast, row_status: str | None) -> dict:
    return {
        "as_of": result.as_of,
        "state": state_of(row_status, result),
        "reached_on": result.reached_on,
        "measurability": result.measurability,
        "reasons": reasons_read(result.reasons),
        "notes_codes": reasons_read(result.notes),
        "unit": result.unit,
        "best": BestRead(
            for_target=measured_read(result.best.for_target),
            heaviest=measured_read(result.best.heaviest),
        ),
        "level": r2(result.level),
        "level_points": result.level_points,
        "target_value": r2(result.target_value),
        "required_change": r2(result.required_change),
        "required_change_pct": r2(result.required_change_pct),
    }


# Context: everything one request reads of the owner.


@dataclass
class Names:
    exercises: dict[str, str]
    devices: dict[str, str]

    def group(self, key: ComparisonKey) -> NamedGroupRead:
        return named_key_read(key, self.exercises, self.devices)


@dataclass
class Context:
    as_of: date
    histories: dict[ComparisonKey, GroupHistory]
    body_mass: BodyMassSeries
    strength: ModelConfig
    grouped: dict
    session: Session
    user_id: str
    _gates: GateSet | None = None

    @property
    def gates(self) -> GateSet:
        """The owner's gates of both classes at as_of, computed once per request when needed."""
        if self._gates is None:
            self._gates = evaluate_gates(
                {key: item.days for key, item in self.histories.items()}, self.as_of, CONFIG
            )
        return self._gates

    def outcomes(self, key: ComparisonKey) -> list[TargetOutcome]:
        rows = self.session.scalars(
            select(Recommendation).where(
                Recommendation.user_id == self.user_id,
                Recommendation.exercise_id == key.exercise_id,
            )
        )
        result = []
        for row in rows:
            if stored_key(row) != key:
                continue
            outcome = live_outcome(row, self.grouped)
            manual = row.outcome.manual_decision if row.outcome else None
            decision = manual or (outcome.decision if outcome else None)
            result.append(
                TargetOutcome(
                    generated_on=row.generated_on,
                    performed_on=outcome.performed_on if outcome else None,
                    decision=TargetDecision(decision) if decision and outcome else None,
                    result=Result(outcome.result) if outcome else None,
                )
            )
        return result

    def forecast(self, spec: GoalSpec, *, with_gates: bool = True) -> GoalForecast:
        gates = self.gates if with_gates else GateSet.empty(self.as_of, CONFIG)
        return forecast_goal(
            spec,
            self.histories.get(spec.key),
            as_of=self.as_of,
            gates=gates,
            body_mass=self.body_mass,
            outcomes=self.outcomes(spec.key),
            config=CONFIG,
            strength=self.strength,
        )


def reference_date(as_of: date | None) -> date:
    reference = as_of or date.today()
    require_calendar_span(reference, days_before=CONFIG.trend_days, days_after=DAYS_AFTER)
    return reference


def load_context(session: Session, settings: Settings, *, user_id: str, as_of: date) -> Context:
    observations = load_observations(session, user_id=user_id, as_of=date.max)
    body_mass = (
        load_body_mass(session, settings.body_mass_max_age_days, user_id=user_id)
        if observations
        else NO_BODY_MASS
    )
    strength = strength_model(settings)
    dated = [item for item in observations if item.performed_on <= as_of]
    return Context(
        as_of=as_of,
        histories=build_histories(dated, body_mass=body_mass, strength=strength),
        body_mass=body_mass,
        strength=strength,
        grouped=observations_by_key(observations),
        session=session,
        user_id=user_id,
    )


def names_for(session: Session, keys: Iterable[ComparisonKey], *, user_id: str) -> Names:
    keys = list(keys)
    return Names(
        exercises=exercise_names(session, (key.exercise_id for key in keys)),
        devices=equipment_names(session, (key.equipment_id for key in keys), user_id=user_id),
    )


def goal_key(row: Goal | GoalInput) -> ComparisonKey:
    return ComparisonKey(
        exercise_id=str(row.exercise_id),
        equipment_id=str(row.equipment_id) if row.equipment_id else None,
        loading_convention=LoadingConvention(row.loading_convention),
        execution=Execution(row.execution),
    )


def goal_spec(row: Goal | GoalInput) -> GoalSpec:
    load = row.target_load_kg
    return GoalSpec(
        key=goal_key(row),
        goal_type=GoalType(row.goal_type),
        target_load_kg=Decimal(str(load)) if load is not None else None,
        target_repetitions=row.target_repetitions,
        deadline=row.deadline,
        planned_sessions_per_week=row.planned_sessions_per_week,
    )


def goal_read(row: Goal, names: Names) -> GoalRead:
    return GoalRead(
        id=row.id,
        group=names.group(goal_key(row)),
        goal_type=GoalType(row.goal_type),
        target_load_kg=row.target_load_kg,
        target_repetitions=row.target_repetitions,
        deadline=row.deadline,
        priority=row.priority,
        planned_sessions_per_week=row.planned_sessions_per_week,
        status=GoalRecordStatus(row.status),
        notes=row.notes,
        created_at=row.created_at,
        updated_at=row.updated_at,
        revision=row.revision,
    )


def summary_read(row: Goal, context: Context, names: Names) -> GoalSummaryRead:
    result = context.forecast(goal_spec(row), with_gates=False)
    return GoalSummaryRead(
        **goal_read(row, names).model_dump(),
        **common_fields(result, row.status),
        reached_late=result.reached_late,
        required_pace=pace_read(result.required_pace),
        observed_pace=pace_read(result.observed_pace),
        stagnation=stagnation_read(result.stagnation),
    )


def forecast_read(
    row: Goal, context: Context, names: Names, settings: Settings
) -> GoalForecastRead:
    result = context.forecast(goal_spec(row))
    trend = result.trend_line
    gate_keys = {key for item in result.gates.by_horizon for key, _ in item.per_group}
    gate_names = names_for(context.session, gate_keys | {goal_key(row)}, user_id=context.user_id)
    return GoalForecastRead(
        goal=goal_read(row, names),
        version=result.version,
        strength_version=strength_model(settings).version,
        **common_fields(result, row.status),
        reached_late=result.reached_late,
        reached_by=measured_read(result.reached_by),
        low_confidence=result.low_confidence,
        series=[
            SeriesPointRead(
                performed_on=item.performed_on,
                value=round(item.value, 2),
                repetitions=item.repetitions,
                low_confidence=item.low_confidence,
                in_range=item.in_range,
            )
            for item in result.series
        ],
        rep_range=range_read(result),
        target_load_kg=optional_kg(result.target_load_kg),
        required_pace=pace_read(result.required_pace),
        observed_pace=pace_read(result.observed_pace),
        pace_reasons=reasons_read(result.pace_reasons),
        fastest_pace=fastest_read(result.fastest_pace),
        trend_line=(
            TrendLineRead(
                start_on=trend[0],
                start_value=round(trend[1], 2),
                end_on=trend[2],
                end_value=round(trend[3], 2),
            )
            if trend
            else None
        ),
        longest_horizon_days=result.longest_horizon_days,
        forecasts=[forecast_at_read(item) for item in result.forecasts],
        gate_class="low_confidence" if result.gates.low_confidence else "normal",
        gates=[gate_read(item, gate_names) for item in result.gates.by_horizon],
        gate_rules=GateRulesRead(
            forecasts=CONFIG.gate_forecasts,
            groups=CONFIG.gate_groups,
            group_forecasts=CONFIG.gate_group_forecasts,
            target_dates=CONFIG.gate_target_dates,
            skill=CONFIG.gate_skill,
            reference_models=list(CONFIG.gate_reference_models),
            target_window_days=CONFIG.target_window_days,
            fastest_windows=CONFIG.fastest_min_windows,
            fastest_span_days=CONFIG.fastest_min_span_days,
        ),
        stagnation=stagnation_read(result.stagnation),
        schedule=(
            ScheduleRead(
                days_left=result.schedule.days_left,
                rhythm_days=round(result.schedule.rhythm_days, 2),
                rhythm_default=result.schedule.rhythm_default,
                sessions_left=result.schedule.sessions_left,
                change_per_session=r2(result.schedule.change_per_session),
                planned_sessions_left=result.schedule.planned_sessions_left,
                change_per_planned_session=r2(result.schedule.change_per_planned_session),
            )
            if result.schedule
            else None
        ),
        effectiveness=effectiveness_read(result.effectiveness),
        conversion_spread=spread_read(result),
        body_mass_kg=optional_kg(result.body_mass.body_mass_kg) if result.body_mass else None,
    )


# Lookups and writes.


def get_goal(session: Session, goal_id: UUID, *, user_id: str) -> Goal:
    row = session.scalar(select(Goal).where(Goal.id == str(goal_id), Goal.user_id == user_id))
    if row is None:
        raise HTTPException(404, "Goal not found.")
    return row


def checked_group(session: Session, payload: GoalInput, *, user_id: str) -> str:
    """The exercise the goal belongs to, after merges. The equipment must be the owner's."""
    exercise = resolve_exercise(session, payload.exercise_id)
    if exercise is None:
        raise HTTPException(404, "Exercise not found.")
    if payload.equipment_id is not None:
        if find_equipment(session, payload.equipment_id, user_id=user_id) is None:
            raise HTTPException(404, "Equipment not found.")
    return exercise.id


def apply_goal(row: Goal, payload: GoalInput, exercise_id: str) -> None:
    row.exercise_id = exercise_id
    row.equipment_id = str(payload.equipment_id) if payload.equipment_id else None
    row.loading_convention = payload.loading_convention
    row.execution = payload.execution
    row.goal_type = payload.goal_type
    row.target_load_kg = payload.target_load_kg
    row.target_repetitions = payload.target_repetitions
    row.deadline = payload.deadline
    row.priority = payload.priority
    row.planned_sessions_per_week = payload.planned_sessions_per_week
    row.notes = payload.notes


def ordered(rows: Sequence[Goal]) -> list[Goal]:
    """Active first, then by priority, the nearest deadline and the creation time."""
    return sorted(
        rows,
        key=lambda row: (
            row.status != GoalRecordStatus.ACTIVE,
            row.priority,
            row.deadline or date.max,
            row.created_at,
        ),
    )


# Endpoints.


@router.get("/goals")
def list_goals(
    session: DatabaseSession,
    settings: AppSettings,
    user_id: CurrentUserId,
    as_of: Annotated[date | None, Query()] = None,
) -> list[GoalSummaryRead]:
    reference = reference_date(as_of)
    rows = ordered(list(session.scalars(select(Goal).where(Goal.user_id == user_id))))
    if not rows:
        return []
    context = load_context(session, settings, user_id=user_id, as_of=reference)
    names = names_for(session, (goal_key(row) for row in rows), user_id=user_id)
    return [summary_read(row, context, names) for row in rows]


@router.post("/goals/preview")
def preview_goal(
    payload: GoalPreviewInput,
    session: DatabaseSession,
    settings: AppSettings,
    user_id: CurrentUserId,
) -> GoalPreviewRead:
    """Measurability and the starting point while the form is filled in. Writes nothing."""
    reference = reference_date(payload.as_of)
    exercise_id = checked_group(session, payload, user_id=user_id)
    spec = goal_spec(payload.model_copy(update={"exercise_id": UUID(exercise_id)}))
    context = load_context(session, settings, user_id=user_id, as_of=reference)
    result = context.forecast(spec, with_gates=False)
    return GoalPreviewRead(
        **common_fields(result, None),
        rep_range=range_read(result),
        low_confidence=result.low_confidence,
        conversion_spread=spread_read(result),
    )


@router.post("/goals", status_code=201)
def create_goal(
    payload: GoalInput,
    session: DatabaseSession,
    settings: AppSettings,
    user_id: CurrentUserId,
) -> GoalSummaryRead:
    reference = reference_date(None)
    exercise_id = checked_group(session, payload, user_id=user_id)
    row = Goal(user_id=user_id)
    apply_goal(row, payload, exercise_id)
    session.add(row)
    session.flush()
    context = load_context(session, settings, user_id=user_id, as_of=reference)
    result = summary_read(row, context, names_for(session, [goal_key(row)], user_id=user_id))
    session.commit()
    return result


@router.get("/goals/{goal_id}")
def read_goal(
    goal_id: UUID,
    session: DatabaseSession,
    settings: AppSettings,
    user_id: CurrentUserId,
    as_of: Annotated[date | None, Query()] = None,
) -> GoalSummaryRead:
    row = get_goal(session, goal_id, user_id=user_id)
    context = load_context(session, settings, user_id=user_id, as_of=reference_date(as_of))
    return summary_read(row, context, names_for(session, [goal_key(row)], user_id=user_id))


@router.put("/goals/{goal_id}")
def update_goal(
    goal_id: UUID,
    payload: GoalUpdate,
    session: DatabaseSession,
    settings: AppSettings,
    user_id: CurrentUserId,
) -> GoalSummaryRead:
    row = get_goal(session, goal_id, user_id=user_id)
    if row.revision != payload.revision:
        raise HTTPException(409, "The goal changed. Reload it and try again.")
    exercise_id = checked_group(session, payload, user_id=user_id)
    apply_goal(row, payload, exercise_id)
    row.status = payload.status
    row.revision += 1
    session.flush()
    context = load_context(session, settings, user_id=user_id, as_of=reference_date(None))
    result = summary_read(row, context, names_for(session, [goal_key(row)], user_id=user_id))
    session.commit()
    return result


@router.delete("/goals/{goal_id}", status_code=204)
def delete_goal(goal_id: UUID, session: DatabaseSession, user_id: CurrentUserId) -> Response:
    session.delete(get_goal(session, goal_id, user_id=user_id))
    session.commit()
    return Response(status_code=204)


@router.get("/goals/{goal_id}/forecast")
def goal_forecast(
    goal_id: UUID,
    session: DatabaseSession,
    settings: AppSettings,
    user_id: CurrentUserId,
    as_of: Annotated[date | None, Query()] = None,
) -> GoalForecastRead:
    row = get_goal(session, goal_id, user_id=user_id)
    context = load_context(session, settings, user_id=user_id, as_of=reference_date(as_of))
    names = names_for(session, [goal_key(row)], user_id=user_id)
    return forecast_read(row, context, names, settings)


def snapshot_read(row: GoalForecastSnapshot) -> SnapshotRead:
    return SnapshotRead(
        id=row.id,
        goal_id=row.goal_id,
        generated_on=row.generated_on,
        created_at=row.created_at,
        version=row.model_version.version,
        snapshot=row.snapshot,
    )


@router.post("/goals/{goal_id}/forecast-snapshots", status_code=201)
def save_snapshot(
    goal_id: UUID,
    payload: SnapshotInput,
    session: DatabaseSession,
    settings: AppSettings,
    user_id: CurrentUserId,
) -> SnapshotRead:
    """Save what the goal page shows on the reference date, so it can be compared later (D13)."""
    row = get_goal(session, goal_id, user_id=user_id)
    reference = reference_date(payload.as_of)
    context = load_context(session, settings, user_id=user_id, as_of=reference)
    names = names_for(session, [goal_key(row)], user_id=user_id)
    content = forecast_read(row, context, names, settings).model_dump(mode="json")
    content["config_hash"] = CONFIG.payload_hash()
    saved = GoalForecastSnapshot(
        goal_id=row.id,
        model_version=model_version(session, CONFIG, kind="forecast"),
        generated_on=reference,
        snapshot=content,
    )
    session.add(saved)
    session.flush()
    result = snapshot_read(saved)
    session.commit()
    return result


@router.get("/goals/{goal_id}/forecast-snapshots")
def list_snapshots(
    goal_id: UUID, session: DatabaseSession, user_id: CurrentUserId
) -> list[SnapshotRead]:
    row = get_goal(session, goal_id, user_id=user_id)
    rows = session.scalars(
        select(GoalForecastSnapshot)
        .where(GoalForecastSnapshot.goal_id == row.id)
        .order_by(GoalForecastSnapshot.generated_on.desc(), GoalForecastSnapshot.created_at.desc())
    )
    return [snapshot_read(item) for item in rows]


@router.get("/analytics/stagnation")
def stagnation(
    session: DatabaseSession,
    settings: AppSettings,
    user_id: CurrentUserId,
    as_of: Annotated[date | None, Query()] = None,
) -> StagnationResponse:
    """The stagnation state of every active group (D9), as facts."""
    reference = reference_date(as_of)
    context = load_context(session, settings, user_id=user_id, as_of=reference)
    active = [key for key, item in context.histories.items() if is_active(item, reference, CONFIG)]
    names = names_for(session, active, user_id=user_id)
    return StagnationResponse(
        as_of=reference,
        version=CONFIG.version,
        groups=[
            StagnationGroupRead(
                group=names.group(key),
                stagnation=stagnation_read(assess_stagnation(context.histories[key], reference)),
            )
            for key in active
        ],
    )
