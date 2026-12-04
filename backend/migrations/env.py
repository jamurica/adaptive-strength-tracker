from alembic import context
from ast_app.config import Settings
from ast_app.database import database_url, make_engine
from ast_app.models import Base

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
    engine = make_engine(settings)
    try:
        with engine.begin() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                render_as_batch=connection.dialect.name == "sqlite",
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()
