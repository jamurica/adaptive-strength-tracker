"""One month in numbers beside the month before (docs/plans/month-summary.md, DECISIONS 123).

Nothing here is a new rule of counting: every number comes from the function behind its own page, and
a test compares them. Everything is worked out on the request and nothing is stored.
"""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ast_app.analytics import (
    Analysis,
    Period,
    SetObservation,
    analyze,
    compare_periods,
)
from ast_app.analytics.model import DEFAULT_TRAINING_CONFIG
from ast_app.analytics.months import (
    MONTH_PATTERN,
    Month,
    MonthPeriods,
    month_periods,
    weeks_with,
)
from ast_app.analytics.periods import total_difference
from ast_app.cardio import CardioTotals, owner_entries, totals
from ast_app.data_progress import completed_working_sets
from ast_app.database import get_session
from ast_app.domain import CardioKind, WorkoutStatus
from ast_app.forecasting import build_histories
from ast_app.forecasting.month_change import ChangeStatus, EstimateChange, estimate_changes
from ast_app.identity import CurrentUserId
from ast_app.lighter_weeks import WeekRead, sharing_days, week_read
from ast_app.models import CardioEntry, LighterWeek, ReadinessLog, Workout
from ast_app.observation_store import (
    equipment_names,
    exercise_names,
    load_body_mass,
    load_muscle_assignments,
    load_muscles,
    load_observations,
)
from ast_app.own_plan_workouts import followed_plan
from ast_app.own_plans import active_plan
from ast_app.planning.own_plan import PlannedWorkout, Verdict
from ast_app.schemas import APIModel
from ast_app.strength import ModelRead, RecordRead, model_read, record_read, rounded, strength_model
from ast_app.training import (
    DifferenceRead,
    NamedGroupRead,
    PeriodRead,
    SessionPointRead,
    TrainingModelRead,
    difference_read,
    named_key_read,
    period_read,
    point_read,
    training_model_read,
)
from ast_app.user_settings import OwnerChoices

router = APIRouter(tags=["Training analytics"])
DatabaseSession = Annotated[Session, Depends(get_session)]

# In its first days an unfinished month is shorter than the periods that a user can choose.
CONFIG = replace(DEFAULT_TRAINING_CONFIG, min_period_days=1)


class CountPairRead(APIModel):
    previous: int
    current: int
    # Null unless the months can be compared.
    difference: DifferenceRead | None


class MonthMuscleRead(APIModel):
    muscle: str
    name: str
    previous_direct_sets: int
    current_direct_sets: int
    previous_weighted_sets: float
    current_weighted_sets: float
    # Of the weighted sets.
    difference: DifferenceRead | None


class MonthRecordsRead(APIModel):
    group: NamedGroupRead
    records: list[RecordRead]


class EstimateChangeRead(APIModel):
    group: NamedGroupRead
    previous: SessionPointRead
    previous_sessions: int
    current: SessionPointRead
    current_sessions: int
    difference: DifferenceRead
    change_pct: float
    spread_pct: float


class EstimatesRead(APIModel):
    # The changes beyond the usual spread of the exercise, the largest first, up or down.
    changes: list[EstimateChangeRead]
    within_spread: int
    body_mass_only: int
    few_sessions: int
    spread_unknown: int


class MonthCardioRead(APIModel):
    kind: CardioKind
    previous: CardioTotals
    current: CardioTotals


class MonthModuleRead(APIModel):
    label: str
    name: str | None
    # Null when the plan was made after the month before.
    previous: int | None
    current: int


class MonthPlanRead(APIModel):
    """What the workouts counted as in the plan that is on now, from the month in which it was made."""

    plan_name: str
    created_on: date
    modules: list[MonthModuleRead]
    outside: int
    unclear: int


class RecordedRead(APIModel):
    """How much was written down beside the weights and repetitions."""

    working_sets: int
    with_rir: int
    workouts: int
    sleep: int
    energy: int
    soreness: int
    # Workouts with all three.
    complete: int


class MonthSummaryRead(APIModel):
    month: str
    # The month that is not over, which is the last one that can be shown.
    latest_month: str
    # The month of the first workout or cardio entry. Null without any.
    first_month: str | None
    finished: bool
    previous: PeriodRead
    current: PeriodRead
    # Finished, with a workout in both months.
    comparable: bool
    # The day of the first workout, when it cuts one of the two months short.
    log_starts_on: date | None
    model: TrainingModelRead
    strength_model: ModelRead
    workouts: CountPairRead
    # Weeks from Monday with a workout on a day of the period.
    weeks: CountPairRead
    sets: CountPairRead
    # Counted sets of exercises without muscles.
    unassigned_sets: int
    muscles: list[MonthMuscleRead]
    records: list[MonthRecordsRead]
    # Null while the month is not over.
    estimates: EstimatesRead | None
    cardio: list[MonthCardioRead]
    # Null without a plan, in a month before it was made, or without a workout of the month in it.
    plan: MonthPlanRead | None
    lighter_weeks: list[WeekRead]
    previous_lighter_weeks: list[WeekRead]
    recorded: RecordedRead
    previous_recorded: RecordedRead


@dataclass(frozen=True, slots=True)
class LoggedWorkout:
    performed_on: date
    sleep_hours: float | None
    energy: int | None
    soreness: int | None


def within(day: date, period: Period) -> bool:
    return period.start <= day <= period.end


def logged_workouts(session: Session, *, user_id: str, until: date) -> list[LoggedWorkout]:
    """Completed workouts, the oldest first, with what was written down beside them."""
    rows = session.execute(
        select(
            Workout.performed_on,
            ReadinessLog.sleep_hours,
            ReadinessLog.energy,
            ReadinessLog.soreness,
        )
        .outerjoin(ReadinessLog, ReadinessLog.workout_id == Workout.id)
        .where(
            Workout.user_id == user_id,
            Workout.status == WorkoutStatus.COMPLETED,
            Workout.performed_on <= until,
        )
        .order_by(Workout.performed_on, Workout.id)
    )
    return [LoggedWorkout(*row) for row in rows.tuples()]


def recorded_read(
    workouts: Sequence[LoggedWorkout], observations: Sequence[SetObservation], period: Period
) -> RecordedRead:
    mine = [item for item in workouts if within(item.performed_on, period)]
    sets = [
        item for item in completed_working_sets(observations) if within(item.performed_on, period)
    ]
    return RecordedRead(
        working_sets=len(sets),
        with_rir=sum(item.rir is not None for item in sets),
        workouts=len(mine),
        sleep=sum(item.sleep_hours is not None for item in mine),
        energy=sum(item.energy is not None for item in mine),
        soreness=sum(item.soreness is not None for item in mine),
        complete=sum(None not in (item.sleep_hours, item.energy, item.soreness) for item in mine),
    )


def count_pair(previous: int, current: int, comparable: bool) -> CountPairRead:
    difference = (
        difference_read(total_difference(previous, current), previous, current)
        if comparable
        else None
    )
    return CountPairRead(previous=previous, current=current, difference=difference)


def records_read(
    analysis: Analysis, period: Period, exercises: dict[str, str], equipment: dict[str, str]
) -> list[MonthRecordsRead]:
    """The records at the end of the period that sets of the period reached first."""
    found = [
        MonthRecordsRead(
            group=named_key_read(group.key, exercises, equipment),
            records=[
                record_read(record)
                for record in group.records
                if record.beats_earlier and within(record.performed_on, period)
            ],
        )
        for group in analysis.groups
    ]
    found = [item for item in found if item.records]
    return sorted(found, key=lambda item: item.group.exercise_name.casefold())


def estimates_read(
    changes: Sequence[EstimateChange], exercises: dict[str, str], equipment: dict[str, str]
) -> EstimatesRead:
    counts = Counter(item.status for item in changes)
    shown = []
    for item in changes:
        a, b = item.comparison.a, item.comparison.b
        if (
            item.status != ChangeStatus.BEYOND_SPREAD
            or item.change_pct is None
            or item.spread_pct is None
            or (previous := point_read(a.best_raw_e1rm, "estimated")) is None
            or (current := point_read(b.best_raw_e1rm, "estimated")) is None
        ):
            continue
        shown.append(
            EstimateChangeRead(
                group=named_key_read(item.key, exercises, equipment),
                previous=previous,
                previous_sessions=a.raw_sessions,
                current=current,
                current_sessions=b.raw_sessions,
                difference=difference_read(
                    item.comparison.best_raw_e1rm_kg,
                    a.best_raw_e1rm.value,
                    b.best_raw_e1rm.value,
                ),
                change_pct=item.change_pct,
                spread_pct=item.spread_pct,
            )
        )
    return EstimatesRead(
        changes=shown,
        within_spread=counts[ChangeStatus.WITHIN_SPREAD],
        body_mass_only=counts[ChangeStatus.BODY_MASS_ONLY],
        few_sessions=counts[ChangeStatus.FEW_SESSIONS],
        spread_unknown=counts[ChangeStatus.SPREAD_UNKNOWN],
    )


def cardio_read(entries: Sequence[CardioEntry], periods: MonthPeriods) -> list[MonthCardioRead]:
    def of(kind: CardioKind, period: Period) -> CardioTotals:
        return totals(
            [item for item in entries if item.kind == kind and within(item.performed_on, period)]
        )

    found = [
        MonthCardioRead(
            kind=kind, previous=of(kind, periods.previous), current=of(kind, periods.current)
        )
        for kind in CardioKind
    ]
    return [item for item in found if item.previous.entries or item.current.entries]


def plan_read(
    session: Session, choices: OwnerChoices, periods: MonthPeriods, *, user_id: str
) -> MonthPlanRead | None:
    plan = active_plan(session, user_id=user_id)
    if plan is None:
        return None
    # In the calendar of the training dates, as ``saved_on`` for a proposal.
    created_on = plan.created_at.astimezone().date()
    made_in = Month.of(created_on)
    if Month.of(periods.current.start) < made_in:
        return None
    workouts = followed_plan(session, choices, plan, user_id=user_id).progress.workouts

    def of(period: Period) -> list[PlannedWorkout]:
        return [item for item in workouts if within(item.workout.performed_on, period)]

    compared = Month.of(periods.previous.start) >= made_in
    previous = of(periods.previous) if compared else []
    current = of(periods.current)
    if not current:
        return None
    before, now = (Counter(item.label for item in items) for items in (previous, current))
    # The newest name of a module that was renamed.
    names = {
        item.label: item.fit.module.name
        for item in (*previous, *current)
        if item.label and item.fit
    }
    return MonthPlanRead(
        plan_name=plan.name,
        created_on=created_on,
        modules=[
            MonthModuleRead(
                label=label,
                name=names[label],
                previous=before[label] if compared else None,
                current=now[label],
            )
            for label in sorted(names)
        ],
        outside=sum(item.verdict == Verdict.OUTSIDE for item in current),
        unclear=sum(item.verdict == Verdict.UNCLEAR for item in current),
    )


def lighter_read(session: Session, period: Period, today: date, *, user_id: str) -> list[WeekRead]:
    rows = session.scalars(
        select(LighterWeek)
        .where(sharing_days(user_id, period.start, period.end))
        .order_by(LighterWeek.starts_on)
    )
    return [week_read(session, row, today) for row in rows]


def log_start(days: Sequence[date], previous: Period) -> date | None:
    """The first workout day, when it leaves the first days of one of the two months empty."""
    if not days or days[0] <= previous.start or days[0].day == 1:
        return None
    return days[0]


def chosen_periods(text: str | None, today: date) -> tuple[Month, MonthPeriods]:
    try:
        month = Month.parse(text) if text is not None else Month.of(today).previous
        return month, month_periods(month, today)
    except ValueError as error:
        raise HTTPException(
            422, "Choose a month that has begun and that has a month before it."
        ) from error


@router.get("/analytics/month")
def month_summary(
    session: DatabaseSession,
    choices: OwnerChoices,
    user_id: CurrentUserId,
    month: Annotated[str | None, Query(pattern=MONTH_PATTERN)] = None,
    as_of: Annotated[date | None, Query()] = None,
) -> MonthSummaryRead:
    """A month, the last finished one without a choice, beside the month before."""
    today = as_of or date.today()
    chosen, periods = chosen_periods(month, today)
    previous, current = periods.previous, periods.current
    model = strength_model(choices.settings)

    observations = load_observations(session, user_id=user_id, as_of=current.end)
    body_mass = load_body_mass(session, model.body_mass_max_age_days, user_id=user_id)
    vocabulary = load_muscles(session)
    comparison = compare_periods(
        observations,
        load_muscle_assignments(session),
        muscles=[muscle.slug for muscle in vocabulary],
        a=previous,
        b=current,
        body_mass=body_mass,
        model=model,
        config=CONFIG,
    )
    analysis = analyze(observations, as_of=current.end, body_mass=body_mass, config=model)
    keys = [group.key for group in analysis.groups]
    exercises = exercise_names(session, (key.exercise_id for key in keys))
    equipment = equipment_names(session, (key.equipment_id for key in keys), user_id=user_id)

    workouts = logged_workouts(session, user_id=user_id, until=current.end)
    days = [item.performed_on for item in workouts]
    counts = [sum(within(day, period) for day in days) for period in (previous, current)]
    comparable = periods.finished and all(counts)
    entries = owner_entries(session, user_id=user_id)
    logged_days = [*days[:1], *(item.performed_on for item in entries)]
    names = {muscle.slug: muscle.name for muscle in vocabulary}

    return MonthSummaryRead(
        month=str(chosen),
        latest_month=str(Month.of(today)),
        first_month=str(Month.of(min(logged_days))) if logged_days else None,
        finished=periods.finished,
        previous=period_read(previous),
        current=period_read(current),
        comparable=comparable,
        log_starts_on=log_start(days, previous),
        model=training_model_read(DEFAULT_TRAINING_CONFIG),
        strength_model=model_read(model),
        workouts=count_pair(*counts, comparable),
        weeks=count_pair(weeks_with(days, previous), weeks_with(days, current), comparable),
        sets=count_pair(comparison.totals.a.sets, comparison.totals.b.sets, comparable),
        unassigned_sets=comparison.totals.b.unassigned_sets,
        muscles=[
            MonthMuscleRead(
                muscle=item.muscle,
                name=names[item.muscle],
                previous_direct_sets=item.a.direct_sets,
                current_direct_sets=item.b.direct_sets,
                previous_weighted_sets=rounded(item.a.weighted_sets),
                current_weighted_sets=rounded(item.b.weighted_sets),
                difference=difference_read(
                    total_difference(item.a.weighted_sets, item.b.weighted_sets),
                    item.a.weighted_sets,
                    item.b.weighted_sets,
                )
                if comparable
                else None,
            )
            for item in comparison.muscles
            if item.a.sessions or item.b.sessions
        ],
        records=records_read(analysis, current, exercises, equipment),
        estimates=estimates_read(
            estimate_changes(
                comparison.groups,
                build_histories(observations, body_mass=body_mass, strength=model),
                as_of=current.end,
            ),
            exercises,
            equipment,
        )
        if periods.finished
        else None,
        cardio=cardio_read(entries, periods),
        plan=plan_read(session, choices, periods, user_id=user_id),
        lighter_weeks=lighter_read(session, current, today, user_id=user_id),
        previous_lighter_weeks=lighter_read(session, previous, today, user_id=user_id),
        recorded=recorded_read(workouts, observations, current),
        previous_recorded=recorded_read(workouts, observations, previous),
    )
