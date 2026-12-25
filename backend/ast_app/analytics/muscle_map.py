"""Weekly training volume per body region for the muscle map (rules ``ast-muscle-map-v2``).

Which sets count, and the assignment weights, are those of ``volume`` (DECISIONS 034 and 035). A
region groups one or more muscles. Each counted set adds to a region the largest weight among its
muscles there, never their sum, so one set never counts as more than one set and the thresholds mean
the same for a region with one muscle or with four (DECISIONS 042). For a region with one muscle the
value equals the muscle's weighted sets.

The level is a heuristic for the amount of logged volume. It does not measure overtraining, fatigue
or recovery. The effort split by RIR is reported next to it and never changes it.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

from ast_app.analytics.model import (
    DEFAULT_MUSCLE_MAP_CONFIG,
    MAP_VALUE_STEP,
    BodyRegion,
    MuscleMapConfig,
)
from ast_app.analytics.observations import NO_BODY_MASS, Exclusion, SetObservation
from ast_app.analytics.periods import Period
from ast_app.analytics.volume import (
    ZERO,
    MuscleAssignments,
    MuscleTotals,
    counted_in_range,
    excluded_counts,
    tally_volume,
)


class VolumeLevel(StrEnum):
    NONE = "none"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"


class MapPeriod(StrEnum):
    LAST_7_DAYS = "7"
    # Monday to the reference date. The week is in progress before its Sunday.
    CURRENT_WEEK = "week"
    LAST_28_DAYS = "28"


# Weeks that a total is divided by. The current week is never extrapolated, so it counts as one.
PERIOD_WEEKS = {
    MapPeriod.LAST_7_DAYS: 1,
    MapPeriod.CURRENT_WEEK: 1,
    MapPeriod.LAST_28_DAYS: 4,
}


def days_before(as_of: date, period: MapPeriod) -> int:
    """Days from the first day of the period to the reference date."""
    if period == MapPeriod.CURRENT_WEEK:
        return as_of.weekday()
    return 7 * PERIOD_WEEKS[period] - 1


def shown_value(weekly_sets: Decimal) -> Decimal:
    """Weighted sets per week as responses show them, rounded half up to 0.01."""
    return weekly_sets.quantize(MAP_VALUE_STEP, rounding=ROUND_HALF_UP)


def volume_level(weekly_sets: Decimal, config: MuscleMapConfig) -> VolumeLevel:
    """The level of a number of weighted sets per week, decided on the value as shown.

    So the shown number and the legend never disagree: 9.996 is shown as 10 and is moderate, and a
    value shown as 0 is none (DECISIONS 043).
    """
    shown = shown_value(weekly_sets)
    if shown <= 0:
        return VolumeLevel.NONE
    if shown < config.moderate_from:
        return VolumeLevel.LOW
    if shown <= config.high_above:
        return VolumeLevel.MODERATE
    return VolumeLevel.HIGH


@dataclass(frozen=True, slots=True, kw_only=True)
class EffortSplit:
    """Counted sets by recorded RIR. The three parts add up to the region's counted sets."""

    within_limit: int = 0
    above_limit: int = 0
    # A missing RIR is its own part and never counts as 0.
    not_recorded: int = 0


@dataclass(frozen=True, slots=True, kw_only=True)
class RegionExercise:
    """What one exercise adds to a region. The exercises' weighted sets add up to the region's."""

    exercise_id: str
    sets: int
    weighted_sets: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class RegionVolume:
    region: BodyRegion
    # Counted sets that train at least one muscle of the region, and their workouts.
    sets: int
    sessions: int
    weighted_sets: Decimal
    weighted_sets_per_week: Decimal
    level: VolumeLevel
    effort: EffortSplit
    # Aligned with region.muscles. These totals do not add up to the region's value.
    muscles: tuple[tuple[str, MuscleTotals], ...]
    # Largest contribution first.
    exercises: tuple[RegionExercise, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class MuscleMap:
    as_of: date
    kind: MapPeriod
    period: Period
    # False only for a current week before its Sunday.
    complete: bool
    config: MuscleMapConfig
    regions: tuple[RegionVolume, ...]
    unassigned_sets: int
    unassigned_exercises: tuple[str, ...]
    excluded: tuple[tuple[Exclusion, int], ...]


@dataclass(slots=True)
class _RegionTally:
    sets: int = 0
    weighted_sets: Decimal = ZERO
    within_limit: int = 0
    above_limit: int = 0
    not_recorded: int = 0
    workouts: set[str] = field(default_factory=set)
    exercises: dict[str, tuple[int, Decimal]] = field(default_factory=dict)

    def add(self, observation: SetObservation, weight: Decimal, config: MuscleMapConfig) -> None:
        self.sets += 1
        self.weighted_sets += weight
        self.workouts.add(observation.workout_id)
        if observation.rir is None:
            self.not_recorded += 1
        elif observation.rir <= config.effort_rir_limit:
            self.within_limit += 1
        else:
            self.above_limit += 1
        exercise = observation.key.exercise_id
        sets, weighted = self.exercises.get(exercise, (0, ZERO))
        self.exercises[exercise] = (sets + 1, weighted + weight)


def build_muscle_map(
    observations: Iterable[SetObservation],
    assignments: MuscleAssignments,
    *,
    muscles: Sequence[str],
    as_of: date,
    kind: MapPeriod = MapPeriod.LAST_7_DAYS,
    config: MuscleMapConfig = DEFAULT_MUSCLE_MAP_CONFIG,
) -> MuscleMap:
    """Weighted sets per week and body region for a period that ends on as_of.

    ``muscles`` is the stored vocabulary. It must match the muscles of the regions exactly, so a
    muscle added later cannot silently disappear from the map.
    """
    by_muscle = config.region_by_muscle
    if set(muscles) != set(by_muscle):
        unmatched = ", ".join(sorted(set(muscles) ^ set(by_muscle)))
        raise ValueError(f"Muscle vocabulary and map regions differ: {unmatched}.")
    period = Period(as_of - timedelta(days=days_before(as_of, kind)), as_of)
    # Set counts need no load, so no body mass is supplied.
    counted, excluded = counted_in_range(
        observations, start=period.start, end=period.end, body_mass=NO_BODY_MASS
    )
    totals = tally_volume(counted, assignments, muscles)
    tallies = {region.slug: _RegionTally() for region in config.regions}
    for item in counted:
        weights: dict[str, Decimal] = {}
        for share in assignments.get(item.observation.key.exercise_id, ()):
            slug = by_muscle[share.muscle].slug
            weights[slug] = max(weights.get(slug, ZERO), share.weight)
        for slug, weight in weights.items():
            tallies[slug].add(item.observation, weight, config)

    def freeze(region: BodyRegion) -> RegionVolume:
        tally = tallies[region.slug]
        per_week = tally.weighted_sets / PERIOD_WEEKS[kind]
        return RegionVolume(
            region=region,
            sets=tally.sets,
            sessions=len(tally.workouts),
            weighted_sets=tally.weighted_sets,
            weighted_sets_per_week=per_week,
            level=volume_level(per_week, config),
            effort=EffortSplit(
                within_limit=tally.within_limit,
                above_limit=tally.above_limit,
                not_recorded=tally.not_recorded,
            ),
            muscles=tuple((muscle, totals.muscle_totals(muscle)) for muscle in region.muscles),
            exercises=tuple(
                RegionExercise(exercise_id=exercise, sets=sets, weighted_sets=weighted)
                for exercise, (sets, weighted) in sorted(
                    tally.exercises.items(), key=lambda entry: (-entry[1][1], entry[0])
                )
            ),
        )

    return MuscleMap(
        as_of=as_of,
        kind=kind,
        period=period,
        complete=kind != MapPeriod.CURRENT_WEEK or as_of.weekday() == 6,
        config=config,
        regions=tuple(freeze(region) for region in config.regions),
        unassigned_sets=totals.unassigned_sets,
        unassigned_exercises=tuple(sorted(totals.unassigned_exercises)),
        excluded=excluded_counts(excluded),
    )
