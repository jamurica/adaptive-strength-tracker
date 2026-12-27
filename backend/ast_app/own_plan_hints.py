"""Hints for an own plan: what a round leaves out, and an exercise that is always replaced.

A hint only offers changes. The form of the plan makes them, after a preview, and saves them as any
other change (DECISIONS 099). Stored is only which hints the owner has hidden, for one revision of
the plan. A plan that is not saved yet has the same hints, and they never keep it from being saved.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from functools import cached_property
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field
from sqlalchemy.orm import Session

from ast_app import own_plans
from ast_app.database import get_session
from ast_app.domain import PlanMuscle
from ast_app.goals import reference_date
from ast_app.identity import CurrentUserId
from ast_app.models import TrainingPlanRevision
from ast_app.next_workout import Planner, Request
from ast_app.observation_store import exercise_names
from ast_app.own_plan_progress import follow_plan, new_progress, pure_revision
from ast_app.own_plans import HiddenHint, HintKey
from ast_app.planning.own_plan import MUSCLE_REGIONS, PlanLine, Progress
from ast_app.planning.own_workout import (
    kept_in_every_module,
    named_exercises,
    own_plan_rules,
    planned_exercises,
)
from ast_app.planning.plan_hints import (
    MAX_HINTS,
    LineSets,
    Option,
    OptionKind,
    RegionHint,
    Round,
    Share,
    SwapHint,
    swap_hints,
)
from ast_app.planning.regions import RegionMap
from ast_app.schemas import APIModel, Revision
from ast_app.user_settings import OwnerChoices

router = APIRouter(prefix="/plans", tags=["Own training plans"])
DatabaseSession = Annotated[Session, Depends(get_session)]


class HintKind(StrEnum):
    # The last workouts replaced the exercise by the same other one.
    SWAPPED = "swapped"
    # No set of the round trains the muscle, also not along the way.
    LEFT_OUT = "left_out"
    FEW_SETS = "few_sets"


class HintShareRead(APIModel):
    """Weighted sets in one round of the order. The share is a heuristic, no recommended volume."""

    sets: float
    share: float


class HintOptionRead(APIModel):
    kind: OptionKind
    module: str
    # The line that changes, from 0. Null for a new one at the end of the module.
    line: int | None
    # What the line has now. Null for a new one.
    exercise_name: str | None
    # The sets that the line has then. Null keeps them.
    sets: int | None
    # The other exercise, only for ``replace``.
    new_exercise_id: UUID | None
    new_exercise_name: str | None
    # The muscle with the change.
    after: HintShareRead | None


class PlanHintRead(APIModel):
    key: HintKey
    # What of the plan the hint is about. Once hidden, it stays away while this stays the same.
    subject: str
    kind: HintKind
    # For the sets of a muscle.
    muscle: PlanMuscle | None = None
    now: HintShareRead | None = None
    sets_missing: int | None = None
    # For an exercise that is always replaced.
    module: str | None = None
    exercise_name: str | None = None
    instead_name: str | None = None
    workouts: list[date] = []
    options: list[HintOptionRead]


class PlanHintsRead(APIModel):
    revision: int
    # At most three.
    hints: list[PlanHintRead]
    # Every hidden one, and how many of them there would be now.
    hidden: list[HintKey]
    hidden_now: int
    # Exercises without muscles in the library. No hint can count them.
    without_muscles: list[str]


class PlanDraftInput(own_plans.PlanContent):
    """A plan as it stands in the form. ``plan_id`` is the saved one that it would change."""

    plan_id: UUID | None = None
    # What was hidden in the form. The hints hidden for the saved plan are known here.
    hidden: list[HiddenHint] = Field(default_factory=list, max_length=own_plans.MAX_HIDDEN)
    keep_hidden: bool = True


class HiddenHintsInput(APIModel):
    revision: Revision
    hidden: list[HintKey] = Field(max_length=own_plans.MAX_HIDDEN)


@dataclass(frozen=True)
class PlanHints:
    planner: Planner
    progress: Progress
    # What each muscle line keeps, by module and number of the line.
    kept: Mapping[str, Mapping[int, str]]
    as_of: date

    @cached_property
    def regions(self) -> RegionMap:
        """The muscles and weights of the profile, as in a proposal without a plan."""
        return RegionMap(self.planner.rules)

    @cached_property
    def lines(self) -> list[tuple[LineSets, PlanLine, str | None]]:
        """Every line with its sets and the exercise that it has in the next workout."""
        progress, kept = self.progress, self.kept
        rules = own_plan_rules(self.planner.rules)
        inputs = self.planner.inputs(
            self.as_of, Request(), rules=rules, named=named_exercises(progress, kept)
        )
        planned = planned_exercises(inputs, self.planner.sources, progress, kept=kept, config=rules)
        found = []
        for module in progress.revision.modules:
            for index, line in enumerate(module.lines):
                exercise_id = planned[module.label].get(index)
                sets = LineSets(
                    module=module.label,
                    index=index,
                    sets=line.sets or inputs.size.sets,
                    credits=self.credits(line, exercise_id),
                )
                found.append((sets, line, exercise_id))
        return found

    def credits(self, line: PlanLine, exercise_id: str | None) -> dict[str, float]:
        if exercise_id is None and line.muscle is not None:
            # No exercise of the library trains it. The line still stands for its muscle.
            return dict.fromkeys(MUSCLE_REGIONS[line.muscle], 1.0)
        shares = self.progress.likeness.shares(exercise_id or "")
        return dict(self.regions.credits(shares))

    @cached_property
    def without_muscles(self) -> set[str]:
        known = self.progress.likeness
        return {
            exercise_id
            for _sets, _line, exercise_id in self.lines
            if exercise_id is not None and not known.shares(exercise_id)
        }

    def all(self) -> list[tuple[HintKey, SwapHint | RegionHint]]:
        """What the owner does himself first, then what is left out, then what has few sets."""
        revision = self.progress.revision
        swaps = swap_hints(self.progress)
        regions = Round(
            places=revision.places,
            modules=revision.modules,
            lines=[sets for sets, _line, _exercise in self.lines],
            regions=self.regions,
        ).hints()
        return [
            *((HintKey(module=hint.module, exercise_id=hint.planned), hint) for hint in swaps),
            *((HintKey(muscle=hint.muscle), hint) for hint in regions),
        ]


def share_read(share: Share | None) -> HintShareRead | None:
    if share is None:
        return None
    return HintShareRead(sets=round(share.done, 2), share=round(share.share, 2))


def hints_read(
    session: Session, found: PlanHints, revision: TrainingPlanRevision, hidden: list[HintKey]
) -> PlanHintsRead:
    every, subject = found.all(), own_plans.hint_subjects(session)
    shown = [item for item in every if item[0] not in hidden][:MAX_HINTS]
    planned = {(sets.module, sets.index): name for sets, _line, name in found.lines}
    names = exercise_names(
        session,
        {name for name in planned.values() if name is not None}
        | {hint.instead for _key, hint in shown if isinstance(hint, SwapHint)},
    )

    def option_read(option: Option) -> HintOptionRead:
        now = planned.get((option.module, option.index)) if option.index is not None else None
        return HintOptionRead(
            kind=option.kind,
            module=option.module,
            line=option.index,
            exercise_name=names.get(now or ""),
            sets=option.sets,
            new_exercise_id=UUID(option.exercise_id) if option.exercise_id else None,
            new_exercise_name=names.get(option.exercise_id or ""),
            after=share_read(option.after),
        )

    def hint_read(key: HintKey, hint: SwapHint | RegionHint) -> PlanHintRead:
        options = [option_read(option) for option in hint.options]
        if isinstance(hint, SwapHint):
            return PlanHintRead(
                key=key,
                subject=subject(revision, key) or "",
                kind=HintKind.SWAPPED,
                module=hint.module,
                exercise_name=names.get(hint.planned),
                instead_name=names.get(hint.instead),
                workouts=list(hint.days),
                options=options,
            )
        return PlanHintRead(
            key=key,
            subject=subject(revision, key) or "",
            kind=HintKind.FEW_SETS if hint.now.done > 0 else HintKind.LEFT_OUT,
            muscle=hint.muscle,
            now=share_read(hint.now),
            sets_missing=hint.missing,
            options=options,
        )

    return PlanHintsRead(
        revision=found.progress.revision.number,
        hints=[hint_read(key, hint) for key, hint in shown],
        hidden=hidden,
        hidden_now=sum(key in hidden for key, _hint in every),
        without_muscles=sorted(names[name] for name in found.without_muscles),
    )


def plan_hints_read(
    session: Session, choices: OwnerChoices, plan_id: UUID, day: date | None, *, user_id: str
) -> PlanHintsRead:
    plan = own_plans.get_plan(session, plan_id, user_id=user_id)
    planner = Planner(session, choices, user_id)
    followed = follow_plan(planner, plan, planner.rows())
    found = PlanHints(planner, followed.progress, followed.kept, reference_date(day))
    hidden = own_plans.current_keys(session, plan.current)
    return hints_read(session, found, plan.current, hidden)


@router.post("/hints")
def draft_hints(
    payload: PlanDraftInput,
    session: DatabaseSession,
    choices: OwnerChoices,
    user_id: CurrentUserId,
    as_of: Annotated[date | None, Query()] = None,
) -> PlanHintsRead:
    """The hints for a plan that is still in the form. Nothing is stored."""
    plan = None
    if payload.plan_id is not None:
        plan = own_plans.get_plan(session, payload.plan_id, user_id=user_id)
    revision = own_plans.new_revision(
        session,
        own_plans.stored_content(session, payload, user_id=user_id),
        number=plan.current.number + 1 if plan is not None else 1,
        first_place=None,
        user_id=user_id,
    )
    before = plan.current if plan is not None and payload.keep_hidden else None
    hidden = own_plans.hidden_in(session, revision, before=before, here=payload.hidden)
    draft = pure_revision(revision)
    planner = Planner(session, choices, user_id)
    if plan is None:
        progress = new_progress(planner, draft)
        kept = kept_in_every_module(progress)
    else:
        followed = follow_plan(planner, plan, planner.rows(), draft=draft)
        progress, kept = followed.progress, followed.kept
    found = PlanHints(planner, progress, kept, reference_date(as_of))
    return hints_read(session, found, revision, hidden)


@router.get("/{plan_id}/hints")
def plan_hints(
    plan_id: UUID,
    session: DatabaseSession,
    choices: OwnerChoices,
    user_id: CurrentUserId,
    as_of: Annotated[date | None, Query()] = None,
) -> PlanHintsRead:
    """What the plan could change, at most three hints. Nothing is changed or stored."""
    return plan_hints_read(session, choices, plan_id, as_of, user_id=user_id)


@router.put("/{plan_id}/hidden-hints")
def hide_hints(
    plan_id: UUID,
    payload: HiddenHintsInput,
    session: DatabaseSession,
    choices: OwnerChoices,
    user_id: CurrentUserId,
    as_of: Annotated[date | None, Query()] = None,
) -> PlanHintsRead:
    """Which hints of the saved plan stay hidden. An empty list shows them all again."""
    plan = own_plans.get_plan(session, plan_id, user_id=user_id)
    if payload.revision != plan.current.number:
        raise HTTPException(409, own_plans.CHANGED)
    plan.current.hidden_hints = own_plans.stored_hints(payload.hidden)
    session.commit()
    return plan_hints_read(session, choices, plan_id, as_of, user_id=user_id)
