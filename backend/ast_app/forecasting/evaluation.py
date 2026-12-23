"""The trend model, the walk-forward evaluation and the evidence gate (P1, P4–P6).

A forecast made at an origin sees only the points dated on or before it. Errors are relative
(forecast minus observed, in percent of the observed value), so groups with different loads are
pooled only in percent (D5).
"""

import math
import statistics
from bisect import bisect_left, bisect_right
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from ast_app.analytics import ComparisonKey
from ast_app.analytics.observations import key_order
from ast_app.forecasting.config import DEFAULT_FORECAST_CONFIG, ForecastConfig
from ast_app.forecasting.series import DatePoints, Point, current_range, in_window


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


def e1rm_trend(
    points: Sequence[Point], as_of: date, config: ForecastConfig = DEFAULT_FORECAST_CONFIG
) -> TrendFit:
    """The trend of an e1RM series up to as_of on its current repetition range."""
    dated = [point for point in points if point.performed_on <= as_of]
    found = current_range(dated, config)
    return fit_trend(found.points if found else (), as_of, config)


@dataclass(frozen=True, slots=True, kw_only=True)
class ScoredForecast:
    """One walk-forward forecast of naive and of the trend, against the observed target."""

    key: ComparisonKey
    horizon: int
    origin: date
    target: date
    observed: float
    naive: float
    trend: float | None

    def error(self, model: str) -> float | None:
        value = self.naive if model == "naive" else self.trend
        return None if value is None else 100 * (value - self.observed) / self.observed


def walk_forward(
    histories: Mapping[ComparisonKey, Sequence[DatePoints]],
    as_of: date,
    config: ForecastConfig = DEFAULT_FORECAST_CONFIG,
) -> list[ScoredForecast]:
    """Every origin of every group up to as_of, each forecast made only from data up to its origin.

    The series at an origin, including the choice of the low-confidence fallback (D4), is built from
    the dates up to the origin. The target is the first later point of the same kind (normal, or
    normal or low when the origin used the fallback) dated from h to h + ``target_window_days`` days
    after the origin and not after as_of.

    Equivalent to building ``e1rm_series`` and ``e1rm_trend`` at every origin, but each origin
    reads only its own windows by bisection: the trend needs ``trend_points`` points in its window,
    so a window of fewer than ``rep_reference_points`` points gives no trend either way.
    """
    result: list[ScoredForecast] = []
    for key in sorted(histories, key=key_order):
        days = [day for day in histories[key] if day.performed_on <= as_of]
        normal = [day.normal for day in days if day.normal is not None]
        mixed = [point for day in days if (point := day.normal or day.low) is not None]
        normal_dates = [point.performed_on.toordinal() for point in normal]
        mixed_dates = [point.performed_on.toordinal() for point in mixed]
        for day in days:
            origin = day.performed_on
            today = origin.toordinal()
            recent = bisect_right(normal_dates, today) - bisect_left(
                normal_dates, today - config.measurable_days + 1
            )
            fallback = recent < config.measurable_points
            points, dates = (mixed, mixed_dates) if fallback else (normal, normal_dates)
            end = bisect_right(dates, today)
            if end < config.min_history_points or points[end - 1].performed_on != origin:
                continue
            start = bisect_left(dates, today - config.trend_days + 1)
            trend = e1rm_trend(points[start:end], origin, config).line
            naive = points[end - 1].value
            for horizon in config.horizons:
                first = today + horizon
                index = bisect_left(dates, first)
                if index == len(dates) or dates[index] > first + config.target_window_days:
                    continue
                target = points[index]
                result.append(
                    ScoredForecast(
                        key=key,
                        horizon=horizon,
                        origin=origin,
                        target=target.performed_on,
                        observed=target.value,
                        naive=naive,
                        trend=trend.at(target.performed_on) if trend else None,
                    )
                )
    return result


@dataclass(frozen=True, slots=True, kw_only=True)
class PastError:
    """How wrong past forecasts at one horizon were: absolute relative errors in percent."""

    horizon: int
    median_pct: float
    p80_pct: float
    mae_pct: float
    bias_pct: float
    forecasts: int
    groups: int
    target_dates: int


def nearest_rank(values: Sequence[float], share: float) -> float:
    ordered = sorted(values)
    return ordered[max(1, math.ceil(share * len(ordered))) - 1]


def past_error(
    forecasts: Sequence[ScoredForecast],
    model: str,
    horizon: int,
    config: ForecastConfig = DEFAULT_FORECAST_CONFIG,
) -> PastError | None:
    values = [(item, item.error(model)) for item in forecasts]
    scored = [(item, value) for item, value in values if value is not None]
    if not scored:
        return None
    absolute = [abs(value) for _, value in scored]
    return PastError(
        horizon=horizon,
        median_pct=statistics.median(absolute),
        p80_pct=nearest_rank(absolute, config.past_error_share),
        mae_pct=statistics.fmean(absolute),
        bias_pct=statistics.fmean(value for _, value in scored),
        forecasts=len(scored),
        groups=len({item.key for item, _ in scored}),
        target_dates=len({item.target for item, _ in scored}),
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class Gate:
    """The evidence gate of the trend at one horizon, on the owner's pooled history (P4, P5)."""

    horizon: int
    forecasts: int
    groups: int
    groups_with_minimum: int
    target_dates: int
    per_group: tuple[tuple[ComparisonKey, int], ...]
    skill: float | None
    naive: PastError | None
    trend: PastError | None
    config: ForecastConfig

    @property
    def enough_forecasts(self) -> bool:
        return self.forecasts >= self.config.gate_forecasts

    @property
    def enough_groups(self) -> bool:
        return self.groups_with_minimum >= self.config.gate_groups

    @property
    def enough_dates(self) -> bool:
        return self.target_dates >= self.config.gate_target_dates

    @property
    def evidence(self) -> bool:
        """Enough evidence to judge the trend and to show past forecast error (D5, D6)."""
        return self.enough_forecasts and self.enough_groups and self.enough_dates

    @property
    def passes(self) -> bool:
        return self.evidence and self.skill is not None and self.skill >= self.config.gate_skill


def gate(
    forecasts: Iterable[ScoredForecast],
    horizon: int,
    config: ForecastConfig = DEFAULT_FORECAST_CONFIG,
) -> Gate:
    """The gate at one horizon over the forecasts both naive and the trend gave."""
    shared = [item for item in forecasts if item.horizon == horizon and item.trend is not None]
    per_group = Counter(item.key for item in shared)
    naive = past_error(shared, "naive", horizon, config)
    trend = past_error(shared, "trend", horizon, config)
    skill = None
    if naive is not None and trend is not None and naive.mae_pct > 0:
        skill = 1 - trend.mae_pct / naive.mae_pct
    return Gate(
        horizon=horizon,
        forecasts=len(shared),
        groups=len(per_group),
        groups_with_minimum=sum(n >= config.gate_group_forecasts for n in per_group.values()),
        target_dates=len({item.target for item in shared}),
        per_group=tuple(sorted(per_group.items(), key=lambda item: key_order(item[0]))),
        skill=skill,
        naive=naive,
        trend=trend,
        config=config,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class Gates:
    """The gate of every evaluated horizon for one owner and reference date."""

    as_of: date
    by_horizon: tuple[Gate, ...]
    config: ForecastConfig

    def judged_at(self, days_ahead: int) -> Gate | None:
        """The gate that decides a forecast ``days_ahead`` days after the last point (P5).

        The smallest evaluated horizon at or above it; None beyond the longest.
        """
        return next((item for item in self.by_horizon if item.horizon >= days_ahead), None)


def evaluate_gates(
    histories: Mapping[ComparisonKey, Sequence[DatePoints]],
    as_of: date,
    config: ForecastConfig = DEFAULT_FORECAST_CONFIG,
) -> Gates:
    forecasts = walk_forward(histories, as_of, config)
    return Gates(
        as_of=as_of,
        by_horizon=tuple(gate(forecasts, horizon, config) for horizon in config.horizons),
        config=config,
    )
