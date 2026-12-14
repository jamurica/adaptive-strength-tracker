"""Training volume per muscle and volume load per comparison key (rules ``ast-training-v1``).

Which sets count toward volume differs from records on purpose (DECISIONS 034):

- counted: sets of completed workouts (the caller supplies only those) with status ``completed``,
  or status ``failed`` with at least one completed repetition, because those repetitions were
  performed;
- not counted: warm-ups, sets of type ``failed_attempt``, planned sets and sets with no completed
  repetition;
- an unknown loading convention still counts toward set counts, which need no load, but never
  toward volume load.

Failed sets never enter records, session bests or estimates; ``set_exclusion`` still excludes them.

Direct sets of a muscle count the sets of exercises where it is primary. Weighted sets add the
stored assignment weight (1.0 primary and 0.5 secondary by default). The weights are heuristic
volume-accounting coefficients, not muscle activation, stimulus or hypertrophy (DECISIONS 016).
Volume load is comparable load × completed repetitions. It is reported per comparison key only:
loads of different exercises, equipment, conventions or executions are never added (DECISIONS 010).
"""

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from ast_app.analytics.model import DEFAULT_TRAINING_CONFIG, TrainingAnalyticsConfig
from ast_app.analytics.observations import (
    NO_BODY_MASS,
    BodyMassSeries,
    ComparisonKey,
    Exclusion,
    SetObservation,
    group_by_key,
    key_order,
    set_load,
)
from ast_app.analytics.records import EXCLUSION_ORDER
from ast_app.domain import MuscleRole, SetStatus, SetType

ZERO = Decimal(0)


def volume_exclusion(observation: SetObservation) -> Exclusion | None:
    """Return why a set does not count toward volume, or None when it counts."""
    if observation.set_type == SetType.WARM_UP:
        return Exclusion.WARM_UP
    if observation.set_type == SetType.FAILED_ATTEMPT:
        return Exclusion.FAILED_ATTEMPT
    if observation.status == SetStatus.FAILED:
        # A failed set counts with the repetitions completed before the failure.
        return Exclusion.FAILED_ATTEMPT if observation.repetitions < 1 else None
    if observation.status != SetStatus.COMPLETED or observation.repetitions < 1:
        return Exclusion.NOT_COMPLETED
    return None


@dataclass(frozen=True, slots=True)
class MuscleShare:
    """One muscle assignment of an exercise, with its heuristic accounting weight."""

    muscle: str
    role: MuscleRole
    weight: Decimal

    def __post_init__(self) -> None:
        if not ZERO < self.weight <= 1:
            raise ValueError("A muscle weight must be greater than 0 and at most 1.")


type MuscleAssignments = Mapping[str, Sequence[MuscleShare]]


@dataclass(frozen=True, slots=True, kw_only=True)
class VolumeSet:
    """A set that counts toward volume, with its comparable load when one exists."""

    observation: SetObservation
    load_kg: Decimal | None

    @property
    def volume_kg(self) -> Decimal | None:
        if self.load_kg is None:
            return None
        return self.load_kg * self.observation.repetitions


def volume_sets(
    observations: Iterable[SetObservation], body_mass: BodyMassSeries
) -> tuple[list[VolumeSet], Counter[Exclusion]]:
    """The sets that count toward volume, and how many sets were not counted, by reason."""
    counted: list[VolumeSet] = []
    excluded: Counter[Exclusion] = Counter()
    for observation in observations:
        reason = volume_exclusion(observation)
        if reason is not None:
            excluded[reason] += 1
            continue
        counted.append(
            VolumeSet(observation=observation, load_kg=set_load(observation, body_mass).load_kg)
        )
    return counted, excluded


@dataclass(frozen=True, slots=True, kw_only=True)
class MuscleTotals:
    direct_sets: int = 0
    weighted_sets: Decimal = ZERO
    # Workouts with at least one counted set assigned to the muscle, in any role.
    sessions: int = 0


@dataclass(frozen=True, slots=True, kw_only=True)
class LoadTotals:
    sets: int = 0
    sessions: int = 0
    sets_without_load: int = 0
    # None when any counted set lacks a positive comparable load, rather than understating it.
    volume_load_kg: Decimal | None = ZERO


@dataclass(slots=True)
class _MuscleTally:
    direct_sets: int = 0
    weighted_sets: Decimal = ZERO
    workouts: set[str] = field(default_factory=set)

    def freeze(self) -> MuscleTotals:
        return MuscleTotals(
            direct_sets=self.direct_sets,
            weighted_sets=self.weighted_sets,
            sessions=len(self.workouts),
        )


@dataclass(slots=True)
class _LoadTally:
    sets: int = 0
    without_load: int = 0
    volume: Decimal = ZERO
    workouts: set[str] = field(default_factory=set)

    def freeze(self) -> LoadTotals:
        return LoadTotals(
            sets=self.sets,
            sessions=len(self.workouts),
            sets_without_load=self.without_load,
            volume_load_kg=self.volume if self.without_load == 0 else None,
        )


class VolumeTally:
    """Accumulates counted sets per muscle, per comparison key and overall."""

    def __init__(self, muscles: Sequence[str]) -> None:
        self.muscles = {muscle: _MuscleTally() for muscle in muscles}
        self.groups: dict[ComparisonKey, _LoadTally] = {}
        self.sets = 0
        self.workouts: set[str] = set()
        self.unassigned_sets = 0
        self.unassigned_exercises: set[str] = set()

    def add(self, item: VolumeSet, shares: Sequence[MuscleShare]) -> None:
        observation = item.observation
        self.sets += 1
        self.workouts.add(observation.workout_id)
        group = self.groups.setdefault(observation.key, _LoadTally())
        group.sets += 1
        group.workouts.add(observation.workout_id)
        volume = item.volume_kg
        if volume is None:
            group.without_load += 1
        else:
            group.volume += volume
        if not shares:
            self.unassigned_sets += 1
            self.unassigned_exercises.add(observation.key.exercise_id)
        for share in shares:
            muscle = self.muscles.get(share.muscle)
            if muscle is None:
                raise ValueError(f"Unknown muscle {share.muscle!r} in an assignment.")
            if share.role == MuscleRole.PRIMARY:
                muscle.direct_sets += 1
            muscle.weighted_sets += share.weight
            muscle.workouts.add(observation.workout_id)

    def muscle_totals(self, muscle: str) -> MuscleTotals:
        return self.muscles[muscle].freeze()

    def load_totals(self, key: ComparisonKey) -> LoadTotals:
        tally = self.groups.get(key)
        return tally.freeze() if tally is not None else LoadTotals()


def tally_volume(
    sets: Iterable[VolumeSet], assignments: MuscleAssignments, muscles: Sequence[str]
) -> VolumeTally:
    tally = VolumeTally(muscles)
    for item in sets:
        tally.add(item, assignments.get(item.observation.key.exercise_id, ()))
    return tally


def counted_in_range(
    observations: Iterable[SetObservation],
    *,
    start: date,
    end: date,
    body_mass: BodyMassSeries,
) -> tuple[list[VolumeSet], Counter[Exclusion]]:
    """Volume sets dated from start to end, in a stable order, and the excluded counts."""
    counted: list[VolumeSet] = []
    excluded: Counter[Exclusion] = Counter()
    for ordered in group_by_key(observations, start=start, end=end).values():
        sets, reasons = volume_sets(ordered, body_mass)
        counted.extend(sets)
        excluded.update(reasons)
    return counted, excluded


def excluded_counts(excluded: Counter[Exclusion]) -> tuple[tuple[Exclusion, int], ...]:
    return tuple(sorted(excluded.items(), key=lambda item: EXCLUSION_ORDER[item[0]]))


@dataclass(frozen=True, slots=True, kw_only=True)
class TrainingWeek:
    start: date
    end: date
    # False for the week containing as_of when as_of is before its Sunday.
    complete: bool


def training_weeks(as_of: date, weeks: int) -> tuple[TrainingWeek, ...]:
    """Monday-start weeks, oldest first, ending with the week that contains as_of."""
    last = as_of - timedelta(days=as_of.weekday())
    starts = [last - timedelta(weeks=offset) for offset in range(weeks - 1, -1, -1)]
    return tuple(
        TrainingWeek(
            start=start,
            end=start + timedelta(days=6),
            complete=start + timedelta(days=6) <= as_of,
        )
        for start in starts
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class MuscleWeeks:
    muscle: str
    weeks: tuple[MuscleTotals, ...]
    total: MuscleTotals


@dataclass(frozen=True, slots=True, kw_only=True)
class GroupLoadWeeks:
    key: ComparisonKey
    weeks: tuple[LoadTotals, ...]
    total: LoadTotals


@dataclass(frozen=True, slots=True, kw_only=True)
class MuscleVolume:
    as_of: date
    config: TrainingAnalyticsConfig
    weeks: tuple[TrainingWeek, ...]
    # Every muscle of the supplied vocabulary, in its order, including muscles with no sets.
    muscles: tuple[MuscleWeeks, ...]
    # Counted sets of exercises with no muscle assignment, per week.
    unassigned_sets: tuple[int, ...]
    unassigned_exercises: tuple[str, ...]
    # Comparison keys with at least one counted set in the covered weeks.
    groups: tuple[GroupLoadWeeks, ...]
    excluded: tuple[tuple[Exclusion, int], ...]


def weekly_muscle_volume(
    observations: Iterable[SetObservation],
    assignments: MuscleAssignments,
    *,
    muscles: Sequence[str],
    as_of: date,
    weeks: int,
    body_mass: BodyMassSeries = NO_BODY_MASS,
    config: TrainingAnalyticsConfig = DEFAULT_TRAINING_CONFIG,
) -> MuscleVolume:
    """Direct sets, weighted sets and volume load per Monday-start week up to as_of.

    Sets dated after as_of are ignored, so the last week can be incomplete.
    """
    if not 1 <= weeks <= config.max_weeks:
        raise ValueError(f"Weekly volume covers 1 to {config.max_weeks} weeks.")
    calendar = training_weeks(as_of, weeks)
    counted, excluded = counted_in_range(
        observations, start=calendar[0].start, end=as_of, body_mass=body_mass
    )
    per_week: list[list[VolumeSet]] = [[] for _ in calendar]
    for item in counted:
        per_week[(item.observation.performed_on - calendar[0].start).days // 7].append(item)
    tallies = [tally_volume(items, assignments, muscles) for items in per_week]
    overall = tally_volume(counted, assignments, muscles)
    keys = sorted(overall.groups, key=key_order)
    return MuscleVolume(
        as_of=as_of,
        config=config,
        weeks=calendar,
        muscles=tuple(
            MuscleWeeks(
                muscle=muscle,
                weeks=tuple(tally.muscle_totals(muscle) for tally in tallies),
                total=overall.muscle_totals(muscle),
            )
            for muscle in muscles
        ),
        unassigned_sets=tuple(tally.unassigned_sets for tally in tallies),
        unassigned_exercises=tuple(sorted(overall.unassigned_exercises)),
        groups=tuple(
            GroupLoadWeeks(
                key=key,
                weeks=tuple(tally.load_totals(key) for tally in tallies),
                total=overall.load_totals(key),
            )
            for key in keys
        ),
        excluded=excluded_counts(excluded),
    )
