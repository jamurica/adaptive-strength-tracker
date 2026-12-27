"""Own training plans, stage 2: the date of a target and the hidden hints

Revision ID: 0011_plan_targets_and_hints
Revises: 0010_own_plans
Create Date: 2026-12-27

Adds the date by which the owner wants to reach the target load of a line (DECISIONS 098), and
the hints that the owner has hidden for a revision (DECISIONS 099). No existing row changes: both
columns are empty.

The downgrade drops them and logs how many dates and how many revisions with hidden hints are lost.
The targets themselves stay.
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
    op.execute("ALTER TABLE training_plan_revisions ADD COLUMN hidden_hints JSON")


def downgrade() -> None:
    def rows(table: str, column: str) -> int:
        query = f"SELECT count(*) FROM {table} WHERE {column} IS NOT NULL"
        return op.get_bind().execute(sa.text(query)).scalar_one()

    if hidden := rows("training_plan_revisions", "hidden_hints"):
        log.warning("Downgrade shows the hidden hints of %d plan revisions again.", hidden)
    op.execute("ALTER TABLE training_plan_revisions DROP COLUMN hidden_hints")
    if dates := rows("training_plan_items", "target_by"):
        log.warning("Downgrade drops the dates of %d target loads. The targets stay.", dates)
    op.execute("ALTER TABLE training_plan_items DROP COLUMN target_by")
