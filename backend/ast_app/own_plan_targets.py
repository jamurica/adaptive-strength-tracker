"""The way to the target loads of a plan, and whether the pace is enough (DECISIONS 097, 098).

A target is only shown here. The next workout does not read it, so a plan with a target gives the
same loads as one without. Everything is worked out on the request and nothing is stored.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from enum import StrEnum
from functools import cached_property
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ast_app import own_plans
from ast_app.analytics import ComparisonKey
from ast_app.analytics.observations import BODY_MASS_CONVENTIONS
from ast_app.database import get_session
from ast_app.domain import GoalRecordStatus, LoadingConvention
from ast_app.forecasting import GoalSpec, GoalType, GroupHistory, build_histories
from ast_app.forecasting.target_pace import PaceState, TargetPace, target_pace
from ast_app.forecasting.target_path import PathState, TargetPath, target_path
from ast_app.goals import (
    MeasuredSetRead,
    Names,
    PaceRead,
    goal_spec,
    measured_read,
    names_for,
    pace_read,
    reference_date,
)
from ast_app.identity import CurrentUserId
from ast_app.models import Goal
from ast_app.next_workout import Planner, Request
from ast_app.own_plan_progress import FollowedPlan, follow_plan
from ast_app.planning.candidates import Candidate
from ast_app.planning.own_plan import DoneWorkout, PlanLine, PlanRevision
from ast_app.planning.own_workout import line_targets, named_exercises, own_plan_rules
from ast_app.progression import ReasonRead, reasons_read
from ast_app.schemas import APIModel
from ast_app.strength import optional_kg
from ast_app.training import NamedGroupRead
from ast_app.user_settings import OwnerChoices

router = APIRouter(prefix="/plans", tags=["Own training plans"])
DatabaseSession = Annotated[Session, Depends(get_session)]


class TargetState(StrEnum):
    NO_HISTORY = PathState.NO_HISTORY.value
    UNDERWAY = PathState.UNDERWAY.value
    REACHED = PathState.REACHED.value
    DONE_BEFORE = PathState.DONE_BEFORE.value
    # The exercise is logged in another way than the target is written, or in an unknown one.
    NOT_COMPARABLE = "not_comparable"


class StepRead(APIModel):
    load_kg: float
    # The first set that did it. Null: not yet.
    done: MeasuredSetRead | None


class TargetPaceRead(APIModel):
    """The recent pace beside the one that the date asks for, in estimated 1RM. No forecast."""

    state: PaceState
    needed: PaceRead | None
    recent: PaceRead | None
    reasons: list[ReasonRead]
    notes: list[ReasonRead]
    # At least this many more sessions are needed for a comparison.
    sessions_missing: int | None
    # The days between two sessions, when they are too far apart for one.
    too_rare_days: float | None


class PlanTargetRead(APIModel):
    module: str
    # The number of the line in the module, from 0.
    line: int
    exercise_id: UUID
    exercise_name: str
    target_load_kg: float
    loading_convention: LoadingConvention
    # The target counts from this many repetitions in one set, the lower end of the range.
    repetitions: int
    state: TargetState
    # What the target is compared with: the way of logging and the device of the next workout.
    group: NamedGroupRead | None
    # Where the way began. Null while no set had enough repetitions.
    start: MeasuredSetRead | None
    reached: MeasuredSetRead | None
    steps: list[StepRead]
    # The first step that is not done. Null when none is left.
    next_load_kg: float | None
    # The loads of the device end before the target.
    ends_early: bool
    # The load of the next workout, which does not depend on the target.
    proposed_load_kg: float | None
    # The hardest set that did a step, at any date.
    best: MeasuredSetRead | None
    # The load of the next workout is clearly easier than what ``best`` did. What is done stays done,
    # but it is not the level of today.
    now_lower: bool
    target_by: date | None
    # Null without a date, and when the target is done.
    pace: TargetPaceRead | None
    # The owner's active goal that asks for the same.
    goal_id: UUID | None


class PlanTargetsRead(APIModel):
    as_of: date
    revision: int
    targets: list[PlanTargetRead]


@dataclass(frozen=True)
class PlanTarget:
    """A line with a target load, and what the next workout has for it."""

    module: str
    index: int
    line: PlanLine
    candidate: Candidate

    @property
    def key(self) -> ComparisonKey:
        return self.candidate.key

    @property
    def goal(self) -> GoalSpec:
        return GoalSpec(
            # An exercise that was never logged has the way of logging from the library.
            key=replace(self.key, loading_convention=self.line.loading_convention),
            goal_type=GoalType.LOAD_FOR_REPS,
            target_load_kg=self.line.target_load_kg,
            target_repetitions=self.candidate.rep_low,
            deadline=self.line.target_by,
        )

    @property
    def trained(self) -> bool:
        found = self.candidate.recommendation
        return found is not None and bool(found.sessions)

    @property
    def comparable(self) -> bool:
        found = self.candidate.recommendation
        same = self.key.loading_convention == self.line.loading_convention
        return same and found is not None and found.scale is not None


@dataclass(frozen=True)
class PlanTargets:
    """The targets of one plan with the history of their exercises."""

    planner: Planner
    followed: FollowedPlan
    as_of: date

    @cached_property
    def lines(self) -> list[PlanTarget]:
        progress = self.followed.progress
        wanted = {
            module.label: [n for n, line in enumerate(module.lines) if has_target(line)]
            for module in progress.revision.modules
        }
        if not any(wanted.values()):
            return []
        rules = own_plan_rules(self.planner.rules)
        inputs = self.planner.inputs(
            self.as_of,
            Request(),
            rules=rules,
            named=named_exercises(progress, self.followed.kept),
        )
        found = []
        for module in progress.revision.modules:
            targets = line_targets(
                inputs, self.planner.sources, progress, module.label, config=rules
            )
            found += [
                PlanTarget(module.label, index, module.lines[index], targets[index])
                for index in wanted[module.label]
            ]
        return found

    @cached_property
    def histories(self) -> Mapping[ComparisonKey, GroupHistory]:
        keys = {item.key for item in self.lines}
        sources = self.planner.sources
        return build_histories(
            [
                item
                for item in self.planner.observations
                if item.key in keys and item.performed_on <= self.as_of
            ],
            body_mass=sources.body_mass,
            strength=sources.strength,
        )

    def is_before(self, line: PlanLine) -> Callable[[date, str], bool]:
        """Whether a workout is from before the plan had this target."""
        written = written_in(self.followed.revisions, line)

        def before(day: date, workout_id: str) -> bool:
            workout = DoneWorkout(workout_id=workout_id, performed_on=day, exercises=())
            return not written.has(workout)

        return before

    def path(self, target: PlanTarget) -> TargetPath | None:
        """None when the target cannot be compared with what was logged."""
        if not target.trained:
            return TargetPath(state=PathState.NO_HISTORY)
        if not target.comparable:
            return None
        found = target.candidate.recommendation
        assert found is not None and found.scale is not None
        return target_path(
            target.goal,
            self.histories.get(target.key),
            as_of=self.as_of,
            scale=found.scale,
            is_before=self.is_before(target.line),
            working_load_kg=target.candidate.load_kg,
            comparable=self.lifted(target),
            config=self.planner.sources.progression,
        )

    def lifted(self, target: PlanTarget) -> Callable[[Decimal], Decimal | None]:
        """The load that is lifted, for added weight and assistance with the body mass of today."""
        convention = target.key.loading_convention
        mass = self.planner.sources.body_mass.on(self.as_of)

        def load(recorded: Decimal) -> Decimal | None:
            if convention not in BODY_MASS_CONVENTIONS:
                return recorded
            if mass is None:
                return None
            added = convention == LoadingConvention.ADDED
            return mass.body_mass_kg + (recorded if added else -recorded)

        return load

    def pace(self, target: PlanTarget, path: TargetPath | None) -> TargetPace | None:
        open_yet = path is not None and path.state in (PathState.UNDERWAY, PathState.NO_HISTORY)
        if target.line.target_by is None or not open_yet:
            return None
        sources = self.planner.sources
        return target_pace(
            target.goal,
            self.histories.get(target.goal.key),
            as_of=self.as_of,
            body_mass=sources.body_mass,
            strength=sources.strength,
        )

    @cached_property
    def goals(self) -> dict[GoalSpec, str]:
        """The active goals by what they ask for, whatever their date and their schedule."""
        rows = self.planner.session.scalars(
            select(Goal)
            .where(
                Goal.user_id == self.planner.user_id,
                Goal.status == GoalRecordStatus.ACTIVE,
                Goal.exercise_id.in_({item.key.exercise_id for item in self.lines}),
            )
            .order_by(Goal.created_at.desc(), Goal.id)
        )
        return {asked(goal_spec(row)): row.id for row in rows}

    def goal_id(self, target: PlanTarget) -> UUID | None:
        # Without a comparable load there is no goal that could ask for the same.
        found = self.goals.get(asked(target.goal)) if target.comparable else None
        return UUID(found) if found is not None else None


def asked(goal: GoalSpec) -> GoalSpec:
    return replace(goal, deadline=None, planned_sessions_per_week=None)


def has_target(line: PlanLine) -> bool:
    if line.exercise_id is None or line.target_load_kg is None:
        return False
    # A plan from before the check of 0 kg may still have one, and it asks for nothing.
    return line.target_load_kg > 0 or line.loading_convention in own_plans.ZERO_LOADS


def written_in(revisions: tuple[PlanRevision, ...], line: PlanLine) -> PlanRevision:
    """The revision that this target is from. Until now every later one has had it too.

    Another range, other sets or another module do not make it a new target.
    """

    def same(other: PlanLine) -> bool:
        return (other.exercise_id, other.target_load_kg, other.loading_convention) == (
            line.exercise_id,
            line.target_load_kg,
            line.loading_convention,
        )

    first = revisions[-1]
    for revision in reversed(revisions[:-1]):
        if not any(same(other) for module in revision.modules for other in module.lines):
            break
        first = revision
    return first


def pace_of(found: TargetPace | None) -> TargetPaceRead | None:
    if found is None:
        return None
    return TargetPaceRead(
        state=found.state,
        needed=pace_read(found.needed),
        recent=pace_read(found.recent),
        reasons=reasons_read(found.reasons),
        notes=reasons_read(found.notes),
        sessions_missing=found.sessions_missing,
        too_rare_days=found.too_rare_days,
    )


def target_read(found: PlanTargets, target: PlanTarget, names: Names) -> PlanTargetRead:
    line, candidate, path = target.line, target.candidate, found.path(target)
    assert line.target_load_kg is not None and line.loading_convention is not None
    step = path.next_step if path is not None else None
    return PlanTargetRead(
        module=target.module,
        line=target.index,
        exercise_id=UUID(candidate.exercise_id),
        exercise_name=names.exercises[candidate.exercise_id],
        target_load_kg=float(line.target_load_kg),
        loading_convention=line.loading_convention,
        repetitions=candidate.rep_low,
        state=TargetState(path.state) if path is not None else TargetState.NOT_COMPARABLE,
        group=names.group(target.key) if target.trained else None,
        start=measured_read(path.start) if path is not None else None,
        reached=measured_read(path.reached) if path is not None else None,
        steps=[
            StepRead(load_kg=float(item.load_kg), done=measured_read(item.done))
            for item in (path.steps if path is not None else ())
        ],
        next_load_kg=optional_kg(step.load_kg) if step is not None else None,
        ends_early=path is not None and path.ends_early,
        proposed_load_kg=optional_kg(candidate.load_kg),
        best=measured_read(path.best) if path is not None else None,
        now_lower=path is not None and path.now_lower,
        target_by=line.target_by,
        pace=pace_of(found.pace(target, path)),
        goal_id=found.goal_id(target),
    )


@router.get("/{plan_id}/targets")
def plan_targets(
    plan_id: UUID,
    session: DatabaseSession,
    choices: OwnerChoices,
    user_id: CurrentUserId,
    as_of: Annotated[date | None, Query()] = None,
) -> PlanTargetsRead:
    """The steps to every target load of a plan, also of one that is off, and the pace to its date."""
    plan = own_plans.get_plan(session, plan_id, user_id=user_id)
    planner = Planner(session, choices, user_id)
    found = PlanTargets(
        planner=planner,
        followed=follow_plan(planner, plan, planner.rows()),
        as_of=reference_date(as_of),
    )
    names = names_for(session, (item.key for item in found.lines), user_id=user_id)
    return PlanTargetsRead(
        as_of=found.as_of,
        revision=plan.current.number,
        targets=[target_read(found, item, names) for item in found.lines],
    )
