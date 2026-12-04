import os
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn
from alembic import command
from alembic.config import Config
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.seed import seed_catalog
from sqlalchemy.orm import Session


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    with TemporaryDirectory(prefix="ast-e2e-") as directory:
        path = (Path(directory) / "synthetic-browser-history.sqlite3").as_posix()
        os.environ["AST_DATABASE_URL"] = f"sqlite:///{path}"
        settings = Settings()
        migration = Config(str(root / "alembic.ini"))
        migration.attributes["settings"] = settings
        command.upgrade(migration, "head")

        engine = make_engine(settings)
        try:
            with Session(engine) as session, session.begin():
                seed_catalog(session)
        finally:
            engine.dispose()

        from ast_app.main import create_app

        uvicorn.run(
            create_app(settings),
            host="127.0.0.1",
            port=int(os.environ["AST_E2E_API_PORT"]),
            log_level="warning",
        )


if __name__ == "__main__":
    main()
