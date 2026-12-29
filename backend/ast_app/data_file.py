"""Everything of one owner in one JSON file, "AST data" version 1 (DECISIONS 086).

``PERSONAL`` and ``SHARED`` list the tables of the file. Export and import both follow them, and
the columns come from the models, so a new column is in the file by itself. A test compares the lists
with the tables of the database: a new table must be added here, or to ``NOT_IN_FILE`` with a reason.

The import adds and never changes: a row that is here already stays as it is, with everything that
belongs to it. Where the file says something else about it, the result counts the row as different, so
that nothing is left out without a word. The whole file is read and checked before anything is written,
the rows are written in one transaction, and at the end the saved targets and proposals are read back
the way the pages read them. A preview does all of it and writes nothing.
"""

import hashlib
import json
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from functools import cached_property
from math import isfinite
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import Field, TypeAdapter, ValidationError
from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    ColumnElement,
    Date,
    Float,
    Integer,
    String,
    Table,
    Text,
    and_,
    delete,
    insert,
    select,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from ast_app import (
    __version__,
    cardio,
    catalog,
    goals,
    lighter_weeks,
    next_workout,
    notebook,
    own_plans,
    plan_proposals,
    progression,
)
from ast_app.database import get_session
from ast_app.domain import (
    ExerciseStatus,
    ProfileName,
    RequestStatus,
    SetStatus,
    normalize_name,
    personal_name_key,
)
from ast_app.goals import GoalInput
from ast_app.identity import CurrentUserId
from ast_app.models import (
    Base,
    Exercise,
    ExerciseRequest,
    PlanProposal,
    Recommendation,
    UTCDateTime,
)
from ast_app.own_plans import MAX_HIDDEN, HintKey, PlanContent, PlanItemInput, PlanModuleInput
from ast_app.planning.own_workout import own_plan_rules
from ast_app.planning.profiles import plan_rules, progression_rules
from ast_app.progression import RepRangeInput
from ast_app.schemas import (
    NOTE_MAX_LENGTH,
    APIModel,
    BodyMeasurementInput,
    EquipmentInput,
    ExerciseInput,
    NameInput,
    WorkoutInput,
)
from ast_app.transfer import invalid_message, read_file_body
from ast_app.user_settings import FIELDS, Choices, OwnerChoices, SettingsInput

router = APIRouter(prefix="/transfer", tags=["Data transfer"])
DatabaseSession = Annotated[Session, Depends(get_session)]

FORMAT = "AST data"
VERSION = 1
MEDIA_TYPE = "application/json"
MAX_INTEGER = 2**31 - 1
FILE_REQUEST_BODY = {
    "requestBody": {"required": True, "content": {MEDIA_TYPE: {"schema": {"type": "object"}}}}
}

type Row = dict[str, Any]
type Rows = dict[str, list[Row]]
type Key = tuple[Any, ...]


class StoredSettings(SettingsInput):
    """A row of ``user_settings``: the values of the form and the choice of the profile."""

    training_profile: ProfileName | None = None


OWN_VALUES = (*FIELDS, "training_profile")

# What is in the file.


@dataclass(frozen=True)
class Personal:
    """A table with the owner's rows, in the order in which rows can point to earlier ones."""

    name: str
    # The column that points to the row this one belongs to. Without one, the row has a user_id.
    parent: str | None = None
    # Columns that make a row of another identity the same thing, such as a gym of the same name.
    twin: tuple[str, ...] = ()
    # Rows that also join an older parent that has none of them yet.
    fills: bool = False
    # Rows that also join an older parent one by one: they are never changed after saving.
    joins: bool = False
    # What finds a row again below its parent, besides the parent. The import compares by it.
    place: tuple[str, ...] = ()


PERSONAL = (
    Personal("user_settings"),
    Personal("gyms", twin=("normalized_name",)),
    Personal("gym_equipment_types", parent="gym_id", fills=True, place=("equipment_type",)),
    Personal("equipment", twin=("gym_id", "normalized_name")),
    Personal("workouts"),
    Personal("readiness_logs", parent="workout_id"),
    Personal("workout_exercises", parent="workout_id", place=("position",)),
    Personal("workout_sets", parent="workout_exercise_id", place=("position",)),
    Personal("body_measurements", twin=("measured_on",)),
    Personal("lighter_weeks"),
    Personal("cardio_entries"),
    Personal("user_exercise_aliases", twin=("normalized_name",)),
    Personal("progression_rep_ranges", twin=("exercise_id",)),
    Personal("goals"),
    Personal("goal_forecast_snapshots", parent="goal_id", joins=True, place=("id",)),
    Personal("recommendations"),
    Personal("recommendation_outcomes", parent="recommendation_id"),
    Personal("training_plans"),
    Personal("training_plan_revisions", parent="plan_id", place=("number",)),
    Personal("training_plan_modules", parent="revision_id", place=("label",)),
    Personal("training_plan_items", parent="module_id", place=("position",)),
    Personal("plan_workout_marks", parent="plan_id", place=("workout_id",)),
    Personal("plan_proposals"),
    Personal("plan_proposal_items", parent="proposal_id", place=("position", "version")),
)
# Rows of the shared library and of the rules that the owner's rows point to.
SHARED = ("exercises", "exercise_aliases", "exercise_muscles", "model_versions")
TABLE_ORDER = (*SHARED, *(item.name for item in PERSONAL))

NOT_IN_FILE = {
    "users": "The rows go to the owner who imports them.",
    "muscles": "The migrations own the vocabulary. The file names muscles by their slug.",
    "exercise_requests": "Made again for an imported exercise that still waits for a review.",
}
# Columns that the file leaves out, with what the import puts there.
LEFT_OUT = {
    "user_id": "the owner who imports",
    "normalized_name": "made from the name",
    "muscle_id": "the slug of the muscle, as `muscle`",
    "unmapped_muscle_labels": "nothing: labels of V0.1 wait for a review where they are",
}
# When a row was written or evaluated. Two rows that differ only here say the same.
# Which plan is on is chosen here too.
BOOKKEEPING = {"id", "created_at", "updated_at", "revision", "evaluated_at", "activated_at"}
# Tables, and columns as (table, column), that came after the first file of this version. A file from
# before does not have them, and they stay empty. Everything else has to be there.
ADDED_LATER: frozenset[str | tuple[str, str]] = frozenset(
    {
        ("user_settings", "training_profile"),
        ("user_settings", "lighter_load_percent"),
        ("user_settings", "lighter_sets_percent"),
        "lighter_weeks",
        "cardio_entries",
        "training_plans",
        "training_plan_revisions",
        "training_plan_modules",
        "training_plan_items",
        ("training_plan_items", "target_by"),
        ("training_plan_revisions", "hidden_hints"),
        "plan_workout_marks",
        ("plan_proposals", "plan_revision_id"),
        ("plan_proposals", "plan_module"),
    }
)
NAME_KEYS: dict[str, Callable[[str], str]] = {
    "gyms": normalize_name,
    "equipment": normalize_name,
    "exercise_aliases": normalize_name,
    "user_exercise_aliases": personal_name_key,
}

TABLES: dict[str, Table] = {name: Base.metadata.tables[name] for name in TABLE_ORDER}
BY_NAME = {item.name: item for item in PERSONAL}


def file_columns(name: str) -> dict[str, Column]:
    return {item.name: item for item in TABLES[name].columns if item.name not in LEFT_OUT}


def reference(column: Column) -> str | None:
    """The table that a column points to."""
    return next((key.column.table.name for key in column.foreign_keys), None)


def is_identity(column: Column) -> bool:
    return isinstance(column.type, String) and column.type.length == 36


def identity_columns(name: str) -> tuple[str, ...]:
    """The primary key as the file has it. The settings have one row for the owner."""
    return tuple(
        "muscle" if item.name == "muscle_id" else item.name
        for item in TABLES[name].primary_key.columns
        if item.name != "user_id"
    )


def identity_of(name: str, row: Row) -> Key:
    return tuple(row[column] for column in identity_columns(name))


# Export.


def owned(name: str, user_id: str) -> ColumnElement[bool]:
    table, parent = TABLES[name], BY_NAME[name].parent
    if parent is None:
        return table.c.user_id == user_id
    target = reference(table.c[parent])
    assert target is not None
    return table.c[parent].in_(select(TABLES[target].c.id).where(owned(target, user_id)))


def written(value: Any) -> Any:
    return value.isoformat() if isinstance(value, (date, datetime)) else value


def read_rows(session: Session, name: str, where: ColumnElement[bool]) -> list[Row]:
    table = TABLES[name]
    order = [
        table.c[column]
        for column in ("performed_on", "measured_on", "created_at", "number", "position", "version")
        if column in table.c
    ]
    found = session.execute(
        select(*(table.c[column] for column in file_columns(name)))
        .where(where)
        .order_by(*order, *table.primary_key.columns)
    )
    return [{key: written(value) for key, value in row._mapping.items()} for row in found]


def identities_in(value: Any) -> Iterator[str]:
    """Every text in a stored document that can be an identity."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield from identities_in(key)
            yield from identities_in(item)
    elif isinstance(value, list):
        for item in value:
            yield from identities_in(item)
    elif isinstance(value, str) and len(value) == 36:
        yield value


def used_exercises(session: Session, rows: Rows) -> set[str]:
    """The exercises that the rows name, also inside stored documents, and what they became."""
    named = {
        text for items in rows.values() for row in items for text in identities_in([*row.values()])
    }
    became = dict(session.execute(select(Exercise.id, Exercise.merged_into_id)).tuples().all())
    used: set[str] = set()
    waiting = [item for item in named if item in became]
    while waiting:
        current = waiting.pop()
        if current not in used:
            used.add(current)
            if (target := became[current]) is not None:
                waiting.append(target)
    return used


def export_tables(session: Session, *, user_id: str) -> Rows:
    rows: Rows = {
        item.name: read_rows(session, item.name, owned(item.name, user_id)) for item in PERSONAL
    }
    for item in PERSONAL:
        # The database does not check that a workout and its equipment have one owner. A device of
        # somebody else is left out, as in the CSV export.
        for column in file_columns(item.name).values():
            target = reference(column)
            if column.nullable and target in rows:
                known = {row["id"] for row in rows[target]}
                for row in rows[item.name]:
                    if row[column.name] not in known:
                        row[column.name] = None
    exercises = used_exercises(session, rows)
    versions = {
        row["model_version_id"] for name in rows for row in rows[name] if "model_version_id" in row
    }
    library = TABLES["exercises"], TABLES["exercise_aliases"], TABLES["exercise_muscles"]
    muscles = Base.metadata.tables["muscles"]
    slugs = dict(session.execute(select(muscles.c.id, muscles.c.slug)).tuples().all())
    shared: Rows = {
        "exercises": read_rows(session, "exercises", library[0].c.id.in_(exercises)),
        "exercise_aliases": read_rows(
            session, "exercise_aliases", library[1].c.exercise_id.in_(exercises)
        ),
        "exercise_muscles": [
            {
                ("muscle" if key == "muscle_id" else key): slugs[value]
                if key == "muscle_id"
                else value
                for key, value in row._mapping.items()
            }
            for row in session.execute(
                select(library[2])
                .where(library[2].c.exercise_id.in_(exercises))
                .order_by(library[2].c.exercise_id, library[2].c.role, library[2].c.position)
            )
        ],
        "model_versions": read_rows(
            session, "model_versions", TABLES["model_versions"].c.id.in_(versions)
        ),
    }
    return shared | rows


def export_file(session: Session, *, user_id: str) -> str:
    """One line for each row, so that two files can be compared."""
    head = {
        "format": FORMAT,
        "version": VERSION,
        "made_by": __version__,
        "exported_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    lines = [f"  {json.dumps(key)}: {json.dumps(value)}," for key, value in head.items()]
    tables = []
    for name, rows in export_tables(session, user_id=user_id).items():
        texts = [json.dumps(row, ensure_ascii=False, allow_nan=False) for row in rows]
        content = ",\n".join(f"      {text}" for text in texts)
        tables.append(f'    "{name}": [\n{content}\n    ]' if texts else f'    "{name}": []')
    return "{\n" + "\n".join(lines) + '\n  "tables": {\n' + ",\n".join(tables) + "\n  }\n}\n"


# Reading and checking a file, without the database.


def refused(name: str, number: int, message: str) -> HTTPException:
    return HTTPException(422, f"{name}, row {number}: {message}")


def unreadable(message: str) -> HTTPException:
    return HTTPException(422, message)


def typed(column: Column, value: Any) -> Any:
    """A JSON value as the Python value of its column. Raises ValueError."""
    if value is None:
        if not column.nullable:
            raise ValueError("a value is missing.")
        return None
    kind = column.type
    if isinstance(kind, JSON):
        return value
    if isinstance(kind, Boolean):
        if isinstance(value, bool):
            return value
        raise ValueError("must be true or false.")
    if isinstance(kind, (Integer, Float)):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
            raise ValueError("must be a number.")
        if abs(value) > MAX_INTEGER:
            raise ValueError("is too large.")
        if isinstance(kind, Integer) and not isinstance(value, int):
            raise ValueError("must be a whole number.")
        return value if isinstance(kind, Integer) else float(value)
    if not isinstance(value, str):
        raise ValueError("must be a text.")
    if isinstance(kind, UTCDateTime):
        moment = datetime.fromisoformat(value)
        if moment.tzinfo is None:
            raise ValueError("must be a time with a zone.")
        return moment.astimezone(UTC)
    if isinstance(kind, Date):
        day = date.fromisoformat(value)
        if day.isoformat() != value:
            raise ValueError("must be a date as YYYY-MM-DD.")
        return day
    if is_identity(column):
        return str(UUID(value))
    limit = NOTE_MAX_LENGTH if isinstance(kind, Text) else getattr(kind, "length", None)
    if limit is not None and len(value) > limit:
        raise ValueError(f"is longer than {limit} characters.")
    return value


def read_table(name: str, values: Any) -> list[Row]:
    if not isinstance(values, list):
        raise unreadable(f"{name} must be a list of rows.")
    columns: dict[str, Column] = file_columns(name)
    if name == "exercise_muscles":
        columns["muscle"] = Base.metadata.tables["muscles"].c.slug
    rows = []
    seen: set[Key] = set()
    for number, value in enumerate(values, start=1):
        if not isinstance(value, dict):
            raise refused(name, number, "is no row.")
        if unknown := sorted(set(value) - set(columns)):
            raise refused(name, number, f"{unknown[0]} is unknown. {NEWER}")
        row = {}
        for key, column in columns.items():
            default = column.default
            fallback = default.arg if default is not None and default.is_scalar else None
            if key not in value and (name, key) not in ADDED_LATER:
                raise refused(name, number, f"{key} is missing. {INCOMPLETE}")
            try:
                row[key] = typed(column, value.get(key, fallback))
            except (ValueError, OverflowError) as error:
                raise refused(name, number, f"{key} {error}") from error
        identity = identity_of(name, row)
        if identity in seen:
            raise refused(name, number, "appears twice.")
        seen.add(identity)
        rows.append(row)
    return rows


NEWER = "The file may come from a newer version of AST. Update AST first."
INCOMPLETE = "The file is not complete, so nothing is imported. Export it again."


def no_constant(text: str) -> None:
    raise ValueError(f"{text} is not a number.")


def read_file(content: bytes) -> tuple[Rows, datetime]:
    try:
        data = json.loads(content.decode("utf-8-sig"), parse_constant=no_constant)
    except (ValueError, RecursionError) as error:
        raise unreadable("This is not a JSON file.") from error
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise unreadable("This is not a file of the export of all data.")
    version = data.get("version")
    if type(version) is not int or version < 1:
        raise unreadable("The version of this file cannot be read.")
    if version != VERSION:
        raise unreadable(f"This file has version {version}, and AST reads {VERSION}. {NEWER}")
    tables = data.get("tables")
    if not isinstance(tables, dict):
        raise unreadable("The file has no tables.")
    if unknown := sorted(set(tables) - set(TABLE_ORDER)):
        raise unreadable(f"The table {unknown[0]} is unknown. {NEWER}")
    if missing := [name for name in TABLE_ORDER if name not in tables and name not in ADDED_LATER]:
        raise unreadable(f"The table {missing[0]} is missing. {INCOMPLETE}")
    try:
        exported_at = datetime.fromisoformat(data["exported_at"]).astimezone(UTC)
    except (KeyError, TypeError, ValueError, OverflowError) as error:
        raise unreadable("The time of the export cannot be read.") from error
    rows = {name: read_table(name, tables.get(name, [])) for name in TABLE_ORDER}
    check_references(rows)
    check_contents(rows)
    # Settings that were all cleared are a row without a value. It says nothing, here or in the file.
    rows["user_settings"] = [row for row in rows["user_settings"] if says_something(row)]
    return rows, exported_at


def says_something(settings: Row) -> bool:
    return any(settings[name] is not None for name in OWN_VALUES)


def check_references(rows: Rows) -> None:
    known = {name: {row["id"] for row in items if "id" in row} for name, items in rows.items()}
    for name, items in rows.items():
        for column in file_columns(name).values():
            target = reference(column)
            if target is None:
                continue
            for number, row in enumerate(items, start=1):
                if row[column.name] is not None and row[column.name] not in known[target]:
                    raise refused(
                        name, number, f"{column.name} points to a row that is not in the file."
                    )


def by_parent(rows: list[Row], column: str) -> dict[str, list[Row]]:
    found: dict[str, list[Row]] = defaultdict(list)
    for row in rows:
        found[row[column]].append(row)
    return found


def fields_of(model: type[APIModel], row: Row) -> Row:
    return {name: row[name] for name in model.model_fields if name in row}


def exercise_input(row: Row, muscles: list[Row]) -> ExerciseInput:
    assignments = sorted(muscles, key=lambda item: (item["role"], item["position"]))
    return ExerciseInput.model_validate(
        fields_of(ExerciseInput, row)
        | {
            "muscles": [
                {name: item[name] for name in ("muscle", "role", "weight")} for item in assignments
            ]
        }
    )


def readable_forecast(snapshot: Any) -> bool:
    """What the page of a goal reads from a saved forecast. An older one may lack other fields."""

    def number(value: Any) -> bool:
        return value is None or type(value) in (int, float)

    return (
        isinstance(snapshot, dict)
        and snapshot.get("unit") in ("kg", "reps")
        and number(snapshot.get("level"))
        and isinstance(snapshot.get("forecasts"), list)
        and all(
            isinstance(entry, dict) and number(entry.get("no_change"))
            for entry in snapshot["forecasts"]
        )
    )


def check_contents(rows: Rows) -> None:
    """The limits of the forms. What they keep as text is taken as they keep it, without spaces."""
    muscles = by_parent(rows["exercise_muscles"], "exercise_id")
    entries = by_parent(rows["workout_exercises"], "workout_id")
    sets = by_parent(rows["workout_sets"], "workout_exercise_id")
    readiness = by_parent(rows["readiness_logs"], "workout_id")

    def workout_input(row: Row) -> WorkoutInput:
        def ordered(items: list[Row]) -> list[Row]:
            return sorted(items, key=lambda item: item["position"])

        def without(item: Row, *names: str) -> Row:
            return {key: value for key, value in item.items() if key not in names}

        [state] = readiness.get(row["id"]) or [None]
        return WorkoutInput.model_validate(
            {name: row[name] for name in ("title", "performed_on", "status", "notes")}
            | {
                "readiness": without(state, "workout_id") if state else None,
                "exercises": [
                    without(entry, "workout_id", "position")
                    | {
                        "sets": [
                            without(item, "workout_exercise_id", "position")
                            for item in ordered(sets.get(entry["id"], []))
                        ]
                    }
                    for entry in ordered(entries.get(row["id"], []))
                ],
            }
        )

    def simple(model: type[APIModel]) -> Callable[[Row], APIModel]:
        return lambda row: model.model_validate(fields_of(model, row))

    # The names that the form cleans, taken over into the row that is stored.
    checks: dict[str, tuple[Callable[[Row], APIModel], tuple[str, ...]]] = {
        "exercises": (
            lambda row: exercise_input(row, muscles.get(row["id"], [])),
            ("canonical_name",),
        ),
        "exercise_aliases": (simple(NameInput), ("name",)),
        "user_settings": (simple(StoredSettings), ()),
        "gyms": (simple(NameInput), ("name",)),
        "equipment": (
            simple(EquipmentInput),
            ("name", "manufacturer", "model", "available_loads_kg"),
        ),
        "workouts": (workout_input, ("title",)),
        "body_measurements": (simple(BodyMeasurementInput), ()),
        "lighter_weeks": (simple(lighter_weeks.WeekInput), ()),
        "cardio_entries": (simple(cardio.CardioInput), ()),
        "user_exercise_aliases": (simple(NameInput), ("name",)),
        "progression_rep_ranges": (simple(RepRangeInput), ()),
        "goals": (simple(GoalInput), ()),
    }
    for name, (check, cleaned) in checks.items():
        for number, row in enumerate(rows[name], start=1):
            try:
                payload = check(row)
            except ValidationError as error:
                raise refused(name, number, invalid_message(error)) from error
            row.update({column: getattr(payload, column) for column in cleaned})
            if (key := NAME_KEYS.get(name)) is not None:
                row["normalized_name"] = key(row["name"])
    check_plans(rows)
    for number, row in enumerate(rows["model_versions"], start=1):
        text = json.dumps(row["config"], sort_keys=True, separators=(",", ":"))
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != row["config_hash"]:
            raise refused("model_versions", number, "the rules do not match their checksum.")
    for number, row in enumerate(rows["goal_forecast_snapshots"], start=1):
        if not readable_forecast(row["snapshot"]):
            raise refused("goal_forecast_snapshots", number, "the forecast cannot be read.")


HIDDEN_HINTS = TypeAdapter(Annotated[list[HintKey], Field(max_length=MAX_HIDDEN)] | None)


def check_plans(rows: Rows) -> None:
    """The modules and the order of every revision, as the form of a plan checks them."""
    modules = by_parent(rows["training_plan_modules"], "revision_id")
    items = by_parent(rows["training_plan_items"], "module_id")
    revisions = by_parent(rows["training_plan_revisions"], "plan_id")
    for number, row in enumerate(rows["training_plans"], start=1):
        try:
            row["name"] = NameInput(name=row["name"]).name
        except ValidationError as error:
            raise refused("training_plans", number, invalid_message(error)) from error
        numbers = sorted(item["number"] for item in revisions.get(row["id"], []))
        if not numbers or numbers != list(range(1, len(numbers) + 1)):
            raise refused("training_plans", number, "its revisions are not complete.")
    for number, row in enumerate(rows["training_plan_revisions"], start=1):
        parts = sorted(modules.get(row["id"], []), key=lambda item: item["position"])
        try:
            PlanContent.model_validate(
                {
                    "order": row["places"],
                    "modules": [
                        fields_of(PlanModuleInput, module)
                        | {
                            "items": [
                                fields_of(PlanItemInput, item)
                                for item in items.get(module["id"], [])
                            ]
                        }
                        for module in parts
                    ],
                }
            )
        except ValidationError as error:
            raise refused("training_plan_revisions", number, invalid_message(error)) from error
        known = row["known_workouts"]
        if not isinstance(known, list) or not all(isinstance(item, str) for item in known):
            raise refused("training_plan_revisions", number, "known_workouts must be a list.")
        hidden = row["hidden_hints"]
        try:
            HIDDEN_HINTS.validate_python(hidden)
        except ValidationError as error:
            raise refused("training_plan_revisions", number, "hidden_hints is invalid.") from error
        first = row["first_place"]
        if first is not None and not 0 <= first < len(row["places"]):
            raise refused("training_plan_revisions", number, "first_place is not in the order.")


# Import.


class TableResult(APIModel):
    """What becomes of the rows of a table: ``rows`` is the sum of the other three."""

    table: str
    rows: int
    added: int
    # Here already with the same content, also under another identity.
    present: int
    # Here with other values, or a new part of something that is here. The file's row is left out.
    different: int


class JoinedExercise(APIModel):
    name: str
    here: str


class DataImportResult(APIModel):
    exported_at: datetime
    tables: list[TableResult]
    # Exercises that have another name here: the name in the file is a second name of theirs, or they
    # were merged. The history of the file joins theirs.
    other_names: list[JoinedExercise]
    # Exercises of the file whose muscles differ from those in the library here, which stay.
    other_muscles: list[str]


def rules_here() -> dict[str, str]:
    configs = [goals.CONFIG]
    for name in ProfileName:
        rules = plan_rules(name, next_workout.CONFIG)
        configs += [progression_rules(name, progression.CONFIG), rules, own_plan_rules(rules)]
    return {config.version: config.payload_hash() for config in configs}


@dataclass
class DataImport:
    session: Session
    choices: Choices
    user_id: str
    rows: Rows
    added: Counter[str] = field(default_factory=Counter)
    # The rows of the file that are left out although nothing here says the same.
    different: dict[str, set[Key]] = field(default_factory=lambda: defaultdict(set))
    # The identity here for each identity of the file.
    here: dict[str, dict[str, str]] = field(default_factory=lambda: defaultdict(dict))
    new: dict[str, set[Key]] = field(default_factory=lambda: defaultdict(set))
    # Identities that differ here, for the references inside stored documents.
    moved: dict[str, str] = field(default_factory=dict)
    other_names: list[JoinedExercise] = field(default_factory=list)
    other_muscles: list[str] = field(default_factory=list)
    # Workouts that were here before, by date and sets. Each stands for one workout of the file.
    workouts_here: dict[tuple[date, tuple], list[str]] = field(default_factory=dict)
    # The cardio entry that was here before for one of the file.
    cardio_here: dict[str, str] = field(default_factory=dict)

    def run(self) -> list[TableResult]:
        self.add_exercises()
        self.add_rules()
        self.workouts_here = self.find_workouts()
        self.cardio_here = self.find_cardio()
        for item in PERSONAL:
            self.add_table(item)
        self.read_back()
        return [
            TableResult(
                table=name,
                rows=len(self.rows[name]),
                added=self.added[name],
                present=len(self.rows[name]) - self.added[name] - len(self.different[name]),
                different=len(self.different[name]),
            )
            for name in TABLE_ORDER
        ]

    def keep(self, name: str, old: str, new: str) -> None:
        self.here[name][old] = new
        if old != new:
            self.moved[old] = new

    # The shared library and the rules.

    def add_exercises(self) -> None:
        """An exercise is the one of the same identity or name. Only an unknown one is added."""
        muscles = by_parent(self.rows["exercise_muscles"], "exercise_id")
        aliases = by_parent(self.rows["exercise_aliases"], "exercise_id")
        merged = {row["id"]: row for row in self.rows["exercises"] if row["merged_into_id"]}
        for number, row in enumerate(self.rows["exercises"], start=1):
            if row["id"] in merged:
                continue
            found = catalog.resolve_exercise(self.session, row["id"])
            if found is None and (
                exact := catalog.find_exact_exercise(self.session, row["canonical_name"])
            ):
                found = catalog.resolve_exercise(self.session, exact.id)
            mine = muscles.get(row["id"], [])
            if found is None:
                if row["status"] not in (ExerciseStatus.ACTIVE, ExerciseStatus.PENDING):
                    raise refused("exercises", number, "status is invalid.")
                found = self.add_exercise(
                    row, exercise_input(row, mine), aliases.get(row["id"], [])
                )
            elif {(item["muscle"], item["role"], item["weight"]) for item in mine} != {
                (item.muscle.slug, item.role, item.weight) for item in found.muscle_assignments
            }:
                self.other_muscles.append(found.canonical_name)
            if found.id != row["id"] and normalize_name(found.canonical_name) != normalize_name(
                row["canonical_name"]
            ):
                self.other_names.append(
                    JoinedExercise(name=row["canonical_name"], here=found.canonical_name)
                )
            self.keep("exercises", row["id"], found.id)
        for identity, row in merged.items():
            # A merged exercise stands for what it became. It is not made again.
            target, steps = row, 0
            while target["id"] in merged and steps <= len(merged):
                target = self.by_identity["exercises"][target["merged_into_id"]]
                steps += 1
            if target["id"] in merged:
                raise unreadable("The merged exercises of the file point to each other.")
            self.keep("exercises", identity, self.here["exercises"][target["id"]])

    @cached_property
    def by_identity(self) -> dict[str, dict[str, Row]]:
        return {
            name: {row["id"]: row for row in rows if "id" in row}
            for name, rows in self.rows.items()
        }

    def add_exercise(self, row: Row, payload: ExerciseInput, aliases: list[Row]) -> Exercise:
        exercise = catalog.create_exercise(
            self.session,
            payload,
            exercise_id=row["id"],
            status=ExerciseStatus(row["status"]),
            source=row["source"],
        )
        exercise.created_at = row["created_at"]
        self.added["exercises"] += 1
        self.added["exercise_aliases"] += 1
        self.added["exercise_muscles"] += len(payload.muscles)
        for alias in aliases:
            if catalog.find_exact_exercise(self.session, alias["name"]) is None:
                exercise.aliases.append(catalog.make_alias(alias["name"], is_canonical=False))
                self.added["exercise_aliases"] += 1
                self.session.flush()
        if exercise.status == ExerciseStatus.PENDING:
            self.session.add(
                ExerciseRequest(
                    exercise_id=exercise.id,
                    original_name=payload.canonical_name,
                    status=RequestStatus.PENDING,
                )
            )
        self.session.flush()
        return exercise

    def add_rules(self) -> None:
        table = TABLES["model_versions"]
        current = rules_here()
        for number, row in enumerate(self.rows["model_versions"], start=1):
            found = self.session.execute(
                select(table.c.id, table.c.config_hash).where(table.c.version == row["version"])
            ).one_or_none()
            known = found.config_hash if found else current.get(row["version"], row["config_hash"])
            if known != row["config_hash"]:
                raise HTTPException(
                    409, f"The rules {row['version']} are different here, so nothing is imported."
                )
            if found is None:
                self.insert("model_versions", number, row)
            self.keep("model_versions", row["id"], found.id if found else row["id"])

    # The owner's rows.

    def add_table(self, item: Personal) -> None:
        table = TABLES[item.name]
        parents = reference(table.c[item.parent]) if item.parent else None
        # Older parents that have rows here already.
        filled = set(self.session.scalars(select(table.c[item.parent]))) if item.fills else set()
        for number, source in enumerate(self.rows[item.name], start=1):
            row = self.translated(item.name, source)
            if "user_id" in table.c:
                row["user_id"] = self.user_id
            here = None
            if parents is not None and (source[item.parent],) not in self.new[parents]:
                # The parent was here before this file. What belongs to it stays as it is.
                here = self.part_here(item, source, row)
                if here is None and not (
                    item.joins or (item.fills and row[item.parent] not in filled)
                ):
                    self.leave_out(item, source)
                    continue
            here = here or self.existing(item, row)
            if here is None:
                if item.name == "training_plans" and self.plan_is_on():
                    # One plan of an owner is on, and that is the one here.
                    row["activated_at"] = None
                self.insert(item.name, number, row)
                self.new[item.name].add(identity_of(item.name, source))
            elif not self.same(row, here):
                self.leave_out(item, source)
            if "id" in table.c:
                self.keep(item.name, source["id"], here["id"] if here else row["id"])

    def plan_is_on(self) -> bool:
        plans = TABLES["training_plans"]
        where = plans.c.user_id == self.user_id, plans.c.activated_at.is_not(None)
        return self.session.execute(select(plans.c.id).where(*where)).first() is not None

    def leave_out(self, item: Personal, source: Row) -> None:
        """Count a row as different, and with it everything that it is a part of."""
        self.different[item.name].add(identity_of(item.name, source))
        if item.parent is None:
            return
        target = reference(TABLES[item.name].c[item.parent])
        assert target is not None
        parent = self.by_identity[target][source[item.parent]]
        if (parent["id"],) not in self.different[target]:
            self.leave_out(BY_NAME[target], parent)

    def same(self, row: Row, here: Row) -> bool:
        # Two spellings of a name are one name.
        skipped = BOOKKEEPING | ({"name"} if "normalized_name" in row else set())
        return all(here[key] == value for key, value in row.items() if key not in skipped)

    def part_here(self, item: Personal, source: Row, row: Row) -> Row | None:
        """The part at the same place of a parent that was here before this file."""
        table = TABLES[item.name]
        assert item.parent is not None
        target = reference(table.c[item.parent])
        assert target is not None
        if (parent := self.here[target].get(source[item.parent])) is None:
            return None
        found = self.session.execute(
            select(table).where(
                table.c[item.parent] == parent,
                *(table.c[name] == row[name] for name in item.place),
            )
        ).one_or_none()
        return dict(found._mapping) if found else None

    def find_workouts(self) -> dict[tuple[date, tuple], list[str]]:
        """The owner's workouts here by their date and sets, as the notebook import compares them.

        The same workout typed or imported in two databases has two identities, and it must not be
        there twice.
        """
        mine = {row["id"] for row in self.rows["workouts"]}
        found: dict[tuple[date, tuple], list[str]] = defaultdict(list)
        days = {row["performed_on"] for row in self.rows["workouts"]}
        for day, prints in notebook.stored_fingerprints(
            self.session, days, user_id=self.user_id
        ).items():
            for identity, content in prints:
                if content and identity not in mine:
                    found[day, content].append(identity)
        return found

    def find_cardio(self) -> dict[str, str]:
        """The same entry typed or imported in two databases, as the notebook import finds it."""
        rows = self.rows["cardio_entries"]
        mine = {row["id"] for row in rows}
        days = {row["performed_on"] for row in rows}
        stored = cardio.stored_cardio(self.session, days, user_id=self.user_id)
        here = {item.id for item in stored}
        others = [row for row in rows if row["id"] not in here]
        contents = [
            cardio.CardioContent(
                row["performed_on"],
                row["original_text"],
                row["kind"],
                row["duration_s"],
                row["distance_m"],
            )
            for row in others
        ]
        same = cardio.find_same(contents, [item for item in stored if item.id not in mine])
        return {row["id"]: found for row, found in zip(others, same, strict=True) if found}

    def workout_twin(self, source_id: str, performed_on: date) -> str | None:
        content = notebook.fingerprint(
            (self.here["exercises"][entry["exercise_id"]], item["weight_kg"], item["repetitions"])
            for entry in self.entries.get(source_id, [])
            for item in self.sets.get(entry["id"], [])
            if item["status"] != SetStatus.PLANNED
        )
        waiting = self.workouts_here.get((performed_on, content))
        return waiting.pop(0) if waiting else None

    @cached_property
    def entries(self) -> dict[str, list[Row]]:
        return by_parent(self.rows["workout_exercises"], "workout_id")

    @cached_property
    def sets(self) -> dict[str, list[Row]]:
        return by_parent(self.rows["workout_sets"], "workout_exercise_id")

    def translated(self, name: str, source: Row) -> Row:
        """The row with the identities of this database, also inside its documents."""
        row = dict(source)
        for key, value in source.items():
            column = TABLES[name].c.get(key)
            target = reference(column) if column is not None else None
            if value is None or column is None:
                continue
            if target is not None:
                # A child of an older parent is left out below, so its parent has no place here.
                row[key] = self.here[target].get(value, value)
            elif isinstance(column.type, JSON):
                row[key] = self.with_moved(value)
        return row

    def with_moved(self, value: Any) -> Any:
        if not self.moved:
            return value
        if isinstance(value, dict):
            return {self.moved.get(key, key): self.with_moved(item) for key, item in value.items()}
        if isinstance(value, list):
            return [self.with_moved(item) for item in value]
        return self.moved.get(value, value) if isinstance(value, str) else value

    def existing(self, item: Personal, row: Row) -> Row | None:
        """What is here already for a row that belongs to no older parent, or None for a new one."""
        table = TABLES[item.name]
        keys = table.primary_key.columns
        found = self.read(table, and_(*(column == row[column.name] for column in keys)))
        if found is not None:
            if item.parent is not None or found["user_id"] != self.user_id:
                # Of another owner, or a part of something else. The message tells neither apart.
                raise HTTPException(409, f"An imported identity in {item.name} is unavailable.")
            if item.name == "user_settings" and not says_something(found):
                # They do not stop the settings of the file.
                self.session.execute(delete(table).where(table.c.user_id == self.user_id))
                return None
            return found
        if item.name == "workouts":
            twin = self.workout_twin(row["id"], row["performed_on"])
            return self.read(table, table.c.id == twin) if twin else None
        if item.name == "cardio_entries":
            twin = self.cardio_here.get(row["id"])
            return self.read(table, table.c.id == twin) if twin else None
        if item.name == "lighter_weeks":
            # The one that has the same days, or some of them: two weeks never share a day.
            shared = lighter_weeks.sharing_days(self.user_id, row["starts_on"], row["ends_on"])
            found = self.session.execute(select(table).where(shared)).first()
            return dict(found._mapping) if found else None
        if not item.twin:
            return None
        return self.read(
            table,
            and_(
                table.c.user_id == self.user_id, *(table.c[name] == row[name] for name in item.twin)
            ),
        )

    def read(self, table: Table, where: ColumnElement[bool]) -> Row | None:
        found = self.session.execute(select(table).where(where)).one_or_none()
        return dict(found._mapping) if found else None

    def insert(self, name: str, number: int, row: Row) -> None:
        try:
            self.session.execute(insert(TABLES[name]).values(**row))
        except IntegrityError as error:
            raise refused(name, number, f"the database refuses it ({error.orig}).") from error
        self.added[name] += 1

    def read_back(self) -> None:
        """Reads the saved targets and proposals as the pages do, so that no page breaks later."""
        session, user_id = self.session, self.user_id
        try:
            planner = next_workout.Planner(session, self.choices, user_id)
            proposals = session.scalars(
                select(PlanProposal).where(PlanProposal.user_id == user_id)
            ).all()
            next_workout.saved_read(planner, proposals)
            for row in proposals:
                next_workout.stored_basis(row)
                next_workout.stored_request(row)
                next_workout.stored_profile(row)
                next_workout.lighter_changed(row, {})
                if not isinstance(row.inputs["gym_types"], list):
                    raise TypeError("gym_types")
                plan_proposals.check_stored(row)
            own_plans.list_plans(session, user_id)
            targets = session.scalars(
                select(Recommendation).where(Recommendation.user_id == user_id)
            ).all()
            progression.recommendations_read(
                session,
                targets,
                user_id=user_id,
                observations=progression.owner_observations(session, user_id=user_id),
                detail=True,
            )
        except (LookupError, TypeError, ValueError, AttributeError) as error:
            raise unreadable(
                "A saved target or proposal in this file cannot be read, so nothing is imported."
            ) from error


def import_file(
    session: Session, choices: Choices, content: bytes, user_id: str, *, write: bool
) -> DataImportResult:
    rows, exported_at = read_file(content)
    session.rollback()
    with session.begin() as transaction:
        run = DataImport(session, choices, user_id, rows)
        tables = run.run()
        if not write:
            transaction.rollback()
    return DataImportResult(
        exported_at=exported_at,
        tables=tables,
        other_names=sorted(run.other_names, key=lambda item: item.name.casefold()),
        other_muscles=sorted(run.other_muscles, key=str.casefold),
    )


# Endpoints.


@router.get("/data.json", response_class=Response, responses={200: {"content": {MEDIA_TYPE: {}}}})
def export_data(session: DatabaseSession, user_id: CurrentUserId) -> Response:
    """Everything of the owner, "AST data" version 1."""
    return Response(
        export_file(session, user_id=user_id),
        media_type=MEDIA_TYPE,
        headers={
            "Content-Disposition": 'attachment; filename="ast-data.json"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


async def read_data_body(request: Request) -> bytes:
    return await read_file_body(request, MEDIA_TYPE, "Send the file as application/json.")


@router.post("/data/preview", openapi_extra=FILE_REQUEST_BODY)
async def preview_data(
    request: Request, session: DatabaseSession, choices: OwnerChoices, user_id: CurrentUserId
) -> DataImportResult:
    """What an import would add. The file is checked as in the import, and nothing is stored."""
    content = await read_data_body(request)
    return await run_in_threadpool(import_file, session, choices, content, user_id, write=False)


@router.post("/data", openapi_extra=FILE_REQUEST_BODY)
async def import_data(
    request: Request, session: DatabaseSession, choices: OwnerChoices, user_id: CurrentUserId
) -> DataImportResult:
    """Add what is not here yet, in one transaction. Nothing that is here changes."""
    content = await read_data_body(request)
    return await run_in_threadpool(import_file, session, choices, content, user_id, write=True)
