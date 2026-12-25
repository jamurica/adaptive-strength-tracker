"""PC completions: the obliques in the muscle vocabulary

Revision ID: 0008_obliques
Revises: 0007_settings
Create Date: 2026-12-25

Adds the muscle ``obliques`` to the vocabulary, after the abdominals (DECISIONS 087). The positions of
the muscles behind it move by one; they decide only the order of lists.

The exercises of the starter catalog that clearly train the obliques get them, but only when their
muscles are still exactly those of the catalog. An exercise whose muscles were edited keeps the edit,
and an exercise that is not from the catalog is not touched. A V0.1 label "Obliques" that waits for a
review keeps waiting, and can be answered now.

The downgrade removes the muscle and every assignment of it, and logs how many were made by hand. The
exercises stay with their other muscles. No other row changes in either direction.

What the catalog says is frozen here: later edits of the catalog must not change this revision.
"""

import logging
from uuid import NAMESPACE_URL, uuid5

import sqlalchemy as sa
from alembic import op

log = logging.getLogger("ast.migration")

revision = "0008_obliques"
down_revision = "0007_settings"
branch_labels = None
depends_on = None

WEIGHTS = {"primary": 1.0, "secondary": 0.5}
# The role of the obliques, and the muscles that the exercise has in the catalog without them. The last
# three are new in the catalog. A database has them before this revision only after a downgrade.
CATALOG = {
    "hanging-knee-raise": (
        "secondary",
        {"abdominals": "primary", "hip_flexors": "primary", "forearms": "secondary"},
    ),
    "captains-chair-leg-raise": (
        "secondary",
        {"abdominals": "primary", "hip_flexors": "secondary"},
    ),
    "cable-woodchop": ("primary", {"abdominals": "secondary"}),
    "dumbbell-side-bend": ("primary", {"spinal_erectors": "secondary"}),
    "russian-twist": ("primary", {"abdominals": "secondary"}),
}

muscles = sa.table(
    "muscles",
    sa.column("id", sa.String(36)),
    sa.column("slug", sa.String(64)),
    sa.column("name", sa.String(120)),
    sa.column("muscle_group", sa.String(32)),
    sa.column("view", sa.String(32)),
    sa.column("position", sa.Integer()),
)
exercises = sa.table("exercises", sa.column("id", sa.String(36)))
assignments = sa.table(
    "exercise_muscles",
    sa.column("exercise_id", sa.String(36)),
    sa.column("muscle_id", sa.String(36)),
    sa.column("role", sa.String(32)),
    sa.column("weight", sa.Float()),
    sa.column("position", sa.Integer()),
)


def identity(kind: str, slug: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"urn:ast:{kind}:{slug}"))


OBLIQUES_ID = identity("muscle", "obliques")


def abdominals_position() -> int:
    return (
        op.get_bind()
        .execute(sa.select(muscles.c.position).where(muscles.c.slug == "abdominals"))
        .scalar_one()
    )


def stored_assignments(exercise_id: str) -> dict[str, tuple[str, float]]:
    rows = op.get_bind().execute(
        sa.select(muscles.c.slug, assignments.c.role, assignments.c.weight)
        .join_from(assignments, muscles, assignments.c.muscle_id == muscles.c.id)
        .where(assignments.c.exercise_id == exercise_id)
    )
    return {slug: (role, weight) for slug, role, weight in rows}


def upgrade() -> None:
    bind = op.get_bind()
    after = abdominals_position()
    bind.execute(
        muscles.update().where(muscles.c.position > after).values(position=muscles.c.position + 1)
    )
    bind.execute(
        muscles.insert().values(
            id=OBLIQUES_ID,
            slug="obliques",
            name="Obliques",
            muscle_group="core",
            view="front",
            position=after + 1,
        )
    )
    edited = []
    for slug, (role, others) in CATALOG.items():
        exercise_id = identity("exercise", slug)
        found = bind.execute(sa.select(exercises.c.id).where(exercises.c.id == exercise_id))
        if found.scalar() is None:
            continue
        if stored_assignments(exercise_id) != {
            muscle: (other, WEIGHTS[other]) for muscle, other in others.items()
        }:
            edited.append(slug)
            continue
        bind.execute(
            assignments.insert().values(
                exercise_id=exercise_id,
                muscle_id=OBLIQUES_ID,
                role=role,
                weight=WEIGHTS[role],
                position=sum(other == role for other in others.values()),
            )
        )
    if edited:
        log.warning(
            "These exercises have muscles of their own and did not get the obliques: %s. Add them "
            "in Administration if you want to.",
            ", ".join(edited),
        )


def downgrade() -> None:
    bind = op.get_bind()
    of_the_catalog = sa.or_(
        *(
            sa.and_(
                assignments.c.exercise_id == identity("exercise", slug),
                assignments.c.role == role,
                assignments.c.weight == WEIGHTS[role],
            )
            for slug, (role, _) in CATALOG.items()
        )
    )
    by_hand = bind.execute(
        sa.select(sa.func.count())
        .select_from(assignments)
        .where(assignments.c.muscle_id == OBLIQUES_ID, sa.not_(of_the_catalog))
    ).scalar_one()
    if by_hand:
        log.warning(
            "Downgrade removes the obliques from %d exercises where they were assigned by hand.",
            by_hand,
        )
    bind.execute(assignments.delete().where(assignments.c.muscle_id == OBLIQUES_ID))
    bind.execute(muscles.delete().where(muscles.c.id == OBLIQUES_ID))
    bind.execute(
        muscles.update()
        .where(muscles.c.position > abdominals_position())
        .values(position=muscles.c.position - 1)
    )
