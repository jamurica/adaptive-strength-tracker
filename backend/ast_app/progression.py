"""Next-session targets (V0.3, Mode A), saved targets with their outcomes, and repetition ranges.

GET responses compute targets and outcomes from the current snapshot and write nothing
(DECISIONS 013). Saving targets is an explicit request that stores one snapshot per group with a
target (DECISIONS 047). Outcomes are evaluated live; a save and a manual decision also store them
(DECISIONS 051). The rules live in the pure ``ast_app.analytics`` package. Decimal results are
rounded only here, to 0.01.
"""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import replace
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Annotated, Any, Literal, Self
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from ast_app.analytics import (
    DEFAULT_PROGRESSION_CONFIG,
    NO_TARGET,
    Action,
    ComparisonKey,
    Decision,
    Outcome,
    ProgressionConfig,
    RangeSource,
    Reason,
    RepRange,
    Result,
    SavedRange,
    SetObservation,
    Target,
    WarmUp,
    evaluate_outcome,
    next_session,
    resolve_rep_range,
    snapshot,
)
from ast_app.analytics import Recommendation as Proposal
from ast_app.analytics.progression import build_sessions
from ast_app.catalog import get_catalog_exercise
from ast_app.config import Settings
from ast_app.database import get_session
from ast_app.domain import (
    Execution,
    LoadingConvention,
    ProfileName,
    RecommendationStatus,
    SetStatus,
    SetType,
)
from ast_app.forecasting import (
    DEFAULT_FORECAST_CONFIG,
    ForecastConfig,
    Stagnation,
    StagnationState,
    assess_stagnation,
    build_histories,
)
from ast_app.identity import CurrentUserId
from ast_app.models import (
    ModelVersion,
    ProgressionRepRange,
    Recommendation,
    RecommendationOutcome,
    utc_now,
)
from ast_app.observation_store import (
    device_profiles,
    equipment_names,
    exercise_names,
    exercise_profiles,
    load_body_mass,
    load_observations,
    workout_titles,
)
from ast_app.planning import PlanConfig
from ast_app.planning.profiles import progression_rules
from ast_app.schemas import APIModel
from ast_app.strength import optional_kg, rounded, strength_model
from ast_app.training import NamedGroupRead, named_key_read
from ast_app.user_settings import OwnerSettings

router = APIRouter(prefix="/progression", tags=["Progression"])
DatabaseSession = Annotated[Session, Depends(get_session)]
CONFIG: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG
# Exercises with a set in so many days are listed with the range they use.
TRAINED_DAYS = 365
FORECAST: ForecastConfig = DEFAULT_FORECAST_CONFIG
RepCount = Annotated[int, Field(strict=True, ge=1, le=CONFIG.max_repetitions)]
ParamRead = bool | int | float | str | None


class ReasonRead(APIModel):
    """One step of the explanation: a code the frontend renders, with its values."""

    code: str
    params: dict[str, ParamRead]


class WarmUpRead(APIModel):
    load_kg: float
    repetitions: int


class TargetRead(APIModel):
    # Recorded value: per hand, added kg or assistance kg as the convention says. Null: bodyweight.
    load_kg: float | None
    sets: int
    rep_low: int
    rep_high: int
    target_reps: int
    target_rir: float
    warm_ups: list[WarmUpRead]


class RepRangeUsedRead(APIModel):
    low: int
    high: int
    source: RangeSource
    # The training profile sets it: one with ranges of its own sets those of all exercises.
    from_profile: bool = False


class SetRead(APIModel):
    set_type: SetType
    status: SetStatus
    weight_kg: float | None
    repetitions: int
    rir: float | None
    muscular_failure: bool | None


class LastSessionRead(APIModel):
    workout_id: UUID
    workout_title: str | None
    performed_on: date
    # Position of the exercise within the workout, for ordering a printed list.
    position: int
    working_load_kg: float | None
    discomfort: int | None
    sets: list[SetRead]


class RhythmRead(APIModel):
    gaps: list[int]
    rhythm_days: float
    gap_after_days: float
    break_after_days: float
    active_until_days: float
    days_since_last: int | None


class StagnationRead(APIModel):
    """Descriptive stagnation of a group (ast-forecast-v2): facts, never advice."""

    state: StagnationState
    # Why it was not assessed; null when assessed.
    reason: str | None
    sessions: int
    noise_band_pct: float | None
    noise_floor_pct: float | None
    noise_limit_pct: float | None
    level_now_kg: float | None
    level_before_kg: float | None
    change_pct: float | None
    sessions_since_best: int | None
    last_best_on: date | None
    value_low_kg: float | None
    value_high_kg: float | None
    low_confidence: bool
    # Why "not stalled": recent_best or level_rise; null otherwise.
    not_stalled_by: str | None
    resumed_on: date | None
    last_session_on: date | None
    break_after_days: float | None


class SavedTargetRead(APIModel):
    id: UUID
    generated_on: date
    created_at: datetime
    action: Action
    target: TargetRead
    matches_live: bool


class GroupTargetRead(APIModel):
    group: NamedGroupRead
    action: Action
    target: TargetRead | None
    reasons: list[ReasonRead]
    rep_range: RepRangeUsedRead
    last_session: LastSessionRead | None
    rhythm: RhythmRead
    saved: SavedTargetRead | None
    stagnation: StagnationRead


class NextSessionRead(APIModel):
    as_of: date
    version: str
    # The owner's training profile now.
    profile: ProfileName
    strength_version: str
    # Groups ordered by their last workout, oldest first, then by the exercise's position in it.
    groups: list[GroupTargetRead]


class OutcomeRead(APIModel):
    """The group's next session after the target was saved, compared with the target."""

    status: Literal["pending", "evaluated"]
    workout_id: UUID | None
    workout_title: str | None
    performed_on: date | None
    computed_decision: Decision | None
    manual_decision: Decision | None
    # The manual decision when set, else the computed one.
    decision: Decision | None
    result: Result | None
    load_kg: float | None
    sets: int | None
    repetitions: list[int]
    rir: list[float | None]
    discomfort: int | None
    stored_at: datetime | None


class RecommendationRead(APIModel):
    id: UUID
    group: NamedGroupRead
    generated_on: date
    created_at: datetime
    status: RecommendationStatus
    version: str
    action: Action
    target: TargetRead
    rep_range: RepRangeUsedRead
    reasons: list[ReasonRead]
    # Null for a superseded target, which never gets an outcome.
    outcome: OutcomeRead | None


class RecommendationDetailRead(RecommendationRead):
    inputs: dict[str, Any]


class SaveTargetsInput(APIModel):
    as_of: date | None = None


class SaveTargetsRead(APIModel):
    generated_on: date
    saved: list[RecommendationRead]
    superseded: int
    evaluated: int


class DecisionInput(APIModel):
    decision: Decision | None


class RepRangeInput(APIModel):
    rep_min: RepCount
    rep_max: RepCount

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.rep_min >= self.rep_max:
            raise ValueError("The lower bound must be below the upper bound.")
        return self


class RepRangeRead(APIModel):
    exercise_id: UUID
    exercise_name: str
    rep_min: int
    rep_max: int
    updated_at: datetime


# Conversion of pure results.


def param_read(value: object) -> ParamRead:
    if isinstance(value, Decimal):
        return rounded(value)
    if isinstance(value, (bool, int, float, str)) or value is None:
        return value
    return str(value)


def reasons_read(reasons: Iterable[Reason]) -> list[ReasonRead]:
    return [
        ReasonRead(code=item.code, params={k: param_read(v) for k, v in item.values.items()})
        for item in reasons
    ]


class RangeInUseRead(APIModel):
    """The range that a target for an exercise gets now, and where it comes from."""

    exercise_id: UUID
    exercise_name: str
    low: int
    high: int
    source: Literal["own", "profile", "default"]


def target_read(target: Target) -> TargetRead:
    return TargetRead(
        load_kg=optional_kg(target.load_kg),
        sets=target.sets,
        rep_low=target.rep_low,
        rep_high=target.rep_high,
        target_reps=target.target_reps,
        target_rir=rounded(target.target_rir),
        warm_ups=[
            WarmUpRead(load_kg=rounded(item.load_kg), repetitions=item.repetitions)
            for item in target.warm_ups
        ],
    )


def set_read(observation: SetObservation) -> SetRead:
    return SetRead(
        set_type=observation.set_type,
        status=observation.status,
        weight_kg=optional_kg(observation.weight_kg),
        repetitions=observation.repetitions,
        rir=optional_kg(observation.rir),
        muscular_failure=observation.muscular_failure,
    )


def last_session_read(proposal: Proposal, titles: dict[str, str]) -> LastSessionRead | None:
    last = proposal.last_session
    if last is None:
        return None
    return LastSessionRead(
        workout_id=last.workout_id,
        workout_title=titles.get(last.workout_id),
        performed_on=last.performed_on,
        position=min((item.order for item in last.sets), default=(0, 0))[0],
        working_load_kg=optional_kg(last.working_load),
        discomfort=last.discomfort,
        sets=[set_read(item) for item in last.sets],
    )


def rhythm_read(proposal: Proposal) -> RhythmRead:
    rhythm = proposal.rhythm
    return RhythmRead(
        gaps=list(rhythm.gaps),
        rhythm_days=rounded(rhythm.days),
        gap_after_days=rounded(rhythm.gap_after),
        break_after_days=rounded(rhythm.break_after),
        active_until_days=rounded(rhythm.active_until),
        days_since_last=proposal.days_since_last,
    )


def optional_round(value: float | None, digits: int = 2) -> float | None:
    return round(value, digits) if value is not None else None


def stagnation_read(item: Stagnation) -> StagnationRead:
    return StagnationRead(
        state=item.state,
        reason=item.reason,
        sessions=item.sessions,
        noise_band_pct=optional_round(item.noise_band_pct),
        noise_floor_pct=item.noise_floor_pct,
        noise_limit_pct=item.noise_limit_pct,
        level_now_kg=optional_round(item.level_now),
        level_before_kg=optional_round(item.level_before),
        change_pct=optional_round(item.change_pct),
        sessions_since_best=item.sessions_since_best,
        last_best_on=item.last_best_on,
        value_low_kg=optional_round(item.value_low),
        value_high_kg=optional_round(item.value_high),
        low_confidence=item.low_confidence,
        not_stalled_by=item.not_stalled_by,
        resumed_on=item.resumed_on,
        last_session_on=item.last_session_on,
        break_after_days=optional_round(item.break_after_days),
    )


NOT_ASSESSED = Stagnation(
    state=StagnationState.NOT_ASSESSED, reason="no_estimate", as_of=date.min, sessions=0
)


# Stored recommendations.


def stored_key(row: Recommendation) -> ComparisonKey:
    return ComparisonKey(
        exercise_id=row.exercise_id,
        equipment_id=row.equipment_id,
        loading_convention=LoadingConvention(row.loading_convention),
        execution=Execution(row.execution),
    )


def stored_target_read(row: Recommendation) -> TargetRead:
    return TargetRead(
        load_kg=row.load_kg,
        sets=row.sets,
        rep_low=row.rep_min,
        rep_high=row.rep_max,
        target_reps=row.target_reps,
        target_rir=row.target_rir,
        warm_ups=[WarmUpRead.model_validate(item) for item in row.warm_ups],
    )


def stored_target(row: Recommendation) -> Target:
    def exact(value: float) -> Decimal:
        return Decimal(str(value))

    return Target(
        load_kg=exact(row.load_kg) if row.load_kg is not None else None,
        sets=row.sets,
        rep_low=row.rep_min,
        rep_high=row.rep_max,
        target_reps=row.target_reps,
        target_rir=exact(row.target_rir),
        warm_ups=tuple(
            WarmUp(load_kg=exact(item["load_kg"]), repetitions=item["repetitions"])
            for item in row.warm_ups
        ),
    )


def get_recommendation(
    session: Session, recommendation_id: UUID, *, user_id: str
) -> Recommendation:
    row = session.scalar(
        select(Recommendation).where(
            Recommendation.id == str(recommendation_id), Recommendation.user_id == user_id
        )
    )
    if row is None:
        raise HTTPException(404, "Saved target not found.")
    return row


def observations_by_key(
    observations: Iterable[SetObservation],
) -> dict[ComparisonKey, list[SetObservation]]:
    grouped: dict[ComparisonKey, list[SetObservation]] = defaultdict(list)
    for item in observations:
        grouped[item.key].append(item)
    return grouped


def live_outcome(
    row: Recommendation, grouped: dict[ComparisonKey, list[SetObservation]]
) -> Outcome | None:
    """The outcome from the current snapshot. A superseded target has none."""
    if row.status == RecommendationStatus.SUPERSEDED:
        return None
    key = stored_key(row)
    margin = row.inputs.get("zero_margin_kg")
    return evaluate_outcome(
        key,
        grouped.get(key, ()),
        generated_on=row.generated_on,
        input_workout_ids=row.inputs.get("input_workout_ids", ()),
        target=stored_target(row),
        zero_margin_kg=Decimal(str(margin)) if margin is not None else None,
        config=CONFIG,
    )


def store_outcome(row: Recommendation, outcome: Outcome | None) -> None:
    """Write the live evaluation into the stored outcome and set the status to match."""
    stored = row.outcome
    if outcome is None and stored is None:
        row.status = RecommendationStatus.OPEN
        return
    if stored is None:
        stored = RecommendationOutcome(user_id=row.user_id)
        row.outcome = stored
    if outcome is None:
        stored.workout_id = None
        stored.performed_on = None
        stored.computed_decision = None
        stored.result = None
        stored.actual = None
    else:
        stored.workout_id = outcome.workout_id
        stored.performed_on = outcome.performed_on
        stored.computed_decision = outcome.decision
        stored.result = outcome.result
        stored.actual = {
            "load_kg": optional_kg(outcome.load_kg),
            "sets": outcome.sets,
            "repetitions": list(outcome.repetitions),
            "rir": [optional_kg(item) for item in outcome.rir],
            "discomfort": outcome.discomfort,
        }
    stored.evaluated_at = utc_now()
    row.status = RecommendationStatus.EVALUATED if outcome else RecommendationStatus.OPEN


def outcome_read(
    row: Recommendation, outcome: Outcome | None, titles: dict[str, str]
) -> OutcomeRead | None:
    if row.status == RecommendationStatus.SUPERSEDED:
        return None
    stored = row.outcome
    manual = Decision(stored.manual_decision) if stored and stored.manual_decision else None
    computed = outcome.decision if outcome else None
    return OutcomeRead(
        status="evaluated" if outcome else "pending",
        workout_id=outcome.workout_id if outcome else None,
        workout_title=titles.get(outcome.workout_id) if outcome else None,
        performed_on=outcome.performed_on if outcome else None,
        computed_decision=computed,
        manual_decision=manual,
        decision=manual or computed,
        result=outcome.result if outcome else None,
        load_kg=optional_kg(outcome.load_kg) if outcome else None,
        sets=outcome.sets if outcome else None,
        repetitions=list(outcome.repetitions) if outcome else [],
        rir=[optional_kg(item) for item in outcome.rir] if outcome else [],
        discomfort=outcome.discomfort if outcome else None,
        stored_at=stored.evaluated_at if stored else None,
    )


def recommendations_read(
    session: Session,
    rows: Sequence[Recommendation],
    *,
    user_id: str,
    observations: Iterable[SetObservation],
    detail: bool = False,
) -> list[RecommendationRead]:
    grouped = observations_by_key(observations)
    outcomes = {row.id: live_outcome(row, grouped) for row in rows}
    exercises = exercise_names(session, (row.exercise_id for row in rows))
    devices = equipment_names(session, (row.equipment_id for row in rows), user_id=user_id)
    titles = workout_titles(
        session, (item.workout_id for item in outcomes.values() if item), user_id=user_id
    )
    result: list[RecommendationRead] = []
    for row in rows:
        outcome = outcomes[row.id]
        status = RecommendationStatus(row.status)
        if status != RecommendationStatus.SUPERSEDED:
            status = RecommendationStatus.EVALUATED if outcome else RecommendationStatus.OPEN
        fields = {
            "id": row.id,
            "group": named_key_read(stored_key(row), exercises, devices),
            "generated_on": row.generated_on,
            "created_at": row.created_at,
            "status": status,
            "version": row.model_version.version,
            "action": Action(row.action),
            "target": stored_target_read(row),
            "rep_range": RepRangeUsedRead(
                low=row.rep_min, high=row.rep_max, source=RangeSource(row.rep_range_source)
            ),
            "reasons": [ReasonRead.model_validate(item) for item in row.explanation],
            "outcome": outcome_read(row, outcome, titles),
        }
        if detail:
            result.append(RecommendationDetailRead(**fields, inputs=row.inputs))
        else:
            result.append(RecommendationRead(**fields))
    return result


def owner_observations(session: Session, *, user_id: str) -> list[SetObservation]:
    """Every saved set of the owner's completed workouts, for outcomes."""
    return load_observations(session, user_id=user_id, as_of=date.max)


# Live targets.


def user_ranges(session: Session, *, user_id: str) -> dict[str, tuple[int, int]]:
    rows = session.execute(
        select(
            ProgressionRepRange.exercise_id,
            ProgressionRepRange.rep_min,
            ProgressionRepRange.rep_max,
        ).where(ProgressionRepRange.user_id == user_id)
    )
    return {exercise_id: (low, high) for exercise_id, low, high in rows}


def saved_ranges(session: Session, *, user_id: str) -> dict[ComparisonKey, list[SavedRange]]:
    """The ranges of every group's saved targets, oldest first, to detect a changed range."""
    rows = session.scalars(
        select(Recommendation)
        .where(Recommendation.user_id == user_id)
        .order_by(Recommendation.generated_on, Recommendation.created_at)
    )
    found: dict[ComparisonKey, list[SavedRange]] = defaultdict(list)
    for row in rows:
        found[stored_key(row)].append(
            SavedRange(
                bounds=(row.rep_min, row.rep_max),
                generated_on=row.generated_on,
                input_workout_ids=frozenset(row.inputs.get("input_workout_ids", ())),
            )
        )
    return dict(found)


def target_rules(settings: Settings) -> ProgressionConfig:
    """The rules of the targets with the owner's training profile."""
    return progression_rules(settings.training_profile, CONFIG)


def range_used(used: RepRange, rules: ProgressionConfig) -> RepRangeUsedRead:
    return RepRangeUsedRead(
        low=used.low,
        high=used.high,
        source=used.source,
        from_profile=used.source != RangeSource.USER and rules is not CONFIG,
    )


def compute_targets(
    session: Session,
    settings: Settings,
    *,
    user_id: str,
    as_of: date,
    observations: Iterable[SetObservation],
) -> tuple[Proposal, ...]:
    dated = [item for item in observations if item.performed_on <= as_of]
    exercise_ids = {item.key.exercise_id for item in dated}
    equipment_ids = {item.key.equipment_id for item in dated}
    return next_session(
        dated,
        as_of=as_of,
        exercises=exercise_profiles(session, exercise_ids),
        devices=device_profiles(session, equipment_ids, user_id=user_id),
        user_ranges=user_ranges(session, user_id=user_id),
        saved_ranges=saved_ranges(session, user_id=user_id),
        body_mass=load_body_mass(session, settings.body_mass_max_age_days, user_id=user_id),
        config=target_rules(settings),
        strength=strength_model(settings),
    )


def in_print_order(proposals: Iterable[Proposal]) -> list[Proposal]:
    """Oldest last workout first, then the order of exercises within it."""

    def position(proposal: Proposal) -> tuple[date, str, int, int]:
        last = proposal.last_session
        if last is None:
            return (date.max, "", 0, 0)
        first = min((item.order for item in last.sets), default=(0, 0))
        return (last.performed_on, last.workout_id, *first)

    return sorted(proposals, key=position)


def awaiting_targets(
    session: Session, *, user_id: str, grouped: dict[ComparisonKey, list[SetObservation]]
) -> dict[ComparisonKey, Recommendation]:
    """The latest open saved target per group that has no next session yet."""
    rows = session.scalars(
        select(Recommendation)
        .where(
            Recommendation.user_id == user_id,
            Recommendation.status == RecommendationStatus.OPEN,
        )
        .order_by(Recommendation.generated_on, Recommendation.created_at)
    )
    return {stored_key(row): row for row in rows if live_outcome(row, grouped) is None}


@router.get("/next-session")
def get_next_session(
    session: DatabaseSession,
    settings: OwnerSettings,
    user_id: CurrentUserId,
    as_of: Annotated[date | None, Query()] = None,
) -> NextSessionRead:
    reference = as_of or date.today()
    observations = owner_observations(session, user_id=user_id)
    proposals = in_print_order(
        compute_targets(
            session, settings, user_id=user_id, as_of=reference, observations=observations
        )
    )
    keys = [item.key for item in proposals]
    exercises = exercise_names(session, (key.exercise_id for key in keys))
    devices = equipment_names(session, (key.equipment_id for key in keys), user_id=user_id)
    titles = workout_titles(
        session,
        (item.last_session.workout_id for item in proposals if item.last_session),
        user_id=user_id,
    )
    saved = awaiting_targets(session, user_id=user_id, grouped=observations_by_key(observations))
    histories = build_histories(
        (item for item in observations if item.performed_on <= reference),
        body_mass=load_body_mass(session, settings.body_mass_max_age_days, user_id=user_id),
        strength=strength_model(settings),
    )
    groups = []
    for proposal in proposals:
        target = target_read(proposal.target) if proposal.target else None
        row = saved.get(proposal.key)
        saved_read = None
        if row is not None:
            stored = stored_target_read(row)
            saved_read = SavedTargetRead(
                id=row.id,
                generated_on=row.generated_on,
                created_at=row.created_at,
                action=Action(row.action),
                target=stored,
                matches_live=row.action == proposal.action and stored == target,
            )
        groups.append(
            GroupTargetRead(
                group=named_key_read(proposal.key, exercises, devices),
                action=proposal.action,
                target=target,
                reasons=reasons_read(proposal.reasons),
                rep_range=range_used(proposal.rep_range, target_rules(settings)),
                last_session=last_session_read(proposal, titles),
                rhythm=rhythm_read(proposal),
                saved=saved_read,
                stagnation=stagnation_read(
                    assess_stagnation(histories[proposal.key], reference, FORECAST)
                    if proposal.key in histories
                    else replace(NOT_ASSESSED, as_of=reference)
                ),
            )
        )
    return NextSessionRead(
        as_of=reference,
        version=target_rules(settings).version,
        profile=settings.training_profile,
        strength_version=strength_model(settings).version,
        groups=groups,
    )


def model_version(
    session: Session,
    config: ProgressionConfig | ForecastConfig | PlanConfig,
    *,
    kind: Literal["progression", "forecast", "planning"] = "progression",
) -> ModelVersion:
    """The stored rules version, created on first use. A changed configuration is refused."""
    digest = config.payload_hash()
    row = session.scalar(select(ModelVersion).where(ModelVersion.version == config.version))
    if row is None:
        row = ModelVersion(
            version=config.version, kind=kind, config=config.payload(), config_hash=digest
        )
        session.add(row)
        session.flush()
    elif row.config_hash != digest:
        raise HTTPException(
            409,
            f"The rules {config.version} changed without a new version. "
            "Nothing is saved, so saved results stay reproducible.",
        )
    return row


@router.post("/recommendations", status_code=201)
def save_targets(
    payload: SaveTargetsInput,
    session: DatabaseSession,
    settings: OwnerSettings,
    user_id: CurrentUserId,
) -> SaveTargetsRead:
    reference = payload.as_of or date.today()
    observations = owner_observations(session, user_id=user_id)
    proposals = [
        item
        for item in in_print_order(
            compute_targets(
                session, settings, user_id=user_id, as_of=reference, observations=observations
            )
        )
        if item.action not in NO_TARGET and item.target is not None
    ]
    if not proposals:
        raise HTTPException(422, "No exercise has a target to save for this date.")
    grouped = observations_by_key(observations)
    # A target is judged by the group's next session, so a session already recorded after the
    # reference date would judge it at once (review P3-3). A session on that date is an input.
    later = sorted(
        {
            item.key.exercise_id
            for item in proposals
            if any(s.performed_on > reference for s in build_sessions(grouped[item.key], date.max))
        }
    )
    if later:
        names = exercise_names(session, later)
        listed = ", ".join(sorted(names.get(item, item) for item in later))
        raise HTTPException(
            422,
            f"These exercises already have a session after {reference.isoformat()}: {listed}. "
            "A saved target is compared with the next session, so choose the date of the latest "
            "session or a later one.",
        )
    version = model_version(session, target_rules(settings))

    # Earlier targets first: each gets its outcome when its next session exists, so only targets
    # still open are superseded by the new ones.
    evaluated = 0
    for row in session.scalars(
        select(Recommendation).where(
            Recommendation.user_id == user_id,
            Recommendation.status != RecommendationStatus.SUPERSEDED,
        )
    ):
        outcome = live_outcome(row, grouped)
        store_outcome(row, outcome)
        evaluated += outcome is not None
    # Every open target of a group with a new target is superseded. A merge can leave several.
    new_keys = {item.key for item in proposals}
    superseded = 0
    for row in session.scalars(
        select(Recommendation).where(
            Recommendation.user_id == user_id,
            Recommendation.status == RecommendationStatus.OPEN,
        )
    ):
        if stored_key(row) in new_keys:
            row.status = RecommendationStatus.SUPERSEDED
            superseded += 1

    rows = []
    for proposal in proposals:
        target = target_read(proposal.target)  # type: ignore[arg-type]
        key = proposal.key
        row = Recommendation(
            user_id=user_id,
            model_version=version,
            exercise_id=key.exercise_id,
            equipment_id=key.equipment_id,
            loading_convention=key.loading_convention,
            execution=key.execution,
            generated_on=reference,
            status=RecommendationStatus.OPEN,
            action=proposal.action,
            load_kg=target.load_kg,
            rep_min=proposal.rep_range.low,
            rep_max=proposal.rep_range.high,
            rep_range_source=proposal.rep_range.source,
            target_reps=target.target_reps,
            sets=target.sets,
            target_rir=target.target_rir,
            warm_ups=[item.model_dump() for item in target.warm_ups],
            explanation=[item.model_dump() for item in reasons_read(proposal.reasons)],
            inputs=snapshot(proposal),
        )
        session.add(row)
        rows.append(row)
    session.flush()
    saved = recommendations_read(session, rows, user_id=user_id, observations=observations)
    session.commit()
    return SaveTargetsRead(
        generated_on=reference, saved=saved, superseded=superseded, evaluated=evaluated
    )


@router.get("/recommendations")
def list_recommendations(
    session: DatabaseSession,
    user_id: CurrentUserId,
    exercise_id: Annotated[UUID | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[RecommendationRead]:
    query = select(Recommendation).where(Recommendation.user_id == user_id)
    if exercise_id is not None:
        query = query.where(Recommendation.exercise_id == str(exercise_id))
    rows = session.scalars(
        query.order_by(
            Recommendation.generated_on.desc(),
            Recommendation.created_at.desc(),
            Recommendation.id,
        ).limit(limit)
    ).all()
    if not rows:
        return []
    return recommendations_read(
        session, rows, user_id=user_id, observations=owner_observations(session, user_id=user_id)
    )


@router.get("/recommendations/{recommendation_id}")
def get_recommendation_detail(
    recommendation_id: UUID, session: DatabaseSession, user_id: CurrentUserId
) -> RecommendationDetailRead:
    row = get_recommendation(session, recommendation_id, user_id=user_id)
    observations = owner_observations(session, user_id=user_id)
    [result] = recommendations_read(
        session, [row], user_id=user_id, observations=observations, detail=True
    )
    return result  # type: ignore[return-value]


@router.put("/recommendations/{recommendation_id}/decision")
def set_decision(
    recommendation_id: UUID,
    payload: DecisionInput,
    session: DatabaseSession,
    user_id: CurrentUserId,
) -> RecommendationRead:
    row = get_recommendation(session, recommendation_id, user_id=user_id)
    if row.status == RecommendationStatus.SUPERSEDED:
        raise HTTPException(409, "A superseded target has no outcome to mark.")
    observations = owner_observations(session, user_id=user_id)
    outcome = live_outcome(row, observations_by_key(observations))
    store_outcome(row, outcome)
    if row.outcome is None:
        row.outcome = RecommendationOutcome(user_id=user_id, evaluated_at=utc_now())
    row.outcome.manual_decision = payload.decision
    session.flush()
    [result] = recommendations_read(session, [row], user_id=user_id, observations=observations)
    session.commit()
    return result


# Repetition ranges.


def range_read(row: ProgressionRepRange, names: dict[str, str]) -> RepRangeRead:
    return RepRangeRead(
        exercise_id=row.exercise_id,
        exercise_name=names[row.exercise_id],
        rep_min=row.rep_min,
        rep_max=row.rep_max,
        updated_at=row.updated_at,
    )


@router.get("/rep-ranges")
def list_rep_ranges(session: DatabaseSession, user_id: CurrentUserId) -> list[RepRangeRead]:
    rows = session.scalars(
        select(ProgressionRepRange).where(ProgressionRepRange.user_id == user_id)
    ).all()
    names = exercise_names(session, (row.exercise_id for row in rows))
    return sorted(
        (range_read(row, names) for row in rows),
        key=lambda item: (item.exercise_name.casefold(), str(item.exercise_id)),
    )


def trained_ranges(
    session: Session, settings: Settings, *, user_id: str
) -> dict[str, RepRangeUsedRead]:
    """The range of every exercise with a set in the last year, own ranges first."""
    since = date.today() - timedelta(days=TRAINED_DAYS - 1)
    own, rules = user_ranges(session, user_id=user_id), target_rules(settings)
    found = load_observations(session, user_id=user_id, as_of=date.max, since=since)
    return {
        exercise_id: range_used(resolve_rep_range(exercise_id, own, rules), rules)
        for exercise_id in {item.key.exercise_id for item in found}
    }


def range_source(used: RepRangeUsedRead) -> Literal["own", "profile", "default"]:
    if used.source == RangeSource.USER:
        return "own"
    return "profile" if used.from_profile else "default"


@router.get("/rep-ranges/in-use")
def list_ranges_in_use(
    session: DatabaseSession, settings: OwnerSettings, user_id: CurrentUserId
) -> list[RangeInUseRead]:
    """What each trained exercise gets: the owner's range, that of the profile or the default."""
    ranges = trained_ranges(session, settings, user_id=user_id)
    names = exercise_names(session, ranges)
    return [
        RangeInUseRead(
            exercise_id=exercise_id,
            exercise_name=names[exercise_id],
            low=used.low,
            high=used.high,
            source=range_source(used),
        )
        for exercise_id, used in sorted(ranges.items(), key=lambda item: names[item[0]].lower())
    ]


@router.put("/rep-ranges/{exercise_id}")
def set_rep_range(
    exercise_id: UUID, payload: RepRangeInput, session: DatabaseSession, user_id: CurrentUserId
) -> RepRangeRead:
    exercise = get_catalog_exercise(session, exercise_id)
    row = session.scalar(
        select(ProgressionRepRange).where(
            ProgressionRepRange.user_id == user_id, ProgressionRepRange.exercise_id == exercise.id
        )
    )
    if row is None:
        row = ProgressionRepRange(user_id=user_id, exercise_id=exercise.id)
        session.add(row)
    row.rep_min = payload.rep_min
    row.rep_max = payload.rep_max
    row.updated_at = utc_now()
    session.flush()
    result = range_read(row, {exercise.id: exercise.canonical_name})
    session.commit()
    return result


@router.delete("/rep-ranges/{exercise_id}", status_code=204)
def delete_rep_range(
    exercise_id: UUID, session: DatabaseSession, user_id: CurrentUserId
) -> Response:
    row = session.scalar(
        select(ProgressionRepRange).where(
            ProgressionRepRange.user_id == user_id,
            ProgressionRepRange.exercise_id == str(exercise_id),
        )
    )
    if row is None:
        raise HTTPException(404, "No repetition range is set for this exercise.")
    session.delete(row)
    session.commit()
    return Response(status_code=204)
