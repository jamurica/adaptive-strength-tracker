from __future__ import annotations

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

from ast_app.domain import (
    EquipmentType,
    Execution,
    ExerciseStatus,
    LoadingConvention,
    Mechanics,
    RequestStatus,
    SetStatus,
    SetType,
    WorkoutStatus,
)

LOCAL_USER_ID = "00000000-0000-4000-8000-000000000001"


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


def choice_constraint(column: str, values: type[StrEnum], *, name: str) -> CheckConstraint:
    options = ", ".join(f"'{value.value}'" for value in values)
    return CheckConstraint(f"{column} IN ({options})", name=name)


class User(CreatedAt, Base):
    __tablename__ = "users"

    id: Mapped[Identifier]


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
    primary_muscles: Mapped[list[str]] = mapped_column(JSON)
    secondary_muscles: Mapped[list[str]] = mapped_column(JSON)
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
        CheckConstraint("rir BETWEEN 0 AND 10", name="ck_workout_sets_rir"),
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
    rir: Mapped[int | None]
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
