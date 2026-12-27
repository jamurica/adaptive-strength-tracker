"""What became of a saved proposal: the first workout after it, compared exercise by exercise."""

from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from ast_app.analytics.observations import SetObservation


class ItemOutcome(StrEnum):
    TRAINED = "trained"
    # Another exercise of the workout stands in for it.
    SUBSTITUTED = "substituted"
    NOT_TRAINED = "not_trained"


@dataclass(frozen=True, slots=True)
class PlannedExercise:
    exercise_id: str
    substitutes: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class PlannedOutcome:
    exercise_id: str
    outcome: ItemOutcome
    trained_instead: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkoutOutcome:
    workout_id: str
    performed_on: date
    items: tuple[PlannedOutcome, ...]
    # Exercises of the workout that the proposal did not have, in no one's place.
    added: tuple[str, ...]


def workout_outcome(
    planned: Sequence[PlannedExercise],
    counted: Iterable[SetObservation],
    *,
    saved_on: date,
    known_workouts: Collection[str],
    last_known: date | None,
    main_regions: Mapping[str, str],
    entered: Mapping[str, str],
    first_entered: bool = False,
) -> WorkoutOutcome | None:
    """The first workout that can have followed the proposal, or None while there is none.

    It is dated on or after the day the proposal was saved (DECISIONS 072), whenever it is entered:
    a forgotten workout of an earlier day does not count, one of a later day does. It is also none
    that the proposal knew, and not older than the last of those.

    Of several workouts on that day, the one that fits the proposal best counts, and of those that
    fit equally the one entered first (DECISIONS 096). ``entered`` holds when each was entered. With
    ``first_entered`` that alone decides, as the order of an own plan needs it.
    """
    first_day = max(saved_on, last_known or saved_on)
    after = [
        item
        for item in counted
        if item.workout_id not in known_workouts and item.performed_on >= first_day
    ]
    if not after:
        return None
    day = min(item.performed_on for item in after)
    of_day: dict[str, list[SetObservation]] = {}
    for item in after:
        if item.performed_on == day:
            of_day.setdefault(item.workout_id, []).append(item)
    # The identity only decides between two of the same moment, so that the answer never changes.
    names = sorted(of_day, key=lambda name: (entered.get(name, ""), name))
    if first_entered:
        names = names[:1]
    # The first of equals wins, so the order of entry decides a tie.
    return max((_compared(planned, of_day[name], main_regions) for name in names), key=_fit)


def _fit(outcome: WorkoutOutcome) -> tuple[int, int]:
    """How many planned exercises the workout covers, then how many of them as proposed."""
    found = [item.outcome for item in outcome.items]
    trained = found.count(ItemOutcome.TRAINED)
    return trained + found.count(ItemOutcome.SUBSTITUTED), trained


def _compared(
    planned: Sequence[PlannedExercise],
    sets: Sequence[SetObservation],
    main_regions: Mapping[str, str],
) -> WorkoutOutcome:
    """One workout beside the proposal.

    A planned exercise that is missing is substituted by one of its listed substitutes, else by
    another exercise with the same main region.
    """
    order: dict[str, tuple[int, int]] = {}
    for item in sets:
        name = item.key.exercise_id
        order[name] = min(order.get(name, item.order), item.order)
    wanted = {item.exercise_id for item in planned}
    extra = [name for name in sorted(order, key=lambda name: (order[name], name))]
    extra = [name for name in extra if name not in wanted]
    instead: dict[int, str] = {}
    missing = [index for index, item in enumerate(planned) if item.exercise_id not in order]

    def matches(name: str, item: PlannedExercise, listed: bool) -> bool:
        if listed:
            return name in item.substitutes
        region = main_regions.get(item.exercise_id)
        return region is not None and main_regions.get(name) == region

    for listed in (True, False):
        for index in missing:
            if index in instead:
                continue
            found = next((name for name in extra if matches(name, planned[index], listed)), None)
            if found is not None:
                instead[index] = found
                extra.remove(found)
    return WorkoutOutcome(
        workout_id=sets[0].workout_id,
        performed_on=sets[0].performed_on,
        items=tuple(
            PlannedOutcome(
                item.exercise_id,
                ItemOutcome.TRAINED
                if index not in missing
                else ItemOutcome.SUBSTITUTED
                if index in instead
                else ItemOutcome.NOT_TRAINED,
                instead.get(index),
            )
            for index, item in enumerate(planned)
        ),
        added=tuple(extra),
    )
