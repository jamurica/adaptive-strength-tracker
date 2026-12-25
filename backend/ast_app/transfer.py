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
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from ast_app import body, catalog, equipment, workouts
from ast_app.database import get_session
from ast_app.domain import CIRCUMFERENCE_FIELDS
from ast_app.identity import CurrentUserId
from ast_app.models import BodyMeasurement, Equipment, Workout
from ast_app.schemas import BodyMeasurementInput, EquipmentInput, NameInput, WorkoutInput

router = APIRouter(prefix="/transfer", tags=["Data transfer"])
MAX_FILE_BYTES = 20 * 1024 * 1024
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

# AST body CSV v1: one row per body measurement, separate from the workout CSV. The measurement
# ID is the import identity, like the workout ID, and each date appears at most once.
BODY_CSV_VERSION = "1"
BODY_NUMBER_FIELDS = ("body_mass_kg", *CIRCUMFERENCE_FIELDS)
BODY_CSV_FIELDS = ("version", "measurement_id", "measured_on", *BODY_NUMBER_FIELDS, "notes")
CSV_REQUEST_BODY = {
    "requestBody": {
        "required": True,
        "content": {"text/csv": {"schema": {"type": "string", "format": "binary"}}},
    },
}
CSV_RESPONSE = {200: {"content": {"text/csv": {"schema": {"type": "string"}}}}}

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


@dataclass(slots=True)
class CsvMeasurement:
    id: str
    line: int
    payload: BodyMeasurementInput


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


def invalid_message(error: ValidationError) -> str:
    first = error.errors(include_input=False)[0]
    path = ".".join(str(part) for part in first["loc"])
    return f"{path} is invalid. {first['msg']}" if path else first["msg"]


def invalid_csv(line: int, error: Exception) -> HTTPException:
    message = invalid_message(error) if isinstance(error, ValidationError) else str(error)
    return HTTPException(status_code=422, detail=f"CSV line {line}. {message}")


def csv_reader(content: bytes) -> csv.DictReader:
    try:
        decoded = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise HTTPException(422, "CSV must be encoded as UTF-8.") from error
    return csv.DictReader(io.StringIO(decoded, newline=""), strict=True)


def parse_csv(content: bytes) -> list[CsvWorkout]:
    reader = csv_reader(content)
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


def parse_body_csv(content: bytes) -> list[CsvMeasurement]:
    reader = csv_reader(content)
    imported: list[CsvMeasurement] = []
    seen_ids: set[str] = set()
    seen_dates: set[date] = set()
    try:
        if tuple(reader.fieldnames or ()) != BODY_CSV_FIELDS:
            raise ValueError("Use the header from an AST body-measurement CSV v1 export.")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError("The number of fields does not match the header.")
            if row["version"] != BODY_CSV_VERSION:
                raise ValueError(f"Every row must have version {BODY_CSV_VERSION}.")
            measurement_id = required_uuid(row, "measurement_id")
            require_unique(measurement_id, seen_ids, "measurement_id")
            payload = BodyMeasurementInput.model_validate(
                {
                    "measured_on": row["measured_on"],
                    **{name: number_cell(row, name, float) for name in BODY_NUMBER_FIELDS},
                    "notes": text_cell(row, "notes"),
                }
            )
            if payload.measured_on in seen_dates:
                raise ValueError("measured_on appears more than once.")
            seen_dates.add(payload.measured_on)
            imported.append(CsvMeasurement(measurement_id, reader.line_num, payload))
    except (csv.Error, ValueError, TypeError) as error:
        raise invalid_csv(reader.line_num or 1, error) from error
    return imported


def apply_body_import(session: Session, content: bytes, user_id: str) -> ImportResult:
    """Add measurements with new IDs and skip existing ones. Any rejected row aborts the import."""
    parsed = parse_body_csv(content)
    created = skipped = 0
    with session.begin():
        for item in parsed:
            existing = session.get(BodyMeasurement, item.id)
            if existing is not None:
                if existing.user_id != user_id:
                    raise HTTPException(
                        409, "An imported body measurement identity is unavailable."
                    )
                skipped += 1
                continue
            same_date = session.scalar(
                select(BodyMeasurement.id).where(
                    BodyMeasurement.user_id == user_id,
                    BodyMeasurement.measured_on == item.payload.measured_on,
                )
            )
            if same_date is not None:
                # Neither row may silently replace the other: the user decides which to keep.
                raise HTTPException(
                    409,
                    f"CSV line {item.line}. Another body measurement already exists for "
                    f"{item.payload.measured_on.isoformat()}. Edit or delete it, or remove the row.",
                )
            measurement = BodyMeasurement(id=item.id, user_id=user_id)
            for name, value in item.payload.model_dump().items():
                setattr(measurement, name, value)
            session.add(measurement)
            created += 1
    return ImportResult(created=created, skipped=skipped)


def export_body_csv(session: Session, *, user_id: str) -> str:
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=BODY_CSV_FIELDS)
    writer.writeheader()
    # Oldest date first, so the file reads like a log.
    for measurement in reversed(body.list_measurement_entities(session, user_id=user_id)):
        writer.writerow(
            {
                "version": BODY_CSV_VERSION,
                "measurement_id": measurement.id,
                "measured_on": measurement.measured_on.isoformat(),
                **{name: getattr(measurement, name) for name in BODY_NUMBER_FIELDS},
                "notes": csv_cell(measurement.notes),
            }
        )
    return output.getvalue()


def resolve_reference(
    session: Session, reference: ExerciseReference, *, user_id: str
) -> tuple[str, str | None]:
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
                session, reference.equipment_input, user_id=user_id, equipment_id=equipment_id
            )
        elif existing.user_id != user_id:
            raise HTTPException(409, "An imported equipment identity is unavailable.")
    return exercise.id, equipment_id


def apply_import(session: Session, content: bytes, user_id: str) -> ImportResult:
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
                if existing.user_id != user_id:
                    raise HTTPException(409, "An imported workout identity is unavailable.")
                skipped += 1
                continue
            for entry, reference in zip(payload.exercises, item.references, strict=True):
                exercise_id, equipment_id = resolve_reference(session, reference, user_id=user_id)
                entry.exercise_id = UUID(exercise_id)
                entry.equipment_id = UUID(equipment_id) if equipment_id else None
            workouts.create_workout(
                session, payload, user_id=user_id, workout_id=item.id, preserve_child_ids=True
            )
            created += 1
    return ImportResult(created=created, skipped=skipped)


def export_csv(session: Session, *, user_id: str) -> str:
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=CSV_FIELDS)
    writer.writeheader()
    equipment_cache: dict[str, dict[str, Any] | None] = {}

    def write_record(record: str, shared: dict[str, str], values: dict[str, Any]) -> None:
        writer.writerow(
            {
                name: csv_cell(value)
                for name, value in (shared | values | {"record": record}).items()
            }
        )

    for workout in workouts.list_workout_entities(session, user_id=user_id):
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
                    device = equipment.find_equipment(session, equipment_id, user_id=user_id)
                    equipment_cache[equipment_id] = (
                        equipment.equipment_response(device).model_dump(mode="json")
                        if device is not None
                        else None
                    )
                device_values = equipment_cache[equipment_id]
                if device_values is None:
                    # Another owner's equipment: the row keeps the sets and omits the reference.
                    equipment_id = None
                else:
                    equipment_values = {
                        column: device_values[name] for column, name in EQUIPMENT_FIELDS.items()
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


def csv_attachment(content: str, filename: str) -> Response:
    return Response(
        content,
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


async def read_file_body(request: Request, media_type: str, wrong_type: str) -> bytes:
    if request.headers.get("content-type", "").partition(";")[0].strip().lower() != media_type:
        raise HTTPException(415, wrong_type)
    content = bytearray()
    async for chunk in request.stream():
        if len(content) + len(chunk) > MAX_FILE_BYTES:
            raise HTTPException(413, "Files can be up to 20 MiB.")
        content.extend(chunk)
    return bytes(content)


async def read_csv_body(request: Request) -> bytes:
    return await read_file_body(request, "text/csv", "Send the CSV as text/csv.")


@router.get("/workouts.csv", response_class=Response, responses=CSV_RESPONSE)
def export_workouts(session: DatabaseSession, user_id: CurrentUserId) -> Response:
    return csv_attachment(export_csv(session, user_id=user_id), "ast-workouts.csv")


@router.post("/workouts.csv", response_model=ImportResult, openapi_extra=CSV_REQUEST_BODY)
async def import_workouts(
    request: Request, session: DatabaseSession, user_id: CurrentUserId
) -> ImportResult:
    content = await read_csv_body(request)
    return await run_in_threadpool(apply_import, session, content, user_id)


@router.get("/body-measurements.csv", response_class=Response, responses=CSV_RESPONSE)
def export_body_measurements(session: DatabaseSession, user_id: CurrentUserId) -> Response:
    """AST body-measurement CSV v1, oldest date first."""
    return csv_attachment(export_body_csv(session, user_id=user_id), "ast-body-measurements.csv")


@router.post("/body-measurements.csv", response_model=ImportResult, openapi_extra=CSV_REQUEST_BODY)
async def import_body_measurements(
    request: Request, session: DatabaseSession, user_id: CurrentUserId
) -> ImportResult:
    """Import AST body-measurement CSV v1. Existing measurement IDs are skipped."""
    content = await read_csv_body(request)
    return await run_in_threadpool(apply_body_import, session, content, user_id)
