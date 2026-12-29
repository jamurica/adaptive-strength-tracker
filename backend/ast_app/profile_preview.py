"""What another training profile would change, before it is chosen (V0.5b, DECISIONS 089).

The preview computes the same results as the pages, once with the profile in use and once with the
other one, and stores nothing.
"""

from collections.abc import Sequence
from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ast_app import own_plans
from ast_app.analytics import MapPeriod, VolumeLevel
from ast_app.analytics.muscle_map import shown_value, volume_level
from ast_app.database import get_session
from ast_app.domain import GoalRecordStatus, LoadingConvention, ProfileName
from ast_app.identity import CurrentUserId
from ast_app.models import Goal
from ast_app.next_workout import (
    Lightener,
    Live,
    ModuleDraft,
    Planner,
    Request,
    compute,
    selected_rows,
    stored_request,
)
from ast_app.observation_store import exercise_names
from ast_app.own_plan_progress import follow_plan
from ast_app.planning import aims_above_range, needs_own_load
from ast_app.progression import (
    awaiting_targets,
    observations_by_key,
    range_source,
    trained_ranges,
)
from ast_app.schemas import APIModel
from ast_app.strength import optional_kg
from ast_app.training import map_config, owner_map
from ast_app.user_settings import MAP_FIELDS, Choices, OwnerChoices, Source

router = APIRouter(prefix="/settings/profiles", tags=["Settings"])
DatabaseSession = Annotated[Session, Depends(get_session)]

# The settings that a profile can set.
PROFILE_FIELDS = ("default_sets", *MAP_FIELDS)


class ValueInUseRead(APIModel):
    # Null follows the last workouts.
    value: float | None
    source: Source


class ValueChangeRead(APIModel):
    name: str
    now: ValueInUseRead
    then: ValueInUseRead


class RangeRead(APIModel):
    low: int
    high: int


class RangeChangeRead(APIModel):
    exercise_id: UUID
    exercise_name: str
    now: RangeRead
    then: RangeRead


class PreviewItemRead(APIModel):
    exercise_name: str
    sets: int
    rep_low: int
    rep_high: int
    target_reps: int | None
    above_range: bool
    target_rir: float
    loading_convention: LoadingConvention
    load_kg: float | None
    needs_own_load: bool


class LevelChangeRead(APIModel):
    region: str
    weighted_sets_per_week: float
    now: VolumeLevel
    then: VolumeLevel


class ProfilePreviewRead(APIModel):
    current: ProfileName
    profile: ProfileName
    # Every value that a profile can set, also when it stays.
    values: list[ValueChangeRead]
    # Exercises with a set in the last year: those with another range, and how many keep an own one.
    ranges: list[RangeChangeRead]
    trained_exercises: int
    own_ranges: int
    workout_on: date
    workout_now: list[PreviewItemRead]
    workout_then: list[PreviewItemRead]
    # Regions of the map with another level over the last 28 days.
    levels: list[LevelChangeRead]
    # What does not change.
    open_targets: int
    waiting_proposals: int
    goals: int


def value_in_use(choices: Choices, name: str) -> ValueInUseRead:
    return ValueInUseRead(value=getattr(choices.settings, name), source=choices.source(name))


def level_changes(
    session: Session, now: Choices, then: Choices, *, user_id: str
) -> list[LevelChangeRead]:
    current = map_config(now.settings)
    other = map_config(then.settings)
    result = owner_map(
        session, current, user_id=user_id, as_of=date.today(), period=MapPeriod.LAST_28_DAYS
    )
    found = []
    for region in result.regions:
        weekly = shown_value(region.weighted_sets_per_week)
        levels = volume_level(weekly, current), volume_level(weekly, other)
        if levels[0] != levels[1]:
            found.append(
                LevelChangeRead(
                    region=region.region.slug,
                    weighted_sets_per_week=float(weekly),
                    now=levels[0],
                    then=levels[1],
                )
            )
    return found


def items_read(
    live: Live | ModuleDraft, names: dict[str, str], lightener: Lightener | None
) -> list[PreviewItemRead]:
    ordinary = [item.candidate for item in live.proposal.items]
    shown = [lightener.target(item).candidate if lightener else item for item in ordinary]
    return [
        PreviewItemRead(
            exercise_name=names[item.exercise_id],
            sets=item.sets,
            rep_low=item.rep_low,
            rep_high=item.rep_high,
            target_reps=item.target_reps,
            above_range=aims_above_range(usual, item),
            target_rir=float(item.target_rir),
            loading_convention=item.key.loading_convention,
            load_kg=optional_kg(item.load_kg),
            needs_own_load=needs_own_load(item),
        )
        for usual, item in zip(ordinary, shown, strict=True)
    ]


@router.get("/{name}/preview")
def preview_profile(
    name: ProfileName, session: DatabaseSession, choices: OwnerChoices, user_id: CurrentUserId
) -> ProfilePreviewRead:
    then = choices.with_profile(name)
    planner = Planner(session, choices, user_id)
    active = own_plans.active_plan(session, user_id=user_id)
    rows = planner.rows() if active is not None else selected_rows(planner.rows())
    waiting = bool(rows) and planner.outcome(rows[0]) is None
    # The gym and the size that Next workout starts with.
    request = stored_request(rows[0]) if waiting else Request()
    day = planner.reference_date(None)
    planners = (planner, planner.with_profile(name))
    lives: Sequence[Live | ModuleDraft]
    if active is not None:
        # The next module of the plan that is on. A profile fills in what the plan leaves open.
        followed = follow_plan(planner, active, rows)
        lives = [
            item.module_draft(
                followed, followed.progress.next_label, as_of=day, gym_id=request.gym_id
            )
            for item in planners
        ]
    else:
        lives = [compute(item, day, request, rows) for item in planners]
    ranges = trained_ranges(session, choices.settings, user_id=user_id)
    others = trained_ranges(session, then.settings, user_id=user_id)
    names = exercise_names(
        session, {*ranges, *(item for live in lives for item in live.proposal.exercise_ids)}
    )
    changed = [
        RangeChangeRead(
            exercise_id=item,
            exercise_name=names[item],
            now=RangeRead(low=used.low, high=used.high),
            then=RangeRead(low=others[item].low, high=others[item].high),
        )
        for item, used in ranges.items()
        if (used.low, used.high) != (others[item].low, others[item].high)
    ]
    targets = awaiting_targets(
        session, user_id=user_id, grouped=observations_by_key(planner.observations)
    )
    goals = session.scalar(
        select(func.count())
        .select_from(Goal)
        .where(Goal.user_id == user_id, Goal.status == GoalRecordStatus.ACTIVE)
    )
    return ProfilePreviewRead(
        current=choices.profile,
        profile=name,
        values=[
            ValueChangeRead(
                name=field, now=value_in_use(choices, field), then=value_in_use(then, field)
            )
            for field in PROFILE_FIELDS
        ],
        ranges=sorted(changed, key=lambda item: item.exercise_name.lower()),
        trained_exercises=len(ranges),
        own_ranges=sum(range_source(item) == "own" for item in ranges.values()),
        workout_on=day,
        workout_now=items_read(lives[0], names, planners[0].lighter_on(day)),
        workout_then=items_read(lives[1], names, planners[1].lighter_on(day)),
        levels=level_changes(session, choices, then, user_id=user_id),
        open_targets=len(targets),
        waiting_proposals=int(waiting),
        goals=goals or 0,
    )
