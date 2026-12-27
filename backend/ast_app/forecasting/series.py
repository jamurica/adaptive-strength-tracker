"""Series per comparison group: the e1RM per training date, the current repetition range and the
state of a series at one date, shared by the goal page, the walk-forward and stagnation.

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
from ast_app.analytics.progression import workouts_set_aside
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
    """The candidate e1RM points of one training date.

    ``normal`` is the best raw e1RM among sets of at most 10 repetitions (normal confidence).
    ``fallback`` is the best raw e1RM among every set that has an estimate, up to 15 repetitions,
    which the low-confidence fallback series uses (review P3-12, user decision).
    """

    performed_on: date
    normal: Point | None
    fallback: Point | None


@dataclass(frozen=True, slots=True, kw_only=True)
class CountedSet:
    """A counted set with its comparable load (None when unavailable)."""

    observation: SetObservation
    load: SetLoad
    # Of a lighter week, so it is no point of a series. It still counts as done.
    aside: bool = False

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

    def lighter_dates(self, as_of: date, days: int) -> list[date]:
        """The dates of the last days with sets that no series reads."""
        return sorted(
            {
                item.performed_on
                for item in self.sets
                if item.aside and 0 <= (as_of - item.performed_on).days < days
            }
        )


def build_histories(
    observations: Iterable[SetObservation],
    *,
    body_mass: BodyMassSeries = NO_BODY_MASS,
    strength: ModelConfig = DEFAULT_MODEL,
) -> dict[ComparisonKey, GroupHistory]:
    """Every group's history from its observations, in a stable order of keys.

    A counted set is completed, not a warm-up or failed attempt, of a known convention (the records'
    rule). Several workouts on one date give one point, the best of the date; a tie keeps the first
    set in recorded order. The lighter sessions of a lighter week give none (DECISIONS 105).
    """
    result: dict[ComparisonKey, GroupHistory] = {}
    for key, ordered in group_by_key(observations, start=None, end=date.max).items():
        normal: dict[date, Point] = {}
        fallback: dict[date, Point] = {}
        counted: list[CountedSet] = []
        aside = workouts_set_aside(ordered)
        for observation in ordered:
            if set_exclusion(observation) is not None:
                continue
            load = set_load(observation, body_mass)
            light = observation.workout_id in aside
            counted.append(CountedSet(observation=observation, load=load, aside=light))
            if load.load_kg is None or light:
                continue
            raw = set_strength(observation, load, strength).raw
            if raw is None:
                continue
            low = raw.confidence != Confidence.NORMAL
            day = observation.performed_on
            point = Point(day, float(raw.ensemble_kg), observation.repetitions, low)
            if not low and (day not in normal or point.value > normal[day].value):
                normal[day] = point
            if day not in fallback or point.value > fallback[day].value:
                fallback[day] = point
        if not counted:
            continue
        result[key] = GroupHistory(
            key=key,
            days=tuple(
                DatePoints(day, normal.get(day), point) for day, point in sorted(fallback.items())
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
    # The fallback is active: fewer normal points than needed in the window. The series is then of
    # the low-confidence class, also for the evidence gate (review P2-5).
    fallback: bool

    @property
    def low_confidence(self) -> bool:
        return self.fallback and any(point.low for point in self.points)


def e1rm_series(
    days: Sequence[DatePoints], as_of: date, config: ForecastConfig = DEFAULT_FORECAST_CONFIG
) -> E1rmSeries:
    """The e1RM series up to as_of (D4): normal points, or the fallback points.

    With fewer than ``measurable_points`` normal points in the last ``measurable_days`` days, the
    series takes every date's best estimate up to 15 repetitions. Only data up to as_of decide.
    """
    dated = [day for day in days if day.performed_on <= as_of]
    normal = [day.normal for day in dated if day.normal is not None]
    fallback = len(in_window(normal, as_of, config.measurable_days)) < config.measurable_points
    if not fallback:
        return E1rmSeries(points=tuple(normal), fallback=False)
    points = [day.fallback for day in dated if day.fallback is not None]
    return E1rmSeries(points=tuple(points), fallback=True)


@dataclass(frozen=True, slots=True, kw_only=True)
class CurrentRange:
    """Points within ±tolerance of the reference repetitions (D4, P3), oldest first."""

    reference: int
    low: int
    high: int
    points: tuple[Point, ...]
    # A change of range: the first point in the range after a run of points outside it, and the
    # repetitions of that run. None when the points outside are isolated sessions (review P2-2).
    changed_on: date | None
    previous_repetitions: int | None

    def contains(self, point: Point) -> bool:
        return point.repetitions is not None and self.low <= point.repetitions <= self.high


def current_range(
    points: Sequence[Point], config: ForecastConfig = DEFAULT_FORECAST_CONFIG
) -> CurrentRange | None:
    """The current repetition range of an e1RM series, or None without points.

    A change of range needs the two points just before the first point of the current run to lie
    outside the range on the same side; a single test day, AMRAP or alternating scheme is not a
    change. Its previous repetitions are the lower median of that run (at most the last 3 points).
    """
    if not points:
        return None
    recent = [point.repetitions for point in points[-config.rep_reference_points :]]
    reference = statistics.median_low(value for value in recent if value is not None)
    low, high = reference - config.rep_tolerance, reference + config.rep_tolerance

    sides = [
        -1 if (reps := point.repetitions or 0) < low else 1 if reps > high else 0
        for point in points
    ]
    kept = tuple(point for point, side in zip(points, sides, strict=True) if side == 0)
    outside = [index for index, side in enumerate(sides) if side != 0]
    changed_on = previous = None
    if outside:
        last_out = outside[-1]
        later = points[last_out + 1 :]
        run: list[Point] = []
        for index in range(last_out, -1, -1):
            if sides[index] != sides[last_out]:
                break
            run.append(points[index])
        if later and len(run) >= 2:
            changed_on = later[0].performed_on
            repetitions = [p.repetitions for p in run[: config.rep_reference_points]]
            previous = statistics.median_low(value for value in repetitions if value is not None)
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


def changes_pct(points: Sequence[Point]) -> list[float]:
    """Relative change between consecutive points, in percent."""
    return [100 * (b.value - a.value) / a.value for a, b in zip(points, points[1:], strict=False)]


def noise_band(points: Sequence[Point]) -> float | None:
    """The median absolute relative change between consecutive points, in percent."""
    moves = changes_pct(points)
    return statistics.median(abs(value) for value in moves) if moves else None


@dataclass(frozen=True, slots=True, kw_only=True)
class TrendLine:
    """A least-squares line: the value on ``origin`` and the change per day."""

    origin: date
    intercept: float
    slope_per_day: float
    points: int
    first: date
    last: date

    def at(self, day: date) -> float:
        return self.intercept + self.slope_per_day * (day - self.origin).days

    @property
    def slope_per_week(self) -> float:
        return 7 * self.slope_per_day


@dataclass(frozen=True, slots=True, kw_only=True)
class TrendFit:
    line: TrendLine | None
    # Why no line: "few_points" or "short_span", with the counts.
    reason: str | None = None
    points: int = 0
    span_days: int = 0


def fit_trend(
    points: Sequence[Point], as_of: date, config: ForecastConfig = DEFAULT_FORECAST_CONFIG
) -> TrendFit:
    """P1: least squares of value on date over the given points of the last ``trend_days`` days.

    The caller passes the points that may enter: the current range of an e1RM series, or a whole
    repetition series. At least ``trend_points`` points spanning ``trend_span_days`` days.
    """
    used = in_window(points, as_of, config.trend_days)
    if len(used) < config.trend_points:
        return TrendFit(line=None, reason="few_points", points=len(used))
    span = (used[-1].performed_on - used[0].performed_on).days
    if span < config.trend_span_days:
        return TrendFit(line=None, reason="short_span", points=len(used), span_days=span)
    xs = [float((point.performed_on - as_of).days) for point in used]
    ys = [point.value for point in used]
    mean_x, mean_y = statistics.fmean(xs), statistics.fmean(ys)
    spread = sum((x - mean_x) ** 2 for x in xs)
    slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True)) / spread
    line = TrendLine(
        origin=as_of,
        intercept=mean_y - slope * mean_x,
        slope_per_day=slope,
        points=len(used),
        first=used[0].performed_on,
        last=used[-1].performed_on,
    )
    return TrendFit(line=line, points=len(used), span_days=span)


@dataclass(frozen=True, slots=True, kw_only=True)
class SeriesState:
    """What a series shows at one date, the same for the goal page and the walk-forward.

    ``usable`` are the points that enter the level, the trend and the noise band: the current range
    of an e1RM series or every point of a repetition series. ``anchor`` is the last of them; the
    trend window ends there, and forecast horizons count from it (review P3-13).
    """

    as_of: date
    points: tuple[Point, ...]
    fallback: bool
    low_confidence: bool
    found: CurrentRange | None
    usable: tuple[Point, ...]
    anchor: date | None
    level: float | None
    fit: TrendFit

    @property
    def naive(self) -> float | None:
        return self.usable[-1].value if self.usable else None

    @property
    def span_days(self) -> int:
        return (
            (self.usable[-1].performed_on - self.usable[0].performed_on).days if self.usable else 0
        )

    def noise_band(self, config: ForecastConfig = DEFAULT_FORECAST_CONFIG) -> float | None:
        return noise_band(in_window(self.usable, self.as_of, config.stagnation_noise_days))


def state_of(
    points: Sequence[Point],
    as_of: date,
    config: ForecastConfig = DEFAULT_FORECAST_CONFIG,
    *,
    e1rm: bool = True,
    fallback: bool = False,
    low_confidence: bool = False,
) -> SeriesState:
    """The state of a series up to as_of: range, usable points, level and anchored trend."""
    dated = tuple(point for point in points if point.performed_on <= as_of)
    found = current_range(dated, config) if e1rm else None
    usable = tuple(found.points) if found else (() if e1rm else dated)
    anchor = usable[-1].performed_on if usable else None
    fit = fit_trend(usable, anchor, config) if anchor else TrendFit(line=None, reason="few_points")
    return SeriesState(
        as_of=as_of,
        points=dated,
        fallback=fallback,
        low_confidence=low_confidence,
        found=found,
        usable=usable,
        anchor=anchor,
        level=level(usable, config),
        fit=fit,
    )


def e1rm_state(
    days: Sequence[DatePoints], as_of: date, config: ForecastConfig = DEFAULT_FORECAST_CONFIG
) -> SeriesState:
    """The state of a group's e1RM series up to as_of, with the fallback decided at as_of."""
    series = e1rm_series(days, as_of, config)
    return state_of(
        series.points,
        as_of,
        config,
        fallback=series.fallback,
        low_confidence=series.low_confidence,
    )


def rhythm_gaps(training_dates: Iterable[date], as_of: date) -> list[int]:
    dates = sorted({day for day in training_dates if day < as_of})
    return [(later - earlier).days for earlier, later in zip(dates, dates[1:], strict=False)]


def rhythm_is_default(
    training_dates: Iterable[date], as_of: date, config: ForecastConfig = DEFAULT_FORECAST_CONFIG
) -> bool:
    """Too few gaps to measure the rhythm, so T is the configured default."""
    return len(rhythm_gaps(training_dates, as_of)[-config.rhythm_gaps :]) < config.min_rhythm_gaps


def rhythm_days(
    training_dates: Iterable[date], as_of: date, config: ForecastConfig = DEFAULT_FORECAST_CONFIG
) -> float:
    """T as in V0.3: the median of the last gaps between distinct training dates before as_of."""
    recent = rhythm_gaps(training_dates, as_of)[-config.rhythm_gaps :]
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
