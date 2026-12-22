"""V0.3.1 notebook import: personal exercise aliases

Revision ID: 0004_v031
Revises: 0003_v03
Create Date: 2026-12-22

Adds one owner-scoped table and changes no existing row:

- ``user_exercise_aliases``: names the owner confirmed for an exercise in a notebook import, so
  the next import recognizes them (DECISIONS 056). The shared catalog is not changed.

The downgrade drops the table and logs how many rows it drops.
"""

import logging

import sqlalchemy as sa
from alembic import op

log = logging.getLogger("ast.migration")

revision = "0004_v031"
down_revision = "0003_v03"
branch_labels = None
depends_on = None

TABLE = "user_exercise_aliases"


def upgrade() -> None:
    op.create_table(
        TABLE,
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("exercise_id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("normalized_name", sa.String(length=512), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["exercise_id"], ["exercises.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id", "normalized_name", name="uq_user_exercise_aliases_owner_name"
        ),
    )
    op.create_index(op.f("ix_user_exercise_aliases_exercise_id"), TABLE, ["exercise_id"])


def downgrade() -> None:
    count = op.get_bind().execute(sa.text(f"SELECT count(*) FROM {TABLE}")).scalar_one()
    if count:
        log.warning(
            "Downgrade to V0.3 drops data that V0.3 cannot store: %d personal exercise aliases.",
            count,
        )
    op.drop_index(op.f("ix_user_exercise_aliases_exercise_id"), table_name=TABLE)
    op.drop_table(TABLE)
