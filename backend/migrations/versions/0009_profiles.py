"""V0.5b training profiles: the owner's choice

Revision ID: 0009_profiles
Revises: 0008_obliques
Create Date: 2026-12-26

Adds ``user_settings.training_profile`` and changes no existing row (DECISIONS 089). An empty value
means "not chosen": then the environment variable applies, or Hybrid, which gives the results from
before the profiles.

The downgrade drops the column and logs how many owners lose their choice. Targets and proposals
that were saved under a profile stay, with the rules that made them.
"""

import logging

import sqlalchemy as sa
from alembic import op

log = logging.getLogger("ast.migration")

revision = "0009_profiles"
down_revision = "0008_obliques"
branch_labels = None
depends_on = None

NAMES = ("hybrid", "strength", "hypertrophy", "maintenance")
CHECK = "ck_user_settings_profile"


def upgrade() -> None:
    options = ", ".join(f"'{name}'" for name in NAMES)
    with op.batch_alter_table("user_settings") as batch_op:
        batch_op.add_column(sa.Column("training_profile", sa.String(length=32), nullable=True))
        batch_op.create_check_constraint(CHECK, f"training_profile IN ({options})")


def downgrade() -> None:
    owners = (
        op.get_bind()
        .execute(sa.text("SELECT count(*) FROM user_settings WHERE training_profile IS NOT NULL"))
        .scalar_one()
    )
    if owners:
        log.warning(
            "Downgrade drops the training profile of %d owners. The rules from before the "
            "profiles apply again. Saved targets and proposals stay as they are.",
            owners,
        )
    with op.batch_alter_table("user_settings") as batch_op:
        batch_op.drop_constraint(CHECK, type_="check")
        batch_op.drop_column("training_profile")
