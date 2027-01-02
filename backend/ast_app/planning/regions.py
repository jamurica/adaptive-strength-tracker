"""How much each region was trained, against the owner's own amount of training.

A region's weekly target is its share of the priority weights, applied to the sets the owner
usually does. It is a way to compare regions, not a recommended volume.
"""

import math
import statistics
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta

from ast_app.analytics.observations import SetObservation
from ast_app.analytics.volume import MuscleAssignments, MuscleShare, volume_exclusion
from ast_app.domain import MuscleRole
from ast_app.planning.config import Area, PlanConfig


def half_up(value: float) -> int:
    return math.floor(value + 0.5)


def counted_sets(observations: Iterable[SetObservation], as_of: date) -> list[SetObservation]:
    """Sets that count toward volume (DECISIONS 034), up to the reference date."""
    return [
        item
        for item in observations
        if item.performed_on <= as_of and volume_exclusion(item) is None
    ]


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkoutSize:
    """Exercises and sets of a proposal, and the owner's usual frequency."""

    exercises: int
    sets: int
    sessions_per_week: float
    # Median days between the training dates behind the medians; None when the defaults apply.
    median_gap_days: float | None = None
    # Workouts behind the medians; 0 when the defaults apply.
    workouts: int = 0

    @property
    def weekly_sets(self) -> float:
        return self.sessions_per_week * self.exercises * self.sets


def _frequency(gaps: Sequence[int], config: PlanConfig) -> float:
    """Training days per week from the mean gap.

    The median gap would ignore the rest days of somebody who trains on consecutive days.
    """
    if not gaps:
        return config.default_sessions_per_week
    return 7 / statistics.mean(min(gap, config.frequency_gap_cap) for gap in gaps)


def typical_size(counted: Sequence[SetObservation], config: PlanConfig) -> WorkoutSize:
    """Medians of the last workouts, rounded half up (decision 12).

    Workouts of lighter weeks say nothing about the usual size, only about the frequency.
    """
    by_workout: dict[tuple[date, str], dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for item in counted:
        by_workout[item.performed_on, item.workout_id][item.key.exercise_id] += 1
    lighter = {(item.performed_on, item.workout_id) for item in counted if item.lighter}
    recent = sorted(by_workout.keys() - lighter)[-config.typical_workouts :]
    if len(recent) < config.min_typical_workouts:
        return WorkoutSize(
            exercises=config.default_exercises,
            sets=config.default_sets,
            sessions_per_week=config.default_sessions_per_week,
        )
    days = sorted({day for day, _ in sorted(by_workout)[-config.typical_workouts :]})
    gaps = [(later - earlier).days for earlier, later in zip(days, days[1:], strict=False)]
    gap = float(statistics.median(gaps)) if gaps else None
    return WorkoutSize(
        exercises=max(1, half_up(statistics.median(len(by_workout[key]) for key in recent))),
        # More sets than one region may get in a workout would leave no exercise to propose.
        sets=min(
            max(1, math.floor(config.max_region_sets)),
            half_up(statistics.median(n for key in recent for n in by_workout[key].values())),
        ),
        sessions_per_week=_frequency(gaps, config),
        median_gap_days=gap,
        workouts=len(recent),
    )


@dataclass(frozen=True, slots=True)
class RegionMap:
    """The regions of the muscle map as the planner reads them."""

    config: PlanConfig
    slugs: tuple[str, ...] = field(init=False)
    weights: Mapping[str, float] = field(init=False)
    by_muscle: Mapping[str, str] = field(init=False)
    area_by_region: Mapping[str, Area] = field(init=False)

    def __post_init__(self) -> None:
        config = self.config
        put = object.__setattr__
        put(self, "slugs", tuple(region.slug for region in config.regions))
        put(self, "weights", dict(config.region_weights))
        put(
            self,
            "by_muscle",
            {
                muscle: region.slug
                for region in config.regions
                for muscle in region.muscles
                if muscle not in config.uncredited_muscles
            },
        )
        put(
            self,
            "area_by_region",
            {slug: area for area in config.areas for slug in area.regions},
        )

    def known(self, shares: Iterable[MuscleShare]) -> tuple[MuscleShare, ...]:
        """Without the muscles of regions that have no share in the proposals."""
        muscles = {muscle for region in self.config.regions for muscle in region.muscles}
        return tuple(share for share in shares if share.muscle in muscles)

    def credits(self, shares: Iterable[MuscleShare]) -> tuple[tuple[str, float], ...]:
        """What one set adds to each region: the largest weight among its muscles there."""
        found: dict[str, float] = {}
        for share in shares:
            slug = self.by_muscle.get(share.muscle)
            if slug is not None:
                found[slug] = max(found.get(slug, 0.0), float(share.weight))
        return tuple((slug, found[slug]) for slug in self.slugs if slug in found)

    def primary(self, shares: Iterable[MuscleShare]) -> tuple[str, ...]:
        """Regions of the primary muscles, in the order of the assignments."""
        found = dict.fromkeys(
            self.by_muscle[share.muscle]
            for share in shares
            if share.role == MuscleRole.PRIMARY and share.muscle in self.by_muscle
        )
        return tuple(found)

    def area(self, primary: Sequence[str]) -> Area:
        """The area whose limit an exercise uses: legs and glutes first, else its main region's."""
        for area in self.config.areas:
            if area.any_primary and any(slug in area.regions for slug in primary):
                return area
        return self.area_by_region[primary[0]]


@dataclass(frozen=True, slots=True, kw_only=True)
class RegionState:
    slug: str
    weight: float
    # Weighted sets per week that the region would get if the owner's sets followed the weights.
    weekly_target: float
    long_sets: float
    short_sets: float
    weeks: float
    # Last day with any credit, and with a set of an exercise where the region is primary.
    last_trained: date | None
    last_direct: date | None
    # Last day with a set of an exercise whose first primary muscle is here.
    last_main: date | None
    days_since: int | None
    # No credit for more than ``untrained_days``, or ever.
    untrained: bool
    # Exposure before the workout (``falloff`` at the target), and what one credited set adds.
    exposure: float
    exposure_per_set: float

    @property
    def weekly_sets(self) -> float:
        return self.long_sets / self.weeks

    @property
    def need(self) -> float:
        """Value of the next credited set: 1 x weight when untrained, falling with exposure."""
        return self.weight * math.exp(-self.exposure)

    def value(self, sets: float) -> float:
        """Value of this many credited sets in one workout, each worth a little less."""
        if self.exposure_per_set == 0:
            return 0.0
        return self.need * -math.expm1(-self.exposure_per_set * sets) / self.exposure_per_set


def region_states(
    counted: Iterable[SetObservation],
    assignments: MuscleAssignments,
    *,
    as_of: date,
    size: WorkoutSize,
    regions: RegionMap,
) -> dict[str, RegionState]:
    config = regions.config
    long_from = as_of - timedelta(days=config.long_days - 1)
    short_from = as_of - timedelta(days=config.short_days - 1)
    long_sets: dict[str, float] = defaultdict(float)
    short_sets: dict[str, float] = defaultdict(float)
    trained: dict[str, date] = {}
    direct: dict[str, date] = {}
    main: dict[str, date] = {}
    last_days: dict[str, date] = {}
    credited: dict[str, tuple[tuple[str, float], ...]] = {}
    for item in counted:
        exercise, day = item.key.exercise_id, item.performed_on
        last_days[exercise] = max(last_days.get(exercise, day), day)
        if day < long_from and day < short_from:
            continue
        if exercise not in credited:
            credited[exercise] = regions.credits(assignments.get(exercise, ()))
        for slug, weight in credited[exercise]:
            if day >= long_from:
                long_sets[slug] += weight
            if day >= short_from:
                short_sets[slug] += weight
    for exercise, day in last_days.items():
        shares = assignments.get(exercise, ())
        primary = regions.primary(shares)
        for found, slugs in (
            (main, primary[:1]),
            (direct, primary),
            (trained, [slug for slug, _weight in regions.credits(shares)]),
        ):
            for slug in slugs:
                found[slug] = max(found.get(slug, day), day)
    long_weeks, short_weeks = config.long_days / 7, config.short_days / 7
    credits_per_week = size.weekly_sets * config.credits_per_set
    states = {}
    for slug in regions.slugs:
        weight = regions.weights[slug]
        target = credits_per_week * weight / config.total_weight
        per_set = exposure = 0.0
        if target > 0:
            long_unit = config.falloff * config.long_share / (target * long_weeks)
            short_unit = config.falloff * (1 - config.long_share) / (target * short_weeks)
            per_set = long_unit + short_unit
            exposure = long_unit * long_sets[slug] + short_unit * short_sets[slug]
        last = trained.get(slug)
        days = (as_of - last).days if last is not None else None
        states[slug] = RegionState(
            slug=slug,
            weight=weight,
            weekly_target=target,
            long_sets=long_sets[slug],
            short_sets=short_sets[slug],
            weeks=long_weeks,
            last_trained=last,
            last_direct=direct.get(slug),
            last_main=main.get(slug),
            days_since=days,
            untrained=days is None or days > config.untrained_days,
            exposure=exposure,
            exposure_per_set=per_set,
        )
    return states
