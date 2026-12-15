"""Versioned parameters for strength estimation and personal records.

Change ``version`` whenever a parameter or formula changes, so stored or exported results can be
traced to the rules that produced them.
"""

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum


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
