"""The owner of the current request (DECISIONS 039 and 041).

Every endpoint that reads or writes personal data depends on ``current_user_id`` and passes the
result on explicitly, so no query reads a global owner. AST has one local owner and no login yet.
V0.6 replaces only this dependency.
"""

from typing import Annotated
from uuid import NAMESPACE_URL, UUID, uuid5

from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ast_app.database import get_session
from ast_app.models import LOCAL_USER_ID, User


def current_user_id() -> str:
    return LOCAL_USER_ID


CurrentUserId = Annotated[str, Depends(current_user_id)]


def training_log_id(session: Session, user_id: str) -> UUID:
    """Names one owner's log in one database.

    The local owner has the same identity in every database, also in the demo, but was created at
    another moment in each. A restored backup or a moved database stays the same log.
    """
    created_at = session.scalar(select(User.created_at).where(User.id == user_id))
    moment = created_at.isoformat() if created_at else ""
    return uuid5(NAMESPACE_URL, f"urn:ast:log:{user_id}:{moment}")


def expected_training_log(
    session: Annotated[Session, Depends(get_session)],
    user_id: CurrentUserId,
    x_ast_log: Annotated[UUID | None, Header()] = None,
) -> None:
    """Refuse a request that a device meant for another log.

    A browser keeps unsent workouts per address, and different databases can run at one address.
    """
    if x_ast_log is not None and x_ast_log != training_log_id(session, user_id):
        raise HTTPException(412, "This workout belongs to another training log.")
