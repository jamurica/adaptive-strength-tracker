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
    known_workouts: Collection[str],
    last_known: date | None,
    main_regions: Mapping[str, str],
) -> WorkoutOutcome | None:
    """The first workout that the proposal did not know, or None while there is none.

    It must not be older than the last workout the proposal was made from, so a workout entered
    later for an earlier date does not count. A planned exercise that is missing is substituted by
    one of its listed substitutes, else by another exercise with the same main region.
    """
    after = [
        item
        for item in counted
        if item.workout_id not in known_workouts
        and (last_known is None or item.performed_on >= last_known)
    ]
    if not after:
        return None
    performed_on, workout_id = min((item.performed_on, item.workout_id) for item in after)
    order: dict[str, tuple[int, int]] = {}
    for item in after:
        if item.workout_id == workout_id:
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
        workout_id=workout_id,
        performed_on=performed_on,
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
