"""Own training plans, stage 1

Revision ID: 0010_own_plans
Revises: 0009_profiles
Create Date: 2026-12-26

Adds the plans of an owner with their revisions, modules, lines and corrected workouts, and lets a
saved proposal name the module it was made from (DECISIONS 093). No existing row changes: the new
columns of ``plan_proposals`` are empty.

The downgrade drops the tables and columns and logs how many plans, revisions and corrections are
lost. Workouts stay as they are, and so do the proposals made from a plan, as ordinary ones.
"""

import logging

import sqlalchemy as sa
from alembic import op

log = logging.getLogger("ast.migration")

revision = "0010_own_plans"
down_revision = "0009_profiles"
branch_labels = None
depends_on = None

MUSCLES = (
    "chest",
    "back",
    "lats",
    "upper_back",
    "shoulders",
    "arms",
    "biceps",
    "triceps",
    "forearms",
    "abdominals",
    "obliques",
    "lower_back",
    "traps_neck",
    "legs",
    "quadriceps",
    "hamstrings",
    "glutes",
    "adductors",
    "calves",
)
CONVENTIONS = ("total", "per_hand", "per_side", "bodyweight", "added", "assistance", "unknown")
PROPOSAL_KEY = "fk_plan_proposals_plan_revision"
PROPOSAL_INDEX = "ix_plan_proposals_plan_revision_id"


def one_of(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(f"'{value}'" for value in values)})"


def upgrade() -> None:
    op.create_table(
        "training_plans",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("activated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_training_plans_owner", "training_plans", ["user_id", "created_at"])
    op.create_index(
        "uq_training_plans_on",
        "training_plans",
        ["user_id"],
        unique=True,
        sqlite_where=sa.text("activated_at IS NOT NULL"),
        postgresql_where=sa.text("activated_at IS NOT NULL"),
    )
    op.create_table(
        "training_plan_revisions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("plan_id", sa.String(length=36), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("places", sa.JSON(), nullable=False),
        sa.Column("first_place", sa.Integer(), nullable=True),
        sa.Column("known_on", sa.Date(), nullable=True),
        sa.Column("known_workouts", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("number >= 1", name="ck_training_plan_revisions_number"),
        sa.CheckConstraint("first_place >= 0", name="ck_training_plan_revisions_first_place"),
        sa.ForeignKeyConstraint(["plan_id"], ["training_plans.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("plan_id", "number", name="uq_training_plan_revisions_number"),
    )
    op.create_table(
        "training_plan_modules",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("revision_id", sa.String(length=36), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(length=8), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=True),
        sa.CheckConstraint("position >= 0", name="ck_training_plan_modules_position"),
        sa.ForeignKeyConstraint(
            ["revision_id"], ["training_plan_revisions.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("revision_id", "position", name="uq_training_plan_modules_position"),
        sa.UniqueConstraint("revision_id", "label", name="uq_training_plan_modules_label"),
    )
    op.create_table(
        "training_plan_items",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("module_id", sa.String(length=36), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("exercise_id", sa.String(length=36), nullable=True),
        sa.Column("muscle", sa.String(length=32), nullable=True),
        sa.Column("sets", sa.Integer(), nullable=True),
        sa.Column("rep_min", sa.Integer(), nullable=True),
        sa.Column("rep_max", sa.Integer(), nullable=True),
        sa.Column("target_load_kg", sa.Float(), nullable=True),
        sa.Column("start_load_kg", sa.Float(), nullable=True),
        sa.Column("loading_convention", sa.String(length=32), nullable=True),
        sa.CheckConstraint(one_of("muscle", MUSCLES), name="ck_training_plan_items_muscle"),
        sa.CheckConstraint(
            one_of("loading_convention", CONVENTIONS), name="ck_training_plan_items_convention"
        ),
        sa.CheckConstraint("position >= 0", name="ck_training_plan_items_position"),
        sa.CheckConstraint(
            "(exercise_id IS NULL) <> (muscle IS NULL)", name="ck_training_plan_items_what"
        ),
        sa.CheckConstraint("sets BETWEEN 1 AND 10", name="ck_training_plan_items_sets"),
        sa.CheckConstraint(
            "(rep_min IS NULL) = (rep_max IS NULL)", name="ck_training_plan_items_rep_pair"
        ),
        sa.CheckConstraint(
            "rep_min >= 1 AND rep_min < rep_max AND rep_max <= 20",
            name="ck_training_plan_items_rep_range",
        ),
        sa.CheckConstraint(
            "target_load_kg BETWEEN 0 AND 1000 AND start_load_kg BETWEEN 0 AND 1000",
            name="ck_training_plan_items_loads",
        ),
        sa.CheckConstraint(
            "(target_load_kg IS NULL AND start_load_kg IS NULL) = (loading_convention IS NULL) "
            "AND (muscle IS NULL OR loading_convention IS NULL)",
            name="ck_training_plan_items_load_convention",
        ),
        sa.ForeignKeyConstraint(["module_id"], ["training_plan_modules.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["exercise_id"], ["exercises.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("module_id", "position", name="uq_training_plan_items_position"),
    )
    op.create_index("ix_training_plan_items_exercise_id", "training_plan_items", ["exercise_id"])
    op.create_table(
        "plan_workout_marks",
        sa.Column("plan_id", sa.String(length=36), nullable=False),
        sa.Column("workout_id", sa.String(length=36), nullable=False),
        sa.Column("module", sa.String(length=8), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["plan_id"], ["training_plans.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workout_id"], ["workouts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("plan_id", "workout_id"),
    )
    op.create_index("ix_plan_workout_marks_workout_id", "plan_workout_marks", ["workout_id"])
    with op.batch_alter_table("plan_proposals") as batch_op:
        batch_op.add_column(sa.Column("plan_revision_id", sa.String(length=36), nullable=True))
        batch_op.add_column(sa.Column("plan_module", sa.String(length=8), nullable=True))
        batch_op.create_foreign_key(
            PROPOSAL_KEY,
            "training_plan_revisions",
            ["plan_revision_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index(PROPOSAL_INDEX, ["plan_revision_id"])


def downgrade() -> None:
    connection = op.get_bind()

    def count(table: str) -> int:
        return connection.execute(sa.text(f"SELECT count(*) FROM {table}")).scalar_one()

    plans, revisions, marks = (
        count(name) for name in ("training_plans", "training_plan_revisions", "plan_workout_marks")
    )
    if plans:
        log.warning(
            "Downgrade drops %d own training plans with %d revisions and %d corrected workouts. "
            "The workouts and the saved proposals stay.",
            plans,
            revisions,
            marks,
        )
    with op.batch_alter_table("plan_proposals") as batch_op:
        batch_op.drop_index(PROPOSAL_INDEX)
        batch_op.drop_constraint(PROPOSAL_KEY, type_="foreignkey")
        batch_op.drop_column("plan_module")
        batch_op.drop_column("plan_revision_id")
    op.drop_index("ix_plan_workout_marks_workout_id", table_name="plan_workout_marks")
    op.drop_table("plan_workout_marks")
    op.drop_index("ix_training_plan_items_exercise_id", table_name="training_plan_items")
    op.drop_table("training_plan_items")
    op.drop_table("training_plan_modules")
    op.drop_table("training_plan_revisions")
    op.drop_index("uq_training_plans_on", table_name="training_plans")
    op.drop_index("ix_training_plans_owner", table_name="training_plans")
    op.drop_table("training_plans")
