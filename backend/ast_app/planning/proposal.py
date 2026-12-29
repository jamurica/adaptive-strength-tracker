"""The next workout: size, region needs, chosen exercises, reasons and substitutes (V0.5a).

``prepare`` turns the history into a selection problem and ``build_proposal`` solves it, so the
replay can vary weights and terms without computing every V0.3 target again. The reference date is
the date of the proposed workout.
"""

import hashlib
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import astuple, dataclass, field, replace
from datetime import date
from enum import StrEnum

from ast_app.analytics.loads import DeviceProfile
from ast_app.analytics.model import (
    DEFAULT_MODEL,
    DEFAULT_PROGRESSION_CONFIG,
    ModelConfig,
    ProgressionConfig,
)
from ast_app.analytics.observations import (
    NO_BODY_MASS,
    BodyMassSeries,
    ComparisonKey,
    SetObservation,
)
from ast_app.analytics.progression import Action, ParamValue, Reason, SavedRange, reason
from ast_app.domain import LoadingConvention, Mechanics
from ast_app.planning.candidates import (
    Blocked,
    Candidate,
    CatalogExercise,
    Gym,
    Source,
    build_candidates,
)
from ast_app.planning.config import DEFAULT_PLAN_CONFIG, FREE, PlanConfig
from ast_app.planning.regions import (
    RegionMap,
    RegionState,
    WorkoutSize,
    counted_sets,
    region_states,
    typical_size,
)
from ast_app.planning.selection import (
    Problem,
    compound_starts,
    exercise_term,
    resolve_places,
    select,
)
from ast_app.planning.substitutes import Substitute, find_substitutes


@dataclass(frozen=True, slots=True, kw_only=True)
class PlanInputs:
    """Everything the selection reads, computed once from the history up to the workout's date."""

    as_of: date
    size: WorkoutSize
    # Every set up to the date. The targets and the hold for discomfort also read uncounted ones.
    observations: tuple[SetObservation, ...]
    counted: tuple[SetObservation, ...]
    assignments: Mapping[str, tuple]
    states: Mapping[str, RegionState]
    candidates: tuple[Candidate, ...]
    gym: Gym | None = None
    # Exercises that the owner rejected, with the date of the workout they were rejected for.
    rejections: Mapping[str, date] = field(default_factory=dict)


@dataclass(frozen=True, slots=True, kw_only=True)
class ProposalItem:
    candidate: Candidate
    # The place of the skeleton it fills, or ``free``.
    place: str
    reasons: tuple[Reason, ...]
    substitutes: tuple[Substitute, ...]

    @property
    def exercise_id(self) -> str:
        return self.candidate.exercise_id


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkoutProposal:
    as_of: date
    version: str
    size: WorkoutSize
    items: tuple[ProposalItem, ...]
    states: Mapping[str, RegionState]
    # Notes about the whole workout, for example fewer exercises than asked for.
    notes: tuple[Reason, ...]
    value: float
    gym_id: str | None = None

    @property
    def exercise_ids(self) -> tuple[str, ...]:
        return tuple(item.exercise_id for item in self.items)


def prepare(
    observations: Iterable[SetObservation],
    catalog: Iterable[CatalogExercise],
    *,
    as_of: date,
    size: WorkoutSize | None = None,
    gym: Gym | None = None,
    rejections: Mapping[str, date] | None = None,
    devices: Mapping[str, DeviceProfile] | None = None,
    user_ranges: Mapping[str, tuple[int, int]] | None = None,
    saved_ranges: Mapping[ComparisonKey, Sequence[SavedRange]] | None = None,
    body_mass: BodyMassSeries = NO_BODY_MASS,
    config: PlanConfig = DEFAULT_PLAN_CONFIG,
    progression: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG,
    strength: ModelConfig = DEFAULT_MODEL,
    named: Collection[str] = (),
) -> PlanInputs:
    observations = tuple(observations)
    regions = RegionMap(config)
    # A muscle outside the regions decides nothing, not even which substitute is the closest.
    catalog = tuple(replace(entry, muscles=regions.known(entry.muscles)) for entry in catalog)
    counted = tuple(counted_sets(observations, as_of))
    assignments = {entry.exercise_id: entry.muscles for entry in catalog}
    size = size or typical_size(counted, config)
    states = region_states(counted, assignments, as_of=as_of, size=size, regions=regions)
    candidates = build_candidates(
        observations,
        counted,
        catalog,
        states,
        as_of=as_of,
        size=size,
        regions=regions,
        gym=gym,
        rejections=rejections,
        devices=devices,
        user_ranges=user_ranges,
        saved_ranges=saved_ranges,
        body_mass=body_mass,
        progression=progression,
        strength=strength,
        named=named,
    )
    return PlanInputs(
        as_of=as_of,
        size=size,
        observations=tuple(item for item in observations if item.performed_on <= as_of),
        counted=counted,
        assignments=assignments,
        states=states,
        candidates=candidates,
        gym=gym,
        rejections=dict(rejections or {}),
    )


def reweighted(inputs: PlanInputs, config: PlanConfig) -> PlanInputs:
    """The same history under other weights, windows or terms, for the sensitivity analysis.

    Sets, targets and blocked exercises do not depend on those values and stay as they are.
    """
    states = region_states(
        inputs.counted,
        inputs.assignments,
        as_of=inputs.as_of,
        size=inputs.size,
        regions=RegionMap(config),
    )
    return replace(inputs, states=states)


def selection_problem(
    inputs: PlanInputs,
    config: PlanConfig,
    *,
    previous: Collection[str] = (),
    outside: bool = False,
) -> Problem:
    """The candidates that may be chosen; with ``outside`` also those only fit to substitute."""
    allowed = tuple(
        item
        for item in inputs.candidates
        if item.blocked is None
        and (item.eligible or (outside and item.source != Source.UNAVAILABLE))
    )
    by_compound = compound_starts(item for item in allowed if item.eligible)
    problem = Problem(
        candidates=allowed,
        terms=tuple(
            exercise_term(
                item,
                config,
                as_of=inputs.as_of,
                by_compound=by_compound,
                previous=previous,
                rejections=inputs.rejections,
            )
            for item in allowed
        ),
        states=inputs.states,
        exercises=inputs.size.exercises,
        usual_sets=inputs.size.sets,
        max_region_sets=config.max_region_sets,
    )
    # Substitutes serve the places of the chosen workout, so the wide problem gets those instead.
    return problem if outside else resolve_places(problem, config)


def _main_need(candidate: Candidate, states: Mapping[str, RegionState]) -> str:
    """The primary region that needs sets most; the main region wins a tie."""
    return max(
        candidate.primary,
        key=lambda slug: (round(states[slug].need, 9), slug == candidate.main_region),
    )


def _reasons(
    candidate: Candidate,
    states: Mapping[str, RegionState],
    previous: Collection[str],
    *,
    as_of: date,
    rotation: bool,
) -> tuple[Reason, ...]:
    found = []
    if rotation:
        last = states[candidate.main_region].last_main
        found.append(
            reason(
                "direct_rotation",
                region=candidate.main_region,
                days_since=(as_of - last).days if last is not None else None,
            )
        )
    if candidate.starts:
        for slug in candidate.starts:
            found.append(
                reason("region_untrained", region=slug, days_since=states[slug].days_since)
            )
        found.append(reason("careful_start", sets=candidate.sets, target_rir=candidate.target_rir))
    else:
        state = states[_main_need(candidate, states)]
        code = "below_target" if state.weekly_sets < state.weekly_target else "spread"
        found.append(
            reason(
                code,
                region=state.slug,
                weekly_sets=round(state.weekly_sets, 2),
                weekly_target=round(state.weekly_target, 2),
                days_since=state.days_since,
            )
        )
    found.append(load_reason(candidate))
    if candidate.exercise_id in previous:
        found.append(reason("in_previous_proposal"))
    return tuple(found)


def far_step(candidate: Candidate) -> dict[str, ParamValue]:
    """A step that waits, and the repetitions that end the wait. Empty when none does."""
    found = candidate.recommendation
    if found is None or found.target is None or candidate.load_kg != found.target.load_kg:
        return {}
    return {
        f"far_{name}": value
        for item in found.reasons
        if item.code == "next_load_far"
        for name, value in item.params
    }


def aims_above_range(ordinary: Candidate, candidate: Candidate | None = None) -> bool:
    """Whether the way to a very large step asks for more repetitions than the range has, so that a
    page shows them instead of the range. ``candidate`` is the same exercise in a lighter week.

    After discomfort the aim is what was done last, whatever the range is.
    """
    aim, found = (candidate or ordinary).target_reps, ordinary.recommendation
    return (
        aim is not None
        and aim > ordinary.rep_high
        and found is not None
        and found.action != Action.HOLD_DISCOMFORT
    )


def load_reason(candidate: Candidate) -> Reason:
    recommendation = candidate.recommendation
    if recommendation is None or not recommendation.sessions:
        return reason("no_history_here" if candidate.logged_elsewhere else "no_history")
    if recommendation.target is None:
        zeros = {
            "why": why
            for item in recommendation.reasons
            if item.code == "no_estimate" and (why := item.values["why"]) == "no_repetitions"
        }
        return reason(
            "no_target_yet",
            action=recommendation.action.value,
            sessions=len(recommendation.sessions),
            **zeros,
        )
    step = far_step(candidate)
    if candidate.load_kg == recommendation.target.load_kg:
        for item in recommendation.reasons:
            if item.code == "large_step":
                # The share of a large step, when this workout takes it.
                step[item.code] = item.values["share"]
            if item.code == "only_zeros":
                step |= {f"zeros_{name}": value for name, value in item.params}
    return reason(
        "v03_target",
        action=recommendation.action.value,
        days_since=recommendation.days_since_last,
        **step,
    )


def needs_own_load(candidate: Candidate) -> bool:
    """No load can be given, so the user picks one that leaves the target RIR."""
    return (
        candidate.load_kg is None
        and candidate.key.loading_convention != LoadingConvention.BODYWEIGHT
    )


def build_proposal(
    inputs: PlanInputs,
    *,
    previous: Collection[str] = (),
    config: PlanConfig = DEFAULT_PLAN_CONFIG,
) -> WorkoutProposal:
    """Choose, order and explain. ``previous`` holds the exercises of the last proposal."""
    previous = frozenset(previous)
    problem = selection_problem(inputs, config, previous=previous)
    chosen = select(problem)
    wide = replace(
        selection_problem(inputs, config, previous=previous, outside=True),
        required=problem.required,
    )
    position = {item.exercise_id: index for index, item in enumerate(wide.candidates)}
    in_wide = [position[problem.candidates[index].exercise_id] for index in chosen]

    def order(index: int) -> tuple[bool, float, str]:
        item = wide.candidates[index]
        compound = item.exercise.mechanics == Mechanics.COMPOUND
        return not compound, -round(wide.value([index]), 9), item.exercise_id

    return _compose(
        inputs,
        problem,
        wide,
        sorted(in_wide, key=order),
        value=problem.value(chosen),
        previous=previous,
        config=config,
    )


def swap_exercise(
    inputs: PlanInputs,
    exercise_ids: Sequence[str],
    position: int,
    new: str,
    *,
    previous: Collection[str] = (),
    config: PlanConfig = DEFAULT_PLAN_CONFIG,
) -> WorkoutProposal | None:
    """The workout with one exercise exchanged, in the same order, with new substitutes for all.

    None when the new exercise is not available, breaks a limit or leaves a place empty that the
    workout filled.
    """
    previous = frozenset(previous)
    problem = selection_problem(inputs, config, previous=previous)
    wide = selection_problem(inputs, config, previous=previous, outside=True)
    index_of = {item.exercise_id: index for index, item in enumerate(wide.candidates)}
    if new not in index_of or any(item not in index_of for item in exercise_ids):
        return None
    before = [index_of[item] for item in exercise_ids]
    wide = replace(wide, required=problem.required)
    open_before = wide.open_places(before)
    wide = replace(wide, required=tuple(p for p in wide.required if p not in open_before))
    after = [*before[:position], index_of[new], *before[position + 1 :]]
    if not wide.fits([*before[:position], *before[position + 1 :]], index_of[new]):
        return None
    if wide.open_places(after):
        return None
    return _compose(
        inputs, problem, wide, after, value=wide.value(after), previous=previous, config=config
    )


def _compose(
    inputs: PlanInputs,
    problem: Problem,
    wide: Problem,
    ordered: Sequence[int],
    *,
    value: float,
    previous: Collection[str],
    config: PlanConfig,
) -> WorkoutProposal:
    """Places, reasons and substitutes for a chosen workout in its final order."""
    places: dict[int, str] = {}
    for need in wide.required:
        filler = next(
            index
            for index in ordered
            if index not in places and wide.candidates[index].trains(need.regions)
        )
        places[filler] = need.place
    rotating = {place.slug for place in config.skeleton if place.rotates}
    items = tuple(
        ProposalItem(
            candidate=wide.candidates[index],
            place=places.get(index, FREE),
            reasons=_reasons(
                wide.candidates[index],
                inputs.states,
                previous,
                as_of=inputs.as_of,
                rotation=places.get(index) in rotating,
            ),
            substitutes=find_substitutes(wide, ordered, index, config),
        )
        for index in ordered
    )
    return WorkoutProposal(
        as_of=inputs.as_of,
        version=config.version,
        size=inputs.size,
        items=items,
        states=inputs.states,
        notes=_notes(inputs, items, problem, config),
        value=value,
        gym_id=inputs.gym.gym_id if inputs.gym else None,
    )


def _why_empty(candidates: Iterable[Candidate], regions: Collection[str]) -> str:
    """Why no exercise could give direct work for these regions."""
    usable = [item for item in candidates if item.eligible and item.trains(regions)]
    if not usable:
        return "not_available"
    if any(item.blocked is None for item in usable):
        return "limits"
    for why in (Blocked.DISCOMFORT, Blocked.TRAINED_RECENTLY):
        if any(item.blocked == why for item in usable):
            return why.value
    return "not_available"


def _notes(
    inputs: PlanInputs, items: Sequence[ProposalItem], problem: Problem, config: PlanConfig
) -> tuple[Reason, ...]:
    found = []
    regions = {place.slug: place.regions for place in config.skeleton}
    for slug in problem.unfilled:
        # A place that rotates can be filled once and stay empty the second time.
        taken = {name for need in problem.required if need.place == slug for name in need.regions}
        left = [name for name in regions[slug] if name not in taken]
        why = _why_empty(inputs.candidates, left)
        found.append(reason("place_unfilled", place=slug, why=why))
    # An empty place for arms or shoulders already gives the reason of every region.
    if not any(place.rotates and place.slug in problem.unfilled for place in config.skeleton):
        for slug in problem.passed_over:
            why = _why_empty(inputs.candidates, (slug,))
            found.append(reason("rotation_passed", region=slug, why=why))
    if len(items) < inputs.size.exercises:
        found.append(reason("fewer_exercises", exercises=len(items), wanted=inputs.size.exercises))
    if inputs.size.workouts == 0:
        found.append(reason("default_size"))
    for why in Blocked:
        blocked = sum(item.blocked == why and item.eligible for item in inputs.candidates)
        if blocked:
            found.append(reason(f"left_out_{why.value}", exercises=blocked))
    if any(not item.substitutes for item in items):
        found.append(reason("no_substitute", exercises=sum(not item.substitutes for item in items)))
    return tuple(found)


def propose_workout(
    observations: Iterable[SetObservation],
    catalog: Iterable[CatalogExercise],
    *,
    as_of: date,
    size: WorkoutSize | None = None,
    gym: Gym | None = None,
    previous: Collection[str] = (),
    rejections: Mapping[str, date] | None = None,
    devices: Mapping[str, DeviceProfile] | None = None,
    user_ranges: Mapping[str, tuple[int, int]] | None = None,
    saved_ranges: Mapping[ComparisonKey, Sequence[SavedRange]] | None = None,
    body_mass: BodyMassSeries = NO_BODY_MASS,
    config: PlanConfig = DEFAULT_PLAN_CONFIG,
    progression: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG,
    strength: ModelConfig = DEFAULT_MODEL,
) -> WorkoutProposal:
    """The proposal for a workout on ``as_of``, from the history up to that date."""
    inputs = prepare(
        observations,
        catalog,
        as_of=as_of,
        size=size,
        gym=gym,
        rejections=rejections,
        devices=devices,
        user_ranges=user_ranges,
        saved_ranges=saved_ranges,
        body_mass=body_mass,
        config=config,
        progression=progression,
        strength=strength,
    )
    return build_proposal(inputs, previous=previous, config=config)


# Stability (S2).


@dataclass(frozen=True, slots=True, kw_only=True)
class ProposalBasis:
    """What a saved proposal was made from. It is reused while this does not change."""

    workout_ids: tuple[str, ...]
    last_workout_on: date | None
    median_gap_days: float | None
    gym_id: str | None
    exercises: int
    sets: int
    config_hash: str
    # Every set, so an edit of an old workout also makes a new proposal.
    history_hash: str


def proposal_basis(inputs: PlanInputs, config: PlanConfig = DEFAULT_PLAN_CONFIG) -> ProposalBasis:
    return ProposalBasis(
        workout_ids=tuple(sorted({item.workout_id for item in inputs.counted})),
        last_workout_on=max((item.performed_on for item in inputs.counted), default=None),
        median_gap_days=inputs.size.median_gap_days,
        gym_id=inputs.gym.gym_id if inputs.gym else None,
        exercises=inputs.size.exercises,
        sets=inputs.size.sets,
        config_hash=config.payload_hash(),
        history_hash=_history_hash(inputs.observations),
    )


def _history_hash(observations: Iterable[SetObservation]) -> str:
    rows = sorted(
        "|".join(
            str(value)
            for value in (
                item.set_id,
                item.workout_id,
                item.performed_on,
                *astuple(item.key),
                item.set_type,
                item.status,
                item.weight_kg,
                item.repetitions,
                item.rir,
                item.muscular_failure,
                item.discomfort,
            )
        )
        for item in observations
    )
    return hashlib.sha256("\n".join(rows).encode("utf-8")).hexdigest()


class Regeneration(StrEnum):
    WORKOUTS_CHANGED = "workouts_changed"
    GYM_CHANGED = "gym_changed"
    SIZE_CHANGED = "size_changed"
    RULES_CHANGED = "rules_changed"
    BREAK_PASSED = "break_passed"


def regeneration_reasons(
    saved: ProposalBasis,
    current: ProposalBasis,
    *,
    generated_for: date,
    today: date,
    config: PlanConfig = DEFAULT_PLAN_CONFIG,
) -> tuple[Regeneration, ...]:
    """Why a saved proposal must be made again; empty when it is reused (decision 6)."""
    found = []
    if (saved.workout_ids, saved.history_hash) != (current.workout_ids, current.history_hash):
        found.append(Regeneration.WORKOUTS_CHANGED)
    if saved.gym_id != current.gym_id:
        found.append(Regeneration.GYM_CHANGED)
    if (saved.exercises, saved.sets) != (current.exercises, current.sets):
        found.append(Regeneration.SIZE_CHANGED)
    if saved.config_hash != current.config_hash:
        found.append(Regeneration.RULES_CHANGED)
    last = saved.last_workout_on
    if last is not None:
        limit = max(config.break_days, config.break_factor * (saved.median_gap_days or 0))
        if (generated_for - last).days <= limit < (today - last).days:
            found.append(Regeneration.BREAK_PASSED)
    return tuple(found)


class Change(StrEnum):
    KEPT = "kept"
    ADDED = "added"
    REMOVED = "removed"


@dataclass(frozen=True, slots=True)
class ItemChange:
    exercise_id: str
    change: Change
    # Why an exercise is gone: trained, blocked, unavailable, only a substitute, or replaced.
    why: str | None = None


def compare_proposals(
    previous: Sequence[str], proposal: WorkoutProposal, inputs: PlanInputs, *, since: date
) -> tuple[ItemChange, ...]:
    """Differences to the previous proposal's exercises, which was made for ``since``."""
    now = proposal.exercise_ids
    by_id = {item.exercise_id: item for item in inputs.candidates}
    trained = {item.key.exercise_id for item in inputs.counted if item.performed_on >= since}
    changes = [ItemChange(item, Change.KEPT if item in previous else Change.ADDED) for item in now]
    for item in previous:
        if item in now:
            continue
        candidate = by_id.get(item)
        if candidate is None or candidate.source == Source.UNAVAILABLE:
            why = "unavailable"
        elif candidate.blocked is not None:
            why = candidate.blocked.value
        elif not candidate.eligible:
            # The owner swapped it in; the rules choose it only as a substitute.
            why = "only_substitute"
        else:
            why = "trained" if item in trained else "replaced"
        changes.append(ItemChange(item, Change.REMOVED, why))
    return tuple(changes)
