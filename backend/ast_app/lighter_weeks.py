"""Lighter weeks that the owner switches on (DECISIONS 105).

A week is up to 7 days. Whether a workout is in one follows from its date, so nothing is stored in
the workout, and undoing a week makes its workouts ordinary again. AST never suggests a week and does
not judge fatigue.
"""

from datetime import date, timedelta
from enum import StrEnum
from typing import Annotated, Self
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import model_validator
from sqlalchemy import ColumnElement, and_, func, select
from sqlalchemy.orm import Session

from ast_app.database import get_session
from ast_app.domain import WorkoutStatus
from ast_app.identity import CurrentUserId
from ast_app.models import LighterWeek, Workout
from ast_app.schemas import APIModel
from ast_app.user_settings import OwnerSettings

router = APIRouter(prefix="/lighter-weeks", tags=["Lighter weeks"])
DatabaseSession = Annotated[Session, Depends(get_session)]

# From the first to the last day of a whole week.
MOST_DAYS_LATER = timedelta(days=6)


class WeekInput(APIModel):
    starts_on: date
    # The last lighter day. Null: 7 days from the first one.
    ends_on: date | None = None

    @model_validator(mode="after")
    def days(self) -> Self:
        if self.starts_on > date.max - MOST_DAYS_LATER:
            raise ValueError("Choose an earlier first day.")
        if self.ends_on is not None and not (
            self.starts_on <= self.ends_on <= self.starts_on + MOST_DAYS_LATER
        ):
            raise ValueError(
                "A lighter week has 1 to 7 days, and its last day is not before the first."
            )
        return self

    @property
    def last_day(self) -> date:
        return self.ends_on or self.starts_on + MOST_DAYS_LATER


class WeekState(StrEnum):
    UPCOMING = "upcoming"
    CURRENT = "current"
    PAST = "past"


class WeekRead(APIModel):
    id: UUID
    starts_on: date
    ends_on: date
    state: WeekState
    # Completed workouts dated in it.
    workouts: int
    # Whether it can end before its last day, and whether today stays in it then, because a workout
    # of today is logged.
    can_end: bool
    keeps_today: bool


class LighterWeeksRead(APIModel):
    today: date
    # What a workout keeps in such a week, in percent of the ordinary load and sets.
    load_percent: int
    sets_percent: int
    # The newest first.
    weeks: list[WeekRead]


def sharing_days(user_id: str, first: date, last: date) -> ColumnElement[bool]:
    """The weeks of an owner that have one of these days."""
    return and_(
        LighterWeek.user_id == user_id, LighterWeek.starts_on <= last, LighterWeek.ends_on >= first
    )


def workouts_between(
    session: Session, first: date, last: date, *, user_id: str, completed: bool
) -> int:
    conditions = [Workout.user_id == user_id, Workout.performed_on.between(first, last)]
    if completed:
        conditions.append(Workout.status == WorkoutStatus.COMPLETED)
    return session.scalar(select(func.count()).select_from(Workout).where(*conditions)) or 0


def last_day_if_ended(session: Session, week: LighterWeek, today: date) -> date:
    """Today when a workout of today is there already, also a draft, else the day before."""
    trained = workouts_between(session, today, today, user_id=week.user_id, completed=False)
    return today if trained else today - timedelta(days=1)


def state_of(week: LighterWeek, today: date) -> WeekState:
    if week.starts_on > today:
        return WeekState.UPCOMING
    return WeekState.CURRENT if week.ends_on >= today else WeekState.PAST


def week_read(session: Session, week: LighterWeek, today: date) -> WeekRead:
    state = state_of(week, today)
    last = last_day_if_ended(session, week, today) if state == WeekState.CURRENT else week.ends_on
    return WeekRead(
        id=week.id,
        starts_on=week.starts_on,
        ends_on=week.ends_on,
        state=state,
        workouts=workouts_between(
            session, week.starts_on, week.ends_on, user_id=week.user_id, completed=True
        ),
        can_end=last < week.ends_on,
        keeps_today=state == WeekState.CURRENT and last == today,
    )


def weeks_read(session: Session, settings: OwnerSettings, *, user_id: str) -> LighterWeeksRead:
    today = date.today()
    rows = session.scalars(
        select(LighterWeek)
        .where(LighterWeek.user_id == user_id)
        .order_by(LighterWeek.starts_on.desc())
    )
    return LighterWeeksRead(
        today=today,
        load_percent=settings.lighter_load_percent,
        sets_percent=settings.lighter_sets_percent,
        weeks=[week_read(session, row, today) for row in rows],
    )


def get_week(session: Session, week_id: UUID, *, user_id: str) -> LighterWeek:
    row = session.scalar(
        select(LighterWeek).where(LighterWeek.id == str(week_id), LighterWeek.user_id == user_id)
    )
    if row is None:
        raise HTTPException(404, "Lighter week not found.")
    return row


def set_days(session: Session, week: LighterWeek, payload: WeekInput) -> None:
    others = sharing_days(week.user_id, payload.starts_on, payload.last_day)
    with session.no_autoflush:
        found = session.scalars(select(LighterWeek).where(others)).all()
    if other := next((row for row in found if row is not week), None):
        raise HTTPException(
            409,
            f"The lighter week from {other.starts_on.isoformat()} to {other.ends_on.isoformat()} "
            "has some of these days. Change its days first.",
        )
    week.starts_on, week.ends_on = payload.starts_on, payload.last_day


@router.get("")
def list_weeks(
    session: DatabaseSession, settings: OwnerSettings, user_id: CurrentUserId
) -> LighterWeeksRead:
    return weeks_read(session, settings, user_id=user_id)


@router.post("", status_code=201)
def add_week(
    payload: WeekInput, session: DatabaseSession, settings: OwnerSettings, user_id: CurrentUserId
) -> LighterWeeksRead:
    """Switch a week on, also one in the past or in the future."""
    week = LighterWeek(user_id=user_id)
    set_days(session, week, payload)
    session.add(week)
    session.flush()
    result = weeks_read(session, settings, user_id=user_id)
    session.commit()
    return result


@router.put("/{week_id}")
def change_week(
    week_id: UUID,
    payload: WeekInput,
    session: DatabaseSession,
    settings: OwnerSettings,
    user_id: CurrentUserId,
) -> LighterWeeksRead:
    set_days(session, get_week(session, week_id, user_id=user_id), payload)
    session.flush()
    result = weeks_read(session, settings, user_id=user_id)
    session.commit()
    return result


@router.post("/{week_id}/end")
def end_week(
    week_id: UUID, session: DatabaseSession, settings: OwnerSettings, user_id: CurrentUserId
) -> LighterWeeksRead:
    """Make the days from today on ordinary ones. Nothing is left of a week that began today."""
    week = get_week(session, week_id, user_id=user_id)
    today = date.today()
    if state_of(week, today) != WeekState.CURRENT:
        raise HTTPException(409, "Only the lighter week of today can end now.")
    last = min(week.ends_on, last_day_if_ended(session, week, today))
    if last < week.starts_on:
        session.delete(week)
    else:
        week.ends_on = last
    session.flush()
    result = weeks_read(session, settings, user_id=user_id)
    session.commit()
    return result


@router.delete("/{week_id}", status_code=204)
def undo_week(week_id: UUID, session: DatabaseSession, user_id: CurrentUserId) -> Response:
    """Take a week back. Its workouts are ordinary ones again."""
    session.delete(get_week(session, week_id, user_id=user_id))
    session.commit()
    return Response(status_code=204)
