"""The outcome of a saved target: the group's next session, compared with the target.

The next session is the first session of the group dated on or after the day the target was saved
whose workout was not one of the target's inputs, so a workout from the same day that is entered
after saving counts. The comparison gives a decision and, at the target load, a result:

- followed: the same load (within 0.01 kg; always for bodyweight) and the same number of sets;
- modified: a load within 10 % of the target, or another number of sets; for a target of 0 kg
  (no added load or assistance) within the target's zero margin, one available step;
- not followed: a load further away;
- met, partly met or missed: every, some or no judged set reached the aim, only at the target
  load; otherwise the result is not comparable.

A session of a lighter week is no missed target. The target waits for the next session that the rules
read (``set_lighter_aside``).
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum

from ast_app.analytics.model import DEFAULT_PROGRESSION_CONFIG, ProgressionConfig
from ast_app.analytics.observations import ComparisonKey, SetObservation
from ast_app.analytics.progression import (
    Session,
    Target,
    build_sessions,
    set_lighter_aside,
    usable_rir,
)


class Decision(StrEnum):
    FOLLOWED = "followed"
    MODIFIED = "modified"
    NOT_FOLLOWED = "not_followed"


class Result(StrEnum):
    MET = "met"
    PARTLY_MET = "partly_met"
    MISSED = "missed"
    NOT_COMPARABLE = "not_comparable"


@dataclass(frozen=True, slots=True, kw_only=True)
class Outcome:
    workout_id: str
    performed_on: date
    decision: Decision
    result: Result
    # What was done: the working load, the judged sets and their RIR as recorded.
    load_kg: Decimal | None
    sets: int
    repetitions: tuple[int, ...]
    rir: tuple[Decimal | None, ...]
    discomfort: int | None


def next_session_after(
    sessions: Iterable[Session], *, generated_on: date, input_workout_ids: Iterable[str]
) -> Session | None:
    inputs = set(input_workout_ids)
    later = [
        item
        for item in sessions
        if item.performed_on >= generated_on and item.workout_id not in inputs
    ]
    return min(later, key=lambda item: (item.performed_on, item.workout_id), default=None)


def _same_load(actual: Decimal | None, target: Decimal | None, tolerance: Decimal) -> bool:
    if target is None:
        return True
    return actual is not None and abs(actual - target) <= tolerance


def evaluate_outcome(
    key: ComparisonKey,
    observations: Iterable[SetObservation],
    *,
    generated_on: date,
    input_workout_ids: Iterable[str],
    target: Target,
    zero_margin_kg: Decimal | None = None,
    config: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG,
) -> Outcome | None:
    """The outcome of a target, or None while the group has no later session.

    ``zero_margin_kg`` is the band for a target of 0 kg (``Recommendation.zero_margin_kg``).
    """
    own = [item for item in observations if item.key == key]
    sessions, _aside = set_lighter_aside(build_sessions(own, date.max), config)
    session = next_session_after(
        sessions, generated_on=generated_on, input_workout_ids=input_workout_ids
    )
    if session is None:
        return None
    actual = session.working_load
    same_load = _same_load(actual, target.load_kg, config.outcome_load_tolerance_kg)
    same_sets = len(session.at_load) == target.sets
    if same_load and same_sets:
        decision = Decision.FOLLOWED
    elif same_load:
        decision = Decision.MODIFIED
    else:
        assert target.load_kg is not None
        limit = abs(target.load_kg) * config.outcome_modified_share
        if target.load_kg == 0:
            limit = zero_margin_kg if zero_margin_kg is not None else Decimal(0)
        near = actual is not None and abs(actual - target.load_kg) <= limit
        decision = Decision.MODIFIED if near else Decision.NOT_FOLLOWED
    if not same_load:
        result = Result.NOT_COMPARABLE
    else:
        reached = [value >= target.target_reps for value in session.repetitions]
        if all(reached):
            result = Result.MET
        elif any(reached):
            result = Result.PARTLY_MET
        else:
            result = Result.MISSED
    return Outcome(
        workout_id=session.workout_id,
        performed_on=session.performed_on,
        decision=decision,
        result=result,
        load_kg=actual,
        sets=len(session.at_load),
        repetitions=session.repetitions,
        rir=tuple(usable_rir(item) for item in session.at_load),
        discomfort=session.discomfort,
    )
