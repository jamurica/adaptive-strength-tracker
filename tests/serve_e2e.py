import os
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.seed import seed_catalog
from sqlalchemy.orm import Session

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "scripts"))

from server_lifecycle import exit_on_stop_signals, serve, server_folder  # noqa: E402


def main() -> None:
    exit_on_stop_signals()
    with server_folder("ast-e2e-") as directory:
        path = (directory / "synthetic-browser-history.sqlite3").as_posix()
        os.environ["AST_DATABASE_URL"] = f"sqlite:///{path}"
        settings = Settings()
        migration = Config(str(ROOT_DIR / "alembic.ini"))
        migration.attributes["settings"] = settings
        command.upgrade(migration, "head")

        engine = make_engine(settings)
        try:
            with Session(engine) as session, session.begin():
                seed_catalog(session)
        finally:
            engine.dispose()

        from ast_app.main import create_app

        serve(create_app(settings), int(os.environ["AST_E2E_API_PORT"]))


if __name__ == "__main__":
    main()
