"""Serve a fresh, temporary demo database for the README screenshots.

The Playwright screenshot configuration starts this script. Your working database and
.ast-local/ast-demo.sqlite3 are not opened.
"""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn
from ast_app.config import Settings
from ast_app.main import create_app
from seed_demo import create_demo_database


def main() -> None:
    with TemporaryDirectory(prefix="ast-demo-") as directory:
        path = Path(directory) / "ast-demo.sqlite3"
        create_demo_database(path)
        uvicorn.run(
            create_app(Settings(database_url=f"sqlite:///{path.as_posix()}")),
            host="127.0.0.1",
            port=int(os.environ["AST_E2E_API_PORT"]),
            log_level="warning",
        )


if __name__ == "__main__":
    main()
