from collections.abc import Collection
from dataclasses import dataclass
from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from ast_app.analytics import ComparisonKey
from ast_app.database import get_session
from ast_app.domain import Execution, LoadingConvention, WorkoutStatus, normalize_name
from ast_app.identity import CurrentUserId
from ast_app.models import Equipment, Exercise, Gym, Workout, WorkoutExercise
from ast_app.schemas import (
    ComparisonGroupEntries,
    EquipmentHistoryRead,
    EquipmentInput,
    EquipmentRead,
    EquipmentSuggestion,
    EquipmentUse,
)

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


def known(value: str | None) -> str | None:
    return value if value is not None and value != "unknown" else None


def usual_loading(
    exercise: Exercise | None, device: Equipment | None
) -> tuple[LoadingConvention, Execution]:
    """How loads are meant: as the equipment says, else as usual for the exercise."""
    sources = [item for item in (device, exercise) if item is not None]
    conventions = (known(item.loading_convention) for item in sources)
    executions = (known(item.execution) for item in sources)
    return (
        LoadingConvention(next(filter(None, conventions), LoadingConvention.UNKNOWN)),
        Execution(next(filter(None, executions), Execution.UNKNOWN)),
    )


@dataclass(frozen=True)
class GroupEntries:
    """How often an exercise was done in one comparison group, and when last."""

    key: ComparisonKey
    entries: int
    last_used_on: date


@dataclass(frozen=True)
class UsedEquipment:
    equipment: Equipment
    last_used_on: date


@dataclass(frozen=True)
class EquipmentHistory:
    """What the owner's completed workouts say about equipment, the last used first."""

    groups: list[GroupEntries]
    devices: dict[str, Equipment]

    def used_at(self, exercise_id: str, gym_id: str | None) -> list[UsedEquipment]:
        """The equipment used for the exercise at the gym. Equipment without a gym is at none."""
        used: dict[str, UsedEquipment] = {}
        for group in self.groups:
            device = self.devices.get(group.key.equipment_id or "")
            if group.key.exercise_id != exercise_id or device is None or gym_id is None:
                continue
            if device.gym_id == gym_id:
                used.setdefault(device.id, UsedEquipment(device, group.last_used_on))
        return list(used.values())

    def suggestion(self, exercise: Exercise, gym_id: str | None) -> Equipment | None:
        """The equipment to fill in, or None when that is for the user to say.

        It has to be the only one used for the exercise at the gym, and it has to go on with a
        comparison group: one that has entries with this loading, and that the exercise did not
        leave for entries without equipment since. A suggestion never moves an exercise itself.
        """
        used = self.used_at(exercise.id, gym_id)
        if len(used) != 1:
            return None
        device = used[0].equipment
        convention, execution = usual_loading(exercise, device)
        key = ComparisonKey(
            exercise_id=exercise.id,
            equipment_id=device.id,
            loading_convention=convention,
            execution=execution,
        )
        last = next((group.last_used_on for group in self.groups if group.key == key), None)
        if last is None or any(
            group.key.exercise_id == exercise.id
            and group.key.equipment_id is None
            and group.last_used_on > last
            for group in self.groups
        ):
            return None
        return device


def equipment_history(
    session: Session, *, user_id: str, exercise_ids: Collection[str] | None = None
) -> EquipmentHistory:
    last_used_on = func.max(Workout.performed_on)
    key = (
        WorkoutExercise.exercise_id,
        WorkoutExercise.equipment_id,
        WorkoutExercise.loading_convention,
        WorkoutExercise.execution,
    )
    query = (
        select(*key, func.count(), last_used_on)
        .join(Workout, WorkoutExercise.workout_id == Workout.id)
        .where(Workout.user_id == user_id, Workout.status == WorkoutStatus.COMPLETED)
        .group_by(*key)
        .order_by(last_used_on.desc(), func.max(Workout.created_at).desc(), *key)
    )
    if exercise_ids is not None:
        query = query.where(WorkoutExercise.exercise_id.in_(exercise_ids))
    groups = [
        GroupEntries(
            ComparisonKey(
                exercise_id=exercise_id,
                equipment_id=equipment_id,
                loading_convention=LoadingConvention(convention),
                execution=Execution(execution),
            ),
            entries,
            day,
        )
        for exercise_id, equipment_id, convention, execution, entries, day in session.execute(query)
    ]
    devices = session.scalars(
        select(Equipment)
        .where(Equipment.user_id == user_id)
        .options(joinedload(Equipment.gym))
        .order_by(Equipment.id)
    )
    return EquipmentHistory(groups, {device.id: device for device in devices})


@router.get("/equipment/history")
def read_history(session: DatabaseSession, user_id: CurrentUserId) -> EquipmentHistoryRead:
    """The comparison groups with their entries, and what to suggest for an exercise at a gym.

    The notebook import has the same rule for its suggestions.
    """
    history = equipment_history(session, user_id=user_id)
    pairs = {
        (group.key.exercise_id, device.gym_id): None
        for group in history.groups
        if (device := history.devices.get(group.key.equipment_id or "")) and device.gym_id
    }
    exercises = {
        exercise.id: exercise
        for exercise in session.scalars(
            select(Exercise).where(Exercise.id.in_({exercise_id for exercise_id, _ in pairs}))
        )
    }
    suggestions = []
    for exercise_id, gym_id in pairs:
        device = history.suggestion(exercises[exercise_id], gym_id)
        suggestions.append(
            EquipmentSuggestion(
                exercise_id=exercise_id,
                gym_id=gym_id,
                equipment_id=device.id if device is not None else None,
                used=[
                    EquipmentUse(equipment_id=item.equipment.id, last_used_on=item.last_used_on)
                    for item in history.used_at(exercise_id, gym_id)
                ],
            )
        )
    return EquipmentHistoryRead(
        groups=[
            ComparisonGroupEntries(
                exercise_id=group.key.exercise_id,
                equipment_id=group.key.equipment_id,
                loading_convention=group.key.loading_convention,
                execution=group.key.execution,
                entries=group.entries,
                last_used_on=group.last_used_on,
            )
            for group in history.groups
        ],
        suggestions=suggestions,
    )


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
