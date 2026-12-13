from uuid import NAMESPACE_URL, uuid5

from pydantic import Field, TypeAdapter
from sqlalchemy.orm import Session

from ast_app.catalog import create_exercise, find_exact_exercise, make_alias
from ast_app.config import ROOT_DIR, Settings
from ast_app.database import make_engine
from ast_app.domain import MuscleRole, normalize_name
from ast_app.models import Exercise
from ast_app.schemas import (
    ExerciseInput,
    ExerciseMetadata,
    MuscleAssignmentInput,
    MuscleSlug,
    Name,
    validate_searchable_name,
)

CATALOG_PATH = ROOT_DIR / "data" / "exercises" / "starter.json"
CATALOG_SOURCE = "AST starter catalog v1"


class StarterExercise(ExerciseMetadata):
    """Starter record. Muscle lists hold vocabulary slugs with default heuristic weights."""

    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    aliases: list[Name]
    primary_muscles: list[MuscleSlug] = Field(default_factory=list)
    secondary_muscles: list[MuscleSlug] = Field(default_factory=list)

    def exercise_input(self) -> ExerciseInput:
        roles = [(slug, MuscleRole.PRIMARY) for slug in self.primary_muscles]
        roles += [(slug, MuscleRole.SECONDARY) for slug in self.secondary_muscles]
        return ExerciseInput.model_validate(
            {
                **self.model_dump(
                    exclude={"slug", "aliases", "primary_muscles", "secondary_muscles"}
                ),
                "muscles": [MuscleAssignmentInput(muscle=slug, role=role) for slug, role in roles],
            }
        )


def load_catalog() -> list[StarterExercise]:
    records = TypeAdapter(list[StarterExercise]).validate_json(CATALOG_PATH.read_bytes())
    slugs = set()
    names = set()
    for record in records:
        if record.slug in slugs:
            raise ValueError(f"Duplicate starter exercise slug: {record.slug}")
        slugs.add(record.slug)
        for name in (record.canonical_name, *record.aliases):
            key = normalize_name(validate_searchable_name(name))
            if key in names:
                raise ValueError(f"Duplicate starter exercise name: {name}")
            names.add(key)
    return records


def seed_catalog(session: Session) -> int:
    created = 0
    for record in load_catalog():
        exercise_id = str(uuid5(NAMESPACE_URL, f"urn:ast:exercise:{record.slug}"))
        if session.get(Exercise, exercise_id) is not None:
            continue
        if find_exact_exercise(session, record.canonical_name) is not None:
            continue
        payload = record.exercise_input()
        exercise = create_exercise(session, payload, exercise_id=exercise_id, source=CATALOG_SOURCE)
        for alias in record.aliases:
            if find_exact_exercise(session, alias) is None:
                exercise.aliases.append(make_alias(alias, is_canonical=False))
        created += 1
    session.flush()
    return created


def main() -> None:
    engine = make_engine(Settings())
    try:
        with Session(engine) as session, session.begin():
            created = seed_catalog(session)
    finally:
        engine.dispose()
    print(f"Added {created} starter exercises.")


if __name__ == "__main__":
    main()
