"""create tracker schema

Revision ID: 0001_v01
Revises: None
Create Date: 2026-12-04 18:54:59.740761
"""

from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision = "0001_v01"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "exercises",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("canonical_name", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=120), nullable=False),
        sa.Column("movement_pattern", sa.String(length=120), nullable=False),
        sa.Column("primary_muscles", sa.JSON(), nullable=False),
        sa.Column("secondary_muscles", sa.JSON(), nullable=False),
        sa.Column("equipment_type", sa.String(length=32), nullable=False),
        sa.Column("mechanics", sa.String(length=32), nullable=False),
        sa.Column("execution", sa.String(length=32), nullable=False),
        sa.Column("loading_convention", sa.String(length=32), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("source", sa.String(length=120), nullable=False),
        sa.Column("merged_into_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "(status = 'merged') = (merged_into_id IS NOT NULL)", name="ck_exercises_merge_status"
        ),
        sa.CheckConstraint(
            "equipment_type IN ('barbell', 'dumbbell', 'kettlebell', 'machine', 'cable', 'bodyweight', 'band', 'other', 'unknown')",
            name="ck_exercises_equipment_type",
        ),
        sa.CheckConstraint(
            "execution IN ('bilateral', 'unilateral', 'unknown')", name="ck_exercises_execution"
        ),
        sa.CheckConstraint(
            "loading_convention IN ('total', 'per_hand', 'per_side', 'bodyweight', 'added', 'assistance', 'unknown')",
            name="ck_exercises_loading_convention",
        ),
        sa.CheckConstraint(
            "mechanics IN ('compound', 'isolation', 'unknown')", name="ck_exercises_mechanics"
        ),
        sa.CheckConstraint("status IN ('active', 'pending', 'merged')", name="ck_exercises_status"),
        sa.CheckConstraint("id != merged_into_id", name="ck_exercises_distinct_merge"),
        sa.ForeignKeyConstraint(
            ["merged_into_id"],
            ["exercises.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "exercise_aliases",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("exercise_id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("normalized_name", sa.String(length=512), nullable=False),
        sa.Column("is_canonical", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["exercise_id"],
            ["exercises.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("normalized_name"),
    )
    with op.batch_alter_table("exercise_aliases", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_exercise_aliases_exercise_id"), ["exercise_id"], unique=False
        )
        batch_op.create_index(
            "uq_exercise_aliases_one_canonical",
            ["exercise_id"],
            unique=True,
            sqlite_where=sa.text("is_canonical = 1"),
            postgresql_where=sa.text("is_canonical = true"),
        )

    op.create_table(
        "exercise_requests",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("exercise_id", sa.String(length=36), nullable=False),
        sa.Column("original_name", sa.String(length=120), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("resolved_exercise_id", sa.String(length=36), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'merged')", name="ck_exercise_requests_status"
        ),
        sa.ForeignKeyConstraint(
            ["exercise_id"],
            ["exercises.id"],
        ),
        sa.ForeignKeyConstraint(
            ["resolved_exercise_id"],
            ["exercises.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("exercise_id"),
    )
    op.create_table(
        "gyms",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("normalized_name", sa.String(length=512), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "normalized_name", name="uq_gyms_owner_name"),
    )
    op.create_table(
        "workouts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("performed_on", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('draft', 'completed')", name="ck_workouts_status"),
        sa.CheckConstraint("revision >= 1", name="ck_workouts_revision"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("workouts", schema=None) as batch_op:
        batch_op.create_index("ix_workouts_owner_date", ["user_id", "performed_on"], unique=False)

    op.create_table(
        "equipment",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("gym_id", sa.String(length=36), nullable=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("normalized_name", sa.String(length=512), nullable=False),
        sa.Column("manufacturer", sa.String(length=120), nullable=True),
        sa.Column("model", sa.String(length=120), nullable=True),
        sa.Column("equipment_type", sa.String(length=32), nullable=False),
        sa.Column("mechanical_ratio", sa.Float(), nullable=True),
        sa.Column("load_increment_kg", sa.Float(), nullable=True),
        sa.Column("available_loads_kg", sa.JSON(), nullable=False),
        sa.Column("loading_convention", sa.String(length=32), nullable=False),
        sa.Column("execution", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "equipment_type IN ('barbell', 'dumbbell', 'kettlebell', 'machine', 'cable', 'bodyweight', 'band', 'other', 'unknown')",
            name="ck_equipment_type",
        ),
        sa.CheckConstraint(
            "execution IN ('bilateral', 'unilateral', 'unknown')", name="ck_equipment_execution"
        ),
        sa.CheckConstraint(
            "loading_convention IN ('total', 'per_hand', 'per_side', 'bodyweight', 'added', 'assistance', 'unknown')",
            name="ck_equipment_loading_convention",
        ),
        sa.CheckConstraint("load_increment_kg > 0", name="ck_equipment_positive_increment"),
        sa.CheckConstraint("mechanical_ratio > 0", name="ck_equipment_positive_ratio"),
        sa.ForeignKeyConstraint(
            ["gym_id"],
            ["gyms.id"],
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "gym_id", "normalized_name", name="uq_equipment_gym_name"),
    )
    with op.batch_alter_table("equipment", schema=None) as batch_op:
        batch_op.create_index(
            "uq_equipment_ungrouped_name",
            ["user_id", "normalized_name"],
            unique=True,
            sqlite_where=sa.text("gym_id IS NULL"),
            postgresql_where=sa.text("gym_id IS NULL"),
        )

    op.create_table(
        "readiness_logs",
        sa.Column("workout_id", sa.String(length=36), nullable=False),
        sa.Column("sleep_hours", sa.Float(), nullable=True),
        sa.Column("energy", sa.Integer(), nullable=True),
        sa.Column("mood", sa.Integer(), nullable=True),
        sa.Column("soreness", sa.Integer(), nullable=True),
        sa.Column("discomfort", sa.Integer(), nullable=True),
        sa.CheckConstraint("discomfort BETWEEN 0 AND 5", name="ck_readiness_discomfort"),
        sa.CheckConstraint("energy BETWEEN 1 AND 5", name="ck_readiness_energy"),
        sa.CheckConstraint("mood BETWEEN 1 AND 5", name="ck_readiness_mood"),
        sa.CheckConstraint("sleep_hours BETWEEN 0 AND 24", name="ck_readiness_sleep"),
        sa.CheckConstraint("soreness BETWEEN 1 AND 5", name="ck_readiness_soreness"),
        sa.ForeignKeyConstraint(["workout_id"], ["workouts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("workout_id"),
    )
    op.create_table(
        "workout_exercises",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("workout_id", sa.String(length=36), nullable=False),
        sa.Column("exercise_id", sa.String(length=36), nullable=False),
        sa.Column("equipment_id", sa.String(length=36), nullable=True),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("original_name", sa.String(length=120), nullable=False),
        sa.Column("loading_convention", sa.String(length=32), nullable=False),
        sa.Column("execution", sa.String(length=32), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "execution IN ('bilateral', 'unilateral', 'unknown')",
            name="ck_workout_exercises_execution",
        ),
        sa.CheckConstraint(
            "loading_convention IN ('total', 'per_hand', 'per_side', 'bodyweight', 'added', 'assistance', 'unknown')",
            name="ck_workout_exercises_loading_convention",
        ),
        sa.CheckConstraint("position >= 0", name="ck_workout_exercises_position"),
        sa.ForeignKeyConstraint(
            ["equipment_id"],
            ["equipment.id"],
        ),
        sa.ForeignKeyConstraint(
            ["exercise_id"],
            ["exercises.id"],
        ),
        sa.ForeignKeyConstraint(["workout_id"], ["workouts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("workout_id", "position", name="uq_workout_exercises_order"),
    )
    with op.batch_alter_table("workout_exercises", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_workout_exercises_equipment_id"), ["equipment_id"], unique=False
        )
        batch_op.create_index(
            batch_op.f("ix_workout_exercises_exercise_id"), ["exercise_id"], unique=False
        )

    op.create_table(
        "workout_sets",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("workout_exercise_id", sa.String(length=36), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("set_type", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("weight_kg", sa.Float(), nullable=True),
        sa.Column("repetitions", sa.Integer(), nullable=False),
        sa.Column("rir", sa.Integer(), nullable=True),
        sa.Column("muscular_failure", sa.Boolean(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "set_type IN ('warm_up', 'working', 'back_off', 'drop', 'amrap', 'failed_attempt')",
            name="ck_workout_sets_type",
        ),
        sa.CheckConstraint(
            "status != 'completed' OR repetitions > 0", name="ck_workout_sets_completed_reps"
        ),
        sa.CheckConstraint(
            "status IN ('planned', 'completed', 'failed')", name="ck_workout_sets_status"
        ),
        sa.CheckConstraint("position >= 0", name="ck_workout_sets_position"),
        sa.CheckConstraint("repetitions >= 0", name="ck_workout_sets_repetitions"),
        sa.CheckConstraint("rir BETWEEN 0 AND 10", name="ck_workout_sets_rir"),
        sa.CheckConstraint("weight_kg >= 0", name="ck_workout_sets_weight"),
        sa.ForeignKeyConstraint(
            ["workout_exercise_id"], ["workout_exercises.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("workout_exercise_id", "position", name="uq_workout_sets_order"),
    )
    local_user = sa.table(
        "users", sa.column("id", sa.String(36)), sa.column("created_at", sa.DateTime(timezone=True))
    )
    op.bulk_insert(
        local_user,
        [{"id": "00000000-0000-4000-8000-000000000001", "created_at": datetime.now(UTC)}],
    )


def downgrade() -> None:
    op.drop_table("workout_sets")
    with op.batch_alter_table("workout_exercises", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_workout_exercises_exercise_id"))
        batch_op.drop_index(batch_op.f("ix_workout_exercises_equipment_id"))

    op.drop_table("workout_exercises")
    op.drop_table("readiness_logs")
    with op.batch_alter_table("equipment", schema=None) as batch_op:
        batch_op.drop_index(
            "uq_equipment_ungrouped_name",
            sqlite_where=sa.text("gym_id IS NULL"),
            postgresql_where=sa.text("gym_id IS NULL"),
        )

    op.drop_table("equipment")
    with op.batch_alter_table("workouts", schema=None) as batch_op:
        batch_op.drop_index("ix_workouts_owner_date")

    op.drop_table("workouts")
    op.drop_table("gyms")
    op.drop_table("exercise_requests")
    with op.batch_alter_table("exercise_aliases", schema=None) as batch_op:
        batch_op.drop_index(
            "uq_exercise_aliases_one_canonical",
            sqlite_where=sa.text("is_canonical = 1"),
            postgresql_where=sa.text("is_canonical = true"),
        )
        batch_op.drop_index(batch_op.f("ix_exercise_aliases_exercise_id"))

    op.drop_table("exercise_aliases")
    op.drop_table("users")
    op.drop_table("exercises")
