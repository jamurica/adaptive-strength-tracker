"""PC completions: the owner's own settings

Revision ID: 0007_settings
Revises: 0006_v05a
Create Date: 2026-12-25

Adds ``user_settings`` and changes no existing row (DECISIONS 084): one row for each owner with the
limits of the muscle map, the age of a body measurement that still counts, and the usual size of a
proposed workout. An empty value means "not set": then the environment variable applies, or the
default, as before.

The downgrade drops the table and logs how many owners lose their settings.
"""

import logging

import sqlalchemy as sa
from alembic import op

log = logging.getLogger("ast.migration")

revision = "0007_settings"
down_revision = "0006_v05a"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "user_settings",
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("muscle_map_moderate_from", sa.Float(), nullable=True),
        sa.Column("muscle_map_high_above", sa.Float(), nullable=True),
        sa.Column("body_mass_max_age_days", sa.Integer(), nullable=True),
        sa.Column("default_exercises", sa.Integer(), nullable=True),
        sa.Column("default_sets", sa.Integer(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "(muscle_map_moderate_from IS NULL) = (muscle_map_high_above IS NULL)",
            name="ck_user_settings_map_pair",
        ),
        sa.CheckConstraint(
            "muscle_map_moderate_from > 0 AND muscle_map_moderate_from <= muscle_map_high_above "
            "AND muscle_map_high_above <= 1000",
            name="ck_user_settings_map_limits",
        ),
        sa.CheckConstraint(
            "body_mass_max_age_days BETWEEN 0 AND 365", name="ck_user_settings_body_mass_age"
        ),
        sa.CheckConstraint("default_exercises BETWEEN 1 AND 10", name="ck_user_settings_exercises"),
        sa.CheckConstraint("default_sets BETWEEN 1 AND 6", name="ck_user_settings_sets"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("user_id"),
    )


def downgrade() -> None:
    owners = op.get_bind().execute(sa.text("SELECT count(*) FROM user_settings")).scalar_one()
    if owners:
        log.warning(
            "Downgrade drops the settings of %d owners. The environment variables and the "
            "defaults apply again.",
            owners,
        )
    op.drop_table("user_settings")
