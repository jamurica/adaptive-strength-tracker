"""The next workout: live and saved proposals, their decisions and outcomes (V0.5a, ``ast-plan-v4``).

GET responses compute from the owner's current history and write nothing (DECISIONS 013). A
proposal is stored only on request, with the basis that decides whether it is shown again
(DECISIONS 070). What became of it is evaluated live. The rules live in the pure package
``ast_app.planning``; values are rounded only here. A saved proposal keeps the training profile it was
made with (DECISIONS 089).

In a lighter week of the owner the workout is made as on any other day and then lowered: the same
exercises with fewer sets and lighter loads (DECISIONS 105). Without such a week nothing here differs.

While an own plan is on, a module of it takes the place of the selection (DECISIONS 093). Without
one, no proposal of a plan plays any part here.
"""

from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime, timedelta
from functools import cached_property
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from ast_app import own_plans
from ast_app.analytics import ComparisonKey, MuscleShare, SetObservation
from ast_app.config import Settings
from ast_app.database import get_session
from ast_app.domain import (
    EquipmentType,
    Execution,
    ExerciseStatus,
    LoadingConvention,
    Mechanics,
    ProfileName,
    ProposalStatus,
)
from ast_app.identity import CurrentUserId
from ast_app.models import (
    Equipment,
    Exercise,
    Gym,
    GymEquipmentType,
    PlanProposal,
    PlanProposalItem,
    Workout,
    utc_now,
)
from ast_app.observation_store import (
    LighterDays,
    device_profiles,
    equipment_names,
    exercise_names,
    load_body_mass,
    load_lighter_weeks,
    load_muscle_assignments,
    workout_titles,
)
from ast_app.own_plan_progress import (
    FollowedPlan,
    PlanProgressRead,
    follow_plan,
    progress_read,
)
from ast_app.plan_proposals import (
    PLAN,
    ItemPlanRead,
    ProposalPlanRead,
    item_plan_read,
    line_of,
    line_payload,
    module_wanted,
    plan_entries,
    plan_payload,
    plan_reasons,
    proposal_plan_read,
    stored_plan_read,
)
from ast_app.planning import (
    DEFAULT_PLAN_CONFIG,
    Candidate,
    CatalogExercise,
    ItemOutcome,
    PlanConfig,
    PlanInputs,
    PlannedExercise,
    ProposalBasis,
    RegionMap,
    WorkoutOutcome,
    WorkoutProposal,
    WorkoutSize,
    aims_above_range,
    build_proposal,
    compare_proposals,
    counted_sets,
    needs_own_load,
    prepare,
    proposal_basis,
    regeneration_reasons,
    swap_exercise,
    typical_size,
    workout_outcome,
)
from ast_app.planning import Gym as PlanGym
from ast_app.planning.lighter import LighterShares, LighterTarget, lighter_target
from ast_app.planning.own_workout import (
    ModuleWorkout,
    TargetSources,
    named_exercises,
    own_plan_rules,
    propose_module,
)
from ast_app.planning.profiles import plan_rules
from ast_app.progression import (
    ReasonRead,
    WarmUpRead,
    model_version,
    owner_observations,
    reasons_read,
    saved_ranges,
    target_rules,
    user_ranges,
)
from ast_app.schemas import APIModel
from ast_app.strength import (
    optional_kg,
    require_calendar_span,
    rounded,
    strength_model,
)
from ast_app.training import NamedGroupRead, named_key_read
from ast_app.user_settings import Choices, OwnerChoices, Source

router = APIRouter(prefix="/planning", tags=["Next workout"])
DatabaseSession = Annotated[Session, Depends(get_session)]
CONFIG: PlanConfig = DEFAULT_PLAN_CONFIG

# A gym without its own list is assumed to have what a proposal without a gym uses.
ASSUMED_TYPES = (EquipmentType.BARBELL, EquipmentType.DUMBBELL, EquipmentType.BODYWEIGHT)
# The keys of the lighter week inside ``inputs`` of a proposal and ``details`` of an item.
LIGHTER = "lighter"
LIGHTER_WORKOUTS = "lighter_workouts"
ORDINARY = "ordinary"
ABOVE_RANGE = "above_range"
# Statuses of a proposal that is still a plan, trained or not.
LIVE = (ProposalStatus.PROPOSED, ProposalStatus.ACCEPTED, ProposalStatus.MODIFIED)
ExerciseCount = Annotated[int, Field(strict=True, ge=1, le=10)]
SetCount = Annotated[int, Field(strict=True, ge=1, le=6)]


class OrdinaryRead(APIModel):
    """What the exercise would have outside a lighter week."""

    sets: int
    target_reps: int | None
    target_rir: float
    load_kg: float | None


class LighterRead(APIModel):
    """The workout is for a day of a lighter week, with these shares of the ordinary one."""

    load_percent: int
    sets_percent: int


class PlannedRead(APIModel):
    """An exercise with its target: from V0.3, or only a range and RIR without a history."""

    group: NamedGroupRead
    sets: int
    rep_low: int
    rep_high: int
    target_reps: int | None
    # The aim is above the range until the next load is in reach, so it stands in place of the range.
    above_range: bool = False
    target_rir: float
    # The recorded value of the convention. Null: bodyweight, or the owner chooses it.
    load_kg: float | None
    needs_own_load: bool
    warm_ups: list[WarmUpRead]
    # Null outside a lighter week.
    ordinary: OrdinaryRead | None = None


class SubstituteRead(PlannedRead):
    other_equipment: bool


class ItemRead(PlannedRead):
    # Null while the proposal is not saved.
    id: UUID | None
    place: str
    reasons: list[ReasonRead]
    substitutes: list[SubstituteRead]
    # Exercises that the owner swapped out here, the first proposed one first.
    replaced: list[NamedGroupRead]
    avoided: bool
    # Null until a workout follows the proposal.
    outcome: ItemOutcome | None
    trained_instead: str | None
    # Null outside an own plan.
    plan: ItemPlanRead | None


class RegionBalanceRead(APIModel):
    slug: str
    weight: float
    weekly_target: float
    # Weighted sets a week over the last 28 days before the workout.
    weekly_sets: float
    days_since: int | None
    # Weighted sets that this workout adds.
    planned_sets: float


class GymRef(APIModel):
    id: UUID
    name: str


class SizeRead(APIModel):
    exercises: int
    sets: int
    sessions_per_week: float
    # Workouts behind the medians; 0 when the defaults apply.
    workouts: int
    exercises_chosen: bool
    sets_chosen: bool
    # Not chosen for this workout, but the owner's own default (``user_settings.py``).
    exercises_from_settings: bool = False
    sets_from_settings: bool = False
    sets_from_profile: bool = False


class ProposalOutcomeRead(APIModel):
    workout_id: UUID
    workout_title: str | None
    performed_on: date
    trained: int
    substituted: int
    not_trained: int
    added: list[str]


class ProposalRead(APIModel):
    # Null for a live proposal that is not saved.
    id: UUID | None
    status: ProposalStatus | None
    # The date of the proposed workout.
    as_of: date
    version: str
    # The training profile that made it.
    profile: ProfileName
    gym: GymRef | None
    size: SizeRead
    items: list[ItemRead]
    notes: list[ReasonRead]
    regions: list[RegionBalanceRead]
    decision_reason: str | None
    created_at: datetime | None
    decided_at: datetime | None
    outcome: ProposalOutcomeRead | None
    # The module it was made from. Null: AST chose the workout.
    plan: ProposalPlanRead | None
    # Null outside a lighter week.
    lighter: LighterRead | None = None


class ItemChangeRead(APIModel):
    exercise_id: UUID
    exercise_name: str
    change: str
    why: str | None


class NextWorkoutRead(APIModel):
    proposal: ProposalRead
    # Why the last saved proposal is not shown again; empty when it is, or when none exists.
    regenerated: list[str]
    changes: list[ItemChangeRead]
    # The owner's profile now. A waiting proposal of another one is still shown.
    profile: ProfileName
    # The place in the own plan that is on. Null without one.
    plan: PlanProgressRead | None = None


class ProposalInput(APIModel):
    as_of: date | None = None
    gym_id: UUID | None = None
    # A module of the plan that is on. Null: the workout that AST chooses.
    module: own_plans.Label | None = None
    # The size of a workout that AST chooses. A module has its own.
    exercises: ExerciseCount | None = None
    sets: SetCount | None = None
    # The exercises on the page. Another result is refused, so nothing unseen is saved.
    expected: list[UUID] | None = None
    accept: bool = False


class SwapInput(APIModel):
    item_id: UUID
    exercise_id: UUID
    # ``plan`` also writes the exercise into the plan, with the sets and the range of the line.
    scope: Literal["once", "plan"] = "once"


class RejectInput(APIModel):
    reason: Annotated[str, Field(max_length=500)] | None = None
    avoid: list[UUID] = Field(default_factory=list)


class GymRead(APIModel):
    id: UUID
    name: str
    equipment_types: list[EquipmentType]
    # The owner has not saved a list for this gym yet.
    assumed: bool
    # Equipment registered at the gym, always available there.
    devices: int


class GymTypesInput(APIModel):
    equipment_types: Annotated[list[EquipmentType], Field(min_length=1)]


# The owner's data.


def load_plan_catalog(session: Session, named: Collection[str] = ()) -> tuple[CatalogExercise, ...]:
    """Every active exercise as the planner reads it, and those that an own plan names."""
    assignments = load_muscle_assignments(session)
    wanted = Exercise.status == ExerciseStatus.ACTIVE
    if named:
        wanted = or_(wanted, Exercise.id.in_(named))
    rows = session.scalars(select(Exercise).where(wanted))
    return tuple(
        CatalogExercise(
            exercise_id=row.id,
            movement_pattern=row.movement_pattern or None,
            equipment_type=EquipmentType(row.equipment_type),
            mechanics=Mechanics(row.mechanics),
            execution=Execution(row.execution),
            loading_convention=LoadingConvention(row.loading_convention),
            muscles=assignments.get(row.id, ()),
        )
        for row in rows
    )


def get_gym(session: Session, gym_id: UUID | str, *, user_id: str) -> Gym:
    gym = session.scalar(select(Gym).where(Gym.id == str(gym_id), Gym.user_id == user_id))
    if gym is None:
        raise HTTPException(404, "Gym not found.")
    return gym


def saved_types(session: Session, gym_id: str, *, user_id: str) -> list[EquipmentType]:
    found = set(
        session.scalars(
            select(GymEquipmentType.equipment_type).where(
                GymEquipmentType.gym_id == gym_id, GymEquipmentType.user_id == user_id
            )
        )
    )
    return [item for item in EquipmentType if item in found]


def gym_devices(session: Session, gym_id: str, *, user_id: str) -> list[str]:
    return list(
        session.scalars(
            select(Equipment.id).where(Equipment.gym_id == gym_id, Equipment.user_id == user_id)
        )
    )


@dataclass(frozen=True)
class Request:
    """What the owner asks for. None means the usual size and any gym."""

    gym_id: str | None = None
    exercises: int | None = None
    sets: int | None = None


@dataclass(frozen=True)
class ModuleDraft:
    """The workout of a module computed now."""

    label: str
    rules: PlanConfig
    inputs: PlanInputs
    workout: ModuleWorkout

    @property
    def proposal(self) -> WorkoutProposal:
        return self.workout.proposal


@dataclass(frozen=True)
class Lightener:
    """Lowers the exercises of a workout in a lighter week."""

    shares: LighterShares
    sources: TargetSources

    def target(self, ordinary: Candidate) -> LighterTarget:
        return lighter_target(
            ordinary,
            self.shares,
            body_mass=self.sources.body_mass,
            progression=self.sources.progression,
        )


# What an owner's planner has read and no workout changes, under any profile.
SHARED_READS = ("lighter_weeks", "main_regions", "plan_main_regions", "muscles", "catalogs")


@dataclass(frozen=True)
class Planner:
    """One owner's history, read once per request."""

    session: Session
    choices: Choices
    user_id: str
    # Whether the workouts of a plan list substitutes.
    offer: bool = True

    @property
    def settings(self) -> Settings:
        return self.choices.settings

    @property
    def rules(self) -> PlanConfig:
        return plan_rules(self.choices.profile, CONFIG)

    def with_profile(self, name: ProfileName) -> "Planner":
        """The same history under another profile."""
        other = replace(self, choices=self.choices.with_profile(name))
        for read in (*SHARED_READS, "observations", "counted", "entered"):
            if read in self.__dict__:
                other.__dict__[read] = self.__dict__[read]
        return other

    def with_workouts(
        self, sets: Collection[SetObservation], entered: Mapping[str, str]
    ) -> "Planner":
        """The same owner with more completed workouts, which are only in memory.

        Its proposals list no substitutes, which nobody can choose there.
        """
        other = replace(self, offer=False)
        # Read now, so that no later step asks the database for them again.
        for read in (*SHARED_READS, "sources"):
            other.__dict__[read] = getattr(self, read)
        other.__dict__["observations"] = [*self.observations, *sets]
        other.__dict__["entered"] = {**self.entered, **entered}
        return other

    @cached_property
    def muscles(self) -> dict[str, tuple[MuscleShare, ...]]:
        return load_muscle_assignments(self.session)

    @cached_property
    def catalogs(self) -> dict[frozenset[str], tuple[CatalogExercise, ...]]:
        """The library as it was read, by the exercises that a plan names."""
        return {}

    def catalog(self, named: Collection[str]) -> tuple[CatalogExercise, ...]:
        key = frozenset(named)
        if key not in self.catalogs:
            self.catalogs[key] = load_plan_catalog(self.session, key)
        return self.catalogs[key]

    @cached_property
    def observations(self) -> list[SetObservation]:
        return owner_observations(self.session, user_id=self.user_id)

    @cached_property
    def counted(self) -> list[SetObservation]:
        return counted_sets(self.observations, date.max)

    def lighter_on(self, day: date) -> "Lightener | None":
        """How a workout of this day is lowered. None outside the owner's lighter weeks."""
        if not any(week.has(day) for week in self.lighter_weeks):
            return None
        settings = self.settings
        return Lightener(
            LighterShares(
                load_percent=settings.lighter_load_percent,
                sets_percent=settings.lighter_sets_percent,
            ),
            self.sources,
        )

    def lighter_inputs(self, day: date) -> dict[str, Any]:
        """What a proposal stores about lighter weeks. Nothing at all without one."""
        found: dict[str, Any] = {}
        if lighter := self.lighter_on(day):
            found[LIGHTER] = asdict(lighter.shares)
        if workouts := sorted({item.workout_id for item in self.counted if item.lighter}):
            found[LIGHTER_WORKOUTS] = workouts
        return found

    @cached_property
    def lighter_weeks(self) -> tuple[LighterDays, ...]:
        return load_lighter_weeks(self.session, user_id=self.user_id)

    @cached_property
    def entered(self) -> dict[str, str]:
        """When each workout was entered."""
        found = self.session.execute(
            select(Workout.id, Workout.created_at).where(Workout.user_id == self.user_id)
        )
        return {workout_id: moment.isoformat() for workout_id, moment in found.tuples()}

    @cached_property
    def main_regions(self) -> dict[str, str]:
        return self.main_regions_of(CONFIG)

    @cached_property
    def plan_main_regions(self) -> dict[str, str]:
        """With the obliques, which only a plan can ask for."""
        return self.main_regions_of(own_plan_rules(CONFIG))

    def main_regions_of(self, rules: PlanConfig) -> dict[str, str]:
        regions = RegionMap(rules)
        return {
            exercise_id: primary[0]
            for exercise_id, shares in self.muscles.items()
            if (primary := regions.primary(shares))
        }

    def default_date(self) -> date:
        """Today, or the next usual training date when today or a later day is already logged."""
        today = date.today()
        last = max((item.performed_on for item in self.counted), default=None)
        if last is None or last < today:
            return today
        rate = typical_size(self.counted, self.rules).sessions_per_week
        return last + timedelta(days=max(1, round(7 / rate)))

    def reference_date(self, as_of: date | None) -> date:
        reference = as_of or self.default_date()
        require_calendar_span(reference, days_before=self.rules.long_days)
        return reference

    def plan_gym(self, gym_id: str | None) -> PlanGym | None:
        if gym_id is None:
            return None
        types = saved_types(self.session, gym_id, user_id=self.user_id) or ASSUMED_TYPES
        return PlanGym(
            gym_id=gym_id,
            equipment_ids=frozenset(gym_devices(self.session, gym_id, user_id=self.user_id)),
            equipment_types=frozenset(types),
        )

    @cached_property
    def sources(self) -> TargetSources:
        """What the targets of V0.3 read besides the sets."""
        session, user_id = self.session, self.user_id
        return TargetSources(
            devices=device_profiles(
                session, {item.key.equipment_id for item in self.observations}, user_id=user_id
            ),
            user_ranges=user_ranges(session, user_id=user_id),
            saved_ranges=saved_ranges(session, user_id=user_id),
            body_mass=load_body_mass(
                session, self.settings.body_mass_max_age_days, user_id=user_id
            ),
            progression=target_rules(self.settings),
            strength=strength_model(self.settings),
        )

    def inputs(
        self,
        as_of: date,
        request: Request,
        *,
        rules: PlanConfig | None = None,
        named: Collection[str] = (),
    ) -> PlanInputs:
        """``rules`` and ``named`` exercises are those of an own plan."""
        size = typical_size(counted_sets(self.observations, as_of), self.rules)
        size = replace(
            size,
            exercises=request.exercises or self.settings.default_exercises or size.exercises,
            sets=request.sets or self.settings.default_sets or size.sets,
        )
        sources = self.sources
        return prepare(
            self.observations,
            self.catalog(named),
            as_of=as_of,
            size=size,
            gym=self.plan_gym(request.gym_id),
            rejections=self.rejections(),
            devices=sources.devices,
            user_ranges=sources.user_ranges,
            saved_ranges=sources.saved_ranges,
            body_mass=sources.body_mass,
            config=rules or self.rules,
            progression=sources.progression,
            strength=sources.strength,
            named=named,
        )

    def module_draft(
        self,
        followed: FollowedPlan,
        label: str,
        *,
        as_of: date,
        gym_id: str | None,
        instead: Mapping[int, str] | None = None,
        current: Mapping[int, str] | None = None,
    ) -> ModuleDraft:
        """The workout of a module. Its size is the module, and AST fills in missing sets."""
        progress = followed.progress
        module = progress.revision.module(label)
        assert module is not None
        rules = own_plan_rules(self.rules)
        inputs = self.inputs(
            as_of,
            Request(gym_id, exercises=len(module.lines)),
            rules=rules,
            named=named_exercises(progress, followed.kept),
        )
        workout = propose_module(
            inputs,
            self.sources,
            progress,
            label,
            kept=followed.kept,
            instead=instead,
            current=current,
            config=rules,
            offer=self.offer,
        )
        return ModuleDraft(label=label, rules=rules, inputs=inputs, workout=workout)

    def rows(self) -> list[PlanProposal]:
        """The owner's proposals that are still a plan, newest first."""
        return list(
            self.session.scalars(
                select(PlanProposal)
                .where(PlanProposal.user_id == self.user_id, PlanProposal.status.in_(LIVE))
                .options(selectinload(PlanProposal.items))
                .order_by(PlanProposal.created_at.desc(), PlanProposal.id)
            )
        )

    def rejections(self) -> dict[str, date]:
        """Exercises to avoid, with the date of the workout they were rejected for."""
        rows = self.session.execute(
            select(PlanProposalItem.exercise_id, PlanProposal.generated_on)
            .join(PlanProposal, PlanProposalItem.proposal_id == PlanProposal.id)
            .where(
                PlanProposal.user_id == self.user_id,
                PlanProposal.status == ProposalStatus.REJECTED,
                PlanProposalItem.avoided.is_(True),
            )
        )
        found: dict[str, date] = {}
        for exercise_id, day in rows:
            found[exercise_id] = max(found.get(exercise_id, day), day)
        return found

    def outcome(self, row: PlanProposal) -> WorkoutOutcome | None:
        """The workout that followed a proposal. A rejected or replaced one has none."""
        if row.status not in LIVE:
            return None
        basis = stored_basis(row)
        return workout_outcome(
            [
                PlannedExercise(
                    item.exercise_id, tuple(entry["exercise_id"] for entry in item.substitutes)
                )
                for item in current_items(row)
            ],
            self.counted,
            saved_on=saved_on(row),
            known_workouts=frozenset(basis.workout_ids),
            last_known=basis.last_workout_on,
            main_regions=self.main_regions if row.plan_module is None else self.plan_main_regions,
            entered=self.entered,
            # The order of a plan follows its workouts as they were entered.
            first_entered=row.plan_module is not None,
        )


def saved_on(row: PlanProposal) -> date:
    """The day a proposal was saved, in the calendar of ``date.today()`` and the training dates."""
    return row.created_at.astimezone().date()


def current_items(row: PlanProposal) -> list[PlanProposalItem]:
    """The last version of every position."""
    last = {item.position: item for item in row.items}
    return [last[position] for position in sorted(last)]


def stored_basis(row: PlanProposal) -> ProposalBasis:
    values = dict(row.inputs["basis"])
    last = values["last_workout_on"]
    values["last_workout_on"] = date.fromisoformat(last) if last else None
    values["workout_ids"] = tuple(values["workout_ids"])
    return ProposalBasis(**values)


def stored_request(row: PlanProposal) -> Request:
    return Request(gym_id=row.gym_id, **row.inputs["request"])


def stored_profile(row: PlanProposal) -> ProfileName:
    """The profile a proposal was made with. One from before the profiles is a Hybrid one."""
    return ProfileName(row.inputs.get("profile", ProfileName.HYBRID))


def basis_payload(basis: ProposalBasis) -> dict[str, Any]:
    values = asdict(basis)
    last = basis.last_workout_on
    return values | {
        "workout_ids": list(basis.workout_ids),
        "last_workout_on": last.isoformat() if last else None,
    }


def gym_types(inputs: PlanInputs) -> list[str]:
    return sorted(item.value for item in inputs.gym.equipment_types) if inputs.gym else []


def lighter_changed(row: PlanProposal, now: Mapping[str, Any]) -> bool:
    """Whether a lighter week was switched on, moved or taken back since a proposal was made.

    ``now`` is what the proposal would store today. A workout from after it is no change of a week.
    """
    known = set(row.inputs["basis"]["workout_ids"])
    marked = known.intersection(now.get(LIGHTER_WORKOUTS, ()))
    before = known.intersection(row.inputs.get(LIGHTER_WORKOUTS, ()))
    return row.inputs.get(LIGHTER) != now.get(LIGHTER) or marked != before


def reasons_to_replace(
    row: PlanProposal,
    inputs: PlanInputs,
    rules: PlanConfig,
    *,
    lighter: Mapping[str, Any],
    today: date,
    date_given: bool,
) -> list[str]:
    """Why a saved proposal is not shown again (decision 6). A new date counts when chosen.

    ``inputs`` and ``rules`` are those of the profile the proposal was made with. ``lighter`` is what
    the proposal would store about lighter weeks now.
    """
    found = [
        item.value
        for item in regeneration_reasons(
            stored_basis(row),
            proposal_basis(inputs, rules),
            generated_for=row.generated_on,
            today=today,
            config=rules,
        )
    ]
    if "gym_changed" not in found and row.inputs["gym_types"] != gym_types(inputs):
        found.append("gym_changed")
    if lighter_changed(row, lighter):
        found.append("lighter_week_changed")
    if date_given and row.generated_on != inputs.as_of:
        found.append("date_changed")
    exercises = [item.exercise_id for item in current_items(row)]
    if len(set(exercises)) < len(exercises):
        found.append("exercises_merged")
    return found


# Conversion of pure results into stored values, and of stored values into responses.


def planned_payload(candidate: Candidate, lightener: Lightener | None = None) -> dict[str, Any]:
    """An exercise and its target as plain JSON values, the same for items and substitutes."""
    key, found = candidate.key, candidate.recommendation
    target = found.target if found is not None else None
    # Warm-ups belong to the V0.3 load, which a careful start can lower.
    warm_ups = target.warm_ups if target and target.load_kg == candidate.load_kg else ()
    more: dict[str, Any] = {}
    if lightener is not None:
        lighter = lightener.target(candidate)
        more[ORDINARY] = {
            "sets": candidate.sets,
            "target_reps": candidate.target_reps,
            "target_rir": rounded(candidate.target_rir),
            "load_kg": optional_kg(candidate.load_kg),
        }
        above = aims_above_range(candidate, lighter.candidate)
        candidate, warm_ups = lighter.candidate, lighter.warm_ups
    else:
        above = aims_above_range(candidate)
    if above:
        more[ABOVE_RANGE] = True
    return {
        "exercise_id": key.exercise_id,
        "equipment_id": key.equipment_id,
        "loading_convention": key.loading_convention.value,
        "execution": key.execution.value,
        "sets": candidate.sets,
        "rep_min": candidate.rep_low,
        "rep_max": candidate.rep_high,
        "target_reps": candidate.target_reps,
        "load_kg": optional_kg(candidate.load_kg),
        "target_rir": rounded(candidate.target_rir),
        "details": {
            "needs_own_load": needs_own_load(candidate),
            "warm_ups": [
                {"load_kg": rounded(item.load_kg), "repetitions": item.repetitions}
                for item in warm_ups
            ],
            "credits": dict(candidate.credits),
        }
        | more,
    }


def item_payloads(proposal: WorkoutProposal, lightener: Lightener | None) -> list[dict[str, Any]]:
    return [
        planned_payload(item.candidate, lightener)
        | {
            "place": item.place,
            "reasons": [entry.model_dump() for entry in reasons_read(item.reasons)],
            "substitutes": [
                planned_payload(found.candidate, lightener)
                | {"other_equipment": found.other_equipment}
                for found in item.substitutes
            ],
        }
        for item in proposal.items
    ]


def module_payloads(workout: ModuleWorkout, lightener: Lightener | None) -> list[dict[str, Any]]:
    """The same as ``item_payloads``, with the line of the plan in the details."""
    return [
        values | {"details": values["details"] | {PLAN: line_payload(item)}}
        for values, item in zip(
            item_payloads(workout.proposal, lightener), workout.items, strict=True
        )
    ]


def notes_payload(proposal: WorkoutProposal) -> list[dict[str, Any]]:
    return [entry.model_dump() for entry in reasons_read(proposal.notes)]


def region_payloads(proposal: WorkoutProposal) -> list[dict[str, Any]]:
    return [
        {
            "slug": state.slug,
            "weight": state.weight,
            "weekly_target": round(state.weekly_target, 2),
            "weekly_sets": round(state.weekly_sets, 2),
            "days_since": state.days_since,
        }
        for state in proposal.states.values()
    ]


ITEM_FIELDS = (
    "exercise_id",
    "equipment_id",
    "loading_convention",
    "execution",
    "sets",
    "rep_min",
    "rep_max",
    "target_reps",
    "load_kg",
    "target_rir",
    "details",
    "place",
    "reasons",
    "substitutes",
)


def item_values(row: PlanProposalItem) -> dict[str, Any]:
    return {name: getattr(row, name) for name in ITEM_FIELDS}


@dataclass(frozen=True)
class Names:
    exercises: dict[str, str]
    equipment: dict[str, str]

    @classmethod
    def load(cls, session: Session, payloads: Iterable[Mapping[str, Any]], *, user_id: str):
        entries = [
            entry
            for item in payloads
            for entry in (item, *item.get("substitutes", ()), *plan_entries(item))
        ]
        return cls(
            exercise_names(session, (entry["exercise_id"] for entry in entries)),
            equipment_names(session, (entry["equipment_id"] for entry in entries), user_id=user_id),
        )

    def group(self, values: Mapping[str, Any]) -> NamedGroupRead:
        key = ComparisonKey(
            exercise_id=values["exercise_id"],
            equipment_id=values["equipment_id"],
            loading_convention=LoadingConvention(values["loading_convention"]),
            execution=Execution(values["execution"]),
        )
        return named_key_read(key, self.exercises, self.equipment)

    def planned(self, values: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "group": self.group(values),
            "sets": values["sets"],
            "rep_low": values["rep_min"],
            "rep_high": values["rep_max"],
            "target_reps": values["target_reps"],
            "above_range": values["details"].get(ABOVE_RANGE, False),
            "target_rir": values["target_rir"],
            "load_kg": values["load_kg"],
            "needs_own_load": values["details"]["needs_own_load"],
            "warm_ups": [WarmUpRead(**item) for item in values["details"]["warm_ups"]],
            "ordinary": values["details"].get(ORDINARY),
        }

    def item(self, values: Mapping[str, Any], **saved: Any) -> ItemRead:
        fields = {
            "id": None,
            "replaced": [],
            "avoided": False,
            "outcome": None,
            "trained_instead": None,
        } | saved
        return ItemRead(
            **self.planned(values),
            place=values["place"],
            reasons=[ReasonRead.model_validate(item) for item in values["reasons"]],
            substitutes=[
                SubstituteRead(**self.planned(item), other_equipment=item["other_equipment"])
                for item in values["substitutes"]
            ],
            plan=item_plan_read(values, self.exercises, self.group),
            **fields,
        )


def regions_read(
    regions: Sequence[Mapping[str, Any]], items: Sequence[Mapping[str, Any]]
) -> list[RegionBalanceRead]:
    return [
        RegionBalanceRead(
            **region,
            planned_sets=round(
                sum(
                    item["sets"] * item["details"]["credits"].get(region["slug"], 0)
                    for item in items
                ),
                2,
            ),
        )
        for region in regions
    ]


def size_payload(size: WorkoutSize, request: Request, choices: Choices) -> dict[str, Any]:
    """Where the size comes from, as stored with a proposal. Older rows lack the last fields."""
    settings = (Source.OWN, Source.ENVIRONMENT)
    exercises, sets = choices.source("default_exercises"), choices.source("default_sets")
    return {
        "sessions_per_week": round(size.sessions_per_week, 1),
        "workouts": size.workouts,
        "exercises_from_settings": not request.exercises and exercises in settings,
        "sets_from_settings": not request.sets and sets in settings,
        "sets_from_profile": not request.sets and sets == Source.PROFILE,
    }


def size_read(exercises: int, sets: int, usual: Mapping[str, Any], request: Request) -> SizeRead:
    return SizeRead(
        exercises=exercises,
        sets=sets,
        exercises_chosen=request.exercises is not None,
        sets_chosen=request.sets is not None,
        **usual,
    )


def draft_read(
    planner: Planner,
    proposal: WorkoutProposal,
    request: Request,
    *,
    items: list[dict[str, Any]] | None = None,
    plan: ProposalPlanRead | None = None,
) -> ProposalRead:
    """``items`` and ``plan`` are those of a module of an own plan."""
    session, user_id = planner.session, planner.user_id
    lightener = planner.lighter_on(proposal.as_of)
    items = items if items is not None else item_payloads(proposal, lightener)
    names = Names.load(session, items, user_id=user_id)
    gym = get_gym(session, request.gym_id, user_id=user_id) if request.gym_id else None
    return ProposalRead(
        id=None,
        status=None,
        as_of=proposal.as_of,
        version=proposal.version,
        profile=planner.choices.profile,
        gym=GymRef(id=gym.id, name=gym.name) if gym else None,
        size=size_read(
            proposal.size.exercises,
            proposal.size.sets,
            size_payload(proposal.size, request, planner.choices),
            request,
        ),
        items=[names.item(item) for item in items],
        notes=reasons_read(proposal.notes),
        regions=regions_read(region_payloads(proposal), items),
        decision_reason=None,
        created_at=None,
        decided_at=None,
        outcome=None,
        plan=plan,
        lighter=LighterRead(**asdict(lightener.shares)) if lightener else None,
    )


def saved_read(planner: Planner, rows: Sequence[PlanProposal]) -> list[ProposalRead]:
    session, user_id = planner.session, planner.user_id
    outcomes = {row.id: planner.outcome(row) for row in rows}
    names = Names.load(
        session, (item_values(item) for row in rows for item in row.items), user_id=user_id
    )
    found = [item for item in outcomes.values() if item]
    trained = exercise_names(
        session,
        {
            name
            for item in found
            for name in (*item.added, *(entry.trained_instead for entry in item.items))
            if name
        },
    )
    titles = workout_titles(session, (item.workout_id for item in found), user_id=user_id)
    result = []
    for row in rows:
        outcome = outcomes[row.id]
        entries = current_items(row)
        items = []
        for index, entry in enumerate(entries):
            done = outcome.items[index] if outcome else None
            items.append(
                names.item(
                    item_values(entry),
                    id=entry.id,
                    replaced=[
                        names.group(item_values(item))
                        for item in row.items
                        if item.position == entry.position and item.version < entry.version
                    ],
                    avoided=entry.avoided,
                    outcome=done.outcome if done else None,
                    trained_instead=trained.get(done.trained_instead or "") if done else None,
                )
            )
        counts = [item.outcome for item in outcome.items] if outcome else []
        result.append(
            ProposalRead(
                id=row.id,
                status=ProposalStatus(row.status),
                as_of=row.generated_on,
                version=row.model_version.version,
                profile=stored_profile(row),
                gym=GymRef(id=row.gym.id, name=row.gym.name) if row.gym else None,
                size=size_read(row.exercises, row.sets, row.inputs["size"], stored_request(row)),
                items=items,
                notes=[ReasonRead.model_validate(item) for item in row.explanation],
                regions=regions_read(
                    row.inputs["regions"], [item_values(item) for item in entries]
                ),
                decision_reason=row.decision_reason,
                created_at=row.created_at,
                decided_at=row.decided_at,
                outcome=ProposalOutcomeRead(
                    workout_id=outcome.workout_id,
                    workout_title=titles.get(outcome.workout_id),
                    performed_on=outcome.performed_on,
                    trained=counts.count(ItemOutcome.TRAINED),
                    substituted=counts.count(ItemOutcome.SUBSTITUTED),
                    not_trained=counts.count(ItemOutcome.NOT_TRAINED),
                    added=[trained[name] for name in outcome.added],
                )
                if outcome
                else None,
                plan=stored_plan_read(row),
                lighter=row.inputs.get(LIGHTER),
            )
        )
    return result


@dataclass(frozen=True)
class Live:
    """The proposal computed now, with what it continues."""

    inputs: PlanInputs
    proposal: WorkoutProposal
    previous: tuple[str, ...]
    # The newest saved proposal that is still a plan, and whether it waits for its workout.
    last: PlanProposal | None
    waiting: bool


def compute(planner: Planner, as_of: date, request: Request, rows: Sequence[PlanProposal]) -> Live:
    inputs = planner.inputs(as_of, request)
    last = rows[0] if rows else None
    previous = tuple(item.exercise_id for item in current_items(last)) if last else ()
    proposal = build_proposal(inputs, previous=previous, config=planner.rules)
    waiting = last is not None and planner.outcome(last) is None
    return Live(inputs, proposal, previous, last, waiting)


@dataclass(frozen=True)
class Asked:
    """The choices on the page. None leaves one to the server."""

    as_of: date | None
    gym: UUID | Literal["any"] | None
    exercises: int | None
    sets: int | None
    # Ask for a new proposal when the waiting one has another profile.
    profile: Literal["current"] | None

    @property
    def gym_id(self) -> str | None:
        return str(self.gym) if isinstance(self.gym, UUID) else None


def selected_rows(rows: Sequence[PlanProposal]) -> list[PlanProposal]:
    """The proposals that AST chose. Those from a module of a plan say nothing about its choices."""
    return [row for row in rows if row.plan_module is None]


def next_selected(planner: Planner, rows: Sequence[PlanProposal], asked: Asked) -> NextWorkoutRead:
    """The workout that AST chooses: the saved one while its basis holds, else a new one."""
    session, choices = planner.session, planner.choices
    request = Request(asked.gym_id, asked.exercises, asked.sets)
    unspecified = asked.gym is None and asked.exercises is None and asked.sets is None
    if unspecified and rows and planner.outcome(rows[0]) is None:
        request = stored_request(rows[0])
    reference = planner.reference_date(asked.as_of)
    live = compute(planner, reference, request, rows)
    regenerated: list[str] = []
    changes = []
    if live.last is not None:
        # A change of the profile does not make a saved proposal wrong, so it is compared with the
        # rules and the size of the profile it was made with.
        made_with = stored_profile(live.last)
        judge, inputs = planner, live.inputs
        if made_with != choices.profile:
            judge = planner.with_profile(made_with)
            inputs = judge.inputs(reference, request)
        regenerated = reasons_to_replace(
            live.last,
            inputs,
            judge.rules,
            lighter=planner.lighter_inputs(reference),
            today=reference,
            date_given=asked.as_of is not None,
        )
        if (
            live.waiting
            and not regenerated
            and (made_with == choices.profile or asked.profile is None)
        ):
            [saved] = saved_read(planner, [live.last])
            return NextWorkoutRead(
                proposal=saved, regenerated=[], changes=[], profile=choices.profile
            )
        if made_with != choices.profile:
            regenerated.append("profile_changed")
        followed = planner.outcome(live.last)
        changes = compare_proposals(
            live.previous,
            live.proposal,
            live.inputs,
            since=followed.performed_on if followed else live.last.generated_on,
        )
    names = exercise_names(session, (item.exercise_id for item in changes))
    return NextWorkoutRead(
        proposal=draft_read(planner, live.proposal, request),
        regenerated=regenerated,
        changes=[
            ItemChangeRead(
                exercise_id=item.exercise_id,
                exercise_name=names[item.exercise_id],
                change=item.change.value,
                why=item.why,
            )
            for item in changes
        ],
        profile=choices.profile,
    )


def next_in_plan(
    planner: Planner,
    followed: FollowedPlan,
    rows: Sequence[PlanProposal],
    module: str | None,
    asked: Asked,
) -> NextWorkoutRead:
    """The workout of a module: the saved one while its basis and the plan hold, else a new one."""
    profile = planner.choices.profile
    reference = planner.reference_date(asked.as_of)
    waiting = rows[0] if rows and planner.outcome(rows[0]) is None else None
    gym_id = asked.gym_id
    if asked.gym is None and waiting is not None:
        gym_id = waiting.gym_id
    wanted = module or followed.progress.next_label
    regenerated: list[str] = []
    if waiting is not None and waiting.plan_module is not None:
        wanted = module_wanted(waiting, followed, module)
        regenerated = plan_reasons(waiting, followed, wanted)
        made_with = stored_profile(waiting)
        if not regenerated:
            judge = planner.with_profile(made_with) if made_with != profile else planner
            draft = judge.module_draft(followed, wanted, as_of=reference, gym_id=gym_id)
            regenerated = reasons_to_replace(
                waiting,
                draft.inputs,
                draft.rules,
                lighter=planner.lighter_inputs(reference),
                today=reference,
                date_given=asked.as_of is not None,
            )
            if not regenerated and (made_with == profile or asked.profile is None):
                [saved] = saved_read(planner, [waiting])
                return NextWorkoutRead(proposal=saved, regenerated=[], changes=[], profile=profile)
        if made_with != profile:
            regenerated.append("profile_changed")
    draft = planner.module_draft(followed, wanted, as_of=reference, gym_id=gym_id)
    return NextWorkoutRead(
        proposal=draft_read(
            planner,
            draft.proposal,
            Request(gym_id),
            items=module_payloads(draft.workout, planner.lighter_on(reference)),
            plan=proposal_plan_read(
                wanted,
                plan_payload(followed, wanted),
                plan_id=followed.plan.id,
                plan_name=followed.plan.name,
            ),
        ),
        regenerated=regenerated,
        # The plan chose the exercises, so there is no other choice to compare with.
        changes=[],
        profile=profile,
    )


# Endpoints.


@router.get("/next-workout")
def get_next_workout(
    session: DatabaseSession,
    choices: OwnerChoices,
    user_id: CurrentUserId,
    as_of: Annotated[date | None, Query()] = None,
    gym: Annotated[UUID | Literal["any"] | None, Query()] = None,
    exercises: Annotated[int | None, Query(ge=1, le=10)] = None,
    sets: Annotated[int | None, Query(ge=1, le=6)] = None,
    profile: Annotated[Literal["current"] | None, Query()] = None,
    module: Annotated[own_plans.Label | None, Query()] = None,
    plan: Annotated[Literal["on", "off"] | None, Query()] = None,
) -> NextWorkoutRead:
    """The saved proposal while its basis holds, else a new one with the reasons.

    Without a gym and a size, a waiting proposal gives its own. ``gym=any`` asks for no gym. A
    waiting proposal of another profile is still shown; ``profile=current`` asks for a new one.

    While an own plan is on, the workout is its next module, or the ``module`` asked for, and the
    size comes from the plan. ``plan=off`` asks for the workout that AST would choose. One saved
    after the plan was switched on is shown until ``plan=on`` asks for the plan again.
    """
    planner = Planner(session, choices, user_id)
    if isinstance(gym, UUID):
        get_gym(session, gym, user_id=user_id)
    asked = Asked(as_of=as_of, gym=gym, exercises=exercises, sets=sets, profile=profile)
    rows = planner.rows()
    active = own_plans.active_plan(session, user_id=user_id)
    if active is None:
        if module is not None:
            raise HTTPException(404, "No plan is on.")
        return next_selected(planner, selected_rows(rows), asked)
    followed = follow_plan(planner, active, rows)
    if module is not None and followed.progress.revision.module(module) is None:
        raise HTTPException(404, f"The plan has no module {module}.")
    progress = progress_read(session, followed, user_id=user_id)
    assert active.activated_at is not None
    chosen = (
        plan is None
        and module is None
        and bool(rows)
        and rows[0].plan_module is None
        and rows[0].created_at > active.activated_at
        and planner.outcome(rows[0]) is None
    )
    if plan == "off" or chosen:
        result = next_selected(planner, selected_rows(rows), asked)
        if plan == "off" or result.proposal.id is not None:
            return result.model_copy(update={"plan": progress})
    result = next_in_plan(planner, followed, rows, module, asked)
    return result.model_copy(update={"plan": progress})


@router.post("/proposals", status_code=201)
def save_proposal(
    payload: ProposalInput,
    session: DatabaseSession,
    choices: OwnerChoices,
    user_id: CurrentUserId,
) -> ProposalRead:
    """Store the proposal computed now. It replaces an earlier one that was not trained."""
    planner = Planner(session, choices, user_id)
    gym = get_gym(session, payload.gym_id, user_id=user_id) if payload.gym_id else None
    request = Request(gym.id if gym else None, payload.exercises, payload.sets)
    reference = planner.reference_date(payload.as_of)
    later = max((item.performed_on for item in planner.observations), default=reference)
    if later > reference:
        raise HTTPException(
            422,
            f"A workout is already logged on {later.isoformat()}, after {reference.isoformat()}. "
            "Choose a later date for the proposal.",
        )
    rows = planner.rows()
    followed: FollowedPlan | None = None
    rules, previous, module = planner.rules, (), {}
    if payload.module is None:
        live = compute(planner, reference, request, selected_rows(rows))
        proposal, inputs, previous = live.proposal, live.inputs, live.previous
        items = item_payloads(proposal, planner.lighter_on(reference))
    else:
        plan = own_plans.active_plan(session, user_id=user_id)
        if plan is not None:
            followed = follow_plan(planner, plan, rows)
        if followed is None or followed.progress.revision.module(payload.module) is None:
            raise HTTPException(409, "Your plan changed meanwhile. Reload the page and try again.")
        request = Request(request.gym_id)
        draft = planner.module_draft(
            followed, payload.module, as_of=reference, gym_id=request.gym_id
        )
        proposal, inputs, rules = draft.proposal, draft.inputs, draft.rules
        items = module_payloads(draft.workout, planner.lighter_on(reference))
        module = {PLAN: plan_payload(followed, payload.module)}
    if not proposal.items:
        raise HTTPException(422, "There is no exercise to propose for this choice.")
    if payload.expected is not None and [str(item) for item in payload.expected] != list(
        proposal.exercise_ids
    ):
        raise HTTPException(409, "The proposal changed meanwhile. Check the new one and try again.")
    for row in rows:
        if planner.outcome(row) is None:
            row.status = ProposalStatus.SUPERSEDED
    accepted = payload.accept
    row = PlanProposal(
        user_id=user_id,
        gym_id=request.gym_id,
        model_version=model_version(session, rules, kind="planning"),
        plan_revision=followed.revision if followed else None,
        plan_module=payload.module,
        generated_on=reference,
        status=ProposalStatus.ACCEPTED if accepted else ProposalStatus.PROPOSED,
        exercises=proposal.size.exercises,
        sets=proposal.size.sets,
        inputs={
            "basis": basis_payload(proposal_basis(inputs, rules)),
            "gym_types": gym_types(inputs),
            "request": {"exercises": request.exercises, "sets": request.sets},
            "size": size_payload(proposal.size, request, choices),
            "profile": choices.profile.value,
            "previous": list(previous),
            "regions": region_payloads(proposal),
        }
        | planner.lighter_inputs(reference)
        | module,
        explanation=notes_payload(proposal),
        decided_at=utc_now() if accepted else None,
        items=[
            PlanProposalItem(position=position, version=0, **values)
            for position, values in enumerate(items)
        ],
    )
    session.add(row)
    session.flush()
    session.refresh(row)
    [result] = saved_read(planner, [row])
    session.commit()
    return result


@router.get("/proposals")
def list_proposals(
    session: DatabaseSession,
    choices: OwnerChoices,
    user_id: CurrentUserId,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[ProposalRead]:
    """Saved proposals with their outcomes, newest first."""
    rows = session.scalars(
        select(PlanProposal)
        .where(PlanProposal.user_id == user_id)
        .options(selectinload(PlanProposal.items))
        .order_by(PlanProposal.created_at.desc(), PlanProposal.id)
        .limit(limit)
    ).all()
    return saved_read(Planner(session, choices, user_id), rows)


def get_proposal(session: Session, proposal_id: UUID, *, user_id: str) -> PlanProposal:
    row = session.scalar(
        select(PlanProposal)
        .where(PlanProposal.id == str(proposal_id), PlanProposal.user_id == user_id)
        .options(selectinload(PlanProposal.items))
    )
    if row is None:
        raise HTTPException(404, "Saved proposal not found.")
    return row


@router.get("/proposals/{proposal_id}")
def read_proposal(
    proposal_id: UUID, session: DatabaseSession, choices: OwnerChoices, user_id: CurrentUserId
) -> ProposalRead:
    row = get_proposal(session, proposal_id, user_id=user_id)
    [result] = saved_read(Planner(session, choices, user_id), [row])
    return result


def open_proposal(planner: Planner, proposal_id: UUID) -> PlanProposal:
    """A proposal that can still be decided: not rejected, not replaced and not trained yet."""
    row = get_proposal(planner.session, proposal_id, user_id=planner.user_id)
    if row.status not in LIVE:
        raise HTTPException(409, "This proposal was rejected or replaced by a later one.")
    if planner.outcome(row) is not None:
        raise HTTPException(409, "A workout already followed this proposal.")
    return row


def committed(planner: Planner, row: PlanProposal) -> ProposalRead:
    planner.session.flush()
    planner.session.refresh(row, ["items"])
    [result] = saved_read(planner, [row])
    planner.session.commit()
    return result


@router.post("/proposals/{proposal_id}/accept")
def accept_proposal(
    proposal_id: UUID, session: DatabaseSession, choices: OwnerChoices, user_id: CurrentUserId
) -> ProposalRead:
    planner = Planner(session, choices, user_id)
    row = open_proposal(planner, proposal_id)
    if row.status == ProposalStatus.PROPOSED:
        row.status = ProposalStatus.ACCEPTED
        row.decided_at = utc_now()
    return committed(planner, row)


@router.post("/proposals/{proposal_id}/reject")
def reject_proposal(
    proposal_id: UUID,
    payload: RejectInput,
    session: DatabaseSession,
    choices: OwnerChoices,
    user_id: CurrentUserId,
) -> ProposalRead:
    """Reject the workout, with an optional reason and the exercises to avoid for 28 days."""
    planner = Planner(session, choices, user_id)
    row = open_proposal(planner, proposal_id)
    items = current_items(row)
    avoid = {str(item) for item in payload.avoid}
    if not avoid <= {item.exercise_id for item in items}:
        raise HTTPException(422, "Only exercises of this proposal can be avoided.")
    for item in items:
        item.avoided = item.exercise_id in avoid
    row.status = ProposalStatus.REJECTED
    row.decision_reason = (payload.reason or "").strip() or None
    row.decided_at = utc_now()
    return committed(planner, row)


OUTDATED = (
    "Your history, gym, exercises or the rules changed after this proposal was made. "
    "Make a new one."
)


def swap_in_module(
    planner: Planner, row: PlanProposal, position: int, new: str, *, in_plan: bool
) -> None:
    """Exchange the exercise of one line, for this workout or as a new revision of the plan."""
    session, items = planner.session, current_items(row)
    old, label = items[position], row.plan_module
    index, planned = line_of(old)["index"], line_of(old)["planned"]
    assert label is not None
    if row.plan_revision is None:
        raise HTTPException(409, "The plan of this workout was deleted. Make a new proposal.")
    plan = row.plan_revision.plan
    if not own_plans.same_workouts(plan, row.plan_revision):
        raise HTTPException(409, "The plan changed after this proposal was made. Make a new one.")
    if new in {item.exercise_id for item in items if item is not old}:
        raise HTTPException(409, "This exercise is in the workout already.")
    if in_plan:
        content = own_plans.content_with_exercise(plan.current, label, index, new)
        if content == own_plans.content_of(plan.current):
            raise HTTPException(422, "The plan has this exercise already.")
        row.plan_revision = own_plans.add_revision(session, plan, content, None)
        session.flush()
    followed = follow_plan(planner, plan, planner.rows())
    # What the plan has here, or what stood in for it before the owner chose anything.
    earlier = [
        item for item in row.items if item.position == old.position and not line_of(item)["swapped"]
    ]
    own_choice = not in_plan and new not in {
        planned,
        *(item.exercise_id for item in earlier if line_of(item)["planned"] == planned),
    }
    current = {line_of(item)["index"]: item.exercise_id for item in items} | {index: new}
    instead = {
        line_of(item)["index"]: item.exercise_id
        for item in items
        if item is not old and line_of(item)["swapped"]
    }
    draft = planner.module_draft(
        followed,
        label,
        as_of=row.generated_on,
        gym_id=row.gym_id,
        instead=instead | ({index: new} if own_choice else {}),
        current=current,
    )
    if reasons_to_replace(
        row,
        draft.inputs,
        draft.rules,
        lighter=planner.lighter_inputs(row.generated_on),
        today=row.generated_on,
        date_given=False,
    ):
        raise HTTPException(409, OUTDATED)
    found = {
        values["details"][PLAN]["index"]: values
        for values in module_payloads(draft.workout, planner.lighter_on(row.generated_on))
    }
    if index not in found or found[index]["exercise_id"] != new:
        raise HTTPException(409, "This exercise does not fit the rest of the workout any more.")
    for item in items:
        values = found[line_of(item)["index"]]
        if item is not old:
            fields = ("place", "reasons", "substitutes")
        elif new == old.exercise_id:
            fields = ITEM_FIELDS
        else:
            row.items.append(
                PlanProposalItem(position=old.position, version=old.version + 1, **values)
            )
            continue
        for name in fields:
            setattr(item, name, values[name])
    row.inputs = row.inputs | {PLAN: plan_payload(followed, label)}
    row.explanation = notes_payload(draft.proposal)
    row.status = ProposalStatus.MODIFIED
    row.decided_at = utc_now()


@router.post("/proposals/{proposal_id}/swap")
def swap_item(
    proposal_id: UUID,
    payload: SwapInput,
    session: DatabaseSession,
    choices: OwnerChoices,
    user_id: CurrentUserId,
) -> ProposalRead:
    """Exchange one exercise for an offered substitute, or for one it replaced before.

    In a module of an own plan the exchange is for this workout, or with ``scope`` ``plan`` also
    for the plan. Then it can be the exercise that is here already.
    """
    planner = Planner(session, choices, user_id)
    row = open_proposal(planner, proposal_id)
    planner = planner.with_profile(stored_profile(row))
    items = current_items(row)
    position = next((i for i, x in enumerate(items) if x.id == str(payload.item_id)), None)
    if position is None:
        raise HTTPException(404, "Exercise not found in this proposal.")
    old, new = items[position], str(payload.exercise_id)
    offered = {entry["exercise_id"] for entry in old.substitutes}
    offered |= {item.exercise_id for item in row.items if item.position == old.position}
    if payload.scope == "once":
        offered -= {old.exercise_id}
    elif row.plan_module is None:
        raise HTTPException(422, "This workout is not from a plan.")
    if new not in offered:
        raise HTTPException(422, "Choose one of the offered substitutes.")
    if row.plan_module is not None:
        swap_in_module(planner, row, position, new, in_plan=payload.scope == "plan")
        return committed(planner, row)
    inputs = planner.inputs(
        row.generated_on, Request(row.gym_id, exercises=row.exercises, sets=row.sets)
    )
    if reasons_to_replace(
        row,
        inputs,
        planner.rules,
        lighter=planner.lighter_inputs(row.generated_on),
        today=row.generated_on,
        date_given=False,
    ):
        raise HTTPException(409, OUTDATED)
    result = swap_exercise(
        inputs,
        [item.exercise_id for item in items],
        position,
        new,
        previous=row.inputs["previous"],
        config=planner.rules,
    )
    if result is None:
        raise HTTPException(409, "This exercise does not fit the rest of the workout any more.")
    lightener = planner.lighter_on(row.generated_on)
    for index, values in enumerate(item_payloads(result, lightener)):
        if index == position:
            row.items.append(
                PlanProposalItem(position=old.position, version=old.version + 1, **values)
            )
        else:
            for name in ("place", "reasons", "substitutes"):
                setattr(items[index], name, values[name])
    row.explanation = notes_payload(result)
    row.status = ProposalStatus.MODIFIED
    row.decided_at = utc_now()
    return committed(planner, row)


# Gyms.


def gym_read(session: Session, gym: Gym, *, user_id: str) -> GymRead:
    types = saved_types(session, gym.id, user_id=user_id)
    return GymRead(
        id=gym.id,
        name=gym.name,
        equipment_types=types or list(ASSUMED_TYPES),
        assumed=not types,
        devices=len(gym_devices(session, gym.id, user_id=user_id)),
    )


@router.get("/gyms")
def list_gyms(session: DatabaseSession, user_id: CurrentUserId) -> list[GymRead]:
    gyms = session.scalars(
        select(Gym).where(Gym.user_id == user_id).order_by(Gym.normalized_name, Gym.id)
    ).all()
    return [gym_read(session, gym, user_id=user_id) for gym in gyms]


@router.put("/gyms/{gym_id}/equipment-types")
def put_gym_types(
    gym_id: UUID, payload: GymTypesInput, session: DatabaseSession, user_id: CurrentUserId
) -> GymRead:
    """Replace the equipment types a gym has, for its proposals."""
    gym = get_gym(session, gym_id, user_id=user_id)
    wanted = set(payload.equipment_types)
    rows = session.scalars(
        select(GymEquipmentType).where(
            GymEquipmentType.gym_id == gym.id, GymEquipmentType.user_id == user_id
        )
    ).all()
    for row in rows:
        if row.equipment_type not in wanted:
            session.delete(row)
    for item in wanted - {EquipmentType(row.equipment_type) for row in rows}:
        session.add(GymEquipmentType(gym_id=gym.id, user_id=user_id, equipment_type=item))
    session.flush()
    result = gym_read(session, gym, user_id=user_id)
    session.commit()
    return result
