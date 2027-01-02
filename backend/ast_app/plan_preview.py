"""The preview of an own plan over 8 weeks: what the rules give if the owner trains as assumed.

There is no rule here. ``next_in_plan``, the function behind the page Next workout, is asked for one
workout after the other, and each one is added to the history in memory before the next question.
Nothing is stored. The result is no forecast and no plan (DECISIONS 127).
"""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import StrEnum
from functools import cached_property
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import Field
from sqlalchemy.orm import Session

from ast_app import own_plans
from ast_app.analytics import ComparisonKey, SetObservation
from ast_app.database import get_session
from ast_app.domain import LoadingConvention, ProfileName, SetStatus, SetType
from ast_app.identity import CurrentUserId
from ast_app.models import PlanProposal, TrainingPlan
from ast_app.next_workout import (
    Asked,
    GymRef,
    ItemRead,
    Planner,
    ProposalRead,
    next_in_plan,
)
from ast_app.observation_store import LighterDays, exercise_names
from ast_app.own_plan_progress import ChosenLine, FollowedPlan, follow_plan, pure_revision
from ast_app.own_plan_targets import PlanTarget, PlanTargets
from ast_app.planning.own_plan import MAX_PLACES, PlanRevision
from ast_app.planning.preview import (
    MISSED_REPS,
    WEEKS,
    Scenario,
    done_sets,
    misses,
    training_days,
)
from ast_app.progression import ReasonRead
from ast_app.schemas import APIModel
from ast_app.training import NamedGroupRead
from ast_app.user_settings import OwnerChoices

router = APIRouter(prefix="/plans", tags=["Own training plans"])
DatabaseSession = Annotated[Session, Depends(get_session)]

# Why Next workout has no load for an exercise.
WITHOUT_LOAD = ("no_history", "no_history_here", "no_target_yet", "plan_second_session")


class PreviewInput(own_plans.PlanContent):
    """A plan as it stands in the form. ``plan_id`` is the saved one that it is or would change."""

    plan_id: UUID | None = None
    next_place: int | None = Field(default=None, ge=0, lt=MAX_PLACES)
    per_week: Literal[2, 3, 4] = 3
    scenario: Scenario = Scenario.AS_AIMED


class Direction(StrEnum):
    HARDER = "harder"
    EASIER = "easier"


class PreviewItemRead(APIModel):
    # The number of the line in the module, from 0.
    line: int
    group: NamedGroupRead
    sets: int
    rep_low: int
    rep_high: int
    # Null where only a range is given, and without a load.
    target_reps: int | None
    above_range: bool
    target_rir: float
    # Null: body weight, or nobody knows it (``needs_own_load``).
    load_kg: float | None
    needs_own_load: bool
    # The load beside that of the last ordinary workout of this line.
    change: Direction | None
    # The last set has fewer repetitions than the aim, by the scenario.
    missed: bool


class PreviewWorkoutRead(APIModel):
    # From 1, without a gap in a week off.
    number: int
    week: int
    # Days after the first workout.
    day: int
    module: str
    module_name: str | None
    lighter: bool
    items: list[PreviewItemRead]


class PreviewMissingRead(APIModel):
    """An exercise without a load, with the reason that Next workout gives."""

    exercise_name: str
    modules: list[str]
    reason: ReasonRead | None


class TargetResult(StrEnum):
    # In a workout of the preview.
    IN_PREVIEW = "in_preview"
    DONE_ALREADY = "done_already"
    NOT_IN_PREVIEW = "not_in_preview"
    NOT_COMPARABLE = "not_comparable"


class PreviewTargetRead(APIModel):
    module: str
    line: int
    exercise_name: str
    target_load_kg: float
    loading_convention: LoadingConvention
    # The target counts from this many repetitions in one set, as in the steps to it.
    repetitions: int
    result: TargetResult
    workout: int | None
    week: int | None


class EmptyLineRead(APIModel):
    """A muscle that no exercise of the library trains."""

    module: str
    reason: ReasonRead


class PlanPreviewRead(APIModel):
    version: str
    plan_name: str | None
    profile: ProfileName
    gym: GymRef | None
    per_week: int
    scenario: Scenario
    weeks: int
    missed_reps: int
    workouts: list[PreviewWorkoutRead]
    missing: list[PreviewMissingRead]
    empty: list[EmptyLineRead]
    targets: list[PreviewTargetRead]


def kg(value: float | None) -> Decimal | None:
    """A load as it is stored when the owner enters what the page shows."""
    return None if value is None else Decimal(str(value))


def key_of(item: ItemRead) -> ComparisonKey:
    group = item.group
    return ComparisonKey(
        exercise_id=str(group.exercise_id),
        equipment_id=str(group.equipment_id) if group.equipment_id else None,
        loading_convention=group.loading_convention,
        execution=group.execution,
    )


@dataclass(frozen=True, kw_only=True)
class Step:
    """One workout of the preview."""

    number: int
    week: int
    day: date
    proposal: ProposalRead
    missed: frozenset[str]

    @property
    def workout_id(self) -> str:
        return f"preview-{self.number:03}"

    @property
    def module(self) -> str:
        assert self.proposal.plan is not None
        return self.proposal.plan.module

    @property
    def lines(self) -> list[ChosenLine]:
        return [
            ChosenLine(item.plan.muscle, str(item.plan.planned_id), str(item.group.exercise_id))
            for item in self.proposal.items
            if item.plan is not None
        ]

    def sets(self, lighter_weeks: Sequence[LighterDays]) -> list[SetObservation]:
        """The workout as it would be read from the database after it was saved.

        Only a load that nobody knows is different: the owner would enter one, and here it stays open.
        """
        lighter = any(week.has(self.day) for week in lighter_weeks)
        return [
            SetObservation(
                key=key_of(item),
                workout_id=self.workout_id,
                set_id=f"{self.workout_id}-{position}-{index}",
                performed_on=self.day,
                set_type=SetType.WORKING,
                status=SetStatus.COMPLETED,
                weight_kg=kg(item.load_kg),
                repetitions=repetitions,
                rir=rir,
                order=(position, index),
                lighter=lighter,
            )
            for position, item in enumerate(self.proposal.items)
            for index, (repetitions, rir) in enumerate(
                done_sets(
                    item.sets,
                    item.target_reps or item.rep_low,
                    Decimal(str(item.target_rir)),
                    missed=str(item.group.exercise_id) in self.missed,
                )
            )
        ]


@dataclass
class Preview:
    """Goes through the workouts of a plan, each with those before it in the history."""

    planner: Planner
    plan: TrainingPlan
    # The plan after a change that is only in the form.
    draft: PlanRevision | None
    rows: Sequence[PlanProposal]
    per_week: int
    scenario: Scenario
    steps: list[Step] = field(default_factory=list)

    @cached_property
    def waiting(self) -> PlanProposal | None:
        """A saved proposal without its workout. Next workout shows it, or takes its gym."""
        rows = self.rows
        return rows[0] if rows and self.planner.outcome(rows[0]) is None else None

    def followed(self, planner: Planner) -> FollowedPlan:
        return follow_plan(
            planner,
            self.plan,
            self.rows,
            draft=self.draft,
            followed={step.workout_id: (step.module, step.lines) for step in self.steps},
        )

    def asked(self, day: date | None) -> Asked:
        gym_id = self.waiting.gym_id if self.waiting is not None else None
        return Asked(
            as_of=day,
            gym=UUID(gym_id) if gym_id else "any",
            exercises=None,
            sets=None,
            profile=None,
        )

    def propose(self, planner: Planner, day: date | None) -> ProposalRead:
        # A saved proposal belongs to the saved plan, and only the first workout can be it.
        rows = self.rows if self.draft is None and not self.steps else ()
        return next_in_plan(planner, self.followed(planner), rows, None, self.asked(day)).proposal

    def run(self, as_of: date | None) -> Planner:
        """Every workout from that day on, and the planner that has them all in its history."""
        planner = self.planner
        first = self.propose(planner, as_of)
        sets: list[SetObservation] = []
        entered: dict[str, str] = {}
        times: Counter[str] = Counter()
        # A proposal that was saved on an earlier day and still waits is trained today.
        start = max(first.as_of, planner.reference_date(as_of))
        days = training_days(start, self.per_week, self.scenario)
        for number, (week, day) in enumerate(days, start=1):
            proposal = first if number == 1 else self.propose(planner, day)
            names = [str(item.group.exercise_id) for item in proposal.items]
            times.update(names)
            step = Step(
                number=number,
                week=week,
                day=day,
                proposal=proposal,
                missed=frozenset(name for name in names if misses(self.scenario, times[name])),
            )
            self.steps.append(step)
            sets += step.sets(self.planner.lighter_weeks)
            entered[step.workout_id] = day.isoformat()
            planner = self.planner.with_workouts(sets, entered)
        return planner


def change_of(item: ItemRead, before: ItemRead | None) -> Direction | None:
    """Whether the load of a line rose or fell. Less assistance is the harder one."""
    if before is None or key_of(item) != key_of(before):
        return None
    if item.load_kg is None or before.load_kg is None or item.load_kg == before.load_kg:
        return None
    assisted = item.group.loading_convention == LoadingConvention.ASSISTANCE
    return Direction.HARDER if (item.load_kg > before.load_kg) != assisted else Direction.EASIER


def workouts_read(
    steps: Sequence[Step], lines: Mapping[int, list[int]]
) -> list[PreviewWorkoutRead]:
    """``lines`` has the number of the line for each item of a step."""
    last: dict[tuple[str, int], ItemRead] = {}
    found = []
    for step in steps:
        plan, lighter = step.proposal.plan, step.proposal.lighter is not None
        assert plan is not None
        items = []
        for line, item in zip(lines[step.number], step.proposal.items, strict=True):
            place = (step.module, line)
            items.append(
                PreviewItemRead(
                    line=line,
                    group=item.group,
                    sets=item.sets,
                    rep_low=item.rep_low,
                    rep_high=item.rep_high,
                    target_reps=None if item.needs_own_load else item.target_reps,
                    above_range=item.above_range and not item.needs_own_load,
                    target_rir=item.target_rir,
                    load_kg=item.load_kg,
                    needs_own_load=item.needs_own_load,
                    change=None if lighter else change_of(item, last.get(place)),
                    missed=not item.needs_own_load and str(item.group.exercise_id) in step.missed,
                )
            )
            if not lighter:
                last[place] = item
        found.append(
            PreviewWorkoutRead(
                number=step.number,
                week=step.week,
                day=(step.day - steps[0].day).days,
                module=step.module,
                module_name=plan.module_name,
                lighter=lighter,
                items=items,
            )
        )
    return found


def line_numbers(step: Step, revision: PlanRevision) -> list[int]:
    """The number of the line in its module for each exercise. A line without one is left out."""
    module = revision.module(step.module)
    assert module is not None
    free = dict(enumerate(module.lines))
    found = []
    for line in step.lines:
        wanted = line.muscle or line.planned
        number = next(n for n, item in free.items() if (item.muscle or item.exercise_id) == wanted)
        del free[number]
        found.append(number)
    return found


def missing_read(steps: Sequence[Step]) -> list[PreviewMissingRead]:
    first: dict[UUID, ItemRead] = {}
    modules: dict[UUID, dict[str, None]] = {}
    for step in steps:
        for item in step.proposal.items:
            if item.needs_own_load:
                exercise_id = item.group.exercise_id
                first.setdefault(exercise_id, item)
                modules.setdefault(exercise_id, {})[step.module] = None
    return [
        PreviewMissingRead(
            exercise_name=item.group.exercise_name,
            modules=list(modules[exercise_id]),
            reason=next((entry for entry in item.reasons if entry.code in WITHOUT_LOAD), None),
        )
        for exercise_id, item in first.items()
    ]


def empty_read(steps: Sequence[Step]) -> list[EmptyLineRead]:
    first = {step.module: step for step in reversed(steps)}
    return [
        EmptyLineRead(module=label, reason=note)
        for label in sorted(first)
        for note in first[label].proposal.notes
        if note.code == "plan_muscle_empty"
    ]


def targets_read(found: PlanTargets, steps: Sequence[Step]) -> list[PreviewTargetRead]:
    """The first workout that reaches each target load, by the rule of the steps to it."""
    by_id = {step.workout_id: step for step in steps}
    names = exercise_names(found.planner.session, (item.key.exercise_id for item in found.lines))

    def target_read(target: PlanTarget) -> PreviewTargetRead:
        line, path = target.line, found.path(target)
        assert line.target_load_kg is not None and line.loading_convention is not None
        step = by_id.get(path.reached.workout_id) if path and path.reached else None
        if path is None:
            result = TargetResult.NOT_COMPARABLE
        elif path.reached is None:
            result = TargetResult.NOT_IN_PREVIEW
        else:
            result = TargetResult.IN_PREVIEW if step else TargetResult.DONE_ALREADY
        return PreviewTargetRead(
            module=target.module,
            line=target.index,
            exercise_name=names[target.key.exercise_id],
            target_load_kg=float(line.target_load_kg),
            loading_convention=line.loading_convention,
            repetitions=target.candidate.rep_low,
            result=result,
            workout=step.number if step else None,
            week=step.week if step else None,
        )

    return [target_read(item) for item in found.lines]


@router.post("/preview")
def preview_plan(
    payload: PreviewInput,
    session: DatabaseSession,
    choices: OwnerChoices,
    user_id: CurrentUserId,
    as_of: Annotated[date | None, Query()] = None,
) -> PlanPreviewRead:
    """Eight weeks of a plan under an assumption, also of one that is off or not saved.

    The first workout is the one of Next workout, once the plan is on, also for another day
    ``as_of``. Nothing is stored.
    """
    saved = None
    if payload.plan_id is not None:
        saved = own_plans.get_plan(session, payload.plan_id, user_id=user_id)
    content = own_plans.stored_content(session, payload, user_id=user_id)
    draft = None
    if (
        saved is None
        or payload.next_place is not None
        or content != own_plans.content_of(saved.current)
    ):
        draft = own_plans.new_revision(
            session,
            content,
            number=saved.current.number + 1 if saved is not None else 1,
            first_place=payload.next_place,
            user_id=user_id,
        )
    planner = Planner(session, choices, user_id)
    preview = Preview(
        planner=planner,
        # Without a saved one, a plan that no session knows, so nothing can store it.
        plan=saved or TrainingPlan(user_id=user_id, name="", revisions=[draft]),
        draft=pure_revision(draft) if saved is not None and draft is not None else None,
        rows=planner.rows(),
        per_week=payload.per_week,
        scenario=payload.scenario,
    )
    after = preview.run(as_of)
    steps = preview.steps
    followed = preview.followed(after)
    revision = followed.progress.revision
    first = steps[0].proposal
    return PlanPreviewRead(
        version=first.version,
        plan_name=saved.name if saved is not None else None,
        profile=first.profile,
        gym=first.gym,
        per_week=payload.per_week,
        scenario=payload.scenario,
        weeks=WEEKS,
        missed_reps=MISSED_REPS,
        workouts=workouts_read(
            steps, {step.number: line_numbers(step, revision) for step in steps}
        ),
        missing=missing_read(steps),
        empty=empty_read(steps),
        targets=targets_read(
            PlanTargets(planner=after, followed=followed, as_of=steps[-1].day), steps
        ),
    )
