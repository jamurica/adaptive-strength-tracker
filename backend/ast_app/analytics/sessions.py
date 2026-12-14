"""Best results per training session, for strength over time.

A session is one workout within one comparison key. Two workouts on the same date are two
sessions, because AST has no intraday order across workouts (DECISIONS 012). The counted sets and
their loads and estimates are exactly those of the records (``records.py``), so a session best can
never contradict a record:

- best load: the heaviest comparable load, omitted for the bodyweight convention, where it would
  track body mass (measured);
- best raw and RIR-adjusted e1RM: the highest normal-confidence ensemble estimate (estimated).

Within a session, a tie keeps the first set in recorded order.
"""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from ast_app.analytics.estimation import E1RMEstimate, set_strength
from ast_app.analytics.model import DEFAULT_MODEL, Confidence, ModelConfig
from ast_app.analytics.observations import (
    NO_BODY_MASS,
    BodyMassSeries,
    ComparisonKey,
    Exclusion,
    LoadBasis,
    SetObservation,
    group_by_key,
    set_exclusion,
    set_load,
    window_start,
)
from ast_app.analytics.records import EXCLUSION_ORDER, RecordEvidence, set_evidence
from ast_app.domain import LoadingConvention


@dataclass(frozen=True, slots=True, kw_only=True)
class SessionBest:
    workout_id: str
    performed_on: date
    # Sets of this key in this workout that count for records and estimates.
    counted_sets: int
    best_load: RecordEvidence | None
    best_raw_e1rm: RecordEvidence | None
    best_rir_adjusted_e1rm: RecordEvidence | None


@dataclass(frozen=True, slots=True, kw_only=True)
class GroupSessions:
    key: ComparisonKey
    # Oldest training date first. Only sessions with at least one counted set.
    sessions: tuple[SessionBest, ...]
    # The same whole-set exclusions and per-set notes as the records of this key.
    excluded: tuple[tuple[Exclusion, int], ...]

    @property
    def load_basis(self) -> LoadBasis:
        return self.key.load_basis


@dataclass(frozen=True, slots=True, kw_only=True)
class SessionHistory:
    as_of: date
    window_days: int | None
    window_start: date | None
    model: ModelConfig
    groups: tuple[GroupSessions, ...]


@dataclass(slots=True)
class _Session:
    workout_id: str
    performed_on: date
    counted_sets: int = 0
    bests: dict[str, RecordEvidence] = field(default_factory=dict)

    def offer(self, metric: str, candidate: RecordEvidence) -> None:
        # Strictly greater replaces, so a tie keeps the first set in recorded order.
        current = self.bests.get(metric)
        if current is None or candidate.value > current.value:
            self.bests[metric] = candidate


def _normal(estimate: E1RMEstimate | None) -> E1RMEstimate | None:
    """Only normal-confidence estimates can be a session best, as for records (DECISIONS 025)."""
    return estimate if estimate is not None and estimate.confidence == Confidence.NORMAL else None


def group_sessions(
    key: ComparisonKey,
    observations: Iterable[SetObservation],
    body_mass: BodyMassSeries,
    config: ModelConfig,
) -> GroupSessions:
    """Session bests of one key. The observations must be in recorded order."""
    excluded: Counter[Exclusion] = Counter()
    sessions: dict[str, _Session] = {}
    tracks_load = key.loading_convention != LoadingConvention.BODYWEIGHT
    for observation in observations:
        reason = set_exclusion(observation)
        if reason is not None:
            excluded[reason] += 1
            continue
        load = set_load(observation, body_mass)
        strength = set_strength(observation, load, config)
        excluded.update(strength.notes)
        session = sessions.setdefault(
            observation.workout_id, _Session(observation.workout_id, observation.performed_on)
        )
        session.counted_sets += 1
        if load.load_kg is None:
            continue
        if tracks_load:
            session.offer("load", set_evidence(observation, load, load.load_kg))
        for metric, estimate in (("raw", strength.raw), ("adjusted", strength.rir_adjusted)):
            usable = _normal(estimate)
            if usable is not None:
                session.offer(metric, set_evidence(observation, load, usable.ensemble_kg, usable))

    ordered = sorted(sessions.values(), key=lambda item: (item.performed_on, item.workout_id))
    return GroupSessions(
        key=key,
        sessions=tuple(
            SessionBest(
                workout_id=item.workout_id,
                performed_on=item.performed_on,
                counted_sets=item.counted_sets,
                best_load=item.bests.get("load"),
                best_raw_e1rm=item.bests.get("raw"),
                best_rir_adjusted_e1rm=item.bests.get("adjusted"),
            )
            for item in ordered
        ),
        excluded=tuple(sorted(excluded.items(), key=lambda item: EXCLUSION_ORDER[item[0]])),
    )


def session_bests(
    observations: Iterable[SetObservation],
    *,
    as_of: date,
    window_days: int | None = None,
    start: date | None = None,
    body_mass: BodyMassSeries = NO_BODY_MASS,
    config: ModelConfig = DEFAULT_MODEL,
) -> SessionHistory:
    """Session bests per key for observations dated within the window ending on as_of.

    The window follows the records: N days cover as_of and the N−1 days before it. ``start``
    gives an explicit first day instead and cannot be combined with ``window_days``.
    """
    if window_days is not None and start is not None:
        raise ValueError("Give either a window length or a start date, not both.")
    first = start if start is not None else window_start(as_of, window_days)
    if first is not None and first > as_of:
        raise ValueError("A period cannot start after it ends.")
    grouped = group_by_key(observations, start=first, end=as_of)
    return SessionHistory(
        as_of=as_of,
        window_days=window_days,
        window_start=first,
        model=config,
        groups=tuple(
            group_sessions(key, ordered, body_mass, config) for key, ordered in grouped.items()
        ),
    )


def best_value(entry: RecordEvidence | None) -> Decimal | None:
    return entry.value if entry is not None else None
