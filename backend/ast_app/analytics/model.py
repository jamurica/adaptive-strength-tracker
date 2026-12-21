"""Versioned parameters for strength estimation, training analytics and the muscle map.

Change ``version`` whenever a parameter or formula changes, so stored or exported results can be
traced to the rules that produced them.
"""

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from ast_app.domain import MuscleView


class Confidence(StrEnum):
    NORMAL = "normal"
    LOW = "low"


@dataclass(frozen=True, slots=True, kw_only=True)
class ModelConfig:
    version: str = "ast-strength-v1"
    formulas: tuple[str, ...] = ("epley", "brzycki")
    ensemble: str = "mean"
    # Effective repetitions up to this value give normal-confidence estimates.
    normal_max_effective_reps: Decimal = Decimal(10)
    # Above the normal range and up to this value, estimates are low confidence. Beyond it, none.
    low_confidence_max_effective_reps: Decimal = Decimal(15)
    # Body-mass matching: latest measurement on or before the training date, at most this old.
    body_mass_max_age_days: int = 30

    def __post_init__(self) -> None:
        if (
            not Decimal(1)
            <= self.normal_max_effective_reps
            <= self.low_confidence_max_effective_reps
        ):
            raise ValueError("Effective repetition limits must satisfy 1 <= normal <= low.")
        # Brzycki divides by 37 - n, which must stay positive.
        if self.low_confidence_max_effective_reps >= 37:
            raise ValueError("Effective repetitions must stay below 37 for Brzycki.")
        if self.body_mass_max_age_days < 0:
            raise ValueError("The body-mass age limit cannot be negative.")


DEFAULT_MODEL = ModelConfig()


@dataclass(frozen=True, slots=True, kw_only=True)
class TrainingAnalyticsConfig:
    """Versioned rules for session bests, muscle volume and period comparison.

    Strength estimates inside these views still follow ``ModelConfig``. Change ``version`` when a
    counting rule or limit here changes.
    """

    # v2 (DECISIONS 040): the session threshold applies only to bests; totals always compare.
    version: str = "ast-training-v2"
    # A difference between the highest session bests of two periods is reported only when each
    # period has at least this many sessions with that best. Otherwise it is "insufficient data".
    # Counts, sums and per-week rates have no threshold.
    min_sessions_for_bests: int = 2
    min_period_days: int = 7
    max_period_days: int = 366
    # Weekly muscle volume covers at most this many Monday-start weeks.
    max_weeks: int = 52
    # Dashboard overview: the last N days against the N days before them, the muscles with the
    # most weighted sets, and the most recently trained comparison keys within a look-back.
    overview_days: int = 28
    overview_top_muscles: int = 5
    overview_recent_groups: int = 3
    overview_recent_days: int = 365

    def __post_init__(self) -> None:
        if self.min_sessions_for_bests < 1:
            raise ValueError("Comparing bests needs at least one session per period.")
        if not 1 <= self.min_period_days <= self.max_period_days:
            raise ValueError("Period limits must satisfy 1 <= minimum <= maximum.")
        if self.max_weeks < 1:
            raise ValueError("Weekly volume needs at least one week.")
        if not self.min_period_days <= self.overview_days <= self.max_period_days:
            raise ValueError("The overview period must respect the period limits.")
        if min(self.overview_top_muscles, self.overview_recent_groups) < 0:
            raise ValueError("Overview list lengths cannot be negative.")
        if self.overview_recent_days < 1:
            raise ValueError("The overview look-back needs at least one day.")


DEFAULT_TRAINING_CONFIG = TrainingAnalyticsConfig()


@dataclass(frozen=True, slots=True, kw_only=True)
class BodyRegion:
    """A part of the muscle map: one or more vocabulary muscles, drawn on one or both views."""

    slug: str
    muscles: tuple[str, ...]
    views: tuple[MuscleView, ...]


FRONT, BACK = MuscleView.FRONT, MuscleView.BACK

# The only mapping of muscles to regions. Every vocabulary muscle belongs to exactly one region. The
# vocabulary has no obliques, so the map has no region for them (DECISIONS 042).
BODY_REGIONS = (
    BodyRegion(slug="chest", muscles=("pectorals",), views=(FRONT,)),
    BodyRegion(
        slug="shoulders",
        muscles=("anterior_deltoids", "lateral_deltoids", "posterior_deltoids", "rotator_cuff"),
        views=(FRONT, BACK),
    ),
    BodyRegion(slug="biceps", muscles=("biceps",), views=(FRONT,)),
    BodyRegion(slug="triceps", muscles=("triceps",), views=(BACK,)),
    BodyRegion(slug="forearms", muscles=("forearms",), views=(FRONT, BACK)),
    BodyRegion(slug="abdominals", muscles=("abdominals",), views=(FRONT,)),
    BodyRegion(slug="lats", muscles=("lats",), views=(BACK,)),
    BodyRegion(slug="upper_back", muscles=("upper_back",), views=(BACK,)),
    BodyRegion(slug="traps_neck", muscles=("trapezius", "neck"), views=(FRONT, BACK)),
    BodyRegion(slug="lower_back", muscles=("spinal_erectors",), views=(BACK,)),
    BodyRegion(slug="glutes", muscles=("glutes", "abductors"), views=(BACK,)),
    BodyRegion(slug="quadriceps", muscles=("quadriceps", "hip_flexors"), views=(FRONT,)),
    BodyRegion(slug="hamstrings", muscles=("hamstrings",), views=(BACK,)),
    BodyRegion(slug="adductors", muscles=("adductors",), views=(FRONT,)),
    BodyRegion(slug="calves", muscles=("calves",), views=(BACK,)),
)


# Responses show weighted sets per week to this step, and a map level follows the value as shown.
MAP_VALUE_STEP = Decimal("0.01")


@dataclass(frozen=True, slots=True, kw_only=True)
class MuscleMapConfig:
    """Versioned regions, color thresholds and effort limit of the muscle map.

    The thresholds are weighted sets per week: none at 0, low below ``moderate_from``, moderate up to
    and including ``high_above``, high beyond it. They are compared with the value rounded to
    ``MAP_VALUE_STEP``, as it is shown, so they have at most two decimal places. They can be
    overridden in the settings, so every response repeats the values used. Change ``version`` when a
    default or the mapping changes.
    """

    version: str = "ast-muscle-map-v1"
    regions: tuple[BodyRegion, ...] = BODY_REGIONS
    moderate_from: Decimal = Decimal(10)
    high_above: Decimal = Decimal(20)
    # Sets are split into RIR at most this value, above it and not recorded. No effect on levels.
    effort_rir_limit: Decimal = Decimal(4)

    def __post_init__(self) -> None:
        if not 0 < self.moderate_from <= self.high_above:
            raise ValueError("Map thresholds must satisfy 0 < moderate_from <= high_above.")
        if any(value != value.quantize(MAP_VALUE_STEP) for value in self.thresholds):
            raise ValueError("Map thresholds can have at most two decimal places.")
        slugs = [region.slug for region in self.regions]
        if len(set(slugs)) != len(slugs):
            raise ValueError("Each map region must appear once.")
        muscles = [muscle for region in self.regions for muscle in region.muscles]
        if len(set(muscles)) != len(muscles):
            raise ValueError("A muscle can belong to only one map region.")

    @property
    def thresholds(self) -> tuple[Decimal, Decimal]:
        return self.moderate_from, self.high_above

    @property
    def region_by_muscle(self) -> dict[str, BodyRegion]:
        return {muscle: region for region in self.regions for muscle in region.muscles}


DEFAULT_MUSCLE_MAP_CONFIG = MuscleMapConfig()
