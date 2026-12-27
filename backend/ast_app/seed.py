"""Add the starter catalog to a database, or bring the catalog of an older one up to date.

Only additions: a missing exercise when nothing there has one of its names, and once the names that
a later version of the catalog gave to an exercise that is still as AST made it. Nothing else of an
existing exercise changes, and an exercise of the user is never touched.
"""

from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from ast_app.catalog import create_exercise, find_exact_exercise, make_alias
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.domain import ExerciseStatus
from ast_app.models import Exercise
from ast_app.starter_catalog import (
    CATALOG_VERSION,
    StarterExercise,
    catalog_source,
    load_catalog,
)

CATALOG_SOURCE = catalog_source(CATALOG_VERSION)
FIRST_SOURCE = catalog_source(1)


@dataclass
class CatalogUpdate:
    """What an update did. ``kept`` pairs a catalog exercise that was not added with the one there."""

    added: list[str] = field(default_factory=list)
    names: int = 0
    kept: list[tuple[str, str]] = field(default_factory=list)


def update_exercise(session: Session, exercise: Exercise, record: StarterExercise) -> int:
    """Add the names of version 2 to an exercise of version 1, once.

    The source then names version 2, so an alias that the user deletes later does not come back. An
    exercise that the user renamed or merged may mean something else now, and stays as it is.
    """
    if (
        record.since != 1
        or exercise.source != FIRST_SOURCE
        or exercise.status != ExerciseStatus.ACTIVE
        or exercise.canonical_name != record.canonical_name
    ):
        return 0
    free = [name for name in record.polish_names if find_exact_exercise(session, name) is None]
    exercise.source = CATALOG_SOURCE
    exercise.aliases.extend(make_alias(name, is_canonical=False) for name in free)
    return len(free)


def update_catalog(session: Session) -> CatalogUpdate:
    """Add what is missing. An exercise that has one of the names already is the same one."""
    done = CatalogUpdate()
    for record in load_catalog():
        exercise = session.get(Exercise, record.exercise_id)
        if exercise is not None:
            done.names += update_exercise(session, exercise, record)
            continue
        names = (record.canonical_name, *record.other_names)
        same = next(filter(None, (find_exact_exercise(session, name) for name in names)), None)
        if same is not None:
            done.kept.append((record.canonical_name, same.canonical_name))
            continue
        exercise = create_exercise(
            session, record.exercise_input(), exercise_id=record.exercise_id, source=CATALOG_SOURCE
        )
        exercise.aliases.extend(make_alias(name, is_canonical=False) for name in record.other_names)
        done.added.append(record.canonical_name)
    session.flush()
    return done


def seed_catalog(session: Session) -> int:
    return len(update_catalog(session).added)


def main() -> None:
    engine = make_engine(Settings())
    try:
        with Session(engine) as session, session.begin():
            done = update_catalog(session)
    finally:
        engine.dispose()
    print(
        f"Added {len(done.added)} exercises, and {done.names} names of exercises that were there."
    )
    for name, there in done.kept:
        print(f"Not added: {name}. The catalog has one of its names already, for {there}.")


if __name__ == "__main__":
    main()
