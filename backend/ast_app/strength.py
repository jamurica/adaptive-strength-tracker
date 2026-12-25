"""Read-only personal records and strength estimates per exercise.

This module only reads the current workout snapshot and body measurements, turns them into plain
observations and passes them to the pure ``ast_app.analytics`` package. Nothing is stored, so
edits and deletions change the next response. Decimal results are rounded only here: kg values
to 0.01, ratios to 0.001.
"""

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from ast_app.analytics import (
    Analysis,
    ComparisonKey,
    E1RMEstimate,
    Exclusion,
    GroupAnalysis,
    ModelConfig,
    PersonalRecord,
    RecordEvidence,
    RecordMetric,
    SessionHistory,
    SetStrength,
    analyze,
)
from ast_app.catalog import get_catalog_exercise
from ast_app.config import Settings
from ast_app.database import get_session
from ast_app.domain import Execution, LoadingConvention
from ast_app.identity import CurrentUserId
from ast_app.observation_store import equipment_names, load_body_mass, load_observations
from ast_app.schemas import APIModel
from ast_app.workouts import get_workout

router = APIRouter(tags=["Strength analytics"])
DatabaseSession = Annotated[Session, Depends(get_session)]
# The record windows the API offers. The analytics package accepts any window of one day or more.
Window = Literal["all", "30", "90", "365"]
KG = Decimal("0.01")
RATIO = Decimal("0.001")
UNITS: dict[RecordMetric, Literal["kg", "reps", "ratio"]] = {
    RecordMetric.REPS_AT_WEIGHT: "reps",
    RecordMetric.RELATIVE_STRENGTH: "ratio",
}


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def quantized(value: Decimal, step: Decimal = KG) -> Decimal:
    return value.quantize(step, rounding=ROUND_HALF_UP)


def rounded(value: Decimal, step: Decimal = KG) -> float:
    return float(quantized(value, step))


def optional_kg(value: Decimal | None) -> float | None:
    return rounded(value) if value is not None else None


class ModelRead(APIModel):
    version: str
    formulas: list[str]
    ensemble: str
    normal_max_effective_reps: float
    low_confidence_max_effective_reps: float
    body_mass_max_age_days: int


class ComparisonGroupRead(APIModel):
    exercise_id: UUID
    equipment_id: UUID | None
    equipment_name: str | None
    loading_convention: LoadingConvention
    execution: Execution
    load_basis: Literal["recorded", "effective"]


class EstimateRead(APIModel):
    """Model output, not a measurement. Divergence is not a confidence interval."""

    load_kg: float
    effective_repetitions: float
    epley_kg: float
    brzycki_kg: float
    ensemble_kg: float
    model_divergence_kg: float
    confidence: Literal["normal", "low"]


class RecordHolderRead(APIModel):
    workout_id: UUID
    performed_on: date
    set_ids: list[UUID]
    value: float
    recorded_weight_kg: float | None
    repetitions: int | None
    body_mass_kg: float | None
    estimate: EstimateRead | None


class PreviousResultRead(APIModel):
    value: float
    performed_on: date
    body_mass_kg: float | None


class RecordRead(APIModel):
    metric: RecordMetric
    kind: Literal["measured", "estimated"]
    unit: Literal["kg", "reps", "ratio"]
    at_weight_kg: float | None
    at_repetitions: int | None
    value: float
    performed_on: date
    previous: PreviousResultRead | None
    # The difference of the rounded value and the rounded previous value, so it adds up.
    improvement: float | None
    # True when the same recorded weight and repetitions gave a better effective-load result
    # only because body mass changed.
    improvement_from_body_mass_only: bool
    holders: list[RecordHolderRead]


class ExclusionRead(APIModel):
    reason: Exclusion
    sets: int


class GroupRecordsRead(APIModel):
    group: ComparisonGroupRead
    records: list[RecordRead]
    excluded: list[ExclusionRead]


class SetStrengthRead(APIModel):
    workout_id: UUID
    set_id: UUID
    performed_on: date
    recorded_weight_kg: float | None
    load_kg: float | None
    body_mass_kg: float | None
    repetitions: int
    rir: float | None
    raw: EstimateRead | None
    rir_adjusted: EstimateRead | None
    notes: list[Exclusion]


class GroupStrengthRead(APIModel):
    group: ComparisonGroupRead
    sets: list[SetStrengthRead]
    excluded: list[ExclusionRead]


class AnalysisHeader(APIModel):
    exercise_id: UUID
    exercise_name: str
    as_of: date
    window: Window
    window_start: date | None
    model: ModelRead


class RecordsResponse(AnalysisHeader):
    groups: list[GroupRecordsRead]


class StrengthResponse(AnalysisHeader):
    groups: list[GroupStrengthRead]


class WorkoutExerciseRecordsRead(APIModel):
    exercise_name: str
    group: ComparisonGroupRead
    # No counted set of this group is older than the workout, so nothing could be improved.
    first_time: bool
    records: list[RecordRead]


class WorkoutRecordsResponse(APIModel):
    """The current records that one workout set by improving an earlier result."""

    workout_id: UUID
    title: str
    performed_on: date
    model: ModelRead
    exercises: list[WorkoutExerciseRecordsRead]


def strength_model(settings: Settings) -> ModelConfig:
    return ModelConfig(body_mass_max_age_days=settings.body_mass_max_age_days)


def window_days(window: Window) -> int | None:
    return None if window == "all" else int(window)


def require_calendar_span(as_of: date, *, days_before: int = 0, days_after: int = 0) -> None:
    """Return 422 unless every day the request needs around as_of exists (years 1 to 9999).

    Without this check, date arithmetic near the ends of the calendar raises OverflowError (500).
    """
    try:
        as_of - timedelta(days=days_before)
        as_of + timedelta(days=days_after)
    except OverflowError as error:
        raise HTTPException(
            422, "Choose a reference date that leaves room for the selected weeks or window."
        ) from error


def require_window(as_of: date, window: Window) -> None:
    days = window_days(window)
    require_calendar_span(as_of, days_before=days - 1 if days is not None else 0)


def run_analysis(
    session: Session,
    settings: Settings,
    exercise_id: UUID,
    as_of: date | None,
    window: Window,
    *,
    user_id: str,
) -> tuple[str, str, Analysis, dict[str, str]]:
    exercise = get_catalog_exercise(session, exercise_id)
    reference = as_of or date.today()
    require_window(reference, window)
    config = strength_model(settings)
    analysis = analyze(
        load_observations(session, user_id=user_id, as_of=reference, exercise_id=exercise.id),
        as_of=reference,
        window_days=window_days(window),
        body_mass=load_body_mass(session, config.body_mass_max_age_days, user_id=user_id),
        config=config,
    )
    names = equipment_names(
        session, (group.key.equipment_id for group in analysis.groups), user_id=user_id
    )
    return exercise.id, exercise.canonical_name, analysis, names


def model_read(config: ModelConfig) -> ModelRead:
    return ModelRead(
        version=config.version,
        formulas=list(config.formulas),
        ensemble=config.ensemble,
        normal_max_effective_reps=float(config.normal_max_effective_reps),
        low_confidence_max_effective_reps=float(config.low_confidence_max_effective_reps),
        body_mass_max_age_days=config.body_mass_max_age_days,
    )


def header(
    exercise_id: str, name: str, analysis: Analysis | SessionHistory, window: Window
) -> dict:
    return {
        "exercise_id": exercise_id,
        "exercise_name": name,
        "as_of": analysis.as_of,
        "window": window,
        "window_start": analysis.window_start,
        "model": model_read(analysis.model),
    }


def key_read(key: ComparisonKey, names: dict[str, str]) -> ComparisonGroupRead:
    return ComparisonGroupRead(
        exercise_id=key.exercise_id,
        equipment_id=key.equipment_id,
        equipment_name=names.get(key.equipment_id) if key.equipment_id else None,
        loading_convention=key.loading_convention,
        execution=key.execution,
        load_basis=key.load_basis.value,
    )


def group_read(group: GroupAnalysis, names: dict[str, str]) -> ComparisonGroupRead:
    return key_read(group.key, names)


def exclusions_read(group: GroupAnalysis) -> list[ExclusionRead]:
    return [ExclusionRead(reason=reason, sets=count) for reason, count in group.excluded]


def estimate_read(estimate: E1RMEstimate | None) -> EstimateRead | None:
    if estimate is None:
        return None
    return EstimateRead(
        load_kg=rounded(estimate.load_kg),
        effective_repetitions=float(estimate.effective_repetitions),
        epley_kg=rounded(estimate.epley_kg),
        brzycki_kg=rounded(estimate.brzycki_kg),
        ensemble_kg=rounded(estimate.ensemble_kg),
        model_divergence_kg=rounded(estimate.model_divergence_kg),
        confidence=estimate.confidence.value,
    )


def record_read(record: PersonalRecord) -> RecordRead:
    unit = UNITS.get(record.metric, "kg")
    step = RATIO if unit == "ratio" else KG

    def holder(entry: RecordEvidence) -> RecordHolderRead:
        return RecordHolderRead(
            workout_id=entry.workout_id,
            performed_on=entry.performed_on,
            set_ids=list(entry.set_ids),
            value=rounded(entry.value, step),
            recorded_weight_kg=optional_kg(entry.recorded_weight_kg),
            repetitions=entry.repetitions,
            body_mass_kg=optional_kg(entry.body_mass_kg),
            estimate=estimate_read(entry.estimate),
        )

    previous = record.previous
    value = quantized(record.value, step)
    previous_read = None
    improvement = None
    if previous is not None:
        previous_value = quantized(previous.value, step)
        previous_read = PreviousResultRead(
            value=float(previous_value),
            performed_on=previous.performed_on,
            body_mass_kg=optional_kg(previous.evidence.body_mass_kg),
        )
        improvement = float(value - previous_value)
    return RecordRead(
        metric=record.metric,
        kind=record.kind.value,
        unit=unit,
        at_weight_kg=optional_kg(record.at_weight_kg),
        at_repetitions=record.at_repetitions,
        value=float(value),
        performed_on=record.performed_on,
        previous=previous_read,
        improvement=improvement,
        improvement_from_body_mass_only=record.improvement_from_body_mass_only,
        holders=[holder(entry) for entry in record.holders],
    )


def newest_first(strengths: tuple[SetStrength, ...]) -> list[SetStrength]:
    """Newest training date first, keeping the recorded set order within each workout."""
    return sorted(
        strengths,
        key=lambda item: (
            -item.observation.performed_on.toordinal(),
            item.observation.workout_id,
            item.observation.order,
        ),
    )


def strength_read(strength: SetStrength) -> SetStrengthRead:
    observation, load = strength.observation, strength.load
    return SetStrengthRead(
        workout_id=observation.workout_id,
        set_id=observation.set_id,
        performed_on=observation.performed_on,
        recorded_weight_kg=optional_kg(load.recorded_kg),
        load_kg=optional_kg(load.load_kg),
        body_mass_kg=optional_kg(load.body_mass.body_mass_kg) if load.body_mass else None,
        repetitions=observation.repetitions,
        rir=float(observation.rir) if observation.rir is not None else None,
        raw=estimate_read(strength.raw),
        rir_adjusted=estimate_read(strength.rir_adjusted),
        notes=list(strength.notes),
    )


@router.get("/exercises/{exercise_id}/records")
def exercise_records(
    exercise_id: UUID,
    session: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
    user_id: CurrentUserId,
    as_of: Annotated[date | None, Query()] = None,
    window: Window = "all",
) -> RecordsResponse:
    """Personal records per comparison group. Estimated records are marked ``kind: estimated``."""
    exercise_id_text, name, analysis, names = run_analysis(
        session, settings, exercise_id, as_of, window, user_id=user_id
    )
    return RecordsResponse(
        **header(exercise_id_text, name, analysis, window),
        groups=[
            GroupRecordsRead(
                group=group_read(group, names),
                records=[record_read(record) for record in group.records],
                excluded=exclusions_read(group),
            )
            for group in analysis.groups
        ],
    )


@router.get("/exercises/{exercise_id}/strength")
def exercise_strength(
    exercise_id: UUID,
    session: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
    user_id: CurrentUserId,
    as_of: Annotated[date | None, Query()] = None,
    window: Window = "all",
) -> StrengthResponse:
    """Per-set raw and RIR-adjusted e1RM estimates, newest training date first."""
    exercise_id_text, name, analysis, names = run_analysis(
        session, settings, exercise_id, as_of, window, user_id=user_id
    )
    return StrengthResponse(
        **header(exercise_id_text, name, analysis, window),
        groups=[
            GroupStrengthRead(
                group=group_read(group, names),
                sets=[strength_read(item) for item in newest_first(group.strength)],
                excluded=exclusions_read(group),
            )
            for group in analysis.groups
        ],
    )


def set_by(record: PersonalRecord, workout_id: str, performed_on: date) -> bool:
    """Whether the workout reached the record first and by its sets, not by a change of body mass."""
    return (
        record.previous is not None
        and not record.improvement_from_body_mass_only
        and record.performed_on == performed_on
        and any(
            entry.workout_id == workout_id and entry.performed_on == performed_on
            for entry in record.holders
        )
    )


@router.get("/workouts/{workout_id}/records")
def workout_records(
    workout_id: UUID,
    session: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
    user_id: CurrentUserId,
) -> WorkoutRecordsResponse:
    """The records that this workout set and still holds, in the order of its exercises.

    A first result is not a record here: it improves nothing. A draft has no counted sets.
    """
    workout = get_workout(session, workout_id, user_id=user_id)
    reference = max(date.today(), workout.performed_on)
    config = strength_model(settings)
    body_mass = load_body_mass(session, config.body_mass_max_age_days, user_id=user_id)
    entries = {entry.exercise_id: entry.exercise.canonical_name for entry in workout.exercises}
    found: list[tuple[str, GroupAnalysis]] = []
    for exercise_id, name in entries.items():
        analysis = analyze(
            load_observations(session, user_id=user_id, as_of=reference, exercise_id=exercise_id),
            as_of=reference,
            body_mass=body_mass,
            config=config,
        )
        found += [
            (name, group)
            for group in analysis.groups
            if any(item.observation.workout_id == workout.id for item in group.strength)
        ]
    names = equipment_names(
        session, (group.key.equipment_id for _name, group in found), user_id=user_id
    )
    return WorkoutRecordsResponse(
        workout_id=workout.id,
        title=workout.title,
        performed_on=workout.performed_on,
        model=model_read(config),
        exercises=[
            WorkoutExerciseRecordsRead(
                exercise_name=name,
                group=group_read(group, names),
                first_time=all(
                    item.observation.performed_on >= workout.performed_on for item in group.strength
                ),
                records=[
                    record_read(record)
                    for record in group.records
                    if set_by(record, workout.id, workout.performed_on)
                ],
            )
            for name, group in found
        ],
    )
