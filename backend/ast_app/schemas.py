import re
from datetime import date
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StrictBool,
    StringConstraints,
    field_validator,
    model_validator,
)

from ast_app.domain import (
    EquipmentType,
    Execution,
    LoadingConvention,
    Mechanics,
    RequestStatus,
    SetStatus,
    SetType,
    WorkoutStatus,
    normalize_name,
)

NAME_MAX_LENGTH = 120
NOTE_MAX_LENGTH = 4000


def validate_searchable_name(value: str) -> str:
    if not normalize_name(value):
        raise ValueError("A name must contain a letter or number.")
    return value


def validate_calendar_date(value: object) -> object:
    if type(value) is date or (
        isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)
    ):
        return value
    raise ValueError("Use a calendar date in YYYY-MM-DD format.")


Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=NAME_MAX_LENGTH)
]
OriginalName = Annotated[str, StringConstraints(min_length=1, max_length=NAME_MAX_LENGTH)]
Note = Annotated[str, StringConstraints(max_length=NOTE_MAX_LENGTH)]
CalendarDate = Annotated[date, BeforeValidator(validate_calendar_date)]
LoadKg = Annotated[float, Field(strict=True, ge=0, allow_inf_nan=False)]
PositiveNumber = Annotated[float, Field(strict=True, gt=0, allow_inf_nan=False)]
Repetitions = Annotated[int, Field(strict=True, ge=0, le=2_147_483_647)]
Rir = Annotated[int, Field(strict=True, ge=0, le=10)]
ScaleRating = Annotated[int, Field(strict=True, ge=1, le=5)]
DiscomfortRating = Annotated[int, Field(strict=True, ge=0, le=5)]
Revision = Annotated[int, Field(strict=True, ge=1, le=2_147_483_647)]


class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)


class NameInput(APIModel):
    name: Name

    @field_validator("name")
    @classmethod
    def searchable_name(cls, value: str) -> str:
        return validate_searchable_name(value)


class ExerciseInput(APIModel):
    canonical_name: Name
    category: Name = "Unknown"
    movement_pattern: Name = "Unknown"
    primary_muscles: list[Name] = Field(default_factory=list)
    secondary_muscles: list[Name] = Field(default_factory=list)
    equipment_type: EquipmentType = EquipmentType.UNKNOWN
    mechanics: Mechanics = Mechanics.UNKNOWN
    execution: Execution = Execution.UNKNOWN
    loading_convention: LoadingConvention = LoadingConvention.UNKNOWN
    description: Note | None = None

    @field_validator("canonical_name")
    @classmethod
    def searchable_name(cls, value: str) -> str:
        return validate_searchable_name(value)

    @model_validator(mode="after")
    def distinct_muscle_names(self) -> Self:
        names = [
            validate_searchable_name(name)
            for name in (*self.primary_muscles, *self.secondary_muscles)
        ]
        if len(set(map(normalize_name, names))) != len(names):
            raise ValueError("Use each muscle name once across the primary and secondary lists.")
        return self


class AliasRead(APIModel):
    id: UUID
    name: Name


class ExerciseRead(ExerciseInput):
    id: UUID
    aliases: list[AliasRead]
    status: Literal["active", "pending"]
    source: Name


class ExerciseRequestRead(APIModel):
    id: UUID
    exercise_id: UUID
    original_name: OriginalName
    status: RequestStatus
    resolved_exercise_id: UUID | None
    created_at: AwareDatetime
    resolved_at: AwareDatetime | None


class ExerciseMergeInput(APIModel):
    target_id: UUID


class EquipmentInput(APIModel):
    name: Name
    gym_name: Name | None = None
    manufacturer: Name | None = None
    model: Name | None = None
    equipment_type: EquipmentType = EquipmentType.UNKNOWN
    mechanical_ratio: PositiveNumber | None = None
    load_increment_kg: PositiveNumber | None = None
    available_loads_kg: list[LoadKg] = Field(default_factory=list)
    loading_convention: LoadingConvention = LoadingConvention.UNKNOWN
    execution: Execution = Execution.UNKNOWN

    @field_validator("name", "gym_name")
    @classmethod
    def searchable_name(cls, value: str | None) -> str | None:
        return validate_searchable_name(value) if value is not None else None

    @field_validator("available_loads_kg")
    @classmethod
    def ordered_distinct_loads(cls, loads: list[float]) -> list[float]:
        if len(set(loads)) != len(loads):
            raise ValueError("Available loads must be distinct.")
        return sorted(loads)


class EquipmentRead(EquipmentInput):
    id: UUID
    gym_id: UUID | None


class ReadinessInput(APIModel):
    sleep_hours: Annotated[float, Field(strict=True, ge=0, le=24)] | None = None
    energy: ScaleRating | None = None
    mood: ScaleRating | None = None
    soreness: ScaleRating | None = None
    discomfort: DiscomfortRating | None = None


class WorkoutSetInput(APIModel):
    id: UUID | None = None
    set_type: SetType
    status: SetStatus
    weight_kg: LoadKg | None = None
    repetitions: Repetitions
    rir: Rir | None = None
    muscular_failure: StrictBool | None = None
    notes: Note | None = None

    @model_validator(mode="after")
    def completed_repetitions(self) -> Self:
        if self.status == SetStatus.COMPLETED and self.repetitions == 0:
            raise ValueError("A completed set needs at least one repetition.")
        return self


class WorkoutExerciseInput(APIModel):
    id: UUID | None = None
    exercise_id: UUID
    equipment_id: UUID | None = None
    original_name: OriginalName | None = None
    loading_convention: LoadingConvention
    execution: Execution
    notes: Note | None = None
    sets: list[WorkoutSetInput] = Field(default_factory=list)

    @model_validator(mode="after")
    def weights_match_loading_convention(self) -> Self:
        for workout_set in self.sets:
            if self.loading_convention == LoadingConvention.BODYWEIGHT:
                if workout_set.weight_kg is not None:
                    raise ValueError("Pure bodyweight sets require a blank weight.")
            elif (
                self.loading_convention != LoadingConvention.UNKNOWN
                and workout_set.status != SetStatus.PLANNED
                and workout_set.weight_kg is None
            ):
                raise ValueError("Record the weight used for every attempted loaded set.")
        return self


class WorkoutInput(APIModel):
    title: Name
    performed_on: CalendarDate
    status: WorkoutStatus = WorkoutStatus.DRAFT
    notes: Note | None = None
    readiness: ReadinessInput | None = None
    exercises: list[WorkoutExerciseInput] = Field(default_factory=list)

    @model_validator(mode="after")
    def valid_workout_completion(self) -> Self:
        if self.status == WorkoutStatus.COMPLETED and all(
            workout_set.status == SetStatus.PLANNED
            for entry in self.exercises
            for workout_set in entry.sets
        ):
            raise ValueError(
                "Add at least one completed or failed set before finishing the workout."
            )
        return self


class WorkoutUpdate(WorkoutInput):
    revision: Revision


class WorkoutCopyInput(APIModel):
    performed_on: CalendarDate


class WorkoutSetRead(WorkoutSetInput):
    id: UUID


class WorkoutExerciseRead(WorkoutExerciseInput):
    id: UUID
    original_name: OriginalName
    exercise_name: Name
    equipment_name: Name | None
    sets: list[WorkoutSetRead]


class WorkoutRead(WorkoutInput):
    id: UUID
    revision: Revision
    created_at: AwareDatetime
    updated_at: AwareDatetime
    exercises: list[WorkoutExerciseRead]


class WorkoutSummary(APIModel):
    id: UUID
    title: Name
    performed_on: CalendarDate
    status: WorkoutStatus
    exercise_count: int
    set_count: int


class WeeklyActivity(APIModel):
    week_start: CalendarDate
    workouts: int


class Dashboard(APIModel):
    completed_workouts: int
    draft_workouts: int
    logged_sets: int
    recent_workouts: list[WorkoutSummary]
    weekly_activity: list[WeeklyActivity]
