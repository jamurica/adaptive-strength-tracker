"""Descriptive stagnation per comparison group (D9, D10; noise limit: user addition, P8).

It reads the current-range points of the group's e1RM series up to the reference date, through
the same ``SeriesState`` as the goal page, and states facts. It never advises.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum

from ast_app.forecasting.config import DEFAULT_FORECAST_CONFIG, ForecastConfig
from ast_app.forecasting.series import (
    GroupHistory,
    Point,
    break_threshold,
    changes_pct,
    e1rm_state,
    in_window,
    last_break,
    level,
    noise_band,
    rhythm_days,
)

__all__ = [
    "Stagnation",
    "StagnationState",
    "assess_stagnation",
    "changes_pct",
    "is_active",
    "new_bests",
    "noise_band",
    "usual_spread",
]


class StagnationState(StrEnum):
    STALLED = "stalled"
    # The estimate is lower than four weeks ago, by more than the band. That is no loss of strength:
    # it also happens when a heavier load leaves fewer repetitions (v2, DECISIONS 110).
    LOWER = "lower"
    NOT_STALLED = "not_stalled"
    NOT_ASSESSED = "not_assessed"


@dataclass(frozen=True, slots=True, kw_only=True)
class Stagnation:
    state: StagnationState
    # Why it was not assessed: no_estimate, rep_range_changed, few_sessions, no_recent_session,
    # after_break, inconsistent_history or no_level_before. None when assessed.
    reason: str | None
    as_of: date
    # Current-range points in the stagnation window (the last 8 weeks).
    sessions: int
    # The measured band, the floor it is raised to before a decision, and the limit.
    noise_band_pct: float | None = None
    noise_floor_pct: float | None = None
    noise_limit_pct: float | None = None
    level_now: float | None = None
    level_before: float | None = None
    change_pct: float | None = None
    # Points since the latest new best of the current range, and its date.
    sessions_since_best: int | None = None
    last_best_on: date | None = None
    # The lowest and highest of the last points that decide "no new best".
    value_low: float | None = None
    value_high: float | None = None
    low_confidence: bool = False
    # Why "not stalled": a new best among the last sessions, or a level rise beyond the band.
    not_stalled_by: str | None = None
    # For after_break and no_recent_session: the dates involved.
    resumed_on: date | None = None
    last_session_on: date | None = None
    break_after_days: float | None = None


def new_bests(points: list[Point]) -> list[int]:
    """Indexes of points higher than every earlier point (the first point is not a new best)."""
    found = []
    best = None
    for index, point in enumerate(points):
        if best is not None and point.value > best:
            found.append(index)
        best = point.value if best is None else max(best, point.value)
    return found


def spread_points(in_range: list[Point], as_of: date, config: ForecastConfig) -> list[Point]:
    return in_window(in_range, as_of, config.stagnation_noise_days)


def usual_spread(
    history: GroupHistory, as_of: date, config: ForecastConfig = DEFAULT_FORECAST_CONFIG
) -> float | None:
    """The change in percent that the estimate usually makes between two training days.

    The noise band of stagnation, raised to its floor. None with too few points to measure it, or
    when it is above the limit, so that no change would mean anything.
    """
    points = spread_points(list(e1rm_state(history.days, as_of, config).usable), as_of, config)
    band = noise_band(points) if len(points) >= config.min_history_points else None
    if band is None or band > config.stagnation_max_noise_pct:
        return None
    return max(band, config.stagnation_min_noise_pct)


def assess_stagnation(
    history: GroupHistory, as_of: date, config: ForecastConfig = DEFAULT_FORECAST_CONFIG
) -> Stagnation:
    """Stalled, lower, not stalled or not assessed, with the facts behind it."""
    state = e1rm_state(history.days, as_of, config)
    base = {"as_of": as_of, "low_confidence": state.low_confidence}
    found = state.found
    if found is None:
        return Stagnation(
            state=StagnationState.NOT_ASSESSED, reason="no_estimate", sessions=0, **base
        )
    in_range = list(state.usable)
    recent = in_window(in_range, as_of, config.stagnation_window_days)
    every = in_window(state.points, as_of, config.stagnation_window_days)
    sessions = len(recent)
    if sessions < config.stagnation_min_sessions:
        # Only a real change of range (P2-2) explains the missing sessions.
        changed = found.changed_on is not None and len(every) >= config.stagnation_min_sessions
        return Stagnation(
            state=StagnationState.NOT_ASSESSED,
            reason="rep_range_changed" if changed else "few_sessions",
            sessions=sessions,
            **base,
        )
    rhythm = rhythm_days(history.training_dates, as_of, config)
    threshold = break_threshold(rhythm, config)
    last = in_range[-1].performed_on
    if (as_of - last).days > threshold:
        return Stagnation(
            state=StagnationState.NOT_ASSESSED,
            reason="no_recent_session",
            sessions=sessions,
            last_session_on=last,
            break_after_days=threshold,
            **base,
        )
    gap = last_break(history.training_dates, as_of, threshold)
    if gap is not None and (as_of - gap[1]).days < config.stagnation_suppress_days:
        return Stagnation(
            state=StagnationState.NOT_ASSESSED,
            reason="after_break",
            sessions=sessions,
            resumed_on=gap[1],
            break_after_days=threshold,
            **base,
        )
    band = noise_band(spread_points(in_range, as_of, config))
    facts: dict = {
        "noise_band_pct": band,
        "noise_floor_pct": config.stagnation_min_noise_pct,
        "noise_limit_pct": config.stagnation_max_noise_pct,
    }
    if band is None or band > config.stagnation_max_noise_pct:
        return Stagnation(
            state=StagnationState.NOT_ASSESSED,
            reason="inconsistent_history",
            sessions=sessions,
            **facts,
            **base,
        )
    # The earlier level comes from points of the stagnation window dated at least 28 days before
    # as_of, so it is never taken from before a long gap (P3-2).
    before_date = as_of - timedelta(days=config.stagnation_level_days)
    earlier = [point for point in recent if point.performed_on <= before_date]
    now, before = level(in_range, config), level(earlier, config)
    if now is None or before is None:
        return Stagnation(
            state=StagnationState.NOT_ASSESSED,
            reason="no_level_before",
            sessions=sessions,
            **facts,
            **base,
        )
    decisive = max(band, config.stagnation_min_noise_pct)
    change = 100 * (now - before) / before
    bests = new_bests(in_range)
    last_best = bests[-1] if bests else 0
    since_best = len(in_range) - 1 - last_best
    tail = in_range[-config.stagnation_no_best_sessions :]
    facts |= {
        "level_now": now,
        "level_before": before,
        "change_pct": change,
        "sessions_since_best": since_best,
        "last_best_on": in_range[last_best].performed_on,
        "value_low": min(point.value for point in tail),
        "value_high": max(point.value for point in tail),
    }
    by = None
    if change < -decisive:
        result = StagnationState.LOWER
    elif since_best >= config.stagnation_no_best_sessions and abs(change) <= decisive:
        result = StagnationState.STALLED
    else:
        result = StagnationState.NOT_STALLED
        by = "recent_best" if since_best < config.stagnation_no_best_sessions else "level_rise"
    return Stagnation(
        state=result, reason=None, sessions=sessions, not_stalled_by=by, **facts, **base
    )


def is_active(
    history: GroupHistory, as_of: date, config: ForecastConfig = DEFAULT_FORECAST_CONFIG
) -> bool:
    """Trained within max(42, 3 × T) days of as_of, as V0.3 lists groups (DECISIONS 049)."""
    dates = [day for day in history.training_dates if day <= as_of]
    if not dates:
        return False
    rhythm = rhythm_days(history.training_dates, as_of, config)
    limit = max(float(config.active_days), config.active_factor * rhythm)
    return (as_of - dates[-1]).days <= limit
