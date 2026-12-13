"""Personal records over a reference date and optional calendar window.

Records are recomputed from the supplied observations on every call and are never stored, so an
edited or deleted workout changes the result immediately. Each comparison key is evaluated alone.
"""

from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum

from ast_app.analytics.estimation import E1RMEstimate, SetStrength, set_strength
from ast_app.analytics.model import DEFAULT_MODEL, Confidence, ModelConfig
from ast_app.analytics.observations import (
    NO_BODY_MASS,
    BodyMassSeries,
    ComparisonKey,
    Exclusion,
    LoadBasis,
    SetLoad,
    SetObservation,
    set_exclusion,
    set_load,
)
from ast_app.domain import LoadingConvention


class RecordMetric(StrEnum):
    WEIGHT = "weight"
    SINGLE = "single"
    RAW_E1RM = "raw_e1rm"
    RIR_ADJUSTED_E1RM = "rir_adjusted_e1rm"
    REPS_AT_WEIGHT = "reps_at_weight"
    WEIGHT_AT_REPS = "weight_at_reps"
    SET_VOLUME = "set_volume"
    WORKOUT_EXERCISE_VOLUME = "workout_exercise_volume"
    RELATIVE_STRENGTH = "relative_strength"


class RecordKind(StrEnum):
    MEASURED = "measured"
    ESTIMATED = "estimated"


ESTIMATED_METRICS = frozenset({RecordMetric.RAW_E1RM, RecordMetric.RIR_ADJUSTED_E1RM})
METRIC_ORDER = {metric: index for index, metric in enumerate(RecordMetric)}
EXCLUSION_ORDER = {reason: index for index, reason in enumerate(Exclusion)}


@dataclass(frozen=True, slots=True, kw_only=True)
class RecordEvidence:
    workout_id: str
    performed_on: date
    set_ids: tuple[str, ...]
    value: Decimal
    recorded_weight_kg: Decimal | None = None
    repetitions: int | None = None
    body_mass_kg: Decimal | None = None
    estimate: E1RMEstimate | None = None
    # Workout volume only: recorded weight and repetitions of each set in the workout.
    sets: tuple[tuple[Decimal | None, int], ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class PreviousResult:
    value: Decimal
    performed_on: date
    # The first set or workout that reached the previous value on that date.
    evidence: RecordEvidence


@dataclass(frozen=True, slots=True, kw_only=True)
class PersonalRecord:
    metric: RecordMetric
    at_weight_kg: Decimal | None
    at_repetitions: int | None
    value: Decimal
    holders: tuple[RecordEvidence, ...]
    previous: PreviousResult | None
    # True when the improvement over the previous result comes only from a change in body mass:
    # the recorded weight and repetitions behind both results are the same (DECISIONS 030).
    improvement_from_body_mass_only: bool = False

    @property
    def kind(self) -> RecordKind:
        return RecordKind.ESTIMATED if self.metric in ESTIMATED_METRICS else RecordKind.MEASURED

    @property
    def performed_on(self) -> date:
        """The first date the record value was reached. Later ties are listed in ``holders``."""
        return self.holders[0].performed_on

    @property
    def improvement(self) -> Decimal | None:
        return self.value - self.previous.value if self.previous is not None else None


@dataclass(frozen=True, slots=True, kw_only=True)
class GroupAnalysis:
    key: ComparisonKey
    records: tuple[PersonalRecord, ...]
    strength: tuple[SetStrength, ...]
    excluded: tuple[tuple[Exclusion, int], ...]

    @property
    def load_basis(self) -> LoadBasis:
        return self.key.load_basis


@dataclass(frozen=True, slots=True, kw_only=True)
class Analysis:
    as_of: date
    window_days: int | None
    window_start: date | None
    model: ModelConfig
    groups: tuple[GroupAnalysis, ...]


type CandidateKey = tuple[RecordMetric, Decimal | None, int | None]


def _evidence(
    observation: SetObservation,
    load: SetLoad,
    value: Decimal,
    estimate: E1RMEstimate | None = None,
) -> RecordEvidence:
    return RecordEvidence(
        workout_id=observation.workout_id,
        performed_on=observation.performed_on,
        set_ids=(observation.set_id,),
        value=value,
        recorded_weight_kg=load.recorded_kg,
        repetitions=observation.repetitions,
        body_mass_kg=load.body_mass.body_mass_kg if load.body_mass is not None else None,
        estimate=estimate,
    )


def _evidence_order(entry: RecordEvidence) -> tuple[date, str, tuple[str, ...]]:
    return entry.performed_on, entry.workout_id, entry.set_ids


def _same_recorded_inputs(
    metric: RecordMetric, record: RecordEvidence, previous: RecordEvidence
) -> bool:
    """Whether both results rest on the same recorded weight and repetitions.

    Load records depend on the recorded weight only. Estimates and set volume also depend on the
    repetitions (effective repetitions for the RIR-adjusted estimate). Workout volume compares
    every set. Repetition records and relative strength are never attributed to body mass.
    """
    if metric in {RecordMetric.WEIGHT, RecordMetric.SINGLE, RecordMetric.WEIGHT_AT_REPS}:
        return record.recorded_weight_kg == previous.recorded_weight_kg
    if metric in {RecordMetric.RAW_E1RM, RecordMetric.SET_VOLUME}:
        return (record.recorded_weight_kg, record.repetitions) == (
            previous.recorded_weight_kg,
            previous.repetitions,
        )
    if metric == RecordMetric.RIR_ADJUSTED_E1RM:
        if record.estimate is None or previous.estimate is None:
            return False
        return (record.recorded_weight_kg, record.estimate.effective_repetitions) == (
            previous.recorded_weight_kg,
            previous.estimate.effective_repetitions,
        )
    if metric == RecordMetric.WORKOUT_EXERCISE_VOLUME:
        return Counter(record.sets) == Counter(previous.sets)
    return False


def _summarize(
    key: CandidateKey, evidence: list[RecordEvidence], *, effective_load: bool
) -> PersonalRecord:
    metric, at_weight, at_repetitions = key
    value = max(entry.value for entry in evidence)
    holders = tuple(
        sorted((entry for entry in evidence if entry.value == value), key=_evidence_order)
    )
    earlier = [entry for entry in evidence if entry.performed_on < holders[0].performed_on]
    previous = None
    if earlier:
        best = max(entry.value for entry in earlier)
        first = min((entry for entry in earlier if entry.value == best), key=_evidence_order)
        previous = PreviousResult(value=best, performed_on=first.performed_on, evidence=first)
    # Only an effective load changes with body mass while the recorded inputs stay the same.
    body_mass_only = (
        effective_load
        and previous is not None
        and _same_recorded_inputs(metric, holders[0], previous.evidence)
    )
    return PersonalRecord(
        metric=metric,
        at_weight_kg=at_weight,
        at_repetitions=at_repetitions,
        value=value,
        holders=holders,
        previous=previous,
        improvement_from_body_mass_only=body_mass_only,
    )


def _candidate_order(key: CandidateKey) -> tuple[int, Decimal, int]:
    metric, at_weight, at_repetitions = key
    weight = at_weight if at_weight is not None else Decimal(-1)
    return METRIC_ORDER[metric], weight, at_repetitions if at_repetitions is not None else 0


def _analyze_group(
    key: ComparisonKey,
    observations: list[SetObservation],
    body_mass: BodyMassSeries,
    config: ModelConfig,
) -> GroupAnalysis:
    excluded: Counter[Exclusion] = Counter()
    candidates: dict[CandidateKey, list[RecordEvidence]] = defaultdict(list)
    strengths: list[SetStrength] = []
    workout_volumes: dict[str, list[tuple[SetObservation, Decimal | None]]] = defaultdict(list)
    # With the bodyweight convention the load is the body mass itself, so heaviest-load and
    # relative records would track body mass rather than performance.
    tracks_load = key.loading_convention != LoadingConvention.BODYWEIGHT

    for observation in observations:
        reason = set_exclusion(observation)
        if reason is not None:
            excluded[reason] += 1
            continue
        load = set_load(observation, body_mass)
        strength = set_strength(observation, load, config)
        strengths.append(strength)
        # Group counts are the per-set notes, so each count equals the number of listed sets
        # carrying that note. One set can carry several notes.
        excluded.update(strength.notes)

        repetitions = Decimal(observation.repetitions)
        candidates[(RecordMetric.REPS_AT_WEIGHT, load.recorded_kg, None)].append(
            _evidence(observation, load, repetitions)
        )
        if load.load_kg is None:
            workout_volumes[observation.workout_id].append((observation, None))
            continue

        if tracks_load:
            evidence = _evidence(observation, load, load.load_kg)
            candidates[(RecordMetric.WEIGHT, None, None)].append(evidence)
            if observation.repetitions == 1:
                candidates[(RecordMetric.SINGLE, None, None)].append(evidence)
            candidates[(RecordMetric.WEIGHT_AT_REPS, None, observation.repetitions)].append(
                evidence
            )
            if load.body_mass is not None:
                ratio = load.load_kg / load.body_mass.body_mass_kg
                candidates[(RecordMetric.RELATIVE_STRENGTH, None, None)].append(
                    _evidence(observation, load, ratio)
                )

        volume = load.load_kg * repetitions
        candidates[(RecordMetric.SET_VOLUME, None, None)].append(
            _evidence(observation, load, volume)
        )
        workout_volumes[observation.workout_id].append((observation, volume))

        for metric, estimate in (
            (RecordMetric.RAW_E1RM, strength.raw),
            (RecordMetric.RIR_ADJUSTED_E1RM, strength.rir_adjusted),
        ):
            # Records use normal-confidence estimates only. Low-confidence estimates are listed
            # with the per-set strength results.
            if estimate is not None and estimate.confidence == Confidence.NORMAL:
                candidates[(metric, None, None)].append(
                    _evidence(observation, load, estimate.ensemble_kg, estimate)
                )

    for workout_id, entries in workout_volumes.items():
        # A workout volume is a record candidate only when every set in it has a positive load.
        if any(volume is None for _observation, volume in entries):
            continue
        candidates[(RecordMetric.WORKOUT_EXERCISE_VOLUME, None, None)].append(
            RecordEvidence(
                workout_id=workout_id,
                performed_on=entries[0][0].performed_on,
                set_ids=tuple(observation.set_id for observation, _volume in entries),
                value=sum(
                    (volume for _observation, volume in entries if volume is not None), Decimal(0)
                ),
                sets=tuple(
                    (observation.weight_kg, observation.repetitions) for observation, _ in entries
                ),
            )
        )

    effective_load = key.load_basis == LoadBasis.EFFECTIVE
    records = tuple(
        _summarize(candidate, candidates[candidate], effective_load=effective_load)
        for candidate in sorted(candidates, key=_candidate_order)
    )
    return GroupAnalysis(
        key=key,
        records=records,
        strength=tuple(strengths),
        excluded=tuple(sorted(excluded.items(), key=lambda item: EXCLUSION_ORDER[item[0]])),
    )


def _key_order(key: ComparisonKey) -> tuple[str, str, str, str]:
    return key.exercise_id, key.equipment_id or "", key.loading_convention, key.execution


def analyze(
    observations: Iterable[SetObservation],
    *,
    as_of: date,
    window_days: int | None = None,
    body_mass: BodyMassSeries = NO_BODY_MASS,
    config: ModelConfig = DEFAULT_MODEL,
) -> Analysis:
    """Records and per-set estimates for observations dated within the window ending on as_of.

    A window of N days covers as_of and the N−1 days before it. Without a window, every
    observation up to and including as_of counts. Later observations are ignored.
    """
    if window_days is not None and window_days < 1:
        raise ValueError("A record window must contain at least one day.")
    window_start = as_of - timedelta(days=window_days - 1) if window_days is not None else None
    grouped: dict[ComparisonKey, list[SetObservation]] = defaultdict(list)
    seen: set[str] = set()
    for observation in observations:
        if observation.set_id in seen:
            raise ValueError("Each set observation must appear once.")
        seen.add(observation.set_id)
        if observation.performed_on > as_of:
            continue
        if window_start is not None and observation.performed_on < window_start:
            continue
        grouped[observation.key].append(observation)

    groups = []
    for key in sorted(grouped, key=_key_order):
        ordered = sorted(
            grouped[key],
            key=lambda item: (item.performed_on, item.workout_id, item.order, item.set_id),
        )
        groups.append(_analyze_group(key, ordered, body_mass, config))
    return Analysis(
        as_of=as_of,
        window_days=window_days,
        window_start=window_start,
        model=config,
        groups=tuple(groups),
    )
