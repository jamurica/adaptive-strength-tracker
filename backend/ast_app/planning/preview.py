"""What the owner would do in the preview of a plan: the days and the repetitions (DECISIONS 127).

This is only the assumption. What AST answers to it comes from the rules of the next workout, which
``ast_app.plan_preview`` asks one workout after the other.
"""

from collections.abc import Iterator
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum

WEEKS = 8
# The training days of a week, counted from the day of the first workout.
DAYS = {2: (0, 3), 3: (0, 2, 4), 4: (0, 1, 3, 4)}
# The week without training, after half of the weeks.
WEEK_OFF = 5
# Every third time that an exercise comes, its last set has two repetitions less than the aim.
MISSED_EVERY = 3
MISSED_REPS = 2


class Scenario(StrEnum):
    AS_AIMED = "as_aimed"
    MISSED_REPS = "missed_reps"
    WEEK_OFF = "week_off"


def training_days(first: date, per_week: int, scenario: Scenario) -> Iterator[tuple[int, date]]:
    """The week, from 1, and the day of each workout."""
    for week in range(1, WEEKS + 1):
        if scenario == Scenario.WEEK_OFF and week == WEEK_OFF:
            continue
        for day in DAYS[per_week]:
            yield week, first + timedelta(days=7 * (week - 1) + day)


def misses(scenario: Scenario, times: int) -> bool:
    """Whether the last set misses repetitions when the exercise comes for the ``times``-th time."""
    return scenario == Scenario.MISSED_REPS and times % MISSED_EVERY == 0


def done_sets(sets: int, aim: int, rir: Decimal, *, missed: bool) -> list[tuple[int, Decimal]]:
    """The repetitions and the RIR of every set. After missed ones nothing was left in reserve."""
    done = [(aim, rir)] * sets
    if missed:
        done[-1] = (max(0, aim - MISSED_REPS), Decimal(0))
    return done
