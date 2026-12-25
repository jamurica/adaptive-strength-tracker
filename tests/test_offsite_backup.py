"""Copies in a second place: stored, read back, pruned and restored (synthetic data only)."""

import errno
import importlib.util
import os
import sqlite3
import sys
import threading
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import ModuleType, SimpleNamespace
from urllib.parse import parse_qs, unquote, urlsplit
from xml.sax.saxutils import escape

import pytest
from alembic import command
from alembic.config import Config
from ast_app.config import ROOT_DIR, Settings

NOW = datetime(2026, 12, 27, 19, 0, 0, tzinfo=UTC)
KEY_ID = "synthetic-key"
SECRET = "synthetic-secret-never-shown"
SCRIPTS = ROOT_DIR / "scripts"


@pytest.fixture(scope="module")
def offsite() -> Iterator[ModuleType]:
    sys.path.insert(0, str(SCRIPTS))
    try:
        spec = importlib.util.spec_from_file_location(
            "offsite_backup", SCRIPTS / "offsite_backup.py"
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules["offsite_backup"] = module
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.path.remove(str(SCRIPTS))


@pytest.fixture(autouse=True)
def no_settings_of_this_computer(offsite: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    """A developer's own .env and variables must never lead a test to real copies."""
    monkeypatch.setitem(offsite.BackupSettings.model_config, "env_file", None)
    for name in offsite.BackupSettings.model_fields:
        monkeypatch.delenv(f"AST_BACKUP_{name.upper()}", raising=False)


@pytest.fixture(scope="module")
def migrated(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("migrated") / "empty.sqlite3"
    migration = Config(str(ROOT_DIR / "alembic.ini"))
    migration.attributes["settings"] = Settings(database_url=f"sqlite:///{path.as_posix()}")
    command.upgrade(migration, "head")
    return path


def fill(path: Path, workouts: int, *, updated: datetime = NOW - timedelta(days=2)) -> None:
    connection = sqlite3.connect(path)
    try:
        owner = connection.execute("SELECT id FROM users").fetchone()[0]
        stamp = updated.strftime("%Y-%m-%d %H:%M:%S.000000")
        for number in range(workouts):
            values = {
                "id": f"00000000-0000-4000-8000-{path.stat().st_ino % 10**6:06d}{number:06d}",
                "user_id": owner,
                "performed_on": (updated.date() - timedelta(days=number)).isoformat(),
                "title": "Synthetic workout",
                "status": "completed",
                "revision": 1,
                "created_at": stamp,
                "updated_at": stamp,
            }
            names = ", ".join(values)
            marks = ", ".join("?" for _ in values)
            connection.execute(
                f"INSERT INTO workouts ({names}) VALUES ({marks})", list(values.values())
            )
        connection.commit()
    finally:
        connection.close()


@pytest.fixture
def database_with(migrated: Path, tmp_path: Path) -> Callable[..., Path]:
    def make(workouts: int, name: str = "work.sqlite3") -> Path:
        path = tmp_path / "work" / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(migrated.read_bytes())
        fill(path, workouts)
        return path

    return make


# A stand-in for S3-compatible storage: it checks every signature and keeps objects in memory.


class StandIn(BaseHTTPRequestHandler):
    def log_message(self, *_arguments: object) -> None:
        pass

    def answer(self, status: int, content: bytes = b"") -> None:
        self.send_response(status)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def refuse(self, status: int, code: str) -> None:
        self.answer(status, f"<Error><Code>{code}</Code></Error>".encode())

    def handle_request(self) -> None:
        state = self.server.state
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        parts = urlsplit(self.path)
        query = {name: values[0] for name, values in parse_qs(parts.query).items()}
        state.requests.append((self.command, unquote(parts.path)))
        if status := state.fail.get(self.command):
            return self.refuse(status, "InternalError")
        if state.redirect:
            self.send_response(307)
            self.send_header("Location", state.redirect)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        signed = {
            name: self.headers[name] for name in ("host", "x-amz-content-sha256", "x-amz-date")
        }
        expected = state.store_module.authorization(
            method=self.command,
            path=parts.path,
            query=query,
            headers=signed,
            content_hash=state.store_module._sha256(body),
            region="auto",
            key_id=KEY_ID,
            secret=SECRET,
        )
        if self.headers["Authorization"] != expected:
            return self.refuse(403, "SignatureDoesNotMatch")
        _, bucket, *rest = unquote(parts.path).split("/", 2)
        name = rest[0] if rest else ""
        if bucket != "copies":
            return self.refuse(404, "NoSuchBucket")
        if self.command == "PUT":
            state.objects[name] = state.damage(body)
            return self.answer(200)
        if self.command == "DELETE":
            state.objects.pop(name, None)
            return self.answer(204)
        if name:
            if name not in state.objects:
                return self.refuse(404, "NoSuchKey")
            if state.cut:
                # The connection ends in the middle of a file.
                self.send_response(200)
                self.send_header("Content-Length", str(len(state.objects[name])))
                self.end_headers()
                self.wfile.write(state.objects[name][:5000])
                self.close_connection = True
                return None
            return self.answer(200, state.objects[name])
        # Two names on a page, so that a longer list needs several requests.
        names = sorted(item for item in state.objects if item.startswith(query["prefix"]))
        start = int(query.get("continuation-token", "0/+=").split("/")[0])
        more = start + 2 < len(names)
        items = "".join(
            f"<Contents><Key>{escape(item)}</Key></Contents>" for item in names[start : start + 2]
        )
        token = f"<NextContinuationToken>{start + 2}/+=</NextContinuationToken>" if more else ""
        return self.answer(
            200,
            (
                '<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">'
                f"<IsTruncated>{str(more).lower()}</IsTruncated>{token}{items}</ListBucketResult>"
            ).encode(),
        )

    do_GET = do_PUT = do_DELETE = handle_request


@pytest.fixture
def storage(offsite: ModuleType) -> Iterator[SimpleNamespace]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), StandIn)
    server.state = SimpleNamespace(
        objects={},
        requests=[],
        fail={},
        redirect=None,
        cut=False,
        damage=lambda body: body,
        store_module=sys.modules["s3_store"],
        address=f"http://127.0.0.1:{server.server_port}",
    )
    thread = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
    thread.start()
    yield server.state
    server.shutdown()
    server.server_close()


@pytest.fixture(params=["folder", "s3"])
def second(
    request: pytest.FixtureRequest, offsite: ModuleType, tmp_path: Path, storage: SimpleNamespace
) -> SimpleNamespace:
    """The same behavior is expected of a folder and of storage."""
    if request.param == "folder":
        folder = tmp_path / "Second place #1"
        folder.mkdir()
        settings = offsite.BackupSettings(folder=folder)
    else:
        settings = s3_settings(offsite, storage)
    return SimpleNamespace(settings=settings, place=offsite.open_place(request.param, settings))


def s3_settings(offsite: ModuleType, storage: SimpleNamespace, **changes: str) -> object:
    values = {
        "s3_endpoint": storage.address,
        "s3_bucket": "copies",
        "s3_key_id": KEY_ID,
        "s3_secret": SECRET,
    }
    return offsite.BackupSettings(**{**values, **changes})


def name_at(moment: datetime) -> str:
    return f"ast-offsite-{moment:%Y%m%dT%H%M%SZ}.sqlite3"


# Signatures: the examples of the Amazon S3 documentation ("Signature Calculations for the
# Authorization Header"), so the client is not only checked against itself.


@pytest.mark.parametrize(
    ("path", "query", "headers", "signature"),
    [
        (
            "/test.txt",
            {},
            {"Range": "bytes=0-9"},
            "f0e8bdb87c964420e857bd35b5d6ed310bd44f0170aba48dd91039c6036bdb41",
        ),
        (
            "/",
            {"prefix": "J", "max-keys": "2"},
            {},
            "34b48302e7b5fa45bde8084f4b7868a86f0a534bc59db6670ed5711ef69dc6f7",
        ),
    ],
)
def test_signatures_match_the_published_examples(
    offsite: ModuleType, path: str, query: dict, headers: dict, signature: str
) -> None:
    empty = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    result = sys.modules["s3_store"].authorization(
        method="GET",
        path=path,
        query=query,
        headers={
            "Host": "examplebucket.s3.amazonaws.com",
            "x-amz-content-sha256": empty,
            "x-amz-date": "20130524T000000Z",
            **headers,
        },
        content_hash=empty,
        region="us-east-1",
        key_id="AKIAIOSFODNN7EXAMPLE",
        secret="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
    )
    assert result.endswith(f"Signature={signature}")


# Copying


def test_a_copy_is_stored_read_back_and_restored(
    offsite: ModuleType, second: SimpleNamespace, database_with: Callable, tmp_path: Path
) -> None:
    database = database_with(3)
    before = database.read_bytes()
    lines = offsite.run_copy(second.settings, database, now=NOW)
    assert second.place.names() == [name_at(NOW)]
    assert "read back and checked" in lines[0]

    target = tmp_path / "restored.sqlite3"
    text = "\n".join(
        offsite.run_restore(second.settings, database, output=target, now=NOW + timedelta(days=1))
    )
    assert offsite.check_copy(target).workouts == 3
    head, _known = offsite.schema_versions()
    for expected in (
        "Integrity: ok. Foreign keys: ok.",
        f"Schema version: {head}\n",
        "(3 days ago)",
        "Latest completed workout: 2026-12-25.",
        "The copy was made 1 day ago.",
        "The copy is good.",
    ):
        assert expected in text
    assert any(line.split() == ["workouts", "3", "3"] for line in text.splitlines())
    assert database.read_bytes() == before


def test_changes_that_are_only_in_the_write_ahead_log_are_copied(
    offsite: ModuleType, second: SimpleNamespace, database_with: Callable
) -> None:
    database = database_with(1)
    writer = sqlite3.connect(database)
    try:
        writer.execute("PRAGMA journal_mode = WAL")
        writer.execute("PRAGMA wal_autocheckpoint = 0")
        writer.execute("UPDATE workouts SET performed_on = '2026-12-26'")
        writer.commit()
        offsite.run_copy(second.settings, database, now=NOW)
    finally:
        writer.close()
    report = offsite.check_content(second.place.get(name_at(NOW)))
    assert report.newest_workout.isoformat() == "2026-12-26"


def test_copies_older_than_30_days_go_and_everything_else_stays(
    offsite: ModuleType, second: SimpleNamespace, database_with: Callable
) -> None:
    database = database_with(2)
    good = database.read_bytes()
    ages = [
        timedelta(days=30, seconds=1),
        timedelta(days=45),
        timedelta(days=30),
        timedelta(days=7),
    ]
    for age in ages:
        second.place.put(name_at(NOW - age), good)
    lines = offsite.run_copy(second.settings, database, now=NOW)
    assert sorted(second.place.names()) == sorted(
        name_at(NOW - age) for age in (*ages[2:], timedelta())
    )
    assert sum(line.startswith("Deleted") for line in lines) == 2


def test_files_of_others_are_never_deleted(
    offsite: ModuleType, database_with: Callable, tmp_path: Path, storage: SimpleNamespace
) -> None:
    folder = tmp_path / "shared"
    folder.mkdir()
    others = ["ast-backup-20200101-200000.sqlite3", "holiday.jpg", "ast-offsite-20200101.sqlite3"]
    for name in others:
        (folder / name).write_text("mine")
        storage.objects[f"ast/{name}"] = b"mine"
    storage.objects["elsewhere/" + name_at(NOW - timedelta(days=99))] = b"mine"
    settings = s3_settings(offsite, storage)
    settings.folder = folder
    offsite.run_copy(settings, database_with(1), now=NOW)
    assert sorted(path.name for path in folder.iterdir()) == sorted([*others, name_at(NOW)])
    assert len(storage.objects) == 5


@pytest.mark.parametrize("old_is_good", [True, False])
def test_a_failed_copy_deletes_nothing(
    offsite: ModuleType,
    storage: SimpleNamespace,
    database_with: Callable,
    old_is_good: bool,
) -> None:
    database = database_with(2)
    old = f"ast/{name_at(NOW - timedelta(days=60))}"
    storage.objects[old] = database.read_bytes() if old_is_good else b"broken"
    settings = s3_settings(offsite, storage)
    # Damaged on the way: the copy is read back, found different and removed again.
    storage.damage = lambda body: body[:-1] + b"?"
    with pytest.raises(
        offsite.BackupError, match=r"THE BACKUP FAILED\.\ns3: The stored copy differs"
    ):
        offsite.run_copy(settings, database, now=NOW)
    assert list(storage.objects) == [old]


def test_a_damaged_database_is_not_copied(
    offsite: ModuleType, second: SimpleNamespace, database_with: Callable
) -> None:
    database = database_with(1)
    connection = sqlite3.connect(database)
    connection.execute("UPDATE workouts SET user_id = 'nobody'")
    connection.commit()
    connection.close()
    with pytest.raises(offsite.BackupError, match="1 rows point to rows that do not exist"):
        offsite.run_copy(second.settings, database, now=NOW)
    assert second.place.names() == []


def test_an_emptied_database_never_pushes_out_the_real_copies(
    offsite: ModuleType, second: SimpleNamespace, database_with: Callable
) -> None:
    real = name_at(NOW - timedelta(days=40))
    second.place.put(real, database_with(10).read_bytes())
    empty = database_with(1, "other.sqlite3")
    # Also not on the second run, when the copy before it is already an empty one.
    for week in range(2):
        with pytest.raises(offsite.BackupError, match="1 workouts, and an earlier one 10"):
            offsite.run_copy(second.settings, empty, now=NOW + timedelta(days=7 * week))
    assert real in second.place.names()
    assert len(second.place.names()) == 3


def test_a_database_of_another_log_is_not_mixed_in(
    offsite: ModuleType, second: SimpleNamespace, database_with: Callable
) -> None:
    """The demo has the same owner and more workouts. As the newest copy it would be restored."""
    real = name_at(NOW - timedelta(days=40))
    second.place.put(real, database_with(5).read_bytes())
    demo = database_with(50, "demo.sqlite3")
    statement("UPDATE users SET created_at = '2020-01-01 00:00:00.000000'")(demo)
    with pytest.raises(offsite.BackupError, match="another training log"):
        offsite.run_copy(second.settings, demo, now=NOW)
    assert second.place.names() == [real]
    # A damaged copy says nothing about the log, so an older good one is asked.
    second.place.put(name_at(NOW - timedelta(days=1)), b"broken")
    with pytest.raises(offsite.BackupError, match="another training log"):
        offsite.run_copy(second.settings, demo, now=NOW)


def test_a_full_disk_leaves_no_partial_copy(
    offsite: ModuleType, database_with: Callable, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = tmp_path / "second"
    folder.mkdir()
    settings = offsite.BackupSettings(folder=folder)
    database = database_with(2)
    old = name_at(NOW - timedelta(days=60))
    offsite.run_copy(settings, database, now=NOW - timedelta(days=60))

    def full(_descriptor: int) -> None:
        raise OSError(errno.ENOSPC, "No space left on device")

    with monkeypatch.context() as patch:
        patch.setattr(os, "fsync", full)
        with pytest.raises(offsite.BackupError, match="no space left on the disk"):
            offsite.run_copy(settings, database, now=NOW)
        assert [path.name for path in folder.iterdir()] == [old]
        # The same when a copy is restored: half a file must not look like a database.
        target = tmp_path / "restored.sqlite3"
        with pytest.raises(OSError, match="No space"):
            offsite.run_restore(settings, database, output=target, now=NOW)
        assert not target.exists()


def test_a_partial_file_of_an_interrupted_copy_is_removed_later(
    offsite: ModuleType, database_with: Callable, tmp_path: Path
) -> None:
    folder = tmp_path / "second"
    folder.mkdir()
    yesterday = name_at(NOW - timedelta(days=2)).replace(".sqlite3", ".partial")
    just_now = name_at(NOW - timedelta(minutes=1)).replace(".sqlite3", ".partial")
    for name in (yesterday, just_now, "mine.partial"):
        (folder / name).write_bytes(b"half")
    offsite.run_copy(offsite.BackupSettings(folder=folder), database_with(1), now=NOW)
    assert {path.name for path in folder.iterdir()} == {just_now, "mine.partial", name_at(NOW)}


def test_a_bad_copy_that_cannot_be_removed_is_named(
    offsite: ModuleType, storage: SimpleNamespace, database_with: Callable
) -> None:
    storage.damage = lambda body: body[:-1] + b"?"
    storage.fail["DELETE"] = 403
    with pytest.raises(offsite.BackupError) as failure:
        offsite.run_copy(s3_settings(offsite, storage), database_with(1), now=NOW)
    assert "The stored copy differs" in str(failure.value)
    assert f"{name_at(NOW)} is not good and could not be deleted" in str(failure.value)


def test_a_good_copy_is_reported_also_when_old_ones_cannot_be_deleted(
    offsite: ModuleType, storage: SimpleNamespace, database_with: Callable
) -> None:
    database = database_with(1)
    storage.objects[f"ast/{name_at(NOW - timedelta(days=60))}"] = database.read_bytes()
    storage.fail["DELETE"] = 403
    with pytest.raises(offsite.BackupError) as failure:
        offsite.run_copy(s3_settings(offsite, storage), database, now=NOW)
    text = str(failure.value)
    assert f"Stored {name_at(NOW)}" in text and "The new copy is good" in text
    assert "403" in text
    assert len(storage.objects) == 2


def test_an_answer_that_ends_too_early_is_a_failure(
    offsite: ModuleType, storage: SimpleNamespace, database_with: Callable, tmp_path: Path
) -> None:
    settings = s3_settings(offsite, storage)
    database = database_with(1)
    offsite.run_copy(settings, database, now=NOW)
    storage.cut = True
    target = tmp_path / "restored.sqlite3"
    with pytest.raises(sys.modules["s3_store"].StorageError, match="broke off"):
        offsite.run_restore(settings, database, output=target, now=NOW)
    assert not target.exists()


def test_a_wrong_clock_deletes_nothing(
    offsite: ModuleType, second: SimpleNamespace, database_with: Callable
) -> None:
    database = database_with(1)
    names = [name_at(NOW - timedelta(days=60)), name_at(NOW + timedelta(days=2))]
    for name in names:
        second.place.put(name, database.read_bytes())
    with pytest.raises(offsite.BackupError, match="dated in the future"):
        offsite.run_copy(second.settings, database, now=NOW)
    assert set(names) <= set(second.place.names())


def test_the_same_second_twice_overwrites_nothing(
    offsite: ModuleType, second: SimpleNamespace, database_with: Callable
) -> None:
    database = database_with(1)
    offsite.run_copy(second.settings, database, now=NOW)
    stored = second.place.get(name_at(NOW))
    with pytest.raises(offsite.BackupError, match="already exists"):
        offsite.run_copy(second.settings, database_with(2), now=NOW)
    assert second.place.get(name_at(NOW)) == stored


def test_one_place_that_fails_does_not_stop_the_other(
    offsite: ModuleType, storage: SimpleNamespace, database_with: Callable, tmp_path: Path
) -> None:
    settings = s3_settings(offsite, storage)
    settings.folder = tmp_path / "disk that is not connected"
    with pytest.raises(offsite.BackupError, match="folder: There is no folder") as failure:
        offsite.run_copy(settings, database_with(1), now=NOW)
    assert list(storage.objects) == [f"ast/{name_at(NOW)}"]
    assert "Stored" in str(failure.value)
    # A missing disk is not replaced by a new folder on this one.
    assert not settings.folder.exists()


def test_a_folder_inside_the_repository_is_refused(offsite: ModuleType) -> None:
    with pytest.raises(offsite.BackupError, match="inside the repository"):
        offsite.FolderPlace(ROOT_DIR / "docs")


# Storage


def test_the_list_is_read_to_its_end(offsite: ModuleType, storage: SimpleNamespace) -> None:
    names = [name_at(NOW - timedelta(days=day)) for day in range(5)]
    for name in names:
        storage.objects[f"ast/{name}"] = b"-"
    place = offsite.open_place("s3", s3_settings(offsite, storage))
    assert sorted(place.names()) == sorted(names)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"s3_secret": "wrong-secret-value"}, "403 SignatureDoesNotMatch. Check the key"),
        ({"s3_bucket": "missing"}, "404 NoSuchBucket. Check the name of the bucket"),
        ({"s3_endpoint": "http://storage.example.com"}, "must start with https://"),
        ({"s3_endpoint": "https://storage.example.com/copies"}, "a host name only"),
        ({"s3_endpoint": "http://127.0.0.1:9"}, "does not answer"),
    ],
)
def test_mistakes_in_the_settings_are_explained_without_the_secret(
    offsite: ModuleType,
    storage: SimpleNamespace,
    database_with: Callable,
    changes: dict,
    message: str,
) -> None:
    settings = s3_settings(offsite, storage, **changes)
    with pytest.raises(offsite.BackupError) as failure:
        offsite.run_copy(settings, database_with(1), now=NOW)
    text = str(failure.value)
    assert message in text
    assert SECRET not in text and "wrong-secret-value" not in text
    assert SECRET not in repr(settings)


def test_a_redirect_is_not_followed(
    offsite: ModuleType, storage: SimpleNamespace, database_with: Callable
) -> None:
    storage.redirect = f"{storage.address}/other"
    with pytest.raises(offsite.BackupError, match="307"):
        offsite.run_copy(s3_settings(offsite, storage), database_with(1), now=NOW)
    assert all(path == "/copies" for _method, path in storage.requests)


# Restoring


def test_the_newest_copy_is_restored_and_an_older_one_on_request(
    offsite: ModuleType, second: SimpleNamespace, database_with: Callable, tmp_path: Path
) -> None:
    older, newer = NOW - timedelta(days=7), NOW - timedelta(days=1)
    second.place.put(name_at(older), database_with(4).read_bytes())
    second.place.put(name_at(newer), database_with(5).read_bytes())
    missing = tmp_path / "no-database.sqlite3"
    offsite.run_restore(second.settings, missing, output=tmp_path / "a", now=NOW)
    offsite.run_restore(
        second.settings, missing, output=tmp_path / "b", name=name_at(older), now=NOW
    )
    assert offsite.check_copy(tmp_path / "a").workouts == 5
    assert offsite.check_copy(tmp_path / "b").workouts == 4
    assert not missing.exists()


def test_a_restore_never_replaces_a_file(
    offsite: ModuleType, second: SimpleNamespace, database_with: Callable, tmp_path: Path
) -> None:
    database = database_with(1)
    offsite.run_copy(second.settings, database, now=NOW)
    before = database.read_bytes()
    taken = tmp_path / "taken.sqlite3"
    taken.write_text("mine")
    for output, message in (
        (database, "never restored over the working database"),
        (taken, "already exists"),
        (ROOT_DIR / "docs" / "copy.sqlite3", "inside the repository"),
    ):
        with pytest.raises(offsite.BackupError, match=message):
            offsite.run_restore(second.settings, database, output=output, now=NOW)
    assert (database.read_bytes(), taken.read_text()) == (before, "mine")


def test_an_old_newest_copy_is_reported(
    offsite: ModuleType, second: SimpleNamespace, database_with: Callable, tmp_path: Path
) -> None:
    database = database_with(1)
    second.place.put(name_at(NOW - timedelta(days=9)), database.read_bytes())
    with pytest.raises(offsite.BackupError, match="THE NEWEST COPY IS OLD: more than 8 days"):
        offsite.run_restore(second.settings, database, output=tmp_path / "a", now=NOW)
    assert offsite.check_copy(tmp_path / "a").workouts == 1


@pytest.mark.parametrize("ending", ["-journal", "-wal", "-shm"])
def test_a_restore_refuses_the_leftovers_of_another_database(
    offsite: ModuleType,
    second: SimpleNamespace,
    database_with: Callable,
    tmp_path: Path,
    ending: str,
) -> None:
    """SQLite would apply them to the restored file."""
    database = database_with(1)
    offsite.run_copy(second.settings, database, now=NOW)
    target = tmp_path / "ast.sqlite3"
    target.with_name(target.name + ending).write_bytes(b"of another database")
    with pytest.raises(offsite.BackupError, match="belongs to another database"):
        offsite.run_restore(second.settings, database, output=target, now=NOW)
    assert not target.exists()


def statement(sql: str) -> Callable[[Path], None]:
    def change(path: Path) -> None:
        connection = sqlite3.connect(path)
        connection.execute(sql)
        connection.commit()
        connection.close()

    return change


def scramble(path: Path) -> None:
    content = bytearray(path.read_bytes())
    content[8192:-4096] = b"\x55" * (len(content) - 12288)
    path.write_bytes(content)


@pytest.mark.parametrize(
    ("damage", "message"),
    [
        (scramble, "damaged|cannot be read"),
        (lambda path: path.write_bytes(path.read_bytes()[:20000]), "damaged|cannot be read"),
        (lambda path: path.write_bytes(b"not a database, but some text" * 40), "cannot be read"),
        (lambda path: path.write_bytes(b""), "not a database of AST"),
        (statement("UPDATE workouts SET user_id = 'nobody'"), "point to rows that do not exist"),
        (statement("UPDATE alembic_version SET version_num = '9999_later'"), "Update AST first"),
        (statement("DELETE FROM alembic_version"), "is missing"),
        (statement("UPDATE workouts SET updated_at = 'private text'"), "A date in the file"),
    ],
)
def test_a_bad_copy_is_named_and_its_file_removed(
    offsite: ModuleType,
    second: SimpleNamespace,
    database_with: Callable,
    tmp_path: Path,
    damage: Callable[[Path], None],
    message: str,
) -> None:
    broken = database_with(2, "broken.sqlite3")
    damage(broken)
    second.place.put(name_at(NOW), broken.read_bytes())
    target = tmp_path / "restored.sqlite3"
    with pytest.raises(offsite.BackupError, match=message) as failure:
        offsite.run_restore(second.settings, database_with(2), output=target, now=NOW)
    assert "IS NOT GOOD" in str(failure.value)
    assert not target.exists()


def test_a_copy_of_an_earlier_schema_is_good_and_named(
    offsite: ModuleType, database_with: Callable, tmp_path: Path
) -> None:
    database = database_with(1)
    _head, known = offsite.schema_versions()
    earlier = sorted(known)[-2]
    statement(f"UPDATE alembic_version SET version_num = '{earlier}'")(database)
    lines = offsite.describe(offsite.check_copy(database), NOW, None)
    assert "run the migration after restoring" in lines[1]


# The command


def test_the_command_reports_failures_with_exit_code_1(
    offsite: ModuleType,
    database_with: Callable,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    windows: list[str] = []
    monkeypatch.setattr(offsite, "show_window", windows.append)
    database = str(database_with(1))
    assert offsite.main(["copy", "--database", database, "--window"]) == 1
    assert "No second place is set" in capsys.readouterr().err
    assert "No second place is set" in windows[0]

    monkeypatch.setenv("AST_BACKUP_S3_BUCKET", "copies")
    assert offsite.main(["copy", "--database", database]) == 1
    assert "AST_BACKUP_S3_ENDPOINT, AST_BACKUP_S3_KEY_ID" in capsys.readouterr().err
    monkeypatch.delenv("AST_BACKUP_S3_BUCKET")

    monkeypatch.setenv("AST_BACKUP_FOLDER", str(tmp_path / "second"))
    assert offsite.main(["copy", "--database", database]) == 1
    (tmp_path / "second").mkdir()
    assert offsite.main(["copy", "--database", str(tmp_path / "missing.sqlite3")]) == 1
    assert "There is no database" in capsys.readouterr().err
    assert offsite.main(["copy", "--database", database, "--window"]) == 0
    assert offsite.main(["list"]) == 0
    output = str(tmp_path / "restored.sqlite3")
    assert offsite.main(["restore", "--database", database, "--output", output]) == 0
    assert "The copy is good." in capsys.readouterr().out
    assert len(windows) == 1


@pytest.mark.parametrize("place", ["snapshot", "run_copy"])
def test_an_unexpected_error_of_the_task_is_shown_without_its_content(
    place: str,
    offsite: ModuleType,
    database_with: Callable,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    windows: list[str] = []

    def broken(*_arguments: object, **_options: object) -> None:
        raise ValueError(f"Invalid header value {SECRET}")

    monkeypatch.setattr(offsite, "show_window", windows.append)
    monkeypatch.setattr(offsite, place, broken)
    monkeypatch.setenv("AST_BACKUP_FOLDER", str(tmp_path))
    assert offsite.main(["copy", "--database", str(database_with(1)), "--window"]) == 1
    text = capsys.readouterr().err
    assert windows == [text.rstrip("\n")]
    assert "Unexpected error: ValueError in test_offsite_backup.py" in text
    assert SECRET not in text


def test_a_damaged_working_database_is_called_that(
    offsite: ModuleType, second: SimpleNamespace, database_with: Callable
) -> None:
    database = database_with(2)
    scramble(database)
    with pytest.raises(offsite.BackupError, match="THE BACKUP FAILED") as failure:
        offsite.run_copy(second.settings, database, now=NOW)
    assert "The working database could not be copied" in str(failure.value)
    assert second.place.names() == []


def test_two_places_need_a_choice_for_a_restore(
    offsite: ModuleType, storage: SimpleNamespace, database_with: Callable, tmp_path: Path
) -> None:
    settings = s3_settings(offsite, storage)
    settings.folder = tmp_path / "second"
    settings.folder.mkdir()
    database = database_with(1)
    offsite.run_copy(settings, database, now=NOW)
    with pytest.raises(offsite.BackupError, match="--only folder or --only s3"):
        offsite.run_restore(settings, database, output=tmp_path / "a", now=NOW)
    for only in ("folder", "s3"):
        offsite.run_restore(settings, database, output=tmp_path / only, only=only, now=NOW)
