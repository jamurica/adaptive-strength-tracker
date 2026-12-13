"""One-repetition-maximum estimates from a comparable load and effective repetitions.

Epley ``w × (1 + n/30)`` and Brzycki ``36w / (37 − n)``, both defined as exactly ``w`` at one
effective repetition. The ensemble is their mean. The difference between them is reported as model
divergence, which is a disagreement between two point estimates and not a confidence interval.

The override applies only at exactly n = 1, so Epley is discontinuous there: just above one
repetition it is already 31/30 of the load. A single with RIR 0.5 (n = 1.5) therefore gains more
than the next half repetition. Model ``ast-strength-v1`` keeps this (DECISIONS 029).
"""

from dataclasses import dataclass
from decimal import Decimal

from ast_app.analytics.model import Confidence, ModelConfig
from ast_app.analytics.observations import Exclusion, LoadBasis, SetLoad, SetObservation

ONE = Decimal(1)


def epley(load_kg: Decimal, effective_repetitions: Decimal) -> Decimal:
    if effective_repetitions == ONE:
        return load_kg
    return load_kg * (ONE + effective_repetitions / 30)


def brzycki(load_kg: Decimal, effective_repetitions: Decimal) -> Decimal:
    if effective_repetitions == ONE:
        return load_kg
    return load_kg * 36 / (37 - effective_repetitions)


@dataclass(frozen=True, slots=True, kw_only=True)
class E1RMEstimate:
    load_kg: Decimal
    effective_repetitions: Decimal
    epley_kg: Decimal
    brzycki_kg: Decimal
    ensemble_kg: Decimal
    confidence: Confidence

    @property
    def model_divergence_kg(self) -> Decimal:
        return abs(self.epley_kg - self.brzycki_kg)


def estimate_e1rm(
    load_kg: Decimal, effective_repetitions: Decimal, config: ModelConfig
) -> E1RMEstimate | None:
    """Return None outside 1..low_confidence_max effective repetitions or for a non-positive load."""
    if load_kg <= 0:
        return None
    if not ONE <= effective_repetitions <= config.low_confidence_max_effective_reps:
        return None
    first = epley(load_kg, effective_repetitions)
    second = brzycki(load_kg, effective_repetitions)
    confidence = (
        Confidence.NORMAL
        if effective_repetitions <= config.normal_max_effective_reps
        else Confidence.LOW
    )
    return E1RMEstimate(
        load_kg=load_kg,
        effective_repetitions=effective_repetitions,
        epley_kg=first,
        brzycki_kg=second,
        ensemble_kg=(first + second) / 2,
        confidence=confidence,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class SetStrength:
    """Raw (n = reps) and RIR-adjusted (n = reps + RIR) estimates for one training set."""

    observation: SetObservation
    load: SetLoad
    raw: E1RMEstimate | None
    rir_adjusted: E1RMEstimate | None
    notes: tuple[Exclusion, ...]


def set_strength(observation: SetObservation, load: SetLoad, config: ModelConfig) -> SetStrength:
    """Estimates for one counted set, with one note per reason a result is unavailable.

    The notes are the per-set reasons that group exclusion counts add up, so the two reconcile.
    """
    notes: list[Exclusion] = []
    if load.unavailable is not None:
        notes.append(load.unavailable)
    elif load.basis == LoadBasis.RECORDED and load.body_mass is None:
        # With a recorded load, a missing body mass blocks only relative strength.
        notes.append(Exclusion.NO_BODY_MASS)
    if observation.rir is None:
        notes.append(Exclusion.MISSING_RIR)
    if load.load_kg is None:
        return SetStrength(
            observation=observation, load=load, raw=None, rir_adjusted=None, notes=tuple(notes)
        )
    repetitions = Decimal(observation.repetitions)
    raw = estimate_e1rm(load.load_kg, repetitions, config)
    if raw is None:
        notes.append(Exclusion.ABOVE_ESTIMATION_RANGE)
    adjusted = None
    if observation.rir is not None:
        adjusted = estimate_e1rm(load.load_kg, repetitions + observation.rir, config)
        if adjusted is None and raw is not None:
            notes.append(Exclusion.ADJUSTED_ABOVE_ESTIMATION_RANGE)
    return SetStrength(
        observation=observation, load=load, raw=raw, rir_adjusted=adjusted, notes=tuple(notes)
    )
