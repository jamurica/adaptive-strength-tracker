from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ast_app.database import get_session
from ast_app.domain import normalize_name
from ast_app.identity import CurrentUserId
from ast_app.models import Equipment, Gym
from ast_app.schemas import EquipmentInput, EquipmentRead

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
