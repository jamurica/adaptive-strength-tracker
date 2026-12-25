"""The names the owner told the notebook import to remember (DECISIONS 056 and 085).

The import writes them; here the owner sees all of them, points one to another exercise or removes
it. Only later imports change: a workout keeps the exercise it was saved with.
"""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ast_app import catalog
from ast_app.database import get_session
from ast_app.identity import CurrentUserId
from ast_app.models import Exercise, UserExerciseAlias, utc_now
from ast_app.notebook import catalog_exact, chosen_exercise
from ast_app.schemas import APIModel

router = APIRouter(prefix="/notebook/names", tags=["Notebook import"])
DatabaseSession = Annotated[Session, Depends(get_session)]


class ExerciseRead(APIModel):
    id: UUID
    name: str


class RememberedNameRead(APIModel):
    id: UUID
    name: str
    exercise: ExerciseRead
    # What the import would take without this name: an exact name of the catalog, or nothing.
    catalog_exercise: ExerciseRead | None
    updated_at: datetime


class RememberedNameInput(APIModel):
    exercise_id: UUID


def exercise_read(exercise: Exercise) -> ExerciseRead:
    return ExerciseRead(id=UUID(exercise.id), name=exercise.canonical_name)


def name_read(session: Session, row: UserExerciseAlias) -> RememberedNameRead:
    exact = catalog_exact(session, row.name, row.normalized_name)
    known = catalog.resolve_exercise(session, exact.id) if exact is not None else None
    return RememberedNameRead(
        id=UUID(row.id),
        name=row.name,
        exercise=exercise_read(chosen_exercise(session, UUID(row.exercise_id))),
        catalog_exercise=exercise_read(known) if known is not None else None,
        updated_at=row.updated_at,
    )


def get_name(session: Session, name_id: UUID, *, user_id: str) -> UserExerciseAlias:
    row = session.scalar(
        select(UserExerciseAlias).where(
            UserExerciseAlias.id == str(name_id), UserExerciseAlias.user_id == user_id
        )
    )
    if row is None:
        raise HTTPException(404, "Remembered name not found.")
    return row


@router.get("")
def list_names(session: DatabaseSession, user_id: CurrentUserId) -> list[RememberedNameRead]:
    rows = session.scalars(
        select(UserExerciseAlias).where(UserExerciseAlias.user_id == user_id)
    ).all()
    return sorted(
        (name_read(session, row) for row in rows),
        key=lambda item: (item.name.casefold(), str(item.id)),
    )


@router.put("/{name_id}")
def change_name(
    name_id: UUID, payload: RememberedNameInput, session: DatabaseSession, user_id: CurrentUserId
) -> RememberedNameRead:
    """Point a name to another exercise. A merged exercise stands for the one it became."""
    row = get_name(session, name_id, user_id=user_id)
    row.exercise_id = chosen_exercise(session, payload.exercise_id).id
    row.updated_at = utc_now()
    session.flush()
    result = name_read(session, row)
    session.commit()
    return result


@router.delete("/{name_id}", status_code=204)
def remove_name(name_id: UUID, session: DatabaseSession, user_id: CurrentUserId) -> None:
    """Forget a name. The next import asks for it again, or takes the catalog's exercise."""
    session.delete(get_name(session, name_id, user_id=user_id))
    session.commit()
