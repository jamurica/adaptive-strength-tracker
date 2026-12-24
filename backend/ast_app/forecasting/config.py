"""Versioned parameters of goal forecasting, ``ast-forecast-v1`` (METHODOLOGY "V0.4 goal forecasting").

The values were fixed on the synthetic demo and by reasoning before the user's history was replayed,
and accepted by the user on 2026-12-23 (plan V0.4, section 14; DECISIONS 059–065). Nothing is tuned
per user. Change ``version`` whenever a value changes: ``model_versions`` stores each version with
the hash of its payload, and a changed payload under an old version is refused.
"""

import hashlib
import json
from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class ForecastConfig:
    version: str = "ast-forecast-v1"
    # Evaluated horizons in days (P5). The walk-forward scores horizon h on targets h to
    # h + target_window_days after the origin, so a forecast H days after the series' last point is
    # judged at the smallest h with H <= h + target_window_days; beyond that of the largest, no
    # trend is shown (review P2-1).
    horizons: tuple[int, ...] = (14, 28, 56, 84, 126, 182)
    # Dates shown besides the deadline, in days after the reference date.
    display_days: tuple[int, ...] = (28, 56, 84)
    # Walk-forward: the target is the first current-range point dated from h to h + this many days
    # after the origin; an origin needs at least this many current-range points up to it.
    target_window_days: int = 7
    min_history_points: int = 4
    # Measurability (P7) and the low-confidence fallback: points in the last N days.
    measurable_points: int = 6
    measurable_days: int = 84
    # The one trend model (P1): least squares over the last N days of the current range.
    trend_days: int = 84
    trend_points: int = 6
    trend_span_days: int = 42
    # Current repetition range (P3): within this many repetitions of the lower median of the
    # repetitions of the last points.
    rep_tolerance: int = 2
    rep_reference_points: int = 3
    # Current level (D18, P2): the median of the last points of the current range.
    level_points: int = 3
    # Longest horizon (D8): min(this, the span of the usable series).
    max_horizon_days: int = 182
    # Evidence gate (P4) and decision (P5) at one horizon. The trend passes only if its MAE is at
    # least gate_skill below that of every reference model (review P2-3): naive (the last point)
    # and the median of the last level_points points, the no-change line.
    gate_forecasts: int = 20
    gate_groups: int = 3
    gate_group_forecasts: int = 3
    gate_target_dates: int = 10
    gate_skill: float = 0.10
    gate_reference_models: tuple[str, ...] = ("naive", "median")
    # The fastest pace in the group's history is compared only with at least this many fitted
    # windows whose origins span at least this many days (review P2-4).
    fastest_min_windows: int = 4
    fastest_min_span_days: int = 28
    # Past forecast error (P6): the median and this share of the absolute relative errors.
    past_error_share: float = 0.80
    # Stagnation (D9) and its noise limit (user addition, P8).
    stagnation_window_days: int = 56
    stagnation_min_sessions: int = 6
    stagnation_no_best_sessions: int = 6
    stagnation_level_days: int = 28
    stagnation_suppress_days: int = 21
    stagnation_noise_days: int = 84
    stagnation_max_noise_pct: float = 10.0
    # A noise band below this is raised to it before "stalled" and "declining" are decided, so
    # identical sessions do not make a tiny change decisive (review P3-8, user decision).
    stagnation_min_noise_pct: float = 2.0
    # Rhythm, break and active groups, as in V0.3 (DECISIONS 049).
    rhythm_gaps: int = 3
    min_rhythm_gaps: int = 2
    default_rhythm_days: int = 7
    break_days: int = 28
    break_factor: float = 2.0
    active_days: int = 42
    active_factor: float = 3.0
    # Repetition curves that bound the conversion of a target outside the current range (P9).
    conversion_curves: tuple[str, ...] = ("epley", "brzycki", "lombardi")
    # Plan effectiveness (D11): shown from this many evaluated targets of the group.
    effectiveness_min_targets: int = 5

    def __post_init__(self) -> None:
        if not self.horizons or list(self.horizons) != sorted(set(self.horizons)):
            raise ValueError("Horizons must be distinct and ascending.")
        if self.horizons[0] < 1 or self.target_window_days < 0:
            raise ValueError("Horizons must be positive and the target window not negative.")
        if self.max_horizon_days > self.horizons[-1]:
            raise ValueError("The longest horizon cannot exceed the longest evaluated horizon.")
        if min(self.min_history_points, self.trend_points, self.level_points) < 1:
            raise ValueError("Point counts must be positive.")
        if self.trend_points < 2:
            raise ValueError("A trend needs at least two points.")
        if min(self.measurable_days, self.trend_days, self.trend_span_days) < 1:
            raise ValueError("Windows must be positive.")
        if self.rep_tolerance < 0 or self.rep_reference_points < 1:
            raise ValueError("The repetition range needs a tolerance and reference points.")
        if not 0 < self.past_error_share < 1:
            raise ValueError("The past error share lies between 0 and 1.")
        if self.stagnation_max_noise_pct <= 0:
            raise ValueError("The noise limit must be positive.")
        if not 0 <= self.stagnation_min_noise_pct < self.stagnation_max_noise_pct:
            raise ValueError("The noise floor lies between 0 and the noise limit.")
        if not self.gate_reference_models or not set(self.gate_reference_models) <= {
            "naive",
            "median",
        }:
            raise ValueError("Unknown reference model of the gate.")
        if self.fastest_min_windows < 1 or self.fastest_min_span_days < 0:
            raise ValueError("The fastest pace needs at least one window.")
        if not set(self.conversion_curves) <= {"epley", "brzycki", "lombardi"}:
            raise ValueError("Unknown repetition curve.")

    def payload(self) -> dict[str, object]:
        """Every parameter as plain JSON values, in a stable order, for storage and hashing."""
        return {
            name: list(value) if isinstance(value, tuple) else value
            for name in self.__dataclass_fields__
            for value in (getattr(self, name),)
        }

    def payload_hash(self) -> str:
        text = json.dumps(self.payload(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(text.encode("utf-8")).hexdigest()


DEFAULT_FORECAST_CONFIG = ForecastConfig()
