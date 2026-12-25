"""Keep checked copies of your AST database in a second place, and prove that they can be restored.

The second place is a folder (another disk, or a folder that a cloud program synchronizes), storage
compatible with S3, or both. The settings are read from the ``.env`` file at the repository root,
which Git ignores, or from environment variables:

    AST_BACKUP_FOLDER=E:\\AST copies
    AST_BACKUP_S3_BUCKET=my-bucket
    AST_BACKUP_S3_ENDPOINT=https://<account>.r2.cloudflarestorage.com
    AST_BACKUP_S3_KEY_ID=...
    AST_BACKUP_S3_SECRET=...

Commands:

    .\\.venv\\Scripts\\python.exe scripts\\offsite_backup.py copy
    .\\.venv\\Scripts\\python.exe scripts\\offsite_backup.py restore
    .\\.venv\\Scripts\\python.exe scripts\\offsite_backup.py list

``copy`` reads the new copy back from the second place and checks it there. Only then it deletes its
own copies older than 30 days, so the last good one always stays. ``restore`` writes the newest copy
to a new file and checks it. It never changes the working database. Every failure ends with a message
and exit code 1.
"""

import argparse
import ctypes
import errno
import hashlib
import os
import re
import sqlite3
import sys
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Protocol

from alembic.config import Config
from alembic.script import ScriptDirectory
from ast_app.config import ROOT_DIR
from backup_db import backup_database, configured_database, read_only
from pydantic import SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict
from s3_store import S3Store, StorageError

KEEP_DAYS = 30
# The task may run once a week. One missed week has to be noticed.
MAX_COPY_AGE_DAYS = 8
# Universal time, so that the order of the names is the order of the copies, also in October.
NAME = re.compile(r"^ast-offsite-(\d{8}T\d{6}Z)\.sqlite3$")
PARTIAL_NAME = re.compile(r"^ast-offsite-\d{8}T\d{6}Z\.partial$")
STAMP = "%Y%m%dT%H%M%SZ"
IGNORED_IN_REPOSITORY = ROOT_DIR / ".ast-local"


class BackupError(RuntimeError):
    """Something that the owner has to know. The message can be shown."""


class BackupSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AST_BACKUP_",
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8-sig",
        env_ignore_empty=True,
        extra="ignore",
    )

    folder: Path | None = None
    s3_bucket: str | None = None
    s3_endpoint: str | None = None
    s3_region: str = "auto"
    s3_prefix: str = "ast/"
    s3_key_id: str | None = None
    s3_secret: SecretStr | None = None


def explained(error: BaseException) -> str:
    """The reason of a failure in words that can be shown. The text of an unknown error is not:
    it can hold a value of the database or a header of a request."""
    if isinstance(error, OSError) and error.errno == errno.ENOSPC:
        return "There is no space left on the disk."
    if isinstance(error, (BackupError, StorageError, OSError, sqlite3.Error, SystemExit)):
        return str(error)
    trace = error.__traceback__
    while trace and trace.tb_next:
        trace = trace.tb_next
    place = (
        f" in {Path(trace.tb_frame.f_code.co_filename).name}, line {trace.tb_lineno}"
        if trace
        else ""
    )
    return f"Unexpected error: {type(error).__name__}{place}."


def write_new(path: Path, content: bytes) -> None:
    """Write a file that does not exist yet, whole or not at all."""
    with path.open("xb") as file:
        try:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())
        except BaseException:
            file.close()
            path.unlink(missing_ok=True)
            raise


# Places


class Place(Protocol):
    """A second place. ``names`` lists only the copies made by this script."""

    label: str

    def names(self) -> list[str]: ...
    def put(self, name: str, content: bytes) -> None: ...
    def get(self, name: str) -> bytes: ...
    def delete(self, name: str) -> None: ...


class FolderPlace:
    def __init__(self, folder: Path) -> None:
        self.folder = folder.expanduser().resolve()
        self.label = f"the folder {self.folder}"
        if self.folder.is_relative_to(ROOT_DIR) and not self.folder.is_relative_to(
            IGNORED_IN_REPOSITORY
        ):
            raise BackupError(
                f"{self.folder} is inside the repository, where Git could pick up your data. "
                "Choose a folder outside it."
            )
        if not self.folder.is_dir():
            # Creating it would hide a disk that is not connected.
            raise BackupError(
                f"There is no folder {self.folder}. Connect the disk, or create the folder once."
            )

    def names(self) -> list[str]:
        return [path.name for path in self.folder.iterdir() if NAME.match(path.name)]

    def put(self, name: str, content: bytes) -> None:
        target = self.folder / name
        # The file has its name only when it is whole, also when a disk is pulled out.
        partial = target.with_suffix(".partial")
        write_new(partial, content)
        try:
            partial.rename(target)
        except BaseException:
            partial.unlink(missing_ok=True)
            raise

    def clean(self, now: datetime) -> None:
        """Remove what a copy left when the power went off in the middle of it."""
        for path in self.folder.iterdir():
            if PARTIAL_NAME.match(path.name) and moment_of(path.name) < now - timedelta(days=1):
                path.unlink()

    def get(self, name: str) -> bytes:
        return (self.folder / name).read_bytes()

    def delete(self, name: str) -> None:
        (self.folder / name).unlink()


class S3Place:
    def __init__(self, store: S3Store) -> None:
        self.store = store
        self.label = f"the bucket {store.bucket}"

    def names(self) -> list[str]:
        return [name for name in self.store.names() if NAME.match(name)]

    def put(self, name: str, content: bytes) -> None:
        self.store.put(name, content)

    def get(self, name: str) -> bytes:
        return self.store.get(name)

    def delete(self, name: str) -> None:
        self.store.delete(name)


def s3_place(settings: BackupSettings) -> S3Place:
    needed = {
        "AST_BACKUP_S3_BUCKET": settings.s3_bucket,
        "AST_BACKUP_S3_ENDPOINT": settings.s3_endpoint,
        "AST_BACKUP_S3_KEY_ID": settings.s3_key_id,
        "AST_BACKUP_S3_SECRET": settings.s3_secret,
    }
    if missing := [name for name, value in needed.items() if value is None]:
        raise BackupError(f"The settings of the storage are incomplete. Set {', '.join(missing)}.")
    assert settings.s3_bucket and settings.s3_endpoint and settings.s3_key_id and settings.s3_secret
    return S3Place(
        S3Store(
            endpoint=settings.s3_endpoint,
            bucket=settings.s3_bucket,
            region=settings.s3_region,
            prefix=settings.s3_prefix,
            key_id=settings.s3_key_id,
            secret=settings.s3_secret.get_secret_value(),
        )
    )


def chosen(settings: BackupSettings, only: str | None) -> list[str]:
    """Which places are set. One that is only half set counts, so that the mistake is reported."""
    found = ["folder"] if settings.folder else []
    if any((settings.s3_bucket, settings.s3_endpoint, settings.s3_key_id, settings.s3_secret)):
        found.append("s3")
    if only:
        found = [kind for kind in found if kind == only]
    if not found:
        raise BackupError(
            "No second place is set. Set AST_BACKUP_FOLDER, or the AST_BACKUP_S3_ settings, "
            "in the .env file at the repository root."
        )
    return found


def open_place(kind: str, settings: BackupSettings) -> Place:
    if kind == "folder":
        assert settings.folder is not None
        return FolderPlace(settings.folder)
    return s3_place(settings)


# Checking a copy


@dataclass(frozen=True)
class Report:
    """What a good copy holds."""

    log: str  # the same for every copy of one training log, and another one for the demo
    schema: str
    current_schema: str
    rows: dict[str, int]
    newest_entry: datetime | None
    newest_workout: date | None

    @property
    def workouts(self) -> int:
        return self.rows.get("workouts", 0)


@lru_cache
def schema_versions() -> tuple[str, set[str]]:
    """The newest version of the schema, and every version that this AST can bring up to it."""
    scripts = ScriptDirectory.from_config(Config(str(ROOT_DIR / "alembic.ini")))
    return scripts.get_current_head() or "", {item.revision for item in scripts.walk_revisions()}


def quoted(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def check_copy(path: Path) -> Report:
    """Read the whole file, or raise BackupError with the first thing that is wrong."""
    connection = read_only(path)
    try:
        result = [str(row[0]) for row in connection.execute("PRAGMA integrity_check")]
        if result != ["ok"]:
            raise BackupError(f"The file is damaged: {'; '.join(result[:3])}.")
        broken = connection.execute("PRAGMA foreign_key_check").fetchall()
        if broken:
            tables = ", ".join(sorted({str(row[0]) for row in broken}))
            raise BackupError(f"{len(broken)} rows point to rows that do not exist, in {tables}.")
        tables = [
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
                " ORDER BY name"
            )
        ]
        if not {"alembic_version", "users", "workouts"} <= set(tables):
            raise BackupError("The file is not a database of AST.")
        versions = [row[0] for row in connection.execute("SELECT version_num FROM alembic_version")]
        newest, known = schema_versions()
        if len(versions) != 1 or versions[0] not in known:
            raise BackupError(
                f"The schema version {', '.join(map(str, versions)) or 'is missing'} is unknown to "
                "this version of AST. Update AST first."
            )
        rows = {
            name: connection.execute(f"SELECT count(*) FROM {quoted(name)}").fetchone()[0]
            for name in tables
            if name != "alembic_version"
        }
        if not rows["users"]:
            raise BackupError("The file has no owner, so it holds nobody's training log.")
        # Every database has the same local owner, created at another moment (see identity.py).
        owner = connection.execute(
            "SELECT id, created_at FROM users ORDER BY created_at, id LIMIT 1"
        ).fetchone()
        log = f"{owner[0]} {owner[1]}"
        return Report(log, versions[0], newest, rows, *newest_moments(connection, tables))
    except sqlite3.DatabaseError as error:
        raise BackupError(f"The file cannot be read as a database: {error}.") from None
    except (TypeError, ValueError):
        # Without the value, which is a piece of the training log.
        raise BackupError("A date in the file cannot be read.") from None
    finally:
        connection.close()


def newest_moments(
    connection: sqlite3.Connection, tables: Sequence[str]
) -> tuple[datetime | None, date | None]:
    """When the owner last entered or changed something, and the date of the latest workout."""
    found = []
    for name in tables:
        # Creating the database and its catalog is not an entry.
        if name in {"users", "exercises", "exercise_aliases", "muscles", "model_versions"}:
            continue
        columns = {row[1] for row in connection.execute(f"PRAGMA table_info({quoted(name)})")}
        for column in sorted({"created_at", "updated_at"} & columns):
            value = connection.execute(f"SELECT max({column}) FROM {quoted(name)}").fetchone()[0]
            if value:
                found.append(datetime.fromisoformat(value).replace(tzinfo=UTC))
    last = connection.execute(
        "SELECT max(performed_on) FROM workouts WHERE status = 'completed'"
    ).fetchone()[0]
    return max(found, default=None), date.fromisoformat(last) if last else None


def check_content(content: bytes) -> Report:
    with tempfile.TemporaryDirectory(prefix="ast-check-") as folder:
        path = Path(folder) / "copy.sqlite3"
        path.write_bytes(content)
        return check_copy(path)


# Copying


def moment_of(name: str) -> datetime:
    return datetime.strptime(name.split("-")[-1].split(".")[0], STAMP).replace(tzinfo=UTC)


def check_same_log(place: Place, log: str) -> None:
    """Refuse the demo or another person's database: as the newest copy it would be restored."""
    for name in sorted(place.names(), reverse=True):
        try:
            earlier = check_content(place.get(name)).log
        except BackupError:
            continue  # A damaged copy says nothing about the log.
        if earlier != log:
            raise BackupError(
                f"This database is another training log than the copies in {place.label}. Nothing was "
                "stored. Check AST_DATABASE_URL and --database: the demo may be running. For a new "
                "training log, use a new place."
            )
        return


def workouts_in(place: Place, name: str) -> int:
    try:
        return check_content(place.get(name)).workouts
    except BackupError:
        return 0


def prune(place: Place, stored: str, report: Report, now: datetime) -> tuple[list[str], str | None]:
    """Delete copies older than 30 days, after ``stored`` was read back and found good.

    Returns the deleted names and a reason when nothing may be deleted.
    """
    others = sorted(name for name in place.names() if name != stored)
    old = [name for name in others if moment_of(name) < now - timedelta(days=KEEP_DAYS)]
    if any(moment_of(name) > now + timedelta(hours=1) for name in others):
        return [], "Some copies are dated in the future. Check the clock of this computer."
    if not old:
        return [], None
    # An emptied or exchanged database makes good copies too. They must not push out the real ones,
    # also when several of them were made in a row.
    largest = max(workouts_in(place, name) for name in others)
    if report.workouts * 2 < largest:
        return [], (
            f"The new copy holds {report.workouts} workouts, and an earlier one {largest}. Check that "
            "this is the right database. If it is, delete the copies you do not need by hand."
        )
    for name in old:
        place.delete(name)
    return old, None


def copy_to(place: Place, content: bytes, now: datetime) -> list[str]:
    """Store one copy, check it where it is stored, then delete the old ones."""
    name = f"ast-offsite-{now.strftime(STAMP)}.sqlite3"
    if name in place.names():
        raise BackupError(f"{name} already exists. Nothing was changed.")
    check_same_log(place, check_content(content).log)
    place.put(name, content)
    try:
        returned = place.get(name)
        if hashlib.sha256(returned).digest() != hashlib.sha256(content).digest():
            raise BackupError("The stored copy differs from the database.")
        report = check_content(returned)
    except BaseException as error:
        try:
            place.delete(name)
        except (StorageError, OSError) as second:
            raise BackupError(
                f"{explained(error)}\n{name} is not good and could not be deleted: "
                f"{explained(second)}\nDelete it by hand, or the next restore will find it."
            ) from None
        raise
    lines = [f"Stored {name} in {place.label} ({len(content):,} bytes), read back and checked."]
    try:
        deleted, reason = prune(place, name, report, now)
        if isinstance(place, FolderPlace):
            place.clean(now)
    except (StorageError, OSError) as error:
        raise BackupError(
            "\n".join(
                [*lines, f"The new copy is good. Old ones were not deleted: {explained(error)}"]
            )
        ) from None
    lines += [f"Deleted {item}, older than {KEEP_DAYS} days." for item in deleted]
    if reason:
        raise BackupError("\n".join([*lines, f"No old copy was deleted. {reason}"]))
    return lines


def snapshot(database: Path) -> bytes:
    """The database as one consistent file, also while AST is running."""
    with tempfile.TemporaryDirectory(prefix="ast-copy-") as folder:
        path, _removed = backup_database(database, Path(folder))
        check_copy(path)
        return path.read_bytes()


def same_disk(database: Path, folder: Path) -> bool:
    return database.stat().st_dev == folder.stat().st_dev


def run_copy(
    settings: BackupSettings,
    database: Path,
    *,
    only: str | None = None,
    now: datetime | None = None,
) -> list[str]:
    now = now or datetime.now(UTC)
    kinds = chosen(settings, only)
    try:
        content = snapshot(database)
    except (Exception, SystemExit) as error:
        raise BackupError(
            f"THE BACKUP FAILED.\nThe working database could not be copied: {explained(error)}"
        ) from None
    lines, problems = [], []
    # One place that fails does not keep the copy from the other one.
    for kind in kinds:
        try:
            place = open_place(kind, settings)
            lines += copy_to(place, content, now)
            if isinstance(place, FolderPlace) and same_disk(database, place.folder):
                lines.append(
                    "Note: the folder is on the same disk as the database. It protects you only if a "
                    "cloud program synchronizes it."
                )
        except Exception as error:
            problems.append(f"{kind}: {explained(error)}")
    if problems:
        raise BackupError("\n".join([*lines, "THE BACKUP FAILED.", *problems]))
    return lines


# Restoring


def newest(place: Place, name: str | None) -> str:
    names = sorted(place.names())
    if name is not None:
        if name not in names:
            raise BackupError(f"There is no copy {name} in {place.label}.")
        return name
    if not names:
        raise BackupError(f"There is no copy in {place.label}.")
    return names[-1]


def days(value: timedelta) -> str:
    whole = max(0, value.days)
    return "today" if whole == 0 else f"{whole} day{'' if whole == 1 else 's'} ago"


def describe(report: Report, now: datetime, working: Report | None) -> list[str]:
    schema = f"Schema version: {report.schema}"
    if report.schema != report.current_schema:
        schema += f" (older than {report.current_schema}: run the migration after restoring)"
    lines = ["Integrity: ok. Foreign keys: ok.", schema]
    if report.newest_entry is None:
        lines.append("Newest entry: none, the log is empty.")
    else:
        moment = report.newest_entry.astimezone()
        lines.append(f"Newest entry: {moment:%Y-%m-%d %H:%M} ({days(now - report.newest_entry)}).")
    if report.newest_workout:
        lines.append(f"Latest completed workout: {report.newest_workout.isoformat()}.")
    width = max(map(len, report.rows))
    lines.append(f"{'Rows':<{width}}  {'copy':>8}" + (f"  {'now':>8}" if working else ""))
    for name, count in report.rows.items():
        line = f"{name:<{width}}  {count:>8}"
        if working:
            line += f"  {working.rows.get(name, 0):>8}"
        lines.append(line)
    return lines


def working_report(database: Path) -> Report | None:
    """The working database, only read, to compare the numbers of rows."""
    try:
        return check_copy(database) if database.is_file() else None
    except (BackupError, sqlite3.Error):
        return None


def run_restore(
    settings: BackupSettings,
    database: Path,
    *,
    output: Path | None = None,
    only: str | None = None,
    name: str | None = None,
    max_age_days: int = MAX_COPY_AGE_DAYS,
    now: datetime | None = None,
) -> list[str]:
    now = now or datetime.now(UTC)
    kinds = chosen(settings, only)
    if len(kinds) > 1:
        raise BackupError("Two places are set. Choose one with --only folder or --only s3.")
    place = open_place(kinds[0], settings)
    copy = newest(place, name)
    target = (output or IGNORED_IN_REPOSITORY / f"restored-{now.strftime(STAMP)}.sqlite3").resolve()
    if target.is_relative_to(ROOT_DIR) and not target.is_relative_to(IGNORED_IN_REPOSITORY):
        raise BackupError(f"{target} is inside the repository. Choose a file outside it.")
    if target == database.resolve():
        raise BackupError("A copy is never restored over the working database. Name a new file.")
    for ending in ("-journal", "-wal", "-shm"):
        beside = target.with_name(target.name + ending)
        if beside.exists():
            raise BackupError(
                f"{beside} belongs to another database, and SQLite would apply it to the restored "
                "file. Name another file."
            )
    content = place.get(copy)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        write_new(target, content)
    except FileExistsError:
        raise BackupError(f"{target} already exists. Name a new file.") from None
    try:
        report = check_copy(target)
    except BackupError as error:
        target.unlink()
        raise BackupError(
            f"THE COPY {copy} IS NOT GOOD: {error}\n"
            "The restored file was deleted. Try an older copy: list, then restore --copy NAME."
        ) from None
    age = now - moment_of(copy)
    lines = [
        f"Restored {copy} from {place.label}",
        f"to the new file {target}.",
        f"The copy was made {days(age)}.",
        *describe(report, now, working_report(database)),
    ]
    if name is None and age > timedelta(days=max_age_days):
        raise BackupError(
            "\n".join(
                [
                    *lines,
                    f"THE NEWEST COPY IS OLD: more than {max_age_days} days. "
                    "The file is good, but copying does not work. Run copy and read its message.",
                ]
            )
        )
    return [*lines, "The copy is good."]


def run_list(settings: BackupSettings, *, only: str | None = None) -> list[str]:
    lines = []
    for kind in chosen(settings, only):
        place = open_place(kind, settings)
        names = sorted(place.names(), reverse=True)
        lines.append(f"Copies in {place.label}: {len(names)}")
        lines += [f"  {name}  ({moment_of(name).astimezone():%Y-%m-%d %H:%M})" for name in names]
    return lines


# The command


def show_window(message: str) -> None:
    """A task without a console has no other way to be heard."""
    if sys.platform == "win32":
        warning_on_top = 0x30 | 0x40000
        ctypes.windll.user32.MessageBoxW(None, message, "AST backup", warning_on_top)


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="offsite_backup.py", description="Copies of the AST database in a second place."
    )
    parser.add_argument("command", choices=("copy", "restore", "list"))
    parser.add_argument("--only", choices=("folder", "s3"), help="use one of the two places")
    parser.add_argument("--database", type=Path, help="default: the configured working database")
    parser.add_argument("--output", type=Path, help="restore: the new file (default: .ast-local)")
    parser.add_argument("--copy", help="restore: a copy other than the newest one")
    parser.add_argument(
        "--max-age", type=int, default=MAX_COPY_AGE_DAYS, help="restore: days until a copy is old"
    )
    parser.add_argument("--window", action="store_true", help="show a failure in a window")
    options = parser.parse_args(arguments)
    try:
        try:
            settings = BackupSettings()
        except ValidationError as error:
            # Names only: a value can be a secret.
            names = ", ".join(str(item["loc"][0]) for item in error.errors(include_input=False))
            raise BackupError(f"These backup settings cannot be read: {names}.") from None
        if options.command == "list":
            lines = run_list(settings, only=options.only)
        else:
            database = options.database or configured_database()
            if options.command == "copy":
                lines = run_copy(settings, database, only=options.only)
            else:
                lines = run_restore(
                    settings,
                    database,
                    output=options.output,
                    only=options.only,
                    name=options.copy,
                    max_age_days=options.max_age,
                )
    except (Exception, SystemExit) as error:
        # Also what nobody expected: a scheduled task without a console would fail in silence.
        message = explained(error)
        print(message, file=sys.stderr)
        if options.window:
            show_window(message)
        return 1
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
