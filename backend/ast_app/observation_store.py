"""Read-only database queries that turn stored data into plain analytics inputs.

The pure package ``ast_app.analytics`` never reads the database. The analytics routers call
these functions to build its inputs from the current snapshot: completed workouts only and body
measurements with a body mass. Loaders of personal data take the owner's ``user_id``.
"""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from functools import cache

from sqlalchemy import select
from sqlalchemy.orm import Session

from ast_app.analytics import (
    BodyMassMeasurement,
    BodyMassSeries,
    ComparisonKey,
    DeviceProfile,
    ExerciseProfile,
    MuscleShare,
    SetObservation,
)
from ast_app.domain import (
    EquipmentType,
    Execution,
    LoadingConvention,
    Mechanics,
    MuscleRole,
    SetStatus,
    SetType,
    WorkoutStatus,
)
from ast_app.models import (
    BodyMeasurement,
    Equipment,
    Exercise,
    ExerciseMuscle,
    LighterWeek,
    Muscle,
    Workout,
    WorkoutExercise,
    WorkoutSet,
)


def to_decimal(value: float | None) -> Decimal | None:
    # str() gives the shortest repr, so 82.4 stays 82.4 rather than its binary expansion.
    return Decimal(str(value)) if value is not None else None


@dataclass(frozen=True, slots=True, order=True)
class LighterDays:
    """The first and the last day of a lighter week."""

    starts_on: date
    ends_on: date

    def has(self, day: date) -> bool:
        return self.starts_on <= day <= self.ends_on


def load_lighter_weeks(session: Session, *, user_id: str) -> tuple[LighterDays, ...]:
    """The owner's lighter weeks, the oldest first."""
    rows = session.execute(
        select(LighterWeek.starts_on, LighterWeek.ends_on)
        .where(LighterWeek.user_id == user_id)
        .order_by(LighterWeek.starts_on)
    )
    return tuple(LighterDays(first, last) for first, last in rows)


def load_observations(
    session: Session,
    *,
    user_id: str,
    as_of: date,
    exercise_id: str | None = None,
    since: date | None = None,
) -> list[SetObservation]:
    """Saved sets of completed workouts dated from since (optional) to as_of.

    Every set is returned, including warm-ups, failed and planned sets: the analytics package
    decides which sets count for which result. Those of a lighter week are marked by their date.
    """
    weeks = load_lighter_weeks(session, user_id=user_id)
    conditions = [
        Workout.user_id == user_id,
        Workout.status == WorkoutStatus.COMPLETED,
        Workout.performed_on <= as_of,
    ]
    if exercise_id is not None:
        conditions.append(WorkoutExercise.exercise_id == exercise_id)
    if since is not None:
        conditions.append(Workout.performed_on >= since)
    rows = session.execute(
        select(WorkoutSet, WorkoutExercise, Workout.performed_on)
        .join(WorkoutExercise, WorkoutSet.workout_exercise_id == WorkoutExercise.id)
        .join(Workout, WorkoutExercise.workout_id == Workout.id)
        .where(*conditions)
    ).all()

    @cache
    def key(
        exercise_id: str, equipment_id: str | None, convention: str, execution: str
    ) -> ComparisonKey:
        """The same object for every set of a group, which makes comparing them much faster."""
        return ComparisonKey(
            exercise_id=exercise_id,
            equipment_id=equipment_id,
            loading_convention=LoadingConvention(convention),
            execution=Execution(execution),
        )

    return [
        SetObservation(
            key=key(
                entry.exercise_id, entry.equipment_id, entry.loading_convention, entry.execution
            ),
            workout_id=entry.workout_id,
            set_id=workout_set.id,
            performed_on=performed_on,
            set_type=SetType(workout_set.set_type),
            status=SetStatus(workout_set.status),
            weight_kg=to_decimal(workout_set.weight_kg),
            repetitions=workout_set.repetitions,
            rir=to_decimal(workout_set.rir),
            order=(entry.position, workout_set.position),
            muscular_failure=workout_set.muscular_failure,
            discomfort=entry.discomfort,
            lighter=any(week.has(performed_on) for week in weeks),
        )
        for workout_set, entry, performed_on in rows
    ]


def load_body_mass(session: Session, max_age_days: int, *, user_id: str) -> BodyMassSeries:
    rows = session.execute(
        select(BodyMeasurement.measured_on, BodyMeasurement.body_mass_kg).where(
            BodyMeasurement.user_id == user_id, BodyMeasurement.body_mass_kg.is_not(None)
        )
    ).all()
    return BodyMassSeries(
        (BodyMassMeasurement(day, Decimal(str(mass))) for day, mass in rows),
        max_age_days=max_age_days,
    )


def load_muscles(session: Session) -> list[Muscle]:
    """The muscle vocabulary in display order."""
    return list(session.scalars(select(Muscle).order_by(Muscle.position, Muscle.slug)))


def load_muscle_assignments(session: Session) -> dict[str, tuple[MuscleShare, ...]]:
    """Current exercise–muscle assignments per exercise ID, primary first.

    Assignments are not versioned, so an edit applies to the whole history (DECISIONS 035).
    """
    rows = session.execute(
        select(ExerciseMuscle.exercise_id, Muscle.slug, ExerciseMuscle.role, ExerciseMuscle.weight)
        .join(Muscle, ExerciseMuscle.muscle_id == Muscle.id)
        .order_by(ExerciseMuscle.exercise_id, ExerciseMuscle.role, ExerciseMuscle.position)
    ).all()
    assignments: dict[str, list[MuscleShare]] = defaultdict(list)
    for exercise_id, slug, role, weight in rows:
        assignments[exercise_id].append(
            MuscleShare(muscle=slug, role=MuscleRole(role), weight=Decimal(str(weight)))
        )
    return {exercise_id: tuple(shares) for exercise_id, shares in assignments.items()}


def exercise_names(session: Session, ids: Iterable[str]) -> dict[str, str]:
    wanted = set(ids)
    if not wanted:
        return {}
    rows = session.execute(
        select(Exercise.id, Exercise.canonical_name).where(Exercise.id.in_(wanted))
    )
    return dict(rows.tuples().all())


def equipment_names(session: Session, ids: Iterable[str | None], *, user_id: str) -> dict[str, str]:
    """Names of the owner's equipment. An ID that belongs to another owner gets no name."""
    wanted = {item for item in ids if item}
    if not wanted:
        return {}
    rows = session.execute(
        select(Equipment.id, Equipment.name).where(
            Equipment.id.in_(wanted), Equipment.user_id == user_id
        )
    )
    return dict(rows.tuples().all())


def exercise_profiles(session: Session, ids: Iterable[str]) -> dict[str, ExerciseProfile]:
    """Equipment type and mechanics of catalog exercises, for load candidates and warm-ups."""
    wanted = set(ids)
    if not wanted:
        return {}
    rows = session.execute(
        select(Exercise.id, Exercise.equipment_type, Exercise.mechanics).where(
            Exercise.id.in_(wanted)
        )
    )
    return {
        exercise_id: ExerciseProfile(
            equipment_type=EquipmentType(equipment_type), mechanics=Mechanics(mechanics)
        )
        for exercise_id, equipment_type, mechanics in rows
    }


def device_profiles(
    session: Session, ids: Iterable[str | None], *, user_id: str
) -> dict[str, DeviceProfile]:
    """Load settings of the owner's equipment. Another owner's device gets no profile."""
    wanted = {item for item in ids if item}
    if not wanted:
        return {}
    rows = session.scalars(
        select(Equipment).where(Equipment.id.in_(wanted), Equipment.user_id == user_id)
    )
    return {
        device.id: DeviceProfile(
            equipment_type=EquipmentType(device.equipment_type),
            load_increment_kg=to_decimal(device.load_increment_kg),
            available_loads_kg=tuple(Decimal(str(value)) for value in device.available_loads_kg),
        )
        for device in rows
    }


def workout_titles(session: Session, ids: Iterable[str], *, user_id: str) -> dict[str, str]:
    """Titles of the owner's workouts."""
    wanted = set(ids)
    if not wanted:
        return {}
    rows = session.execute(
        select(Workout.id, Workout.title).where(Workout.id.in_(wanted), Workout.user_id == user_id)
    )
    return dict(rows.tuples().all())
