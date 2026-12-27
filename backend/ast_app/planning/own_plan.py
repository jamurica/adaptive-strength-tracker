"""An own training plan: its modules, their order and what comes next (``ast-own-plan-v2``).

A plan names the exercises, and AST fills in what it leaves open. Which module a workout was and
which one is next is worked out from the workouts on every request, so a workout that is deleted,
moved to another day or entered later never leaves a wrong place behind. Only the owner's own
corrections are stored (DECISIONS 093, plan docs/plans/own-plan.md, section 3).
"""

from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum
from fractions import Fraction

from ast_app.analytics.volume import MuscleAssignments, MuscleShare
from ast_app.domain import LoadingConvention, PlanMuscle
from ast_app.planning.config import DEFAULT_PLAN_CONFIG
from ast_app.planning.selection import EPSILON
from ast_app.planning.substitutes import share_similarity

VERSION = "ast-own-plan-v2"
# From this share of its lines on, a workout counts as a module (decision 4).
MIN_SHARE = Fraction(1, 2)
# How far back "last done" looks for a module that was not trained since the plan was saved.
EARLIER_DAYS = 365

# The limits of a plan. A proposal goes up to 20 repetitions, like a range of one's own.
MAX_MODULES = 10
MAX_ITEMS = 12
MAX_PLACES = 14
MAX_SETS = 10
MAX_REPS = 20
MAX_LOAD_KG = 1000

# The regions of the muscle map that a muscle of a plan stands for (``Likeness.trains``).
MUSCLE_REGIONS: Mapping[PlanMuscle, tuple[str, ...]] = {
    PlanMuscle.CHEST: ("chest",),
    PlanMuscle.BACK: ("lats", "upper_back"),
    PlanMuscle.LATS: ("lats",),
    PlanMuscle.UPPER_BACK: ("upper_back",),
    PlanMuscle.SHOULDERS: ("shoulders",),
    PlanMuscle.ARMS: ("biceps", "triceps"),
    PlanMuscle.BICEPS: ("biceps",),
    PlanMuscle.TRICEPS: ("triceps",),
    PlanMuscle.FOREARMS: ("forearms",),
    PlanMuscle.ABDOMINALS: ("abdominals",),
    PlanMuscle.OBLIQUES: ("obliques",),
    PlanMuscle.LOWER_BACK: ("lower_back",),
    PlanMuscle.TRAPS: ("traps_neck",),
    PlanMuscle.LEGS: ("quadriceps", "hamstrings", "glutes"),
    PlanMuscle.QUADRICEPS: ("quadriceps",),
    PlanMuscle.HAMSTRINGS: ("hamstrings",),
    PlanMuscle.GLUTES: ("glutes",),
    PlanMuscle.ADDUCTORS: ("adductors",),
    PlanMuscle.CALVES: ("calves",),
}
# Trained mostly together with something larger: a deadlift is work for the lower back and a hammer
# curl for the forearms. Fixed here, so that a larger library does not change what counted before.
ANY_PRIMARY = frozenset({PlanMuscle.FOREARMS, PlanMuscle.LOWER_BACK})


# The plan.


@dataclass(frozen=True, slots=True, kw_only=True)
class PlanLine:
    """An exercise or a muscle. What is None is left to AST."""

    exercise_id: str | None = None
    muscle: PlanMuscle | None = None
    sets: int | None = None
    rep_range: tuple[int, int] | None = None
    target_load_kg: Decimal | None = None
    target_by: date | None = None
    start_load_kg: Decimal | None = None
    # How the loads are logged. None without a load.
    loading_convention: LoadingConvention | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class PlanModule:
    label: str
    name: str | None = None
    lines: tuple[PlanLine, ...]

    @property
    def named(self) -> frozenset[str]:
        return frozenset(line.exercise_id for line in self.lines if line.exercise_id is not None)


@dataclass(frozen=True, slots=True, kw_only=True)
class PlanRevision:
    """The plan from one change to the next.

    It begins after the last day that had a completed workout when it was saved. A workout of that
    very day belongs to it only if the revision did not know it.
    """

    number: int
    places: tuple[str, ...]
    modules: tuple[PlanModule, ...]
    # Where the owner put the next workout. None goes on from the revision before.
    first_place: int | None = None
    known_on: date | None = None
    known_workouts: frozenset[str] = frozenset()

    def module(self, label: str | None) -> PlanModule | None:
        return next((module for module in self.modules if module.label == label), None)

    def named_elsewhere(self, module: PlanModule) -> frozenset[str]:
        """The exercises that only other modules name."""
        others = (item for item in self.modules if item.label != module.label)
        return frozenset().union(*(item.named for item in others)) - module.named

    def has(self, workout: "DoneWorkout") -> bool:
        """Whether the workout is from after the revision was saved."""
        if self.known_on is None or workout.performed_on > self.known_on:
            return True
        return (
            workout.performed_on == self.known_on and workout.workout_id not in self.known_workouts
        )


def one_round(order: Sequence[str]) -> tuple[str, ...]:
    """The order without a repeated round: A, B, A, B is A, B, and A, B, A, C stays."""
    for length in range(1, len(order)):
        if len(order) % length == 0 and list(order) == list(order[:length]) * (
            len(order) // length
        ):
            return tuple(order[:length])
    return tuple(order)


# Which module a workout was.


@dataclass(frozen=True, slots=True, kw_only=True)
class DoneWorkout:
    workout_id: str
    performed_on: date
    # When it was entered, to order two workouts of one day.
    entered: str = ""
    # The exercises with at least one counted set, in the order of the workout.
    exercises: tuple[str, ...]


@dataclass(frozen=True)
class Likeness:
    """Whether one exercise can stand for another: the same muscles, as for a substitute."""

    muscles: MuscleAssignments
    # The regions of the primary muscles, the main one first.
    primary: Mapping[str, tuple[str, ...]]
    min_similarity: float = DEFAULT_PLAN_CONFIG.min_similarity
    _known: dict[tuple[str, str], bool] = field(default_factory=dict, repr=False, compare=False)

    def shares(self, exercise_id: str) -> Sequence[MuscleShare]:
        return self.muscles.get(exercise_id, ())

    def similar(self, first: str, second: str) -> bool:
        pair = (first, second) if first < second else (second, first)
        if pair not in self._known:
            found = share_similarity(self.shares(pair[0]), self.shares(pair[1]))
            self._known[pair] = found >= self.min_similarity - EPSILON
        return self._known[pair]

    def is_main(self, muscle: PlanMuscle, exercise_id: str) -> bool:
        """Whether the main region of the exercise is one of the muscle."""
        primary = self.primary.get(exercise_id, ())
        return bool(primary) and primary[0] in MUSCLE_REGIONS[muscle]

    def trains(self, muscle: PlanMuscle, exercise_id: str) -> bool:
        """Whether the exercise is one for this muscle: its main region is one of the muscle.

        For the muscles of ``ANY_PRIMARY`` any primary muscle counts.
        """
        if muscle in ANY_PRIMARY:
            primary = self.primary.get(exercise_id, ())
            return not set(primary).isdisjoint(MUSCLE_REGIONS[muscle])
        return self.is_main(muscle, exercise_id)

    def covers(self, line: PlanLine, exercise_id: str) -> bool:
        """Whether training the exercise is training the line."""
        if line.muscle is not None:
            return self.trains(line.muscle, exercise_id)
        assert line.exercise_id is not None
        return line.exercise_id == exercise_id or self.similar(line.exercise_id, exercise_id)


@dataclass(frozen=True, slots=True, kw_only=True)
class AcceptedModule:
    """The module of a proposal that the owner had accepted for a workout."""

    label: str
    # What each line of the plan asks for, an exercise or a muscle, and the exercise of the proposal.
    # They differ after "Busy", after a swap, or when the gym does not have the planned one.
    chosen: tuple[tuple[str, str], ...] = ()

    def lines_of(self, module: PlanModule) -> dict[int, str]:
        """The chosen exercise of each line. The plan can have changed since the proposal."""
        if module.label != self.label:
            return {}
        left = list(self.chosen)
        found = {}
        for index, line in enumerate(module.lines):
            wanted = line.exercise_id or line.muscle
            pair = next((item for item in left if item[0] == wanted), None)
            if pair is not None:
                left.remove(pair)
                found[index] = pair[1]
        return found


def match_lines(
    lines: Sequence[PlanLine],
    exercises: Sequence[str],
    likeness: Likeness,
    *,
    elsewhere: Collection[str] = (),
    chosen: Mapping[int, str] | None = None,
) -> dict[int, str]:
    """The exercise of the workout for each line that was trained, as many lines as possible.

    An exercise stands for one line. A named exercise that was trained keeps its own line, then
    comes what an accepted proposal had ``chosen`` for a line; the others go to the lines that are
    left. An exercise that the plan names ``elsewhere`` belongs there: here it never counts as a
    similar one, and for a muscle only beside another exercise of this module.
    """
    found: dict[int, str] = {}
    holder: dict[str, int] = {}
    fixed: set[str] = set()
    for wanted in (dict(enumerate(line.exercise_id for line in lines)), chosen or {}):
        for index, name in wanted.items():
            if name in exercises and name not in holder and index not in found:
                found[index], holder[name] = name, index
                fixed.add(name)

    def place(index: int, tried: set[str], borrowed: bool) -> bool:
        fitting = [
            name
            for name in exercises
            if name not in fixed
            and (name not in elsewhere or (borrowed and lines[index].muscle is not None))
            and likeness.covers(lines[index], name)
        ]
        # A free exercise first, then one that another line can give up.
        for name in sorted(fitting, key=lambda name: name in holder):
            if name in tried:
                continue
            tried.add(name)
            if name not in holder or place(holder[name], tried, borrowed):
                found[index], holder[name] = name, index
                return True
        return False

    for borrowed in (False, True):
        if borrowed and not found:
            break
        for index in range(len(lines)):
            if index not in found:
                place(index, set(), borrowed)
    return found


@dataclass(frozen=True, slots=True, kw_only=True)
class Fit:
    """How a workout fits a module. ``trained`` maps its lines to exercises of the workout."""

    module: PlanModule
    trained: Mapping[int, str]

    @property
    def share(self) -> Fraction:
        return Fraction(len(self.trained), len(self.module.lines))

    @property
    def rank(self) -> tuple[Fraction, int, int]:
        """The share of the module, then how much of the workout it explains, then exact names."""
        lines = self.module.lines
        exact = sum(lines[index].exercise_id == name for index, name in self.trained.items())
        return self.share, len(self.trained), exact

    @property
    def missing(self) -> tuple[PlanLine, ...]:
        return tuple(
            line for index, line in enumerate(self.module.lines) if index not in self.trained
        )


class Verdict(StrEnum):
    COUNTED = "counted"
    OUTSIDE = "outside"
    # Two modules fit equally well. The owner decides, and until then nothing moves (decision 4).
    UNCLEAR = "unclear"


class DecidedBy(StrEnum):
    CONTENT = "content"
    # The owner had accepted a proposal for one of two modules that fit equally.
    PROPOSAL = "proposal"
    OWNER = "owner"


@dataclass(frozen=True, slots=True, kw_only=True)
class PlannedWorkout:
    """What a workout was in the plan."""

    workout: DoneWorkout
    revision: PlanRevision
    verdict: Verdict
    decided_by: DecidedBy
    # The module that it counts as, or the closest one when it does not count.
    fit: Fit | None
    # The labels that fit equally, only when it is unclear.
    choices: tuple[str, ...] = ()

    @property
    def label(self) -> str | None:
        return self.fit.module.label if self.verdict == Verdict.COUNTED and self.fit else None


def judge(
    workout: DoneWorkout,
    revision: PlanRevision,
    likeness: Likeness,
    *,
    marks: Mapping[str, str | None] | None = None,
    accepted: Mapping[str, AcceptedModule] | None = None,
) -> PlannedWorkout:
    """Which module of the revision a workout was.

    ``marks`` holds the owner's corrections by workout, with None for "outside the plan", and
    ``accepted`` the module whose proposal the owner had accepted for a workout.
    """
    followed = (accepted or {}).get(workout.workout_id)
    fits = [
        Fit(
            module=module,
            trained=match_lines(
                module.lines,
                workout.exercises,
                likeness,
                elsewhere=revision.named_elsewhere(module),
                chosen=followed.lines_of(module) if followed is not None else None,
            ),
        )
        for module in revision.modules
    ]
    best = max(fits, key=lambda item: item.rank)
    closest = best if best.trained else None

    def answer(
        verdict: Verdict, by: DecidedBy, fit: Fit | None, choices: tuple[str, ...] = ()
    ) -> PlannedWorkout:
        return PlannedWorkout(
            workout=workout,
            revision=revision,
            verdict=verdict,
            decided_by=by,
            fit=fit,
            choices=choices,
        )

    marks = marks or {}
    if workout.workout_id in marks:
        label = marks[workout.workout_id]
        if label is None:
            return answer(Verdict.OUTSIDE, DecidedBy.OWNER, closest)
        chosen = next((item for item in fits if item.module.label == label), None)
        # A module that this revision does not have says nothing about it.
        if chosen is not None:
            return answer(Verdict.COUNTED, DecidedBy.OWNER, chosen)
    if best.share < MIN_SHARE:
        return answer(Verdict.OUTSIDE, DecidedBy.CONTENT, closest)
    equal = [item for item in fits if item.rank == best.rank]
    if len(equal) == 1:
        return answer(Verdict.COUNTED, DecidedBy.CONTENT, best)
    wanted = followed.label if followed is not None else None
    chosen = next((item for item in equal if item.module.label == wanted), None)
    if chosen is not None:
        return answer(Verdict.COUNTED, DecidedBy.PROPOSAL, chosen)
    return answer(
        Verdict.UNCLEAR, DecidedBy.CONTENT, None, tuple(item.module.label for item in equal)
    )


# What comes next.


def step(
    places: Sequence[str], place: int, label: str, last: str | None
) -> tuple[int, tuple[str, ...]]:
    """The place after training ``label`` when ``place`` was next, and what was skipped for it.

    Training the ``last`` module again repeats it, and the next one stays. Any other module is
    looked for going forward, and the order goes on after it (decision 3).
    """
    count = len(places)
    if places[place] == label:
        return (place + 1) % count, ()
    if label not in places or label == last:
        return place, ()
    skipped = []
    while places[place] != label:
        skipped.append(places[place])
        place = (place + 1) % count
    return (place + 1) % count, tuple(dict.fromkeys(skipped))


def carried_place(old: PlanRevision, place: int, new: PlanRevision) -> int:
    """The next place after a change: the same module, or the first later one that is left."""
    if new.first_place is not None:
        return new.first_place % len(new.places)
    for distance in range(len(old.places)):
        label = old.places[(place + distance) % len(old.places)]
        if label not in new.places:
            continue
        found = [index for index, name in enumerate(new.places) if name == label]
        if distance == 0:
            # The same one of several places, such as the second A of A, B, A, C.
            before = old.places[:place].count(label)
            return found[min(before, len(found) - 1)]
        return found[0]
    return 0


@dataclass(frozen=True, slots=True, kw_only=True)
class Skipped:
    label: str
    # The last workout that counted as this module, also one from before the plan. None: never.
    last_done: date | None


@dataclass(frozen=True, slots=True, kw_only=True)
class Progress:
    """Where the owner is in the plan."""

    revision: PlanRevision
    # Every workout since the plan was saved, oldest first.
    workouts: tuple[PlannedWorkout, ...]
    next_place: int
    # Modules that were passed over and not trained since, without the next one.
    skipped: tuple[Skipped, ...]
    last_done: Mapping[str, date | None]
    likeness: Likeness
    # The module of the order that was trained last. One outside the order moves nothing.
    last_in_order: str | None = None

    @property
    def next_label(self) -> str:
        return self.revision.places[self.next_place]

    def after(self, label: str) -> str:
        """The module that would follow if ``label`` were trained now."""
        place, _skipped = step(self.revision.places, self.next_place, label, self.last_in_order)
        return self.revision.places[place]

    @property
    def last_counted(self) -> PlannedWorkout | None:
        return next((item for item in reversed(self.workouts) if item.label is not None), None)

    @property
    def open_end(self) -> tuple[PlannedWorkout, ...]:
        """The workouts after the last one that counted, newest first."""
        found = []
        for item in reversed(self.workouts):
            if item.label is not None:
                break
            found.append(item)
        return tuple(found)

    @property
    def question(self) -> PlannedWorkout | None:
        """The newest workout that fits two modules, while none after it has counted."""
        return next((item for item in self.open_end if item.verdict == Verdict.UNCLEAR), None)

    @property
    def not_counted(self) -> PlannedWorkout | None:
        """The newest workout below half of a module, which the owner can still count as done."""
        if not self.open_end:
            return None
        newest = self.open_end[0]
        by_rule = newest.verdict == Verdict.OUTSIDE and newest.decided_by == DecidedBy.CONTENT
        return newest if by_rule and newest.fit is not None else None


def follow(
    revisions: Sequence[PlanRevision],
    workouts: Iterable[DoneWorkout],
    likeness: Likeness,
    *,
    marks: Mapping[str, str | None] | None = None,
    accepted: Mapping[str, AcceptedModule] | None = None,
) -> Progress:
    """Go through the workouts since the plan was saved, each with the revision of its time."""
    revisions = sorted(revisions, key=lambda item: item.number)
    position = {revision.number: index for index, revision in enumerate(revisions)}
    since: list[tuple[date, int, str, str, DoneWorkout]] = []
    earlier: list[DoneWorkout] = []
    for workout in workouts:
        having = [revision for revision in revisions if revision.has(workout)]
        if having:
            index = position[having[-1].number]
            since.append(
                (workout.performed_on, index, workout.entered, workout.workout_id, workout)
            )
        else:
            earlier.append(workout)
    since.sort(key=lambda item: item[:4])

    current = 0
    place = (revisions[0].first_place or 0) % len(revisions[0].places)
    last: str | None = None
    skipped: list[str] = []
    last_done: dict[str, date | None] = {}
    judged: list[PlannedWorkout] = []

    def advance(to: int) -> None:
        nonlocal current, place, skipped
        while current < to:
            old, new = revisions[current], revisions[current + 1]
            place = carried_place(old, place, new)
            if new.first_place is not None:
                skipped = []
            current += 1

    for _day, index, _entered, _identity, workout in since:
        advance(index)
        found = judge(workout, revisions[index], likeness, marks=marks, accepted=accepted)
        judged.append(found)
        if found.label is None:
            continue
        place, passed = step(revisions[index].places, place, found.label, last)
        if found.label in revisions[index].places:
            last = found.label
        skipped = [label for label in dict.fromkeys((*skipped, *passed)) if label != found.label]
        last_done[found.label] = workout.performed_on
    advance(len(revisions) - 1)

    revision = revisions[-1]
    for label, day in _done_earlier(revision, earlier, likeness, without=last_done).items():
        last_done[label] = day
    next_label = revision.places[place]
    return Progress(
        revision=revision,
        workouts=tuple(judged),
        next_place=place,
        skipped=tuple(
            Skipped(label=label, last_done=last_done.get(label))
            for label in skipped
            if label in revision.places and label != next_label
        ),
        last_done={module.label: last_done.get(module.label) for module in revision.modules},
        likeness=likeness,
        last_in_order=last,
    )


def _done_earlier(
    revision: PlanRevision,
    earlier: Iterable[DoneWorkout],
    likeness: Likeness,
    *,
    without: Collection[str],
) -> dict[str, date]:
    """When each other module was last trained before the plan was saved, judged by its content."""
    wanted = {module.label for module in revision.modules} - set(without)
    ordered = sorted(earlier, key=lambda item: (item.performed_on, item.entered), reverse=True)
    found: dict[str, date] = {}
    for workout in ordered:
        if not wanted or workout.performed_on < ordered[0].performed_on - timedelta(EARLIER_DAYS):
            break
        label = judge(workout, revision, likeness).label
        if label in wanted:
            found[label] = workout.performed_on
            wanted.remove(label)
    return found


# What was trained for a line.


def _line_keys(module: PlanModule) -> dict[int, tuple[PlanMuscle, int]]:
    """The muscle lines of a module: the muscle, and which of several lines for it."""
    seen: dict[PlanMuscle, int] = {}
    keys = {}
    for index, line in enumerate(module.lines):
        if line.muscle is not None:
            keys[index] = (line.muscle, seen.get(line.muscle, 0))
            seen[line.muscle] = keys[index][1] + 1
    return keys


def kept_exercises(
    progress: Progress, label: str, *, swapped: Mapping[tuple[str, str], str] | None = None
) -> dict[int, str]:
    """The exercise that each muscle line of a module keeps: the one trained there last.

    ``swapped`` names the exercise that the plan had for one trained instead in a workout. A swap
    for one workout does not change the line (decision 6).
    """
    module = progress.revision.module(label)
    assert module is not None
    open_lines = {key: index for index, key in _line_keys(module).items()}
    found: dict[int, str] = {}
    for item in reversed(progress.workouts):
        if not open_lines:
            break
        if item.label != label or item.fit is None:
            continue
        for index, key in _line_keys(item.fit.module).items():
            exercise = item.fit.trained.get(index)
            if exercise is not None and key in open_lines:
                pair = (item.workout.workout_id, exercise)
                found[open_lines.pop(key)] = (swapped or {}).get(pair, exercise)
    return found


@dataclass(frozen=True, slots=True)
class TrainedAs:
    """The module and the line that an exercise of a workout counted for."""

    label: str
    line: PlanLine


def trained_as(progress: Progress) -> dict[tuple[str, str], TrainedAs]:
    """By workout and exercise, for the workouts that count as a module."""
    return {
        (item.workout.workout_id, exercise): TrainedAs(item.label, item.fit.module.lines[index])
        for item in progress.workouts
        if item.label is not None and item.fit is not None
        for index, exercise in item.fit.trained.items()
    }
