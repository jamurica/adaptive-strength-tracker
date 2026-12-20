"""The owner of the current request (DECISIONS 039 and 041).

Every endpoint that reads or writes personal data depends on ``current_user_id`` and passes the
result on explicitly, so no query reads a global owner. AST has one local owner and no login yet.
V0.6 replaces only this dependency.
"""

from typing import Annotated

from fastapi import Depends

from ast_app.models import LOCAL_USER_ID


def current_user_id() -> str:
    return LOCAL_USER_ID


CurrentUserId = Annotated[str, Depends(current_user_id)]
