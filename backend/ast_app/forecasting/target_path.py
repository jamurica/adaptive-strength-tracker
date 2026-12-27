"""The way to the target load of an own plan, as steps (DECISIONS 097).

A target means what a goal means: the load, or a harder one, for at least the lower end of the range
in one set. The steps are the loads that the V0.3 rules could give one after the other. They only
show the way. No rule for the next workout reads a target, so it never makes a load rise sooner.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum

from ast_app.analytics.loads import LoadScale, harder, is_harder, min_step
from ast_app.analytics.model import DEFAULT_PROGRESSION_CONFIG, ProgressionConfig
from ast_app.forecasting.goals import (
    GoalSpec,
    MeasuredSet,
    attainment_sets,
    measured,
)
from ast_app.forecasting.series import CountedSet, GroupHistory


class PathState(StrEnum):
    NO_HISTORY = "no_history"
    UNDERWAY = "underway"
    REACHED = "reached"
    # The owner had lifted it before writing the target.
    DONE_BEFORE = "done_before"


@dataclass(frozen=True, slots=True, kw_only=True)
class Step:
    load_kg: Decimal
    # The first set with enough repetitions at this load or a harder one.
    done: MeasuredSet | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class TargetPath:
    state: PathState
    # The best set from before the target was written, else of the first day with one.
    start: MeasuredSet | None = None
    # The first set that reached the target, or the best one from before it was written.
    reached: MeasuredSet | None = None
    steps: tuple[Step, ...] = ()
    # The loads of the device end before the target.
    ends_early: bool = False

    @property
    def next_step(self) -> Step | None:
        return next((item for item in self.steps if item.done is None), None)


def target_path(
    goal: GoalSpec,
    history: GroupHistory | None,
    *,
    as_of: date,
    scale: LoadScale,
    is_before: Callable[[date, str], bool],
    working_load_kg: Decimal | None,
    config: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG,
) -> TargetPath:
    """The available loads from the start to the target, with the sets that did them.

    ``is_before`` says whether a workout is from before the target was written, by its day and ID.
    ``working_load_kg`` is the load of the next workout. The way begins there when no set had enough
    repetitions yet, for example after a change of the range.
    """
    target = goal.target_load_kg
    if not goal.is_load_goal or target is None:
        raise ValueError("Only a target load has steps.")
    sets = attainment_sets(history, as_of)
    if not sets:
        return TargetPath(state=PathState.NO_HISTORY)

    def recorded(item: CountedSet) -> Decimal:
        return item.observation.weight_kg or Decimal(0)

    def reaches(load: Decimal, wanted: Decimal) -> bool:
        return not is_harder(scale, wanted, load)

    def best(items: Sequence[CountedSet]) -> CountedSet:
        found = items[0]
        for item in items[1:]:
            if is_harder(scale, recorded(item), recorded(found)):
                found = item
        return found

    enough = [item for item in sets if item.observation.repetitions >= goal.target_repetitions]
    before = [item for item in enough if is_before(item.performed_on, item.observation.workout_id)]
    start = None
    if before:
        start = best(before)
        if reaches(recorded(start), target):
            return TargetPath(state=PathState.DONE_BEFORE, reached=measured(start))
    elif enough:
        start = best([item for item in enough if item.performed_on == enough[0].performed_on])

    loads: list[Decimal] = []
    if start is not None:
        load = recorded(start)
    else:
        last = [item for item in sets if item.performed_on == sets[-1].performed_on]
        load = working_load_kg if working_load_kg is not None else recorded(best(last))
        if reaches(load, target):
            # Heavy enough, but never with the repetitions of the range.
            first = scale.at_most(target) if scale.inverted else scale.at_least(target)
            load = first if first is not None else load
        loads.append(load)
    ends_early = False
    while not reaches(load, target):
        found = harder(scale, load, min_step(scale.equipment_type, load, config)).load_kg
        if found is None:
            ends_early = True
            break
        load = found
        loads.append(load)

    def first_with(wanted: Decimal) -> MeasuredSet | None:
        found = next((item for item in enough if reaches(recorded(item), wanted)), None)
        return measured(found) if found is not None else None

    reached = first_with(target)
    return TargetPath(
        state=PathState.REACHED if reached is not None else PathState.UNDERWAY,
        start=measured(start) if start is not None else None,
        reached=reached,
        steps=tuple(Step(load_kg=item, done=first_with(item)) for item in loads),
        ends_early=ends_early,
    )
