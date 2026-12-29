"""Cardio entries

Revision ID: 0013_cardio
Revises: 0012_lighter_weeks
Create Date: 2026-12-30

Adds the table of the cardio entries (DECISIONS 118). No existing row changes.

The downgrade removes it and logs how many entries are lost. No workout belongs to one.
"""

import logging

import sqlalchemy as sa
from alembic import op

log = logging.getLogger("ast.migration")

revision = "0013_cardio"
down_revision = "0012_lighter_weeks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "cardio_entries",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("performed_on", sa.Date(), nullable=False),
        sa.Column("kind", sa.String(length=32), nullable=False),
        sa.Column("duration_s", sa.Integer(), nullable=True),
        sa.Column("distance_m", sa.Integer(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("original_text", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "kind IN ('pool', 'run', 'treadmill', 'bike', 'elliptical', 'other')",
            name="ck_cardio_entries_kind",
        ),
        sa.CheckConstraint("duration_s BETWEEN 1 AND 86400", name="ck_cardio_entries_duration"),
        sa.CheckConstraint("distance_m BETWEEN 1 AND 1000000", name="ck_cardio_entries_distance"),
        sa.CheckConstraint(
            "duration_s IS NOT NULL OR distance_m IS NOT NULL", name="ck_cardio_entries_recorded"
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_cardio_entries_owner_date", "cardio_entries", ["user_id", "performed_on"])


def downgrade() -> None:
    entries = op.get_bind().execute(sa.text("SELECT count(*) FROM cardio_entries")).scalar_one()
    if entries:
        log.warning("Downgrade drops %d cardio entries.", entries)
    op.drop_index("ix_cardio_entries_owner_date", table_name="cardio_entries")
    op.drop_table("cardio_entries")
