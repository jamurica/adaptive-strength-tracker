"""Whether the recent pace is enough for a target load with a date (DECISIONS 098).

Both paces come from ``forecast_goal``, as for a goal with the same date. They compare the past with
what the date asks for. That is no forecast, no chance of success and no reason to train heavier.
"""

import math
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import date, timedelta
from enum import StrEnum

from ast_app.analytics import DEFAULT_MODEL, NO_BODY_MASS, BodyMassSeries, ModelConfig
from ast_app.analytics.progression import Reason
from ast_app.forecasting.config import DEFAULT_FORECAST_CONFIG, ForecastConfig
from ast_app.forecasting.evaluation import GateSet
from ast_app.forecasting.goals import GoalForecast, GoalSpec, Pace, forecast_goal
from ast_app.forecasting.series import GroupHistory, in_window, rhythm_days

# A recent pace within this share of the needed one is "about as needed" (plan, section 9).
ABOUT = 0.10


class PaceState(StrEnum):
    FASTER = "faster"
    ABOUT = "about"
    SLOWER = "slower"
    # The estimated level is at the target already. Only the set itself is missing.
    LEVEL_THERE = "level_there"
    DATE_PASSED = "date_passed"
    # The day itself: no time is left that a pace could be compared with.
    DATE_TODAY = "date_today"
    # Too few sessions for a recent pace, or none since a break.
    TOO_LITTLE_DATA = "too_little_data"
    # V0.4 cannot estimate this target at all, whatever is logged.
    NOT_MEASURABLE = "not_measurable"


@dataclass(frozen=True, slots=True, kw_only=True)
class TargetPace:
    state: PaceState
    needed: Pace | None = None
    recent: Pace | None = None
    # Why there is no comparison, in the words of V0.4.
    reasons: tuple[Reason, ...] = ()
    # What limits the comparison, for example a target outside the trained repetitions.
    notes: tuple[Reason, ...] = ()
    # At least this many more sessions are needed for one. None when that is not the problem.
    sessions_missing: int | None = None
    # The days between two sessions, when they are so far apart that there will never be enough.
    too_rare_days: float | None = None


def target_pace(
    goal: GoalSpec,
    history: GroupHistory | None,
    *,
    as_of: date,
    body_mass: BodyMassSeries = NO_BODY_MASS,
    config: ForecastConfig = DEFAULT_FORECAST_CONFIG,
    strength: ModelConfig = DEFAULT_MODEL,
) -> TargetPace:
    """The needed pace beside the recent one, for a target that is not reached yet."""
    if goal.deadline is None:
        raise ValueError("Only a target with a date needs a pace.")
    if goal.deadline <= as_of:
        today = goal.deadline == as_of
        return TargetPace(state=PaceState.DATE_TODAY if today else PaceState.DATE_PASSED)
    found = forecast_goal(
        goal,
        history,
        as_of=as_of,
        # The gates only decide about forecasts, and none is shown here.
        gates=GateSet.empty(as_of, config),
        body_mass=body_mass,
        config=config,
        strength=strength,
    )
    by_code = {item.code: item for item in found.reasons}
    lacking = ("no_recent_session", "few_sessions", "rep_range_changed")
    if blocking := tuple(item for item in found.reasons if item.code not in lacking):
        return TargetPace(state=PaceState.NOT_MEASURABLE, reasons=blocking)
    if (stale := by_code.get("no_recent_session")) is not None:
        return _too_little(found, history, (stale,), config)
    change = found.required_change
    if change is not None and change <= 0:
        return TargetPace(state=PaceState.LEVEL_THERE)
    needed, recent = found.required_pace, found.observed_pace
    if needed is None or recent is None or by_code:
        reasons = found.reasons or found.pace_reasons
        return replace(_too_little(found, history, reasons, config), needed=needed)
    share = recent.per_week / needed.per_week
    if share > 1 + ABOUT:
        state = PaceState.FASTER
    elif share >= 1 - ABOUT:
        state = PaceState.ABOUT
    else:
        state = PaceState.SLOWER
    return TargetPace(state=state, needed=needed, recent=recent, notes=found.notes)


def _too_little(
    found: GoalForecast,
    history: GroupHistory | None,
    reasons: Iterable[Reason],
    config: ForecastConfig,
) -> TargetPace:
    """How many more sessions a recent pace needs at least, at the rhythm of the last ones."""
    as_of = found.as_of
    # The rhythm of V0.3 leaves out the day itself. A session of today is done, so it counts here.
    tomorrow = as_of + timedelta(days=1)
    rhythm = rhythm_days(history.training_dates if history else (), tomorrow, config)
    points = [item for item in found.series if item.in_range]
    recent = in_window(points, as_of, config.trend_days)
    missing = config.trend_points - len(recent)
    span = (recent[-1].performed_on - recent[0].performed_on).days if recent else 0
    left = config.trend_span_days - span
    # The first session of all begins the span, so it adds nothing to it.
    by_span = math.ceil(left / rhythm) + (not recent) if left > 0 else 0
    # After a break one session says that the exercise is trained again, also with enough of them.
    most = math.floor((config.trend_days - 1) / rhythm) + 1
    return TargetPace(
        state=PaceState.TOO_LITTLE_DATA,
        reasons=tuple(reasons),
        sessions_missing=max(1, missing, by_span),
        too_rare_days=rhythm if most < config.trend_points else None,
    )
