"""Inputs for analytics: set observations, comparability keys, body mass and comparable load.

Observations are plain values. The API layer builds them from stored workouts, and tests build
them directly. Nothing here reads a database.
"""

from bisect import bisect_right
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum

from ast_app.domain import Execution, LoadingConvention, SetStatus, SetType

# Recorded weight is the comparable load.
RECORDED_LOAD_CONVENTIONS = frozenset(
    {LoadingConvention.TOTAL, LoadingConvention.PER_HAND, LoadingConvention.PER_SIDE}
)
# Comparable load derives from body mass: mass, mass + added load or mass − assistance.
BODY_MASS_CONVENTIONS = frozenset(
    {LoadingConvention.BODYWEIGHT, LoadingConvention.ADDED, LoadingConvention.ASSISTANCE}
)


class LoadBasis(StrEnum):
    RECORDED = "recorded"
    EFFECTIVE = "effective"


class Exclusion(StrEnum):
    """Why a set, or one of its results, is not used.

    The first four exclude the whole set. The others are per-set notes: the set still counts,
    but one or more of its results is unavailable, and a set can carry several notes.
    """

    WARM_UP = "warm_up"
    FAILED_ATTEMPT = "failed_attempt"
    NOT_COMPLETED = "not_completed"
    UNKNOWN_CONVENTION = "unknown_convention"
    # Body-mass conventions: no load, load records or estimates. Recorded loads: no relative
    # strength.
    NO_BODY_MASS = "no_body_mass"
    NON_POSITIVE_LOAD = "non_positive_load"
    # Completed repetitions exceed the estimation range, so neither estimate exists.
    ABOVE_ESTIMATION_RANGE = "above_estimation_range"
    # Only repetitions + RIR exceed the range: a raw estimate exists, the adjusted one does not.
    ADJUSTED_ABOVE_ESTIMATION_RANGE = "adjusted_above_estimation_range"
    MISSING_RIR = "missing_rir"


WHOLE_SET_EXCLUSIONS = frozenset(
    {
        Exclusion.WARM_UP,
        Exclusion.FAILED_ATTEMPT,
        Exclusion.NOT_COMPLETED,
        Exclusion.UNKNOWN_CONVENTION,
    }
)


@dataclass(frozen=True, slots=True, kw_only=True)
class ComparisonKey:
    """Results are compared only within one key. Different keys are never mixed."""

    exercise_id: str
    equipment_id: str | None
    loading_convention: LoadingConvention
    execution: Execution

    @property
    def load_basis(self) -> LoadBasis:
        if self.loading_convention in BODY_MASS_CONVENTIONS:
            return LoadBasis.EFFECTIVE
        return LoadBasis.RECORDED


@dataclass(frozen=True, slots=True, kw_only=True)
class SetObservation:
    """One saved set of a completed workout, with weight and RIR as recorded."""

    key: ComparisonKey
    workout_id: str
    set_id: str
    performed_on: date
    set_type: SetType
    status: SetStatus
    weight_kg: Decimal | None
    repetitions: int
    rir: Decimal | None
    # Exercise position and set position within the workout, for stable ordering only.
    order: tuple[int, int] = (0, 0)
    # Independent failure flag of the set and the exercise's discomfort (0–5) in this workout.
    # Null means not recorded. Only progression reads them (V0.3).
    muscular_failure: bool | None = None
    discomfort: int | None = None
    # Done in a lighter week of the owner (DECISIONS 105). It follows from the date alone.
    lighter: bool = False


def key_order(key: ComparisonKey) -> tuple[str, str, str, str]:
    return key.exercise_id, key.equipment_id or "", key.loading_convention, key.execution


def observation_order(observation: SetObservation) -> tuple[date, str, tuple[int, int], str]:
    """Training date, then workout, then the recorded exercise and set position."""
    return (
        observation.performed_on,
        observation.workout_id,
        observation.order,
        observation.set_id,
    )


def window_start(as_of: date, window_days: int | None) -> date | None:
    """First day of a window of N days that ends on as_of, or None for no window."""
    if window_days is None:
        return None
    if window_days < 1:
        raise ValueError("A window must contain at least one day.")
    return as_of - timedelta(days=window_days - 1)


def group_by_key(
    observations: Iterable[SetObservation], *, start: date | None, end: date
) -> dict[ComparisonKey, list[SetObservation]]:
    """Observations dated from start (None: no limit) to end, per key, in recorded order.

    Keys are returned in a stable order. Each set may appear only once.
    """
    grouped: dict[ComparisonKey, list[SetObservation]] = defaultdict(list)
    seen: set[str] = set()
    for observation in observations:
        if observation.set_id in seen:
            raise ValueError("Each set observation must appear once.")
        seen.add(observation.set_id)
        if observation.performed_on > end:
            continue
        if start is not None and observation.performed_on < start:
            continue
        grouped[observation.key].append(observation)
    return {
        key: sorted(grouped[key], key=observation_order) for key in sorted(grouped, key=key_order)
    }


def set_exclusion(observation: SetObservation) -> Exclusion | None:
    """Return why the set never counts, or None for a successful training set."""
    if observation.set_type == SetType.WARM_UP:
        return Exclusion.WARM_UP
    if observation.set_type == SetType.FAILED_ATTEMPT or observation.status == SetStatus.FAILED:
        return Exclusion.FAILED_ATTEMPT
    if observation.status != SetStatus.COMPLETED or observation.repetitions < 1:
        return Exclusion.NOT_COMPLETED
    if observation.key.loading_convention == LoadingConvention.UNKNOWN:
        return Exclusion.UNKNOWN_CONVENTION
    return None


@dataclass(frozen=True, slots=True)
class BodyMassMeasurement:
    measured_on: date
    body_mass_kg: Decimal


class BodyMassSeries:
    """Matches a training date to the latest body mass on or before it, within an age limit."""

    def __init__(self, measurements: Iterable[BodyMassMeasurement], *, max_age_days: int) -> None:
        if max_age_days < 0:
            raise ValueError("The body-mass age limit cannot be negative.")
        ordered = sorted(measurements, key=lambda item: item.measured_on)
        for previous, current in zip(ordered, ordered[1:], strict=False):
            if previous.measured_on == current.measured_on:
                raise ValueError("Supply at most one body mass per date.")
        if any(not item.body_mass_kg.is_finite() or item.body_mass_kg <= 0 for item in ordered):
            raise ValueError("Body mass must be a positive finite number.")
        self._measurements = ordered
        self._dates = [item.measured_on for item in ordered]
        self.max_age_days = max_age_days

    def on(self, day: date) -> BodyMassMeasurement | None:
        index = bisect_right(self._dates, day) - 1
        if index < 0:
            return None
        measurement = self._measurements[index]
        if (day - measurement.measured_on).days > self.max_age_days:
            return None
        return measurement


NO_BODY_MASS = BodyMassSeries((), max_age_days=0)


@dataclass(frozen=True, slots=True, kw_only=True)
class SetLoad:
    """Comparable load of one set. ``load_kg`` is None when it cannot be determined."""

    basis: LoadBasis
    recorded_kg: Decimal | None
    load_kg: Decimal | None
    body_mass: BodyMassMeasurement | None
    unavailable: Exclusion | None = None


def lifted_load(convention: LoadingConvention, recorded: Decimal, body_mass: Decimal) -> Decimal:
    """The load that a recorded weight stands for: with the body mass for added weight and help."""
    if convention == LoadingConvention.ADDED:
        return body_mass + recorded
    if convention == LoadingConvention.ASSISTANCE:
        return body_mass - recorded
    return recorded


def recorded_load(convention: LoadingConvention, lifted: Decimal, body_mass: Decimal) -> Decimal:
    """The weight to record for a lifted load, the other way round of ``lifted_load``."""
    if convention == LoadingConvention.ADDED:
        return lifted - body_mass
    if convention == LoadingConvention.ASSISTANCE:
        return body_mass - lifted
    return lifted


def set_load(observation: SetObservation, body_mass: BodyMassSeries) -> SetLoad:
    """Recorded load for external conventions, effective load for body-mass conventions.

    Effective load is body mass (bodyweight), body mass + added load (added) or body mass −
    assistance (assistance). Without a matching body mass it is unavailable, never zero. A load
    of zero or less, recorded or effective, is unavailable too: it gives no load records or
    estimates, while repetition records keyed by the recorded weight still count the set.
    """
    convention = observation.key.loading_convention
    recorded = observation.weight_kg
    measurement = body_mass.on(observation.performed_on)
    if convention in RECORDED_LOAD_CONVENTIONS:
        if recorded is not None and recorded <= 0:
            return SetLoad(
                basis=LoadBasis.RECORDED,
                recorded_kg=recorded,
                load_kg=None,
                body_mass=measurement,
                unavailable=Exclusion.NON_POSITIVE_LOAD,
            )
        return SetLoad(
            basis=LoadBasis.RECORDED, recorded_kg=recorded, load_kg=recorded, body_mass=measurement
        )
    if convention not in BODY_MASS_CONVENTIONS:
        return SetLoad(
            basis=LoadBasis.RECORDED,
            recorded_kg=recorded,
            load_kg=None,
            body_mass=measurement,
            unavailable=Exclusion.UNKNOWN_CONVENTION,
        )
    if measurement is None:
        return SetLoad(
            basis=LoadBasis.EFFECTIVE,
            recorded_kg=recorded,
            load_kg=None,
            body_mass=None,
            unavailable=Exclusion.NO_BODY_MASS,
        )
    mass = measurement.body_mass_kg
    if convention == LoadingConvention.BODYWEIGHT:
        load = mass
    elif recorded is None:
        load = None
    elif convention == LoadingConvention.ADDED:
        load = mass + recorded
    else:
        load = mass - recorded
    if load is None or load <= 0:
        return SetLoad(
            basis=LoadBasis.EFFECTIVE,
            recorded_kg=recorded,
            load_kg=None,
            body_mass=measurement,
            unavailable=Exclusion.NON_POSITIVE_LOAD,
        )
    return SetLoad(
        basis=LoadBasis.EFFECTIVE, recorded_kg=recorded, load_kg=load, body_mass=measurement
    )
