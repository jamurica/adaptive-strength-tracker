"""Quick entry: read the notebook notation of one exercise and return its sets for a preview.

The endpoint reads and writes no data, so it does not depend on the owner (it is listed as
unscoped in ``tests/test_owner_scoping.py``). The workout is saved by the workout API as usual.
"""

from typing import Annotated

from fastapi import APIRouter
from pydantic import StringConstraints

from ast_app.domain import LoadingConvention, SetStatus, SetType
from ast_app.notation import Issue, IssueCode, ParsedSet, Severity, parse_sets
from ast_app.schemas import NOTE_MAX_LENGTH, APIModel

router = APIRouter(prefix="/notation", tags=["Notation"])

NotationText = Annotated[str, StringConstraints(max_length=NOTE_MAX_LENGTH)]


class IssueRead(APIModel):
    code: IssueCode
    severity: Severity
    message: str
    token: str
    start: int
    end: int
    line: int | None
    column: int | None


class ParsedSetRead(APIModel):
    set_type: SetType
    status: SetStatus
    weight_kg: float | None
    repetitions: int
    rir: float | None
    muscular_failure: bool | None
    notes: str | None
    start: int
    end: int


class SetsInput(APIModel):
    text: NotationText
    loading_convention: LoadingConvention


class SetsRead(APIModel):
    sets: list[ParsedSetRead]
    issues: list[IssueRead]
    has_errors: bool


def issue_read(issue: Issue) -> IssueRead:
    return IssueRead(
        code=issue.code,
        severity=issue.severity,
        message=issue.message,
        token=issue.token,
        start=issue.start,
        end=issue.end,
        line=issue.line,
        column=issue.column,
    )


def set_read(parsed: ParsedSet) -> ParsedSetRead:
    return ParsedSetRead(
        set_type=parsed.set_type,
        status=SetStatus.COMPLETED,
        weight_kg=parsed.weight_kg,
        repetitions=parsed.repetitions,
        rir=parsed.rir,
        muscular_failure=parsed.muscular_failure,
        notes=parsed.notes,
        start=parsed.start,
        end=parsed.end,
    )


@router.post("/sets")
def read_sets(payload: SetsInput) -> SetsRead:
    """The sets of one exercise in the given loading convention. Nothing is stored."""
    parsed = parse_sets(payload.text, payload.loading_convention)
    return SetsRead(
        sets=[] if parsed.has_errors else [set_read(item) for item in parsed.sets],
        issues=[issue_read(issue) for issue in parsed.issues],
        has_errors=parsed.has_errors,
    )
