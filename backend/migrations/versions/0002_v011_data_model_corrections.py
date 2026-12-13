"""V0.1.1 data-model corrections

Adds per-exercise discomfort, the muscle vocabulary and exercise–muscle matrix, body
measurements and RIR in 0.5 steps. Muscle labels from the V0.1 JSON columns move into the
matrix. Labels that cannot be mapped unambiguously stay on the exercise for review and are
reported. The vocabulary and synonym tables are frozen here on purpose: later edits to the
application must not change what this revision does.

Revision ID: 0002_v011
Revises: 0001_v01
Create Date: 2026-12-13
"""

import logging
import unicodedata
from uuid import NAMESPACE_URL, uuid5

import sqlalchemy as sa
from alembic import op

revision = "0002_v011"
down_revision = "0001_v01"
branch_labels = None
depends_on = None

log = logging.getLogger("ast.migration")

# slug, display name, group, view for the future SVG map. List order is the display order.
MUSCLES_V1 = (
    ("pectorals", "Pectorals", "chest", "front"),
    ("anterior_deltoids", "Anterior deltoids", "shoulders", "front"),
    ("lateral_deltoids", "Lateral deltoids", "shoulders", "both"),
    ("posterior_deltoids", "Posterior deltoids", "shoulders", "back"),
    ("rotator_cuff", "Rotator cuff", "shoulders", "back"),
    ("biceps", "Biceps", "arms", "front"),
    ("triceps", "Triceps", "arms", "back"),
    ("forearms", "Forearms", "arms", "both"),
    ("abdominals", "Abdominals", "core", "front"),
    ("hip_flexors", "Hip flexors", "hips", "front"),
    ("glutes", "Glutes", "hips", "back"),
    ("abductors", "Abductors", "hips", "both"),
    ("adductors", "Adductors", "legs", "front"),
    ("quadriceps", "Quadriceps", "legs", "front"),
    ("hamstrings", "Hamstrings", "legs", "back"),
    ("calves", "Calves", "legs", "back"),
    ("lats", "Lats", "back", "back"),
    ("upper_back", "Upper back", "back", "back"),
    ("trapezius", "Trapezius", "back", "back"),
    ("spinal_erectors", "Spinal erectors", "back", "back"),
    ("neck", "Neck", "neck", "both"),
)
# Unambiguous alternative spellings, including the free-exercise-db names.
SYNONYMS_V1 = {
    "pectorals": ("pecs", "pectoral", "chest", "pectoralis major"),
    "anterior_deltoids": ("anterior deltoid", "front delts", "front deltoid", "front deltoids"),
    "lateral_deltoids": (
        "lateral deltoid",
        "side delts",
        "side deltoids",
        "middle deltoids",
        "medial deltoids",
    ),
    "posterior_deltoids": ("posterior deltoid", "rear delts", "rear deltoid", "rear deltoids"),
    "biceps": ("biceps brachii",),
    "triceps": ("triceps brachii",),
    "forearms": ("forearm",),
    "abdominals": ("abs", "rectus abdominis"),
    "hip_flexors": ("hip flexor", "iliopsoas"),
    "glutes": ("gluteus maximus", "gluteals"),
    "abductors": ("hip abductors",),
    "adductors": ("hip adductors",),
    "quadriceps": ("quads",),
    "calves": ("calf",),
    "lats": ("latissimus dorsi",),
    "upper_back": ("middle back", "mid back", "rhomboids"),
    "trapezius": ("traps",),
    "spinal_erectors": ("erector spinae", "lower back"),
}
# Labels naming a region that spans several vocabulary muscles.
AMBIGUOUS_V1 = frozenset(
    {
        "shoulders",
        "shoulder",
        "deltoids",
        "deltoid",
        "delts",
        "back",
        "arms",
        "legs",
        "core",
        "trunk",
        "hips",
        "upper body",
        "lower body",
        "full body",
    }
)
DEFAULT_WEIGHTS = {"primary": 1.0, "secondary": 0.5}
RIR_CHECK_V01 = "rir BETWEEN 0 AND 10"
RIR_CHECK_V011 = "rir BETWEEN 0 AND 10 AND rir * 2 = CAST(rir * 2 AS INTEGER)"
CIRCUMFERENCES = ("neck_cm", "chest_cm", "waist_cm", "hips_cm", "arm_cm", "thigh_cm", "calf_cm")
COUNTED_TABLES = (
    "users",
    "exercises",
    "exercise_aliases",
    "exercise_requests",
    "gyms",
    "equipment",
    "workouts",
    "readiness_logs",
    "workout_exercises",
    "workout_sets",
)

# Column order of the V0.1 exercises table, restored by the downgrade.
EXERCISE_COLUMNS_V01 = (
    "id",
    "canonical_name",
    "category",
    "movement_pattern",
    "primary_muscles",
    "secondary_muscles",
    "equipment_type",
    "mechanics",
    "execution",
    "loading_convention",
    "description",
    "status",
    "source",
    "merged_into_id",
    "created_at",
)
exercises_v01 = sa.table(
    "exercises",
    sa.column("id", sa.String(36)),
    sa.column("canonical_name", sa.String(120)),
    sa.column("primary_muscles", sa.JSON()),
    sa.column("secondary_muscles", sa.JSON()),
    sa.column("unmapped_muscle_labels", sa.JSON()),
)
muscles_table = sa.table(
    "muscles",
    sa.column("id", sa.String(36)),
    sa.column("slug", sa.String(64)),
    sa.column("name", sa.String(120)),
    sa.column("muscle_group", sa.String(32)),
    sa.column("view", sa.String(32)),
    sa.column("position", sa.Integer()),
)
exercise_muscles_table = sa.table(
    "exercise_muscles",
    sa.column("exercise_id", sa.String(36)),
    sa.column("muscle_id", sa.String(36)),
    sa.column("role", sa.String(32)),
    sa.column("weight", sa.Float()),
    sa.column("position", sa.Integer()),
    sa.column("source_label", sa.String(120)),
)


def normalize(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value.casefold())
    characters = (
        character if character.isalnum() else " "
        for character in folded
        if not unicodedata.category(character).startswith("M")
    )
    return " ".join("".join(characters).split())


def muscle_id(slug: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"urn:ast:muscle:{slug}"))


def label_index() -> dict[str, str]:
    index: dict[str, str] = {}
    for slug, name, _group, _view in MUSCLES_V1:
        for spelling in (slug, name, *SYNONYMS_V1.get(slug, ())):
            key = normalize(spelling)
            if index.setdefault(key, slug) != slug:
                raise RuntimeError(f"Muscle spelling {spelling!r} maps to two vocabulary entries.")
    return index


def prepare_sqlite() -> None:
    if op.get_context().as_sql:
        raise RuntimeError("Migration 0002 converts stored data and needs a database connection.")
    bind = op.get_bind()
    if bind.dialect.name == "sqlite" and bind.exec_driver_sql("PRAGMA foreign_keys").scalar():
        raise RuntimeError(
            "Migration 0002 rebuilds SQLite tables. Run it through the project's Alembic "
            "environment, which disables foreign-key enforcement and checks integrity afterwards."
        )


def row_counts() -> dict[str, int]:
    bind = op.get_bind()
    return {
        name: bind.execute(sa.text(f"SELECT count(*) FROM {name}")).scalar_one()
        for name in COUNTED_TABLES
    }


def verify_counts(before: dict[str, int]) -> None:
    after = row_counts()
    if after != before:
        changed = {
            name: (before[name], after[name]) for name in before if before[name] != after[name]
        }
        raise RuntimeError(f"Row counts changed during migration 0002: {changed}")


def migrate_muscle_labels() -> None:
    bind = op.get_bind()
    index = label_index()
    rows = bind.execute(
        sa.select(
            exercises_v01.c.id,
            exercises_v01.c.canonical_name,
            exercises_v01.c.primary_muscles,
            exercises_v01.c.secondary_muscles,
        ).order_by(exercises_v01.c.canonical_name, exercises_v01.c.id)
    ).all()
    mapped_total = 0
    unmapped_total = 0
    for exercise_id, exercise_name, primary, secondary in rows:
        assigned: set[str] = set()
        unmapped: list[dict] = []
        for role, labels in (("primary", primary or []), ("secondary", secondary or [])):
            for position, label in enumerate(labels):
                key = normalize(label)
                slug = index.get(key)
                if slug is None or slug in assigned:
                    reason = (
                        "duplicate"
                        if slug is not None
                        else "ambiguous"
                        if key in AMBIGUOUS_V1
                        else "unrecognized"
                    )
                    unmapped.append(
                        {"label": label, "role": role, "position": position, "reason": reason}
                    )
                    log.warning(
                        "Exercise %r (%s): %s muscle label %r was not mapped (%s). "
                        "It is kept in unmapped_muscle_labels for review.",
                        exercise_name,
                        exercise_id,
                        role,
                        label,
                        reason,
                    )
                    continue
                assigned.add(slug)
                bind.execute(
                    exercise_muscles_table.insert().values(
                        exercise_id=exercise_id,
                        muscle_id=muscle_id(slug),
                        role=role,
                        weight=DEFAULT_WEIGHTS[role],
                        position=position,
                        source_label=label,
                    )
                )
                mapped_total += 1
                display = next(name for entry, name, *_ in MUSCLES_V1 if entry == slug)
                if label != display:
                    log.info("Exercise %r: mapped label %r to %s.", exercise_name, label, slug)
        if unmapped:
            unmapped_total += len(unmapped)
            bind.execute(
                exercises_v01.update()
                .where(exercises_v01.c.id == exercise_id)
                .values(unmapped_muscle_labels=unmapped)
            )
    level = logging.WARNING if unmapped_total else logging.INFO
    log.log(
        level,
        "Migration 0002 mapped %d muscle labels across %d exercises; %d unmapped labels were kept "
        "for review. List them with: python -m ast_app.muscles",
        mapped_total,
        len(rows),
        unmapped_total,
    )


def upgrade() -> None:
    prepare_sqlite()
    before = row_counts()

    op.create_table(
        "muscles",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("muscle_group", sa.String(length=32), nullable=False),
        sa.Column("view", sa.String(length=32), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "muscle_group IN ('chest', 'shoulders', 'arms', 'core', 'back', 'hips', 'legs', "
            "'neck')",
            name="ck_muscles_group",
        ),
        sa.CheckConstraint("view IN ('front', 'back', 'both')", name="ck_muscles_view"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.bulk_insert(
        muscles_table,
        [
            {
                "id": muscle_id(slug),
                "slug": slug,
                "name": name,
                "muscle_group": group,
                "view": view,
                "position": position,
            }
            for position, (slug, name, group, view) in enumerate(MUSCLES_V1)
        ],
    )
    op.create_table(
        "exercise_muscles",
        sa.Column("exercise_id", sa.String(length=36), nullable=False),
        sa.Column("muscle_id", sa.String(length=36), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("weight", sa.Float(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("source_label", sa.String(length=120), nullable=True),
        sa.CheckConstraint("position >= 0", name="ck_exercise_muscles_position"),
        sa.CheckConstraint("role IN ('primary', 'secondary')", name="ck_exercise_muscles_role"),
        sa.CheckConstraint("weight > 0 AND weight <= 1", name="ck_exercise_muscles_weight"),
        sa.ForeignKeyConstraint(["exercise_id"], ["exercises.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["muscle_id"], ["muscles.id"]),
        sa.PrimaryKeyConstraint("exercise_id", "muscle_id"),
    )
    with op.batch_alter_table("exercise_muscles") as batch_op:
        batch_op.create_index(
            batch_op.f("ix_exercise_muscles_muscle_id"), ["muscle_id"], unique=False
        )

    with op.batch_alter_table("exercises") as batch_op:
        batch_op.add_column(
            sa.Column(
                "unmapped_muscle_labels",
                sa.JSON(),
                server_default=sa.text("'[]'"),
                nullable=False,
            )
        )
    migrate_muscle_labels()
    with op.batch_alter_table("exercises") as batch_op:
        batch_op.drop_column("primary_muscles")
        batch_op.drop_column("secondary_muscles")

    with op.batch_alter_table("workout_exercises") as batch_op:
        batch_op.add_column(sa.Column("discomfort", sa.Integer(), nullable=True))
        batch_op.create_check_constraint(
            "ck_workout_exercises_discomfort", "discomfort BETWEEN 0 AND 5"
        )

    with op.batch_alter_table("workout_sets") as batch_op:
        batch_op.drop_constraint("ck_workout_sets_rir", type_="check")
        batch_op.alter_column(
            "rir", existing_type=sa.Integer(), type_=sa.Float(), existing_nullable=True
        )
        batch_op.create_check_constraint("ck_workout_sets_rir", RIR_CHECK_V011)

    op.create_table(
        "body_measurements",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("measured_on", sa.Date(), nullable=False),
        sa.Column("body_mass_kg", sa.Float(), nullable=True),
        *(sa.Column(name, sa.Float(), nullable=True) for name in CIRCUMFERENCES),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "body_mass_kg > 0 AND body_mass_kg <= 500", name="ck_body_measurements_mass"
        ),
        *(
            sa.CheckConstraint(f"{name} > 0 AND {name} <= 300", name=f"ck_body_measurements_{name}")
            for name in CIRCUMFERENCES
        ),
        sa.CheckConstraint(
            " OR ".join(f"{name} IS NOT NULL" for name in ("body_mass_kg", *CIRCUMFERENCES)),
            name="ck_body_measurements_any_value",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "measured_on", name="uq_body_measurements_owner_date"),
    )
    verify_counts(before)


def restore_muscle_labels() -> None:
    bind = op.get_bind()
    assignments: dict[str, list[tuple[str, int, int, str]]] = {}
    # Migrated rows restore their original V0.1 spelling. Rows assigned later use the
    # vocabulary display name.
    for exercise_id, role, position, name in bind.execute(
        sa.text(
            "SELECT em.exercise_id, em.role, em.position, coalesce(em.source_label, m.name) "
            "FROM exercise_muscles em JOIN muscles m ON m.id = em.muscle_id"
        )
    ):
        # Mapped labels sort before unmapped labels sharing a position.
        assignments.setdefault(exercise_id, []).append((role, position, 0, name))
    for exercise_id, unmapped in bind.execute(
        sa.select(exercises_v01.c.id, exercises_v01.c.unmapped_muscle_labels)
    ):
        for entry in unmapped or []:
            assignments.setdefault(exercise_id, []).append(
                (entry["role"], int(entry.get("position", 0)), 1, entry["label"])
            )
    for exercise_id, labels in assignments.items():
        ordered = sorted(labels, key=lambda item: (item[1], item[2]))
        bind.execute(
            exercises_v01.update()
            .where(exercises_v01.c.id == exercise_id)
            .values(
                primary_muscles=[label for role, *_, label in ordered if role == "primary"],
                secondary_muscles=[label for role, *_, label in ordered if role == "secondary"],
            )
        )


def downgrade() -> None:
    prepare_sqlite()
    bind = op.get_bind()
    half_steps = bind.execute(
        sa.text(
            "SELECT count(*) FROM workout_sets WHERE rir IS NOT NULL AND rir != CAST(rir AS INTEGER)"
        )
    ).scalar_one()
    if half_steps:
        raise RuntimeError(
            f"{half_steps} sets record half-step RIR, which the V0.1 schema cannot store. "
            "Back up the database, export AST CSV v2, and change or clear those values before "
            "downgrading. Nothing was changed."
        )
    discomfort = bind.execute(
        sa.text("SELECT count(*) FROM workout_exercises WHERE discomfort IS NOT NULL")
    ).scalar_one()
    measurements = bind.execute(sa.text("SELECT count(*) FROM body_measurements")).scalar_one()
    custom_weights = bind.execute(
        sa.text(
            "SELECT count(*) FROM exercise_muscles WHERE "
            "(role = 'primary' AND weight != 1.0) OR (role = 'secondary' AND weight != 0.5)"
        )
    ).scalar_one()
    if discomfort or measurements or custom_weights:
        log.warning(
            "Downgrade to V0.1 drops data that V0.1 cannot store: %d exercise discomfort values, "
            "%d body measurements and %d non-default muscle weights.",
            discomfort,
            measurements,
            custom_weights,
        )
    before = row_counts()

    op.drop_table("body_measurements")

    with op.batch_alter_table("workout_sets") as batch_op:
        batch_op.drop_constraint("ck_workout_sets_rir", type_="check")
        batch_op.alter_column(
            "rir", existing_type=sa.Float(), type_=sa.Integer(), existing_nullable=True
        )
        batch_op.create_check_constraint("ck_workout_sets_rir", RIR_CHECK_V01)

    with op.batch_alter_table("workout_exercises") as batch_op:
        batch_op.drop_constraint("ck_workout_exercises_discomfort", type_="check")
        batch_op.drop_column("discomfort")

    with op.batch_alter_table("exercises") as batch_op:
        batch_op.add_column(
            sa.Column("primary_muscles", sa.JSON(), server_default=sa.text("'[]'"), nullable=True)
        )
        batch_op.add_column(
            sa.Column("secondary_muscles", sa.JSON(), server_default=sa.text("'[]'"), nullable=True)
        )
    restore_muscle_labels()
    # The rebuild restores the full V0.1 column order, so positional INSERT statements written
    # for V0.1 keep working.
    with op.batch_alter_table("exercises", partial_reordering=[EXERCISE_COLUMNS_V01]) as batch_op:
        batch_op.alter_column(
            "primary_muscles", existing_type=sa.JSON(), nullable=False, server_default=None
        )
        batch_op.alter_column(
            "secondary_muscles", existing_type=sa.JSON(), nullable=False, server_default=None
        )
        batch_op.drop_column("unmapped_muscle_labels")

    with op.batch_alter_table("exercise_muscles") as batch_op:
        batch_op.drop_index(batch_op.f("ix_exercise_muscles_muscle_id"))
    op.drop_table("exercise_muscles")
    op.drop_table("muscles")
    verify_counts(before)
