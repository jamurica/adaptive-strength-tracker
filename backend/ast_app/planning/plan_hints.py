"""Hints for an own plan (DECISIONS 099): what one round of it leaves out, and a lasting swap.

A region's share is its part of the V0.5 priority weights, applied to the sets of the plan itself.
It is a heuristic for spreading training over the body. It says nothing about how much to train and
is no recommended volume. A hint only offers a change. Nothing here changes a plan.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from ast_app.domain import PlanMuscle
from ast_app.planning.own_plan import MAX_ITEMS, MUSCLE_REGIONS, PlanModule, Progress
from ast_app.planning.regions import RegionMap, half_up

# A region with less than this part of its share gets a hint. A heuristic like the share itself: no
# source supports a limit, and the user keeps this one (DECISIONS 100).
ENOUGH = 0.6
MAX_HINTS = 3
# Mostly trained along the way, so they never get a hint, whatever their weight in a profile
# (user decision, DECISIONS 100).
WITHOUT_HINTS = frozenset({"forearms", "traps_neck", "lower_back", "adductors"})
# With fewer missing sets there is no hint, so a plan that has only begun is not full of them.
MIN_MISSING = 2
# This many workouts in a row with the same other exercise make a hint.
SWAPS_IN_A_ROW = 3
# How far an offered change goes: a line up to this many sets, a new one from this many on.
MAX_OFFERED_SETS = 5
MIN_NEW_SETS = 2

# The word of a plan for each region.
REGION_MUSCLE: Mapping[str, PlanMuscle] = {
    regions[0]: muscle for muscle, regions in MUSCLE_REGIONS.items() if len(regions) == 1
}


@dataclass(frozen=True, slots=True, kw_only=True)
class LineSets:
    """The sets of a line in one workout, and what one of them adds to each region."""

    module: str
    index: int
    sets: int
    credits: Mapping[str, float]


class OptionKind(StrEnum):
    MORE_SETS = "more_sets"
    NEW_LINE = "new_line"
    REPLACE = "replace"


@dataclass(frozen=True, slots=True, kw_only=True)
class Share:
    """The weighted sets of a region in one round, and its share of the round."""

    done: float
    share: float

    @property
    def part(self) -> float:
        return self.done / self.share if self.share > 0 else 1.0


@dataclass(frozen=True, slots=True, kw_only=True)
class Option:
    """One change that a hint offers."""

    kind: OptionKind
    module: str
    # The line that changes. None for a new one.
    index: int | None = None
    # The sets that the line has then.
    sets: int | None = None
    exercise_id: str | None = None
    # The region with the change.
    after: Share | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class RegionHint:
    region: str
    now: Share
    # About this many direct sets in a round would reach the share.
    missing: int
    options: tuple[Option, ...]

    @property
    def muscle(self) -> PlanMuscle:
        return REGION_MUSCLE[self.region]


@dataclass(frozen=True, slots=True, kw_only=True)
class SwapHint:
    """An exercise that was replaced by the same other one again and again."""

    module: str
    index: int
    planned: str
    instead: str
    # The days of the workouts, the newest first.
    days: tuple[date, ...]

    @property
    def options(self) -> tuple[Option, ...]:
        return (
            Option(
                kind=OptionKind.REPLACE,
                module=self.module,
                index=self.index,
                exercise_id=self.instead,
            ),
        )


def muscle_subject(
    places: Sequence[str],
    modules: Sequence[PlanModule],
    muscle: PlanMuscle,
    credits: Callable[[str], Mapping[str, float]],
) -> str:
    """What a plan itself has for a muscle: its weighted sets in one round.

    A hidden hint stays away while this stays the same (DECISIONS 100). It is no sum of ``Round``:
    which exercise AST takes for a line with a muscle, and how many sets for a line without a number,
    can change without a change of the plan. Such a line counts for its own muscles, and the lines
    without a number are counted apart.
    """
    regions = MUSCLE_REGIONS[muscle]
    written = left_open = 0.0
    for module in modules:
        times = list(places).count(module.label)
        for line in module.lines:
            if line.exercise_id is not None:
                found = credits(line.exercise_id)
                credit = max(found.get(region, 0.0) for region in regions)
            else:
                assert line.muscle is not None
                credit = float(not set(regions).isdisjoint(MUSCLE_REGIONS[line.muscle]))
            if line.sets is None:
                left_open += times * credit
            else:
                written += times * credit * line.sets
    return f"{round(written, 2):g}+{round(left_open, 2):g}"


def swap_subject(modules: Sequence[PlanModule], label: str, exercise_id: str) -> str | None:
    """A swap is about an exercise that its module names. None: it does not name it."""
    named = any(module.label == label and exercise_id in module.named for module in modules)
    return "named" if named else None


def swap_hints(progress: Progress) -> list[SwapHint]:
    """The named exercises that the last workouts of their module replaced by the same other one."""
    found = []
    for module in progress.revision.modules:
        for index, line in enumerate(module.lines):
            if line.exercise_id is None:
                continue
            trained = _last_trained(progress, module.label, line.exercise_id)
            names = {name for _day, name in trained}
            if len(trained) < SWAPS_IN_A_ROW or len(names) > 1 or names <= module.named:
                continue
            found.append(
                SwapHint(
                    module=module.label,
                    index=index,
                    planned=line.exercise_id,
                    instead=names.pop(),
                    days=tuple(day for day, _name in trained),
                )
            )
    return found


def _last_trained(progress: Progress, label: str, exercise_id: str) -> list[tuple[date, str]]:
    """What was trained for this line, the newest first, also under earlier revisions of the plan.

    A workout of the module that left the line out says nothing about a swap.
    """
    found: list[tuple[date, str]] = []
    for item in reversed(progress.workouts):
        if item.label != label or item.fit is None:
            continue
        for index, line in enumerate(item.fit.module.lines):
            if line.exercise_id == exercise_id and index in item.fit.trained:
                found.append((item.workout.performed_on, item.fit.trained[index]))
        if len(found) == SWAPS_IN_A_ROW:
            break
    return found


@dataclass(frozen=True)
class Round:
    """One round of the order: every module as often as it comes."""

    places: Sequence[str]
    modules: Sequence[PlanModule]
    lines: Sequence[LineSets]
    regions: RegionMap

    def times(self, module: str) -> int:
        return list(self.places).count(module)

    @property
    def total(self) -> int:
        return sum(line.sets * self.times(line.module) for line in self.lines)

    def share(self, region: str, *, sets: int = 0, credited: float = 0.0) -> Share:
        """The region now, or with this many more sets in the round, credited to it like this."""
        config = self.regions.config
        weight = self.regions.weights[region] / config.total_weight
        done = sum(
            line.sets * self.times(line.module) * line.credits.get(region, 0.0)
            for line in self.lines
        )
        return Share(
            done=done + credited, share=(self.total + sets) * config.credits_per_set * weight
        )

    def hints(self) -> list[RegionHint]:
        """Every region with too few sets, the ones that the plan leaves out first."""
        found = []
        for region in self.regions.slugs:
            if region in WITHOUT_HINTS:
                continue
            now = self.share(region)
            missing = half_up(now.share - now.done)
            if now.part < ENOUGH and missing >= MIN_MISSING:
                options = tuple(self.options(region, missing))
                found.append(RegionHint(region=region, now=now, missing=missing, options=options))
        return sorted(found, key=lambda item: (item.now.part, -self.regions.weights[item.region]))

    # What a hint offers.

    def options(self, region: str, missing: int) -> list[Option]:
        """More sets where the region is trained directly, or a line for it in another module."""
        direct = [
            line
            for line in self.lines
            if line.credits.get(region, 0.0) >= 1 and self.times(line.module)
        ]
        return [
            *self.more_sets(region, missing, direct),
            *self.new_lines(region, missing, {line.module for line in direct}),
        ]

    def more_sets(self, region: str, missing: int, direct: Sequence[LineSets]) -> list[Option]:
        found = []
        for line in direct:
            times = self.times(line.module)
            sets = min(MAX_OFFERED_SETS, line.sets + max(1, half_up(missing / times)))
            if sets > line.sets:
                more = (sets - line.sets) * times
                found.append(
                    Option(
                        kind=OptionKind.MORE_SETS,
                        module=line.module,
                        index=line.index,
                        sets=sets,
                        after=self.share(region, sets=more, credited=more),
                    )
                )
        return sorted(found, key=lambda item: -item.after.part if item.after else 0)

    def new_lines(self, region: str, missing: int, having: set[str]) -> list[Option]:
        """A line for the muscle in each module that does not train it directly.

        First the modules that train what lies near it, so the calves go to the legs, then the
        shorter ones.
        """
        near = self.regions.area_by_region[region].regions
        labels = list(dict.fromkeys(self.places))

        def order(module: PlanModule) -> tuple[float, int, int]:
            own = [line for line in self.lines if line.module == module.label]
            trained = sum(line.sets * line.credits.get(slug, 0.0) for line in own for slug in near)
            return -trained, sum(line.sets for line in own), labels.index(module.label)

        room = [
            module
            for module in self.modules
            if module.label in labels
            and module.label not in having
            and len(module.lines) < MAX_ITEMS
        ]
        found = []
        for module in sorted(room, key=order):
            times = self.times(module.label)
            sets = min(MAX_OFFERED_SETS, max(MIN_NEW_SETS, half_up(missing / times)))
            found.append(
                Option(
                    kind=OptionKind.NEW_LINE,
                    module=module.label,
                    sets=sets,
                    after=self.share(region, sets=sets * times, credited=sets * times),
                )
            )
        return found
