"""Serve a fresh, temporary demo database for the README screenshots.

The Playwright screenshot configuration starts this script. Your working database and
.ast-local/ast-demo.sqlite3 are not opened. The temporary folder is removed when the server stops
(see server_lifecycle.py).
"""

import os

from ast_app.config import Settings
from ast_app.main import create_app
from seed_demo import create_demo_database
from server_lifecycle import exit_on_stop_signals, serve, server_folder


def main() -> None:
    exit_on_stop_signals()
    with server_folder("ast-demo-") as directory:
        path = directory / "ast-demo.sqlite3"
        create_demo_database(path)
        settings = Settings(database_url=f"sqlite:///{path.as_posix()}")
        serve(create_app(settings), int(os.environ["AST_E2E_API_PORT"]))


if __name__ == "__main__":
    main()
