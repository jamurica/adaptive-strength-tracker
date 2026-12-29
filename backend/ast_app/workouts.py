from collections import Counter
from datetime import date, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from ast_app import cardio
from ast_app.catalog import resolve_exercise
from ast_app.database import get_session
from ast_app.domain import SetStatus, WorkoutStatus
from ast_app.equipment import find_equipment
from ast_app.identity import CurrentUserId, expected_training_log, training_log_id
from ast_app.models import (
    Equipment,
    Exercise,
    ReadinessLog,
    Workout,
    WorkoutExercise,
    WorkoutSet,
    utc_now,
)
from ast_app.schemas import (
    CalendarDate,
    Dashboard,
    ExerciseDiscomfort,
    TrainingLogRead,
    WeeklyActivity,
    WorkoutCopyInput,
    WorkoutCreate,
    WorkoutExerciseInput,
    WorkoutInput,
    WorkoutRead,
    WorkoutSetInput,
    WorkoutSummary,
    WorkoutUpdate,
)

router = APIRouter(tags=["Workouts"])
DatabaseSession = Annotated[Session, Depends(get_session)]
SAME_LOG = [Depends(expected_training_log)]
WORKOUT_ORDER = (Workout.performed_on.desc(), Workout.created_at.desc(), Workout.id)
WORKOUT_RELATIONS = (
    selectinload(Workout.exercises).options(
        joinedload(WorkoutExercise.exercise),
        joinedload(WorkoutExercise.equipment).joinedload(Equipment.gym),
        selectinload(WorkoutExercise.sets),
    ),
    joinedload(Workout.readiness),
)


def workout_response(workout: Workout) -> WorkoutRead:
    return WorkoutRead.model_validate(workout)


def list_workout_entities(session: Session, *, user_id: str) -> list[Workout]:
    return list(
        session.scalars(
            select(Workout)
            .where(Workout.user_id == user_id)
            .options(*WORKOUT_RELATIONS)
            .order_by(*WORKOUT_ORDER)
        )
    )


def get_workout(session: Session, workout_id: UUID | str, *, user_id: str) -> Workout:
    workout = session.scalar(
        select(Workout)
        .where(Workout.id == str(workout_id), Workout.user_id == user_id)
        .options(*WORKOUT_RELATIONS)
    )
    if workout is None:
        raise HTTPException(404, "Workout not found.")
    return workout


def recorded_discomfort(
    session: Session, workout_ids: list[str]
) -> dict[str, list[ExerciseDiscomfort]]:
    # The recorded name, not the catalog name, so a later merge does not relabel history.
    rows = session.execute(
        select(
            WorkoutExercise.workout_id, WorkoutExercise.original_name, WorkoutExercise.discomfort
        )
        .where(
            WorkoutExercise.workout_id.in_(workout_ids),
            WorkoutExercise.discomfort.is_not(None),
        )
        .order_by(WorkoutExercise.workout_id, WorkoutExercise.position)
    )
    result: dict[str, list[ExerciseDiscomfort]] = {}
    for workout_id, name, value in rows:
        result.setdefault(workout_id, []).append(
            ExerciseDiscomfort(exercise_name=name, discomfort=value)
        )
    return result


def workout_summaries(
    session: Session, *, user_id: str, limit: int | None = None
) -> list[WorkoutSummary]:
    query = (
        select(
            Workout.id,
            Workout.title,
            Workout.performed_on,
            Workout.status,
            func.count(WorkoutExercise.id.distinct()).label("exercise_count"),
            func.count(WorkoutSet.id).label("set_count"),
        )
        .outerjoin(WorkoutExercise, WorkoutExercise.workout_id == Workout.id)
        .outerjoin(WorkoutSet, WorkoutSet.workout_exercise_id == WorkoutExercise.id)
        .where(Workout.user_id == user_id)
        .group_by(Workout.id)
        .order_by(*WORKOUT_ORDER)
        .limit(limit)
    )
    rows = [dict(row._mapping) for row in session.execute(query)]
    discomfort = recorded_discomfort(session, [row["id"] for row in rows])
    return [
        WorkoutSummary.model_validate({**row, "discomfort": discomfort.get(row["id"], [])})
        for row in rows
    ]


def take_child_id(
    value: UUID | None,
    *,
    claimed: set[str],
    current: dict[str, WorkoutExercise] | dict[str, WorkoutSet],
    refused: set[str] | None,
) -> str | None:
    """The identity to use. ``refused`` holds those that are not free; None allows no new ones."""
    if value is None:
        return None
    child_id = str(value)
    if child_id in claimed:
        raise HTTPException(422, "Each workout exercise or set identity can appear only once.")
    if child_id not in current and (refused is None or child_id in refused):
        raise HTTPException(
            422, "A workout exercise or set identity does not belong to this entry."
        )
    claimed.add(child_id)
    return child_id


def apply_sets(
    entry: WorkoutExercise,
    payload: list[WorkoutSetInput],
    *,
    claimed: set[str],
    refused: set[str] | None,
) -> None:
    current = {item.id: item for item in entry.sets}
    ordered = []
    for position, item in enumerate(payload):
        item_id = take_child_id(
            item.id,
            claimed=claimed,
            current=current,
            refused=refused,
        )
        workout_set = current.get(item_id) if item_id is not None else None
        if workout_set is None:
            workout_set = WorkoutSet(id=item_id)
        workout_set.position = position
        for field, value in item.model_dump(mode="json", exclude={"id"}).items():
            setattr(workout_set, field, value)
        ordered.append(workout_set)
    entry.sets = ordered


def apply_exercises(
    session: Session,
    workout: Workout,
    payload: list[WorkoutExerciseInput],
    *,
    preserve_child_ids: bool,
) -> None:
    current = {entry.id: entry for entry in workout.exercises}
    # A new identity may not be one that this workout already uses for something else.
    refused = None
    if preserve_child_ids:
        refused = {item.id for entry in workout.exercises for item in (entry, *entry.sets)}
    claimed_entries: set[str] = set()
    claimed_sets: set[str] = set()
    ordered = []

    for position, item in enumerate(payload):
        entry_id = take_child_id(
            item.id,
            claimed=claimed_entries,
            current=current,
            refused=refused,
        )
        entry = current.get(entry_id) if entry_id is not None else None
        if entry is None:
            entry = WorkoutExercise(id=entry_id)
        chosen = session.get(Exercise, str(item.exercise_id))
        if chosen is None:
            raise HTTPException(404, "Exercise not found.")
        exercise = resolve_exercise(session, chosen.id)
        if exercise is None:
            raise HTTPException(404, "Exercise not found.")
        equipment = None
        if item.equipment_id is not None:
            equipment = find_equipment(session, item.equipment_id, user_id=workout.user_id)
            if equipment is None:
                raise HTTPException(404, "Equipment not found.")

        original_name = item.original_name
        if original_name is None:
            original_name = (
                entry.original_name if entry.exercise_id == exercise.id else chosen.canonical_name
            )
        entry.exercise = exercise
        entry.equipment = equipment
        entry.original_name = original_name
        entry.position = position
        entry.loading_convention = item.loading_convention
        entry.execution = item.execution
        entry.notes = item.notes
        entry.discomfort = item.discomfort
        apply_sets(entry, item.sets, claimed=claimed_sets, refused=refused)
        ordered.append(entry)
    workout.exercises = ordered


def apply_workout(
    session: Session,
    workout: Workout,
    payload: WorkoutInput,
    *,
    preserve_child_ids: bool = False,
) -> None:
    workout.title = payload.title
    workout.performed_on = payload.performed_on
    workout.status = payload.status
    workout.notes = payload.notes
    if payload.readiness is None:
        workout.readiness = None
    else:
        if workout.readiness is None:
            workout.readiness = ReadinessLog()
        for field, value in payload.readiness.model_dump().items():
            setattr(workout.readiness, field, value)
    with session.no_autoflush:
        apply_exercises(session, workout, payload.exercises, preserve_child_ids=preserve_child_ids)


def create_workout(
    session: Session,
    payload: WorkoutInput,
    *,
    user_id: str,
    workout_id: UUID | str | None = None,
    preserve_child_ids: bool = False,
) -> Workout:
    workout = Workout(
        id=str(workout_id) if workout_id is not None else None,
        user_id=user_id,
    )
    apply_workout(session, workout, payload, preserve_child_ids=preserve_child_ids)
    session.add(workout)
    session.flush()
    return workout


def reserve_positions(session: Session, workout: Workout, payload: WorkoutInput) -> None:
    # Move existing rows above both order ranges so a swap never collides with uniqueness checks.
    set_count = max((len(entry.sets) for entry in payload.exercises), default=0)
    offset_exercises = len(workout.exercises) + len(payload.exercises)
    for entry in workout.exercises:
        entry.position += offset_exercises
        offset_sets = len(entry.sets) + set_count
        for workout_set in entry.sets:
            workout_set.position += offset_sets
    session.flush()


@router.get("/log")
def read_training_log(session: DatabaseSession, user_id: CurrentUserId) -> TrainingLogRead:
    """The identity of this log. A device repeats it in ``X-AST-Log`` with the workouts it keeps."""
    return TrainingLogRead(id=training_log_id(session, user_id))


@router.get("/workouts")
def list_workouts(session: DatabaseSession, user_id: CurrentUserId) -> list[WorkoutSummary]:
    return workout_summaries(session, user_id=user_id)


@router.post("/workouts", status_code=201, dependencies=SAME_LOG)
def post_workout(
    payload: WorkoutCreate, session: DatabaseSession, user_id: CurrentUserId
) -> WorkoutRead:
    """Create a workout. A client that may repeat the request chooses the identities itself.

    An identity in use, whoever owns it, violates a primary key and gives the general 409.
    """
    workout = create_workout(
        session,
        payload,
        user_id=user_id,
        workout_id=payload.id,
        preserve_child_ids=payload.id is not None,
    )
    result = workout_response(workout)
    session.commit()
    return result


@router.get("/workouts/{workout_id}", dependencies=SAME_LOG)
def read_workout(workout_id: UUID, session: DatabaseSession, user_id: CurrentUserId) -> WorkoutRead:
    return workout_response(get_workout(session, workout_id, user_id=user_id))


@router.put("/workouts/{workout_id}", dependencies=SAME_LOG)
def put_workout(
    workout_id: UUID, payload: WorkoutUpdate, session: DatabaseSession, user_id: CurrentUserId
) -> WorkoutRead:
    workout = get_workout(session, workout_id, user_id=user_id)
    if workout.revision != payload.revision:
        raise HTTPException(409, "The workout changed. Reload it and try again.")
    reserve_positions(session, workout, payload)
    workout.updated_at = utc_now()
    apply_workout(session, workout, payload, preserve_child_ids=payload.new_ids)
    session.flush()
    result = workout_response(workout)
    session.commit()
    return result


@router.delete("/workouts/{workout_id}", status_code=204, dependencies=SAME_LOG)
def delete_workout(workout_id: UUID, session: DatabaseSession, user_id: CurrentUserId) -> Response:
    workout = get_workout(session, workout_id, user_id=user_id)
    session.delete(workout)
    session.commit()
    return Response(status_code=204)


@router.post("/workouts/{workout_id}/copy", status_code=201)
def copy_workout(
    workout_id: UUID, payload: WorkoutCopyInput, session: DatabaseSession, user_id: CurrentUserId
) -> WorkoutRead:
    source = get_workout(session, workout_id, user_id=user_id)
    # A copy plans a new session: observations such as discomfort and set status are reset.
    exercises = [
        WorkoutExerciseInput(
            exercise_id=entry.exercise_id,
            original_name=entry.original_name,
            equipment_id=entry.equipment_id,
            loading_convention=entry.loading_convention,
            execution=entry.execution,
            notes=entry.notes,
            sets=[
                WorkoutSetInput(
                    set_type=item.set_type,
                    status=SetStatus.PLANNED,
                    weight_kg=item.weight_kg,
                    repetitions=item.repetitions,
                    rir=item.rir,
                    notes=item.notes,
                )
                for item in entry.sets
            ],
        )
        for entry in source.exercises
    ]
    workout = create_workout(
        session,
        WorkoutInput(
            title=source.title,
            performed_on=payload.performed_on,
            status=WorkoutStatus.DRAFT,
            notes=source.notes,
            exercises=exercises,
        ),
        user_id=user_id,
    )
    result = workout_response(workout)
    session.commit()
    return result


@router.get("/dashboard", tags=["Dashboard"])
def dashboard(
    session: DatabaseSession, user_id: CurrentUserId, as_of: CalendarDate | None = None
) -> Dashboard:
    day = as_of if as_of is not None else date.today()
    weekly_offset = day.weekday() + 49
    if day.toordinal() <= weekly_offset:
        raise HTTPException(422, "Choose an as-of date with eight calendar weeks of coverage.")
    first_week = day - timedelta(days=weekly_offset)
    own_workouts = Workout.user_id == user_id
    completed_workouts = Workout.status == WorkoutStatus.COMPLETED

    totals = dict(
        session.execute(
            select(Workout.status, func.count()).where(own_workouts).group_by(Workout.status)
        ).all()
    )
    logged_sets = session.scalar(
        select(func.count(WorkoutSet.id))
        .join(WorkoutExercise, WorkoutSet.workout_exercise_id == WorkoutExercise.id)
        .join(Workout, WorkoutExercise.workout_id == Workout.id)
        .where(own_workouts, completed_workouts, WorkoutSet.status != SetStatus.PLANNED)
    )
    week_totals: Counter[date] = Counter()
    performed_on = session.scalars(
        select(Workout.performed_on).where(
            own_workouts, completed_workouts, Workout.performed_on.between(first_week, day)
        )
    )
    for workout_day in performed_on:
        week_totals[workout_day - timedelta(days=workout_day.weekday())] += 1
    cardio_weeks = cardio.weekly(cardio.owner_entries(session, user_id=user_id), today=day, weeks=8)
    return Dashboard(
        completed_workouts=totals.get(WorkoutStatus.COMPLETED, 0),
        draft_workouts=totals.get(WorkoutStatus.DRAFT, 0),
        logged_sets=logged_sets or 0,
        recent_workouts=workout_summaries(session, user_id=user_id, limit=5),
        weekly_activity=[
            WeeklyActivity(
                week_start=week.week_start,
                workouts=week_totals[week.week_start],
                cardio=week.entries,
                cardio_duration_s=week.duration_s,
                cardio_distance_m=week.distance_m,
            )
            for week in cardio_weeks
        ],
    )
