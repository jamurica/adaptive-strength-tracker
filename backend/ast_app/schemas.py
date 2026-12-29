import re
from datetime import date
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import (
    AfterValidator,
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
    MAX_BODY_MASS_KG,
    MAX_CIRCUMFERENCE_CM,
    MAX_RATING,
    MAX_SLEEP_HOURS,
    MIN_RATING,
    EquipmentType,
    Execution,
    LoadingConvention,
    Mechanics,
    MuscleGroup,
    MuscleRole,
    MuscleView,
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


def validate_half_step(value: float) -> float:
    # Pydantic's multiple_of tolerates rounding error; this matches the database CHECK exactly.
    if not (value * 2).is_integer():
        raise ValueError("RIR must be a whole number or end in .5.")
    return value


Rir = Annotated[
    float,
    Field(strict=True, ge=0, le=10, allow_inf_nan=False, json_schema_extra={"multipleOf": 0.5}),
    AfterValidator(validate_half_step),
]
ScaleRating = Annotated[int, Field(strict=True, ge=MIN_RATING, le=MAX_RATING)]
DiscomfortRating = Annotated[int, Field(strict=True, ge=0, le=5)]
Revision = Annotated[int, Field(strict=True, ge=1, le=2_147_483_647)]
MuscleSlug = Annotated[str, StringConstraints(pattern=r"^[a-z]+(?:_[a-z]+)*$", max_length=64)]
MuscleWeight = Annotated[float, Field(strict=True, gt=0, le=1, allow_inf_nan=False)]
BodyMassKg = Annotated[float, Field(strict=True, gt=0, le=MAX_BODY_MASS_KG, allow_inf_nan=False)]
CircumferenceCm = Annotated[
    float, Field(strict=True, gt=0, le=MAX_CIRCUMFERENCE_CM, allow_inf_nan=False)
]


class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)


class NameInput(APIModel):
    name: Name

    @field_validator("name")
    @classmethod
    def searchable_name(cls, value: str) -> str:
        return validate_searchable_name(value)


class MuscleRead(APIModel):
    slug: str
    name: str
    group: MuscleGroup
    view: MuscleView


class MuscleAssignmentInput(APIModel):
    """A vocabulary muscle with a heuristic volume-accounting weight (default 1.0 or 0.5)."""

    muscle: MuscleSlug
    role: MuscleRole
    weight: MuscleWeight | None = None


class MuscleAssignmentRead(APIModel):
    muscle: str
    name: str
    group: MuscleGroup
    role: MuscleRole
    weight: float


class UnmappedMuscleLabelRef(APIModel):
    label: str
    role: MuscleRole


class UnmappedMuscleLabel(UnmappedMuscleLabelRef):
    reason: Literal["ambiguous", "unrecognized", "duplicate"]


def validate_distinct_muscles(assignments: list[MuscleAssignmentInput]) -> None:
    slugs = [assignment.muscle for assignment in assignments]
    if len(set(slugs)) != len(slugs):
        raise ValueError("Assign each muscle once, as either primary or secondary.")


class ExerciseMetadata(APIModel):
    canonical_name: Name
    category: Name = "Unknown"
    movement_pattern: Name = "Unknown"
    equipment_type: EquipmentType = EquipmentType.UNKNOWN
    mechanics: Mechanics = Mechanics.UNKNOWN
    execution: Execution = Execution.UNKNOWN
    loading_convention: LoadingConvention = LoadingConvention.UNKNOWN
    description: Note | None = None

    @field_validator("canonical_name")
    @classmethod
    def searchable_name(cls, value: str) -> str:
        return validate_searchable_name(value)


class ExerciseInput(ExerciseMetadata):
    muscles: list[MuscleAssignmentInput] = Field(default_factory=list)

    @model_validator(mode="after")
    def distinct_muscles(self) -> Self:
        validate_distinct_muscles(self.muscles)
        return self


class ExerciseMusclesUpdate(APIModel):
    """Replace muscle assignments. Omit unmapped labels to keep them; list a subset to keep."""

    muscles: list[MuscleAssignmentInput]
    unmapped_muscle_labels: list[UnmappedMuscleLabelRef] | None = None

    @model_validator(mode="after")
    def distinct_muscles(self) -> Self:
        validate_distinct_muscles(self.muscles)
        return self


class AliasRead(APIModel):
    id: UUID
    name: Name


class ExerciseRead(ExerciseMetadata):
    id: UUID
    aliases: list[AliasRead]
    status: Literal["active", "pending"]
    source: Name
    muscles: list[MuscleAssignmentRead]
    unmapped_muscle_labels: list[UnmappedMuscleLabel]


class ExerciseListRead(ExerciseRead):
    # Both are for the order of the lists: whether the owner has logged it, and whether it came with
    # a later version of the starter catalog.
    logged: bool
    added_later: bool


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


class EquipmentUse(APIModel):
    equipment_id: UUID
    last_used_on: date


class EquipmentSuggestion(APIModel):
    """What was used for an exercise at a gym, and which of it can be filled in without asking."""

    exercise_id: UUID
    gym_id: UUID
    equipment_id: UUID | None
    # Everything used there, the last used first.
    used: list[EquipmentUse]


class ComparisonGroupEntries(APIModel):
    """The entries of one comparison group in completed workouts."""

    exercise_id: UUID
    equipment_id: UUID | None
    loading_convention: LoadingConvention
    execution: Execution
    entries: int
    last_used_on: date


class EquipmentHistoryRead(APIModel):
    groups: list[ComparisonGroupEntries]
    suggestions: list[EquipmentSuggestion]


class ReadinessInput(APIModel):
    sleep_hours: Annotated[float, Field(strict=True, ge=0, le=MAX_SLEEP_HOURS)] | None = None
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
    discomfort: DiscomfortRating | None = None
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


class TrainingLogRead(APIModel):
    id: UUID


class WorkoutCreate(WorkoutInput):
    """A new workout. With ``id``, the client chose the identities, also of exercises and sets."""

    id: UUID | None = None


class WorkoutUpdate(WorkoutInput):
    revision: Revision
    # Identities that the workout does not have yet become new exercises and sets.
    new_ids: StrictBool = False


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


class ExerciseDiscomfort(APIModel):
    exercise_name: Name
    discomfort: DiscomfortRating


class WorkoutSummary(APIModel):
    id: UUID
    title: Name
    performed_on: CalendarDate
    status: WorkoutStatus
    exercise_count: int
    set_count: int
    # Exercises with recorded discomfort, in workout order. Unrecorded values are omitted.
    discomfort: list[ExerciseDiscomfort] = Field(default_factory=list)


class WeeklyActivity(APIModel):
    week_start: CalendarDate
    workouts: int
    # Cardio is no workout. It stands beside them.
    cardio: int
    cardio_duration_s: int
    cardio_distance_m: int


class Dashboard(APIModel):
    completed_workouts: int
    draft_workouts: int
    logged_sets: int
    recent_workouts: list[WorkoutSummary]
    weekly_activity: list[WeeklyActivity]


class BodyMeasurementInput(APIModel):
    measured_on: CalendarDate
    body_mass_kg: BodyMassKg | None = None
    neck_cm: CircumferenceCm | None = None
    chest_cm: CircumferenceCm | None = None
    waist_cm: CircumferenceCm | None = None
    hips_cm: CircumferenceCm | None = None
    arm_cm: CircumferenceCm | None = None
    thigh_cm: CircumferenceCm | None = None
    calf_cm: CircumferenceCm | None = None
    notes: Note | None = None

    @model_validator(mode="after")
    def records_a_value(self) -> Self:
        values = self.model_dump(exclude={"measured_on", "notes"})
        if all(value is None for value in values.values()):
            raise ValueError("Record body mass or at least one circumference.")
        return self


class BodyMeasurementRead(BodyMeasurementInput):
    id: UUID
    created_at: AwareDatetime
    updated_at: AwareDatetime
