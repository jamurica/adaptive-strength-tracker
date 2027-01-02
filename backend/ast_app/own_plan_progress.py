"""Where the owner is in an own plan, worked out from the workouts on every request.

This module joins the stored plan, the workouts, the corrections and the accepted proposals for the
pure rules of ``ast_app.planning.own_plan``. Nothing here is stored (DECISIONS 093).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from functools import cached_property
from typing import TYPE_CHECKING, NamedTuple
from uuid import UUID

from sqlalchemy.orm import Session

from ast_app.domain import PlanMuscle, ProposalStatus
from ast_app.models import PlanProposal, TrainingPlan, TrainingPlanRevision
from ast_app.observation_store import exercise_names, workout_titles
from ast_app.own_plans import plan_modules
from ast_app.planning.own_plan import (
    AcceptedModule,
    DecidedBy,
    DoneWorkout,
    Likeness,
    PlanLine,
    PlannedWorkout,
    PlanRevision,
    Progress,
    Verdict,
    follow,
)
from ast_app.planning.own_workout import kept_in_every_module, own_plan_rules
from ast_app.planning.regions import RegionMap
from ast_app.schemas import APIModel

if TYPE_CHECKING:
    from ast_app.next_workout import Planner

ACCEPTED = (ProposalStatus.ACCEPTED, ProposalStatus.MODIFIED)


@dataclass(frozen=True)
class FollowedPlan:
    """A plan with the owner's place in it."""

    plan: TrainingPlan
    progress: Progress
    # The exercise that the plan had for one trained instead, by workout and exercise.
    swapped: Mapping[tuple[str, str], str]
    # Every version of the plan, the oldest first.
    revisions: tuple[PlanRevision, ...]

    @property
    def revision(self) -> TrainingPlanRevision:
        return self.plan.current

    @cached_property
    def kept(self) -> dict[str, dict[int, str]]:
        """What each muscle line keeps, by module and number of the line."""
        return kept_in_every_module(self.progress, self.swapped)

    def name_of(self, label: str | None) -> str | None:
        module = self.progress.revision.module(label)
        return module.name if module is not None else None


def pure_revision(row: TrainingPlanRevision) -> PlanRevision:
    return PlanRevision(
        number=row.number,
        places=tuple(row.places),
        modules=plan_modules(row),
        first_place=row.first_place,
        known_on=row.known_on,
        known_workouts=frozenset(row.known_workouts),
    )


def done_workouts(planner: "Planner") -> list[DoneWorkout]:
    """Every workout with a counted set, with its exercises in their order."""
    exercises: dict[str, dict[str, None]] = {}
    days = {}
    for item in planner.counted:
        exercises.setdefault(item.workout_id, {})[item.key.exercise_id] = None
        days[item.workout_id] = item.performed_on
    return [
        DoneWorkout(
            workout_id=name,
            performed_on=days[name],
            entered=planner.entered[name],
            exercises=tuple(found),
        )
        for name, found in exercises.items()
    ]


def likeness(planner: "Planner") -> Likeness:
    # The regions of a plan: with the obliques, which a proposal without a plan leaves out.
    regions = RegionMap(own_plan_rules(planner.rules))
    muscles = planner.muscles
    return Likeness(
        muscles=muscles,
        primary={name: regions.primary(shares) for name, shares in muscles.items()},
    )


def followed_proposals(
    planner: "Planner", plan: TrainingPlan, rows: Sequence[PlanProposal]
) -> tuple[dict[str, AcceptedModule], dict[tuple[str, str], str]]:
    """What the accepted proposals of the plan say about the workouts that followed them.

    First the module of each workout with its exercises, then its swaps: the planned exercise of one
    trained instead.
    """
    revisions = {revision.id for revision in plan.revisions}
    modules: dict[str, AcceptedModule] = {}
    swapped: dict[tuple[str, str], str] = {}
    for row in rows:
        if row.plan_revision_id not in revisions or row.status not in ACCEPTED:
            continue
        outcome = planner.outcome(row)
        if outcome is None or row.plan_module is None or outcome.workout_id in modules:
            continue
        last = {item.position: item for item in row.items}
        lines = [
            ChosenLine(line["muscle"], line["planned"], item.exercise_id)
            for item in last.values()
            if (line := item.details.get("plan")) is not None
        ]
        modules[outcome.workout_id] = accepted_module(row.plan_module, lines)
        swapped |= swaps(outcome.workout_id, lines)
    return modules, swapped


class ChosenLine(NamedTuple):
    """A line of an accepted module, with the exercise of that workout."""

    muscle: str | None
    planned: str
    exercise_id: str


def accepted_module(label: str, lines: Sequence[ChosenLine]) -> AcceptedModule:
    return AcceptedModule(
        label=label, chosen=tuple((line.muscle or line.planned, line.exercise_id) for line in lines)
    )


def swaps(workout_id: str, lines: Sequence[ChosenLine]) -> dict[tuple[str, str], str]:
    return {
        (workout_id, line.exercise_id): line.planned
        for line in lines
        if line.planned != line.exercise_id
    }


def follow_plan(
    planner: "Planner",
    plan: TrainingPlan,
    rows: Sequence[PlanProposal],
    *,
    draft: PlanRevision | None = None,
    followed: Mapping[str, tuple[str, Sequence[ChosenLine]]] | None = None,
) -> FollowedPlan:
    """``rows`` are the live proposals of the owner, newest first.

    With a ``draft``, the plan as it would be after that change is saved. ``followed`` has the module
    and its lines of workouts that are only in memory, as if their proposals had been accepted.
    """
    accepted, swapped = followed_proposals(planner, plan, rows)
    for workout_id, (label, lines) in (followed or {}).items():
        accepted[workout_id] = accepted_module(label, lines)
        swapped |= swaps(workout_id, lines)
    revisions = tuple(pure_revision(row) for row in plan.revisions)
    if draft is not None:
        revisions = (*revisions, draft)
    progress = follow(
        revisions,
        done_workouts(planner),
        likeness(planner),
        marks={mark.workout_id: mark.module for mark in plan.marks},
        accepted=accepted,
    )
    return FollowedPlan(plan=plan, progress=progress, swapped=swapped, revisions=revisions)


def new_progress(planner: "Planner", draft: PlanRevision) -> Progress:
    """A plan that was never saved. Every workout is from before it."""
    return follow((draft,), done_workouts(planner), likeness(planner))


# Reading.


class LineName(APIModel):
    """What a line asks for: an exercise by its name, or a muscle."""

    exercise_name: str | None
    muscle: PlanMuscle | None


class CountedWorkoutRead(APIModel):
    workout_id: UUID
    workout_title: str | None
    performed_on: date
    verdict: Verdict
    decided_by: DecidedBy
    # The module it counts as, or the closest one when it does not count. Null: none is close.
    module: str | None
    module_name: str | None
    # Modules that fit equally. Only the owner can say which one it was.
    choices: list[str]
    trained: int
    lines: int
    missing: list[LineName]
    # The revision of the plan that applied then.
    revision: int


class ModuleRead(APIModel):
    label: str
    name: str | None
    last_done: date | None
    # The module that comes after it, when it is trained now.
    then: str
    in_order: bool


class SkippedRead(APIModel):
    label: str
    name: str | None
    last_done: date | None


class PlanProgressRead(APIModel):
    plan_id: UUID
    plan_name: str
    revision: int
    order: list[str]
    # The next place in the order, and its module.
    next_place: int
    next: str
    next_name: str | None
    # The last workout that counted.
    last: CountedWorkoutRead | None
    skipped: list[SkippedRead]
    # The newest workout that fits two modules equally, while nothing counted after it.
    question: CountedWorkoutRead | None
    # The newest workout with less than half of a module, which can be counted as done.
    not_counted: CountedWorkoutRead | None
    modules: list[ModuleRead]


def counted_reads(
    session: Session, items: list[PlannedWorkout], *, user_id: str
) -> list[CountedWorkoutRead]:
    titles = workout_titles(session, (item.workout.workout_id for item in items), user_id=user_id)
    missing = {id(item): item.fit.missing if item.fit else () for item in items}
    names = exercise_names(
        session,
        {line.exercise_id for lines in missing.values() for line in lines if line.exercise_id},
    )

    def line_name(line: PlanLine) -> LineName:
        return LineName(exercise_name=names.get(line.exercise_id or ""), muscle=line.muscle)

    return [
        CountedWorkoutRead(
            workout_id=UUID(item.workout.workout_id),
            workout_title=titles.get(item.workout.workout_id),
            performed_on=item.workout.performed_on,
            verdict=item.verdict,
            decided_by=item.decided_by,
            module=item.fit.module.label if item.fit else None,
            module_name=item.fit.module.name if item.fit else None,
            choices=list(item.choices),
            trained=len(item.fit.trained) if item.fit else 0,
            lines=len(item.fit.module.lines) if item.fit else 0,
            missing=[line_name(line) for line in missing[id(item)]],
            revision=item.revision.number,
        )
        for item in items
    ]


def progress_read(session: Session, followed: FollowedPlan, *, user_id: str) -> PlanProgressRead:
    progress, plan = followed.progress, followed.plan
    named = [progress.last_counted, progress.question, progress.not_counted]
    known = {
        read.workout_id: read
        for read in counted_reads(session, [item for item in named if item], user_id=user_id)
    }
    last, question, not_counted = (
        known[UUID(item.workout.workout_id)] if item else None for item in named
    )
    return PlanProgressRead(
        plan_id=plan.id,
        plan_name=plan.name,
        revision=plan.current.number,
        order=list(progress.revision.places),
        next_place=progress.next_place,
        next=progress.next_label,
        next_name=followed.name_of(progress.next_label),
        last=last,
        skipped=[
            SkippedRead(
                label=item.label, name=followed.name_of(item.label), last_done=item.last_done
            )
            for item in progress.skipped
        ],
        question=question,
        not_counted=not_counted,
        modules=[
            ModuleRead(
                label=module.label,
                name=module.name,
                last_done=progress.last_done.get(module.label),
                then=progress.after(module.label),
                in_order=module.label in progress.revision.places,
            )
            for module in progress.revision.modules
        ],
    )
