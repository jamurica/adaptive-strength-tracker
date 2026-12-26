"""Where the owner is in an own plan, worked out from the workouts on every request.

This module joins the stored plan, the workouts, the corrections and the accepted proposals for the
pure rules of ``ast_app.planning.own_plan``. Nothing here is stored (DECISIONS 093).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cached_property
from typing import TYPE_CHECKING

from sqlalchemy import select

from ast_app.domain import ProposalStatus
from ast_app.models import PlanProposal, TrainingPlan, TrainingPlanRevision, Workout
from ast_app.observation_store import load_muscle_assignments
from ast_app.own_plans import plan_modules
from ast_app.planning.own_plan import DoneWorkout, Likeness, PlanRevision, Progress, follow
from ast_app.planning.own_workout import kept_in_every_module
from ast_app.planning.regions import RegionMap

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
    entered = dict(
        planner.session.execute(
            select(Workout.id, Workout.created_at).where(Workout.user_id == planner.user_id)
        )
        .tuples()
        .all()
    )
    return [
        DoneWorkout(
            workout_id=name,
            performed_on=days[name],
            entered=entered[name].isoformat(),
            exercises=tuple(found),
        )
        for name, found in exercises.items()
    ]


def likeness(planner: "Planner") -> Likeness:
    regions = RegionMap(planner.rules)
    muscles = load_muscle_assignments(planner.session)
    return Likeness(
        muscles=muscles,
        primary={name: regions.primary(shares) for name, shares in muscles.items()},
    )


def followed_proposals(
    planner: "Planner", plan: TrainingPlan, rows: Sequence[PlanProposal]
) -> tuple[dict[str, str], dict[tuple[str, str], str]]:
    """What the accepted proposals of the plan say about the workouts that followed them.

    First the module of each workout, then its swaps: the planned exercise of one trained instead.
    """
    revisions = {revision.id for revision in plan.revisions}
    modules: dict[str, str] = {}
    swapped: dict[tuple[str, str], str] = {}
    for row in rows:
        if row.plan_revision_id not in revisions or row.status not in ACCEPTED:
            continue
        outcome = planner.outcome(row)
        if outcome is None or row.plan_module is None or outcome.workout_id in modules:
            continue
        modules[outcome.workout_id] = row.plan_module
        last = {item.position: item for item in row.items}
        for item in last.values():
            planned = item.details.get("plan", {}).get("planned")
            if planned is not None and planned != item.exercise_id:
                swapped[outcome.workout_id, item.exercise_id] = planned
    return modules, swapped


def follow_plan(
    planner: "Planner", plan: TrainingPlan, rows: Sequence[PlanProposal]
) -> FollowedPlan:
    """``rows`` are the live proposals of the owner, newest first."""
    accepted, swapped = followed_proposals(planner, plan, rows)
    progress = follow(
        [pure_revision(row) for row in plan.revisions],
        done_workouts(planner),
        likeness(planner),
        marks={mark.workout_id: mark.module for mark in plan.marks},
        accepted=accepted,
    )
    return FollowedPlan(plan=plan, progress=progress, swapped=swapped)
