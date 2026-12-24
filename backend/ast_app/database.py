from collections.abc import Iterator
from pathlib import Path
from sqlite3 import Connection as SQLiteConnection

from fastapi import Request
from sqlalchemy import URL, Engine, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from ast_app.config import ROOT_DIR, Settings


def database_url(settings: Settings) -> URL:
    url = make_url(settings.database_url)
    if url.get_backend_name() == "sqlite" and url.database not in {None, "", ":memory:"}:
        path = (ROOT_DIR / url.database).resolve()
        return url.set(database=path.as_posix())
    return url


def make_engine(settings: Settings, *, enforce_foreign_keys: bool = True) -> Engine:
    """Create an engine. Migrations disable SQLite foreign keys while they rebuild tables.

    SQLite applies ON DELETE actions when a batch migration drops a parent table, so table
    rebuilds must run without enforcement. The migration environment checks integrity afterwards.
    """
    url = database_url(settings)
    if url.get_backend_name() != "sqlite":
        return create_engine(url)

    if url.database not in {None, "", ":memory:"}:
        Path(url.database).parent.mkdir(parents=True, exist_ok=True)

    engine = create_engine(
        url,
        connect_args={"autocommit": False, "check_same_thread": False},
        # An error names the values of the statement, such as notes. The log of a server is no place for them.
        hide_parameters=settings.mode == "hosted",
    )
    pragma = f"PRAGMA foreign_keys = {'ON' if enforce_foreign_keys else 'OFF'}"

    @event.listens_for(engine, "connect")
    def configure_foreign_keys(connection: SQLiteConnection, _record: object) -> None:
        previous = connection.autocommit
        connection.autocommit = True
        try:
            with connection:
                connection.execute(pragma)
        finally:
            connection.autocommit = previous

    return engine


def get_session(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as session:
        yield session
