"""Versioned parameters for strength estimation and personal records.

Change ``version`` whenever a parameter or formula changes, so stored or exported results can be
traced to the rules that produced them.
"""

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

RECORD_WINDOWS_DAYS = (30, 90, 365)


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
