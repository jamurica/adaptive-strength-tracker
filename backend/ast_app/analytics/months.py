"""The calendar of a month summary: which days stand beside each other, and their weeks.

An unfinished month stands beside the same days of the month before, so its totals do not look like a
drop only because days are missing. The last day of a month still belongs to an unfinished one,
because a workout of that day may not be logged yet.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Self

from ast_app.analytics.periods import Period

MONTH_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"


@dataclass(frozen=True, slots=True, order=True)
class Month:
    year: int
    month: int

    def __post_init__(self) -> None:
        date(self.year, self.month, 1)

    @classmethod
    def of(cls, day: date) -> Self:
        return cls(day.year, day.month)

    @classmethod
    def parse(cls, text: str) -> Self:
        if not re.match(MONTH_PATTERN, text):
            raise ValueError("Give a month as YYYY-MM.")
        year, month = text.split("-")
        return cls(int(year), int(month))

    def __str__(self) -> str:
        return f"{self.year:04}-{self.month:02}"

    @property
    def first(self) -> date:
        return date(self.year, self.month, 1)

    @property
    def last(self) -> date:
        if (self.year, self.month) == (date.max.year, 12):
            return date.max
        later = date(self.year + self.month // 12, self.month % 12 + 1, 1)
        return later - timedelta(days=1)

    @property
    def previous(self) -> Self:
        """The month before. The first month of the calendar has none and raises ValueError."""
        return type(self)(self.year - (self.month == 1), (self.month - 2) % 12 + 1)


@dataclass(frozen=True, slots=True, kw_only=True)
class MonthPeriods:
    previous: Period
    current: Period
    finished: bool


def month_periods(month: Month, today: date) -> MonthPeriods:
    """The days of a month up to today, and the days of the month before that stand beside them."""
    if month.first > today:
        raise ValueError("This month has not begun.")
    before = month.previous
    if month.last < today:
        return MonthPeriods(
            previous=Period(before.first, before.last),
            current=Period(month.first, month.last),
            finished=True,
        )
    same_day = min(before.last, before.first + timedelta(days=today.day - 1))
    return MonthPeriods(
        previous=Period(before.first, same_day),
        current=Period(month.first, today),
        finished=False,
    )


def _monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


def weeks_with(days: Iterable[date], period: Period) -> int:
    """How many weeks from Monday have one of the given days within the period."""
    return len({_monday(day) for day in days if period.start <= day <= period.end})
