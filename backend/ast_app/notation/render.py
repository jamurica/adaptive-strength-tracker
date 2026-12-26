"""Canonical text of parse results, used by the notation guide's tests and readable in reviews."""

from collections.abc import Callable

from ast_app.domain import LoadingConvention, SetType
from ast_app.notation.document import (
    NotebookDocument,
    NotebookExercise,
    exercise_sets,
    workout_label,
)
from ast_app.notation.issues import Issue
from ast_app.notation.readiness import Readiness
from ast_app.notation.sets import ParsedSet, SetParse


def number(value: float) -> str:
    return f"{value:g}"


def render_set(parsed: ParsedSet) -> str:
    load = "bodyweight" if parsed.weight_kg is None else f"{number(parsed.weight_kg)} kg"
    parts = [f"{load} × {parsed.repetitions}"]
    if parsed.set_type != SetType.WORKING:
        parts.append(parsed.set_type.value.replace("_", " "))
    if parsed.rir is not None:
        parts.append(f"RIR {number(parsed.rir)}")
    if parsed.muscular_failure:
        parts.append("failure")
    if parsed.notes:
        parts.append(f'note "{parsed.notes}"')
    return " · ".join(parts)


def render_issue(issue: Issue) -> str:
    where = f" (line {issue.line})" if issue.line is not None else ""
    return f"{issue.severity} {issue.code}{where}: {issue.token}"


def render_parse(parsed: SetParse, indent: str = "") -> list[str]:
    if parsed.has_errors:
        return [indent + render_issue(issue) for issue in parsed.issues]
    lines = [indent + render_set(item) for item in parsed.sets]
    lines.extend(indent + render_issue(issue) for issue in parsed.issues)
    return lines


def render_readiness(readiness: Readiness) -> str:
    parts = []
    if readiness.sleep_hours is not None:
        parts.append(f"sleep {number(readiness.sleep_hours)} h")
    if readiness.energy is not None:
        parts.append(f"energy {readiness.energy}")
    if readiness.soreness is not None:
        parts.append(f"soreness {readiness.soreness}")
    return " · ".join(parts)


def render_document(
    document: NotebookDocument,
    convention_of: Callable[[NotebookExercise], LoadingConvention],
) -> list[str]:
    lines: list[str] = []
    for workout in document.workouts:
        lines.append(f"Workout {workout_label(workout)}")
        if workout.readiness.recorded:
            lines.append(f"  {render_readiness(workout.readiness)}")
        for exercise in workout.exercises:
            header = f"  {exercise.name}"
            if exercise.match_name != exercise.name:
                header += f" · matched as {exercise.match_name}"
            if exercise.superset is not None:
                header += f" · superset {exercise.superset}"
            lines.append(header)
            lines.extend(render_parse(exercise_sets(exercise, convention_of(exercise)), "    "))
    lines.extend(render_issue(issue) for issue in document.issues)
    return lines
