"""Copy your AST database to a backup folder, safely and without overwriting anything.

The copy uses the SQLite backup API, so it is consistent even while the API is running and writing.
Each copy is named after the local date and time, for example ``ast-backup-20261221-201500.sqlite3``,
and the script never replaces an existing file. A copy gets its final name only after
``PRAGMA integrity_check`` on it reports ``ok``.

With ``--keep N`` the script then deletes the oldest copies it made in that folder, so the newest N
remain. Only files named like its copies are counted or deleted; anything else in the folder is left
alone.

A backup holds your training data. Keep the folder outside the repository, which the script enforces
except for the Git-ignored ``.ast-local`` folder.

    .\\.venv\\Scripts\\python.exe scripts\\backup_db.py --to D:\\Backups\\AST --keep 8
"""

import argparse
import re
import sqlite3
from datetime import datetime
from pathlib import Path

from ast_app.config import ROOT_DIR, Settings
from ast_app.database import database_url

PREFIX = "ast-backup-"
SUFFIX = ".sqlite3"
NAME = re.compile(r"^ast-backup-\d{8}-\d{6}\.sqlite3$")
IGNORED_IN_REPOSITORY = ROOT_DIR / ".ast-local"


def configured_database() -> Path:
    """The working database of the settings (AST_DATABASE_URL, .env or the default)."""
    url = database_url(Settings())
    if url.get_backend_name() != "sqlite" or url.database in {None, "", ":memory:"}:
        raise SystemExit(
            f"Only a SQLite database file can be backed up, not {url.render_as_string()}."
        )
    return Path(url.database)


def check_folder(folder: Path) -> Path:
    folder = folder.resolve()
    if folder.is_relative_to(ROOT_DIR) and not folder.is_relative_to(IGNORED_IN_REPOSITORY):
        raise SystemExit(
            f"{folder} is inside the repository, where Git could pick up your data. "
            "Choose a folder outside it, or inside .ast-local."
        )
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def read_only(path: Path) -> sqlite3.Connection:
    # A URI keeps spaces, # and ? in folder names intact, and mode=ro never creates a file.
    return sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)


def integrity(path: Path) -> str:
    connection = read_only(path)
    try:
        rows = connection.execute("PRAGMA integrity_check").fetchall()
    finally:
        connection.close()
    return "; ".join(str(row[0]) for row in rows)


def backup_database(
    source: Path, folder: Path, *, keep: int | None = None, now: datetime | None = None
) -> tuple[Path, list[Path]]:
    """Copy source into folder. Return the copy and the older copies deleted because of keep."""
    source = source.resolve()
    if not source.is_file():
        # Opening a missing file would create an empty database, so check first.
        raise SystemExit(f"There is no database at {source}.")
    if keep is not None and keep < 1:
        raise SystemExit("--keep must be at least 1.")
    folder = check_folder(folder)
    target = folder / f"{PREFIX}{(now or datetime.now()):%Y%m%d-%H%M%S}{SUFFIX}"
    if target.resolve() == source:
        raise SystemExit("The backup cannot replace the database itself.")
    try:
        # Reserve the name first: creating it fails when the file exists, so nothing is overwritten.
        target.open("xb").close()
    except FileExistsError:
        raise SystemExit(f"{target} already exists. Nothing was changed.") from None
    partial = target.with_name(f"{target.stem}.partial")
    try:
        partial.unlink(missing_ok=True)
        reader = read_only(source)
        writer = sqlite3.connect(partial)
        try:
            reader.backup(writer)
        finally:
            writer.close()
            reader.close()
        result = integrity(partial)
        if result != "ok":
            raise SystemExit(f"The copy failed its integrity check: {result}. Nothing was kept.")
        partial.replace(target)
    except BaseException:
        partial.unlink(missing_ok=True)
        target.unlink(missing_ok=True)
        raise
    removed = prune(folder, keep) if keep is not None else []
    return target, removed


def prune(folder: Path, keep: int) -> list[Path]:
    """Delete the oldest copies made by this script, so that the newest keep remain."""
    copies = sorted(path for path in folder.iterdir() if path.is_file() and NAME.match(path.name))
    old = copies[:-keep]
    for path in old:
        path.unlink()
    return old


def main() -> None:
    parser = argparse.ArgumentParser(description="Back up the AST SQLite database.")
    parser.add_argument("--to", type=Path, required=True, help="folder for the copies")
    parser.add_argument(
        "--database", type=Path, help="database file (default: the configured working database)"
    )
    parser.add_argument("--keep", type=int, help="delete older copies so that this many remain")
    arguments = parser.parse_args()
    source = arguments.database or configured_database()
    target, removed = backup_database(source, arguments.to, keep=arguments.keep)
    print(f"Backed up {source} to {target} ({target.stat().st_size:,} bytes, integrity ok).")
    for path in removed:
        print(f"Deleted the older copy {path}.")


if __name__ == "__main__":
    main()
