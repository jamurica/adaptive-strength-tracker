"""Descriptive comparison of two training periods (rules ``ast-training-v1``).

Period A is the earlier one and B the later one. They cannot overlap. Each metric is reported for
both periods with the number of sessions behind it. The difference B − A is reported only when
both periods have at least ``min_sessions_per_period`` contributing sessions; otherwise it is
"insufficient data". No significance test is run and no cause is implied (DECISIONS 036).

Set counts and volume load are compared per week (days / 7), so periods of different lengths stay
comparable. Best load and best e1RM are the highest session bests in the period, so they can rise
with the number of sessions alone; the counts are always reported next to them.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum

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
from ast_app.analytics.records import RecordEvidence
from ast_app.analytics.sessions import GroupSessions, session_bests
from ast_app.analytics.volume import (
    LoadTotals,
    MuscleAssignments,
    MuscleTotals,
    VolumeTally,
    counted_in_range,
    tally_volume,
)

WEEK = Decimal(7)


@dataclass(frozen=True, slots=True)
class Period:
    start: date
    end: date

    def __post_init__(self) -> None:
        if self.start > self.end:
            raise ValueError("A period cannot start after it ends.")

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1

    @property
    def weeks(self) -> Decimal:
        return Decimal(self.days) / WEEK

    def per_week(self, value: Decimal | int | None) -> Decimal | None:
        return Decimal(value) / self.weeks if value is not None else None


def check_periods(a: Period, b: Period, config: TrainingAnalyticsConfig) -> None:
    for period in (a, b):
        if not config.min_period_days <= period.days <= config.max_period_days:
            raise ValueError(
                f"Each period must cover {config.min_period_days} to {config.max_period_days} days."
            )
    if a.end >= b.start:
        raise ValueError("Period A must end before period B starts.")


class DifferenceStatus(StrEnum):
    OK = "ok"
    INSUFFICIENT_DATA = "insufficient_data"


@dataclass(frozen=True, slots=True, kw_only=True)
class Difference:
    """B − A, or None with ``insufficient_data``. Never a test result or a cause."""

    value: Decimal | None
    status: DifferenceStatus


def difference(
    a: Decimal | int | None,
    b: Decimal | int | None,
    *,
    sessions_a: int,
    sessions_b: int,
    config: TrainingAnalyticsConfig,
) -> Difference:
    enough = min(sessions_a, sessions_b) >= config.min_sessions_per_period
    if not enough or a is None or b is None:
        return Difference(value=None, status=DifferenceStatus.INSUFFICIENT_DATA)
    return Difference(value=Decimal(b) - Decimal(a), status=DifferenceStatus.OK)


@dataclass(frozen=True, slots=True, kw_only=True)
class GroupPeriod:
    # Volume counting: workouts and sets of this key that count toward volume.
    sessions: int
    sets: int
    sets_per_week: Decimal
    sets_without_load: int
    volume_load_kg: Decimal | None
    volume_load_per_week_kg: Decimal | None
    # Session bests (records rules): the best value in the period and its number of sessions.
    best_load: RecordEvidence | None
    load_sessions: int
    best_raw_e1rm: RecordEvidence | None
    raw_sessions: int
    best_rir_adjusted_e1rm: RecordEvidence | None
    adjusted_sessions: int


@dataclass(frozen=True, slots=True, kw_only=True)
class GroupComparison:
    key: ComparisonKey
    a: GroupPeriod
    b: GroupPeriod
    sets_per_week: Difference
    volume_load_per_week_kg: Difference
    best_load_kg: Difference
    best_raw_e1rm_kg: Difference
    best_rir_adjusted_e1rm_kg: Difference


@dataclass(frozen=True, slots=True, kw_only=True)
class MusclePeriod:
    sessions: int
    direct_sets: int
    weighted_sets: Decimal
    direct_sets_per_week: Decimal
    weighted_sets_per_week: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class MuscleComparison:
    muscle: str
    a: MusclePeriod
    b: MusclePeriod
    direct_sets_per_week: Difference
    weighted_sets_per_week: Difference


@dataclass(frozen=True, slots=True, kw_only=True)
class TotalsPeriod:
    sessions: int
    sets: int
    sessions_per_week: Decimal
    sets_per_week: Decimal
    unassigned_sets: int


@dataclass(frozen=True, slots=True, kw_only=True)
class TotalsComparison:
    a: TotalsPeriod
    b: TotalsPeriod
    sessions_per_week: Difference
    sets_per_week: Difference


@dataclass(frozen=True, slots=True, kw_only=True)
class PeriodComparison:
    a: Period
    b: Period
    config: TrainingAnalyticsConfig
    model: ModelConfig
    totals: TotalsComparison
    groups: tuple[GroupComparison, ...]
    muscles: tuple[MuscleComparison, ...]


@dataclass(frozen=True, slots=True)
class _PeriodData:
    period: Period
    tally: VolumeTally
    sessions: dict[ComparisonKey, GroupSessions]


def _collect(
    observations: Sequence[SetObservation],
    period: Period,
    assignments: MuscleAssignments,
    muscles: Sequence[str],
    body_mass: BodyMassSeries,
    model: ModelConfig,
) -> _PeriodData:
    counted, _excluded = counted_in_range(
        observations, start=period.start, end=period.end, body_mass=body_mass
    )
    history = session_bests(
        observations, as_of=period.end, start=period.start, body_mass=body_mass, config=model
    )
    return _PeriodData(
        period=period,
        tally=tally_volume(counted, assignments, muscles),
        sessions={group.key: group for group in history.groups},
    )


def _best(group: GroupSessions | None, attribute: str) -> tuple[RecordEvidence | None, int]:
    if group is None:
        return None, 0
    values = [
        getattr(session, attribute)
        for session in group.sessions
        if getattr(session, attribute) is not None
    ]
    # The first session reaching the highest value holds it, as for records.
    best = None
    for entry in values:
        if best is None or entry.value > best.value:
            best = entry
    return best, len(values)


def _group_period(data: _PeriodData, key: ComparisonKey) -> GroupPeriod:
    load: LoadTotals = data.tally.load_totals(key)
    group = data.sessions.get(key)
    best_load, load_sessions = _best(group, "best_load")
    best_raw, raw_sessions = _best(group, "best_raw_e1rm")
    best_adjusted, adjusted_sessions = _best(group, "best_rir_adjusted_e1rm")
    return GroupPeriod(
        sessions=load.sessions,
        sets=load.sets,
        sets_per_week=data.period.per_week(load.sets),
        sets_without_load=load.sets_without_load,
        # No sets give 0 kg, as in weekly volume. None means a set without a usable load.
        volume_load_kg=load.volume_load_kg,
        volume_load_per_week_kg=data.period.per_week(load.volume_load_kg),
        best_load=best_load,
        load_sessions=load_sessions,
        best_raw_e1rm=best_raw,
        raw_sessions=raw_sessions,
        best_rir_adjusted_e1rm=best_adjusted,
        adjusted_sessions=adjusted_sessions,
    )


def _value(entry: RecordEvidence | None) -> Decimal | None:
    return entry.value if entry is not None else None


def _compare_group(
    key: ComparisonKey, a: _PeriodData, b: _PeriodData, config: TrainingAnalyticsConfig
) -> GroupComparison:
    first, second = _group_period(a, key), _group_period(b, key)

    def diff(name: str, count: str) -> Difference:
        return difference(
            getattr(first, name),
            getattr(second, name),
            sessions_a=getattr(first, count),
            sessions_b=getattr(second, count),
            config=config,
        )

    return GroupComparison(
        key=key,
        a=first,
        b=second,
        sets_per_week=diff("sets_per_week", "sessions"),
        volume_load_per_week_kg=diff("volume_load_per_week_kg", "sessions"),
        best_load_kg=difference(
            _value(first.best_load),
            _value(second.best_load),
            sessions_a=first.load_sessions,
            sessions_b=second.load_sessions,
            config=config,
        ),
        best_raw_e1rm_kg=difference(
            _value(first.best_raw_e1rm),
            _value(second.best_raw_e1rm),
            sessions_a=first.raw_sessions,
            sessions_b=second.raw_sessions,
            config=config,
        ),
        best_rir_adjusted_e1rm_kg=difference(
            _value(first.best_rir_adjusted_e1rm),
            _value(second.best_rir_adjusted_e1rm),
            sessions_a=first.adjusted_sessions,
            sessions_b=second.adjusted_sessions,
            config=config,
        ),
    )


def _muscle_period(period: Period, totals: MuscleTotals) -> MusclePeriod:
    return MusclePeriod(
        sessions=totals.sessions,
        direct_sets=totals.direct_sets,
        weighted_sets=totals.weighted_sets,
        direct_sets_per_week=period.per_week(totals.direct_sets),
        weighted_sets_per_week=period.per_week(totals.weighted_sets),
    )


def _compare_muscle(
    muscle: str, a: _PeriodData, b: _PeriodData, config: TrainingAnalyticsConfig
) -> MuscleComparison:
    first = _muscle_period(a.period, a.tally.muscle_totals(muscle))
    second = _muscle_period(b.period, b.tally.muscle_totals(muscle))
    counts = {"sessions_a": first.sessions, "sessions_b": second.sessions, "config": config}
    return MuscleComparison(
        muscle=muscle,
        a=first,
        b=second,
        direct_sets_per_week=difference(
            first.direct_sets_per_week, second.direct_sets_per_week, **counts
        ),
        weighted_sets_per_week=difference(
            first.weighted_sets_per_week, second.weighted_sets_per_week, **counts
        ),
    )


def _totals_period(data: _PeriodData) -> TotalsPeriod:
    sessions = len(data.tally.workouts)
    return TotalsPeriod(
        sessions=sessions,
        sets=data.tally.sets,
        sessions_per_week=data.period.per_week(sessions),
        sets_per_week=data.period.per_week(data.tally.sets),
        unassigned_sets=data.tally.unassigned_sets,
    )


def compare_periods(
    observations: Iterable[SetObservation],
    assignments: MuscleAssignments,
    *,
    muscles: Sequence[str],
    a: Period,
    b: Period,
    body_mass: BodyMassSeries = NO_BODY_MASS,
    model: ModelConfig = DEFAULT_MODEL,
    config: TrainingAnalyticsConfig = DEFAULT_TRAINING_CONFIG,
) -> PeriodComparison:
    """Compare period A (earlier) with period B (later) per key, per muscle and in total."""
    check_periods(a, b, config)
    observed = list(observations)
    first = _collect(observed, a, assignments, muscles, body_mass, model)
    second = _collect(observed, b, assignments, muscles, body_mass, model)
    keys = sorted(set(first.tally.groups) | set(second.tally.groups), key=key_order)
    totals_a, totals_b = _totals_period(first), _totals_period(second)
    counts = {"sessions_a": totals_a.sessions, "sessions_b": totals_b.sessions, "config": config}
    return PeriodComparison(
        a=a,
        b=b,
        config=config,
        model=model,
        totals=TotalsComparison(
            a=totals_a,
            b=totals_b,
            sessions_per_week=difference(
                totals_a.sessions_per_week, totals_b.sessions_per_week, **counts
            ),
            sets_per_week=difference(totals_a.sets_per_week, totals_b.sets_per_week, **counts),
        ),
        groups=tuple(_compare_group(key, first, second, config) for key in keys),
        muscles=tuple(_compare_muscle(muscle, first, second, config) for muscle in muscles),
    )
