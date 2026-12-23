"""V0.4 goal forecasting: goals and saved goal forecasts

Revision ID: 0005_v04
Revises: 0004_v031
Create Date: 2026-12-23

Adds two tables and changes no existing row:

- ``goals``: the owner's goals, one comparison group each (DECISIONS 059). "Reached" and "expired"
  are computed on request, never stored;
- ``goal_forecast_snapshots``: goal forecasts saved on request (D13), reached only through an owned
  goal.

``model_versions.kind`` also accepts ``forecast`` for the rules ``ast-forecast-v1``.

The downgrade drops the two tables and the ``forecast`` rules versions, and logs how many rows it
drops.
"""

import logging

import sqlalchemy as sa
from alembic import op

log = logging.getLogger("ast.migration")

revision = "0005_v04"
down_revision = "0004_v031"
branch_labels = None
depends_on = None

CONVENTIONS = ("total", "per_hand", "per_side", "bodyweight", "added", "assistance", "unknown")
EXECUTIONS = ("bilateral", "unilateral", "unknown")
GOAL_TYPES = ("load_for_reps", "reps_at_load")
STATUSES = ("active", "abandoned")
KINDS_V03 = ("progression",)
KINDS_V04 = ("progression", "forecast")


def choice(column: str, values: tuple[str, ...], name: str) -> sa.CheckConstraint:
    options = ", ".join(f"'{value}'" for value in values)
    return sa.CheckConstraint(f"{column} IN ({options})", name=name)


def set_kinds(kinds: tuple[str, ...]) -> None:
    options = ", ".join(f"'{value}'" for value in kinds)
    with op.batch_alter_table("model_versions") as batch_op:
        batch_op.drop_constraint("ck_model_versions_kind", type_="check")
        batch_op.create_check_constraint("ck_model_versions_kind", f"kind IN ({options})")


def upgrade() -> None:
    set_kinds(KINDS_V04)
    op.create_table(
        "goals",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("exercise_id", sa.String(length=36), nullable=False),
        sa.Column("equipment_id", sa.String(length=36), nullable=True),
        sa.Column("loading_convention", sa.String(length=32), nullable=False),
        sa.Column("execution", sa.String(length=32), nullable=False),
        sa.Column("goal_type", sa.String(length=32), nullable=False),
        sa.Column("target_load_kg", sa.Float(), nullable=True),
        sa.Column("target_repetitions", sa.Integer(), nullable=False),
        sa.Column("deadline", sa.Date(), nullable=True),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("planned_sessions_per_week", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        choice("loading_convention", CONVENTIONS, "ck_goals_loading_convention"),
        choice("execution", EXECUTIONS, "ck_goals_execution"),
        choice("goal_type", GOAL_TYPES, "ck_goals_goal_type"),
        choice("status", STATUSES, "ck_goals_status"),
        sa.CheckConstraint(
            "target_load_kg IS NULL OR target_load_kg >= 0", name="ck_goals_target_load"
        ),
        sa.CheckConstraint(
            "target_repetitions BETWEEN 1 AND 100", name="ck_goals_target_repetitions"
        ),
        sa.CheckConstraint("priority BETWEEN 1 AND 3", name="ck_goals_priority"),
        sa.CheckConstraint(
            "planned_sessions_per_week IS NULL OR planned_sessions_per_week BETWEEN 1 AND 14",
            name="ck_goals_planned_sessions",
        ),
        sa.CheckConstraint("revision >= 1", name="ck_goals_revision"),
        sa.ForeignKeyConstraint(["equipment_id"], ["equipment.id"]),
        sa.ForeignKeyConstraint(["exercise_id"], ["exercises.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_goals_owner", "goals", ["user_id", "status"])
    op.create_index(op.f("ix_goals_exercise_id"), "goals", ["exercise_id"])
    op.create_index(op.f("ix_goals_equipment_id"), "goals", ["equipment_id"])
    op.create_table(
        "goal_forecast_snapshots",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("goal_id", sa.String(length=36), nullable=False),
        sa.Column("model_version_id", sa.String(length=36), nullable=False),
        sa.Column("generated_on", sa.Date(), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["goal_id"], ["goals.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["model_version_id"], ["model_versions.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_goal_forecast_snapshots_goal", "goal_forecast_snapshots", ["goal_id", "generated_on"]
    )


def downgrade() -> None:
    bind = op.get_bind()

    def count(sql: str) -> int:
        return bind.execute(sa.text(sql)).scalar_one()

    goals = count("SELECT count(*) FROM goals")
    snapshots = count("SELECT count(*) FROM goal_forecast_snapshots")
    versions = count("SELECT count(*) FROM model_versions WHERE kind = 'forecast'")
    if goals or snapshots or versions:
        log.warning(
            "Downgrade to V0.3.1 drops data that V0.3.1 cannot store: %d goals, "
            "%d saved goal forecasts and %d forecast rules versions.",
            goals,
            snapshots,
            versions,
        )
    op.drop_index("ix_goal_forecast_snapshots_goal", table_name="goal_forecast_snapshots")
    op.drop_table("goal_forecast_snapshots")
    op.drop_index(op.f("ix_goals_equipment_id"), table_name="goals")
    op.drop_index(op.f("ix_goals_exercise_id"), table_name="goals")
    op.drop_index("ix_goals_owner", table_name="goals")
    op.drop_table("goals")
    op.execute("DELETE FROM model_versions WHERE kind = 'forecast'")
    set_kinds(KINDS_V03)
