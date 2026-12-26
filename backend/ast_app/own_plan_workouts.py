"""Workouts in an own plan: what each counted as, what comes next, and the owner's corrections.

``GET /plans/progress`` is about the plan that is on. Everything is worked out on the request; only
a correction is stored (DECISIONS 093).
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ast_app import own_plans
from ast_app.database import get_session
from ast_app.domain import WorkoutStatus
from ast_app.identity import CurrentUserId
from ast_app.models import PlanWorkoutMark, TrainingPlan, Workout
from ast_app.next_workout import Planner
from ast_app.own_plan_progress import (
    CountedWorkoutRead,
    FollowedPlan,
    PlanProgressRead,
    counted_reads,
    follow_plan,
    progress_read,
)
from ast_app.schemas import APIModel
from ast_app.user_settings import OwnerChoices

router = APIRouter(prefix="/plans", tags=["Own training plans"])
DatabaseSession = Annotated[Session, Depends(get_session)]

NO_WORKOUT = "Workout not found."
BEFORE_THE_PLAN = (
    "This workout is from before the plan or has no completed set, so it does not count in it."
)


class WorkoutMark(APIModel):
    # Null: the workout was outside the plan.
    module: own_plans.Label | None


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
    """What the workouts since the plan was saved counted as, newest first.

    ``limit`` is for the list of all. Workouts that are asked for by name are all in the answer.
    """
    plan = own_plans.get_plan(session, plan_id, user_id=user_id)
    followed = followed_plan(session, choices, plan, user_id=user_id)
    wanted = {str(item) for item in workout} if workout is not None else None
    found = [
        item
        for item in reversed(followed.progress.workouts)
        if wanted is None or item.workout.workout_id in wanted
    ]
    return counted_reads(session, found[:limit] if wanted is None else found, user_id=user_id)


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
        raise HTTPException(409, BEFORE_THE_PLAN)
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
