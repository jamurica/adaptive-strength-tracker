"""A few dashboard indicators drawn from session bests, muscle volume and period comparison.

- Sessions and counted sets in the last ``overview_days`` days against the same number of days
  before them, with the difference of the totals or "insufficient data".
- The muscles with the most weighted sets in the last ``overview_days`` days.
- The latest session of the most recently trained comparison keys.

The rules are those of ``volume``, ``sessions`` and ``periods``. Nothing here is new methodology.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from ast_app.analytics.model import (
    DEFAULT_MODEL,
    DEFAULT_TRAINING_CONFIG,
    ModelConfig,
    TrainingAnalyticsConfig,
)
from ast_app.analytics.observations import (
    NO_BODY_MASS,
    BodyMassSeries,
    ComparisonKey,
    SetObservation,
    key_order,
)
from ast_app.analytics.periods import Difference, Period, compare_periods, difference
from ast_app.analytics.sessions import SessionBest, session_bests
from ast_app.analytics.volume import MuscleAssignments


@dataclass(frozen=True, slots=True, kw_only=True)
class CountTile:
    previous: int
    current: int
    # Current minus previous total. Both periods have the same length.
    difference: Difference


@dataclass(frozen=True, slots=True, kw_only=True)
class MuscleShareOfVolume:
    muscle: str
    direct_sets: int
    weighted_sets: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class RecentGroup:
    key: ComparisonKey
    session: SessionBest
    # Sessions of this key within the look-back, the latest included.
    sessions: int


@dataclass(frozen=True, slots=True, kw_only=True)
class TrainingOverview:
    as_of: date
    previous: Period
    current: Period
    config: TrainingAnalyticsConfig
    model: ModelConfig
    sessions: CountTile
    sets: CountTile
    top_muscles: tuple[MuscleShareOfVolume, ...]
    recent: tuple[RecentGroup, ...]


def overview_periods(as_of: date, config: TrainingAnalyticsConfig) -> tuple[Period, Period]:
    days = config.overview_days
    current = Period(as_of - timedelta(days=days - 1), as_of)
    previous = Period(current.start - timedelta(days=days), current.start - timedelta(days=1))
    return previous, current


def training_overview(
    observations: Iterable[SetObservation],
    assignments: MuscleAssignments,
    *,
    muscles: Sequence[str],
    as_of: date,
    body_mass: BodyMassSeries = NO_BODY_MASS,
    model: ModelConfig = DEFAULT_MODEL,
    config: TrainingAnalyticsConfig = DEFAULT_TRAINING_CONFIG,
) -> TrainingOverview:
    observed = list(observations)
    previous, current = overview_periods(as_of, config)
    comparison = compare_periods(
        observed,
        assignments,
        muscles=muscles,
        a=previous,
        b=current,
        body_mass=body_mass,
        model=model,
        config=config,
    )
    totals = comparison.totals
    counts = {"sessions_a": totals.a.sessions, "sessions_b": totals.b.sessions, "config": config}
    order = {muscle: index for index, muscle in enumerate(muscles)}
    trained = [item for item in comparison.muscles if item.b.weighted_sets > 0]
    trained.sort(key=lambda item: (-item.b.weighted_sets, order[item.muscle]))

    history = session_bests(
        observed,
        as_of=as_of,
        window_days=config.overview_recent_days,
        body_mass=body_mass,
        config=model,
    )
    latest = [group for group in history.groups if group.sessions]
    latest.sort(key=lambda group: key_order(group.key))
    latest.sort(key=lambda group: group.sessions[-1].performed_on, reverse=True)
    return TrainingOverview(
        as_of=as_of,
        previous=previous,
        current=current,
        config=config,
        model=model,
        sessions=CountTile(
            previous=totals.a.sessions,
            current=totals.b.sessions,
            difference=difference(totals.a.sessions, totals.b.sessions, **counts),
        ),
        sets=CountTile(
            previous=totals.a.sets,
            current=totals.b.sets,
            difference=difference(totals.a.sets, totals.b.sets, **counts),
        ),
        top_muscles=tuple(
            MuscleShareOfVolume(
                muscle=item.muscle,
                direct_sets=item.b.direct_sets,
                weighted_sets=item.b.weighted_sets,
            )
            for item in trained[: config.overview_top_muscles]
        ),
        recent=tuple(
            RecentGroup(key=group.key, session=group.sessions[-1], sessions=len(group.sessions))
            for group in latest[: config.overview_recent_groups]
        ),
    )
