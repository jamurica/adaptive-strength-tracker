"""Workouts in an own plan: what each counted as, what comes next, and the owner's corrections.

``GET /plans/progress`` is about the plan that is on. Everything is worked out on the request; only
a correction is stored (DECISIONS 093).
"""

from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ast_app import own_plans
from ast_app.database import get_session
from ast_app.domain import PlanMuscle, WorkoutStatus
from ast_app.identity import CurrentUserId
from ast_app.models import PlanWorkoutMark, TrainingPlan, Workout
from ast_app.next_workout import Planner
from ast_app.observation_store import exercise_names, workout_titles
from ast_app.own_plan_progress import FollowedPlan, follow_plan
from ast_app.planning.own_plan import DecidedBy, PlanLine, PlannedWorkout, Verdict
from ast_app.schemas import APIModel
from ast_app.user_settings import OwnerChoices

router = APIRouter(prefix="/plans", tags=["Own training plans"])
DatabaseSession = Annotated[Session, Depends(get_session)]

NO_WORKOUT = "Workout not found."
BEFORE_THE_PLAN = (
    "This workout is from before the plan or has no completed set, so it does not count in it."
)


class LineName(APIModel):
    """What a line asks for: an exercise by its name, or a muscle."""

    exercise_name: str | None
    muscle: PlanMuscle | None


class CountedWorkoutRead(APIModel):
    workout_id: UUID
    workout_title: str | None
    performed_on: date
    verdict: Verdict
    decided_by: DecidedBy
    # The module it counts as, or the closest one when it does not count. Null: none is close.
    module: str | None
    module_name: str | None
    # Modules that fit equally. Only the owner can say which one it was.
    choices: list[str]
    trained: int
    lines: int
    missing: list[LineName]
    # The revision of the plan that applied then.
    revision: int


class ModuleRead(APIModel):
    label: str
    name: str | None
    last_done: date | None
    # The module that comes after it, when it is trained now.
    then: str
    in_order: bool


class SkippedRead(APIModel):
    label: str
    name: str | None
    last_done: date | None


class PlanProgressRead(APIModel):
    plan_id: UUID
    plan_name: str
    revision: int
    order: list[str]
    # The next place in the order, and its module.
    next_place: int
    next: str
    next_name: str | None
    # The last workout that counted.
    last: CountedWorkoutRead | None
    skipped: list[SkippedRead]
    # The newest workout that fits two modules equally, while nothing counted after it.
    question: CountedWorkoutRead | None
    # The newest workout with less than half of a module, which can be counted as done.
    not_counted: CountedWorkoutRead | None
    modules: list[ModuleRead]


class WorkoutMark(APIModel):
    # Null: the workout was outside the plan.
    module: own_plans.Label | None


def counted_reads(
    session: Session, items: list[PlannedWorkout], *, user_id: str
) -> list[CountedWorkoutRead]:
    titles = workout_titles(session, (item.workout.workout_id for item in items), user_id=user_id)
    missing = {id(item): item.fit.missing if item.fit else () for item in items}
    names = exercise_names(
        session,
        {line.exercise_id for lines in missing.values() for line in lines if line.exercise_id},
    )

    def line_name(line: PlanLine) -> LineName:
        return LineName(exercise_name=names.get(line.exercise_id or ""), muscle=line.muscle)

    return [
        CountedWorkoutRead(
            workout_id=UUID(item.workout.workout_id),
            workout_title=titles.get(item.workout.workout_id),
            performed_on=item.workout.performed_on,
            verdict=item.verdict,
            decided_by=item.decided_by,
            module=item.fit.module.label if item.fit else None,
            module_name=item.fit.module.name if item.fit else None,
            choices=list(item.choices),
            trained=len(item.fit.trained) if item.fit else 0,
            lines=len(item.fit.module.lines) if item.fit else 0,
            missing=[line_name(line) for line in missing[id(item)]],
            revision=item.revision.number,
        )
        for item in items
    ]


def progress_read(session: Session, followed: FollowedPlan, *, user_id: str) -> PlanProgressRead:
    progress, plan = followed.progress, followed.plan
    named = [progress.last_counted, progress.question, progress.not_counted]
    known = {
        read.workout_id: read
        for read in counted_reads(session, [item for item in named if item], user_id=user_id)
    }
    last, question, not_counted = (
        known[UUID(item.workout.workout_id)] if item else None for item in named
    )
    return PlanProgressRead(
        plan_id=plan.id,
        plan_name=plan.name,
        revision=plan.current.number,
        order=list(progress.revision.places),
        next_place=progress.next_place,
        next=progress.next_label,
        next_name=followed.name_of(progress.next_label),
        last=last,
        skipped=[
            SkippedRead(
                label=item.label, name=followed.name_of(item.label), last_done=item.last_done
            )
            for item in progress.skipped
        ],
        question=question,
        not_counted=not_counted,
        modules=[
            ModuleRead(
                label=module.label,
                name=module.name,
                last_done=progress.last_done.get(module.label),
                then=progress.after(module.label),
                in_order=module.label in progress.revision.places,
            )
            for module in progress.revision.modules
        ],
    )


def followed_plan(
    session: Session, choices: OwnerChoices, plan: TrainingPlan, *, user_id: str
) -> FollowedPlan:
    planner = Planner(session, choices, user_id)
    return follow_plan(planner, plan, planner.rows())


@router.get("/progress")
def active_progress(
    session: DatabaseSession, choices: OwnerChoices, user_id: CurrentUserId
) -> PlanProgressRead | None:
    """The place in the plan that is on, or null when none is."""
    plan = own_plans.active_plan(session, user_id=user_id)
    if plan is None:
        return None
    return progress_read(
        session, followed_plan(session, choices, plan, user_id=user_id), user_id=user_id
    )


@router.get("/{plan_id}/progress")
def plan_progress(
    plan_id: UUID, session: DatabaseSession, choices: OwnerChoices, user_id: CurrentUserId
) -> PlanProgressRead:
    """The place in any plan, also in one that is off."""
    plan = own_plans.get_plan(session, plan_id, user_id=user_id)
    return progress_read(
        session, followed_plan(session, choices, plan, user_id=user_id), user_id=user_id
    )


@router.get("/{plan_id}/workouts")
def plan_workouts(
    plan_id: UUID,
    session: DatabaseSession,
    choices: OwnerChoices,
    user_id: CurrentUserId,
    workout: Annotated[list[UUID] | None, Query(max_length=200)] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 20,
) -> list[CountedWorkoutRead]:
    """What the workouts since the plan was saved counted as, newest first."""
    plan = own_plans.get_plan(session, plan_id, user_id=user_id)
    followed = followed_plan(session, choices, plan, user_id=user_id)
    wanted = {str(item) for item in workout} if workout is not None else None
    found = [
        item
        for item in reversed(followed.progress.workouts)
        if wanted is None or item.workout.workout_id in wanted
    ]
    return counted_reads(session, found[:limit], user_id=user_id)


def owned_workout(session: Session, workout_id: UUID, *, user_id: str) -> Workout:
    row = session.scalar(
        select(Workout).where(Workout.id == str(workout_id), Workout.user_id == user_id)
    )
    if row is None:
        raise HTTPException(404, NO_WORKOUT)
    return row


def counted_now(
    session: Session,
    choices: OwnerChoices,
    plan: TrainingPlan,
    workout_id: UUID,
    *,
    user_id: str,
) -> CountedWorkoutRead:
    followed = followed_plan(session, choices, plan, user_id=user_id)
    found = [
        item for item in followed.progress.workouts if item.workout.workout_id == str(workout_id)
    ]
    if not found:
        raise HTTPException(
            409, "This workout is from before the plan, so it does not count in it."
        )
    [read] = counted_reads(session, found, user_id=user_id)
    return read


@router.put("/{plan_id}/workouts/{workout_id}")
def mark_workout(
    plan_id: UUID,
    workout_id: UUID,
    payload: WorkoutMark,
    session: DatabaseSession,
    choices: OwnerChoices,
    user_id: CurrentUserId,
) -> CountedWorkoutRead:
    """Say what a workout was in the plan. It stays until it is changed or taken back."""
    plan = own_plans.get_plan(session, plan_id, user_id=user_id)
    workout = owned_workout(session, workout_id, user_id=user_id)
    if workout.status != WorkoutStatus.COMPLETED:
        raise HTTPException(409, "Only a completed workout counts in a plan.")
    before = counted_now(session, choices, plan, workout_id, user_id=user_id)
    revision = next(item for item in plan.revisions if item.number == before.revision)
    if payload.module is not None and payload.module not in {m.label for m in revision.modules}:
        raise HTTPException(422, f"The plan had no module {payload.module} at that time.")
    mark = next((item for item in plan.marks if item.workout_id == workout.id), None)
    if mark is None:
        plan.marks.append(PlanWorkoutMark(workout_id=workout.id, module=payload.module))
    else:
        mark.module = payload.module
    session.flush()
    result = counted_now(session, choices, plan, workout_id, user_id=user_id)
    session.commit()
    return result


@router.delete("/{plan_id}/workouts/{workout_id}")
def unmark_workout(
    plan_id: UUID,
    workout_id: UUID,
    session: DatabaseSession,
    choices: OwnerChoices,
    user_id: CurrentUserId,
) -> CountedWorkoutRead:
    """Take a correction back, so that the rules decide again."""
    plan = own_plans.get_plan(session, plan_id, user_id=user_id)
    owned_workout(session, workout_id, user_id=user_id)
    mark = next((item for item in plan.marks if item.workout_id == str(workout_id)), None)
    if mark is not None:
        plan.marks.remove(mark)
        session.flush()
    result = counted_now(session, choices, plan, workout_id, user_id=user_id)
    session.commit()
    return result
