"""Next-session targets by double progression with conservative rules (``ast-progression-v6``).

For one comparison group, the rules read the group's sessions up to a reference date and return a
target (load, sets, repetition range and aim, target RIR, warm-ups) with reason codes. The rules
are in METHODOLOGY "V0.3 adaptive progression". In short, the first match wins:

1. fewer than two sessions: insufficient data;
2. discomfort of 2 or more in the last session: hold;
3. a break longer than max(28, 2 × T) days, T being the group's rhythm: 90 % of the lower of the
   working load and the e1RM load, at least one minimum step below the working load;
3a. a gap longer than max(14, 1.5 × T) days: the rules below without a load increase;
3b. two sessions in a row in which no working set had a repetition: one available step less load;
4. a range other than that of the last session, which lies outside it, or history far outside the
   range: recalibrate from the estimated one-repetition maximum, in some training profiles with a
   limited rise. A result above the range gets at least what rules 5 to 8 give for it;
5. every working set at the top of the range: more load (held once when each set had RIR <= 1). A
   next load a third heavier or more, where the estimate does not allow the lower end of the range,
   waits: the load stays and the repetitions go on rising above the range, to 20 at most;
6. two sessions in a row below the range at the same load: about 5 % less load;
7. one session below the range: hold;
8. otherwise: one more repetition, up to the top, never below the bottom.

Repetitions decide; RIR only makes a rule more careful, and a missing RIR never counts as 0.

A session of a lighter week is set aside, unless it was an ordinary one all the same
(``set_lighter_aside``, DECISIONS 105). The rules then go on from the last ordinary session. Only the
days without the exercise and a recorded discomfort are read from every session.
"""

import statistics
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_FLOOR, Decimal
from enum import StrEnum

from ast_app.analytics.estimation import brzycki, epley, estimate_e1rm
from ast_app.analytics.loads import (
    DeviceProfile,
    LoadChoice,
    LoadScale,
    at_or_easier,
    easier,
    harder,
    is_harder,
    load_scale,
    min_step,
    one_step_easier,
)
from ast_app.analytics.model import (
    DEFAULT_MODEL,
    DEFAULT_PROGRESSION_CONFIG,
    Confidence,
    ModelConfig,
    ProgressionConfig,
)
from ast_app.analytics.observations import (
    BODY_MASS_CONVENTIONS,
    NO_BODY_MASS,
    BodyMassMeasurement,
    BodyMassSeries,
    ComparisonKey,
    Exclusion,
    SetObservation,
    group_by_key,
    lifted_load,
    observation_order,
    recorded_load,
    set_load,
)
from ast_app.domain import EquipmentType, LoadingConvention, Mechanics, SetStatus, SetType

WORKING_TYPES = frozenset({SetType.WORKING, SetType.AMRAP})
JUDGED_STATUSES = frozenset({SetStatus.COMPLETED, SetStatus.FAILED})
ParamValue = int | str | bool | Decimal | None
# Two loads that differ by less, in kg, are the same: a third of 6 kg has no end as a decimal.
ROUNDING_ERROR = Decimal("1e-9")


class Action(StrEnum):
    UNAVAILABLE = "unavailable"
    INSUFFICIENT_DATA = "insufficient_data"
    HOLD_DISCOMFORT = "hold_discomfort"
    RECALIBRATE_BREAK = "recalibrate_break"
    RECALIBRATE = "recalibrate"
    HOLD_EFFORT = "hold_effort"
    INCREASE_LOAD = "increase_load"
    TOP_NO_LOAD = "top_no_load"
    DECREASE_LOAD = "decrease_load"
    HOLD_DECLINE = "hold_decline"
    HOLD_SINGLE_WEAKER = "hold_single_weaker"
    INCREASE_REPS = "increase_reps"
    HOLD_AFTER_GAP = "hold_after_gap"


# Actions without a target.
NO_TARGET = frozenset({Action.UNAVAILABLE, Action.INSUFFICIENT_DATA})


class RangeSource(StrEnum):
    USER = "user"
    EXERCISE_DEFAULT = "exercise_default"
    DEFAULT = "default"


@dataclass(frozen=True, slots=True)
class RepRange:
    low: int
    high: int
    source: RangeSource = RangeSource.DEFAULT

    @property
    def bounds(self) -> tuple[int, int]:
        return self.low, self.high


@dataclass(frozen=True, slots=True, kw_only=True)
class ExerciseProfile:
    """Catalog metadata that the rules read: the default equipment type and the mechanics."""

    equipment_type: EquipmentType = EquipmentType.UNKNOWN
    mechanics: Mechanics = Mechanics.UNKNOWN


UNKNOWN_EXERCISE = ExerciseProfile()


@dataclass(frozen=True, slots=True)
class Reason:
    """A reason code with parameters. The interface turns it into text, so copy stays local."""

    code: str
    params: tuple[tuple[str, ParamValue], ...] = ()

    @property
    def values(self) -> dict[str, ParamValue]:
        return dict(self.params)


def reason(code: str, **params: ParamValue) -> Reason:
    return Reason(code, tuple(params.items()))


@dataclass(frozen=True, slots=True)
class WarmUp:
    load_kg: Decimal
    repetitions: int


@dataclass(frozen=True, slots=True, kw_only=True)
class Target:
    """Load in the recorded convention (None for bodyweight), sets, range, aim and target RIR."""

    load_kg: Decimal | None
    sets: int
    rep_low: int
    rep_high: int
    target_reps: int
    target_rir: Decimal
    warm_ups: tuple[WarmUp, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class Session:
    """One workout of the group with at least one working set."""

    workout_id: str
    performed_on: date
    # Every set of the group in this workout, in recorded order.
    sets: tuple[SetObservation, ...]
    working: tuple[SetObservation, ...]
    # The recorded weight most working sets share (the larger one on a tie); None for bodyweight.
    working_load: Decimal | None
    # The working sets at the working load: the sets the rules judge.
    at_load: tuple[SetObservation, ...]
    discomfort: int | None

    @property
    def repetitions(self) -> tuple[int, ...]:
        return tuple(item.repetitions for item in self.at_load)

    @property
    def median_repetitions(self) -> Decimal:
        return statistics.median(Decimal(value) for value in self.repetitions)

    @property
    def lighter(self) -> bool:
        """Done in a lighter week."""
        return any(item.lighter for item in self.sets)

    @property
    def order(self) -> tuple[date, str]:
        return self.performed_on, self.workout_id


@dataclass(frozen=True, slots=True, kw_only=True)
class Rhythm:
    """The group's usual spacing T and the thresholds derived from it."""

    gaps: tuple[int, ...]
    days: Decimal
    gap_after: Decimal
    break_after: Decimal
    active_until: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class Estimate:
    """The e1RM behind a recalibration: median raw ensemble of the last session's sets."""

    e1rm_kg: Decimal
    confidence: Confidence
    sets: int
    repetitions: int
    load_kg: Decimal
    body_mass: BodyMassMeasurement | None


@dataclass(frozen=True, slots=True, kw_only=True)
class Recommendation:
    key: ComparisonKey
    as_of: date
    version: str
    action: Action
    target: Target | None
    reasons: tuple[Reason, ...]
    rep_range: RepRange
    previous_range: tuple[int, int] | None
    # Newest first: every session of the group up to as_of that the rules read.
    sessions: tuple[Session, ...]
    rhythm: Rhythm
    days_since_last: int | None
    active: bool
    scale: LoadScale | None = None
    min_step_kg: Decimal | None = None
    estimate: Estimate | None = None
    body_mass: BodyMassMeasurement | None = None
    ignored_rir_sets: tuple[str, ...] = field(default=())
    # Newest first: the sessions of lighter weeks that are no part of ``sessions``.
    aside: tuple[Session, ...] = field(default=())
    # Newest first: the sessions after the one that the caller chose to go on from.
    passed_over: tuple[Session, ...] = field(default=())
    # The session whose discomfort the rules read, not always the one they go on from.
    session_of_discomfort: Session | None = None

    @property
    def last_session(self) -> Session | None:
        return self.sessions[0] if self.sessions else None

    @property
    def zero_margin_kg(self) -> Decimal | None:
        """For a target of 0 kg (no added load or assistance), the band an outcome may differ by.

        Ten percent of 0 is 0, so the band is the lightest available load at least one minimum
        step above 0: 2.5 kg on the default grid with a 2 kg step.
        """
        target = self.target
        if target is None or target.load_kg != 0 or self.scale is None:
            return None
        if self.min_step_kg is None:
            return None
        return self.scale.at_least(self.min_step_kg) or self.min_step_kg

    @property
    def input_workout_ids(self) -> tuple[str, ...]:
        """Workouts the rules read: the latest sessions and every session on the reference date.

        The outcome is the first later session of the group that is not one of these.
        """
        latest = self.sessions[:3]
        # One of a lighter week too: when the week is undone, it is still from before the target.
        every = (*self.sessions, *self.aside, *self.passed_over)
        same_day = [item for item in every if item.performed_on >= self.as_of]
        ordered = dict.fromkeys(item.workout_id for item in (*latest, *same_day))
        return tuple(ordered)


def resolve_rep_range(
    exercise_id: str,
    user_ranges: Mapping[str, tuple[int, int]],
    config: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG,
) -> RepRange:
    """The user's range for the exercise, else its configured default, else the general one."""
    if exercise_id in user_ranges:
        low, high = user_ranges[exercise_id]
        return RepRange(low, high, RangeSource.USER)
    for configured, low, high in config.exercise_rep_ranges:
        if configured == exercise_id:
            return RepRange(low, high, RangeSource.EXERCISE_DEFAULT)
    low, high = config.default_rep_range
    return RepRange(low, high, RangeSource.DEFAULT)


@dataclass(frozen=True, slots=True, kw_only=True)
class SavedRange:
    """The range of a saved target, and what tells whether it was saved before a session."""

    bounds: tuple[int, int]
    generated_on: date
    input_workout_ids: frozenset[str]

    def before(self, session: Session) -> bool:
        """Whether the session came later, as the one that judges the target does."""
        return (
            session.performed_on >= self.generated_on
            and session.workout_id not in self.input_workout_ids
        )


def range_at(saved: Sequence[SavedRange], session: Session) -> tuple[int, int] | None:
    """The range that a session was done in, as far as the saved targets tell. Oldest first.

    That is the range of the last target saved before the session, or of the first one after it. A
    later one says nothing about the session: if the newest counted, saving alone would take a
    change of the range as done and give another target than the saved one.
    """
    earlier = [item.bounds for item in saved if item.before(session)]
    if earlier:
        return earlier[-1]
    return saved[0].bounds if saved else None


def usable_rir(observation: SetObservation) -> Decimal | None:
    """The recorded RIR when it is valid and agrees with the failure flag, else None."""
    rir = observation.rir
    if rir is None:
        return None
    if not Decimal(0) <= rir <= 10 or rir * 2 != (rir * 2).to_integral_value():
        return None
    if observation.muscular_failure and rir > 0:
        return None
    return rir


def rir_ignored(observation: SetObservation) -> bool:
    return observation.rir is not None and usable_rir(observation) is None


def low_effort_reserve(observation: SetObservation, limit: Decimal) -> bool | None:
    """True when the set ended at RIR <= limit or at failure, None when effort is unknown."""
    if observation.muscular_failure:
        return True
    rir = usable_rir(observation)
    return None if rir is None else rir <= limit


def _working_load(working: Iterable[SetObservation]) -> Decimal | None:
    loads = [item.weight_kg for item in working if item.weight_kg is not None]
    if not loads:
        return None
    # Most sessions have one load, and a long history has thousands of sessions.
    if loads.count(loads[0]) == len(loads):
        return loads[0]
    counts = Counter(loads)
    return max(counts, key=lambda weight: (counts[weight], weight))


def build_sessions(observations: Iterable[SetObservation], as_of: date) -> tuple[Session, ...]:
    """Sessions of one group up to as_of, newest first. Each needs at least one working set."""
    by_workout: dict[str, list[SetObservation]] = {}
    for observation in sorted(observations, key=observation_order):
        if observation.performed_on > as_of:
            continue
        by_workout.setdefault(observation.workout_id, []).append(observation)
    sessions = []
    for workout_id, sets in by_workout.items():
        working = tuple(
            [
                item
                for item in sets
                if item.set_type in WORKING_TYPES and item.status in JUDGED_STATUSES
            ]
        )
        if not working:
            continue
        load = _working_load(working)
        at_load = working if load is None else tuple([i for i in working if i.weight_kg == load])
        discomfort = [item.discomfort for item in sets if item.discomfort is not None]
        sessions.append(
            Session(
                workout_id=workout_id,
                performed_on=sets[0].performed_on,
                sets=tuple(sets),
                working=working,
                working_load=load,
                at_load=at_load,
                discomfort=max(discomfort) if discomfort else None,
            )
        )
    sessions.sort(key=lambda item: item.order, reverse=True)
    return tuple(sessions)


def session_of_discomfort(newest: Session, aside: Sequence[Session]) -> Session:
    """The session whose discomfort counts: the newest one, or a later lighter one with more of it.

    ``aside`` holds sessions of lighter weeks, newest first. A warning is never set aside.
    """
    later = [item for item in aside[:1] if item.order > newest.order]
    return max((newest, *later), key=lambda item: (item.discomfort or 0, item.order))


def set_lighter_aside(
    sessions: tuple[Session, ...], config: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG
) -> tuple[tuple[Session, ...], tuple[Session, ...]]:
    """The sessions that the rules read, and those of lighter weeks that they do not. Newest first.

    A session of a lighter week is read when it was an ordinary one: with the usual number of sets, and
    a harder load than the last ordinary session or more repetitions in the weakest set at the same
    load. The first session of all is read too, as there is nothing else to go on from. Only earlier
    sessions decide about one, so a later workout never changes what an earlier one meant.
    """
    if not any(item.lighter for item in sessions):
        return sessions, ()
    read: list[Session] = []
    aside: list[Session] = []
    for session in reversed(sessions):
        ordinary = not session.lighter or _was_ordinary(session, tuple(reversed(read)), config)
        (read if ordinary else aside).append(session)
    return tuple(reversed(read)), tuple(reversed(aside))


def _was_ordinary(session: Session, before: tuple[Session, ...], config: ProgressionConfig) -> bool:
    if not before:
        return True
    last = before[0]
    if len(session.at_load) < typical_sets(before, config):
        return False
    now, then = session.working_load, last.working_load
    if now == then:
        return min(session.repetitions) > min(last.repetitions)
    if now is None or then is None:
        return False
    inverted = session.sets[0].key.loading_convention == LoadingConvention.ASSISTANCE
    return now < then if inverted else now > then


def workouts_set_aside(
    observations: Iterable[SetObservation], config: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG
) -> frozenset[str]:
    """The workouts of lighter weeks whose sets of this one group say nothing about a trend."""
    own = list(observations)
    marked = {item.workout_id for item in own if item.lighter}
    if not marked:
        return frozenset()
    read, _aside = set_lighter_aside(build_sessions(own, date.max), config)
    return frozenset(marked - {item.workout_id for item in read})


def group_rhythm(sessions: Iterable[Session], as_of: date, config: ProgressionConfig) -> Rhythm:
    """T: the median of the last gaps between distinct training dates before as_of."""
    dates = sorted({item.performed_on for item in sessions if item.performed_on < as_of})
    gaps = tuple((later - earlier).days for earlier, later in zip(dates, dates[1:], strict=False))
    recent = gaps[-config.rhythm_gaps :] if gaps else ()
    if len(recent) < config.min_rhythm_gaps:
        days = Decimal(config.default_rhythm_days)
    else:
        days = statistics.median(Decimal(gap) for gap in recent)
    return Rhythm(
        gaps=recent,
        days=days,
        gap_after=max(Decimal(config.gap_days), config.gap_factor * days),
        break_after=max(Decimal(config.break_days), config.break_factor * days),
        active_until=max(Decimal(config.active_days), config.active_factor * days),
    )


def typical_sets(sessions: tuple[Session, ...], config: ProgressionConfig) -> int:
    """The most common count of judged sets in the latest sessions; the latest on a tie."""
    recent = sessions[: config.set_count_sessions]
    counts = Counter(len(item.at_load) for item in recent)
    best = max(counts.values())
    for item in recent:
        if counts[len(item.at_load)] == best:
            return len(item.at_load)
    raise AssertionError("unreachable")


def _ensemble_factor(repetitions: Decimal) -> Decimal:
    one = Decimal(1)
    return (epley(one, repetitions) + brzycki(one, repetitions)) / 2


def _both_lifted(
    convention: LoadingConvention,
    last: Decimal,
    following: Decimal,
    measurement: BodyMassMeasurement | None,
) -> tuple[Decimal, Decimal] | None:
    """What two recorded loads weigh. None without a body mass where it counts."""
    mass = Decimal(0)
    if convention in BODY_MASS_CONVENTIONS:
        if measurement is None:
            return None
        mass = measurement.body_mass_kg
    now = lifted_load(convention, last, mass)
    return None if now <= 0 else (now, lifted_load(convention, following, mass))


def _is_far(
    convention: LoadingConvention, last: Decimal, following: Decimal, config: ProgressionConfig
) -> bool:
    """Whether a next load is a very large step. With a load per side nobody knows the share."""
    part, whole = config.far_step_share
    return convention != LoadingConvention.PER_SIDE and (following - last) * whole >= last * part


# Action, load, repetitions to aim for and sets.
Decision = tuple[Action, Decimal | None, int, int]


@dataclass(slots=True)
class _Context:
    key: ComparisonKey
    as_of: date
    rep_range: RepRange
    sessions: tuple[Session, ...]
    scale: LoadScale
    exercise: ExerciseProfile
    body_mass: BodyMassSeries
    config: ProgressionConfig
    strength: ModelConfig
    reasons: list[Reason]
    # Sessions of lighter weeks after the last one that the rules read, newest first.
    aside: tuple[Session, ...] = ()
    # Later sessions that belong to another range, newest first.
    passed_over: tuple[Session, ...] = ()
    # Every session of the group that belongs to another range. The rules read only their days.
    others: tuple[Session, ...] = ()
    # The session whose discomfort counts.
    hurt: Session | None = None
    # On how many days the exercise was done again when a time off is over.
    back_after: int = 0
    previous_range: tuple[int, int] | None = None
    estimate: Estimate | None = None
    used_mass: BodyMassMeasurement | None = None

    @property
    def last(self) -> Session:
        return self.sessions[0]

    @property
    def previous(self) -> Session:
        return self.sessions[1]

    @property
    def load(self) -> Decimal | None:
        return self.last.working_load

    @property
    def convention(self) -> LoadingConvention:
        return self.key.loading_convention

    @property
    def step(self) -> Decimal:
        return min_step(self.scale.equipment_type, self.load or Decimal(0), self.config)

    def top(self, session: Session) -> bool:
        return all(value >= self.rep_range.high for value in session.repetitions)

    def below(self, session: Session) -> bool:
        reps = session.repetitions
        return sum(value < self.rep_range.low for value in reps) * 2 >= len(reps)

    def far_above(self, session: Session) -> bool:
        return session.median_repetitions >= self.rep_range.high + self.config.far_above_margin

    def above(self, session: Session) -> bool:
        """Whether a result outside the range is one above it: its top or more, or no set below it."""
        return min(session.repetitions) >= self.rep_range.low or self.far_above(session)

    def far_below(self, session: Session) -> bool:
        return session.median_repetitions <= self.rep_range.low - self.config.far_below_margin

    def inside(self, session: Session) -> bool:
        low, high = self.rep_range.bounds
        return all(low <= value <= high for value in session.repetitions)

    @property
    def nothing_but_zeros(self) -> bool:
        """Whether no working set of the last two sessions had a repetition, whatever its load."""
        return (
            len(self.sessions) > 1
            and self.two_ordinary
            and all(item.repetitions == 0 for s in self.sessions[:2] for item in s.working)
        )

    @property
    def two_ordinary(self) -> bool:
        """Whether two weaker sessions in a row may lower a load: neither is of a lighter week."""
        return not (self.last.lighter or self.previous.lighter)

    @property
    def discomfort(self) -> int | None:
        return self.hurt.discomfort if self.hurt is not None else None

    @property
    def days_without(self) -> int:
        """The longest time without the exercise since the last session that the rules go on from.

        Lighter sessions and those of another line are training, so they make no break. They also do
        not hide one: after two months off, one light day does not bring back the old heavy load. Once
        the exercise was done on ``back_after`` days since, a time off is over. Lighter sessions do not
        count for that.
        """
        newest = self.last.performed_on
        since = (item.performed_on for item in (*self.aside, *self.others))
        ordered = sorted({newest, self.as_of, *(day for day in since if day > newest)})
        done = {item.performed_on for item in self.others if not item.lighter}
        gaps = [
            (b - a).days
            for a, b in zip(ordered, ordered[1:], strict=False)
            if sum(day >= b for day in done) < self.back_after
        ]
        return max(gaps, default=0)

    def mass(self) -> BodyMassMeasurement | None:
        """Body mass of the last session, used to convert effective loads back to recorded ones."""
        return self.body_mass.on(self.last.performed_on)

    def effective(self, recorded: Decimal, mass: Decimal) -> Decimal:
        return lifted_load(self.convention, recorded, mass)

    def recorded(self, effective: Decimal, mass: Decimal) -> Decimal:
        return recorded_load(self.convention, effective, mass)

    def reduced(self, share: Decimal, base: Decimal | None = None) -> LoadChoice:
        """A base (the working load by default) reduced by a share of its comparable load.

        The result is a cut: at least one minimum step easier than the working load.
        """
        load = self.load
        assert load is not None
        base = load if base is None else base
        if self.convention in BODY_MASS_CONVENTIONS:
            measurement = self.mass()
            if measurement is None:
                self.reasons.append(reason("no_body_mass_step", step_kg=self.step))
                return easier(self.scale, load, load, self.step)
            self.used_mass = measurement
            wanted_effective = self.effective(base, measurement.body_mass_kg) * (1 - share)
            wanted = self.recorded(wanted_effective, measurement.body_mass_kg)
        else:
            wanted = base * (1 - share)
        return easier(self.scale, load, wanted, self.step)

    def estimate_load(self) -> LoadChoice | None:
        """The e1RM load rounded to an available load not harder than it, or None."""
        wanted = self.estimated_load()
        return None if wanted is None else at_or_easier(self.scale, wanted)

    def estimated_load(self) -> Decimal | None:
        """The load for the lower bound plus a reserve, from the last session's raw e1RM.

        A recorded value, not yet rounded to an available load, but without the rest of a division:
        80 kg x 10 give 80 kg for 10 repetitions. None, with the reason, when there is no estimate.
        """
        estimates = []
        missing_mass = False
        for observation in self.last.at_load:
            if observation.repetitions < 1:
                continue
            load = set_load(observation, self.body_mass)
            if load.load_kg is None:
                missing_mass = missing_mass or load.unavailable == Exclusion.NO_BODY_MASS
                continue
            found = estimate_e1rm(load.load_kg, Decimal(observation.repetitions), self.strength)
            if found is not None:
                estimates.append((found, load.body_mass))
        if not estimates:
            why = "no_body_mass" if missing_mass else "above_estimation_range"
            if max(self.last.repetitions) < 1:
                why = "no_repetitions"
            self.reasons.append(reason("no_estimate", why=why))
            return None
        e1rm = statistics.median(item.ensemble_kg for item, _ in estimates)
        low_confidence = any(item.confidence == Confidence.LOW for item, _ in estimates)
        aim = self.rep_range.low + self.config.recalibration_reserve_reps
        wanted_effective = e1rm / _ensemble_factor(Decimal(aim))
        mass = estimates[0][1]
        self.estimate = Estimate(
            e1rm_kg=e1rm,
            confidence=Confidence.LOW if low_confidence else Confidence.NORMAL,
            sets=len(estimates),
            repetitions=aim,
            load_kg=wanted_effective,
            body_mass=mass,
        )
        self.reasons.append(
            reason(
                "e1rm_estimate",
                e1rm_kg=e1rm,
                sets=len(estimates),
                repetitions=aim,
                confidence=self.estimate.confidence.value,
            )
        )
        if self.convention in BODY_MASS_CONVENTIONS:
            assert mass is not None
            self.used_mass = mass
            wanted_effective = self.recorded(wanted_effective, mass.body_mass_kg)
        return wanted_effective.quantize(ROUNDING_ERROR)

    def limited_rise(self, load: Decimal) -> Decimal:
        """A recalibrated load, at most ``recalibration_max_rise`` or one step above the last one.

        The estimate reads more repetitions than the new range has, so the whole difference in one
        session would be a jump. The rest follows from the next sessions.
        """
        share, last = self.config.recalibration_max_rise, self.load
        if share is None or last is None or not is_harder(self.scale, load, last):
            return load
        mass = self.used_mass.body_mass_kg if self.used_mass is not None else Decimal(0)
        wanted = self.recorded(self.effective(last, mass) * (1 + share), mass)
        most = at_or_easier(self.scale, wanted).load_kg
        if most is None or not is_harder(self.scale, most, last):
            most = harder(self.scale, last, self.step).load_kg
        if most is None or not is_harder(self.scale, load, most):
            return load
        self.reasons.append(reason("rise_limited", load_kg=most, share=share))
        return most

    def lifted(self, load: Decimal) -> tuple[Decimal, Decimal] | None:
        """What the last load and another one weigh, with the body mass where it counts."""
        assert self.load is not None
        return _both_lifted(self.convention, self.load, load, self.mass())

    def note_large_step(self, load: Decimal) -> None:
        """Say that a next load far above the last one may cost repetitions at first."""
        found = self.lifted(load)
        if found is None:
            return
        share = found[1] / found[0] - 1
        if share >= self.config.large_step_share:
            self.reasons.append(reason("large_step", share=share.quantize(Decimal("0.01"))))

    def far_step(self, load: Decimal) -> Reason | None:
        """Why a next load has to wait, with the repetitions in every set that end the wait.

        Only a load that is a third heavier or more waits, and only until the estimate of the weakest
        set allows the lower end of the range there. The formula goes on above the 15 repetitions up
        to which AST shows an estimate, because it only says here how far to go. The last number is
        the end of the wait, whatever the formula says. A load per side leaves the bar or the sled
        out, so nobody knows how much heavier the next one is.
        """
        far = self.end_of_wait(load)
        if far is None or min(self.last.repetitions) >= far.values["repetitions"]:  # type: ignore[operator]
            return None
        return far

    def end_of_wait(self, load: Decimal) -> Reason | None:
        """The same, also when the last session has the repetitions. None when no step is that large."""
        found = self.lifted(load)
        if found is None or not _is_far(self.convention, *found, self.config):
            return None
        last, following = found
        low, end = self.rep_range.low, self.config.far_step_max_reps
        # 6 kg x 10 are 8 kg for one repetition, and not a rounding error less.
        wanted = following * _ensemble_factor(Decimal(low)) - ROUNDING_ERROR
        enough = (n for n in range(1, end + 1) if last * _ensemble_factor(Decimal(n)) >= wanted)
        needed = next(enough, None)
        return reason(
            "next_load_far",
            load_kg=load,
            share=(following / last - 1).quantize(Decimal("0.01")),
            low=low,
            repetitions=end if needed is None else needed,
            estimated=needed is not None,
        )

    def next_far(self) -> Reason | None:
        """``end_of_wait`` for the next load after a session at the top."""
        if self.load is None or not self.top(self.last):
            return None
        following = harder(self.scale, self.load, self.step).load_kg
        return None if following is None else self.end_of_wait(following)

    def held_aim(self, aim: int) -> int:
        """The repetitions of a load that is held although the last session was at the top.

        Before a very large step they are those of the last session, at most as many as the page asks
        for. Back at the top of the range, the way to the next load would begin again.
        """
        far = self.next_far()
        if far is None:
            return aim
        return max(aim, min(min(self.last.repetitions), far.values["repetitions"]))  # type: ignore[type-var]

    def far_wait(self) -> Reason | None:
        """The same for the next load after the last session, when that was at the top."""
        far = self.next_far()
        return None if far is None else self.far_step(far.values["load_kg"])  # type: ignore[arg-type]

    def a_step_harder(self, load: Decimal) -> bool:
        """Whether an estimated load is at least the next one. A closer one is no step of its own."""
        following = (
            harder(self.scale, self.load, self.step).load_kg if self.load is not None else None
        )
        return following is not None and not is_harder(self.scale, following, load)

    def wait_for(self, far: Reason, sets: int) -> Decision:
        """The same load and one more repetition, on the way to those of ``far_step``."""
        needed = far.values["repetitions"]
        assert isinstance(needed, int)
        # Below ``needed``, because otherwise there is nothing to wait for.
        aim = min(self.last.repetitions) + 1
        self.reasons += [
            far,
            reason("add_reps", aim=aim, high=needed, sessions_at_load=self.sessions_at_load),
        ]
        return Action.INCREASE_REPS, self.load, aim, sets

    @property
    def sessions_at_load(self) -> int:
        """How many of the last sessions in a row had the load of the last one."""
        found = 0
        for session in self.sessions:
            if session.working_load != self.last.working_load:
                break
            found += 1
        return found

    def note(self, choice: LoadChoice) -> None:
        if choice.note == "below_smallest_available":
            self.reasons.append(reason("below_smallest_available", load_kg=choice.load_kg))


def warm_ups_for(
    load: Decimal | None,
    *,
    convention: LoadingConvention,
    equipment_type: EquipmentType,
    mechanics: Mechanics,
    config: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG,
) -> tuple[WarmUp, ...]:
    if (
        load is None
        or equipment_type != EquipmentType.BARBELL
        or mechanics != Mechanics.COMPOUND
        or convention != LoadingConvention.TOTAL
        or load < config.warm_up_min_load_kg
    ):
        return ()
    scheme = list(config.warm_up_sets)
    if load >= config.warm_up_heavy_from_kg:
        scheme.append(config.warm_up_heavy_set)
    sets: list[WarmUp] = []
    step = config.warm_up_step_kg
    for share, repetitions in scheme:
        value = (load * share / step).to_integral_value(rounding=ROUND_FLOOR) * step
        value = max(value, config.bar_kg)
        if value >= load or any(item.load_kg == value for item in sets):
            continue
        sets.append(WarmUp(value, repetitions))
    return tuple(sets)


def next_load_is_far(
    session: Session,
    sessions: Iterable[Session],
    *,
    exercise: ExerciseProfile = UNKNOWN_EXERCISE,
    device: DeviceProfile | None = None,
    body_mass: BodyMassSeries = NO_BODY_MASS,
    config: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG,
) -> bool:
    """Whether AST asks for repetitions above the range at the load of this session.

    ``sessions`` are all of the group, because a load that was used is there.
    """
    load, convention = session.working_load, session.sets[0].key.loading_convention
    if load is None or convention == LoadingConvention.UNKNOWN:
        return False
    used = (item.weight_kg for found in sessions for item in found.working)
    scale = load_scale(
        convention=convention,
        exercise_type=exercise.equipment_type,
        device=device,
        history_kg=(item for item in used if item is not None),
        config=config,
    )
    following = harder(scale, load, min_step(scale.equipment_type, load, config)).load_kg
    if following is None:
        return False
    found = _both_lifted(convention, load, following, body_mass.on(session.performed_on))
    return found is not None and _is_far(convention, *found, config)


def recommend_next(
    key: ComparisonKey,
    observations: Iterable[SetObservation],
    *,
    as_of: date,
    rep_range: RepRange,
    exercise: ExerciseProfile = UNKNOWN_EXERCISE,
    device: DeviceProfile | None = None,
    previous_range: tuple[int, int] | None = None,
    saved_ranges: Sequence[SavedRange] = (),
    body_mass: BodyMassSeries = NO_BODY_MASS,
    config: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG,
    strength: ModelConfig = DEFAULT_MODEL,
    from_first: bool = False,
    start_from: str | None = None,
    elsewhere: Iterable[SetObservation] = (),
    back_after: int = 0,
) -> Recommendation:
    """The next-session target of one group from its observations up to as_of.

    ``previous_range`` is the range that the last session was done in. When the caller does not know
    it, the ``saved_ranges`` of the group's saved targets tell it.

    With ``from_first``, a single session is enough: its result gives the load of the second one,
    by the rule for a changed range (own plans, DECISIONS 093). From two sessions on it changes
    nothing.

    ``start_from`` is the workout to go on from, one that the rules read, when the later ones belong
    to another range (own plans, DECISIONS 114). Of them the newest one still tells a discomfort.

    ``elsewhere`` holds the sets of the group that belong to other lines of an own plan. The rules read
    only their days: who did the exercise in another range in that time had no break (DECISIONS 115).
    ``back_after`` is how often one round of the plan has the exercise. A time off is over after so many
    days with it, at least ``back_after_days``.
    """
    # Of one read, equal keys are one object, which is the quicker question.
    own = [item for item in observations if item.key is key or item.key == key]
    if len({item.set_id for item in own}) != len(own):
        raise ValueError("Each set observation must appear once.")
    every = build_sessions(own, as_of)
    sessions, aside = set_lighter_aside(every, config)
    others = build_sessions((item for item in elsewhere if item.key == key), as_of)
    # The rhythm from before a lighter week judges the time around it. With the lighter sessions, a
    # long time without the exercise would count as a gap of its own rhythm and hide the break.
    week = [item for item in aside if item.order > sessions[0].order]
    rhythm = group_rhythm((item for item in every if item not in week), as_of, config)
    passed_over: tuple[Session, ...] = ()
    if start_from is not None:
        first = [item.workout_id for item in sessions].index(start_from)
        passed_over, sessions = sessions[:first], sessions[first:]
    since = tuple(item for item in aside if item.order > sessions[0].order)
    if previous_range is None and sessions:
        previous_range = range_at(saved_ranges, sessions[0])
    hurt = None
    if sessions:
        hurt = session_of_discomfort((*passed_over, *sessions)[0], aside)
    days = (as_of - every[0].performed_on).days if every else None
    ignored = tuple(
        item.set_id for session in sessions for item in session.working if rir_ignored(item)
    )
    base = {
        "key": key,
        "as_of": as_of,
        "version": config.version,
        "rep_range": rep_range,
        "previous_range": previous_range,
        "sessions": sessions,
        "rhythm": rhythm,
        "days_since_last": days,
        "active": days is not None and days <= rhythm.active_until,
        "ignored_rir_sets": ignored,
        "aside": aside,
        "passed_over": passed_over,
        "session_of_discomfort": hurt,
    }
    left_out = (reason("lighter_sessions", sessions=len(since)),) if since else ()
    if key.loading_convention == LoadingConvention.UNKNOWN:
        return Recommendation(
            action=Action.UNAVAILABLE, target=None, reasons=(reason("unknown_convention"),), **base
        )
    if len(sessions) < (1 if from_first else config.min_sessions):
        found = reason(
            "insufficient_sessions", sessions=len(sessions), required=config.min_sessions
        )
        return Recommendation(
            action=Action.INSUFFICIENT_DATA, target=None, reasons=(found, *left_out), **base
        )
    # Loads that were used are there, also those of the sessions that are passed over.
    loads = (item.weight_kg for s in (*passed_over, *sessions) for item in s.working)
    scale = load_scale(
        convention=key.loading_convention,
        exercise_type=exercise.equipment_type,
        device=device,
        history_kg=(load for load in loads if load is not None),
        config=config,
    )
    ctx = _Context(
        key=key,
        as_of=as_of,
        rep_range=rep_range,
        sessions=sessions,
        scale=scale,
        exercise=exercise,
        body_mass=body_mass,
        config=config,
        strength=strength,
        reasons=[],
        aside=since,
        passed_over=passed_over,
        others=(*passed_over, *others),
        hurt=hurt,
        back_after=max(back_after, config.back_after_days),
        previous_range=previous_range,
    )
    if ignored:
        ctx.reasons.append(reason("rir_ignored", sets=len(ignored)))
    action, load, aim, sets = _decide(ctx, ctx.days_without, rhythm)
    ctx.reasons += left_out
    if action in NO_TARGET:
        return Recommendation(
            action=action,
            target=None,
            reasons=tuple(ctx.reasons),
            scale=scale,
            estimate=ctx.estimate,
            body_mass=ctx.used_mass,
            **base,
        )
    target = Target(
        load_kg=load,
        sets=sets,
        rep_low=rep_range.low,
        rep_high=rep_range.high,
        target_reps=aim,
        target_rir=config.target_rir,
        warm_ups=warm_ups_for(
            load,
            convention=ctx.convention,
            equipment_type=scale.equipment_type,
            mechanics=exercise.mechanics,
            config=config,
        ),
    )
    return Recommendation(
        action=action,
        target=target,
        reasons=tuple(ctx.reasons),
        scale=scale,
        min_step_kg=ctx.step if ctx.load is not None else None,
        estimate=ctx.estimate,
        body_mass=ctx.used_mass,
        **base,
    )


def _decide(ctx: _Context, days: int, rhythm: Rhythm) -> Decision:
    config = ctx.config
    last = ctx.last
    high = ctx.rep_range.high
    typical = typical_sets(ctx.sessions, config)
    lowest = min(last.repetitions)
    if ctx.discomfort is not None and ctx.discomfort >= config.discomfort_hold_from:
        ctx.reasons.append(
            reason(
                "discomfort_hold",
                discomfort=ctx.discomfort,
                threshold=config.discomfort_hold_from,
            )
        )
        return Action.HOLD_DISCOMFORT, ctx.load, max(lowest, 1), len(last.at_load)
    rhythm_reason = reason(
        "break_days",
        days=days,
        rhythm_days=rhythm.days,
        gap_after=rhythm.gap_after,
        break_after=rhythm.break_after,
    )
    if days > rhythm.break_after:
        ctx.reasons.append(rhythm_reason)
        return _after_break(ctx, typical)
    in_gap = days > rhythm.gap_after
    action, load, aim, sets = _progress(ctx, typical, lowest)
    if not in_gap:
        return action, load, aim, sets
    ctx.reasons.insert(0, rhythm_reason)
    if action in {Action.INCREASE_LOAD, Action.INCREASE_REPS}:
        # The aim of the normal rule: U after a top session, else one more repetition. Before a far
        # step the repetitions above the range stay as they are too.
        waits = any(item.code == "next_load_far" for item in ctx.reasons)
        held_aim = ctx.held_aim(high) if waits or action == Action.INCREASE_LOAD else aim
        not_now = {"large_step", "add_reps"} if waits else {"large_step"}
        ctx.reasons = [item for item in ctx.reasons if item.code not in not_now]
        return Action.HOLD_AFTER_GAP, ctx.load, held_aim, sets
    if (
        action == Action.RECALIBRATE
        and load is not None
        and ctx.load is not None
        and is_harder(ctx.scale, load, ctx.load)
    ):
        # The gap allows no rise at all, so the limit of a rise says nothing here.
        ctx.reasons = [item for item in ctx.reasons if item.code != "rise_limited"]
        ctx.reasons.append(reason("capped_at_working_load", load_kg=ctx.load))
        if ctx.above(last):
            # The load that stays has been done with more repetitions than the lower bound.
            aim = ctx.held_aim(max(aim, min(high, lowest + 1)))
        return action, ctx.load, aim, sets
    return action, load, aim, sets


def _after_break(ctx: _Context, typical: int) -> Decision:
    """Restart below the working load: 90 % of the lower of W and the e1RM load, a cut.

    The e1RM load is a base only when the last session was far below the range; it never raises the
    base above W (review P2-1, user decision 2026-12-21). Far above the range W is the lower one.
    """
    config = ctx.config
    low = ctx.rep_range.low
    if ctx.load is None:
        return Action.RECALIBRATE_BREAK, None, low, typical
    last = ctx.last
    base, source = ctx.load, "load"
    if ctx.far_below(last):
        estimated = ctx.estimated_load()
        if estimated is not None and is_harder(ctx.scale, ctx.load, estimated):
            base, source = estimated, "estimate"
    choice = ctx.reduced(config.break_reduction, base)
    ctx.reasons.append(reason("break_reduction", share=config.break_reduction, base=source))
    ctx.note(choice)
    if choice.load_kg is None:
        ctx.reasons.append(reason("no_lighter_load", load_kg=ctx.load))
        return Action.RECALIBRATE_BREAK, ctx.load, low, typical
    return Action.RECALIBRATE_BREAK, choice.load_kg, low, typical


def _from_first(ctx: _Context, typical: int, lowest: int) -> Decision:
    """The second session of an exercise, from the only result there is.

    A result in the range or above it never lowers the load (DECISIONS 115).
    """
    low, high = ctx.rep_range.bounds
    if ctx.load is None:
        aim = max(low, min(high, lowest + 1))
        ctx.reasons.append(reason("add_reps", aim=aim, high=high, sessions_at_load=1))
        return Action.INCREASE_REPS, None, aim, typical
    ctx.reasons.append(reason("first_result", low=low, high=high))
    before = list(ctx.reasons)
    decision = _from_estimate(ctx, typical)
    if decision[1] is not None:
        waits = ctx.far_wait()
        if waits is None or ctx.a_step_harder(decision[1]):
            if not ctx.above(ctx.last) or is_harder(ctx.scale, decision[1], ctx.load):
                return decision
        ctx.reasons, ctx.estimate, ctx.used_mass = before, None, None
        if waits is not None:
            ctx.reasons.append(reason("top_reached", high=high, sets=len(ctx.last.at_load)))
            return ctx.wait_for(waits, typical)
        if (far := ctx.next_far()) is not None:
            # The page may have promised this step, when the line began from another session.
            following = far.values["load_kg"]
            assert isinstance(following, Decimal)
            ctx.reasons.append(reason("top_reached", high=high, sets=len(ctx.last.at_load)))
            ctx.note_large_step(following)
            return Action.INCREASE_LOAD, following, low, typical
        aim = max(low, min(high, lowest + 1))
        ctx.reasons.append(reason("add_reps", aim=aim, high=high, sessions_at_load=1))
        return Action.INCREASE_REPS, ctx.load, aim, typical
    # No estimate, for example after more than 15 repetitions: the usual steps from the result.
    if ctx.top(ctx.last):
        choice = harder(ctx.scale, ctx.load, ctx.step)
        if choice.load_kg is not None:
            ctx.reasons.append(reason("top_reached", high=high, sets=len(ctx.last.at_load)))
            far = ctx.far_step(choice.load_kg)
            if far is not None:
                return ctx.wait_for(far, typical)
            return Action.INCREASE_LOAD, choice.load_kg, low, typical
    aim = max(low, min(high, lowest + 1))
    ctx.reasons.append(reason("add_reps", aim=aim, high=high, sessions_at_load=1))
    return Action.INCREASE_REPS, ctx.load, aim, typical


def _from_estimate(ctx: _Context, typical: int) -> Decision:
    """The load of the last session's e1RM for the lower end of the range, with a reserve."""
    low = ctx.rep_range.low
    choice = ctx.estimate_load()
    if choice is None:
        return Action.INSUFFICIENT_DATA, None, low, typical
    if (
        choice.note == "below_smallest_available"
        and choice.load_kg is not None
        and ctx.load is not None
        and is_harder(ctx.scale, choice.load_kg, ctx.load)
    ):
        # The last load is lighter than the whole list, so the lightest one there is no way down.
        choice = LoadChoice(None, "no_lighter_load")
    ctx.note(choice)
    if choice.load_kg is None:
        ctx.reasons.append(reason("no_lighter_load", load_kg=ctx.load))
        return Action.RECALIBRATE, ctx.load, low, typical
    return Action.RECALIBRATE, ctx.limited_rise(choice.load_kg), low, typical


def _progress(ctx: _Context, typical: int, lowest: int) -> Decision:
    if len(ctx.sessions) == 1:
        return _from_first(ctx, typical, lowest)
    if ctx.nothing_but_zeros:
        return _after_zeros(ctx, typical)
    recalibrate = None if ctx.load is None else _recalibration_reason(ctx)
    if recalibrate is None:
        return _usual(ctx, typical, lowest)
    before = list(ctx.reasons)
    ctx.reasons.append(recalibrate)
    estimated = _from_estimate(ctx, typical)
    if not ctx.above(ctx.last):
        return estimated
    a_step = estimated[1] is not None and ctx.a_step_harder(estimated[1])
    # More repetitions than the range has never give less than its top would (DECISIONS 109).
    found = ctx.reasons
    ctx.reasons = before
    usual = _usual(ctx, typical, lowest)
    # While a far step waits, a load closer than a step would break the word of the page.
    waits = ctx.far_wait() is not None and not a_step
    if waits or _gives_more(ctx, usual, estimated):
        ctx.estimate, ctx.used_mass = None, None
        return usual
    ctx.reasons = found
    return estimated


def _after_zeros(ctx: _Context, typical: int) -> Decision:
    """One available step less after two sessions without a repetition, where nothing is estimated."""
    sets = min(typical, len(ctx.last.at_load))
    choice = (
        LoadChoice(None) if ctx.load is None else one_step_easier(ctx.scale, ctx.load, ctx.step)
    )
    ctx.reasons += [
        reason("only_zeros", from_kg=ctx.load, to_kg=choice.load_kg),
        reason("sets_reduced", sets=sets)
        if sets < typical
        else reason("sets_typical", sets=typical, sessions=min(len(ctx.sessions), 3)),
    ]
    if choice.load_kg is None:
        return Action.HOLD_DECLINE, ctx.load, ctx.rep_range.low, sets
    return Action.DECREASE_LOAD, choice.load_kg, ctx.rep_range.low, sets


def _gives_more(ctx: _Context, usual: Decision, estimated: Decision) -> bool:
    """Whether the usual rule asks for a harder load, or for more repetitions with the same one."""
    _, load, aim, _ = usual
    _, other, other_aim, _ = estimated
    if other is None or load is None:
        return other is None
    return aim > other_aim if load == other else is_harder(ctx.scale, load, other)


def _usual(ctx: _Context, typical: int, lowest: int) -> Decision:
    """Double progression, from the last two sessions and their repetitions."""
    config = ctx.config
    last, previous = ctx.last, ctx.previous
    low, high = ctx.rep_range.bounds
    bodyweight = ctx.load is None
    same_load = previous.working_load == last.working_load
    sets_reason = reason("sets_typical", sets=typical, sessions=min(len(ctx.sessions), 3))
    if ctx.top(last):
        ctx.reasons.append(reason("top_reached", high=high, sets=len(last.at_load)))
        choice = LoadChoice(None) if bodyweight else harder(ctx.scale, ctx.load, ctx.step)
        far = ctx.far_step(choice.load_kg) if choice.load_kg is not None else None
        if far is not None:
            decision = ctx.wait_for(far, typical)
            ctx.reasons.append(sets_reason)
            return decision
        efforts = [low_effort_reserve(item, config.effort_caution_rir) for item in last.at_load]
        cautious = all(value is True for value in efforts)
        previous_top = same_load and ctx.top(previous)
        far = ctx.next_far()
        if not previous_top and far is not None and far.values["repetitions"] > high:  # type: ignore[operator]
            # The page said when this step comes, also with sessions at another load in between.
            earlier = (*ctx.sessions[1:], *ctx.others)
            at_load = [item for item in earlier if item.working_load == ctx.load]
            previous_top = bool(at_load) and ctx.top(max(at_load, key=lambda item: item.order))
        if cautious and not previous_top:
            ctx.reasons += [
                reason("effort_caution", rir_limit=config.effort_caution_rir),
                sets_reason,
            ]
            return Action.HOLD_EFFORT, ctx.load, ctx.held_aim(high), typical
        if cautious:
            ctx.reasons.append(reason("effort_caution_repeated"))
        if bodyweight:
            ctx.reasons += [reason("bodyweight_top"), sets_reason]
            return Action.TOP_NO_LOAD, None, high, typical
        if choice.load_kg is None:
            ctx.reasons += [reason("no_heavier_load", load_kg=ctx.load), sets_reason]
            return Action.TOP_NO_LOAD, ctx.load, high, typical
        step: dict[str, ParamValue] = {"min_step_kg": ctx.step}
        close = abs(choice.load_kg - ctx.load) < ctx.step
        if close and choice.load_kg == ctx.scale.easiest_of_device():
            # The lightest load of a device's list, closer than a step (v6).
            step["lightest"] = True
        ctx.reasons.append(reason("next_load", from_kg=ctx.load, to_kg=choice.load_kg, **step))
        ctx.note_large_step(choice.load_kg)
        ctx.reasons.append(sets_reason)
        return Action.INCREASE_LOAD, choice.load_kg, low, typical
    if ctx.below(last) and ctx.below(previous) and same_load and ctx.two_ordinary:
        reduced_sets = min(typical, len(last.at_load))
        ctx.reasons.append(reason("sustained_decline", low=low, share=config.decline_reduction))
        sets_note = (
            reason("sets_reduced", sets=reduced_sets) if reduced_sets < typical else sets_reason
        )
        if bodyweight:
            ctx.reasons.append(sets_note)
            return Action.HOLD_DECLINE, None, low, reduced_sets
        choice = ctx.reduced(config.decline_reduction)
        if choice.load_kg is None:
            ctx.reasons += [reason("no_lighter_load", load_kg=ctx.load), sets_note]
            return Action.HOLD_DECLINE, ctx.load, low, reduced_sets
        ctx.reasons.append(sets_note)
        return Action.DECREASE_LOAD, choice.load_kg, low, reduced_sets
    if ctx.below(last):
        ctx.reasons += [reason("single_weaker_session", low=low), sets_reason]
        return Action.HOLD_SINGLE_WEAKER, ctx.load, low, typical
    # One more repetition than the weakest set, within the range (review P3-1).
    aim = max(low, min(high, lowest + 1))
    ctx.reasons += [
        reason("add_reps", aim=aim, high=high, sessions_at_load=ctx.sessions_at_load),
        sets_reason,
    ]
    return Action.INCREASE_REPS, ctx.load, aim, typical


def _recalibration_reason(ctx: _Context) -> Reason | None:
    last, previous = ctx.last, ctx.previous
    low, high = ctx.rep_range.bounds
    previous_range = ctx.previous_range
    if previous_range is not None and previous_range != (low, high) and not ctx.inside(last):
        return reason(
            "range_changed",
            previous_low=previous_range[0],
            previous_high=previous_range[1],
            low=low,
            high=high,
        )
    if ctx.far_above(last):
        return reason("history_above_range", median=last.median_repetitions, high=high)
    if ctx.far_below(last) and ctx.far_below(previous) and ctx.two_ordinary:
        return reason("history_below_range", median=last.median_repetitions, low=low)
    return None


def next_session(
    observations: Iterable[SetObservation],
    *,
    as_of: date,
    exercises: Mapping[str, ExerciseProfile],
    devices: Mapping[str, DeviceProfile],
    user_ranges: Mapping[str, tuple[int, int]],
    saved_ranges: Mapping[ComparisonKey, Sequence[SavedRange]],
    body_mass: BodyMassSeries = NO_BODY_MASS,
    config: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG,
    strength: ModelConfig = DEFAULT_MODEL,
) -> tuple[Recommendation, ...]:
    """Targets for every active group: last session within max(42, 3 × T) days of as_of."""
    found = []
    for key, own in group_by_key(observations, start=None, end=as_of).items():
        recommendation = recommend_next(
            key,
            own,
            as_of=as_of,
            rep_range=resolve_rep_range(key.exercise_id, user_ranges, config),
            exercise=exercises.get(key.exercise_id, UNKNOWN_EXERCISE),
            device=devices.get(key.equipment_id) if key.equipment_id else None,
            saved_ranges=saved_ranges.get(key, ()),
            body_mass=body_mass,
            config=config,
            strength=strength,
        )
        if recommendation.active:
            found.append(recommendation)
    return tuple(found)


def _plain(value: object) -> object:
    """JSON-ready value: decimals as normalized strings, enums as their values."""
    if isinstance(value, Decimal):
        text = format(value.normalize(), "f")
        return text
    if isinstance(value, StrEnum):
        return value.value
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, (tuple, list)):
        return [_plain(item) for item in value]
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    return value


def reasons_payload(reasons: Iterable[Reason]) -> list[dict[str, object]]:
    return [{"code": item.code, "params": _plain(item.values)} for item in reasons]


def target_payload(target: Target | None) -> dict[str, object] | None:
    if target is None:
        return None
    return _plain(
        {
            "load_kg": target.load_kg,
            "sets": target.sets,
            "rep_low": target.rep_low,
            "rep_high": target.rep_high,
            "target_reps": target.target_reps,
            "target_rir": target.target_rir,
            "warm_ups": [
                {"load_kg": item.load_kg, "repetitions": item.repetitions}
                for item in target.warm_ups
            ],
        }
    )  # type: ignore[return-value]


def _set_payload(observation: SetObservation) -> dict[str, object]:
    return {
        "set_id": observation.set_id,
        "set_type": observation.set_type,
        "status": observation.status,
        "weight_kg": observation.weight_kg,
        "repetitions": observation.repetitions,
        "rir": observation.rir,
        "muscular_failure": observation.muscular_failure,
    }


def _session_payload(session: Session) -> dict[str, object]:
    return {
        "workout_id": session.workout_id,
        "performed_on": session.performed_on,
        "discomfort": session.discomfort,
        "working_load_kg": session.working_load,
        "sets": [_set_payload(item) for item in session.sets],
    }


def snapshot(recommendation: Recommendation) -> dict[str, object]:
    """Everything the rules read and decided, as plain JSON values, for storage and audit."""
    key = recommendation.key
    rhythm = recommendation.rhythm
    scale = recommendation.scale
    estimate = recommendation.estimate
    mass = recommendation.body_mass
    payload = {
        "version": recommendation.version,
        "as_of": recommendation.as_of,
        "key": {
            "exercise_id": key.exercise_id,
            "equipment_id": key.equipment_id,
            "loading_convention": key.loading_convention,
            "execution": key.execution,
        },
        "rep_range": {
            "low": recommendation.rep_range.low,
            "high": recommendation.rep_range.high,
            "source": recommendation.rep_range.source,
        },
        "previous_range": recommendation.previous_range,
        "rhythm": {
            "gaps": rhythm.gaps,
            "days": rhythm.days,
            "gap_after": rhythm.gap_after,
            "break_after": rhythm.break_after,
            "active_until": rhythm.active_until,
            "days_since_last": recommendation.days_since_last,
        },
        "loads": scale.candidates_payload() if scale is not None else None,
        "min_step_kg": recommendation.min_step_kg,
        "zero_margin_kg": recommendation.zero_margin_kg,
        "body_mass": (
            {"measured_on": mass.measured_on, "body_mass_kg": mass.body_mass_kg} if mass else None
        ),
        "estimate": (
            {
                "e1rm_kg": estimate.e1rm_kg,
                "confidence": estimate.confidence,
                "sets": estimate.sets,
                "repetitions": estimate.repetitions,
                "load_kg": estimate.load_kg,
            }
            if estimate
            else None
        ),
        "input_workout_ids": recommendation.input_workout_ids,
        "sessions": [_session_payload(item) for item in recommendation.sessions[:3]],
        "ignored_rir_sets": recommendation.ignored_rir_sets,
        "action": recommendation.action,
        "target": target_payload(recommendation.target),
        "reasons": reasons_payload(recommendation.reasons),
    }
    if recommendation.aside:
        payload["set_aside"] = [_session_payload(item) for item in recommendation.aside[:3]]
    return _plain(payload)  # type: ignore[return-value]
