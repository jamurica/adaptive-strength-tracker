"""Series per comparison group: the best raw e1RM per training date and the current repetition range.

The counted sets, loads and estimates are those of the V0.2a records: a set's load uses only body
mass measured on or before its date, so nothing after a date changes the point of that date.
"""

import statistics
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date

from ast_app.analytics import (
    DEFAULT_MODEL,
    NO_BODY_MASS,
    BodyMassSeries,
    ComparisonKey,
    Confidence,
    ModelConfig,
    SetLoad,
    SetObservation,
    set_load,
)
from ast_app.analytics.estimation import set_strength
from ast_app.analytics.observations import group_by_key, set_exclusion
from ast_app.forecasting.config import DEFAULT_FORECAST_CONFIG, ForecastConfig


@dataclass(frozen=True, slots=True)
class Point:
    """One value of a series on one training date.

    ``repetitions`` is the repetitions of the set behind an e1RM point and None for a repetition
    series. ``low`` marks an e1RM from 11–15 repetitions (low confidence).
    """

    performed_on: date
    value: float
    repetitions: int | None = None
    low: bool = False


@dataclass(frozen=True, slots=True)
class DatePoints:
    """The best normal- and low-confidence raw e1RM of one training date."""

    performed_on: date
    normal: Point | None
    low: Point | None


@dataclass(frozen=True, slots=True, kw_only=True)
class CountedSet:
    """A counted set with its comparable load (None when unavailable)."""

    observation: SetObservation
    load: SetLoad

    @property
    def performed_on(self) -> date:
        return self.observation.performed_on


@dataclass(frozen=True, slots=True, kw_only=True)
class GroupHistory:
    """What forecasting reads of one group: e1RM per date, training dates and counted sets."""

    key: ComparisonKey
    days: tuple[DatePoints, ...]
    training_dates: tuple[date, ...]
    sets: tuple[CountedSet, ...]


def build_histories(
    observations: Iterable[SetObservation],
    *,
    body_mass: BodyMassSeries = NO_BODY_MASS,
    strength: ModelConfig = DEFAULT_MODEL,
) -> dict[ComparisonKey, GroupHistory]:
    """Every group's history from its observations, in a stable order of keys.

    A counted set is completed, not a warm-up or failed attempt, of a known convention (the records'
    rule). Several workouts on one date give one point, the best of the date; a tie keeps the first
    set in recorded order.
    """
    result: dict[ComparisonKey, GroupHistory] = {}
    for key, ordered in group_by_key(observations, start=None, end=date.max).items():
        days: dict[date, dict[bool, Point]] = {}
        counted: list[CountedSet] = []
        for observation in ordered:
            if set_exclusion(observation) is not None:
                continue
            load = set_load(observation, body_mass)
            counted.append(CountedSet(observation=observation, load=load))
            if load.load_kg is None:
                continue
            raw = set_strength(observation, load, strength).raw
            if raw is None:
                continue
            low = raw.confidence != Confidence.NORMAL
            point = Point(
                observation.performed_on, float(raw.ensemble_kg), observation.repetitions, low
            )
            best = days.setdefault(observation.performed_on, {})
            if low not in best or point.value > best[low].value:
                best[low] = point
        if not counted:
            continue
        result[key] = GroupHistory(
            key=key,
            days=tuple(
                DatePoints(day, best.get(False), best.get(True))
                for day, best in sorted(days.items())
            ),
            training_dates=tuple(sorted({item.performed_on for item in counted})),
            sets=tuple(counted),
        )
    return result


def in_window(points: Iterable[Point], as_of: date, days: int) -> list[Point]:
    """Points dated within the last ``days`` days up to and including as_of."""
    return [point for point in points if 0 <= (as_of - point.performed_on).days < days]


@dataclass(frozen=True, slots=True, kw_only=True)
class E1rmSeries:
    points: tuple[Point, ...]
    # The 11–15-repetition fallback is active: fewer normal points than needed in the window.
    fallback: bool

    @property
    def low_confidence(self) -> bool:
        return any(point.low for point in self.points)


def e1rm_series(
    days: Sequence[DatePoints], as_of: date, config: ForecastConfig = DEFAULT_FORECAST_CONFIG
) -> E1rmSeries:
    """The e1RM series up to as_of (D4): normal points, and low ones as a fallback.

    With fewer than ``measurable_points`` normal points in the last ``measurable_days`` days, every
    date without a normal point takes its best low-confidence point. Only data up to as_of decide.
    """
    dated = [day for day in days if day.performed_on <= as_of]
    normal = [day.normal for day in dated if day.normal is not None]
    fallback = len(in_window(normal, as_of, config.measurable_days)) < config.measurable_points
    if not fallback:
        return E1rmSeries(points=tuple(normal), fallback=False)
    points = [day.normal or day.low for day in dated if day.normal or day.low]
    return E1rmSeries(points=tuple(points), fallback=True)  # type: ignore[arg-type]


@dataclass(frozen=True, slots=True, kw_only=True)
class CurrentRange:
    """Points within ±tolerance of the reference repetitions (D4, P3), oldest first."""

    reference: int
    low: int
    high: int
    points: tuple[Point, ...]
    # The first point in the range after the latest point outside it, and the repetitions before.
    changed_on: date | None
    previous_repetitions: int | None

    def contains(self, point: Point) -> bool:
        return point.repetitions is not None and self.low <= point.repetitions <= self.high


def current_range(
    points: Sequence[Point], config: ForecastConfig = DEFAULT_FORECAST_CONFIG
) -> CurrentRange | None:
    """The current repetition range of an e1RM series, or None without points."""
    if not points:
        return None
    recent = [point.repetitions for point in points[-config.rep_reference_points :]]
    reference = statistics.median_low(value for value in recent if value is not None)
    low, high = reference - config.rep_tolerance, reference + config.rep_tolerance
    kept = tuple(point for point in points if low <= (point.repetitions or 0) <= high)
    outside = [index for index, p in enumerate(points) if not low <= (p.repetitions or 0) <= high]
    changed_on = previous = None
    if outside:
        last_out = outside[-1]
        later = points[last_out + 1 :]
        changed_on = later[0].performed_on if later else None
        before = [p.repetitions for p in points[: last_out + 1] if p.repetitions is not None]
        previous = statistics.median_low(before[-config.rep_reference_points :])
    return CurrentRange(
        reference=reference,
        low=low,
        high=high,
        points=kept,
        changed_on=changed_on,
        previous_repetitions=previous,
    )


def level(
    points: Sequence[Point], config: ForecastConfig = DEFAULT_FORECAST_CONFIG
) -> float | None:
    """The current level (D18): the median of the last points, or None without points."""
    if not points:
        return None
    return statistics.median(point.value for point in points[-config.level_points :])


def rhythm_days(
    training_dates: Iterable[date], as_of: date, config: ForecastConfig = DEFAULT_FORECAST_CONFIG
) -> float:
    """T as in V0.3: the median of the last gaps between distinct training dates before as_of."""
    dates = sorted({day for day in training_dates if day < as_of})
    gaps = [(later - earlier).days for earlier, later in zip(dates, dates[1:], strict=False)]
    recent = gaps[-config.rhythm_gaps :]
    if len(recent) < config.min_rhythm_gaps:
        return float(config.default_rhythm_days)
    return float(statistics.median(recent))


def break_threshold(rhythm: float, config: ForecastConfig = DEFAULT_FORECAST_CONFIG) -> float:
    """A gap of more than max(28, 2 × T) days is a break (DECISIONS 049)."""
    return max(float(config.break_days), config.break_factor * rhythm)


def last_break(
    training_dates: Iterable[date], as_of: date, threshold: float
) -> tuple[date, date] | None:
    """The latest break up to as_of: the training dates before and after it."""
    dates = sorted({day for day in training_dates if day <= as_of})
    for earlier, later in reversed(list(zip(dates, dates[1:], strict=False))):
        if (later - earlier).days > threshold:
            return earlier, later
    return None
