"""The pace of a cardio entry, worked out from its time and distance and never stored.

Pure functions for the page, the notebook import and the notation. Nothing of the strength side
imports this module or reads cardio (DECISIONS 118).
"""

from dataclasses import dataclass
from enum import StrEnum

from ast_app.domain import CardioKind


class PaceUnit(StrEnum):
    # Seconds for 100 metres or for a kilometre, and kilometres per hour.
    PER_100_M = "per_100_m"
    PER_KM = "per_km"
    KM_PER_HOUR = "km_per_hour"


PACE_UNITS = {
    CardioKind.POOL: PaceUnit.PER_100_M,
    CardioKind.RUN: PaceUnit.PER_KM,
    CardioKind.TREADMILL: PaceUnit.PER_KM,
    CardioKind.BIKE: PaceUnit.KM_PER_HOUR,
    CardioKind.ELLIPTICAL: PaceUnit.KM_PER_HOUR,
    CardioKind.OTHER: PaceUnit.KM_PER_HOUR,
}


@dataclass(frozen=True, slots=True)
class Pace:
    value: float
    unit: PaceUnit


def metres_per_second(duration_s: int | None, distance_m: int | None) -> float | None:
    if not duration_s or not distance_m:
        return None
    return distance_m / duration_s


def pace_of(kind: CardioKind, duration_s: int | None, distance_m: int | None) -> Pace | None:
    """The pace in the unit of the kind. None unless both the time and the distance are known."""
    speed = metres_per_second(duration_s, distance_m)
    if speed is None:
        return None
    unit = PACE_UNITS[kind]
    if unit == PaceUnit.KM_PER_HOUR:
        return Pace(round(speed * 3.6, 1), unit)
    return Pace(round((100 if unit == PaceUnit.PER_100_M else 1000) / speed), unit)
