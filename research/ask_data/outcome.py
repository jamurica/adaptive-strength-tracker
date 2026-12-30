"""What a question can become: one of the ready queries with its parameters, or a refusal."""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from ask_data.periods import Days, Found


class Query(StrEnum):
    TRAINING = "training_summary"
    COMPARE = "compare_periods"
    PROGRESS = "exercise_progress"
    RECORDS = "exercise_records"
    NEW_RECORDS = "new_records"
    MUSCLE = "muscle_summary"
    LAST = "last_time"
    CARDIO = "cardio_summary"
    BODY = "body_measurements"
    GOALS = "goals"


class Refusal(StrEnum):
    UNCLEAR = "unclear"
    OUT_OF_SCOPE = "out_of_scope"
    ADVICE = "advice"
    CHANGE = "change"


MUSCLES = (
    "chest", "back", "lats", "upper_back", "shoulders", "arms", "biceps", "triceps", "forearms",
    "abdominals", "obliques", "lower_back", "traps_neck", "legs", "quadriceps", "hamstrings",
    "glutes", "adductors", "calves",
)  # fmt: skip
CARDIO = ("pool", "run", "treadmill", "bike", "elliptical", "other")
MEASUREMENTS = ("body_mass", "neck", "chest", "waist", "hips", "arm", "thigh", "calf")
# The queries that need no period. A question that names one all the same asks for something else.
TIMELESS = {Query.RECORDS, Query.LAST, Query.GOALS}


@dataclass(frozen=True, kw_only=True)
class Asked:
    query: Query | None = None
    refuse: Refusal | None = None
    exercise: str | None = None
    muscle: str | None = None
    cardio: str | None = None
    measurement: str | None = None
    period: Days | None = None
    other_period: Days | None = None

    def as_dict(self) -> dict:
        if self.refuse:
            return {"refuse": self.refuse.value}
        found: dict = {"query": self.query}
        for name in ("exercise", "muscle", "cardio", "measurement"):
            if (value := getattr(self, name)) is not None:
                found[name] = value
        for name in ("period", "other_period"):
            if (days := getattr(self, name)) is not None:
                found[name] = [day.isoformat() for day in days]
        return found


def refused(reason: Refusal) -> Asked:
    return Asked(refuse=reason)


def finished(
    query: Query,
    found: Found,
    today: date,
    *,
    exercise: str | None = None,
    muscle: str | None = None,
    cardio: str | None = None,
    measurement: str | None = None,
) -> Asked:
    """The checks that every candidate goes through: the parameters that a query needs, and its days.

    The days are those of the fixed table. Whatever is missing or left over makes a refusal.
    """
    unclear = refused(Refusal.UNCLEAR)
    if found.unclear:
        return unclear
    periods = found.periods
    # A best result within a period is the progress in it, by the definition of the two queries.
    if query == Query.RECORDS and periods:
        query = Query.PROGRESS
    needed = {
        Query.PROGRESS: exercise,
        Query.RECORDS: exercise,
        Query.MUSCLE: muscle,
        Query.BODY: measurement,
    }
    if query in needed and needed[query] is None:
        return unclear
    if query == Query.COMPARE:
        if len(periods) != 2:
            return unclear
        first, second = sorted(periods)
        if first[1] >= second[0]:
            return unclear
        return Asked(query=query, period=second, other_period=first)
    if (
        len(periods) > 1
        or (query in TIMELESS and periods)
        or (query == Query.NEW_RECORDS and not periods)
    ):
        return unclear
    keep = {
        Query.PROGRESS: {"exercise": exercise},
        Query.RECORDS: {"exercise": exercise},
        Query.MUSCLE: {"muscle": muscle},
        Query.BODY: {"measurement": measurement},
        Query.CARDIO: {"cardio": cardio},
        Query.GOALS: {"exercise": exercise},
        Query.LAST: {"exercise": exercise}
        if exercise
        else {"muscle": muscle}
        if muscle
        else {"cardio": cardio},
    }.get(query, {})
    return Asked(query=query, period=periods[0] if periods else None, **keep)
