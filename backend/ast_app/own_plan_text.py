"""An own plan as text: a preview of pasted text, and a saved plan written out.

The preview stores nothing. It returns what was read, with the exercise of every name, and the page
puts that into the form of the plan, which is the only place that saves (DECISIONS 093).
"""

from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import Field, StringConstraints
from sqlalchemy.orm import Session

from ast_app import own_plans
from ast_app.database import get_session
from ast_app.domain import LoadingConvention, PlanMuscle, personal_name_key
from ast_app.identity import CurrentUserId
from ast_app.notebook import (
    CandidateRead,
    Match,
    NameChoice,
    NamePlan,
    NotebookName,
    candidate_read,
    match_names,
)
from ast_app.planning.plan_text import (
    PlanIssue,
    PlanIssueCode,
    PlanText,
    ReadLine,
    read_plan,
    write_plan,
)
from ast_app.schemas import APIModel

router = APIRouter(prefix="/plans", tags=["Own training plans"])
DatabaseSession = Annotated[Session, Depends(get_session)]

TEXT_MAX_LENGTH = 20_000


class PlanNameChoice(APIModel):
    """The exercise that the user picked for a name of the text."""

    name: NotebookName
    exercise_id: UUID


class PlanTextInput(APIModel):
    text: Annotated[str, StringConstraints(max_length=TEXT_MAX_LENGTH)]
    names: list[PlanNameChoice] = Field(default_factory=list, max_length=200)


class PlanIssueRead(APIModel):
    code: PlanIssueCode
    severity: Literal["error", "note"]
    message: str
    line: int | None
    token: str


class PlanTextLineRead(APIModel):
    line: int
    written: str
    name: str
    # How the name was read. ``uncertain`` has candidates and waits for a choice.
    match: Match | Literal["muscle"]
    candidates: list[CandidateRead]
    exercise_id: UUID | None
    exercise_name: str | None
    muscle: PlanMuscle | None
    sets: int | None
    rep_min: int | None
    rep_max: int | None
    target_load_kg: float | None
    target_by: date | None
    start_load_kg: float | None
    # How the owner logs the exercise, so what its loads mean. Null without a load.
    loading_convention: LoadingConvention | None


class PlanTextModuleRead(APIModel):
    line: int
    label: str
    name: str | None
    items: list[PlanTextLineRead]


class PlanTextRead(APIModel):
    name: str | None
    order: list[str]
    modules: list[PlanTextModuleRead]
    issues: list[PlanIssueRead]
    # Nothing is wrong and every name has its exercise.
    ready: bool


class WrittenPlan(APIModel):
    text: str


def text_names(
    session: Session, found: PlanText, choices: list[PlanNameChoice], *, user_id: str
) -> dict[str, NamePlan]:
    spellings: dict[str, str] = {}
    for module in found.modules:
        for line in module.lines:
            if line.muscle is None and (key := personal_name_key(line.name)):
                spellings.setdefault(key, line.name)
    return match_names(
        session,
        spellings,
        [NameChoice(name=choice.name, exercise_id=choice.exercise_id) for choice in choices],
        user_id=user_id,
    )


def line_read(
    session: Session, line: ReadLine, names: dict[str, NamePlan], *, user_id: str
) -> PlanTextLineRead:
    known = names.get(personal_name_key(line.name)) if line.muscle is None else None
    exercise = known.chosen if known is not None else None
    convention = None
    if exercise is not None and line.has_load:
        convention = own_plans.usual_convention(session, exercise, user_id=user_id)
    match: Match | Literal["muscle"] = "muscle"
    if line.muscle is None:
        match = known.match if known is not None else "unrecognized"
    return PlanTextLineRead(
        line=line.line,
        written=line.written,
        name=line.name,
        match=match,
        candidates=[candidate_read(item) for item in known.candidates] if known else [],
        exercise_id=UUID(exercise.id) if exercise is not None else None,
        exercise_name=exercise.canonical_name if exercise is not None else None,
        muscle=line.muscle,
        sets=line.sets,
        rep_min=line.rep_range[0] if line.rep_range else None,
        rep_max=line.rep_range[1] if line.rep_range else None,
        target_load_kg=None if line.target_load_kg is None else float(line.target_load_kg),
        target_by=line.target_by,
        start_load_kg=None if line.start_load_kg is None else float(line.start_load_kg),
        loading_convention=convention,
    )


def library_issues(modules: list[PlanTextModuleRead]) -> list[PlanIssue]:
    """What only shows once the names have their exercises."""
    issues = []
    for module in modules:
        seen: set[UUID] = set()
        for item in module.items:
            if item.exercise_id is not None:
                if item.exercise_id in seen:
                    issues.append(PlanIssue(PlanIssueCode.REPEATED_EXERCISE, item.line, item.name))
                seen.add(item.exercise_id)
            if item.loading_convention == LoadingConvention.BODYWEIGHT:
                issues.append(PlanIssue(PlanIssueCode.LOAD_FOR_BODYWEIGHT, item.line, item.name))
            elif own_plans.zero_without_meaning(
                item.loading_convention, item.target_load_kg, item.start_load_kg
            ):
                issues.append(PlanIssue(PlanIssueCode.LOAD_ZERO, item.line, item.name))
    return issues


@router.post("/parse")
def parse_text(
    payload: PlanTextInput, session: DatabaseSession, user_id: CurrentUserId
) -> PlanTextRead:
    """What AST reads in the text. Nothing is stored."""
    found = read_plan(payload.text)
    names = text_names(session, found, payload.names, user_id=user_id)
    modules = [
        PlanTextModuleRead(
            line=module.line,
            label=module.label,
            name=module.name,
            items=[line_read(session, line, names, user_id=user_id) for line in module.lines],
        )
        for module in found.modules
    ]
    issues = sorted([*found.issues, *library_issues(modules)], key=lambda issue: issue.line or 0)
    return PlanTextRead(
        name=found.name,
        order=found.order,
        modules=modules,
        issues=[
            PlanIssueRead(
                code=issue.code,
                severity="error" if issue.blocks else "note",
                message=issue.message,
                line=issue.line,
                token=issue.token,
            )
            for issue in issues
        ],
        ready=not any(issue.blocks for issue in issues)
        and all(
            item.muscle is not None or item.exercise_id is not None
            for module in modules
            for item in module.items
        ),
    )


@router.get("/{plan_id}/text")
def written_plan(plan_id: UUID, session: DatabaseSession, user_id: CurrentUserId) -> WrittenPlan:
    plan = own_plans.get_plan(session, plan_id, user_id=user_id)
    revision = plan.current
    return WrittenPlan(
        text=write_plan(
            plan.name,
            revision.places,
            own_plans.plan_modules(revision),
            own_plans.exercise_names(session, [plan]),
        )
    )
