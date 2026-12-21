"""Backups of the working database: consistent, checked, never overwriting (synthetic data)."""

import importlib.util
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path
from types import ModuleType

import pytest
from ast_app.config import ROOT_DIR

NOW = datetime(2026, 12, 21, 20, 15, 0)


@pytest.fixture(scope="module")
def backup() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "backup_db", ROOT_DIR / "scripts" / "backup_db.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["backup_db"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def source(tmp_path: Path) -> Path:
    path = tmp_path / "work" / "ast.sqlite3"
    path.parent.mkdir()
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE sets (id INTEGER PRIMARY KEY, note TEXT)")
        connection.executemany(
            "INSERT INTO sets (note) VALUES (?)", [("synthetic",) for _ in range(50)]
        )
    connection.close()
    return path


def notes(path: Path) -> list[tuple[int, str]]:
    connection = sqlite3.connect(path)
    try:
        return connection.execute("SELECT id, note FROM sets ORDER BY id").fetchall()
    finally:
        connection.close()


def test_a_backup_is_a_checked_copy_named_after_the_time(
    backup: ModuleType, source: Path, tmp_path: Path
) -> None:
    # Spaces and # in folder names must not break the SQLite file address.
    folder = tmp_path / "Backups #1" / "AST copies"
    target, removed = backup.backup_database(source, folder, now=NOW)
    assert target == folder / "ast-backup-20261221-201500.sqlite3"
    assert (notes(target), removed) == (notes(source), [])
    assert backup.integrity(target) == "ok"
    assert sorted(path.name for path in folder.iterdir()) == [target.name]


def test_an_existing_backup_is_never_overwritten(
    backup: ModuleType, source: Path, tmp_path: Path
) -> None:
    folder = tmp_path / "copies"
    target, _ = backup.backup_database(source, folder, now=NOW)
    before = target.read_bytes()
    with sqlite3.connect(source) as connection:
        connection.execute("DELETE FROM sets")
    connection.close()
    with pytest.raises(SystemExit, match="already exists"):
        backup.backup_database(source, folder, now=NOW)
    assert target.read_bytes() == before
    assert sorted(path.name for path in folder.iterdir()) == [target.name]


def test_only_committed_data_is_copied_while_another_connection_writes(
    backup: ModuleType, source: Path, tmp_path: Path
) -> None:
    writer = sqlite3.connect(source, isolation_level=None)
    try:
        writer.execute("BEGIN")
        writer.execute("INSERT INTO sets (note) VALUES ('not committed')")
        target, _ = backup.backup_database(source, tmp_path / "copies", now=NOW)
    finally:
        writer.execute("ROLLBACK")
        writer.close()
    assert len(notes(target)) == 50


def test_keep_deletes_only_the_oldest_copies_of_the_script(
    backup: ModuleType, source: Path, tmp_path: Path
) -> None:
    folder = tmp_path / "copies"
    folder.mkdir()
    others = ["notes.txt", "ast-backup-manual.sqlite3", "ast-backup-20200101-000000.sqlite3.bak"]
    for name in others:
        (folder / name).write_text("not a copy of this script")
    made = [
        backup.backup_database(source, folder, now=NOW + timedelta(days=day))[0] for day in range(4)
    ]
    newest, removed = backup.backup_database(source, folder, keep=2, now=NOW + timedelta(days=9))
    assert removed == made[:3]
    remaining = sorted(path.name for path in folder.iterdir())
    assert remaining == sorted([*others, made[3].name, newest.name])


def test_a_missing_database_is_not_created(backup: ModuleType, tmp_path: Path) -> None:
    missing = tmp_path / "missing.sqlite3"
    with pytest.raises(SystemExit, match="no database"):
        backup.backup_database(missing, tmp_path / "copies", now=NOW)
    assert not missing.exists()
    assert not (tmp_path / "copies").exists()


@pytest.mark.parametrize("keep", [0, -1])
def test_keep_must_leave_a_copy(
    backup: ModuleType, source: Path, tmp_path: Path, keep: int
) -> None:
    with pytest.raises(SystemExit, match="at least 1"):
        backup.backup_database(source, tmp_path / "copies", keep=keep, now=NOW)


def test_a_folder_in_the_repository_is_refused(backup: ModuleType, source: Path) -> None:
    folder = ROOT_DIR / "docs" / "backups-must-not-be-here"
    with pytest.raises(SystemExit, match="inside the repository"):
        backup.backup_database(source, folder, now=NOW)
    assert not folder.exists()
