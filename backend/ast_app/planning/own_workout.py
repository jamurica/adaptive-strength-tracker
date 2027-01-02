"""The workout of one module of an own plan (``ast-own-plan-v5``, DECISIONS 093).

There is no second engine. Loads and repetitions come from the V0.3 rules with the range of the
line, the exercise for a muscle from the values of the V0.5 selection, and the substitutes from the
same search as in every proposal. New is only what a plan decides: its exercises and sets stay, and
AST adds notes. No load is invented: without history there is the ``start`` load of the plan or
none, with the last results in similar exercises beside it.
"""

from collections import defaultdict
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from decimal import Decimal
from functools import cached_property, lru_cache

from ast_app.analytics.loads import DeviceProfile
from ast_app.analytics.model import (
    BODY_REGIONS,
    DEFAULT_MODEL,
    DEFAULT_PROGRESSION_CONFIG,
    ModelConfig,
    ProgressionConfig,
)
from ast_app.analytics.observations import (
    NO_BODY_MASS,
    BodyMassSeries,
    ComparisonKey,
    SetObservation,
)
from ast_app.analytics.progression import (
    Action,
    ExerciseProfile,
    RangeSource,
    Reason,
    RepRange,
    SavedRange,
    Session,
    build_sessions,
    next_load_is_far,
    range_at,
    reason,
    recommend_next,
    resolve_rep_range,
    set_lighter_aside,
)
from ast_app.domain import LoadingConvention, Mechanics, PlanMuscle
from ast_app.planning.candidates import (
    FEWER_SETS,
    NO_REGION,
    Blocked,
    Candidate,
    Source,
    make_candidate,
)
from ast_app.planning.config import DEFAULT_PLAN_CONFIG, FREE, Area, Place, PlanConfig
from ast_app.planning.own_plan import (
    VERSION,
    PlanLine,
    PlanRevision,
    Progress,
    kept_exercises,
    one_round,
    trained_as,
)
from ast_app.planning.proposal import (
    PlanInputs,
    ProposalItem,
    WorkoutProposal,
    far_step,
    load_reason,
    selection_problem,
)
from ast_app.planning.regions import RegionMap
from ast_app.planning.selection import EPSILON, Problem
from ast_app.planning.substitutes import Substitute, find_substitutes, muscle_similarity

# The place of an exercise in a workout from a plan.
PLAN = "plan"
# An exercise without history leaves this many repetitions.
FIRST_RIR = Decimal(3)
# Results of similar exercises beside an exercise without history (decision 1).
SIMILAR_FROM = 0.8
SIMILAR_RESULTS = 2
# A main region trained directly this many days ago or less gets a note.
RECENT_DAYS = 1
# A load this close to the last one of a heavy or a light line is a load of that line.
SAME_LOAD_SHARE = Decimal("0.10")
# A heavy or a light line without a session of its own goes on from one of the last days that fits.
FITTING_DAYS = 90
# The lowest and the highest number of repetitions of a line.
Bounds = tuple[int, int]


@lru_cache
def own_plan_rules(base: PlanConfig = DEFAULT_PLAN_CONFIG) -> PlanConfig:
    """The rules of a proposal without the limits that choose a whole workout.

    The plan has the skeleton, the number of exercises and their variety. The needs of the regions
    stay as they are: the obliques, which a plan can name, still have no share of the training. A line
    for them gets an exercise all the same, because the plan asks for it (DECISIONS 120).
    """
    slugs = tuple(region.slug for region in BODY_REGIONS)
    weights = dict(base.region_weights)
    return replace(
        base,
        version=base.version.replace(DEFAULT_PLAN_CONFIG.version, VERSION),
        regions=BODY_REGIONS,
        region_weights=tuple((slug, weights.get(slug, 0.0)) for slug in slugs),
        areas=(Area("any", slugs, len(slugs)),),
        skeleton=(Place(FREE),),
        max_region_sets=1000.0,
        min_days_between=0,
        variety_max=base.variety_window,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class TargetSources:
    """What the V0.3 rules read besides the sets."""

    devices: Mapping[str, DeviceProfile] = field(default_factory=dict)
    user_ranges: Mapping[str, tuple[int, int]] = field(default_factory=dict)
    saved_ranges: Mapping[ComparisonKey, Sequence[SavedRange]] = field(default_factory=dict)
    body_mass: BodyMassSeries = NO_BODY_MASS
    progression: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG
    strength: ModelConfig = DEFAULT_MODEL


@dataclass(frozen=True, slots=True, kw_only=True)
class SimilarResult:
    """The last session of a similar exercise, as it was recorded. Nothing is worked out of it."""

    exercise_id: str
    key: ComparisonKey
    session: Session


@dataclass(frozen=True, slots=True, kw_only=True)
class PlannedItem:
    """A line of the module with the exercise of this workout."""

    # The number of the line in the module.
    index: int
    line: PlanLine
    # What the plan has here: the named exercise, or the one that a muscle keeps or gets.
    planned: str
    item: ProposalItem
    similar: tuple[SimilarResult, ...] = ()
    # The owner took another exercise for this workout.
    swapped: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class ModuleWorkout:
    label: str
    items: tuple[PlannedItem, ...]
    proposal: WorkoutProposal


@dataclass(frozen=True, slots=True)
class Belongs:
    """Where a session belongs when the plan has its exercise as a heavy and a light one."""

    # The range of the line that goes on from it. None: no line does.
    line: Bounds | None
    # The range that it was done in, by the plan of that day. None: the plan did not say.
    done_in: Bounds | None


def goes_on(
    bounds: Bounds, modules: Collection[str], ranges: Mapping[Bounds, Collection[str]]
) -> Bounds | None:
    """The range of ``ranges`` that goes on from ``bounds``, which these modules had before.

    That is the same range, in whatever module it is now, else the new one of the modules.
    """
    if bounds in ranges:
        return bounds
    found = [item for item, labels in ranges.items() if not set(modules).isdisjoint(labels)]
    return found[0] if len(found) == 1 else None


def closest_range(
    session: Session, ranges: Collection[Bounds], last: Mapping[Bounds, Decimal | None]
) -> Bounds | None:
    """Which of the ranges of a heavy and a light line a session belongs to, or None.

    ``last`` holds the last working load of each. A load close to that of one line only decides.
    Otherwise the nearest load and the nearest repetitions have to agree. While a line has no load
    yet, the repetitions decide, but never for a line with a load that is far from this one.
    """

    def nearest(distance: Mapping[Bounds, Decimal]) -> Bounds | None:
        least = min(distance.values())
        found = [bounds for bounds, value in distance.items() if value == least]
        return found[0] if len(found) == 1 else None

    median = session.median_repetitions
    by_repetitions = nearest(
        {bounds: max(bounds[0] - median, median - bounds[1], Decimal(0)) for bounds in ranges}
    )
    load = session.working_load
    known = {bounds: value for bounds in ranges if (value := last.get(bounds)) is not None}
    if load is None or not known:
        return by_repetitions
    away = {bounds: abs(load - value) for bounds, value in known.items()}
    close = [bounds for bounds, value in away.items() if value <= known[bounds] * SAME_LOAD_SHARE]
    if len(known) < len(ranges):
        return None if by_repetitions in known and by_repetitions not in close else by_repetitions
    if len(close) == 1:
        return close[0]
    return by_repetitions if nearest(away) == by_repetitions else None


def fits(session: Session, bounds: Bounds) -> bool:
    return bounds[0] <= session.median_repetitions <= bounds[1]


def named_exercises(progress: Progress, kept: Mapping[str, Mapping[int, str]]) -> frozenset[str]:
    """Every exercise that the plan names or a muscle line keeps."""
    lines = (line for module in progress.revision.modules for line in module.lines)
    named = {line.exercise_id for line in lines if line.exercise_id is not None}
    return frozenset(named | {name for found in kept.values() for name in found.values()})


def kept_in_every_module(
    progress: Progress, swapped: Mapping[tuple[str, str], str] | None = None
) -> dict[str, dict[int, str]]:
    return {
        module.label: kept_exercises(progress, module.label, swapped=swapped)
        for module in progress.revision.modules
    }


def propose_module(
    inputs: PlanInputs,
    sources: TargetSources,
    progress: Progress,
    label: str,
    *,
    kept: Mapping[str, Mapping[int, str]] | None = None,
    instead: Mapping[int, str] | None = None,
    current: Mapping[int, str] | None = None,
    config: PlanConfig,
    offer: bool = True,
) -> ModuleWorkout:
    """The workout of a module, with a target, notes and substitutes for every line.

    ``inputs`` come from ``prepare`` with the rules of ``own_plan_rules`` and every exercise of
    ``named_exercises``. ``instead`` holds swaps for this workout alone, by the number of the line.
    ``current`` holds the exercises of a saved workout, so that a swap of one leaves the others.
    Without ``offer`` no substitutes are listed, for a caller that does not show them: they take a
    good part of the time. The exercises and targets are the same.
    """
    maker = _Maker(
        inputs=inputs,
        sources=sources,
        progress=progress,
        label=label,
        kept=kept if kept is not None else kept_in_every_module(progress),
        config=config,
        offer=offer,
    )
    return maker.workout(instead or {}, current or {})


def line_targets(
    inputs: PlanInputs,
    sources: TargetSources,
    progress: Progress,
    label: str,
    *,
    config: PlanConfig,
) -> dict[int, Candidate]:
    """Each exercise that a module names, with its load as in ``propose_module``."""
    maker = _Maker(
        inputs=inputs, sources=sources, progress=progress, label=label, kept={}, config=config
    )
    module = progress.revision.module(label)
    assert module is not None
    return {
        index: maker.fitted(maker.by_id[line.exercise_id], line)
        for index, line in enumerate(module.lines)
        if line.exercise_id is not None
    }


def planned_exercises(
    inputs: PlanInputs,
    sources: TargetSources,
    progress: Progress,
    *,
    kept: Mapping[str, Mapping[int, str]],
    config: PlanConfig,
) -> dict[str, dict[int, str]]:
    """The exercise of every line of the plan, by module, as ``propose_module`` has them."""
    first = progress.revision.modules[0].label
    maker = _Maker(
        inputs=inputs, sources=sources, progress=progress, label=first, kept=kept, config=config
    )
    return {
        label: {index: name for index, (name, _kept) in found.items()}
        for label, found in maker.filled().items()
    }


@dataclass(frozen=True)
class _Maker:
    inputs: PlanInputs
    sources: TargetSources
    progress: Progress
    label: str
    kept: Mapping[str, Mapping[int, str]]
    config: PlanConfig
    # Whether substitutes are listed.
    offer: bool = True

    @cached_property
    def by_id(self) -> dict[str, Candidate]:
        return {item.exercise_id: item for item in self.inputs.candidates}

    @cached_property
    def wide(self) -> Problem:
        """Every exercise that can be trained, to compare them by value."""
        return selection_problem(self.inputs, self.config, outside=True)

    @cached_property
    def values(self) -> dict[str, tuple[float, float]]:
        """The value of each exercise alone, and its preference term."""
        return {
            item.exercise_id: (self.wide.value([index]), self.wide.terms[index])
            for index, item in enumerate(self.wide.candidates)
        }

    @cached_property
    def sets_of(self) -> dict[ComparisonKey, list[SetObservation]]:
        found: dict[ComparisonKey, list[SetObservation]] = defaultdict(list)
        for item in self.inputs.observations:
            found[item.key].append(item)
        return found

    @cached_property
    def trained_as(self):
        return trained_as(self.progress)

    # The exercises of the plan.

    def for_muscle(
        self, muscle: PlanMuscle, taken: Collection[str], elsewhere: Collection[str]
    ) -> str | None:
        """The exercise of most value for a muscle: an own one first, then a basic one.

        One that another module has comes after those, but before the rest of the catalog: an
        exercise that the owner never did does not replace an own one (DECISIONS 103).
        """
        options = [
            item
            for item in self.wide.candidates
            if item.exercise_id not in taken
            and self.progress.likeness.trains(muscle, item.exercise_id)
        ]
        order = [Source.HISTORY, Source.BASIC, Source.OUTSIDE]
        ranked = sorted(
            options,
            key=lambda item: (
                item.source == Source.OUTSIDE,
                item.exercise_id in elsewhere,
                order.index(item.source),
                not self.progress.likeness.is_main(muscle, item.exercise_id),
                -round(self.values[item.exercise_id][0], 9),
                item.exercise_id,
            ),
        )
        return ranked[0].exercise_id if ranked else None

    def assigned(self) -> dict[int, tuple[str, bool]]:
        """The exercise of each line of the module, and whether a muscle line kept it."""
        return dict(sorted(self.filled()[self.label].items()))

    def filled(self) -> dict[str, dict[int, tuple[str, bool]]]:
        """The same for every module.

        The muscle lines of every module are filled in the order of the plan, so that two modules
        with the same muscle get different exercises.
        """
        modules = self.progress.revision.modules
        filled: dict[str, dict[int, tuple[str, bool]]] = {}
        for module in modules:
            named = {line.exercise_id for line in module.lines if line.exercise_id is not None}
            found = {
                index: (line.exercise_id, False)
                for index, line in enumerate(module.lines)
                if line.exercise_id is not None
            }
            for index, name in self.kept.get(module.label, {}).items():
                if name not in named and name in self.by_id:
                    found[index] = (name, True)
                    named.add(name)
            filled[module.label] = found
        for module in modules:
            found = filled[module.label]
            for index, line in enumerate(module.lines):
                if index in found or line.muscle is None:
                    continue
                here = {name for name, _kept in found.values()}
                everywhere = {name for item in filled.values() for name, _kept in item.values()}
                name = self.for_muscle(line.muscle, here, everywhere - here)
                if name is not None:
                    found[index] = (name, False)
        return filled

    # The same exercise as a heavy and a light one.

    def ranges_of(self, exercise_id: str, revision: PlanRevision) -> dict[Bounds, set[str]]:
        """The ranges that a plan has for an exercise it names, each with its modules."""
        found: dict[Bounds, set[str]] = defaultdict(set)
        for module in revision.modules:
            for line in module.lines:
                if line.exercise_id == exercise_id:
                    found[self.rep_range(exercise_id, line).bounds].add(module.label)
        return dict(found)

    def days_in_a_round(self, exercise_id: str) -> int:
        """How often one round of the plan has an exercise that it names: A, B, A, C has A twice."""
        revision = self.progress.revision
        modules = set().union(*self.ranges_of(exercise_id, revision).values())
        return sum(label in modules for label in one_round(revision.places))

    def placed(self, key: ComparisonKey) -> dict[str, Belongs]:
        """Where each workout since the plan was saved belongs (DECISIONS 108).

        Only for an exercise that the plan names with different ranges. A workout that counted for a
        line belongs to it. For any other one its result decides: a workout outside the plan, one that
        fits two modules, or the exercise as something more in a third module.

        The plan of that day decides, and a line goes on from its sessions after a change of its
        range. If the plan had no two ranges that day, the lines of now decide.
        """
        present = self.ranges_of(key.exercise_id, self.progress.revision)
        if len(present) < 2:
            return {}
        revisions = {item.workout.workout_id: item.revision for item in self.progress.workouts}
        found: dict[str, Belongs] = {}
        # Range, modules and working load of the sessions so far, oldest first.
        earlier: list[tuple[Bounds, Collection[str], Decimal | None]] = []

        def closest(session: Session, ranges: Mapping[Bounds, Collection[str]]) -> Bounds | None:
            last = {
                now: load
                for bounds, modules, load in earlier
                if (now := goes_on(bounds, modules, ranges)) is not None
            }
            return closest_range(session, tuple(ranges), last)

        for session in reversed(build_sessions(self.sets_of.get(key, []), self.inputs.as_of)):
            revision = revisions.get(session.workout_id)
            if revision is None:
                continue
            line = self.trained_as.get((session.workout_id, key.exercise_id))
            then = self.ranges_of(key.exercise_id, revision)
            if line is not None:
                bounds = self.rep_range(key.exercise_id, line.line).bounds
                modules: Collection[str] = {line.label}
                place = Belongs(goes_on(bounds, modules, present), bounds)
            elif len(then) > 1:
                bounds = closest(session, then)
                modules = then.get(bounds, ())
                place = Belongs(goes_on(bounds, modules, present) if bounds else None, bounds)
            else:
                bounds = closest(session, present)
                modules = present.get(bounds, ())
                place = Belongs(bounds, next(iter(then), None))
            found[session.workout_id] = place
            if bounds is not None and not session.lighter:
                earlier.append((bounds, modules, session.working_load))
        return found

    # Targets.

    def rep_range(self, exercise_id: str, line: PlanLine) -> RepRange:
        if line.rep_range is not None:
            return RepRange(*line.rep_range, RangeSource.USER)
        return resolve_rep_range(exercise_id, self.sources.user_ranges, self.sources.progression)

    def read_sessions(self, sets: Collection[SetObservation]) -> tuple[Session, ...]:
        """The sessions that the V0.3 rules read of these sets, newest first."""
        every = build_sessions(sets, self.inputs.as_of)
        return set_lighter_aside(every, self.sources.progression)[0]

    def own_sets(
        self, key: ComparisonKey, wanted: RepRange
    ) -> tuple[list[SetObservation], Session | None]:
        """The sets of the group without those that belong to another range of the plan.

        A heavy and a light day of one exercise then each go on from their own last session. A line
        without one reads them all (DECISIONS 114). One of a lighter week is no result to go on from
        while there is an ordinary one (DECISIONS 105).

        The second value is the session to go on from when it is not simply the last one.
        """
        own = self.sets_of.get(key, [])
        placed = self.placed(key)

        def of_other_range(item: SetObservation) -> bool:
            if item.workout_id in placed:
                return placed[item.workout_id].line != wanted.bounds
            found = self.trained_as.get((item.workout_id, key.exercise_id))
            return (
                found is not None
                and found.label != self.label
                and self.rep_range(key.exercise_id, found.line).bounds != wanted.bounds
            )

        left = [item for item in own if not of_other_range(item)]
        if self.begins(key, wanted.bounds, left):
            return own, self.fitting_session(key, wanted.bounds, own)
        for sets in (left, own):
            if any(not item.lighter for item in build_sessions(sets, self.inputs.as_of)):
                return sets, None
        return (left if build_sessions(left, self.inputs.as_of) else own), None

    def begins(self, key: ComparisonKey, wanted: Bounds, left: list[SetObservation]) -> bool:
        """Whether this is a heavy or a light line without a session of its own.

        ``left`` has no session of another line, so one since the plan was saved is of this line.
        """
        ranges = self.ranges_of(key.exercise_id, self.progress.revision)
        if len(ranges) < 2 or wanted not in ranges:
            return False
        sessions = self.read_sessions(left)
        if all(item.lighter for item in sessions):
            return True
        placed = self.placed(key)
        return not any(item.workout_id in placed for item in sessions)

    def fitting_session(
        self, key: ComparisonKey, wanted: Bounds, own: list[SetObservation]
    ) -> Session | None:
        """Where a heavy or a light line without a session of its own begins (DECISIONS 114).

        The last session of ``FITTING_DAYS`` days with its number of repetitions, so that it does not
        begin from the last day of the other kind. One that counted for another line is taken only
        when its repetitions are not those of that line. None when nothing fits: then the last
        session of all decides.

        Where the next load is very far away, AST itself asks for more repetitions than the range has
        (DECISIONS 113). Later sessions that did so with the same load therefore go on from it.
        """
        sessions = self.read_sessions(own)
        # The first session of all is read also when it is a lighter one. It is no beginning here.
        if sessions and sessions[-1].lighter:
            sessions = sessions[:-1]
        placed = self.placed(key)

        def of_another_line(session: Session) -> bool:
            place = placed.get(session.workout_id)
            line = place.line if place is not None else None
            return line is not None and line != wanted and fits(session, line)

        free = [item for item in sessions if not of_another_line(item)]
        found = next((item for item in free if fits(item, wanted)), None)
        if found is None:
            return None
        more = (
            item
            for item in free[: free.index(found)]
            if item.working_load == found.working_load and item.median_repetitions > wanted[1]
        )
        later = next(more, None)
        if later is not None and self.next_load_is_far(key, later, sessions):
            found = later
        first_day = self.inputs.as_of - timedelta(days=FITTING_DAYS)
        return found if found.performed_on >= first_day else None

    def next_load_is_far(
        self, key: ComparisonKey, session: Session, sessions: Collection[Session]
    ) -> bool:
        exercise = self.by_id[key.exercise_id].exercise
        return next_load_is_far(
            session,
            sessions,
            exercise=ExerciseProfile(
                equipment_type=exercise.equipment_type, mechanics=exercise.mechanics
            ),
            device=self.sources.devices.get(key.equipment_id) if key.equipment_id else None,
            body_mass=self.sources.body_mass,
            config=self.sources.progression,
        )

    def range_before(self, key: ComparisonKey, last: Session) -> Bounds:
        """The range that applied in a session, so that another one counts as a change."""
        found = self.trained_as.get((last.workout_id, key.exercise_id))
        if found is not None:
            return self.rep_range(key.exercise_id, found.line).bounds
        place = self.placed(key).get(last.workout_id)
        if place is not None and place.done_in is not None:
            return place.done_in
        saved = range_at(self.sources.saved_ranges.get(key, ()), last)
        if saved is not None:
            return saved
        return resolve_rep_range(
            key.exercise_id, self.sources.user_ranges, self.sources.progression
        ).bounds

    @cached_property
    def fitted_before(self) -> dict[tuple[str, PlanLine], Candidate]:
        return {}

    def fitted(self, candidate: Candidate, line: PlanLine) -> Candidate:
        """The exercise with the sets and the range of the line and its own V0.3 target.

        Each line is filled twice, first to see what every line takes, so the target is kept.
        """
        place = (candidate.exercise_id, line)
        if place not in self.fitted_before:
            self.fitted_before[place] = self.target_for(candidate, line)
        return self.fitted_before[place]

    def target_for(self, candidate: Candidate, line: PlanLine) -> Candidate:
        key, exercise = candidate.key, candidate.exercise
        wanted = self.rep_range(candidate.exercise_id, line)
        recommendation = None
        if candidate.recommendation is not None:
            own, start = self.own_sets(key, wanted)
            # The last session that the rules read. One of a lighter week already has the new range, and
            # it would hide that the ordinary one before it has another (DECISIONS 105).
            sessions = self.read_sessions(own)
            read = {item.set_id for item in own}
            if start is not None:
                # It was done in the range of the line, whatever the range was called that day.
                previous_range: Bounds | None = wanted.bounds
            else:
                previous_range = self.range_before(key, sessions[0]) if sessions else None
            recommendation = recommend_next(
                key,
                own,
                as_of=self.inputs.as_of,
                rep_range=wanted,
                exercise=ExerciseProfile(
                    equipment_type=exercise.equipment_type, mechanics=exercise.mechanics
                ),
                device=self.sources.devices.get(key.equipment_id) if key.equipment_id else None,
                previous_range=previous_range,
                body_mass=self.sources.body_mass,
                config=self.sources.progression,
                strength=self.sources.strength,
                from_first=True,
                start_from=start.workout_id if start is not None else None,
                elsewhere=[item for item in self.sets_of.get(key, []) if item.set_id not in read],
                back_after=self.days_in_a_round(candidate.exercise_id),
            )
        size = self.inputs.size
        found = make_candidate(
            exercise,
            key,
            recommendation,
            source=candidate.source,
            eligible=candidate.eligible,
            in_history=candidate.in_history,
            logged_elsewhere=candidate.logged_elsewhere,
            recent_workouts=candidate.recent_workouts,
            blocked=candidate.blocked,
            starts=candidate.starts,
            primary=candidate.primary,
            size=replace(size, sets=line.sets or size.sets),
            regions=RegionMap(self.config),
            rep_range=wanted.bounds,
            usual_rir=self.sources.progression.target_rir,
        )
        if line.sets is not None:
            # What V0.3 or a careful start would lower is only said in a note (decision 9).
            found = replace(found, sets=line.sets)
        if self.first_time(found):
            load = None
            if (
                line.exercise_id == found.exercise_id
                and line.loading_convention == key.loading_convention
            ):
                load = line.start_load_kg
            found = replace(found, load_kg=load, target_rir=max(found.target_rir, FIRST_RIR))
        return found

    @staticmethod
    def first_time(candidate: Candidate) -> bool:
        """Without any session, also on a device that the chosen gym does not have."""
        found = candidate.recommendation
        return not candidate.logged_elsewhere and (found is None or not found.sessions)

    # Substitutes.

    def substitutes(self, planned: Candidate, taken: Collection[str]) -> list[Substitute]:
        """The best substitutes, those with a known load first.

        One for the same main muscle has a known load and one uses other equipment, where there are
        such.
        """
        pool = [
            item
            for item in self.wide.candidates
            if item.exercise_id != planned.exercise_id and item.exercise_id not in taken
        ]
        problem = Problem(
            candidates=(planned, *pool),
            terms=(0.0, *(self.values[item.exercise_id][1] for item in pool)),
            states=self.inputs.states,
            exercises=1,
            usual_sets=self.inputs.size.sets,
            max_region_sets=self.config.max_region_sets,
        )
        everything = replace(self.config, max_substitutes=max(1, len(pool)))
        ranked = list(find_substitutes(problem, [0], 0, everything))
        most = self.config.max_substitutes
        best = ranked[:most]
        if not best:
            return []

        def known(item: Substitute) -> bool:
            return not self.first_time(item.candidate) and item.candidate.recommendation is not None

        close = [item for item in ranked if item.candidate.main_region == planned.main_region]
        keep = next((item for item in close if known(item)), None)
        if keep is not None and not any(known(item) for item in best):
            best[-1] = keep
        other = next((item for item in close if item.other_equipment), None)
        if other is not None and not any(item.other_equipment for item in best):
            # A missing machine is the usual reason to swap. The known load stays all the same.
            if len(best) < most:
                best.append(other)
            else:
                free = [index for index, item in enumerate(best) if item != keep]
                best[free[-1]] = other
        return sorted(best, key=lambda item: not known(item))

    # The workout.

    def workout(self, instead: Mapping[int, str], current: Mapping[int, str]) -> ModuleWorkout:
        module = self.progress.revision.module(self.label)
        assert module is not None
        assigned = self.assigned()
        planned = {name for name, _kept in assigned.values()}
        fixed = {**current, **instead}
        used = planned | set(fixed.values())

        def item(index: int, taken: Collection[str], pinned: str | None) -> PlannedItem:
            name, kept = assigned[index]
            return self.planned_item(
                index,
                module.lines[index],
                name,
                kept=kept,
                taken=taken,
                swap=instead.get(index),
                pinned=pinned,
            )

        # The exercise of every line first, so that no line offers the one of another.
        chosen: dict[int, str] = {}
        for index in assigned:
            chosen[index] = item(index, used, fixed.get(index)).item.exercise_id
            used.add(chosen[index])
        items = [item(index, used, chosen[index]) for index in assigned]
        empty = [line for index, line in enumerate(module.lines) if index not in assigned]
        notes = [
            reason("plan_muscle_empty", muscle=line.muscle.value)
            for line in empty
            if line.muscle is not None
        ]
        without = sum(not item.item.substitutes for item in items)
        if without and self.offer:
            notes.append(reason("no_substitute", exercises=without))
        return ModuleWorkout(
            label=self.label,
            items=tuple(items),
            proposal=WorkoutProposal(
                as_of=self.inputs.as_of,
                version=self.config.version,
                size=self.inputs.size,
                items=tuple(item.item for item in items),
                states=self.inputs.states,
                notes=tuple(notes),
                value=0.0,
                gym_id=self.inputs.gym.gym_id if self.inputs.gym else None,
            ),
        )

    def planned_item(
        self,
        index: int,
        line: PlanLine,
        name: str,
        *,
        kept: bool,
        taken: Collection[str],
        swap: str | None,
        pinned: str | None,
    ) -> PlannedItem:
        """The exercise of this workout: the planned one, or what stands in for it.

        ``pinned`` is the exercise that is already decided, by a ``swap`` of the owner or not.
        """
        planned = self.by_id[name]
        wanted = swap or pinned
        why = None
        if planned.source == Source.UNAVAILABLE:
            why = "gym"
        elif line.muscle is not None and planned.blocked == Blocked.DISCOMFORT:
            # AST chose it, so AST chooses another one. A named exercise stays, with a warning.
            why = "discomfort"
        others: list[Substitute] = []
        if self.offer or why is not None or wanted not in (None, name):
            others = self.substitutes(planned, set(taken) - {wanted})
        # The choices of the line in a fixed order. A swap goes through them, "Busy" to the next.
        ring = [
            Substitute(candidate=planned, similarity=1.0, same_pattern=True, other_equipment=False),
            *others,
        ]
        if why is not None and len(ring) > 1:
            ring = ring[1:]
        at = 0
        if wanted is not None:
            place = next(
                (n for n, item in enumerate(ring) if item.candidate.exercise_id == wanted), None
            )
            if place is None:
                # Chosen earlier, and no longer among the best. It stays the choice.
                other = self.by_id.get(wanted)
                if other is not None:
                    ring.insert(0, self.as_substitute(planned, other))
                    place = 0
            at = place or 0
        ring = [
            replace(item, candidate=self.fitted(item.candidate, line))
            for item in (*ring[at:], *ring[:at])
        ]
        chosen = ring[0].candidate
        if chosen.exercise_id == name:
            why = "gym" if chosen.source == Source.UNAVAILABLE else None
        elif swap is not None or why is None:
            why = "swapped"
        return PlannedItem(
            index=index,
            line=line,
            planned=name,
            item=ProposalItem(
                candidate=chosen,
                place=PLAN,
                reasons=self.reasons(chosen, line, name, kept=kept, why=why),
                substitutes=tuple(ring[1:]),
            ),
            similar=self.similar(chosen) if self.first_time(chosen) else (),
            swapped=swap is not None and chosen.exercise_id != name,
        )

    @staticmethod
    def as_substitute(planned: Candidate, other: Candidate) -> Substitute:
        pattern = planned.exercise.movement_pattern
        return Substitute(
            candidate=other,
            similarity=muscle_similarity(planned, other),
            same_pattern=pattern is not None and other.exercise.movement_pattern == pattern,
            other_equipment=other.exercise.equipment_type != planned.exercise.equipment_type,
        )

    def reasons(
        self, chosen: Candidate, line: PlanLine, planned: str, *, kept: bool, why: str | None
    ) -> tuple[Reason, ...]:
        """What the owner should know: warnings first, then where exercise and load come from."""
        found = []
        recommendation = chosen.recommendation
        last = recommendation.last_session if recommendation is not None else None
        held = recommendation is not None and recommendation.action == Action.HOLD_DISCOMFORT
        if held:
            # What holds the line, which is not always the last workout with the exercise.
            session = recommendation.session_of_discomfort
            found.append(self.recorded(chosen, session.discomfort or 0, session.performed_on))
        if (
            chosen.blocked == Blocked.DISCOMFORT
            and (latest := self.discomfort(chosen)) not in found
        ):
            found.append(latest)
        if why == "gym" and chosen.exercise_id == planned:
            found.append(reason("plan_not_here"))
        elif why is not None:
            found.append(reason("plan_instead", exercise_id=planned, why=why))
            if why == "discomfort":
                found.append(self.discomfort(self.by_id[planned]))
        if chosen.main_region != NO_REGION:
            direct = self.inputs.states[chosen.main_region].last_direct
            days = (self.inputs.as_of - direct).days if direct is not None else None
            if days is not None and days <= RECENT_DAYS:
                found.append(
                    reason("plan_trained_recently", region=chosen.main_region, days_since=days)
                )
        if (
            line.sets is not None
            and recommendation is not None
            and recommendation.target is not None
            and recommendation.action in FEWER_SETS
            and recommendation.target.sets < line.sets
        ):
            found.append(
                reason("plan_sets_kept", sets=line.sets, suggested=recommendation.target.sets)
            )
        if chosen.starts and not self.first_time(chosen):
            region = chosen.starts[0]
            found.append(
                reason(
                    "plan_careful_start",
                    region=region,
                    days_since=self.inputs.states[region].days_since,
                    target_rir=chosen.target_rir,
                )
            )
        if line.muscle is not None and chosen.exercise_id == planned:
            code = "plan_muscle_kept" if kept else "plan_muscle_chosen"
            found.append(reason(code, muscle=line.muscle.value))
        if self.first_time(chosen) and chosen.load_kg is not None:
            found.append(reason("plan_start_load", load_kg=chosen.load_kg))
        elif (
            recommendation is not None
            and len(recommendation.sessions) == 1
            and recommendation.target is not None
            and last is not None
        ):
            found.append(
                reason(
                    "plan_second_session",
                    days_since=(self.inputs.as_of - last.performed_on).days,
                    **far_step(chosen),
                )
            )
        else:
            found.append(load_reason(chosen))
        if recommendation is not None and recommendation.passed_over and last is not None:
            found.append(reason("plan_line_start", performed_on=last.performed_on.isoformat()))
        return tuple(found)

    def discomfort(self, candidate: Candidate) -> Reason:
        """The discomfort of the last workout with the exercise, on whatever device it was."""
        own = [
            item
            for item in self.inputs.observations
            if item.key.exercise_id == candidate.exercise_id
        ]
        last = max((item.performed_on, item.workout_id) for item in own)
        level = max(
            item.discomfort or 0 for item in own if (item.performed_on, item.workout_id) == last
        )
        return self.recorded(candidate, level, last[0])

    def recorded(self, candidate: Candidate, level: int, day: date) -> Reason:
        return reason(
            "plan_discomfort",
            exercise_id=candidate.exercise_id,
            discomfort=level,
            days_since=(self.inputs.as_of - day).days,
        )

    def similar(self, candidate: Candidate) -> tuple[SimilarResult, ...]:
        """The last results in the most similar exercises that the owner trained (decision 1)."""
        exercise = candidate.exercise
        if exercise.movement_pattern is None or exercise.mechanics == Mechanics.UNKNOWN:
            return ()
        found = []
        for other in self.inputs.candidates:
            if (
                other.exercise_id == candidate.exercise_id
                or not other.in_history
                or other.exercise.movement_pattern != exercise.movement_pattern
                or other.exercise.mechanics != exercise.mechanics
            ):
                continue
            likeness = muscle_similarity(candidate, other)
            if likeness < SIMILAR_FROM - EPSILON:
                continue
            last = self.last_session(other.exercise_id)
            if last is not None:
                found.append((-round(likeness, 9), last.session.performed_on, last))
        found.sort(key=lambda item: (item[0], -item[1].toordinal(), item[2].exercise_id))
        return tuple(item[2] for item in found[:SIMILAR_RESULTS])

    def last_session(self, exercise_id: str) -> SimilarResult | None:
        sessions: list[tuple[date, str, SimilarResult]] = []
        for key, own in self.sets_of.items():
            if key.exercise_id != exercise_id:
                continue
            if key.loading_convention == LoadingConvention.UNKNOWN:
                continue
            for session in build_sessions(own, self.inputs.as_of)[:1]:
                result = SimilarResult(exercise_id=exercise_id, key=key, session=session)
                sessions.append((session.performed_on, session.workout_id, result))
        return max(sessions, key=lambda item: item[:2])[2] if sessions else None
