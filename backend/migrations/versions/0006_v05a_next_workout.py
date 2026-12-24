"""V0.5a next workout: saved proposals and the equipment types of a gym

Revision ID: 0006_v05a
Revises: 0005_v04
Create Date: 2026-12-24

Adds three tables and changes no existing row:

- ``plan_proposals``: the owner's saved proposals of the next workout (DECISIONS 070). Whether a
  proposal was trained is computed on request, never stored;
- ``plan_proposal_items``: their exercises with the targets as shown, reached only through an owned
  proposal. A swap adds a version of the position and keeps the earlier one;
- ``gym_equipment_types``: the equipment types the owner says a gym has.

``model_versions.kind`` also accepts ``planning`` for the rules ``ast-plan-v1``.

The downgrade drops the three tables and the ``planning`` rules versions, and logs how many rows it
drops.
"""

import logging

import sqlalchemy as sa
from alembic import op

log = logging.getLogger("ast.migration")

revision = "0006_v05a"
down_revision = "0005_v04"
branch_labels = None
depends_on = None

CONVENTIONS = ("total", "per_hand", "per_side", "bodyweight", "added", "assistance", "unknown")
EXECUTIONS = ("bilateral", "unilateral", "unknown")
EQUIPMENT_TYPES = (
    "barbell",
    "dumbbell",
    "kettlebell",
    "machine",
    "cable",
    "bodyweight",
    "band",
    "other",
    "unknown",
)
STATUSES = ("proposed", "accepted", "modified", "rejected", "superseded")
KINDS_V04 = ("progression", "forecast")
KINDS_V05A = ("progression", "forecast", "planning")


def choice(column: str, values: tuple[str, ...], name: str) -> sa.CheckConstraint:
    options = ", ".join(f"'{value}'" for value in values)
    return sa.CheckConstraint(f"{column} IN ({options})", name=name)


def set_kinds(kinds: tuple[str, ...]) -> None:
    options = ", ".join(f"'{value}'" for value in kinds)
    with op.batch_alter_table("model_versions") as batch_op:
        batch_op.drop_constraint("ck_model_versions_kind", type_="check")
        batch_op.create_check_constraint("ck_model_versions_kind", f"kind IN ({options})")


def upgrade() -> None:
    set_kinds(KINDS_V05A)
    op.create_table(
        "gym_equipment_types",
        sa.Column("gym_id", sa.String(length=36), nullable=False),
        sa.Column("equipment_type", sa.String(length=32), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        choice("equipment_type", EQUIPMENT_TYPES, "ck_gym_equipment_types_type"),
        sa.ForeignKeyConstraint(["gym_id"], ["gyms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("gym_id", "equipment_type"),
    )
    op.create_index(op.f("ix_gym_equipment_types_user_id"), "gym_equipment_types", ["user_id"])
    op.create_table(
        "plan_proposals",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("gym_id", sa.String(length=36), nullable=True),
        sa.Column("model_version_id", sa.String(length=36), nullable=False),
        sa.Column("generated_on", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("exercises", sa.Integer(), nullable=False),
        sa.Column("sets", sa.Integer(), nullable=False),
        sa.Column("inputs", sa.JSON(), nullable=False),
        sa.Column("explanation", sa.JSON(), nullable=False),
        sa.Column("decision_reason", sa.Text(), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        choice("status", STATUSES, "ck_plan_proposals_status"),
        sa.CheckConstraint("exercises >= 1 AND sets >= 1", name="ck_plan_proposals_size"),
        sa.ForeignKeyConstraint(["gym_id"], ["gyms.id"]),
        sa.ForeignKeyConstraint(["model_version_id"], ["model_versions.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_plan_proposals_owner", "plan_proposals", ["user_id", "created_at"])
    op.create_table(
        "plan_proposal_items",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("proposal_id", sa.String(length=36), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("place", sa.String(length=32), nullable=False),
        sa.Column("exercise_id", sa.String(length=36), nullable=False),
        sa.Column("equipment_id", sa.String(length=36), nullable=True),
        sa.Column("loading_convention", sa.String(length=32), nullable=False),
        sa.Column("execution", sa.String(length=32), nullable=False),
        sa.Column("sets", sa.Integer(), nullable=False),
        sa.Column("rep_min", sa.Integer(), nullable=False),
        sa.Column("rep_max", sa.Integer(), nullable=False),
        sa.Column("target_reps", sa.Integer(), nullable=True),
        sa.Column("load_kg", sa.Float(), nullable=True),
        sa.Column("target_rir", sa.Float(), nullable=False),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.Column("reasons", sa.JSON(), nullable=False),
        sa.Column("substitutes", sa.JSON(), nullable=False),
        sa.Column("avoided", sa.Boolean(), nullable=False),
        choice("loading_convention", CONVENTIONS, "ck_plan_proposal_items_convention"),
        choice("execution", EXECUTIONS, "ck_plan_proposal_items_execution"),
        sa.CheckConstraint(
            "position >= 0 AND version >= 0", name="ck_plan_proposal_items_position"
        ),
        sa.CheckConstraint("sets >= 1", name="ck_plan_proposal_items_sets"),
        sa.CheckConstraint(
            "rep_min >= 1 AND rep_min < rep_max AND rep_max <= 20",
            name="ck_plan_proposal_items_rep_range",
        ),
        sa.CheckConstraint("load_kg >= 0", name="ck_plan_proposal_items_load"),
        sa.CheckConstraint(
            "target_rir BETWEEN 0 AND 10 AND target_rir * 2 = CAST(target_rir * 2 AS INTEGER)",
            name="ck_plan_proposal_items_target_rir",
        ),
        sa.ForeignKeyConstraint(["equipment_id"], ["equipment.id"]),
        sa.ForeignKeyConstraint(["exercise_id"], ["exercises.id"]),
        sa.ForeignKeyConstraint(["proposal_id"], ["plan_proposals.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "proposal_id", "position", "version", name="uq_plan_proposal_items_version"
        ),
    )
    op.create_index(
        op.f("ix_plan_proposal_items_exercise_id"), "plan_proposal_items", ["exercise_id"]
    )
    op.create_index(
        op.f("ix_plan_proposal_items_equipment_id"), "plan_proposal_items", ["equipment_id"]
    )


def downgrade() -> None:
    bind = op.get_bind()

    def count(sql: str) -> int:
        return bind.execute(sa.text(sql)).scalar_one()

    proposals = count("SELECT count(*) FROM plan_proposals")
    types = count("SELECT count(*) FROM gym_equipment_types")
    versions = count("SELECT count(*) FROM model_versions WHERE kind = 'planning'")
    if proposals or types or versions:
        log.warning(
            "Downgrade to V0.4 drops data that V0.4 cannot store: %d saved workout proposals, "
            "%d equipment types of gyms and %d planning rules versions.",
            proposals,
            types,
            versions,
        )
    op.drop_index(op.f("ix_plan_proposal_items_equipment_id"), table_name="plan_proposal_items")
    op.drop_index(op.f("ix_plan_proposal_items_exercise_id"), table_name="plan_proposal_items")
    op.drop_table("plan_proposal_items")
    op.drop_index("ix_plan_proposals_owner", table_name="plan_proposals")
    op.drop_table("plan_proposals")
    op.drop_index(op.f("ix_gym_equipment_types_user_id"), table_name="gym_equipment_types")
    op.drop_table("gym_equipment_types")
    op.execute("DELETE FROM model_versions WHERE kind = 'planning'")
    set_kinds(KINDS_V04)
