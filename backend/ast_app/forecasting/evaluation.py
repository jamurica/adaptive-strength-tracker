"""The walk-forward evaluation and the evidence gate (P1, P4–P6, review P2-1, P2-3, P2-5).

A forecast made at an origin sees only the points dated on or before it, through the same
``SeriesState`` as the goal page. Errors are relative (forecast minus observed, in percent of the
observed value), so groups with different loads are pooled only in percent (D5), and only within
one confidence class: normal series with normal series, fallback series with fallback series.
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
from ast_app.forecasting.series import (
    DatePoints,
    Point,
    SeriesState,
    TrendFit,
    TrendLine,
    e1rm_state,
    fit_trend,
)

__all__ = [
    "MODELS",
    "Gate",
    "GateSet",
    "Gates",
    "PastError",
    "ScoredForecast",
    "TrendFit",
    "TrendLine",
    "evaluate_gates",
    "fit_trend",
    "gate",
    "gate_set",
    "origin_forecasts",
    "past_error",
    "walk_forward",
]

# The trend and its two reference models: naive (the last point) and the median of the last points
# (the no-change line, review P2-3).
MODELS = ("naive", "median", "trend")


@dataclass(frozen=True, slots=True, kw_only=True)
class ScoredForecast:
    """One walk-forward forecast of every model, against the observed target."""

    key: ComparisonKey
    horizon: int
    origin: date
    target: date
    observed: float
    naive: float
    median: float
    trend: float
    # The origin's series is the low-confidence fallback (its confidence class, review P2-5).
    low_confidence: bool = False

    def value(self, model: str) -> float:
        return {"naive": self.naive, "median": self.median, "trend": self.trend}[model]

    def error(self, model: str) -> float:
        return 100 * (self.value(model) - self.observed) / self.observed


def eligible(state: SeriesState, config: ForecastConfig = DEFAULT_FORECAST_CONFIG) -> bool:
    """An origin enters the walk-forward with a trend, its own point in range and a usable band.

    Groups whose noise band is above the stagnation limit at the origin are left out (P2-5).
    """
    if state.anchor != state.as_of or state.fit.line is None:
        return False
    if len(state.usable) < config.min_history_points:
        return False
    band = state.noise_band(config)
    return band is not None and band <= config.stagnation_max_noise_pct


def origin_forecasts(
    key: ComparisonKey,
    state: SeriesState,
    points: Sequence[Point],
    config: ForecastConfig = DEFAULT_FORECAST_CONFIG,
    *,
    ordinals: Sequence[int] | None = None,
) -> list[ScoredForecast]:
    """The forecasts from one eligible origin against the points of the same class.

    The target of horizon h is the first point of the origin's current range dated from h to
    h + ``target_window_days`` days after the origin; points outside that range are skipped.
    ``ordinals`` are the points' dates as ordinals, when the caller has them already.
    """
    assert state.fit.line is not None and state.found is not None and state.level is not None
    assert state.naive is not None
    dates = ordinals if ordinals is not None else [p.performed_on.toordinal() for p in points]
    today = state.as_of.toordinal()
    result = []
    for horizon in config.horizons:
        first = today + horizon
        end = bisect_right(dates, first + config.target_window_days)
        candidates = points[bisect_left(dates, first) : end]
        target = next((point for point in candidates if state.found.contains(point)), None)
        if target is None:
            continue
        result.append(
            ScoredForecast(
                key=key,
                horizon=horizon,
                origin=state.as_of,
                target=target.performed_on,
                observed=target.value,
                naive=state.naive,
                median=state.level,
                trend=state.fit.line.at(target.performed_on),
                low_confidence=state.fallback,
            )
        )
    return result


def walk_forward(
    histories: Mapping[ComparisonKey, Sequence[DatePoints]],
    as_of: date,
    config: ForecastConfig = DEFAULT_FORECAST_CONFIG,
) -> list[ScoredForecast]:
    """Every eligible origin of every group up to as_of, each made only from data up to it.

    The state at an origin is ``e1rm_state`` of the dates in its trend window: a trend needs
    ``trend_points`` points there, so the fallback decision, the current range, the level and the
    noise band come out as from the whole history whenever a forecast is made.
    """
    result: list[ScoredForecast] = []
    for key in sorted(histories, key=key_order):
        days = [day for day in histories[key] if day.performed_on <= as_of]
        ordinals = [day.performed_on.toordinal() for day in days]
        classes = {}
        for low in (False, True):
            points = [p for day in days if (p := day.fallback if low else day.normal) is not None]
            classes[low] = (points, [point.performed_on.toordinal() for point in points])
        for index, day in enumerate(days):
            origin = day.performed_on
            start = bisect_left(ordinals, origin.toordinal() - config.trend_days + 1)
            state = e1rm_state(days[start : index + 1], origin, config)
            if not eligible(state, config):
                continue
            points, dates = classes[state.fallback]
            result += origin_forecasts(key, state, points, config, ordinals=dates)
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
    if not forecasts:
        return None
    signed = [item.error(model) for item in forecasts]
    absolute = [abs(value) for value in signed]
    return PastError(
        horizon=horizon,
        median_pct=statistics.median(absolute),
        p80_pct=nearest_rank(absolute, config.past_error_share),
        mae_pct=statistics.fmean(absolute),
        bias_pct=statistics.fmean(signed),
        forecasts=len(forecasts),
        groups=len({item.key for item in forecasts}),
        target_dates=len({item.target for item in forecasts}),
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
    # Skill of the trend against naive and against the median of the last points.
    skill: float | None
    skill_median: float | None
    naive: PastError | None
    median: PastError | None
    trend: PastError | None
    config: ForecastConfig
    low_confidence: bool = False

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
        """With evidence, the trend beats every reference model by at least gate_skill."""
        skills = {"naive": self.skill, "median": self.skill_median}
        chosen = [skills[name] for name in self.config.gate_reference_models]
        return self.evidence and all(
            value is not None and value >= self.config.gate_skill for value in chosen
        )


def _skill(trend: PastError | None, reference: PastError | None) -> float | None:
    if trend is None or reference is None or reference.mae_pct <= 0:
        return None
    return 1 - trend.mae_pct / reference.mae_pct


def gate(
    forecasts: Iterable[ScoredForecast],
    horizon: int,
    config: ForecastConfig = DEFAULT_FORECAST_CONFIG,
    *,
    low_confidence: bool = False,
) -> Gate:
    """The gate at one horizon over the forecasts of one confidence class."""
    shared = [
        item
        for item in forecasts
        if item.horizon == horizon and item.low_confidence == low_confidence
    ]
    per_group = Counter(item.key for item in shared)
    naive = past_error(shared, "naive", horizon, config)
    median = past_error(shared, "median", horizon, config)
    trend = past_error(shared, "trend", horizon, config)
    return Gate(
        horizon=horizon,
        forecasts=len(shared),
        groups=len(per_group),
        groups_with_minimum=sum(n >= config.gate_group_forecasts for n in per_group.values()),
        target_dates=len({item.target for item in shared}),
        per_group=tuple(sorted(per_group.items(), key=lambda item: key_order(item[0]))),
        skill=_skill(trend, naive),
        skill_median=_skill(trend, median),
        naive=naive,
        median=median,
        trend=trend,
        config=config,
        low_confidence=low_confidence,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class Gates:
    """The gate of every evaluated horizon for one owner, reference date and confidence class."""

    as_of: date
    by_horizon: tuple[Gate, ...]
    config: ForecastConfig
    low_confidence: bool = False

    def judged_at(self, days_ahead: int) -> Gate | None:
        """The gate that decides a forecast ``days_ahead`` days after the last point (P5, P2-1).

        The smallest evaluated horizon h whose scored window, h to h + target_window_days, reaches
        the forecast; None beyond that of the longest.
        """
        window = self.config.target_window_days
        return next((item for item in self.by_horizon if days_ahead <= item.horizon + window), None)


@dataclass(frozen=True, slots=True, kw_only=True)
class GateSet:
    """The gates of both confidence classes; a goal is judged by the class of its series."""

    normal: Gates
    fallback: Gates

    def for_class(self, low_confidence: bool) -> Gates:
        return self.fallback if low_confidence else self.normal

    @classmethod
    def empty(cls, as_of: date, config: ForecastConfig = DEFAULT_FORECAST_CONFIG) -> "GateSet":
        return cls(
            normal=Gates(as_of=as_of, by_horizon=(), config=config),
            fallback=Gates(as_of=as_of, by_horizon=(), config=config, low_confidence=True),
        )


def gate_set(
    forecasts: Sequence[ScoredForecast],
    as_of: date,
    config: ForecastConfig = DEFAULT_FORECAST_CONFIG,
) -> GateSet:
    def gates(low: bool) -> Gates:
        return Gates(
            as_of=as_of,
            by_horizon=tuple(
                gate(forecasts, horizon, config, low_confidence=low) for horizon in config.horizons
            ),
            config=config,
            low_confidence=low,
        )

    return GateSet(normal=gates(False), fallback=gates(True))


def evaluate_gates(
    histories: Mapping[ComparisonKey, Sequence[DatePoints]],
    as_of: date,
    config: ForecastConfig = DEFAULT_FORECAST_CONFIG,
) -> GateSet:
    return gate_set(walk_forward(histories, as_of, config), as_of, config)
