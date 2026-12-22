"""Remember the names of your own workout history as personal aliases (V0.3.1, run once).

The notebook import recognizes a name the catalog does not know once you remember it (DECISIONS
056). This script does the same for the names already in your workouts, so that a notebook with
the same names is recognized at once.

For each exercise entry of the owner's workouts, the logged name (``original_name``) is read with
the notebook parser: the part before the first set (``split_name``), without words such as
``dropset`` or ``do odciny``. A name that contains a number is cut there, as in a notebook line.
Its key is ``personal_name_key``, the key the import looks up. An alias is stored only when the
mapping is unambiguous:

- every entry with that key is stored as the same exercise (merges followed);
- the catalog does not already give that exercise for the name (then nothing is needed);
- the catalog does not give another exercise for the name, and the owner has no alias for the key
  that points elsewhere.

Everything else is listed as a conflict for you to decide; nothing is guessed. The script reads
only the owner's workouts and writes only the owner's aliases. Without ``--apply`` it writes
nothing; with it, all aliases are written in one transaction. Back up the database first and
migrate it to ``0004_v031``:

    .\\.venv\\Scripts\\python.exe scripts\\backfill_personal_aliases.py
    .\\.venv\\Scripts\\python.exe scripts\\backfill_personal_aliases.py --apply
"""

import argparse
import sys
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from ast_app import catalog
from ast_app.config import ROOT_DIR, Settings
from ast_app.database import database_url, make_engine
from ast_app.domain import personal_name_key
from ast_app.models import LOCAL_USER_ID, Exercise, UserExerciseAlias, Workout, WorkoutExercise
from ast_app.notation.document import match_name, split_name
from sqlalchemy import inspect, select
from sqlalchemy.orm import Session


def logged_name(original_name: str) -> str:
    """The name part of a logged name, split exactly as the notebook parser splits a line.

    "Abs 15, 20, 20" gives "Abs", and so does "Row 2" (a notebook writes "Row 2: 80x8").
    """
    name, _sets, _column = split_name(original_name)
    name = name or original_name.strip()
    return match_name(name) or name


@dataclass
class NameGroup:
    """Every entry of one name key: the spellings, and the exercises they are stored as."""

    key: str
    spellings: Counter[str] = field(default_factory=Counter)
    exercises: dict[str, Exercise] = field(default_factory=dict)
    entries: Counter[str] = field(default_factory=Counter)

    @property
    def spelling(self) -> str:
        """The most frequent spelling; the first one seen on a tie."""
        return self.spellings.most_common(1)[0][0]


@dataclass(frozen=True)
class Target:
    """The exercise an alias points to, kept as values so the plan outlives its session."""

    id: str
    name: str

    @property
    def label(self) -> str:
        return f"{self.name} ({self.id})"


@dataclass
class Conflict:
    key: str
    name: str
    reason: str
    details: list[str]


@dataclass
class Backfill:
    new: list[tuple[str, str, Target]] = field(default_factory=list)
    already_alias: list[str] = field(default_factory=list)
    catalog: list[str] = field(default_factory=list)
    conflicts: list[Conflict] = field(default_factory=list)


def name_groups(session: Session, user_id: str) -> list[NameGroup]:
    rows = session.execute(
        select(WorkoutExercise.original_name, WorkoutExercise.exercise_id)
        .join(Workout, WorkoutExercise.workout_id == Workout.id)
        .where(Workout.user_id == user_id)
        .order_by(Workout.performed_on, Workout.created_at, WorkoutExercise.position)
    )
    groups: dict[str, NameGroup] = {}
    for original_name, exercise_id in rows:
        name = logged_name(original_name)
        key = personal_name_key(name)
        if not key:
            continue
        exercise = catalog.resolve_exercise(session, exercise_id)
        if exercise is None:
            continue
        group = groups.setdefault(key, NameGroup(key))
        group.spellings[name] += 1
        group.exercises[exercise.id] = exercise
        group.entries[exercise.id] += 1
    return list(groups.values())


def exercise_label(exercise: Exercise) -> str:
    return f"{exercise.canonical_name} ({exercise.id})"


def plan_backfill(session: Session, user_id: str) -> Backfill:
    result = Backfill()
    aliases = {
        alias.normalized_name: alias
        for alias in session.scalars(
            select(UserExerciseAlias).where(UserExerciseAlias.user_id == user_id)
        )
    }
    for group in sorted(name_groups(session, user_id), key=lambda item: item.key):
        if len(group.exercises) > 1:
            details = [
                f"{exercise_label(exercise)}: {group.entries[exercise_id]} entries"
                for exercise_id, exercise in group.exercises.items()
            ]
            result.conflicts.append(
                Conflict(group.key, group.spelling, "stored as several exercises", details)
            )
            continue
        (exercise,) = group.exercises.values()
        exact = catalog.find_exact_exercise(session, group.spelling) or catalog.find_exact_exercise(
            session, group.key
        )
        given = catalog.resolve_exercise(session, exact.id) if exact is not None else None
        alias = aliases.get(group.key)
        alias_target = (
            catalog.resolve_exercise(session, alias.exercise_id) if alias is not None else None
        )
        if alias_target is not None and alias_target.id == exercise.id:
            result.already_alias.append(group.key)
        elif alias is not None:
            target = exercise_label(alias_target) if alias_target else alias.exercise_id
            details = [f"history: {exercise_label(exercise)}", f"remembered: {target}"]
            result.conflicts.append(
                Conflict(group.key, group.spelling, "remembered for another exercise", details)
            )
        elif given is not None and given.id == exercise.id:
            result.catalog.append(group.key)
        elif given is not None:
            details = [f"history: {exercise_label(exercise)}", f"catalog: {exercise_label(given)}"]
            result.conflicts.append(
                Conflict(group.key, group.spelling, "the catalog gives another exercise", details)
            )
        else:
            target = Target(exercise.id, exercise.canonical_name)
            result.new.append((group.key, group.spelling, target))
    return result


def apply_backfill(session: Session, plan: Backfill, user_id: str) -> int:
    for key, name, target in plan.new:
        session.add(
            UserExerciseAlias(
                user_id=user_id, exercise_id=target.id, name=name, normalized_name=key
            )
        )
    session.flush()
    return len(plan.new)


def report_lines(plan: Backfill, *, applied: bool) -> Iterable[str]:
    verb = "Stored" if applied else "Would store"
    yield f"{verb} {len(plan.new)} personal aliases."
    for key, name, target in plan.new:
        yield f"  {name} [{key}] -> {target.label}"
    yield f"Already remembered for the same exercise: {len(plan.already_alias)}."
    yield f"Already recognized by the catalog: {len(plan.catalog)}."
    yield f"Conflicts to decide: {len(plan.conflicts)}."
    for conflict in plan.conflicts:
        yield f"  {conflict.name} [{conflict.key}]: {conflict.reason}"
        for detail in conflict.details:
            yield f"    {detail}"
    if not applied:
        yield "Nothing was written. Run again with --apply to store the aliases above."


def check_report(path: Path) -> Path:
    """The report names your exercises, so it stays out of Git: outside the repository or in
    the Git-ignored .ast-local folder."""
    path = path.resolve()
    if path.is_relative_to(ROOT_DIR) and not path.is_relative_to(ROOT_DIR / ".ast-local"):
        raise SystemExit(
            f"{path} is inside the repository, where Git could pick up your data. "
            "Write the report outside it, or inside .ast-local."
        )
    return path


def open_database(path: Path | None) -> Settings:
    settings = Settings() if path is None else Settings(database_url=f"sqlite:///{path.resolve()}")
    url = database_url(settings)
    if url.get_backend_name() == "sqlite" and url.database not in {None, "", ":memory:"}:
        if not Path(url.database).is_file():
            # Connecting would create an empty database, so check first.
            raise SystemExit(f"There is no database at {url.database}.")
    return settings


def run(path: Path | None, *, user_id: str, apply: bool) -> tuple[Backfill, list[str]]:
    engine = make_engine(open_database(path))
    try:
        if not inspect(engine).has_table(UserExerciseAlias.__tablename__):
            raise SystemExit(
                "The database has no personal aliases yet. Back it up, then run: "
                ".\\.venv\\Scripts\\python.exe -m alembic upgrade head"
            )
        with Session(engine) as session:
            # One transaction: the plan and every alias are written together, or nothing is.
            plan = plan_backfill(session, user_id)
            lines = list(report_lines(plan, applied=apply))
            if apply:
                apply_backfill(session, plan, user_id)
                session.commit()
            else:
                session.rollback()
    finally:
        engine.dispose()
    return plan, lines


def main() -> None:
    parser = argparse.ArgumentParser(description="Store personal aliases from workout history.")
    parser.add_argument(
        "--database", type=Path, help="database file (default: the configured working database)"
    )
    parser.add_argument("--user-id", default=LOCAL_USER_ID, help="owner (default: the local user)")
    parser.add_argument("--apply", action="store_true", help="write the aliases (default: dry run)")
    parser.add_argument("--report", type=Path, help="also write the report to this UTF-8 file")
    arguments = parser.parse_args()
    report = check_report(arguments.report) if arguments.report is not None else None
    _plan, lines = run(arguments.database, user_id=arguments.user_id, apply=arguments.apply)
    text = "\n".join(lines) + "\n"
    if report is not None:
        report.write_text(text, encoding="utf-8")
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.stdout.write(text)


if __name__ == "__main__":
    main()
