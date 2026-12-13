from alembic import context
from ast_app.config import Settings
from ast_app.database import database_url, make_engine
from ast_app.models import Base
from sqlalchemy import text

settings = context.config.attributes.get("settings") or Settings()
target_metadata = Base.metadata

if context.is_offline_mode():
    context.configure(
        url=database_url(settings),
        target_metadata=target_metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    # SQLite batch operations rebuild tables. With enforcement on, dropping a rebuilt parent
    # table would cascade-delete child rows, so migrations run without enforcement and the
    # result is checked before the transaction commits.
    engine = make_engine(settings, enforce_foreign_keys=False)
    try:
        with engine.begin() as connection:
            is_sqlite = connection.dialect.name == "sqlite"
            # Violations that exist beforehand would otherwise be reported as caused by the
            # migration, so they are refused up front with their own message.
            if is_sqlite and (
                existing := connection.execute(text("PRAGMA foreign_key_check")).all()
            ):
                tables = ", ".join(sorted({row[0] for row in existing}))
                raise RuntimeError(
                    f"The database already has {len(existing)} foreign-key violations "
                    f"(tables: {tables}) before migrating. Restore a backup or repair those "
                    "rows first. Nothing was changed."
                )
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                render_as_batch=is_sqlite,
            )
            with context.begin_transaction():
                context.run_migrations()
            if is_sqlite:
                violations = connection.execute(text("PRAGMA foreign_key_check")).all()
                if violations:
                    raise RuntimeError(
                        f"Migration left {len(violations)} foreign-key violations; rolled back."
                    )
    finally:
        engine.dispose()
