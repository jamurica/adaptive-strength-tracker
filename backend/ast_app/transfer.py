import csv
import io
import json
import re
from dataclasses import dataclass, field
from datetime import date
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from ast_app import catalog, equipment, workouts
from ast_app.database import get_session
from ast_app.models import LOCAL_USER_ID, Equipment, Workout
from ast_app.schemas import EquipmentInput, NameInput, WorkoutInput

router = APIRouter(prefix="/transfer", tags=["Data transfer"])
MAX_CSV_BYTES = 20 * 1024 * 1024
# Export writes v2. Import accepts v1 (V0.1, integer RIR) and v2 (exercise discomfort, RIR in
# 0.5 steps). The header row identifies the version and every row repeats it.
CSV_VERSION = "2"
# Numbers as Python's csv writer emits them, e.g. 60.0, 2.5, 1e-05 or 1e+16, plus a leading minus
# so that negative values reach validation and get its message.
INTEGER_CELL = re.compile(r"-?[0-9]+")
DECIMAL_CELL = re.compile(r"-?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
WHOLE_RIR_V1 = re.compile(r"[0-9]+")
COMMON_FIELDS = ("version", "record", "workout_id")
READINESS_FIELDS = ("sleep_hours", "energy", "mood", "soreness", "discomfort")
WORKOUT_FIELDS = (
    "workout_title",
    "performed_on",
    "workout_status",
    "workout_notes",
    *READINESS_FIELDS,
)
EQUIPMENT_FIELDS = {
    "equipment_name": "name",
    "equipment_gym_name": "gym_name",
    "equipment_manufacturer": "manufacturer",
    "equipment_model": "model",
    "equipment_type": "equipment_type",
    "equipment_mechanical_ratio": "mechanical_ratio",
    "equipment_load_increment_kg": "load_increment_kg",
    "equipment_available_loads_kg": "available_loads_kg",
    "equipment_loading_convention": "loading_convention",
    "equipment_execution": "execution",
}
EXERCISE_FIELDS_V1 = (
    "workout_exercise_id",
    "exercise_id",
    "exercise_name",
    "original_name",
    "exercise_notes",
    "loading_convention",
    "execution",
    "equipment_id",
    *EQUIPMENT_FIELDS,
)
EXERCISE_FIELDS_V2 = (*EXERCISE_FIELDS_V1, "exercise_discomfort")
SET_FIELDS = (
    "set_id",
    "set_type",
    "set_status",
    "weight_kg",
    "repetitions",
    "rir",
    "muscular_failure",
    "set_notes",
)
CSV_HEADERS = {
    "1": (*COMMON_FIELDS, *WORKOUT_FIELDS, *EXERCISE_FIELDS_V1, *SET_FIELDS),
    "2": (*COMMON_FIELDS, *WORKOUT_FIELDS, *EXERCISE_FIELDS_V2, *SET_FIELDS),
}
CSV_FIELDS = CSV_HEADERS[CSV_VERSION]
RECORD_FIELDS = {
    version: {
        "workout": set(COMMON_FIELDS + WORKOUT_FIELDS),
        "exercise": set(COMMON_FIELDS + exercise_fields),
        "set": set(COMMON_FIELDS + ("workout_exercise_id",) + SET_FIELDS),
    }
    for version, exercise_fields in (("1", EXERCISE_FIELDS_V1), ("2", EXERCISE_FIELDS_V2))
}

type CsvRow = dict[str, str]
DatabaseSession = Annotated[Session, Depends(get_session)]


class ImportResult(BaseModel):
    created: int
    skipped: int


@dataclass(slots=True)
class ExerciseReference:
    exercise_id: str
    exercise_name: str
    equipment_id: str | None
    equipment_input: EquipmentInput | None


@dataclass(slots=True)
class CsvWorkout:
    id: str
    line: int
    values: dict[str, Any]
    references: list[ExerciseReference] = field(default_factory=list)


def needs_spreadsheet_escape(value: str) -> bool:
    return value.startswith(("'", "\t", "\r", "\n")) or value.lstrip().startswith(
        ("=", "+", "-", "@")
    )


def csv_cell(value: Any) -> Any:
    if isinstance(value, str) and needs_spreadsheet_escape(value):
        return "'" + value
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return json.dumps(value, separators=(",", ":"), allow_nan=False)
    return value


def half_step_text(value: float | None) -> str | None:
    """Write whole RIR values as integers (``2``) and half steps as ``2.5``."""
    if value is None:
        return None
    return str(int(value)) if float(value).is_integer() else str(value)


def text_cell(row: CsvRow, name: str) -> str | None:
    value = row[name]
    if value.startswith("'") and needs_spreadsheet_escape(value[1:]):
        return value[1:]
    return value or None


def boolean_cell(value: str) -> bool | None:
    if not value:
        return None
    if value not in {"true", "false"}:
        raise ValueError("muscular_failure must be true, false or empty.")
    return value == "true"


def required_uuid(row: CsvRow, field_name: str) -> str:
    try:
        return str(UUID(row[field_name]))
    except ValueError as error:
        raise ValueError(f"{field_name} must be a UUID.") from error


def number_cell(row: CsvRow, name: str, conversion: type[int] | type[float]) -> int | float | None:
    # int() and float() also accept Unicode digits, padding, underscores and "nan", so cells
    # are matched against plain ASCII notation first.
    value = row[name]
    if not value:
        return None
    pattern = INTEGER_CELL if conversion is int else DECIMAL_CELL
    if not pattern.fullmatch(value):
        raise ValueError(f"{name} must be numeric.")
    return conversion(value)


def read_workout(row: CsvRow, workout_id: str, line: int) -> CsvWorkout:
    performed_on = date.fromisoformat(row["performed_on"])
    if performed_on.isoformat() != row["performed_on"]:
        raise ValueError("performed_on must use YYYY-MM-DD.")
    readiness = {
        name: number_cell(row, name, float if name == "sleep_hours" else int)
        for name in READINESS_FIELDS
    }
    return CsvWorkout(
        id=workout_id,
        line=line,
        values={
            "title": text_cell(row, "workout_title"),
            "performed_on": performed_on,
            "status": row["workout_status"],
            "notes": text_cell(row, "workout_notes"),
            "readiness": readiness
            if any(value is not None for value in readiness.values())
            else None,
            "exercises": [],
        },
    )


def read_equipment(row: CsvRow) -> EquipmentInput:
    return EquipmentInput.model_validate(
        {
            "name": text_cell(row, "equipment_name"),
            "gym_name": text_cell(row, "equipment_gym_name"),
            "manufacturer": text_cell(row, "equipment_manufacturer"),
            "model": text_cell(row, "equipment_model"),
            "equipment_type": row["equipment_type"],
            "loading_convention": row["equipment_loading_convention"],
            "execution": row["equipment_execution"],
            "mechanical_ratio": number_cell(row, "equipment_mechanical_ratio", float),
            "load_increment_kg": number_cell(row, "equipment_load_increment_kg", float),
            "available_loads_kg": json.loads(row["equipment_available_loads_kg"] or "[]"),
        }
    )


def read_exercise(row: CsvRow, workout: CsvWorkout, entry_id: str, version: str) -> None:
    exercise_id = required_uuid(row, "exercise_id")
    exercise_name = NameInput.model_validate({"name": text_cell(row, "exercise_name")}).name

    equipment_id = None
    equipment_input = None
    if row["equipment_id"]:
        equipment_id = required_uuid(row, "equipment_id")
        equipment_input = read_equipment(row)
    elif any(row[name] for name in EQUIPMENT_FIELDS):
        raise ValueError("equipment metadata requires an equipment_id.")

    workout.references.append(
        ExerciseReference(exercise_id, exercise_name, equipment_id, equipment_input)
    )
    workout.values["exercises"].append(
        {
            "id": entry_id,
            "exercise_id": exercise_id,
            "equipment_id": equipment_id,
            "original_name": text_cell(row, "original_name"),
            "loading_convention": row["loading_convention"],
            "execution": row["execution"],
            "notes": text_cell(row, "exercise_notes"),
            "discomfort": number_cell(row, "exercise_discomfort", int) if version != "1" else None,
            "sets": [],
        }
    )


def read_rir(row: CsvRow, version: str) -> int | float | None:
    if version == "1" and row["rir"] and not WHOLE_RIR_V1.fullmatch(row["rir"]):
        raise ValueError("rir must be a whole number in AST CSV v1.")
    return number_cell(row, "rir", int if version == "1" else float)


def read_set(row: CsvRow, set_id: str, version: str) -> dict[str, Any]:
    return {
        "id": set_id,
        "set_type": row["set_type"],
        "status": row["set_status"],
        "weight_kg": number_cell(row, "weight_kg", float),
        "repetitions": number_cell(row, "repetitions", int),
        "rir": read_rir(row, version),
        "muscular_failure": boolean_cell(row["muscular_failure"]),
        "notes": text_cell(row, "set_notes"),
    }


def require_unique(identifier: str, seen_ids: set[str], field_name: str) -> None:
    if identifier in seen_ids:
        raise ValueError(f"{field_name} appears more than once.")
    seen_ids.add(identifier)


def invalid_csv(line: int, error: Exception) -> HTTPException:
    if isinstance(error, ValidationError):
        first = error.errors(include_input=False)[0]
        path = ".".join(str(part) for part in first["loc"])
        message = f"{path} is invalid. {first['msg']}" if path else first["msg"]
    else:
        message = str(error)
    return HTTPException(status_code=422, detail=f"CSV line {line}. {message}")


def parse_csv(content: bytes) -> list[CsvWorkout]:
    try:
        decoded = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise HTTPException(422, "CSV must be encoded as UTF-8.") from error

    reader = csv.DictReader(io.StringIO(decoded, newline=""), strict=True)
    imported: list[CsvWorkout] = []
    seen_workouts: set[str] = set()
    seen_exercises: set[str] = set()
    seen_sets: set[str] = set()
    current: CsvWorkout | None = None
    try:
        header = tuple(reader.fieldnames or ())
        version = next((key for key, fields in CSV_HEADERS.items() if fields == header), None)
        if version is None:
            raise ValueError("Use the header from an AST CSV v1 or v2 export.")
        record_fields = RECORD_FIELDS[version]
        for row in reader:
            if None in row or None in row.values():
                raise ValueError("The number of fields does not match the header.")
            if row["version"] != version:
                raise ValueError(
                    f"Every row of an AST CSV v{version} file must have version {version}."
                )
            record = row["record"]
            if record not in record_fields:
                raise ValueError("record must be workout, exercise or set.")
            if any(value for name, value in row.items() if name not in record_fields[record]):
                raise ValueError("Some values belong to a different record type.")
            workout_id = required_uuid(row, "workout_id")
            if record == "workout":
                require_unique(workout_id, seen_workouts, "workout_id")
                current = read_workout(row, workout_id, reader.line_num)
                imported.append(current)
                continue
            if current is None or workout_id != current.id:
                raise ValueError("The row must follow its parent workout.")
            entry_id = required_uuid(row, "workout_exercise_id")
            if record == "exercise":
                require_unique(entry_id, seen_exercises, "workout_exercise_id")
                read_exercise(row, current, entry_id, version)
                continue
            exercises = current.values["exercises"]
            if not exercises or entry_id != exercises[-1]["id"]:
                raise ValueError("The set must follow its parent exercise.")
            set_id = required_uuid(row, "set_id")
            require_unique(set_id, seen_sets, "set_id")
            exercises[-1]["sets"].append(read_set(row, set_id, version))
    except (csv.Error, ValueError, TypeError) as error:
        raise invalid_csv(reader.line_num or 1, error) from error
    return imported


def resolve_reference(session: Session, reference: ExerciseReference) -> tuple[str, str | None]:
    exercise = catalog.resolve_exercise(session, reference.exercise_id)
    if exercise is None:
        exercise = catalog.find_exact_exercise(session, reference.exercise_name)
    if exercise is None:
        exercise = catalog.add_pending_exercise(
            session, reference.exercise_name, exercise_id=reference.exercise_id
        )

    equipment_id = reference.equipment_id
    if equipment_id is not None and reference.equipment_input is not None:
        existing = session.get(Equipment, equipment_id)
        if existing is None:
            equipment.create_equipment(
                session, reference.equipment_input, equipment_id=equipment_id
            )
        elif existing.user_id != LOCAL_USER_ID:
            raise HTTPException(409, "An imported equipment identity is unavailable.")
    return exercise.id, equipment_id


def apply_import(session: Session, content: bytes) -> ImportResult:
    parsed = parse_csv(content)
    created = skipped = 0
    with session.begin():
        for item in parsed:
            try:
                payload = WorkoutInput.model_validate(item.values)
            except ValidationError as error:
                raise invalid_csv(item.line, error) from error
            existing = session.get(Workout, item.id)
            if existing is not None:
                if existing.user_id != LOCAL_USER_ID:
                    raise HTTPException(409, "An imported workout identity is unavailable.")
                skipped += 1
                continue
            for entry, reference in zip(payload.exercises, item.references, strict=True):
                exercise_id, equipment_id = resolve_reference(session, reference)
                entry.exercise_id = UUID(exercise_id)
                entry.equipment_id = UUID(equipment_id) if equipment_id else None
            workouts.create_workout(session, payload, workout_id=item.id, preserve_child_ids=True)
            created += 1
    return ImportResult(created=created, skipped=skipped)


def export_csv(session: Session) -> str:
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=CSV_FIELDS)
    writer.writeheader()
    equipment_cache: dict[str, dict[str, Any]] = {}

    def write_record(record: str, shared: dict[str, str], values: dict[str, Any]) -> None:
        writer.writerow(
            {
                name: csv_cell(value)
                for name, value in (shared | values | {"record": record}).items()
            }
        )

    for workout in workouts.list_workout_entities(session):
        value = workouts.workout_response(workout).model_dump(mode="json")
        shared = {"version": CSV_VERSION, "workout_id": value["id"]}
        write_record(
            "workout",
            shared,
            {
                "workout_title": value["title"],
                "performed_on": value["performed_on"],
                "workout_status": value["status"],
                "workout_notes": value["notes"],
                **(value["readiness"] or {}),
            },
        )
        for entry in value["exercises"]:
            entry_fields = shared | {"workout_exercise_id": entry["id"]}
            equipment_id = entry["equipment_id"]
            equipment_values = {}
            if equipment_id is not None:
                if equipment_id not in equipment_cache:
                    device = session.get(Equipment, equipment_id)
                    equipment_cache[equipment_id] = equipment.equipment_response(device).model_dump(
                        mode="json"
                    )
                equipment_values = {
                    column: equipment_cache[equipment_id][name]
                    for column, name in EQUIPMENT_FIELDS.items()
                }
            write_record(
                "exercise",
                entry_fields,
                {
                    "exercise_id": entry["exercise_id"],
                    "exercise_name": entry["exercise_name"],
                    "original_name": entry["original_name"],
                    "exercise_notes": entry["notes"],
                    "loading_convention": entry["loading_convention"],
                    "execution": entry["execution"],
                    "equipment_id": equipment_id,
                    "exercise_discomfort": entry["discomfort"],
                    **equipment_values,
                },
            )
            for set_entry in entry["sets"]:
                write_record(
                    "set",
                    entry_fields,
                    {
                        "set_id": set_entry["id"],
                        "set_type": set_entry["set_type"],
                        "set_status": set_entry["status"],
                        "weight_kg": set_entry["weight_kg"],
                        "repetitions": set_entry["repetitions"],
                        "rir": half_step_text(set_entry["rir"]),
                        "muscular_failure": set_entry["muscular_failure"],
                        "set_notes": set_entry["notes"],
                    },
                )
    return output.getvalue()


@router.get(
    "/workouts.csv",
    response_class=Response,
    responses={200: {"content": {"text/csv": {"schema": {"type": "string"}}}}},
)
def export_workouts(session: DatabaseSession) -> Response:
    return Response(
        export_csv(session),
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="ast-workouts.csv"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post(
    "/workouts.csv",
    response_model=ImportResult,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"text/csv": {"schema": {"type": "string", "format": "binary"}}},
        },
    },
)
async def import_workouts(request: Request, session: DatabaseSession) -> ImportResult:
    media_type = request.headers.get("content-type", "").partition(";")[0].strip().lower()
    if media_type != "text/csv":
        raise HTTPException(415, "Send the CSV as text/csv.")
    content = bytearray()
    async for chunk in request.stream():
        if len(content) + len(chunk) > MAX_CSV_BYTES:
            raise HTTPException(413, "CSV files can be up to 20 MiB.")
        content.extend(chunk)
    return await run_in_threadpool(apply_import, session, bytes(content))
