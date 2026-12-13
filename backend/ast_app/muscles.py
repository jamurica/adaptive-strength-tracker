"""Muscle vocabulary, exercise–muscle assignments and the unmapped-label report.

Assignment weights are heuristic volume-accounting coefficients (1.0 primary, 0.5 secondary by
default). They do not represent EMG activity or measured hypertrophy stimulus.

Run ``python -m ast_app.muscles`` to list V0.1 muscle labels that still await review.
"""

from collections import Counter
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ast_app.config import Settings
from ast_app.database import get_session, make_engine
from ast_app.domain import DEFAULT_MUSCLE_WEIGHTS, MuscleRole
from ast_app.models import Exercise, ExerciseMuscle, Muscle
from ast_app.schemas import (
    MuscleAssignmentInput,
    MuscleAssignmentRead,
    MuscleRead,
    UnmappedMuscleLabel,
    UnmappedMuscleLabelRef,
)

router = APIRouter(tags=["Exercise catalog"])
DatabaseSession = Annotated[Session, Depends(get_session)]
ROLE_ORDER = {MuscleRole.PRIMARY: 0, MuscleRole.SECONDARY: 1}


def vocabulary(session: Session) -> dict[str, Muscle]:
    return {muscle.slug: muscle for muscle in session.scalars(select(Muscle))}


def apply_assignments(
    session: Session, exercise: Exercise, assignments: list[MuscleAssignmentInput]
) -> None:
    """Replace an exercise's assignments in place so composite keys never collide."""
    known = vocabulary(session)
    unknown = [item.muscle for item in assignments if item.muscle not in known]
    if unknown:
        raise HTTPException(422, f"Unknown muscle: {', '.join(unknown)}.")
    current = {row.muscle_id: row for row in exercise.muscle_assignments}
    positions = dict.fromkeys(MuscleRole, 0)
    ordered = []
    for item in assignments:
        muscle = known[item.muscle]
        row = current.pop(muscle.id, None) or ExerciseMuscle(muscle=muscle)
        row.role = item.role
        row.weight = item.weight if item.weight is not None else DEFAULT_MUSCLE_WEIGHTS[item.role]
        row.position = positions[item.role]
        positions[item.role] += 1
        ordered.append(row)
    exercise.muscle_assignments = ordered


def keep_unmapped_labels(exercise: Exercise, keep: list[UnmappedMuscleLabelRef]) -> None:
    """Keep only the listed unmapped labels. New free-text labels are refused.

    A V0.1 list can repeat a label, so references are counted: listing a label once keeps one
    stored copy and dismisses the others.
    """
    stored = list(exercise.unmapped_muscle_labels or [])
    wanted = Counter((item.label, item.role.value) for item in keep)
    available = Counter((entry["label"], entry["role"]) for entry in stored)
    if wanted - available:
        raise HTTPException(
            422, "Only existing unmapped labels can be kept. Assign vocabulary muscles instead."
        )
    kept = []
    for entry in stored:
        key = (entry["label"], entry["role"])
        if wanted[key]:
            wanted[key] -= 1
            kept.append(entry)
    exercise.unmapped_muscle_labels = kept


def assignment_reads(exercise: Exercise) -> list[MuscleAssignmentRead]:
    rows = sorted(exercise.muscle_assignments, key=lambda row: (ROLE_ORDER[row.role], row.position))
    return [
        MuscleAssignmentRead(
            muscle=row.muscle.slug,
            name=row.muscle.name,
            group=row.muscle.muscle_group,
            role=row.role,
            weight=row.weight,
        )
        for row in rows
    ]


def unmapped_reads(exercise: Exercise) -> list[UnmappedMuscleLabel]:
    entries = sorted(
        exercise.unmapped_muscle_labels or [],
        key=lambda entry: (ROLE_ORDER[MuscleRole(entry["role"])], entry.get("position", 0)),
    )
    return [
        UnmappedMuscleLabel(label=entry["label"], role=entry["role"], reason=entry["reason"])
        for entry in entries
    ]


@router.get("/muscles")
def list_muscles(session: DatabaseSession) -> list[MuscleRead]:
    muscles = session.scalars(select(Muscle).order_by(Muscle.position, Muscle.slug))
    return [
        MuscleRead(slug=muscle.slug, name=muscle.name, group=muscle.muscle_group, view=muscle.view)
        for muscle in muscles
    ]


def unmapped_report(session: Session) -> list[str]:
    lines = []
    exercises = session.scalars(select(Exercise).order_by(Exercise.canonical_name, Exercise.id))
    for exercise in exercises:
        for entry in unmapped_reads(exercise):
            lines.append(
                f"{exercise.canonical_name} ({exercise.id}) · {entry.role.value} · "
                f"{entry.label!r} · {entry.reason}"
            )
    return lines


def main() -> None:
    engine = make_engine(Settings())
    try:
        with Session(engine) as session:
            lines = unmapped_report(session)
    finally:
        engine.dispose()
    if not lines:
        print("No unmapped muscle labels await review.")
        return
    print(f"Unmapped muscle labels awaiting review: {len(lines)}")
    for line in lines:
        print(f"- {line}")


if __name__ == "__main__":
    main()
