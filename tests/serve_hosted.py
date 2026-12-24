"""Hosted mode with synthetic data for frontend/e2e/hosted.spec.ts.

Everybody is signed in as the owner of a new, temporary database, and the server listens on the
loopback interface only. The browser test forwards a public address to it, so no certificate is
needed. This is the only server without a real sign-in, and it is not part of the product.
"""

import os
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.models import LOCAL_USER_ID
from ast_app.seed import seed_catalog
from sqlalchemy.orm import Session

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "scripts"))

from server_lifecycle import exit_on_stop_signals, serve, server_folder  # noqa: E402


def main() -> None:
    exit_on_stop_signals()
    with server_folder("ast-e2e-") as directory:
        path = (directory / "synthetic-hosted-history.sqlite3").as_posix()
        # Before main is imported, which opens the database of the settings.
        os.environ["AST_DATABASE_URL"] = f"sqlite:///{path}"
        local = Settings()
        migration = Config(str(ROOT_DIR / "alembic.ini"))
        migration.attributes["settings"] = local
        command.upgrade(migration, "head")
        engine = make_engine(local)
        try:
            with Session(engine) as session, session.begin():
                seed_catalog(session)
        finally:
            engine.dispose()

        from ast_app.main import create_app

        # Set for the usual test server by playwright.config.ts, and refused in hosted mode.
        os.environ.pop("AST_FRONTEND_ORIGINS", None)
        settings = Settings(
            _env_file=None,
            mode="hosted",
            public_url=os.environ["AST_E2E_PUBLIC_URL"],
            static_dir=os.environ["AST_E2E_STATIC_DIR"],
        )
        application = create_app(settings, identify=lambda: LOCAL_USER_ID)
        serve(application, int(os.environ["AST_E2E_API_PORT"]))


if __name__ == "__main__":
    main()
