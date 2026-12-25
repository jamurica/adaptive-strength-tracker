"""Hosted mode with a synthetic sign-in and a synthetic built page (docs/plans/V0.6.md, V0.6c)."""

import os
import subprocess
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Annotated

import pytest
from ast_app import serve
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.hosting import (
    MAX_BODY_BYTES,
    SECURITY_HEADERS,
    UnsafeConfiguration,
    check_hosted,
    is_loopback,
    public_host,
)
from ast_app.main import create_app
from ast_app.models import LOCAL_USER_ID
from ast_app.transfer import MAX_FILE_BYTES
from fastapi import Header, HTTPException
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.websockets import WebSocketDisconnect

ROOT = Path(__file__).resolve().parents[1]
API = "/api/v1"
HOST = "ast.example.com"
ORIGIN = f"https://{HOST}"
SIGNED_IN = {"X-Test-User": LOCAL_USER_ID}
WRITING = {**SIGNED_IN, "Origin": ORIGIN}
MEASUREMENT = {"measured_on": "2026-12-01", "body_mass_kg": 80}


def identify(x_test_user: Annotated[str | None, Header()] = None) -> str:
    """Stands for the sign-in that the next checkpoint adds."""
    if x_test_user is None:
        raise HTTPException(401, "Sign in to continue.")
    return x_test_user


@pytest.fixture
def page(tmp_path: Path) -> Path:
    folder = tmp_path / "dist"
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_text("<!doctype html><title>Synthetic page</title>", "utf-8")
    (folder / "assets" / "index-abc123.js").write_text("export {}", "utf-8")
    (tmp_path / "secret.txt").write_text("not part of the page", "utf-8")
    return folder


@pytest.fixture
def hosted_settings(settings: Settings, page: Path) -> Callable[..., Settings]:
    def create(**changes: object) -> Settings:
        values = {
            "mode": "hosted",
            "public_url": ORIGIN,
            "static_dir": page,
            "database_url": settings.database_url,
            **changes,
        }
        return Settings(
            _env_file=None, **{key: value for key, value in values.items() if value is not None}
        )

    return create


@pytest.fixture
def hosted(hosted_settings: Callable[..., Settings]) -> Iterator[TestClient]:
    application = create_app(hosted_settings(), identify=identify)
    with TestClient(application, base_url=ORIGIN, raise_server_exceptions=False) as session:
        yield session


@pytest.fixture(autouse=True)
def no_settings_of_the_computer(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("AST_MODE", "AST_PUBLIC_URL", "AST_STATIC_DIR", "AST_FRONTEND_ORIGINS"):
        monkeypatch.delenv(name, raising=False)


# Starting


@pytest.mark.parametrize(
    ("public_url", "host"),
    [
        (ORIGIN, HOST),
        (f"{ORIGIN}/", HOST),
        ("https://AST-Demo.fly.dev", "ast-demo.fly.dev"),
        ("http://ast.example.com", None),
        ("ast.example.com", None),
        ("https://", None),
        ("https://*", None),
        ("https://*.example.com", None),
        ("https://ast.example.com:8443", None),
        ("https://ast.example.com/tracker", None),
        ("https://ast.example.com//", None),
        ("https://ast.example.com?x=1", None),
        ("https://ast.example.com#x", None),
        ("https://someone:word@ast.example.com", None),
        ("https://ast.example.com, https://evil.example.com", None),
        (" https://ast.example.com", None),
        ("https://ast.exam\nple.com", None),
        ("https://localhost", None),
        ("https://ast", None),
        ("https://ast.local", None),
        ("https://ast.internal", None),
        ("https://127.0.0.1", None),
        ("https://203.0.113.7", None),
        ("https://[::1]", None),
        ("https://[bad", None),
        ("https://-ast.example.com", None),
        ("https://ast.example.com.", None),
        ("https://ąst.example.com", None),
    ],
)
def test_public_address(public_url: str, host: str | None) -> None:
    assert public_host(public_url) == host


def test_a_safe_configuration_starts(hosted_settings: Callable[..., Settings]) -> None:
    assert check_hosted(hosted_settings(), identify) == HOST


def test_no_setting_starts_hosted_mode_without_a_sign_in(
    hosted_settings: Callable[..., Settings],
) -> None:
    with pytest.raises(UnsafeConfiguration) as error:
        create_app(hosted_settings())
    assert error.value.problems == [
        "This version has no sign-in yet, so everybody could read and change the training data."
    ]


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"public_url": None}, "AST_PUBLIC_URL is missing"),
        ({"public_url": ""}, "AST_PUBLIC_URL is missing"),
        ({"public_url": "http://ast.example.com"}, "AST_PUBLIC_URL must be https://"),
        ({"frontend_origins": ("https://other.example.com",)}, "AST_FRONTEND_ORIGINS belongs"),
        ({"database_url": None}, "AST_DATABASE_URL is missing"),
        ({"database_url": "sqlite://"}, "must be an SQLite file"),
        ({"database_url": "postgresql://name:word@db.example.com/ast"}, "must be an SQLite file"),
        ({"static_dir": ROOT / "docs"}, "The built page is missing"),
        ({"static_dir": ROOT / "frontend" / "e2e"}, "The built page is missing"),
    ],
)
def test_each_unsafe_setting_is_refused(
    hosted_settings: Callable[..., Settings], changes: dict[str, object], expected: str
) -> None:
    with pytest.raises(UnsafeConfiguration) as error:
        create_app(hosted_settings(**changes), identify=identify)
    assert len(error.value.problems) == 1
    assert expected in error.value.problems[0]
    # Addresses can hold a password, so the message never repeats a value.
    assert "word" not in str(error.value)


def test_a_missing_database_is_refused_and_not_created(
    hosted_settings: Callable[..., Settings], tmp_path: Path
) -> None:
    missing = tmp_path / "missing.sqlite3"
    settings = hosted_settings(database_url=f"sqlite:///{missing.as_posix()}")
    with pytest.raises(UnsafeConfiguration, match="does not exist"):
        create_app(settings, identify=identify)
    assert not missing.exists()


def test_a_folder_of_the_page_never_publishes_more_than_the_page(
    hosted_settings: Callable[..., Settings], page: Path, settings: Settings
) -> None:
    source = page.parent / "source"
    source.mkdir()
    (source / "index.html").write_text("<script src='/src/main.tsx'></script>", "utf-8")
    with pytest.raises(UnsafeConfiguration, match="The built page is missing"):
        create_app(hosted_settings(static_dir=source), identify=identify)
    inside = page / "ast.sqlite3"
    inside.write_bytes(b"")
    with pytest.raises(UnsafeConfiguration, match="The database is inside AST_STATIC_DIR"):
        create_app(
            hosted_settings(database_url=f"sqlite:///{inside.as_posix()}"), identify=identify
        )


def test_all_problems_are_reported_together(hosted_settings: Callable[..., Settings]) -> None:
    settings = hosted_settings(public_url=None, database_url=None, static_dir=ROOT / "docs")
    with pytest.raises(UnsafeConfiguration) as error:
        create_app(settings)
    assert len(error.value.problems) == 4


def test_the_mode_is_never_guessed() -> None:
    assert Settings(_env_file=None).mode == "local"
    with pytest.raises(ValidationError):
        Settings(_env_file=None, mode="Hosted ")
    with pytest.raises(ValidationError, match="AST_PUBLIC_URL needs AST_MODE=hosted"):
        Settings(_env_file=None, public_url=ORIGIN)


# The start command


@pytest.mark.parametrize("host", ["0.0.0.0", "::", "192.168.1.5", "ast.example.com", ""])
def test_local_mode_listens_on_this_computer_only(
    host: str, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(serve.uvicorn.Server, "run", lambda _server: pytest.fail("It started."))
    assert serve.main(["--host", host]) == 1
    assert "AST does not start in local mode" in capsys.readouterr().err


def test_local_mode_starts_on_loopback(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AST_DATABASE_URL", settings.database_url)
    started = []
    monkeypatch.setattr(serve.uvicorn.Server, "run", lambda server: started.append(server.config))
    for host in ("127.0.0.1", "localhost", "::1"):
        assert serve.main(["--host", host, "--port", "8123"]) == 0
    assert [(item.host, item.port) for item in started] == [
        ("127.0.0.1", 8123),
        ("localhost", 8123),
        ("::1", 8123),
    ]


def run_command(*command: str, **variables: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *command],
        cwd=ROOT,
        env={**os.environ, **variables},
        capture_output=True,
        text=True,
        encoding="utf-8",
        stdin=subprocess.DEVNULL,
        timeout=60,
    )


def test_the_commands_refuse_hosted_mode_today(settings: Settings, page: Path) -> None:
    variables = {
        "AST_MODE": "hosted",
        "AST_PUBLIC_URL": ORIGIN,
        "AST_STATIC_DIR": str(page),
        "AST_DATABASE_URL": settings.database_url,
        "PYTHONIOENCODING": "utf-8",
    }
    result = run_command("-m", "ast_app.serve", "--host", "0.0.0.0", "--port", "0", **variables)
    assert result.returncode == 1
    assert "This version has no sign-in yet" in result.stderr
    assert "Traceback" not in result.stderr
    # The usual command of uvicorn cannot go around the check.
    result = run_command("-m", "uvicorn", "ast_app.main:app", "--port", "0", **variables)
    assert result.returncode != 0
    assert "This version has no sign-in yet" in result.stderr


def test_a_misspelled_mode_is_a_short_message() -> None:
    result = run_command("-m", "ast_app.serve", AST_MODE="host", PYTHONIOENCODING="utf-8")
    assert result.returncode == 1
    assert "AST does not start with these settings" in result.stderr
    assert "Traceback" not in result.stderr


# One server for the page and the API


def test_the_page_and_the_api_come_from_one_server(hosted: TestClient) -> None:
    page = hosted.get("/")
    assert (page.status_code, "Synthetic page" in page.text) == (200, True)
    assert page.headers["Cache-Control"] == "no-cache"
    script = hosted.get("/assets/index-abc123.js")
    assert script.status_code == 200
    assert "javascript" in script.headers["Content-Type"]
    assert script.headers["Cache-Control"] == "public, max-age=31536000, immutable"
    assert hosted.get(f"{API}/health").json() == {"status": "ok"}
    assert hosted.get(f"{API}/workouts", headers=SIGNED_IN).json() == []


@pytest.mark.parametrize(
    "path",
    [
        "/secret.txt",
        "/../secret.txt",
        "/%2e%2e/secret.txt",
        "/assets/..%2f..%2fsecret.txt",
        "/..%5csecret.txt",
        "/assets/missing.js",
        "/docs",
        "/redoc",
        "/openapi.json",
        "/api",
        f"{API}/unknown",
    ],
)
def test_other_addresses_are_not_found(hosted: TestClient, path: str) -> None:
    answer = hosted.get(path)
    assert answer.status_code == 404
    assert answer.json() == {"detail": "Not Found"}
    # A missing file must not be remembered as missing.
    assert answer.headers["Cache-Control"] == "no-store"


def assert_protected(headers: object) -> None:
    for name, value in SECURITY_HEADERS.items():
        assert headers[name] == value, name


def test_every_answer_has_the_security_headers(
    hosted: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    answers = {
        200: hosted.get("/"),
        201: hosted.post(f"{API}/body-measurements", json=MEASUREMENT, headers=WRITING),
        400: hosted.get("/", headers={"Host": "other.example.com"}),
        401: hosted.get(f"{API}/workouts"),
        403: hosted.post(f"{API}/body-measurements", json={}, headers=SIGNED_IN),
        404: hosted.get(f"{API}/unknown"),
        405: hosted.post("/", headers=WRITING),
        422: hosted.post(f"{API}/body-measurements", json={}, headers=WRITING),
    }
    monkeypatch.setattr("ast_app.workouts.recorded_discomfort", lambda *_: 1 / 0)
    answers[500] = hosted.get(f"{API}/workouts", headers=SIGNED_IN)
    assert {status: answer.status_code for status, answer in answers.items()} == {
        status: status for status in answers
    }
    for answer in answers.values():
        assert_protected(answer.headers)
    for status in (201, 401, 403, 404, 422, 500):
        assert answers[status].headers["Cache-Control"] == "no-store"
    # An error says nothing about its cause.
    assert answers[500].json() == {"detail": "The server could not answer. Try again."}


def test_the_content_policy_allows_no_foreign_or_inline_script() -> None:
    policy = SECURITY_HEADERS["Content-Security-Policy"]
    assert "default-src 'none'" in policy
    assert "frame-ancestors 'none'" in policy
    for word in ("unsafe-inline", "unsafe-eval", "http:", "https:", "*"):
        assert word not in policy


# Who may ask


def test_only_the_own_host_is_answered(hosted: TestClient) -> None:
    for host in ("127.0.0.1", "localhost", "www.ast.example.com", "ast.example.com.evil.com", ""):
        assert hosted.get(f"{API}/health", headers={"Host": host}).status_code == 400
    assert hosted.get(f"{API}/health", headers={"Host": HOST}).status_code == 200


def test_a_change_needs_the_own_origin(hosted: TestClient) -> None:
    refused = [
        None,
        "null",
        "http://ast.example.com",
        "https://ast.example.com:8443",
        "https://evil.example.com",
        "https://ast.example.com.evil.com",
        "http://127.0.0.1:5173",
        "",
    ]
    for origin in refused:
        headers = SIGNED_IN if origin is None else {**SIGNED_IN, "Origin": origin}
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            answer = hosted.request(
                method, f"{API}/body-measurements", json=MEASUREMENT, headers=headers
            )
            assert answer.status_code == 403, (origin, method)
    assert hosted.get(f"{API}/body-measurements", headers=SIGNED_IN).json() == []
    answer = hosted.post(f"{API}/body-measurements", json=MEASUREMENT, headers=WRITING)
    assert answer.status_code == 201


def test_every_endpoint_but_health_needs_the_sign_in(hosted: TestClient) -> None:
    checked = []
    for route in hosted.app.routes:
        if not isinstance(route, APIRoute):
            continue
        path = route.path
        for name in route.param_convertors:
            path = path.replace(f"{{{name}}}", "00000000-0000-4000-8000-0000000000aa")
        for method in route.methods - {"HEAD"}:
            answer = hosted.request(method, path, headers={"Origin": ORIGIN})
            if route.path == f"{API}/health":
                assert answer.status_code == 200
                continue
            assert answer.status_code == 401, (method, route.path)
            checked.append((method, route.path))
    assert len(checked) > 60


def test_the_signed_in_person_is_the_owner(hosted: TestClient) -> None:
    other = {**SIGNED_IN, "X-Test-User": "00000000-0000-4000-8000-000000000002"}
    hosted.post(f"{API}/body-measurements", json=MEASUREMENT, headers=WRITING)
    assert len(hosted.get(f"{API}/body-measurements", headers=SIGNED_IN).json()) == 1
    assert hosted.get(f"{API}/body-measurements", headers=other).json() == []


def test_a_body_that_is_too_large_is_refused_before_the_sign_in(hosted: TestClient) -> None:
    path = f"{API}/body-measurements"
    large = b" " * (MAX_BODY_BYTES + 1)

    def pieces() -> Iterator[bytes]:
        for start in range(0, len(large), 65_536):
            yield large[start : start + 65_536]

    # With an announced size, and without one.
    for content in (large, pieces()):
        answer = hosted.post(path, content=content, headers={"Origin": ORIGIN})
        assert answer.status_code == 413
        assert answer.json() == {"detail": "The request is larger than 2 MB."}
        assert_protected(answer.headers)
    # A file of an export may be larger, up to the limit of the import.
    csv = {**WRITING, "Content-Type": "text/csv"}
    file = f"{API}/transfer/workouts.csv"
    assert hosted.post(file, content=large, headers=csv).status_code == 422
    announced = {**csv, "Content-Length": str(MAX_FILE_BYTES + 1)}
    assert hosted.post(file, content=b"", headers=announced).status_code == 413


def test_headers_of_a_proxy_change_nothing(hosted: TestClient) -> None:
    """Everybody can send them. The next checkpoint reads the address of the host's own proxy."""
    claims = {
        "X-Forwarded-For": "127.0.0.1",
        "X-Forwarded-Host": "evil.example.com",
        "X-Forwarded-Proto": "http",
        "Forwarded": "for=127.0.0.1;host=evil.example.com",
    }
    assert hosted.get(f"{API}/workouts", headers=claims).status_code == 401
    assert hosted.get(f"{API}/workouts", headers={**claims, **SIGNED_IN}).status_code == 200
    asked = {**claims, "Host": "evil.example.com", "X-Forwarded-Host": HOST}
    assert hosted.get(f"{API}/health", headers=asked).status_code == 400


def test_no_redirect_leaves_https(hosted: TestClient) -> None:
    for path in (
        f"{API}/workouts/",
        f"{API}/health/",
        "/assets",
        "/assets/",
        f"{ORIGIN}//evil.example.com",
    ):
        answer = hosted.get(path, headers=SIGNED_IN, follow_redirects=False)
        assert (path, answer.status_code) == (path, 404)
        assert "Location" not in answer.headers


def test_a_websocket_is_refused(hosted: TestClient) -> None:
    # With the own host name, so that not the check of the host refuses it.
    for path in ("/", f"{API}/workouts"):
        with (
            pytest.raises(WebSocketDisconnect) as refusal,
            hosted.websocket_connect(path, headers={"Host": HOST}),
        ):
            pass
        assert refusal.value.code == 1008


def test_the_log_of_a_server_holds_no_training_data(
    hosted_settings: Callable[..., Settings], monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = make_engine(hosted_settings())
    try:
        with engine.connect() as connection, pytest.raises(SQLAlchemyError) as error:
            connection.execute(text("SELECT :note FROM missing"), {"note": "Synthetic note"})
    finally:
        engine.dispose()
    assert "Synthetic note" not in str(error.value)

    settings = hosted_settings()
    monkeypatch.setattr(serve, "Settings", lambda: settings)
    monkeypatch.setenv("AST_DATABASE_URL", settings.database_url)
    assert serve.server_config("0.0.0.0", 8080).access_log is False


# Local mode without a sign-in


@pytest.mark.parametrize(
    ("address", "expected"),
    [
        ("127.0.0.1", True),
        ("127.8.9.1", True),
        ("::1", True),
        ("::ffff:127.0.0.1", True),
        ("192.168.1.5", False),
        ("::ffff:192.168.1.5", False),
        ("203.0.113.7", False),
        ("", False),
        ("localhost.evil.com", False),
    ],
)
def test_the_own_computer(address: str, expected: bool) -> None:
    assert is_loopback(address) == expected


def test_local_mode_answers_only_the_own_computer(settings: Settings) -> None:
    """Also when uvicorn or Vite was started by hand on an address of the network."""
    application = create_app(settings)

    def status(address: str = "127.0.0.1", **headers: str) -> int:
        client = TestClient(application, base_url="http://localhost", client=(address, 50000))
        names = {name.replace("_", "-"): value for name, value in headers.items()}
        return client.get(f"{API}/workouts", headers=names).status_code

    # The host name is what a client claims, so it does not help another computer.
    assert status("192.168.1.5") == 403
    assert status("203.0.113.7", Host="127.0.0.1") == 403
    # A tunnel or a proxy on this computer, and Vite for another computer.
    assert status(X_Forwarded_For="192.168.1.5") == 403
    assert status(X_Forwarded_For="127.0.0.1, 203.0.113.7") == 403
    assert status(X_Forwarded_Host="ast.example.com") == 403
    assert status(X_Forwarded_Host="192.168.1.5:5173") == 403
    assert status(Forwarded="for=127.0.0.1") == 403
    assert status(CF_Connecting_IP="203.0.113.7") == 403
    # The normal use, directly and through Vite.
    assert status() == 200
    assert status("::1") == 200
    for host in ("127.0.0.1:5173", "localhost:5173"):
        assert status(X_Forwarded_For="127.0.0.1", X_Forwarded_Host=host) == 200


# Local mode stays as it was


def test_local_mode_is_unchanged(client: TestClient) -> None:
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200
    assert client.get("/").status_code == 404
    health = client.get(f"{API}/health")
    assert health.status_code == 200
    assert not set(SECURITY_HEADERS) & {name.title() for name in health.headers}
    # A program without an Origin, such as a script on this computer, may write.
    path = f"{API}/body-measurements"
    assert client.post(path, json=MEASUREMENT).status_code == 201
    answer = client.post(path, json=MEASUREMENT, headers={"Origin": "https://evil.example.com"})
    assert answer.status_code == 403
