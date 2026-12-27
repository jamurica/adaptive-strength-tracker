"""The way to the target load of an own plan, as steps (DECISIONS 097).

A target means what a goal means: the load, or a harder one, for at least the lower end of the range
in one set. The steps are the loads that the V0.3 rules could give one after the other. They only
show the way. No rule for the next workout reads a target, so it never makes a load rise sooner.

A result does its steps once and for all, also one from before the target was written. That is not
the same as being there today: ``now_lower`` says when the load of the next workout is clearly below
the result (user decision, DECISIONS 100).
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

# A progression is clearly lower than a result from this share on, and only by more than one step of
# the loads. A single set at the lower end of the range is about 5% heavier than the whole workouts
# with two repetitions in reserve that belong to it, and a break takes 10% off. A heuristic.
CLEARLY_LOWER = Decimal("0.10")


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
    # The hardest set that did a step or the target.
    best: MeasuredSet | None = None
    # The load of the next workout is clearly easier than what ``best`` did.
    now_lower: bool = False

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
    comparable: Callable[[Decimal], Decimal | None] = lambda load: load,
    config: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG,
) -> TargetPath:
    """The available loads from the start to the target, with the sets that did them.

    ``is_before`` says whether a workout is from before the target was written, by its day and ID.
    ``working_load_kg`` is the load of the next workout. The way begins there when no set had enough
    repetitions yet, for example after a change of the range. ``comparable`` turns a recorded load
    into the one that is lifted, with the body mass, or into None without one.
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

    def next_after(load: Decimal) -> Decimal | None:
        return harder(scale, load, min_step(scale.equipment_type, load, config)).load_kg

    def is_lower(done: Decimal) -> bool:
        """Whether the next workout is clearly easier than this load, which was done."""
        # Above the target the difference to a still harder result says nothing.
        done = target if is_harder(scale, done, target) else done
        if working_load_kg is None or not is_harder(scale, done, working_load_kg):
            return False
        step = next_after(working_load_kg)
        if step is None or reaches(step, done):
            return False
        now, then = comparable(working_load_kg), comparable(done)
        # Without a body mass there is no share, and more than one step decides alone.
        return now is None or then is None or now <= then * (1 - CLEARLY_LOWER)

    enough = [item for item in sets if item.observation.repetitions >= goal.target_repetitions]
    before = [item for item in enough if is_before(item.performed_on, item.observation.workout_id)]
    start = None
    if before:
        start = best(before)
        if reaches(recorded(start), target):
            return TargetPath(
                state=PathState.DONE_BEFORE,
                reached=measured(start),
                best=measured(start),
                now_lower=is_lower(recorded(start)),
            )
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
        found = next_after(load)
        if found is None:
            ends_early = True
            break
        load = found
        loads.append(load)

    def first_with(wanted: Decimal) -> MeasuredSet | None:
        found = next((item for item in enough if reaches(recorded(item), wanted)), None)
        return measured(found) if found is not None else None

    reached = first_with(target)
    # Without a start nothing was done with enough repetitions.
    hardest = best(enough) if enough else None
    return TargetPath(
        state=PathState.REACHED if reached is not None else PathState.UNDERWAY,
        start=measured(start) if start is not None else None,
        reached=reached,
        steps=tuple(Step(load_kg=item, done=first_with(item)) for item in loads),
        ends_early=ends_early,
        best=measured(hardest) if hardest is not None else None,
        now_lower=hardest is not None and is_lower(recorded(hardest)),
    )
