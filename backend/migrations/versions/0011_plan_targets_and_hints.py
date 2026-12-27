"""Own training plans, stage 2: the date of a target

Revision ID: 0011_plan_targets_and_hints
Revises: 0010_own_plans
Create Date: 2026-12-27

Adds the date by which the owner wants to reach the target load of a line (DECISIONS 098). No
existing row changes: the new column is empty.

The downgrade drops the column and logs how many dates are lost. The targets themselves stay.
"""

import logging

import sqlalchemy as sa
from alembic import op

log = logging.getLogger("ast.migration")

revision = "0011_plan_targets_and_hints"
down_revision = "0010_own_plans"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The check belongs to the column, so SQLite adds and drops both without a copy of the table.
    op.execute(
        "ALTER TABLE training_plan_items ADD COLUMN target_by DATE "
        "CONSTRAINT ck_training_plan_items_target_by "
        "CHECK (target_by IS NULL OR target_load_kg IS NOT NULL)"
    )


def downgrade() -> None:
    dates = (
        op.get_bind()
        .execute(sa.text("SELECT count(*) FROM training_plan_items WHERE target_by IS NOT NULL"))
        .scalar_one()
    )
    if dates:
        log.warning("Downgrade drops the dates of %d target loads. The targets stay.", dates)
    op.execute("ALTER TABLE training_plan_items DROP COLUMN target_by")
