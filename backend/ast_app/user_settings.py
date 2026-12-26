"""The owner's own settings (DECISIONS 084).

The owner's value goes first, then the environment variable, then the default. A value that is not
set follows the installation, so nobody who never opens the page Settings notices it.

Endpoints with personal data depend on ``OwnerSettings`` and get the settings with the owner's
values in them. The analytics code reads one ``Settings`` object and does not know where a value
comes from.
"""

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Self

from fastapi import APIRouter, Depends, Request
from pydantic import Field, model_validator
from sqlalchemy.orm import Session

from ast_app.config import Settings
from ast_app.database import get_session
from ast_app.identity import CurrentUserId
from ast_app.models import UserSettings, utc_now
from ast_app.observation_store import to_decimal
from ast_app.schemas import APIModel

router = APIRouter(prefix="/settings", tags=["Settings"])
DatabaseSession = Annotated[Session, Depends(get_session)]

# The limits of the muscle map are compared with values shown to 0.01 (DECISIONS 043).
MapLimit = Annotated[Decimal, Field(gt=0, le=1000, decimal_places=2)]


class SettingsInput(APIModel):
    """The whole set of own values. A null value is not set and follows the installation."""

    muscle_map_moderate_from: MapLimit | None = None
    muscle_map_high_above: MapLimit | None = None
    body_mass_max_age_days: Annotated[int, Field(strict=True, ge=0, le=365)] | None = None
    default_exercises: Annotated[int, Field(strict=True, ge=1, le=10)] | None = None
    default_sets: Annotated[int, Field(strict=True, ge=1, le=6)] | None = None

    @model_validator(mode="after")
    def map_limits(self) -> Self:
        low, high = self.muscle_map_moderate_from, self.muscle_map_high_above
        # One own limit beside one of the installation could contradict it after a change there.
        if (low is None) != (high is None):
            raise ValueError("Set both limits of the muscle map, or none.")
        if low is not None and high is not None and high < low:
            raise ValueError('"High above" cannot be lower than "moderate from".')
        return self


class SettingsValues(APIModel):
    muscle_map_moderate_from: float | None
    muscle_map_high_above: float | None
    body_mass_max_age_days: int | None
    default_exercises: int | None
    default_sets: int | None


class SettingsRead(APIModel):
    own: SettingsValues
    # What applies where nothing of the owner's is set: the environment, else the default. A null
    # size follows the last workouts.
    installation: SettingsValues
    updated_at: datetime | None


FIELDS = tuple(SettingsInput.model_fields)


def installation_settings(request: Request) -> Settings:
    return request.app.state.settings


def with_own_values(settings: Settings, row: UserSettings | None) -> Settings:
    if row is None:
        return settings
    own = {name: value for name in FIELDS if (value := getattr(row, name)) is not None}
    for name in ("muscle_map_moderate_from", "muscle_map_high_above"):
        if name in own:
            own[name] = to_decimal(own[name])
    return settings.model_copy(update=own)


def owner_settings(
    settings: Annotated[Settings, Depends(installation_settings)],
    session: DatabaseSession,
    user_id: CurrentUserId,
) -> Settings:
    return with_own_values(settings, session.get(UserSettings, user_id))


OwnerSettings = Annotated[Settings, Depends(owner_settings)]


def settings_read(settings: Settings, row: UserSettings | None) -> SettingsRead:
    return SettingsRead(
        own=SettingsValues.model_validate({name: getattr(row, name, None) for name in FIELDS}),
        installation=SettingsValues.model_validate(
            {name: getattr(settings, name) for name in FIELDS}
        ),
        updated_at=row.updated_at if row is not None else None,
    )


@router.get("")
def get_settings(
    settings: Annotated[Settings, Depends(installation_settings)],
    session: DatabaseSession,
    user_id: CurrentUserId,
) -> SettingsRead:
    return settings_read(settings, session.get(UserSettings, user_id))


@router.put("")
def set_settings(
    payload: SettingsInput,
    settings: Annotated[Settings, Depends(installation_settings)],
    session: DatabaseSession,
    user_id: CurrentUserId,
) -> SettingsRead:
    """Replace the owner's values. Nothing stored earlier changes: analytics are computed again."""
    row = session.get(UserSettings, user_id)
    if row is None:
        row = UserSettings(user_id=user_id)
        session.add(row)
    for name in FIELDS:
        value = getattr(payload, name)
        setattr(row, name, float(value) if isinstance(value, Decimal) else value)
    row.updated_at = utc_now()
    session.flush()
    result = settings_read(settings, row)
    session.commit()
    return result
