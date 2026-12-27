"""The starter catalog of ``data/exercises/starter.json`` and what its second version added.

Version 2 adds exercises, and Polish names of the exercises that were there before. The import and
the text of an own plan look at the names of version 1 first, so a name written before gets the same
exercise and the same suggestions as then (DECISIONS 101).
"""

from collections.abc import Mapping
from functools import lru_cache
from uuid import NAMESPACE_URL, uuid5

from pydantic import Field, TypeAdapter

from ast_app.config import ROOT_DIR
from ast_app.domain import MuscleRole, normalize_name
from ast_app.schemas import (
    ExerciseInput,
    ExerciseMetadata,
    MuscleAssignmentInput,
    MuscleSlug,
    Name,
    validate_searchable_name,
)

CATALOG_PATH = ROOT_DIR / "data" / "exercises" / "starter.json"
CATALOG_VERSION = 2


def catalog_source(version: int) -> str:
    """What ``exercises.source`` says of an exercise that is up to date with this version."""
    return f"AST starter catalog v{version}"


class StarterExercise(ExerciseMetadata):
    """Starter record. Muscle lists hold vocabulary slugs with default heuristic weights."""

    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    # The version of the catalog that added the exercise.
    since: int = Field(default=1, ge=1, le=CATALOG_VERSION)
    aliases: list[Name]
    # Since version 2, also for the exercises of version 1.
    polish_names: list[Name] = Field(min_length=1)
    primary_muscles: list[MuscleSlug] = Field(default_factory=list)
    secondary_muscles: list[MuscleSlug] = Field(default_factory=list)

    @property
    def exercise_id(self) -> str:
        return str(uuid5(NAMESPACE_URL, f"urn:ast:exercise:{self.slug}"))

    @property
    def other_names(self) -> list[str]:
        return [*self.aliases, *self.polish_names]

    def exercise_input(self) -> ExerciseInput:
        roles = [(slug, MuscleRole.PRIMARY) for slug in self.primary_muscles]
        roles += [(slug, MuscleRole.SECONDARY) for slug in self.secondary_muscles]
        return ExerciseInput.model_validate(
            {
                **self.model_dump(include=set(ExerciseMetadata.model_fields)),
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
        for name in (record.canonical_name, *record.other_names):
            key = normalize_name(validate_searchable_name(name))
            if key in names:
                raise ValueError(f"Duplicate starter exercise name: {name}")
            names.add(key)
    return records


@lru_cache
def added_exercises() -> frozenset[str]:
    """The IDs of the exercises that a version after the first one added."""
    return frozenset(record.exercise_id for record in load_catalog() if record.since > 1)


@lru_cache
def later_names() -> Mapping[str, frozenset[str]]:
    """The normalized names that version 2 added, by the ID of their exercise."""
    return {
        record.exercise_id: frozenset(
            normalize_name(name)
            for name in (
                record.polish_names
                if record.since == 1
                else (record.canonical_name, *record.other_names)
            )
        )
        for record in load_catalog()
    }
