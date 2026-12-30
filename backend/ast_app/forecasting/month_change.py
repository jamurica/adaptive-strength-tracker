"""How the best estimated 1RM of two periods differs, beside the usual spread of the exercise.

The two values and the number of sessions they need are those of the period comparison. The spread is
the noise band of stagnation. A change within the spread is no progress and no loss, so it is only
counted, and a change beyond it is a number without a judgement.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from ast_app.analytics import (
    ComparisonKey,
    DifferenceStatus,
    GroupComparison,
    LoadBasis,
    RecordEvidence,
    RecordMetric,
)
from ast_app.analytics.records import same_recorded_inputs
from ast_app.forecasting.config import DEFAULT_FORECAST_CONFIG, ForecastConfig
from ast_app.forecasting.series import GroupHistory
from ast_app.forecasting.stagnation import usual_spread

SHOWN_DIGITS = 1


class ChangeStatus(StrEnum):
    BEYOND_SPREAD = "beyond_spread"
    WITHIN_SPREAD = "within_spread"
    # The same weight and repetitions at another body mass.
    BODY_MASS_ONLY = "body_mass_only"
    # Too few sessions with an estimate in one of the periods.
    FEW_SESSIONS = "few_sessions"
    # Too few training days for a spread, or a spread above the limit of stagnation.
    SPREAD_UNKNOWN = "spread_unknown"


@dataclass(frozen=True, slots=True, kw_only=True)
class EstimateChange:
    comparison: GroupComparison
    status: ChangeStatus
    # In percent of the earlier value. None when the values cannot be compared.
    change_pct: float | None = None
    spread_pct: float | None = None

    @property
    def key(self) -> ComparisonKey:
        return self.comparison.key


def _judge(
    item: GroupComparison,
    a: RecordEvidence,
    b: RecordEvidence,
    history: GroupHistory | None,
    as_of: date,
    config: ForecastConfig,
) -> EstimateChange:
    # Decided on the numbers as they are shown, so that 7.1% is never said to be beyond 7.1%.
    change = round(float(100 * (b.value - a.value) / a.value), SHOWN_DIGITS)
    spread = usual_spread(history, as_of, config) if history is not None else None
    if spread is not None:
        spread = round(spread, SHOWN_DIGITS)
    if (
        item.key.load_basis == LoadBasis.EFFECTIVE
        and a.value != b.value
        and same_recorded_inputs(RecordMetric.RAW_E1RM, b, a)
    ):
        status = ChangeStatus.BODY_MASS_ONLY
    elif spread is None:
        status = ChangeStatus.SPREAD_UNKNOWN
    elif abs(change) <= spread:
        status = ChangeStatus.WITHIN_SPREAD
    else:
        status = ChangeStatus.BEYOND_SPREAD
    return EstimateChange(comparison=item, status=status, change_pct=change, spread_pct=spread)


def estimate_changes(
    groups: Iterable[GroupComparison],
    histories: Mapping[ComparisonKey, GroupHistory],
    *,
    as_of: date,
    config: ForecastConfig = DEFAULT_FORECAST_CONFIG,
) -> tuple[EstimateChange, ...]:
    """Every group with an estimate in the later period, the largest change first."""
    found = []
    for item in groups:
        a, b = item.a.best_raw_e1rm, item.b.best_raw_e1rm
        if b is None:
            continue
        if a is None or item.best_raw_e1rm_kg.status != DifferenceStatus.OK:
            found.append(EstimateChange(comparison=item, status=ChangeStatus.FEW_SESSIONS))
        else:
            found.append(_judge(item, a, b, histories.get(item.key), as_of, config))
    # The order of the groups decides between equal changes.
    return tuple(sorted(found, key=lambda item: -abs(item.change_pct or 0)))
