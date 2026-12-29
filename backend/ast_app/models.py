from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, date, datetime
from enum import StrEnum
from typing import Annotated
from uuid import uuid4

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from ast_app.analytics import NO_TARGET, Action, Decision, RangeSource, Result
from ast_app.domain import (
    CIRCUMFERENCE_FIELDS,
    MAX_BODY_MASS_KG,
    MAX_CARDIO_METRES,
    MAX_CARDIO_SECONDS,
    MAX_CIRCUMFERENCE_CM,
    CardioKind,
    EquipmentType,
    Execution,
    ExerciseStatus,
    GoalRecordStatus,
    LoadingConvention,
    Mechanics,
    MuscleGroup,
    MuscleRole,
    MuscleView,
    PlanMuscle,
    ProfileName,
    ProposalStatus,
    RecommendationStatus,
    RequestStatus,
    SetStatus,
    SetType,
    WorkoutStatus,
)
from ast_app.forecasting import GoalType

LOCAL_USER_ID = "00000000-0000-4000-8000-000000000001"
# RIR is 0–10 in 0.5 steps. CAST comparison rejects other fractions on SQLite and PostgreSQL.
RIR_CHECK = "rir BETWEEN 0 AND 10 AND rir * 2 = CAST(rir * 2 AS INTEGER)"
TARGET_RIR_CHECK = (
    "target_rir BETWEEN 0 AND 10 AND target_rir * 2 = CAST(target_rir * 2 AS INTEGER)"
)
# Repetition ranges of the progression rules (ProgressionConfig.max_repetitions).
REP_RANGE_CHECK = "{low} >= 1 AND {low} < {high} AND {high} <= 20"
SAVED_ACTIONS = tuple(action for action in Action if action not in NO_TARGET)


def new_id() -> str:
    return str(uuid4())


def utc_now() -> datetime:
    return datetime.now(UTC)


class UTCDateTime(TypeDecorator[datetime]):
    impl = DateTime(timezone=True)
    cache_ok = True

    def process_result_value(self, value: datetime | None, _dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


Identifier = Annotated[str, mapped_column(String(36), primary_key=True, default=new_id)]
Name = Annotated[str, mapped_column(String(120))]
NormalizedName = Annotated[str, mapped_column(String(512))]
Choice = Annotated[str, mapped_column(String(32))]


class Base(DeclarativeBase):
    pass


class CreatedAt:
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now)


def choice_constraint(
    column: str, values: type[StrEnum] | Iterable[StrEnum], *, name: str
) -> CheckConstraint:
    options = ", ".join(f"'{value.value}'" for value in values)
    return CheckConstraint(f"{column} IN ({options})", name=name)


class User(CreatedAt, Base):
    __tablename__ = "users"

    id: Mapped[Identifier]


class UserSettings(CreatedAt, Base):
    """The owner's own settings (DECISIONS 084).

    A null value is not set: the environment variable applies, or the default (``user_settings.py``).
    """

    __tablename__ = "user_settings"
    __table_args__ = (
        CheckConstraint(
            "(muscle_map_moderate_from IS NULL) = (muscle_map_high_above IS NULL)",
            name="ck_user_settings_map_pair",
        ),
        CheckConstraint(
            "muscle_map_moderate_from > 0 AND muscle_map_moderate_from <= muscle_map_high_above "
            "AND muscle_map_high_above <= 1000",
            name="ck_user_settings_map_limits",
        ),
        CheckConstraint(
            "body_mass_max_age_days BETWEEN 0 AND 365", name="ck_user_settings_body_mass_age"
        ),
        CheckConstraint("default_exercises BETWEEN 1 AND 10", name="ck_user_settings_exercises"),
        CheckConstraint("default_sets BETWEEN 1 AND 6", name="ck_user_settings_sets"),
        CheckConstraint(
            "lighter_load_percent BETWEEN 50 AND 95", name="ck_user_settings_lighter_load"
        ),
        CheckConstraint(
            "lighter_sets_percent BETWEEN 30 AND 80", name="ck_user_settings_lighter_sets"
        ),
        choice_constraint("training_profile", ProfileName, name="ck_user_settings_profile"),
    )

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    muscle_map_moderate_from: Mapped[float | None]
    muscle_map_high_above: Mapped[float | None]
    body_mass_max_age_days: Mapped[int | None]
    default_exercises: Mapped[int | None]
    default_sets: Mapped[int | None]
    # What is left of the ordinary load and number of sets in a lighter week (DECISIONS 105).
    lighter_load_percent: Mapped[int | None]
    lighter_sets_percent: Mapped[int | None]
    # Its values stand between the ones above and the installation (``planning/profiles.py``).
    training_profile: Mapped[str | None] = mapped_column(String(32))
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now, onupdate=utc_now)


class Exercise(CreatedAt, Base):
    __tablename__ = "exercises"
    __table_args__ = (
        choice_constraint("status", ExerciseStatus, name="ck_exercises_status"),
        choice_constraint("equipment_type", EquipmentType, name="ck_exercises_equipment_type"),
        choice_constraint("mechanics", Mechanics, name="ck_exercises_mechanics"),
        choice_constraint("execution", Execution, name="ck_exercises_execution"),
        choice_constraint(
            "loading_convention", LoadingConvention, name="ck_exercises_loading_convention"
        ),
        CheckConstraint(
            "(status = 'merged') = (merged_into_id IS NOT NULL)",
            name="ck_exercises_merge_status",
        ),
        CheckConstraint("id != merged_into_id", name="ck_exercises_distinct_merge"),
    )

    id: Mapped[Identifier]
    canonical_name: Mapped[Name]
    category: Mapped[Name]
    movement_pattern: Mapped[Name]
    # V0.1 muscle labels that migration 0002 could not map unambiguously, kept for review:
    # [{"label": str, "role": "primary" | "secondary", "position": int,
    #   "reason": "unrecognized" | "ambiguous" | "duplicate"}]
    unmapped_muscle_labels: Mapped[list[dict]] = mapped_column(
        JSON, default=list, server_default=text("'[]'")
    )
    equipment_type: Mapped[Choice]
    mechanics: Mapped[Choice]
    execution: Mapped[Choice]
    loading_convention: Mapped[Choice]
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[Choice]
    source: Mapped[Name]
    merged_into_id: Mapped[str | None] = mapped_column(ForeignKey("exercises.id"))

    aliases: Mapped[list[ExerciseAlias]] = relationship(
        back_populates="exercise", cascade="all, delete-orphan", order_by="ExerciseAlias.name"
    )
    muscle_assignments: Mapped[list[ExerciseMuscle]] = relationship(
        back_populates="exercise",
        cascade="all, delete-orphan",
        order_by="[ExerciseMuscle.role, ExerciseMuscle.position]",
        passive_deletes=True,
    )


class Muscle(Base):
    """Controlled muscle vocabulary. Rows are reference data owned by migrations."""

    __tablename__ = "muscles"
    __table_args__ = (
        choice_constraint("muscle_group", MuscleGroup, name="ck_muscles_group"),
        choice_constraint("view", MuscleView, name="ck_muscles_view"),
    )

    id: Mapped[Identifier]
    slug: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[Name]
    muscle_group: Mapped[Choice]
    view: Mapped[Choice]
    position: Mapped[int]


class ExerciseMuscle(Base):
    """Exercise–muscle matrix with heuristic volume-accounting weights (not EMG)."""

    __tablename__ = "exercise_muscles"
    __table_args__ = (
        choice_constraint("role", MuscleRole, name="ck_exercise_muscles_role"),
        CheckConstraint("weight > 0 AND weight <= 1", name="ck_exercise_muscles_weight"),
        CheckConstraint("position >= 0", name="ck_exercise_muscles_position"),
    )

    exercise_id: Mapped[str] = mapped_column(
        ForeignKey("exercises.id", ondelete="CASCADE"), primary_key=True
    )
    muscle_id: Mapped[str] = mapped_column(ForeignKey("muscles.id"), primary_key=True, index=True)
    role: Mapped[Choice]
    weight: Mapped[float]
    position: Mapped[int]
    # V0.1 label text this row was migrated from; null when assigned from the vocabulary.
    source_label: Mapped[Name | None]

    exercise: Mapped[Exercise] = relationship(back_populates="muscle_assignments")
    muscle: Mapped[Muscle] = relationship(lazy="joined")


class ExerciseAlias(Base):
    __tablename__ = "exercise_aliases"
    __table_args__ = (
        Index(
            "uq_exercise_aliases_one_canonical",
            "exercise_id",
            unique=True,
            sqlite_where=text("is_canonical = 1"),
            postgresql_where=text("is_canonical = true"),
        ),
    )

    id: Mapped[Identifier]
    exercise_id: Mapped[str] = mapped_column(ForeignKey("exercises.id"), index=True)
    name: Mapped[Name]
    normalized_name: Mapped[NormalizedName] = mapped_column(unique=True)
    is_canonical: Mapped[bool]

    exercise: Mapped[Exercise] = relationship(back_populates="aliases")


class UserExerciseAlias(CreatedAt, Base):
    """A name the owner confirmed for an exercise in a notebook import (DECISIONS 056).

    Personal, unlike ``exercise_aliases``: it changes no other owner's matching and takes
    precedence over the shared catalog for its owner.
    """

    __tablename__ = "user_exercise_aliases"
    __table_args__ = (
        UniqueConstraint("user_id", "normalized_name", name="uq_user_exercise_aliases_owner_name"),
    )

    id: Mapped[Identifier]
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    exercise_id: Mapped[str] = mapped_column(ForeignKey("exercises.id"), index=True)
    name: Mapped[Name]
    normalized_name: Mapped[NormalizedName]
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now, onupdate=utc_now)


class ExerciseRequest(CreatedAt, Base):
    __tablename__ = "exercise_requests"
    __table_args__ = (
        choice_constraint("status", RequestStatus, name="ck_exercise_requests_status"),
    )

    id: Mapped[Identifier]
    exercise_id: Mapped[str] = mapped_column(ForeignKey("exercises.id"), unique=True)
    original_name: Mapped[Name]
    status: Mapped[Choice]
    resolved_exercise_id: Mapped[str | None] = mapped_column(ForeignKey("exercises.id"))
    resolved_at: Mapped[datetime | None] = mapped_column(UTCDateTime())


class Gym(CreatedAt, Base):
    __tablename__ = "gyms"
    __table_args__ = (UniqueConstraint("user_id", "normalized_name", name="uq_gyms_owner_name"),)

    id: Mapped[Identifier]
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    name: Mapped[Name]
    normalized_name: Mapped[NormalizedName]


class Equipment(CreatedAt, Base):
    __tablename__ = "equipment"
    __table_args__ = (
        UniqueConstraint("user_id", "gym_id", "normalized_name", name="uq_equipment_gym_name"),
        Index(
            "uq_equipment_ungrouped_name",
            "user_id",
            "normalized_name",
            unique=True,
            sqlite_where=text("gym_id IS NULL"),
            postgresql_where=text("gym_id IS NULL"),
        ),
        choice_constraint("equipment_type", EquipmentType, name="ck_equipment_type"),
        choice_constraint("execution", Execution, name="ck_equipment_execution"),
        choice_constraint(
            "loading_convention", LoadingConvention, name="ck_equipment_loading_convention"
        ),
        CheckConstraint("mechanical_ratio > 0", name="ck_equipment_positive_ratio"),
        CheckConstraint("load_increment_kg > 0", name="ck_equipment_positive_increment"),
    )

    id: Mapped[Identifier]
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    gym_id: Mapped[str | None] = mapped_column(ForeignKey("gyms.id"))
    name: Mapped[Name]
    normalized_name: Mapped[NormalizedName]
    manufacturer: Mapped[Name | None]
    model: Mapped[Name | None]
    equipment_type: Mapped[Choice]
    mechanical_ratio: Mapped[float | None]
    load_increment_kg: Mapped[float | None]
    available_loads_kg: Mapped[list[float]] = mapped_column(JSON)
    loading_convention: Mapped[Choice]
    execution: Mapped[Choice]

    gym: Mapped[Gym | None] = relationship()

    @property
    def gym_name(self) -> str | None:
        return self.gym.name if self.gym is not None else None


class Workout(CreatedAt, Base):
    __tablename__ = "workouts"
    __table_args__ = (
        Index("ix_workouts_owner_date", "user_id", "performed_on"),
        choice_constraint("status", WorkoutStatus, name="ck_workouts_status"),
        CheckConstraint("revision >= 1", name="ck_workouts_revision"),
    )

    id: Mapped[Identifier]
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    title: Mapped[Name]
    performed_on: Mapped[date]
    status: Mapped[Choice]
    notes: Mapped[str | None] = mapped_column(Text)
    revision: Mapped[int] = mapped_column()
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now, onupdate=utc_now)

    __mapper_args__ = {"version_id_col": revision}

    exercises: Mapped[list[WorkoutExercise]] = relationship(
        back_populates="workout",
        cascade="all, delete-orphan",
        order_by="WorkoutExercise.position",
        passive_deletes=True,
    )
    readiness: Mapped[ReadinessLog | None] = relationship(
        back_populates="workout", cascade="all, delete-orphan", passive_deletes=True
    )


class WorkoutExercise(Base):
    __tablename__ = "workout_exercises"
    __table_args__ = (
        UniqueConstraint("workout_id", "position", name="uq_workout_exercises_order"),
        CheckConstraint("position >= 0", name="ck_workout_exercises_position"),
        choice_constraint("execution", Execution, name="ck_workout_exercises_execution"),
        choice_constraint(
            "loading_convention", LoadingConvention, name="ck_workout_exercises_loading_convention"
        ),
        CheckConstraint("discomfort BETWEEN 0 AND 5", name="ck_workout_exercises_discomfort"),
    )

    id: Mapped[Identifier]
    workout_id: Mapped[str] = mapped_column(ForeignKey("workouts.id", ondelete="CASCADE"))
    exercise_id: Mapped[str] = mapped_column(ForeignKey("exercises.id"), index=True)
    equipment_id: Mapped[str | None] = mapped_column(ForeignKey("equipment.id"), index=True)
    position: Mapped[int]
    original_name: Mapped[Name]
    loading_convention: Mapped[Choice]
    execution: Mapped[Choice]
    notes: Mapped[str | None] = mapped_column(Text)
    # Pain or discomfort for this exercise, 0–5. Null means not recorded, never zero.
    discomfort: Mapped[int | None]

    workout: Mapped[Workout] = relationship(back_populates="exercises")
    exercise: Mapped[Exercise] = relationship()
    equipment: Mapped[Equipment | None] = relationship()
    sets: Mapped[list[WorkoutSet]] = relationship(
        back_populates="workout_exercise",
        cascade="all, delete-orphan",
        order_by="WorkoutSet.position",
        passive_deletes=True,
    )

    @property
    def exercise_name(self) -> str:
        return self.exercise.canonical_name

    @property
    def equipment_name(self) -> str | None:
        return self.equipment.name if self.equipment is not None else None


class WorkoutSet(Base):
    __tablename__ = "workout_sets"
    __table_args__ = (
        UniqueConstraint("workout_exercise_id", "position", name="uq_workout_sets_order"),
        CheckConstraint("position >= 0", name="ck_workout_sets_position"),
        CheckConstraint("weight_kg >= 0", name="ck_workout_sets_weight"),
        CheckConstraint("repetitions >= 0", name="ck_workout_sets_repetitions"),
        CheckConstraint(RIR_CHECK, name="ck_workout_sets_rir"),
        CheckConstraint(
            "status != 'completed' OR repetitions > 0", name="ck_workout_sets_completed_reps"
        ),
        choice_constraint("set_type", SetType, name="ck_workout_sets_type"),
        choice_constraint("status", SetStatus, name="ck_workout_sets_status"),
    )

    id: Mapped[Identifier]
    workout_exercise_id: Mapped[str] = mapped_column(
        ForeignKey("workout_exercises.id", ondelete="CASCADE")
    )
    position: Mapped[int]
    set_type: Mapped[Choice]
    status: Mapped[Choice]
    weight_kg: Mapped[float | None]
    repetitions: Mapped[int]
    # Repetitions in reserve in 0.5 steps. Null means not estimated, never zero.
    rir: Mapped[float | None]
    muscular_failure: Mapped[bool | None]
    notes: Mapped[str | None] = mapped_column(Text)

    workout_exercise: Mapped[WorkoutExercise] = relationship(back_populates="sets")


class ReadinessLog(Base):
    __tablename__ = "readiness_logs"
    __table_args__ = (
        CheckConstraint("sleep_hours BETWEEN 0 AND 24", name="ck_readiness_sleep"),
        CheckConstraint("energy BETWEEN 1 AND 5", name="ck_readiness_energy"),
        CheckConstraint("mood BETWEEN 1 AND 5", name="ck_readiness_mood"),
        CheckConstraint("soreness BETWEEN 1 AND 5", name="ck_readiness_soreness"),
        CheckConstraint("discomfort BETWEEN 0 AND 5", name="ck_readiness_discomfort"),
    )

    workout_id: Mapped[str] = mapped_column(
        ForeignKey("workouts.id", ondelete="CASCADE"), primary_key=True
    )
    sleep_hours: Mapped[float | None]
    energy: Mapped[int | None]
    mood: Mapped[int | None]
    soreness: Mapped[int | None]
    discomfort: Mapped[int | None]

    workout: Mapped[Workout] = relationship(back_populates="readiness")


def _measurement_checks() -> tuple[CheckConstraint, ...]:
    ranges = [
        CheckConstraint(
            f"body_mass_kg > 0 AND body_mass_kg <= {MAX_BODY_MASS_KG}",
            name="ck_body_measurements_mass",
        )
    ]
    ranges += [
        CheckConstraint(
            f"{field} > 0 AND {field} <= {MAX_CIRCUMFERENCE_CM}",
            name=f"ck_body_measurements_{field}",
        )
        for field in CIRCUMFERENCE_FIELDS
    ]
    recorded = " OR ".join(
        f"{field} IS NOT NULL" for field in ("body_mass_kg", *CIRCUMFERENCE_FIELDS)
    )
    ranges.append(CheckConstraint(recorded, name="ck_body_measurements_any_value"))
    return tuple(ranges)


class BodyMeasurement(CreatedAt, Base):
    """Dated body mass in kg and optional circumferences in cm, one row per owner and day."""

    __tablename__ = "body_measurements"
    __table_args__ = (
        UniqueConstraint("user_id", "measured_on", name="uq_body_measurements_owner_date"),
        *_measurement_checks(),
    )

    id: Mapped[Identifier]
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    measured_on: Mapped[date]
    body_mass_kg: Mapped[float | None]
    neck_cm: Mapped[float | None]
    chest_cm: Mapped[float | None]
    waist_cm: Mapped[float | None]
    hips_cm: Mapped[float | None]
    arm_cm: Mapped[float | None]
    thigh_cm: Mapped[float | None]
    calf_cm: Mapped[float | None]
    notes: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now, onupdate=utc_now)


class CardioEntry(CreatedAt, Base):
    """Swimming, running, cycling and the like: a time, a distance or both (DECISIONS 118).

    It is no workout, and nothing of the strength side reads it. Its pace is worked out on request.
    """

    __tablename__ = "cardio_entries"
    __table_args__ = (
        Index("ix_cardio_entries_owner_date", "user_id", "performed_on"),
        choice_constraint("kind", CardioKind, name="ck_cardio_entries_kind"),
        CheckConstraint(
            f"duration_s BETWEEN 1 AND {MAX_CARDIO_SECONDS}", name="ck_cardio_entries_duration"
        ),
        CheckConstraint(
            f"distance_m BETWEEN 1 AND {MAX_CARDIO_METRES}", name="ck_cardio_entries_distance"
        ),
        CheckConstraint(
            "duration_s IS NOT NULL OR distance_m IS NOT NULL", name="ck_cardio_entries_recorded"
        ),
    )

    id: Mapped[Identifier]
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    performed_on: Mapped[date]
    kind: Mapped[Choice]
    duration_s: Mapped[int | None]
    distance_m: Mapped[int | None]
    notes: Mapped[str | None] = mapped_column(Text)
    # The line of the notebook. The next import of the same notes recognizes the entry by it.
    original_text: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now, onupdate=utc_now)


class LighterWeek(CreatedAt, Base):
    """Up to 7 days that the owner wants to train lighter in (DECISIONS 105).

    No workout points to it: whether one is in a lighter week follows from its date alone.
    """

    __tablename__ = "lighter_weeks"
    __table_args__ = (
        UniqueConstraint("user_id", "starts_on", name="uq_lighter_weeks_owner_start"),
        CheckConstraint(
            "ends_on >= starts_on AND julianday(ends_on) - julianday(starts_on) <= 6",
            name="ck_lighter_weeks_days",
        ),
    )

    id: Mapped[Identifier]
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    starts_on: Mapped[date]
    # The last lighter day.
    ends_on: Mapped[date]


class ModelVersion(CreatedAt, Base):
    """A versioned rule set with its full configuration (shared reference data, DECISIONS 052).

    A row is created on first use. The same version with another configuration hash is refused.
    """

    __tablename__ = "model_versions"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('progression', 'forecast', 'planning')", name="ck_model_versions_kind"
        ),
    )

    id: Mapped[Identifier]
    version: Mapped[str] = mapped_column(String(64), unique=True)
    kind: Mapped[Choice]
    config: Mapped[dict] = mapped_column(JSON)
    config_hash: Mapped[str] = mapped_column(String(64))


class ProgressionRepRange(CreatedAt, Base):
    """The owner's repetition range for an exercise, used by the progression rules."""

    __tablename__ = "progression_rep_ranges"
    __table_args__ = (
        UniqueConstraint("user_id", "exercise_id", name="uq_progression_rep_ranges_owner"),
        CheckConstraint(
            REP_RANGE_CHECK.format(low="rep_min", high="rep_max"),
            name="ck_progression_rep_ranges_bounds",
        ),
    )

    id: Mapped[Identifier]
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    exercise_id: Mapped[str] = mapped_column(ForeignKey("exercises.id"), index=True)
    rep_min: Mapped[int]
    rep_max: Mapped[int]
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now, onupdate=utc_now)


class Recommendation(CreatedAt, Base):
    """A saved next-session target of one comparison group (DECISIONS 047).

    ``inputs`` is the snapshot of everything the rules read; it never changes after saving.
    """

    __tablename__ = "recommendations"
    __table_args__ = (
        Index("ix_recommendations_owner_date", "user_id", "generated_on"),
        Index("ix_recommendations_owner_exercise", "user_id", "exercise_id"),
        choice_constraint(
            "loading_convention", LoadingConvention, name="ck_recommendations_loading_convention"
        ),
        choice_constraint("execution", Execution, name="ck_recommendations_execution"),
        choice_constraint("status", RecommendationStatus, name="ck_recommendations_status"),
        choice_constraint("action", SAVED_ACTIONS, name="ck_recommendations_action"),
        choice_constraint(
            "rep_range_source", RangeSource, name="ck_recommendations_rep_range_source"
        ),
        CheckConstraint(
            REP_RANGE_CHECK.format(low="rep_min", high="rep_max"),
            name="ck_recommendations_rep_range",
        ),
        CheckConstraint("load_kg >= 0", name="ck_recommendations_load"),
        CheckConstraint("sets >= 1", name="ck_recommendations_sets"),
        CheckConstraint("target_reps >= 1", name="ck_recommendations_target_reps"),
        CheckConstraint(TARGET_RIR_CHECK, name="ck_recommendations_target_rir"),
    )

    id: Mapped[Identifier]
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    model_version_id: Mapped[str] = mapped_column(ForeignKey("model_versions.id"))
    exercise_id: Mapped[str] = mapped_column(ForeignKey("exercises.id"), index=True)
    equipment_id: Mapped[str | None] = mapped_column(ForeignKey("equipment.id"), index=True)
    loading_convention: Mapped[Choice]
    execution: Mapped[Choice]
    generated_on: Mapped[date]
    status: Mapped[Choice]
    action: Mapped[Choice]
    # Null for bodyweight targets. Recorded values: added kg, assistance kg or per hand.
    load_kg: Mapped[float | None]
    rep_min: Mapped[int]
    rep_max: Mapped[int]
    rep_range_source: Mapped[Choice]
    target_reps: Mapped[int]
    sets: Mapped[int]
    target_rir: Mapped[float]
    # [{"load_kg": float, "repetitions": int}]
    warm_ups: Mapped[list[dict]] = mapped_column(JSON)
    # [{"code": str, "params": {str: number | str | bool | null}}]
    explanation: Mapped[list[dict]] = mapped_column(JSON)
    inputs: Mapped[dict] = mapped_column(JSON)

    model_version: Mapped[ModelVersion] = relationship(lazy="joined")
    exercise: Mapped[Exercise] = relationship()
    outcome: Mapped[RecommendationOutcome | None] = relationship(
        back_populates="recommendation", cascade="all, delete-orphan", passive_deletes=True
    )


class RecommendationOutcome(Base):
    """The stored outcome of a saved target: its next session and the decision.

    The computed fields stay null while no next session exists; a manual decision may be set
    before. Responses evaluate outcomes live; this row keeps the last evaluation.
    """

    __tablename__ = "recommendation_outcomes"
    __table_args__ = (
        choice_constraint(
            "computed_decision", Decision, name="ck_recommendation_outcomes_computed_decision"
        ),
        choice_constraint(
            "manual_decision", Decision, name="ck_recommendation_outcomes_manual_decision"
        ),
        choice_constraint("result", Result, name="ck_recommendation_outcomes_result"),
        CheckConstraint(
            "(computed_decision IS NULL) = (result IS NULL)",
            name="ck_recommendation_outcomes_computed",
        ),
    )

    recommendation_id: Mapped[str] = mapped_column(
        ForeignKey("recommendations.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    workout_id: Mapped[str | None] = mapped_column(
        ForeignKey("workouts.id", ondelete="SET NULL"), index=True
    )
    performed_on: Mapped[date | None]
    computed_decision: Mapped[str | None] = mapped_column(String(32))
    manual_decision: Mapped[str | None] = mapped_column(String(32))
    result: Mapped[str | None] = mapped_column(String(32))
    # {"load_kg": float | null, "sets": int, "repetitions": [int], "rir": [float | null],
    #  "discomfort": int | null}
    actual: Mapped[dict | None] = mapped_column(JSON)
    evaluated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now)

    recommendation: Mapped[Recommendation] = relationship(back_populates="outcome")


class Goal(CreatedAt, Base):
    """A training goal of one comparison group (V0.4, DECISIONS 059).

    The load is recorded in the group's convention: total, per hand, per side, added or assistance
    kg; null for a bodyweight goal. "Reached" and "expired" are computed on request.
    """

    __tablename__ = "goals"
    __table_args__ = (
        Index("ix_goals_owner", "user_id", "status"),
        choice_constraint(
            "loading_convention", LoadingConvention, name="ck_goals_loading_convention"
        ),
        choice_constraint("execution", Execution, name="ck_goals_execution"),
        choice_constraint("goal_type", GoalType, name="ck_goals_goal_type"),
        choice_constraint("status", GoalRecordStatus, name="ck_goals_status"),
        CheckConstraint(
            "target_load_kg IS NULL OR target_load_kg >= 0", name="ck_goals_target_load"
        ),
        CheckConstraint("target_repetitions BETWEEN 1 AND 100", name="ck_goals_target_repetitions"),
        CheckConstraint("priority BETWEEN 1 AND 3", name="ck_goals_priority"),
        CheckConstraint(
            "planned_sessions_per_week IS NULL OR planned_sessions_per_week BETWEEN 1 AND 14",
            name="ck_goals_planned_sessions",
        ),
        CheckConstraint("revision >= 1", name="ck_goals_revision"),
    )

    id: Mapped[Identifier]
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    exercise_id: Mapped[str] = mapped_column(ForeignKey("exercises.id"), index=True)
    equipment_id: Mapped[str | None] = mapped_column(ForeignKey("equipment.id"), index=True)
    loading_convention: Mapped[Choice]
    execution: Mapped[Choice]
    goal_type: Mapped[Choice]
    target_load_kg: Mapped[float | None]
    target_repetitions: Mapped[int]
    deadline: Mapped[date | None]
    priority: Mapped[int] = mapped_column(default=2)
    planned_sessions_per_week: Mapped[int | None]
    status: Mapped[Choice] = mapped_column(default=GoalRecordStatus.ACTIVE)
    notes: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now, onupdate=utc_now)
    revision: Mapped[int] = mapped_column(default=1)

    exercise: Mapped[Exercise] = relationship()
    snapshots: Mapped[list[GoalForecastSnapshot]] = relationship(
        back_populates="goal", cascade="all, delete-orphan", passive_deletes=True
    )


class GoalForecastSnapshot(CreatedAt, Base):
    """A saved goal forecast (D13): what the page showed on ``generated_on``. Never changed.

    Reached only through an owned goal.
    """

    __tablename__ = "goal_forecast_snapshots"
    __table_args__ = (Index("ix_goal_forecast_snapshots_goal", "goal_id", "generated_on"),)

    id: Mapped[Identifier]
    goal_id: Mapped[str] = mapped_column(ForeignKey("goals.id", ondelete="CASCADE"))
    model_version_id: Mapped[str] = mapped_column(ForeignKey("model_versions.id"))
    generated_on: Mapped[date]
    snapshot: Mapped[dict] = mapped_column(JSON)

    goal: Mapped[Goal] = relationship(back_populates="snapshots")
    model_version: Mapped[ModelVersion] = relationship(lazy="joined")


class GymEquipmentType(Base):
    """An equipment type the owner says a gym has, for proposals of the next workout (V0.5a)."""

    __tablename__ = "gym_equipment_types"
    __table_args__ = (
        choice_constraint("equipment_type", EquipmentType, name="ck_gym_equipment_types_type"),
    )

    gym_id: Mapped[str] = mapped_column(ForeignKey("gyms.id", ondelete="CASCADE"), primary_key=True)
    equipment_type: Mapped[str] = mapped_column(String(32), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)


class TrainingPlan(CreatedAt, Base):
    """An own training plan (DECISIONS 093). At most one of an owner is on."""

    __tablename__ = "training_plans"
    __table_args__ = (
        Index(
            "uq_training_plans_on",
            "user_id",
            unique=True,
            sqlite_where=text("activated_at IS NOT NULL"),
            postgresql_where=text("activated_at IS NOT NULL"),
        ),
        Index("ix_training_plans_owner", "user_id", "created_at"),
    )

    id: Mapped[Identifier]
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    name: Mapped[Name]
    # Null while the plan is off.
    activated_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    revisions: Mapped[list[TrainingPlanRevision]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        order_by="TrainingPlanRevision.number",
        passive_deletes=True,
    )
    marks: Mapped[list[PlanWorkoutMark]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True
    )

    @property
    def current(self) -> TrainingPlanRevision:
        return self.revisions[-1]


class TrainingPlanRevision(CreatedAt, Base):
    """The modules and their order from one change of a plan to the next.

    Only the hidden hints change. The rest never does.

    What comes next is always worked out from the workouts (``planning/own_plan.py``). A revision
    therefore keeps only where it begins: the last day with a completed workout and the workouts of
    that day. Those, and all earlier ones, belong to the revision before.
    """

    __tablename__ = "training_plan_revisions"
    __table_args__ = (
        UniqueConstraint("plan_id", "number", name="uq_training_plan_revisions_number"),
        CheckConstraint("number >= 1", name="ck_training_plan_revisions_number"),
        CheckConstraint("first_place >= 0", name="ck_training_plan_revisions_first_place"),
    )

    id: Mapped[Identifier]
    plan_id: Mapped[str] = mapped_column(ForeignKey("training_plans.id", ondelete="CASCADE"))
    number: Mapped[int]
    # The labels of the modules in their order, without repeating a whole round: A, B, A, B is A, B.
    places: Mapped[list[str]] = mapped_column(JSON)
    # Where the owner set the next workout. Null goes on from the revision before.
    first_place: Mapped[int | None]
    known_on: Mapped[date | None]
    known_workouts: Mapped[list[str]] = mapped_column(JSON)
    # The hints that the owner does not want to see. A new revision takes over those whose muscle or
    # exercise it leaves as it was (``own_plans.hidden_in``).
    hidden_hints: Mapped[list[dict[str, str]] | None] = mapped_column(JSON(none_as_null=True))

    plan: Mapped[TrainingPlan] = relationship(back_populates="revisions")
    modules: Mapped[list[TrainingPlanModule]] = relationship(
        cascade="all, delete-orphan",
        order_by="TrainingPlanModule.position",
        passive_deletes=True,
    )


class TrainingPlanModule(Base):
    """One workout of a plan, such as A. Reached only through an owned plan."""

    __tablename__ = "training_plan_modules"
    __table_args__ = (
        UniqueConstraint("revision_id", "position", name="uq_training_plan_modules_position"),
        UniqueConstraint("revision_id", "label", name="uq_training_plan_modules_label"),
        CheckConstraint("position >= 0", name="ck_training_plan_modules_position"),
    )

    id: Mapped[Identifier]
    revision_id: Mapped[str] = mapped_column(
        ForeignKey("training_plan_revisions.id", ondelete="CASCADE")
    )
    position: Mapped[int]
    label: Mapped[str] = mapped_column(String(8))
    name: Mapped[str | None] = mapped_column(String(120))

    items: Mapped[list[TrainingPlanItem]] = relationship(
        cascade="all, delete-orphan",
        order_by="TrainingPlanItem.position",
        passive_deletes=True,
    )


class TrainingPlanItem(Base):
    """A line of a module: an exercise or only a muscle. What is null is left to AST."""

    __tablename__ = "training_plan_items"
    __table_args__ = (
        UniqueConstraint("module_id", "position", name="uq_training_plan_items_position"),
        choice_constraint("muscle", PlanMuscle, name="ck_training_plan_items_muscle"),
        choice_constraint(
            "loading_convention", LoadingConvention, name="ck_training_plan_items_convention"
        ),
        CheckConstraint("position >= 0", name="ck_training_plan_items_position"),
        CheckConstraint(
            "(exercise_id IS NULL) <> (muscle IS NULL)", name="ck_training_plan_items_what"
        ),
        CheckConstraint("sets BETWEEN 1 AND 10", name="ck_training_plan_items_sets"),
        CheckConstraint(
            "(rep_min IS NULL) = (rep_max IS NULL)", name="ck_training_plan_items_rep_pair"
        ),
        CheckConstraint(
            REP_RANGE_CHECK.format(low="rep_min", high="rep_max"),
            name="ck_training_plan_items_rep_range",
        ),
        CheckConstraint(
            "target_load_kg BETWEEN 0 AND 1000 AND start_load_kg BETWEEN 0 AND 1000",
            name="ck_training_plan_items_loads",
        ),
        # A load belongs to an exercise and says how it is logged.
        CheckConstraint(
            "(target_load_kg IS NULL AND start_load_kg IS NULL) = (loading_convention IS NULL) "
            "AND (muscle IS NULL OR loading_convention IS NULL)",
            name="ck_training_plan_items_load_convention",
        ),
        CheckConstraint(
            "target_by IS NULL OR target_load_kg IS NOT NULL",
            name="ck_training_plan_items_target_by",
        ),
    )

    id: Mapped[Identifier]
    module_id: Mapped[str] = mapped_column(
        ForeignKey("training_plan_modules.id", ondelete="CASCADE")
    )
    position: Mapped[int]
    exercise_id: Mapped[str | None] = mapped_column(ForeignKey("exercises.id"), index=True)
    muscle: Mapped[str | None] = mapped_column(String(32))
    sets: Mapped[int | None]
    rep_min: Mapped[int | None]
    rep_max: Mapped[int | None]
    target_load_kg: Mapped[float | None]
    start_load_kg: Mapped[float | None]
    loading_convention: Mapped[str | None] = mapped_column(String(32))
    # When the owner wants to have reached the target. It decides nothing.
    target_by: Mapped[date | None]


class PlanWorkoutMark(CreatedAt, Base):
    """The owner's correction of what a workout was in a plan. Reached only through the plan.

    A null ``module`` means outside the plan. The workout must have the same owner, which
    ``own_plans.py`` checks before saving.
    """

    __tablename__ = "plan_workout_marks"

    plan_id: Mapped[str] = mapped_column(
        ForeignKey("training_plans.id", ondelete="CASCADE"), primary_key=True
    )
    workout_id: Mapped[str] = mapped_column(
        ForeignKey("workouts.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    module: Mapped[str | None] = mapped_column(String(8))
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utc_now, onupdate=utc_now)


class PlanProposal(CreatedAt, Base):
    """A saved proposal of the next workout (V0.5a, DECISIONS 070).

    ``inputs`` holds what it was made from: the basis that decides whether it is reused, the request
    and the state of every region. The items keep their targets as they were shown.
    """

    __tablename__ = "plan_proposals"
    __table_args__ = (
        Index("ix_plan_proposals_owner", "user_id", "created_at"),
        choice_constraint("status", ProposalStatus, name="ck_plan_proposals_status"),
        CheckConstraint("exercises >= 1 AND sets >= 1", name="ck_plan_proposals_size"),
    )

    id: Mapped[Identifier]
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    gym_id: Mapped[str | None] = mapped_column(ForeignKey("gyms.id"))
    model_version_id: Mapped[str] = mapped_column(ForeignKey("model_versions.id"))
    # The module of an own plan that it was made from. The label stays when the plan is deleted.
    plan_revision_id: Mapped[str | None] = mapped_column(
        ForeignKey(
            "training_plan_revisions.id",
            ondelete="SET NULL",
            name="fk_plan_proposals_plan_revision",
        ),
        index=True,
    )
    plan_module: Mapped[str | None] = mapped_column(String(8))
    # The date of the proposed workout.
    generated_on: Mapped[date]
    status: Mapped[Choice]
    exercises: Mapped[int]
    sets: Mapped[int]
    inputs: Mapped[dict] = mapped_column(JSON)
    # Notes about the whole workout: [{"code": str, "params": {...}}]
    explanation: Mapped[list[dict]] = mapped_column(JSON)
    decision_reason: Mapped[str | None] = mapped_column(Text)
    decided_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    model_version: Mapped[ModelVersion] = relationship(lazy="joined")
    gym: Mapped[Gym | None] = relationship(lazy="joined")
    plan_revision: Mapped[TrainingPlanRevision | None] = relationship()
    items: Mapped[list[PlanProposalItem]] = relationship(
        back_populates="proposal",
        cascade="all, delete-orphan",
        order_by="[PlanProposalItem.position, PlanProposalItem.version]",
        passive_deletes=True,
    )


class PlanProposalItem(Base):
    """One exercise of a proposal. Reached only through an owned proposal.

    A swap adds a row with the next ``version`` at the same position and keeps the earlier one, so
    the last version of each position is the workout.
    """

    __tablename__ = "plan_proposal_items"
    __table_args__ = (
        UniqueConstraint(
            "proposal_id", "position", "version", name="uq_plan_proposal_items_version"
        ),
        choice_constraint(
            "loading_convention", LoadingConvention, name="ck_plan_proposal_items_convention"
        ),
        choice_constraint("execution", Execution, name="ck_plan_proposal_items_execution"),
        CheckConstraint("position >= 0 AND version >= 0", name="ck_plan_proposal_items_position"),
        CheckConstraint("sets >= 1", name="ck_plan_proposal_items_sets"),
        CheckConstraint(
            REP_RANGE_CHECK.format(low="rep_min", high="rep_max"),
            name="ck_plan_proposal_items_rep_range",
        ),
        CheckConstraint("load_kg >= 0", name="ck_plan_proposal_items_load"),
        CheckConstraint(TARGET_RIR_CHECK, name="ck_plan_proposal_items_target_rir"),
    )

    id: Mapped[Identifier]
    proposal_id: Mapped[str] = mapped_column(ForeignKey("plan_proposals.id", ondelete="CASCADE"))
    position: Mapped[int]
    version: Mapped[int] = mapped_column(default=0)
    # The place of the skeleton it fills, or "free".
    place: Mapped[Choice]
    exercise_id: Mapped[str] = mapped_column(ForeignKey("exercises.id"), index=True)
    equipment_id: Mapped[str | None] = mapped_column(ForeignKey("equipment.id"), index=True)
    loading_convention: Mapped[Choice]
    execution: Mapped[Choice]
    sets: Mapped[int]
    rep_min: Mapped[int]
    rep_max: Mapped[int]
    # Null without a V0.3 target; the load is also null for bodyweight.
    target_reps: Mapped[int | None]
    load_kg: Mapped[float | None]
    target_rir: Mapped[float]
    # The V0.3 action, the warm-ups and whether the owner must choose the load.
    details: Mapped[dict] = mapped_column(JSON)
    reasons: Mapped[list[dict]] = mapped_column(JSON)
    substitutes: Mapped[list[dict]] = mapped_column(JSON)
    # The owner asked to avoid it when rejecting the proposal; the penalty fades over 28 days.
    avoided: Mapped[bool] = mapped_column(default=False)

    proposal: Mapped[PlanProposal] = relationship(back_populates="items")
