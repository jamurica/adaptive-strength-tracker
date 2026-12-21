"""V0.3 adaptive progression: saved next-session targets and their outcomes

Revision ID: 0003_v03
Revises: 0002_v011
Create Date: 2026-12-21

Adds four tables and changes no existing row:

- ``model_versions``: shared reference data, one row per rules version with its configuration
  and hash (DECISIONS 052);
- ``progression_rep_ranges``: the owner's repetition range per exercise;
- ``recommendations``: saved targets with the snapshot of their inputs (DECISIONS 047);
- ``recommendation_outcomes``: the stored outcome and manual decision of a saved target.

The downgrade drops the four tables and logs how many rows it drops.
"""

import logging

import sqlalchemy as sa
from alembic import op

log = logging.getLogger("ast.migration")

revision = "0003_v03"
down_revision = "0002_v011"
branch_labels = None
depends_on = None

TABLES = ("recommendation_outcomes", "recommendations", "progression_rep_ranges", "model_versions")
CONVENTIONS = ("total", "per_hand", "per_side", "bodyweight", "added", "assistance", "unknown")
EXECUTIONS = ("bilateral", "unilateral", "unknown")
# Saved targets only: insufficient data and unavailable groups have no target to save.
ACTIONS = (
    "hold_discomfort",
    "recalibrate_break",
    "recalibrate",
    "hold_effort",
    "increase_load",
    "top_no_load",
    "decrease_load",
    "hold_decline",
    "hold_single_weaker",
    "increase_reps",
    "hold_after_gap",
)
RANGE_SOURCES = ("user", "exercise_default", "default")
STATUSES = ("open", "evaluated", "superseded")
DECISIONS = ("followed", "modified", "not_followed")
RESULTS = ("met", "partly_met", "missed", "not_comparable")
REP_RANGE_CHECK = "{low} >= 1 AND {low} < {high} AND {high} <= 20"
TARGET_RIR_CHECK = (
    "target_rir BETWEEN 0 AND 10 AND target_rir * 2 = CAST(target_rir * 2 AS INTEGER)"
)


def choice(column: str, values: tuple[str, ...], name: str) -> sa.CheckConstraint:
    options = ", ".join(f"'{value}'" for value in values)
    return sa.CheckConstraint(f"{column} IN ({options})", name=name)


def upgrade() -> None:
    op.create_table(
        "model_versions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("version", sa.String(length=64), nullable=False),
        sa.Column("kind", sa.String(length=32), nullable=False),
        sa.Column("config", sa.JSON(), nullable=False),
        sa.Column("config_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        choice("kind", ("progression",), "ck_model_versions_kind"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("version"),
    )
    op.create_table(
        "progression_rep_ranges",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("exercise_id", sa.String(length=36), nullable=False),
        sa.Column("rep_min", sa.Integer(), nullable=False),
        sa.Column("rep_max", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            REP_RANGE_CHECK.format(low="rep_min", high="rep_max"),
            name="ck_progression_rep_ranges_bounds",
        ),
        sa.ForeignKeyConstraint(["exercise_id"], ["exercises.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "exercise_id", name="uq_progression_rep_ranges_owner"),
    )
    op.create_index(
        op.f("ix_progression_rep_ranges_exercise_id"),
        "progression_rep_ranges",
        ["exercise_id"],
        unique=False,
    )
    op.create_table(
        "recommendations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("model_version_id", sa.String(length=36), nullable=False),
        sa.Column("exercise_id", sa.String(length=36), nullable=False),
        sa.Column("equipment_id", sa.String(length=36), nullable=True),
        sa.Column("loading_convention", sa.String(length=32), nullable=False),
        sa.Column("execution", sa.String(length=32), nullable=False),
        sa.Column("generated_on", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("action", sa.String(length=32), nullable=False),
        sa.Column("load_kg", sa.Float(), nullable=True),
        sa.Column("rep_min", sa.Integer(), nullable=False),
        sa.Column("rep_max", sa.Integer(), nullable=False),
        sa.Column("rep_range_source", sa.String(length=32), nullable=False),
        sa.Column("target_reps", sa.Integer(), nullable=False),
        sa.Column("sets", sa.Integer(), nullable=False),
        sa.Column("target_rir", sa.Float(), nullable=False),
        sa.Column("warm_ups", sa.JSON(), nullable=False),
        sa.Column("explanation", sa.JSON(), nullable=False),
        sa.Column("inputs", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        choice("loading_convention", CONVENTIONS, "ck_recommendations_loading_convention"),
        choice("execution", EXECUTIONS, "ck_recommendations_execution"),
        choice("status", STATUSES, "ck_recommendations_status"),
        choice("action", ACTIONS, "ck_recommendations_action"),
        choice("rep_range_source", RANGE_SOURCES, "ck_recommendations_rep_range_source"),
        sa.CheckConstraint(
            REP_RANGE_CHECK.format(low="rep_min", high="rep_max"),
            name="ck_recommendations_rep_range",
        ),
        sa.CheckConstraint("load_kg >= 0", name="ck_recommendations_load"),
        sa.CheckConstraint("sets >= 1", name="ck_recommendations_sets"),
        sa.CheckConstraint("target_reps >= 1", name="ck_recommendations_target_reps"),
        sa.CheckConstraint(TARGET_RIR_CHECK, name="ck_recommendations_target_rir"),
        sa.ForeignKeyConstraint(["equipment_id"], ["equipment.id"]),
        sa.ForeignKeyConstraint(["exercise_id"], ["exercises.id"]),
        sa.ForeignKeyConstraint(["model_version_id"], ["model_versions.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_recommendations_owner_date",
        "recommendations",
        ["user_id", "generated_on"],
        unique=False,
    )
    op.create_index(
        "ix_recommendations_owner_exercise",
        "recommendations",
        ["user_id", "exercise_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_recommendations_exercise_id"), "recommendations", ["exercise_id"], unique=False
    )
    op.create_index(
        op.f("ix_recommendations_equipment_id"), "recommendations", ["equipment_id"], unique=False
    )
    op.create_table(
        "recommendation_outcomes",
        sa.Column("recommendation_id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("workout_id", sa.String(length=36), nullable=True),
        sa.Column("performed_on", sa.Date(), nullable=True),
        sa.Column("computed_decision", sa.String(length=32), nullable=True),
        sa.Column("manual_decision", sa.String(length=32), nullable=True),
        sa.Column("result", sa.String(length=32), nullable=True),
        sa.Column("actual", sa.JSON(), nullable=True),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
        choice("computed_decision", DECISIONS, "ck_recommendation_outcomes_computed_decision"),
        choice("manual_decision", DECISIONS, "ck_recommendation_outcomes_manual_decision"),
        choice("result", RESULTS, "ck_recommendation_outcomes_result"),
        sa.CheckConstraint(
            "(computed_decision IS NULL) = (result IS NULL)",
            name="ck_recommendation_outcomes_computed",
        ),
        sa.ForeignKeyConstraint(["recommendation_id"], ["recommendations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["workout_id"], ["workouts.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("recommendation_id"),
    )
    op.create_index(
        op.f("ix_recommendation_outcomes_workout_id"),
        "recommendation_outcomes",
        ["workout_id"],
        unique=False,
    )


def downgrade() -> None:
    bind = op.get_bind()
    counts = {
        name: bind.execute(sa.text(f"SELECT count(*) FROM {name}")).scalar_one() for name in TABLES
    }
    if any(counts.values()):
        log.warning(
            "Downgrade to V0.2 drops data that V0.2 cannot store: %d saved targets, %d stored "
            "outcomes, %d personal repetition ranges and %d rules versions.",
            counts["recommendations"],
            counts["recommendation_outcomes"],
            counts["progression_rep_ranges"],
            counts["model_versions"],
        )
    op.drop_index(
        op.f("ix_recommendation_outcomes_workout_id"), table_name="recommendation_outcomes"
    )
    op.drop_table("recommendation_outcomes")
    op.drop_index(op.f("ix_recommendations_equipment_id"), table_name="recommendations")
    op.drop_index(op.f("ix_recommendations_exercise_id"), table_name="recommendations")
    op.drop_index("ix_recommendations_owner_exercise", table_name="recommendations")
    op.drop_index("ix_recommendations_owner_date", table_name="recommendations")
    op.drop_table("recommendations")
    op.drop_index(
        op.f("ix_progression_rep_ranges_exercise_id"), table_name="progression_rep_ranges"
    )
    op.drop_table("progression_rep_ranges")
    op.drop_table("model_versions")
