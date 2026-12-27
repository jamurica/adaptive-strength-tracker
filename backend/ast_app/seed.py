"""Add the starter catalog to a database, or bring the catalog of an older one up to date.

Only additions: a missing exercise when nothing there has one of its names, and once the names that
a later version of the catalog gave to an exercise that is still as AST made it. Nothing else of an
existing exercise changes, and an exercise of the user is never touched.
"""

from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from ast_app.catalog import create_exercise, make_alias
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.domain import ExerciseStatus, personal_name_key
from ast_app.models import Exercise, ExerciseAlias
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
    """What an update did."""

    added: list[str] = field(default_factory=list)
    names: int = 0
    # A catalog exercise that was not added, with the one that has its name.
    kept: list[tuple[str, str]] = field(default_factory=list)
    # A name that an exercise of version 1 did not get, that exercise, and the one that has it.
    taken: list[tuple[str, str, str]] = field(default_factory=list)


class Names:
    """The names in use. Letters without a decomposition are folded, as in the import and in the
    search, so an own exercise written without the Polish letters is the same one."""

    def __init__(self, session: Session) -> None:
        rows = session.execute(
            select(ExerciseAlias.name, Exercise)
            .join(Exercise, Exercise.id == ExerciseAlias.exercise_id)
            .order_by(ExerciseAlias.normalized_name)
        )
        self._used = {personal_name_key(name): exercise for name, exercise in rows}

    def of(self, *names: str) -> Exercise | None:
        """The exercise that has the first of these names in use."""
        keys = map(personal_name_key, names)
        return next((self._used[key] for key in keys if key in self._used), None)

    def add(self, exercise: Exercise, *names: str) -> None:
        exercise.aliases.extend(make_alias(name, is_canonical=False) for name in names)
        for name in (exercise.canonical_name, *names):
            self._used[personal_name_key(name)] = exercise


def update_exercise(
    exercise: Exercise, record: StarterExercise, names: Names, done: CatalogUpdate
) -> None:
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
        return
    exercise.source = CATALOG_SOURCE
    for name in record.polish_names:
        there = names.of(name)
        if there is None:
            names.add(exercise, name)
            done.names += 1
        elif there is not exercise:
            done.taken.append((name, exercise.canonical_name, there.canonical_name))


def update_catalog(session: Session) -> CatalogUpdate:
    """Add what is missing. An exercise that has one of the names already is the same one."""
    done, used = CatalogUpdate(), Names(session)
    for record in load_catalog():
        exercise = session.get(Exercise, record.exercise_id)
        if exercise is not None:
            update_exercise(exercise, record, used, done)
            continue
        same = used.of(record.canonical_name, *record.other_names)
        if same is not None:
            done.kept.append((record.canonical_name, same.canonical_name))
            continue
        exercise = create_exercise(
            session, record.exercise_input(), exercise_id=record.exercise_id, source=CATALOG_SOURCE
        )
        used.add(exercise, *record.other_names)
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
    for name, exercise, there in done.taken:
        print(f'Not added: the name "{name}" of {exercise}. The catalog has it for {there}.')


if __name__ == "__main__":
    main()
