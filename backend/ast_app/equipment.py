from collections.abc import Collection
from dataclasses import dataclass
from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from ast_app.database import get_session
from ast_app.domain import WorkoutStatus, normalize_name
from ast_app.identity import CurrentUserId
from ast_app.models import Equipment, Gym, Workout, WorkoutExercise
from ast_app.schemas import EquipmentInput, EquipmentRead, EquipmentSuggestion, EquipmentUse

router = APIRouter(tags=["Equipment"])
DatabaseSession = Annotated[Session, Depends(get_session)]


def equipment_response(instance: Equipment) -> EquipmentRead:
    return EquipmentRead.model_validate(instance)


def find_equipment(session: Session, equipment_id: UUID | str, *, user_id: str) -> Equipment | None:
    return session.scalar(
        select(Equipment)
        .where(Equipment.id == str(equipment_id), Equipment.user_id == user_id)
        .options(joinedload(Equipment.gym))
    )


def get_or_create_gym(session: Session, name: str, *, user_id: str) -> Gym:
    normalized = normalize_name(name)
    gym = session.scalar(
        select(Gym).where(Gym.user_id == user_id, Gym.normalized_name == normalized)
    )
    if gym is None:
        gym = Gym(user_id=user_id, name=name, normalized_name=normalized)
        session.add(gym)
        session.flush()
    return gym


def apply_equipment(session: Session, instance: Equipment, payload: EquipmentInput) -> None:
    gym = None
    if payload.gym_name is not None:
        gym = get_or_create_gym(session, payload.gym_name, user_id=instance.user_id)
    normalized = normalize_name(payload.name)
    duplicate = session.scalar(
        select(Equipment).where(
            Equipment.user_id == instance.user_id,
            Equipment.gym_id == (gym.id if gym is not None else None),
            Equipment.normalized_name == normalized,
        )
    )
    if duplicate is not None and duplicate.id != instance.id:
        raise HTTPException(409, "Equipment at this location already uses that name.")
    for field, value in payload.model_dump(mode="json", exclude={"gym_name"}).items():
        setattr(instance, field, value)
    instance.normalized_name = normalized
    instance.gym = gym


def create_equipment(
    session: Session,
    payload: EquipmentInput,
    *,
    user_id: str,
    equipment_id: UUID | str | None = None,
) -> Equipment:
    instance = Equipment(
        id=str(equipment_id) if equipment_id is not None else None, user_id=user_id
    )
    apply_equipment(session, instance, payload)
    session.add(instance)
    session.flush()
    return instance


@dataclass(frozen=True)
class UsedEquipment:
    equipment: Equipment
    last_used_on: date


def used_equipment(
    session: Session, *, user_id: str, exercise_ids: Collection[str] | None = None
) -> dict[tuple[str, str], list[UsedEquipment]]:
    """The equipment of the owner's completed workouts by exercise and gym, the last used first.

    A workout has no gym of its own, so equipment without a gym belongs to no history here.
    """
    last_used_on = func.max(Workout.performed_on)
    query = (
        select(WorkoutExercise.exercise_id, WorkoutExercise.equipment_id, last_used_on)
        .join(Workout, WorkoutExercise.workout_id == Workout.id)
        .join(Equipment, WorkoutExercise.equipment_id == Equipment.id)
        .where(
            Workout.user_id == user_id,
            Workout.status == WorkoutStatus.COMPLETED,
            Equipment.user_id == user_id,
            Equipment.gym_id.is_not(None),
        )
        .group_by(WorkoutExercise.exercise_id, WorkoutExercise.equipment_id)
        .order_by(last_used_on.desc(), func.max(Workout.created_at).desc(), Equipment.id)
    )
    if exercise_ids is not None:
        query = query.where(WorkoutExercise.exercise_id.in_(exercise_ids))
    rows = session.execute(query).all()
    devices = {
        device.id: device
        for device in session.scalars(
            select(Equipment)
            .where(Equipment.user_id == user_id, Equipment.id.in_({row[1] for row in rows}))
            .options(joinedload(Equipment.gym))
        )
    }
    used: dict[tuple[str, str], list[UsedEquipment]] = {}
    for exercise_id, equipment_id, day in rows:
        device = devices[equipment_id]
        used.setdefault((exercise_id, device.gym_id), []).append(UsedEquipment(device, day))
    return used


def suggested_equipment(used: list[UsedEquipment]) -> Equipment | None:
    """The only equipment used for the exercise at the gym. Several are a question, not a guess."""
    return used[0].equipment if len(used) == 1 else None


@router.get("/equipment/suggestions")
def list_suggestions(session: DatabaseSession, user_id: CurrentUserId) -> list[EquipmentSuggestion]:
    """The equipment to suggest for each exercise at each gym. The notebook import has the same rule."""
    result = []
    for (exercise_id, gym_id), used in used_equipment(session, user_id=user_id).items():
        device = suggested_equipment(used)
        result.append(
            EquipmentSuggestion(
                exercise_id=exercise_id,
                gym_id=gym_id,
                equipment_id=device.id if device is not None else None,
                used=[
                    EquipmentUse(equipment_id=item.equipment.id, last_used_on=item.last_used_on)
                    for item in used
                ],
            )
        )
    return result


@router.get("/equipment")
def list_equipment(session: DatabaseSession, user_id: CurrentUserId) -> list[EquipmentRead]:
    equipment = session.scalars(
        select(Equipment)
        .where(Equipment.user_id == user_id)
        .options(joinedload(Equipment.gym))
        .order_by(Equipment.normalized_name, Equipment.id)
    )
    return [equipment_response(instance) for instance in equipment]


@router.post("/equipment", status_code=201)
def post_equipment(
    payload: EquipmentInput, session: DatabaseSession, user_id: CurrentUserId
) -> EquipmentRead:
    instance = create_equipment(session, payload, user_id=user_id)
    result = equipment_response(instance)
    session.commit()
    return result


@router.put("/equipment/{equipment_id}")
def put_equipment(
    equipment_id: UUID, payload: EquipmentInput, session: DatabaseSession, user_id: CurrentUserId
) -> EquipmentRead:
    instance = find_equipment(session, equipment_id, user_id=user_id)
    if instance is None:
        raise HTTPException(404, "Equipment not found.")
    apply_equipment(session, instance, payload)
    session.flush()
    result = equipment_response(instance)
    session.commit()
    return result
