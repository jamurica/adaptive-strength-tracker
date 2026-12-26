"""Read-only training analytics: session bests, muscle volume and map, period comparison, overview.

The router loads plain observations from the current snapshot (``observation_store``), passes them
to the pure ``ast_app.analytics`` package and serializes the result. Nothing is stored, so edits,
deletions and changed muscle assignments apply to the next response. Decimal results are rounded
only here: kg, set counts and per-week rates to 0.01. A reported difference is the rounded later
value minus the rounded earlier value, so the displayed numbers add up (DECISIONS 028).
"""

from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ast_app.analytics import (
    ComparisonKey,
    Difference,
    DifferenceStatus,
    Exclusion,
    GroupPeriod,
    LoadTotals,
    MapPeriod,
    MuscleMap,
    MuscleMapConfig,
    MusclePeriod,
    MuscleShare,
    MuscleTotals,
    Period,
    RecordEvidence,
    RegionVolume,
    SessionBest,
    TrainingAnalyticsConfig,
    TrainingOverview,
    VolumeLevel,
    build_muscle_map,
    compare_periods,
    session_bests,
    training_overview,
    weekly_muscle_volume,
)
from ast_app.analytics.model import DEFAULT_TRAINING_CONFIG
from ast_app.analytics.muscle_map import days_before, shown_value
from ast_app.analytics.overview import overview_periods
from ast_app.analytics.periods import check_periods
from ast_app.catalog import get_catalog_exercise
from ast_app.config import Settings
from ast_app.database import get_session
from ast_app.domain import MuscleGroup, MuscleRole, MuscleView
from ast_app.identity import CurrentUserId
from ast_app.models import Muscle
from ast_app.observation_store import (
    equipment_names,
    exercise_names,
    load_body_mass,
    load_muscle_assignments,
    load_muscles,
    load_observations,
)
from ast_app.schemas import APIModel
from ast_app.strength import (
    AnalysisHeader,
    ComparisonGroupRead,
    EstimateRead,
    ExclusionRead,
    ModelRead,
    Window,
    estimate_read,
    header,
    key_read,
    model_read,
    optional_kg,
    quantized,
    require_calendar_span,
    require_window,
    rounded,
    strength_model,
    window_days,
)
from ast_app.user_settings import OwnerSettings

router = APIRouter(tags=["Training analytics"])
DatabaseSession = Annotated[Session, Depends(get_session)]
CONFIG = DEFAULT_TRAINING_CONFIG


class TrainingModelRead(APIModel):
    version: str
    min_sessions_for_bests: int
    min_period_days: int
    max_period_days: int
    max_weeks: int


class NamedGroupRead(ComparisonGroupRead):
    exercise_name: str


class SessionPointRead(APIModel):
    """A session best. ``measured`` for load, ``estimated`` for e1RM, which is model output."""

    kind: Literal["measured", "estimated"]
    value_kg: float
    performed_on: date
    workout_id: UUID
    set_id: UUID
    recorded_weight_kg: float | None
    repetitions: int | None
    body_mass_kg: float | None
    estimate: EstimateRead | None


class SessionBestRead(APIModel):
    workout_id: UUID
    performed_on: date
    counted_sets: int
    best_load: SessionPointRead | None
    best_raw_e1rm: SessionPointRead | None
    best_rir_adjusted_e1rm: SessionPointRead | None


class GroupSessionsRead(APIModel):
    group: ComparisonGroupRead
    sessions: list[SessionBestRead]
    excluded: list[ExclusionRead]


class SessionBestsResponse(AnalysisHeader):
    training_model: TrainingModelRead
    groups: list[GroupSessionsRead]


class TrainingWeekRead(APIModel):
    week_start: date
    week_end: date
    complete: bool


class MuscleCountsRead(APIModel):
    direct_sets: int
    weighted_sets: float
    sessions: int


class MuscleRowRead(APIModel):
    muscle: str
    name: str
    group: MuscleGroup
    view: MuscleView
    weeks: list[MuscleCountsRead]
    total: MuscleCountsRead


class LoadTotalsRead(APIModel):
    sets: int
    sessions: int
    sets_without_load: int
    volume_load_kg: float | None


class MuscleShareRead(APIModel):
    muscle: str
    role: MuscleRole
    weight: float


class LoadGroupRead(APIModel):
    group: NamedGroupRead
    muscles: list[MuscleShareRead]
    weeks: list[LoadTotalsRead]
    total: LoadTotalsRead


class ExerciseRef(APIModel):
    exercise_id: UUID
    exercise_name: str


class UnassignedRead(APIModel):
    weeks: list[int]
    exercises: list[ExerciseRef]


class MuscleVolumeResponse(APIModel):
    as_of: date
    model: TrainingModelRead
    weeks: list[TrainingWeekRead]
    muscles: list[MuscleRowRead]
    unassigned: UnassignedRead
    load_groups: list[LoadGroupRead]
    excluded: list[ExclusionRead]


class MapRulesRead(APIModel):
    """Regions version, thresholds in weighted sets per week and the RIR limit of the split."""

    version: str
    moderate_from: float
    high_above: float
    effort_rir_limit: float


class MapPeriodRead(APIModel):
    kind: MapPeriod
    start: date
    end: date
    days: int
    complete: bool


class EffortSplitRead(APIModel):
    within_limit: int
    above_limit: int
    not_recorded: int


class RegionMuscleRead(MuscleCountsRead):
    muscle: str
    name: str


class RegionExerciseRead(ExerciseRef):
    sets: int
    weighted_sets: float


class RegionRead(APIModel):
    region: str
    views: list[MuscleView]
    level: VolumeLevel
    sets: int
    sessions: int
    weighted_sets: float
    weighted_sets_per_week: float
    effort: EffortSplitRead
    muscles: list[RegionMuscleRead]
    exercises: list[RegionExerciseRead]


class UnassignedTotalRead(APIModel):
    sets: int
    exercises: list[ExerciseRef]


class MuscleMapResponse(APIModel):
    as_of: date
    period: MapPeriodRead
    model: TrainingModelRead
    map_rules: MapRulesRead
    regions: list[RegionRead]
    unassigned: UnassignedTotalRead
    excluded: list[ExclusionRead]


class PeriodRead(APIModel):
    start: date
    end: date
    days: int


class DifferenceRead(APIModel):
    """Later minus earlier period. Descriptive only: no significance test, no implied cause.

    ``insufficient_data``: a best with too few sessions in a period. ``no_data``: a volume load
    that cannot be computed. ``value`` is null unless ``status`` is ``ok``.
    """

    value: float | None
    status: Literal["ok", "insufficient_data", "no_data"]


class GroupPeriodRead(APIModel):
    sessions: int
    sets: int
    sets_per_week: float
    sets_without_load: int
    volume_load_kg: float | None
    volume_load_per_week_kg: float | None
    best_load: SessionPointRead | None
    load_sessions: int
    best_raw_e1rm: SessionPointRead | None
    raw_sessions: int
    best_rir_adjusted_e1rm: SessionPointRead | None
    adjusted_sessions: int


class GroupDifferencesRead(APIModel):
    sets_per_week: DifferenceRead
    volume_load_per_week_kg: DifferenceRead
    best_load_kg: DifferenceRead
    best_raw_e1rm_kg: DifferenceRead
    best_rir_adjusted_e1rm_kg: DifferenceRead


class GroupComparisonRead(APIModel):
    group: NamedGroupRead
    a: GroupPeriodRead
    b: GroupPeriodRead
    difference: GroupDifferencesRead


class MusclePeriodRead(APIModel):
    sessions: int
    direct_sets: int
    weighted_sets: float
    direct_sets_per_week: float
    weighted_sets_per_week: float


class MuscleDifferencesRead(APIModel):
    direct_sets_per_week: DifferenceRead
    weighted_sets_per_week: DifferenceRead


class MuscleComparisonRead(APIModel):
    muscle: str
    name: str
    group: MuscleGroup
    a: MusclePeriodRead
    b: MusclePeriodRead
    difference: MuscleDifferencesRead


class TotalsPeriodRead(APIModel):
    sessions: int
    sets: int
    sessions_per_week: float
    sets_per_week: float
    unassigned_sets: int


class TotalsDifferencesRead(APIModel):
    sessions_per_week: DifferenceRead
    sets_per_week: DifferenceRead


class TotalsComparisonRead(APIModel):
    a: TotalsPeriodRead
    b: TotalsPeriodRead
    difference: TotalsDifferencesRead


class PeriodComparisonResponse(APIModel):
    a: PeriodRead
    b: PeriodRead
    model: TrainingModelRead
    strength_model: ModelRead
    totals: TotalsComparisonRead
    groups: list[GroupComparisonRead]
    muscles: list[MuscleComparisonRead]


class CountTileRead(APIModel):
    previous: int
    current: int
    difference: DifferenceRead


class TopMuscleRead(APIModel):
    muscle: str
    name: str
    direct_sets: int
    weighted_sets: float


class RecentGroupRead(APIModel):
    group: NamedGroupRead
    sessions: int
    session: SessionBestRead


class TrainingOverviewResponse(APIModel):
    as_of: date
    previous: PeriodRead
    current: PeriodRead
    model: TrainingModelRead
    strength_model: ModelRead
    sessions: CountTileRead
    sets: CountTileRead
    top_muscles: list[TopMuscleRead]
    recent: list[RecentGroupRead]


def training_model_read(config: TrainingAnalyticsConfig) -> TrainingModelRead:
    return TrainingModelRead(
        version=config.version,
        min_sessions_for_bests=config.min_sessions_for_bests,
        min_period_days=config.min_period_days,
        max_period_days=config.max_period_days,
        max_weeks=config.max_weeks,
    )


def named_key_read(
    key: ComparisonKey, exercises: dict[str, str], equipment: dict[str, str]
) -> NamedGroupRead:
    return NamedGroupRead(
        **key_read(key, equipment).model_dump(), exercise_name=exercises[key.exercise_id]
    )


def point_read(
    entry: RecordEvidence | None, kind: Literal["measured", "estimated"]
) -> SessionPointRead | None:
    if entry is None:
        return None
    return SessionPointRead(
        kind=kind,
        value_kg=rounded(entry.value),
        performed_on=entry.performed_on,
        workout_id=entry.workout_id,
        set_id=entry.set_ids[0],
        recorded_weight_kg=optional_kg(entry.recorded_weight_kg),
        repetitions=entry.repetitions,
        body_mass_kg=optional_kg(entry.body_mass_kg),
        estimate=estimate_read(entry.estimate),
    )


def session_read(session: SessionBest) -> SessionBestRead:
    return SessionBestRead(
        workout_id=session.workout_id,
        performed_on=session.performed_on,
        counted_sets=session.counted_sets,
        best_load=point_read(session.best_load, "measured"),
        best_raw_e1rm=point_read(session.best_raw_e1rm, "estimated"),
        best_rir_adjusted_e1rm=point_read(session.best_rir_adjusted_e1rm, "estimated"),
    )


def exclusions(items: tuple[tuple[Exclusion, int], ...]) -> list[ExclusionRead]:
    return [ExclusionRead(reason=reason, sets=count) for reason, count in items]


def period_read(period: Period) -> PeriodRead:
    return PeriodRead(start=period.start, end=period.end, days=period.days)


def difference_read(
    difference: Difference, earlier: Decimal | int | None, later: Decimal | int | None
) -> DifferenceRead:
    if difference.status == DifferenceStatus.NO_DATA:
        return DifferenceRead(value=None, status="no_data")
    if difference.status != DifferenceStatus.OK or earlier is None or later is None:
        return DifferenceRead(value=None, status="insufficient_data")
    value = quantized(Decimal(later)) - quantized(Decimal(earlier))
    return DifferenceRead(value=float(value), status="ok")


def optional_amount(value: Decimal | None) -> float | None:
    return rounded(value) if value is not None else None


def value_of(entry: RecordEvidence | None) -> Decimal | None:
    return entry.value if entry is not None else None


@router.get("/exercises/{exercise_id}/session-bests")
def exercise_session_bests(
    exercise_id: UUID,
    session: DatabaseSession,
    settings: OwnerSettings,
    user_id: CurrentUserId,
    as_of: Annotated[date | None, Query()] = None,
    window: Window = "all",
) -> SessionBestsResponse:
    """Best load (measured) and best raw and RIR-adjusted e1RM (estimated) per session."""
    exercise = get_catalog_exercise(session, exercise_id)
    reference = as_of or date.today()
    require_window(reference, window)
    model = strength_model(settings)
    history = session_bests(
        load_observations(session, user_id=user_id, as_of=reference, exercise_id=exercise.id),
        as_of=reference,
        window_days=window_days(window),
        body_mass=load_body_mass(session, model.body_mass_max_age_days, user_id=user_id),
        config=model,
    )
    names = equipment_names(
        session, (group.key.equipment_id for group in history.groups), user_id=user_id
    )
    return SessionBestsResponse(
        **header(exercise.id, exercise.canonical_name, history, window),
        training_model=training_model_read(CONFIG),
        groups=[
            GroupSessionsRead(
                group=key_read(group.key, names),
                sessions=[session_read(item) for item in group.sessions],
                excluded=exclusions(group.excluded),
            )
            for group in history.groups
        ],
    )


def muscle_counts_read(totals: MuscleTotals) -> MuscleCountsRead:
    return MuscleCountsRead(
        direct_sets=totals.direct_sets,
        weighted_sets=rounded(totals.weighted_sets),
        sessions=totals.sessions,
    )


def load_totals_read(totals: LoadTotals) -> LoadTotalsRead:
    return LoadTotalsRead(
        sets=totals.sets,
        sessions=totals.sessions,
        sets_without_load=totals.sets_without_load,
        volume_load_kg=optional_amount(totals.volume_load_kg),
    )


def share_read(share: MuscleShare) -> MuscleShareRead:
    return MuscleShareRead(muscle=share.muscle, role=share.role, weight=float(share.weight))


@router.get("/analytics/muscle-volume")
def muscle_volume(
    session: DatabaseSession,
    settings: OwnerSettings,
    user_id: CurrentUserId,
    as_of: Annotated[date | None, Query()] = None,
    weeks: Annotated[int, Query(ge=1, le=CONFIG.max_weeks)] = 8,
) -> MuscleVolumeResponse:
    """Direct and weighted sets per muscle and week; volume load per comparison group only."""
    reference = as_of or date.today()
    # The covered weeks run from a Monday weeks − 1 weeks back to the Sunday after as_of.
    require_calendar_span(
        reference,
        days_before=reference.weekday() + 7 * (weeks - 1),
        days_after=6 - reference.weekday(),
    )
    first_day = reference - timedelta(days=reference.weekday(), weeks=weeks - 1)
    vocabulary = load_muscles(session)
    assignments = load_muscle_assignments(session)
    volume = weekly_muscle_volume(
        load_observations(session, user_id=user_id, as_of=reference, since=first_day),
        assignments,
        muscles=[muscle.slug for muscle in vocabulary],
        as_of=reference,
        weeks=weeks,
        body_mass=load_body_mass(session, settings.body_mass_max_age_days, user_id=user_id),
        config=CONFIG,
    )
    keys = [group.key for group in volume.groups]
    exercises = exercise_names(
        session, [key.exercise_id for key in keys] + list(volume.unassigned_exercises)
    )
    equipment = equipment_names(session, (key.equipment_id for key in keys), user_id=user_id)
    by_slug: dict[str, Muscle] = {muscle.slug: muscle for muscle in vocabulary}
    return MuscleVolumeResponse(
        as_of=reference,
        model=training_model_read(CONFIG),
        weeks=[
            TrainingWeekRead(week_start=week.start, week_end=week.end, complete=week.complete)
            for week in volume.weeks
        ],
        muscles=[
            MuscleRowRead(
                muscle=row.muscle,
                name=by_slug[row.muscle].name,
                group=by_slug[row.muscle].muscle_group,
                view=by_slug[row.muscle].view,
                weeks=[muscle_counts_read(item) for item in row.weeks],
                total=muscle_counts_read(row.total),
            )
            for row in volume.muscles
        ],
        unassigned=UnassignedRead(
            weeks=list(volume.unassigned_sets),
            exercises=[
                ExerciseRef(exercise_id=item, exercise_name=exercises[item])
                for item in volume.unassigned_exercises
            ],
        ),
        load_groups=[
            LoadGroupRead(
                group=named_key_read(group.key, exercises, equipment),
                muscles=[share_read(item) for item in assignments.get(group.key.exercise_id, ())],
                weeks=[load_totals_read(item) for item in group.weeks],
                total=load_totals_read(group.total),
            )
            for group in volume.groups
        ],
        excluded=exclusions(volume.excluded),
    )


def region_read(
    region: RegionVolume, muscles: dict[str, Muscle], exercises: dict[str, str]
) -> RegionRead:
    return RegionRead(
        region=region.region.slug,
        views=list(region.region.views),
        level=region.level,
        sets=region.sets,
        sessions=region.sessions,
        weighted_sets=rounded(region.weighted_sets),
        # The level was decided on this value.
        weighted_sets_per_week=float(shown_value(region.weighted_sets_per_week)),
        effort=EffortSplitRead(
            within_limit=region.effort.within_limit,
            above_limit=region.effort.above_limit,
            not_recorded=region.effort.not_recorded,
        ),
        muscles=[
            RegionMuscleRead(
                muscle=slug, name=muscles[slug].name, **muscle_counts_read(totals).model_dump()
            )
            for slug, totals in region.muscles
        ],
        exercises=[
            RegionExerciseRead(
                exercise_id=item.exercise_id,
                exercise_name=exercises[item.exercise_id],
                sets=item.sets,
                weighted_sets=rounded(item.weighted_sets),
            )
            for item in region.exercises
        ],
    )


def map_config(settings: Settings) -> MuscleMapConfig:
    return MuscleMapConfig(
        moderate_from=settings.muscle_map_moderate_from,
        high_above=settings.muscle_map_high_above,
    )


def owner_map(
    session: Session, config: MuscleMapConfig, *, user_id: str, as_of: date, period: MapPeriod
) -> MuscleMap:
    since = as_of - timedelta(days=days_before(as_of, period))
    return build_muscle_map(
        load_observations(session, user_id=user_id, as_of=as_of, since=since),
        load_muscle_assignments(session),
        muscles=[muscle.slug for muscle in load_muscles(session)],
        as_of=as_of,
        kind=period,
        config=config,
    )


@router.get("/analytics/muscle-map")
def muscle_map(
    session: DatabaseSession,
    settings: OwnerSettings,
    user_id: CurrentUserId,
    as_of: Annotated[date | None, Query()] = None,
    period: Annotated[MapPeriod, Query()] = MapPeriod.LAST_7_DAYS,
) -> MuscleMapResponse:
    """Weighted sets per week and body region, each set counted once per region."""
    reference = as_of or date.today()
    require_calendar_span(reference, days_before=days_before(reference, period))
    config = map_config(settings)
    vocabulary = {muscle.slug: muscle for muscle in load_muscles(session)}
    result = owner_map(session, config, user_id=user_id, as_of=reference, period=period)
    exercises = exercise_names(
        session,
        [item.exercise_id for region in result.regions for item in region.exercises]
        + list(result.unassigned_exercises),
    )
    return MuscleMapResponse(
        as_of=reference,
        period=MapPeriodRead(
            kind=result.kind,
            start=result.period.start,
            end=result.period.end,
            days=result.period.days,
            complete=result.complete,
        ),
        model=training_model_read(CONFIG),
        map_rules=MapRulesRead(
            version=config.version,
            moderate_from=float(config.moderate_from),
            high_above=float(config.high_above),
            effort_rir_limit=float(config.effort_rir_limit),
        ),
        regions=[region_read(region, vocabulary, exercises) for region in result.regions],
        unassigned=UnassignedTotalRead(
            sets=result.unassigned_sets,
            exercises=[
                ExerciseRef(exercise_id=item, exercise_name=exercises[item])
                for item in result.unassigned_exercises
            ],
        ),
        excluded=exclusions(result.excluded),
    )


def group_period_read(period: GroupPeriod) -> GroupPeriodRead:
    return GroupPeriodRead(
        sessions=period.sessions,
        sets=period.sets,
        sets_per_week=rounded(period.sets_per_week),
        sets_without_load=period.sets_without_load,
        volume_load_kg=optional_amount(period.volume_load_kg),
        volume_load_per_week_kg=optional_amount(period.volume_load_per_week_kg),
        best_load=point_read(period.best_load, "measured"),
        load_sessions=period.load_sessions,
        best_raw_e1rm=point_read(period.best_raw_e1rm, "estimated"),
        raw_sessions=period.raw_sessions,
        best_rir_adjusted_e1rm=point_read(period.best_rir_adjusted_e1rm, "estimated"),
        adjusted_sessions=period.adjusted_sessions,
    )


def muscle_period_read(period: MusclePeriod) -> MusclePeriodRead:
    return MusclePeriodRead(
        sessions=period.sessions,
        direct_sets=period.direct_sets,
        weighted_sets=rounded(period.weighted_sets),
        direct_sets_per_week=rounded(period.direct_sets_per_week),
        weighted_sets_per_week=rounded(period.weighted_sets_per_week),
    )


def parse_periods(a_start: date, a_end: date, b_start: date, b_end: date) -> tuple[Period, Period]:
    try:
        a, b = Period(a_start, a_end), Period(b_start, b_end)
        check_periods(a, b, CONFIG)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return a, b


@router.get("/analytics/period-comparison")
def period_comparison(
    session: DatabaseSession,
    settings: OwnerSettings,
    user_id: CurrentUserId,
    a_start: Annotated[date, Query()],
    a_end: Annotated[date, Query()],
    b_start: Annotated[date, Query()],
    b_end: Annotated[date, Query()],
) -> PeriodComparisonResponse:
    """Period A (earlier) and B (later) per comparison group, per muscle and in total."""
    a, b = parse_periods(a_start, a_end, b_start, b_end)
    model = strength_model(settings)
    vocabulary = load_muscles(session)
    comparison = compare_periods(
        load_observations(session, user_id=user_id, as_of=b.end, since=a.start),
        load_muscle_assignments(session),
        muscles=[muscle.slug for muscle in vocabulary],
        a=a,
        b=b,
        body_mass=load_body_mass(session, model.body_mass_max_age_days, user_id=user_id),
        model=model,
        config=CONFIG,
    )
    keys = [group.key for group in comparison.groups]
    exercises = exercise_names(session, (key.exercise_id for key in keys))
    equipment = equipment_names(session, (key.equipment_id for key in keys), user_id=user_id)
    by_slug = {muscle.slug: muscle for muscle in vocabulary}
    totals = comparison.totals
    return PeriodComparisonResponse(
        a=period_read(a),
        b=period_read(b),
        model=training_model_read(CONFIG),
        strength_model=model_read(model),
        totals=TotalsComparisonRead(
            a=TotalsPeriodRead(
                sessions=totals.a.sessions,
                sets=totals.a.sets,
                sessions_per_week=rounded(totals.a.sessions_per_week),
                sets_per_week=rounded(totals.a.sets_per_week),
                unassigned_sets=totals.a.unassigned_sets,
            ),
            b=TotalsPeriodRead(
                sessions=totals.b.sessions,
                sets=totals.b.sets,
                sessions_per_week=rounded(totals.b.sessions_per_week),
                sets_per_week=rounded(totals.b.sets_per_week),
                unassigned_sets=totals.b.unassigned_sets,
            ),
            difference=TotalsDifferencesRead(
                sessions_per_week=difference_read(
                    totals.sessions_per_week, totals.a.sessions_per_week, totals.b.sessions_per_week
                ),
                sets_per_week=difference_read(
                    totals.sets_per_week, totals.a.sets_per_week, totals.b.sets_per_week
                ),
            ),
        ),
        groups=[
            GroupComparisonRead(
                group=named_key_read(item.key, exercises, equipment),
                a=group_period_read(item.a),
                b=group_period_read(item.b),
                difference=GroupDifferencesRead(
                    sets_per_week=difference_read(
                        item.sets_per_week, item.a.sets_per_week, item.b.sets_per_week
                    ),
                    volume_load_per_week_kg=difference_read(
                        item.volume_load_per_week_kg,
                        item.a.volume_load_per_week_kg,
                        item.b.volume_load_per_week_kg,
                    ),
                    best_load_kg=difference_read(
                        item.best_load_kg, value_of(item.a.best_load), value_of(item.b.best_load)
                    ),
                    best_raw_e1rm_kg=difference_read(
                        item.best_raw_e1rm_kg,
                        value_of(item.a.best_raw_e1rm),
                        value_of(item.b.best_raw_e1rm),
                    ),
                    best_rir_adjusted_e1rm_kg=difference_read(
                        item.best_rir_adjusted_e1rm_kg,
                        value_of(item.a.best_rir_adjusted_e1rm),
                        value_of(item.b.best_rir_adjusted_e1rm),
                    ),
                ),
            )
            for item in comparison.groups
        ],
        muscles=[
            MuscleComparisonRead(
                muscle=item.muscle,
                name=by_slug[item.muscle].name,
                group=by_slug[item.muscle].muscle_group,
                a=muscle_period_read(item.a),
                b=muscle_period_read(item.b),
                difference=MuscleDifferencesRead(
                    direct_sets_per_week=difference_read(
                        item.direct_sets_per_week,
                        item.a.direct_sets_per_week,
                        item.b.direct_sets_per_week,
                    ),
                    weighted_sets_per_week=difference_read(
                        item.weighted_sets_per_week,
                        item.a.weighted_sets_per_week,
                        item.b.weighted_sets_per_week,
                    ),
                ),
            )
            for item in comparison.muscles
        ],
    )


def overview_read(
    overview: TrainingOverview, vocabulary: list[Muscle], session: Session, *, user_id: str
) -> TrainingOverviewResponse:
    keys = [item.key for item in overview.recent]
    exercises = exercise_names(session, (key.exercise_id for key in keys))
    equipment = equipment_names(session, (key.equipment_id for key in keys), user_id=user_id)
    names = {muscle.slug: muscle.name for muscle in vocabulary}
    return TrainingOverviewResponse(
        as_of=overview.as_of,
        previous=period_read(overview.previous),
        current=period_read(overview.current),
        model=training_model_read(overview.config),
        strength_model=model_read(overview.model),
        sessions=CountTileRead(
            previous=overview.sessions.previous,
            current=overview.sessions.current,
            difference=difference_read(
                overview.sessions.difference, overview.sessions.previous, overview.sessions.current
            ),
        ),
        sets=CountTileRead(
            previous=overview.sets.previous,
            current=overview.sets.current,
            difference=difference_read(
                overview.sets.difference, overview.sets.previous, overview.sets.current
            ),
        ),
        top_muscles=[
            TopMuscleRead(
                muscle=item.muscle,
                name=names[item.muscle],
                direct_sets=item.direct_sets,
                weighted_sets=rounded(item.weighted_sets),
            )
            for item in overview.top_muscles
        ],
        recent=[
            RecentGroupRead(
                group=named_key_read(item.key, exercises, equipment),
                sessions=item.sessions,
                session=session_read(item.session),
            )
            for item in overview.recent
        ],
    )


@router.get("/analytics/overview")
def analytics_overview(
    session: DatabaseSession,
    settings: OwnerSettings,
    user_id: CurrentUserId,
    as_of: Annotated[date | None, Query()] = None,
) -> TrainingOverviewResponse:
    """Dashboard indicators: the last 28 days against the 28 days before, top muscles, latest."""
    reference = as_of or date.today()
    require_calendar_span(
        reference,
        days_before=max(2 * CONFIG.overview_days, CONFIG.overview_recent_days) - 1,
    )
    previous, _current = overview_periods(reference, CONFIG)
    look_back = reference - timedelta(days=CONFIG.overview_recent_days - 1)
    model = strength_model(settings)
    vocabulary = load_muscles(session)
    overview = training_overview(
        load_observations(
            session, user_id=user_id, as_of=reference, since=min(previous.start, look_back)
        ),
        load_muscle_assignments(session),
        muscles=[muscle.slug for muscle in vocabulary],
        as_of=reference,
        body_mass=load_body_mass(session, model.body_mass_max_age_days, user_id=user_id),
        model=model,
        config=CONFIG,
    )
    return overview_read(overview, vocabulary, session, user_id=user_id)
