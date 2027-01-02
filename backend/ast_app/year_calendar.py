"""One year day by day (docs/plans/year-calendar.md, DECISIONS 128).

Nothing here is a new rule of counting: the sets count as in the muscle volume, and the workouts, weeks
and cardio entries as in the summary of a month. Everything is worked out on the request.
"""

from collections import Counter
from collections.abc import Sequence
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ast_app.analytics import Period
from ast_app.analytics.months import Month, weeks_with
from ast_app.analytics.volume import volume_exclusion
from ast_app.cardio import owner_entries
from ast_app.database import get_session
from ast_app.identity import CurrentUserId
from ast_app.lighter_weeks import WeekRead
from ast_app.month_summary import lighter_read, logged_workouts, within
from ast_app.observation_store import load_observations
from ast_app.schemas import APIModel

router = APIRouter(tags=["Training analytics"])
DatabaseSession = Annotated[Session, Depends(get_session)]


class DayRead(APIModel):
    """A day with a completed workout or a cardio entry."""

    day: date
    workouts: int
    # Counted sets of all workouts of the day. A workout can have none.
    sets: int
    cardio: int


class YearTotalsRead(APIModel):
    workouts: int
    # Weeks from Monday with a workout on a day of this year.
    weeks: int
    sets: int
    cardio: int


class YearMonthRead(YearTotalsRead):
    month: str


class YearRead(APIModel):
    year: int
    # The last day that is shown: today, or the end of an earlier year.
    until: date
    # The years with a completed workout or a cardio entry up to today, oldest first.
    years: list[int]
    days: list[DayRead]
    totals: YearTotalsRead
    # The months that have begun.
    months: list[YearMonthRead]
    lighter_weeks: list[WeekRead]


def totals_of(days: Sequence[DayRead], period: Period) -> dict[str, int]:
    mine = [item for item in days if within(item.day, period)]
    return {
        "workouts": sum(item.workouts for item in mine),
        "weeks": weeks_with((item.day for item in mine if item.workouts), period),
        "sets": sum(item.sets for item in mine),
        "cardio": sum(item.cardio for item in mine),
    }


@router.get("/analytics/year")
def year_calendar(
    session: DatabaseSession,
    user_id: CurrentUserId,
    year: Annotated[int | None, Query(ge=1, le=9999)] = None,
    as_of: Annotated[date | None, Query()] = None,
) -> YearRead:
    """Every day of a year with a workout or cardio. Without a choice the newest year with one."""
    today = as_of or date.today()
    workouts = Counter(
        item.performed_on for item in logged_workouts(session, user_id=user_id, until=today)
    )
    cardio = Counter(
        item.performed_on
        for item in owner_entries(session, user_id=user_id)
        if item.performed_on <= today
    )
    years = sorted({day.year for day in (*workouts, *cardio)})
    chosen = year or (years[-1] if years else today.year)
    if chosen > today.year:
        raise HTTPException(422, "Choose a year that has begun.")
    period = Period(date(chosen, 1, 1), min(date(chosen, 12, 31), today))
    sets = Counter(
        item.performed_on
        for item in load_observations(session, user_id=user_id, as_of=period.end)
        if within(item.performed_on, period) and volume_exclusion(item) is None
    )
    days = [
        DayRead(day=day, workouts=workouts[day], sets=sets[day], cardio=cardio[day])
        for day in sorted({*workouts, *cardio})
        if within(day, period)
    ]
    months = [
        YearMonthRead(
            month=str(month), **totals_of(days, Period(month.first, min(month.last, period.end)))
        )
        for month in (Month(chosen, number) for number in range(1, 13))
        if month.first <= period.end
    ]
    return YearRead(
        year=chosen,
        until=period.end,
        years=years,
        days=days,
        totals=YearTotalsRead(**totals_of(days, period)),
        months=months,
        lighter_weeks=lighter_read(session, period, today, user_id=user_id),
    )
