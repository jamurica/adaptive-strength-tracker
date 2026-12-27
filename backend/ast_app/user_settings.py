"""The owner's own settings and training profile (DECISIONS 084, 089).

The owner's value goes first, then the profile, then the environment variable, then the default. A
value that is not set follows the next one, so nobody who never opens the page Settings notices it.

Endpoints with personal data depend on ``OwnerSettings`` and get the settings with the owner's
values in them. The analytics code reads one ``Settings`` object and does not know where a value
comes from. The planner needs to know, so it depends on ``OwnerChoices``.
"""

from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from functools import cached_property
from typing import Annotated, Any, Self

from fastapi import APIRouter, Depends, Request
from pydantic import Field, model_validator
from sqlalchemy.orm import Session

from ast_app.config import Settings
from ast_app.database import get_session
from ast_app.domain import ProfileName
from ast_app.identity import CurrentUserId
from ast_app.models import UserSettings, utc_now
from ast_app.observation_store import exercise_names, to_decimal
from ast_app.planning.profiles import PROFILES, TrainingProfile, plan_rules, progression_rules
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
    lighter_load_percent: Annotated[int, Field(strict=True, ge=50, le=95)] | None = None
    lighter_sets_percent: Annotated[int, Field(strict=True, ge=30, le=80)] | None = None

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
    lighter_load_percent: int | None
    lighter_sets_percent: int | None


class Source(StrEnum):
    """Where a value in use comes from, in the order of their right of way."""

    OWN = "own"
    PROFILE = "profile"
    ENVIRONMENT = "environment"
    # The size of the owner's last workouts, where nobody set one.
    RECENT_WORKOUTS = "recent_workouts"
    DEFAULT = "default"


class RegionWeightRead(APIModel):
    region: str
    weight: float


class ExerciseRangeRead(APIModel):
    low: int
    high: int
    # Names in the library, in alphabetical order.
    exercises: list[str]


class ProfileRead(APIModel):
    """What a profile stands for. A null value follows the installation or the last workouts."""

    name: ProfileName
    version: str
    sets: int | None
    map_limits: tuple[float, float] | None
    weights: list[RegionWeightRead]
    # Every exercise without a range below.
    low: int
    high: int
    ranges: list[ExerciseRangeRead]
    # The most that a load worked out again rises at a time, as a share. Null: no limit.
    max_rise: float | None


class ProfileChoiceRead(APIModel):
    name: ProfileName
    source: Source


class ProfileInput(APIModel):
    # Null takes the choice back.
    profile: ProfileName | None


class SettingsRead(APIModel):
    own: SettingsValues
    # What applies where nothing of the owner's is set, and where it comes from. A null size
    # follows the last workouts.
    inherited: SettingsValues
    inherited_from: dict[str, Source]
    profile: ProfileChoiceRead
    profiles: list[ProfileRead]
    updated_at: datetime | None


FIELDS = tuple(SettingsInput.model_fields)
MAP_FIELDS = ("muscle_map_moderate_from", "muscle_map_high_above")


def profile_values(profile: TrainingProfile) -> dict[str, Any]:
    """The settings that a profile sets."""
    found: dict[str, Any] = {}
    if profile.sets is not None:
        found["default_sets"] = profile.sets
    if profile.map_limits is not None:
        found |= zip(MAP_FIELDS, profile.map_limits, strict=True)
    return found


@dataclass(frozen=True)
class Choices:
    """The settings of one owner: the values in use and where each comes from."""

    installation: Settings
    own: Mapping[str, Any]
    chosen_profile: ProfileName | None = None

    @property
    def profile(self) -> ProfileName:
        return self.chosen_profile or self.installation.training_profile

    @cached_property
    def from_profile(self) -> dict[str, Any]:
        return profile_values(PROFILES[self.profile])

    @cached_property
    def inherited(self) -> Settings:
        """The values without the owner's own ones."""
        return self.installation.model_copy(
            update=self.from_profile | {"training_profile": self.profile}
        )

    @cached_property
    def settings(self) -> Settings:
        return self.inherited.model_copy(update=dict(self.own))

    def inherited_from(self, name: str) -> Source:
        if name in self.from_profile:
            return Source.PROFILE
        if getattr(self.installation, name) is None:
            return Source.RECENT_WORKOUTS
        if name in self.installation.model_fields_set:
            return Source.ENVIRONMENT
        return Source.DEFAULT

    def source(self, name: str) -> Source:
        return Source.OWN if name in self.own else self.inherited_from(name)

    def with_profile(self, name: ProfileName) -> "Choices":
        return replace(self, chosen_profile=name)


def installation_settings(request: Request) -> Settings:
    return request.app.state.settings


InstallationSettings = Annotated[Settings, Depends(installation_settings)]


def choices_of(settings: Settings, row: UserSettings | None) -> Choices:
    if row is None:
        return Choices(settings, {})
    own = {name: value for name in FIELDS if (value := getattr(row, name)) is not None}
    own |= {name: to_decimal(own[name]) for name in MAP_FIELDS if name in own}
    chosen = ProfileName(row.training_profile) if row.training_profile else None
    return Choices(settings, own, chosen)


def owner_choices(
    settings: InstallationSettings, session: DatabaseSession, user_id: CurrentUserId
) -> Choices:
    return choices_of(settings, session.get(UserSettings, user_id))


OwnerChoices = Annotated[Choices, Depends(owner_choices)]


def owner_settings(choices: OwnerChoices) -> Settings:
    return choices.settings


OwnerSettings = Annotated[Settings, Depends(owner_settings)]


def profile_reads(session: Session) -> list[ProfileRead]:
    rules = {name: (plan_rules(name), progression_rules(name)) for name in PROFILES}
    names = exercise_names(
        session, {item[0] for _, targets in rules.values() for item in targets.exercise_rep_ranges}
    )
    found = []
    for name, (plan, targets) in rules.items():
        profile = PROFILES[name]
        by_range: dict[tuple[int, int], list[str]] = {}
        for exercise_id, low, high in targets.exercise_rep_ranges:
            if exercise_id in names:
                by_range.setdefault((low, high), []).append(names[exercise_id])
        low, high = targets.default_rep_range
        found.append(
            ProfileRead(
                name=name,
                version=profile.version,
                sets=profile.sets,
                map_limits=profile.map_limits,
                weights=[
                    RegionWeightRead(region=region, weight=weight)
                    for region, weight in plan.region_weights
                ],
                low=low,
                high=high,
                ranges=[
                    ExerciseRangeRead(low=pair[0], high=pair[1], exercises=sorted(exercises))
                    for pair, exercises in by_range.items()
                ],
                max_rise=targets.recalibration_max_rise,
            )
        )
    return found


def values_read(settings: Settings) -> SettingsValues:
    return SettingsValues.model_validate({name: getattr(settings, name) for name in FIELDS})


def settings_read(session: Session, settings: Settings, row: UserSettings | None) -> SettingsRead:
    choices = choices_of(settings, row)
    if choices.chosen_profile is not None:
        source = Source.OWN
    elif "training_profile" in settings.model_fields_set:
        source = Source.ENVIRONMENT
    else:
        source = Source.DEFAULT
    return SettingsRead(
        own=SettingsValues.model_validate({name: getattr(row, name, None) for name in FIELDS}),
        inherited=values_read(choices.inherited),
        inherited_from={name: choices.inherited_from(name) for name in FIELDS},
        profile=ProfileChoiceRead(name=choices.profile, source=source),
        profiles=profile_reads(session),
        updated_at=row.updated_at if row is not None else None,
    )


def changed_row(session: Session, user_id: str) -> UserSettings:
    row = session.get(UserSettings, user_id)
    if row is None:
        row = UserSettings(user_id=user_id)
        session.add(row)
    row.updated_at = utc_now()
    return row


@router.get("")
def get_settings(
    settings: InstallationSettings, session: DatabaseSession, user_id: CurrentUserId
) -> SettingsRead:
    return settings_read(session, settings, session.get(UserSettings, user_id))


@router.put("")
def set_settings(
    payload: SettingsInput,
    settings: InstallationSettings,
    session: DatabaseSession,
    user_id: CurrentUserId,
) -> SettingsRead:
    """Replace the owner's values, except the profile. Analytics are computed again."""
    row = changed_row(session, user_id)
    for name in FIELDS:
        value = getattr(payload, name)
        setattr(row, name, float(value) if isinstance(value, Decimal) else value)
    session.flush()
    result = settings_read(session, settings, row)
    session.commit()
    return result


@router.put("/profile")
def set_profile(
    payload: ProfileInput,
    settings: InstallationSettings,
    session: DatabaseSession,
    user_id: CurrentUserId,
) -> SettingsRead:
    """Choose a training profile. No saved target, proposal or goal changes."""
    row = changed_row(session, user_id)
    row.training_profile = payload.profile
    session.flush()
    result = settings_read(session, settings, row)
    session.commit()
    return result
