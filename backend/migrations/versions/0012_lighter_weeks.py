"""Lighter weeks that the owner switches on

Revision ID: 0012_lighter_weeks
Revises: 0011_plan_targets_and_hints
Create Date: 2026-12-27

Adds the table of the lighter weeks and two empty columns in the settings, for the shares of the
ordinary load and sets (DECISIONS 105). No existing row changes.

The downgrade removes them and logs how many weeks are lost. The workouts of those weeks stay and
count as ordinary ones from then on.
"""

import logging

import sqlalchemy as sa
from alembic import op

log = logging.getLogger("ast.migration")

revision = "0012_lighter_weeks"
down_revision = "0011_plan_targets_and_hints"
branch_labels = None
depends_on = None

SHARES = (
    ("lighter_load_percent", "ck_user_settings_lighter_load", "50 AND 95"),
    ("lighter_sets_percent", "ck_user_settings_lighter_sets", "30 AND 80"),
)


def upgrade() -> None:
    op.create_table(
        "lighter_weeks",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "ends_on >= starts_on AND julianday(ends_on) - julianday(starts_on) <= 6",
            name="ck_lighter_weeks_days",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "starts_on", name="uq_lighter_weeks_owner_start"),
    )
    for column, check, limits in SHARES:
        # The check belongs to the column, so SQLite adds and drops both without a copy of the table.
        op.execute(
            f"ALTER TABLE user_settings ADD COLUMN {column} INTEGER "
            f"CONSTRAINT {check} CHECK ({column} BETWEEN {limits})"
        )


def downgrade() -> None:
    def count(query: str) -> int:
        return op.get_bind().execute(sa.text(query)).scalar_one()

    own = " OR ".join(f"{column} IS NOT NULL" for column, _check, _limits in SHARES)
    if owners := count(f"SELECT count(*) FROM user_settings WHERE {own}"):
        log.warning("Downgrade drops the own shares of a lighter week of %d owners.", owners)
    for column, _check, _limits in reversed(SHARES):
        op.execute(f"ALTER TABLE user_settings DROP COLUMN {column}")
    if weeks := count("SELECT count(*) FROM lighter_weeks"):
        log.warning(
            "Downgrade drops %d lighter weeks. Their workouts stay and count as ordinary ones.",
            weeks,
        )
    op.drop_table("lighter_weeks")
