"""Exercises that a proposal may use, each with its V0.3 target, sets and limits.

A target always belongs to one comparison group of the exercise. Nothing is transferred between
groups or exercises: without a target there is no load (decision 10).
"""

from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from enum import StrEnum

from ast_app.analytics.loads import DeviceProfile, is_harder
from ast_app.analytics.model import (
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
    key_order,
)
from ast_app.analytics.progression import (
    Action,
    ExerciseProfile,
    Recommendation,
    SavedRange,
    recommend_next,
    resolve_rep_range,
)
from ast_app.analytics.volume import MuscleShare
from ast_app.domain import EquipmentType, Execution, LoadingConvention, Mechanics
from ast_app.planning.config import Area, PlanConfig
from ast_app.planning.regions import RegionMap, RegionState, WorkoutSize

# Of an exercise without known muscles, which only an own plan can name.
NO_REGION = ""
NO_AREA = Area(NO_REGION, (), 1)
# V0.3 actions whose lower number of sets the proposal keeps.
FEWER_SETS = frozenset({Action.HOLD_DISCOMFORT, Action.DECREASE_LOAD, Action.HOLD_DECLINE})


@dataclass(frozen=True, slots=True, kw_only=True)
class CatalogExercise:
    """An active catalog exercise with its muscle assignments, primary first."""

    exercise_id: str
    movement_pattern: str | None
    equipment_type: EquipmentType
    mechanics: Mechanics
    execution: Execution
    loading_convention: LoadingConvention
    muscles: tuple[MuscleShare, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class Gym:
    """What is available at a gym: its logged devices and the equipment types on its list."""

    gym_id: str
    equipment_ids: frozenset[str] = frozenset()
    equipment_types: frozenset[EquipmentType] = frozenset()


class Source(StrEnum):
    """Where an exercise comes from. The owner's history is preferred, with and without a gym."""

    HISTORY = "history"
    BASIC = "basic"
    # The rest of the catalog: a substitute, and proposed only where nothing else is available.
    OUTSIDE = "outside"
    # The chosen gym does not have its equipment, so it is not even a substitute there.
    UNAVAILABLE = "unavailable"


class Blocked(StrEnum):
    DISCOMFORT = "discomfort"
    TRAINED_RECENTLY = "trained_recently"
    # In the last workouts so often that it would exceed the variety limit, and replaceable by an own
    # or a basic exercise.
    REPEATED = "repeated"


@dataclass(frozen=True, slots=True, kw_only=True)
class Candidate:
    exercise: CatalogExercise
    # The comparison group proposed: the most recently trained one, or the catalog's defaults.
    key: ComparisonKey
    source: Source
    # Whether the proposal may choose it. A basic exercise without history only fills a main region
    # that the history has no available compound exercise for, and the rest of the catalog only one
    # that the gym has no own or basic exercise for. Elsewhere they are offered as substitutes.
    eligible: bool
    # Whether the exercise was logged in the history window, and in how many recent workouts.
    in_history: bool
    # Logged, but only on devices that the chosen gym does not have.
    logged_elsewhere: bool
    recent_workouts: int
    credits: tuple[tuple[str, float], ...]
    primary: tuple[str, ...]
    main_region: str
    area: Area
    # Untrained primary regions that this exercise would start again.
    starts: tuple[str, ...]
    sets: int
    rep_low: int
    rep_high: int
    target_rir: Decimal
    # From the V0.3 target; None without one (and for bodyweight loads).
    target_reps: int | None
    load_kg: Decimal | None
    # The V0.3 result for the group, also when it has no target yet. None without history.
    recommendation: Recommendation | None
    blocked: Blocked | None = None

    @property
    def exercise_id(self) -> str:
        return self.exercise.exercise_id

    @property
    def has_target(self) -> bool:
        return self.recommendation is not None and self.recommendation.target is not None

    def trains(self, regions: Collection[str]) -> bool:
        """Whether this is direct work for these regions, as a place of the skeleton asks for.

        An exercise for legs and glutes counts with every primary region there, and only there: a
        deadlift fills no place for the back.
        """
        if self.area.any_primary:
            return any(slug in self.area.regions and slug in regions for slug in self.primary)
        return self.main_region in regions


def _default_key(exercise: CatalogExercise) -> ComparisonKey:
    return ComparisonKey(
        exercise_id=exercise.exercise_id,
        equipment_id=None,
        loading_convention=exercise.loading_convention,
        execution=exercise.execution,
    )


def _usable_groups(
    groups: Mapping[ComparisonKey, list[SetObservation]], gym: Gym | None
) -> list[ComparisonKey]:
    """Groups that can be trained at the gym: on its devices if any, else those without a device."""
    if gym is None:
        return list(groups)
    here = [key for key in groups if key.equipment_id in gym.equipment_ids]
    return here or [key for key in groups if key.equipment_id is None]


def _discomfort_hold(own: Sequence[SetObservation], as_of: date, config: PlanConfig) -> bool:
    """The exercise's last workout reported discomfort at the V0.3 hold level, recently."""
    if not own:
        return False
    last = max((item.performed_on, item.workout_id) for item in own)
    if (as_of - last[0]).days > config.discomfort_days:
        return False
    return any(
        item.discomfort is not None and item.discomfort >= config.discomfort_from
        for item in own
        if (item.performed_on, item.workout_id) == last
    )


def build_candidates(
    observations: Iterable[SetObservation],
    counted: Sequence[SetObservation],
    catalog: Sequence[CatalogExercise],
    states: Mapping[str, RegionState],
    *,
    as_of: date,
    size: WorkoutSize,
    regions: RegionMap,
    gym: Gym | None = None,
    rejections: Mapping[str, date] | None = None,
    devices: Mapping[str, DeviceProfile] | None = None,
    user_ranges: Mapping[str, tuple[int, int]] | None = None,
    saved_ranges: Mapping[ComparisonKey, Sequence[SavedRange]] | None = None,
    body_mass: BodyMassSeries = NO_BODY_MASS,
    progression: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG,
    strength: ModelConfig = DEFAULT_MODEL,
    named: Collection[str] = (),
) -> tuple[Candidate, ...]:
    """Every active exercise with credited muscles, ordered by ID, blocked and outside ones too.

    An own plan can have ``named`` an exercise whose muscles are not known. It has no main region.
    """
    config = regions.config
    devices, user_ranges = devices or {}, user_ranges or {}
    saved_ranges = saved_ranges or {}
    history: dict[str, dict[ComparisonKey, list[SetObservation]]] = defaultdict(dict)
    for item in observations:
        if item.performed_on <= as_of:
            history[item.key.exercise_id].setdefault(item.key, []).append(item)
    recent = {
        item.key.exercise_id
        for item in counted
        if (as_of - item.performed_on).days < config.history_days
    }
    regular: dict[str, set[str]] = defaultdict(set)
    for item in counted:
        if (as_of - item.performed_on).days < config.regular_days:
            regular[item.key.exercise_id].add(item.workout_id)
    basic = frozenset(config.basic_exercises)
    usable_groups = {
        entry.exercise_id: _usable_groups(history.get(entry.exercise_id, {}), gym)
        for entry in catalog
    }
    sources = {
        entry.exercise_id: _source(entry, usable_groups[entry.exercise_id], recent, basic, gym)
        for entry in catalog
    }
    main_regions = {
        entry.exercise_id: primary[0]
        for entry in catalog
        if (primary := regions.primary(entry.muscles))
    }
    covered = {
        main_regions[entry.exercise_id]
        for entry in catalog
        if sources[entry.exercise_id] == Source.HISTORY
        and entry.mechanics == Mechanics.COMPOUND
        and entry.exercise_id in main_regions
    }
    # Regions whose own and basic exercises all need equipment that the gym does not have. Only
    # there does the rest of the catalog join the choice.
    preferred = {name for name in main_regions if name in recent or name in basic}
    missing = {main_regions[name] for name in preferred} - {
        main_regions[name] for name in preferred if sources[name] != Source.UNAVAILABLE
    }
    found = []
    for exercise in sorted(catalog, key=lambda entry: entry.exercise_id):
        primary = regions.primary(exercise.muscles)
        if not primary and exercise.exercise_id not in named:
            continue
        groups = history.get(exercise.exercise_id, {})
        usable = usable_groups[exercise.exercise_id]
        source = sources[exercise.exercise_id]
        key, recommendation = _default_key(exercise), None
        if usable:
            key = max(
                sorted(usable, key=key_order),
                key=lambda entry: max(item.performed_on for item in groups[entry]),
            )
            recommendation = recommend_next(
                key,
                groups[key],
                as_of=as_of,
                rep_range=resolve_rep_range(exercise.exercise_id, user_ranges, progression),
                exercise=ExerciseProfile(
                    equipment_type=exercise.equipment_type, mechanics=exercise.mechanics
                ),
                device=devices.get(key.equipment_id) if key.equipment_id else None,
                saved_ranges=saved_ranges.get(key, ()),
                body_mass=body_mass,
                config=progression,
                strength=strength,
            )
        own = [item for sets in groups.values() for item in sets]
        main = primary[0] if primary else NO_REGION
        last_direct = states[main].last_direct if primary else None
        blocked = None
        if _discomfort_hold(own, as_of, config):
            blocked = Blocked.DISCOMFORT
        elif last_direct is not None and (as_of - last_direct).days < config.min_days_between:
            blocked = Blocked.TRAINED_RECENTLY
        found.append(
            make_candidate(
                exercise,
                key,
                recommendation,
                source=source,
                eligible=source == Source.HISTORY
                or (source == Source.BASIC and main not in covered)
                or (source == Source.OUTSIDE and main in missing),
                in_history=exercise.exercise_id in recent,
                logged_elsewhere=bool(groups) and not usable,
                recent_workouts=len(regular.get(exercise.exercise_id, ())),
                blocked=blocked,
                starts=tuple(slug for slug in primary if states[slug].untrained),
                primary=primary,
                size=size,
                regions=regions,
                rep_range=resolve_rep_range(exercise.exercise_id, user_ranges, progression).bounds,
                usual_rir=progression.target_rir,
            )
        )
    rejected = {
        name for name, day in (rejections or {}).items() if rejection_share(day, as_of, config) > 0
    }
    return _avoid(_vary(found, _repeated(counted, config)), rejected)


def rejection_share(rejected: date, as_of: date, config: PlanConfig) -> float:
    """What is left of a rejection: 1 on its day, falling to 0 after ``rejection_days``."""
    age = max(0, (as_of - rejected).days)
    return max(0.0, 1 - age / config.rejection_days)


def _repeated(counted: Sequence[SetObservation], config: PlanConfig) -> frozenset[str]:
    """Exercises that one more workout would put above the variety limit."""
    if config.variety_max == config.variety_window:
        return frozenset()
    workouts = sorted({(item.performed_on, item.workout_id) for item in counted})
    last = set(workouts[-(config.variety_window - 1) :])
    seen = {
        (item.key.exercise_id, item.workout_id)
        for item in counted
        if (item.performed_on, item.workout_id) in last
    }
    times = Counter(exercise for exercise, _ in seen)
    return frozenset(name for name, count in times.items() if count >= config.variety_max)


def _vary(found: Sequence[Candidate], repeated: Collection[str]) -> tuple[Candidate, ...]:
    """Rest a repeated exercise when an own or a basic one can stand in for it (DECISIONS 103).

    One from the rest of the catalog stays a substitute.
    """
    rested, opened = set(), set()
    for item in found:
        if item.exercise_id in repeated and item.eligible and item.blocked is None:
            others = [
                other
                for other in _alternatives(item, found, without=repeated)
                if other.source in (Source.HISTORY, Source.BASIC)
            ]
            if others:
                rested.add(item.exercise_id)
                opened |= _opened(others)
    return tuple(
        replace(
            item,
            eligible=item.eligible or item.exercise_id in opened,
            blocked=Blocked.REPEATED if item.exercise_id in rested else item.blocked,
        )
        for item in found
    )


def _avoid(found: Sequence[Candidate], rejected: Collection[str]) -> tuple[Candidate, ...]:
    """Bring in alternatives for a rejected exercise when the choice has none (DECISIONS 072).

    The rejected exercise stays a candidate with its penalty, so a rejection is never a ban.
    """
    opened = set()
    for item in found:
        if item.exercise_id in rejected and item.eligible and item.blocked is None:
            opened |= _opened(_alternatives(item, found, without=rejected))
    return tuple(
        replace(item, eligible=item.eligible or item.exercise_id in opened) for item in found
    )


def _alternatives(
    item: Candidate, found: Sequence[Candidate], *, without: Collection[str]
) -> list[Candidate]:
    """Available exercises of the same area that train this one's main region directly."""
    return [
        other
        for other in found
        if other.blocked is None
        and other.exercise_id not in without
        and other.source != Source.UNAVAILABLE
        and other.area.slug == item.area.slug
        and item.main_region in other.primary
    ]


def _opened(others: Sequence[Candidate]) -> set[str]:
    """What joins the choice: nothing if one can be chosen already, else basic ones, else all."""
    if any(other.eligible for other in others):
        return set()
    basic = [other for other in others if other.source == Source.BASIC]
    return {other.exercise_id for other in basic or others}


def _source(
    exercise: CatalogExercise,
    usable: Sequence[ComparisonKey],
    recent: Collection[str],
    basic: Collection[str],
    gym: Gym | None,
) -> Source:
    if gym is not None and exercise.equipment_type not in gym.equipment_types:
        # Equipment registered at the gym is there, whatever the list says.
        if not any(key.equipment_id in gym.equipment_ids for key in usable):
            return Source.UNAVAILABLE
    if exercise.exercise_id in recent:
        return Source.HISTORY
    return Source.BASIC if exercise.exercise_id in basic else Source.OUTSIDE


def make_candidate(
    exercise: CatalogExercise,
    key: ComparisonKey,
    recommendation: Recommendation | None,
    *,
    source: Source,
    eligible: bool,
    in_history: bool,
    logged_elsewhere: bool,
    recent_workouts: int,
    blocked: Blocked | None,
    starts: tuple[str, ...],
    primary: tuple[str, ...],
    size: WorkoutSize,
    regions: RegionMap,
    rep_range: tuple[int, int],
    usual_rir: Decimal,
) -> Candidate:
    config = regions.config
    target = recommendation.target if recommendation is not None else None
    sets, rir, load = size.sets, usual_rir, target.load_kg if target else None
    if target is not None and recommendation is not None:
        rir = target.target_rir
        if recommendation.action in FEWER_SETS:
            sets = min(sets, target.sets)
    if starts:
        sets, rir = min(sets, config.start_sets), Decimal(config.start_rir)
        last = recommendation.last_session if recommendation is not None else None
        # A region that starts again never gets more load than its last session.
        if (
            load is not None
            and last is not None
            and last.working_load is not None
            and recommendation is not None
            and recommendation.scale is not None
            and is_harder(recommendation.scale, load, last.working_load)
        ):
            load = last.working_load
    return Candidate(
        exercise=exercise,
        key=key,
        source=source,
        eligible=eligible,
        in_history=in_history,
        logged_elsewhere=logged_elsewhere,
        recent_workouts=recent_workouts,
        credits=regions.credits(exercise.muscles),
        primary=primary,
        main_region=primary[0] if primary else NO_REGION,
        area=regions.area(primary) if primary else NO_AREA,
        starts=starts,
        sets=sets,
        rep_low=rep_range[0],
        rep_high=rep_range[1],
        target_rir=rir,
        target_reps=target.target_reps if target else None,
        load_kg=load,
        recommendation=recommendation,
        blocked=blocked,
    )
