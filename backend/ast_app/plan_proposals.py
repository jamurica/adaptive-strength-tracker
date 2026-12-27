"""What a proposal from a module of an own plan stores besides the ordinary one, and reading it back.

A stored proposal keeps the names of the plan and the module as they were shown, so it still says
what it was made from after the plan was changed or deleted (DECISIONS 093).
"""

from collections.abc import Callable, Iterator, Mapping
from dataclasses import asdict
from datetime import date
from typing import Any
from uuid import UUID

from ast_app import own_plans
from ast_app.domain import PlanMuscle
from ast_app.models import PlanProposal, PlanProposalItem
from ast_app.own_plan_progress import FollowedPlan
from ast_app.planning.own_workout import PlannedItem, SimilarResult
from ast_app.progression import SetRead, set_read
from ast_app.schemas import APIModel
from ast_app.training import NamedGroupRead

# The key of the plan inside ``inputs`` of a proposal and ``details`` of an item.
PLAN = "plan"


class ProposalPlanRead(APIModel):
    """The module that a proposal was made from."""

    # Null when the plan was deleted.
    plan_id: UUID | None
    plan_name: str
    revision: int
    module: str
    module_name: str | None
    # The module that comes after it.
    then: str
    then_name: str | None


class SimilarResultRead(APIModel):
    """The last session of a similar exercise, as it was recorded."""

    group: NamedGroupRead
    performed_on: date
    sets: list[SetRead]


class ItemPlanRead(APIModel):
    # What the plan has on this line. It differs from the exercise when something stands in for it.
    planned_id: UUID
    planned_name: str
    # Set when the plan names only a muscle.
    muscle: PlanMuscle | None
    # The owner took another exercise for this workout.
    swapped: bool
    # For an exercise without history. No load is worked out of them.
    similar: list[SimilarResultRead]


# Storing.


def similar_payload(found: SimilarResult) -> dict[str, Any]:
    return asdict(found.key) | {
        "performed_on": found.session.performed_on.isoformat(),
        "sets": [set_read(item).model_dump(mode="json") for item in found.session.sets],
    }


def line_payload(item: PlannedItem) -> dict[str, Any]:
    return {
        "index": item.index,
        "planned": item.planned,
        "muscle": item.line.muscle.value if item.line.muscle else None,
        "swapped": item.swapped,
        "similar": [similar_payload(found) for found in item.similar],
    }


def plan_payload(followed: FollowedPlan, label: str) -> dict[str, Any]:
    then = followed.progress.after(label)
    return {
        "plan_name": followed.plan.name,
        "revision": followed.revision.number,
        "module_name": followed.name_of(label),
        # What was next when it was made. Another module next is a reason to make a new one.
        "next": followed.progress.next_label,
        "then": then,
        "then_name": followed.name_of(then),
    }


def line_of(item: PlanProposalItem) -> dict[str, Any]:
    """What is stored about the line of the plan that an item of a proposal is for."""
    return item.details[PLAN]


def check_stored(row: PlanProposal) -> None:
    """Refuse an imported proposal whose place in the plan could not be used later."""
    if row.plan_module is None:
        return
    if not isinstance(row.inputs[PLAN]["next"], str):
        raise TypeError("next")
    for item in row.items:
        if not isinstance(line_of(item)["index"], int):
            raise TypeError("index")


# What replaces a waiting proposal.


def module_wanted(row: PlanProposal, followed: FollowedPlan, module: str | None) -> str:
    """The module to show while ``row`` waits.

    One that the owner chose for it stays as long as the same module is next. A module of another
    plan says nothing here, also when it has the same letter.
    """
    progress = followed.progress
    if module is not None:
        return module
    if not of_plan(row, followed):
        return progress.next_label
    same = row.inputs[PLAN]["next"] == progress.next_label
    chosen = progress.revision.module(row.plan_module)
    return chosen.label if same and chosen is not None else progress.next_label


def of_plan(row: PlanProposal, followed: FollowedPlan) -> bool:
    return row.plan_revision is not None and row.plan_revision.plan_id == followed.plan.id


def plan_reasons(row: PlanProposal, followed: FollowedPlan, wanted: str) -> list[str]:
    if not of_plan(row, followed):
        return ["plan_changed"]
    found = []
    if not own_plans.same_workouts(followed.plan, row.plan_revision):
        found.append("plan_changed")
    if row.plan_module != wanted:
        found.append("module_changed")
    return found


# Reading.


def plan_entries(values: Mapping[str, Any]) -> Iterator[Mapping[str, Any]]:
    """The exercises that a stored item names because of the plan."""
    found = values["details"].get(PLAN)
    if found is not None:
        yield {"exercise_id": found["planned"], "equipment_id": None}
        yield from found["similar"]


def item_plan_read(
    values: Mapping[str, Any],
    exercises: Mapping[str, str],
    group: Callable[[Mapping[str, Any]], NamedGroupRead],
) -> ItemPlanRead | None:
    found = values["details"].get(PLAN)
    if found is None:
        return None
    return ItemPlanRead(
        planned_id=UUID(found["planned"]),
        planned_name=exercises[found["planned"]],
        muscle=found["muscle"],
        swapped=found["swapped"],
        similar=[
            SimilarResultRead(
                group=group(entry), performed_on=entry["performed_on"], sets=entry["sets"]
            )
            for entry in found["similar"]
        ],
    )


def proposal_plan_read(
    label: str, stored: Mapping[str, Any], *, plan_id: str | None, plan_name: str | None
) -> ProposalPlanRead:
    return ProposalPlanRead(
        plan_id=UUID(plan_id) if plan_id else None,
        plan_name=plan_name or stored["plan_name"],
        revision=stored["revision"],
        module=label,
        module_name=stored["module_name"],
        then=stored["then"],
        then_name=stored["then_name"],
    )


def stored_plan_read(row: PlanProposal) -> ProposalPlanRead | None:
    if row.plan_module is None:
        return None
    plan = row.plan_revision.plan if row.plan_revision is not None else None
    return proposal_plan_read(
        row.plan_module,
        row.inputs[PLAN],
        plan_id=plan.id if plan else None,
        plan_name=plan.name if plan else None,
    )
