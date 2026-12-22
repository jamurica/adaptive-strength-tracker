"""The temporary API servers for E2E tests and screenshots remove their folder when they stop."""

import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "scripts"))

from server_lifecycle import MARKER_NAME, RUN_ID_VARIABLE, server_folder  # noqa: E402

SERVERS = [("tests/serve_e2e.py", "ast-e2e-"), ("scripts/serve_demo.py", "ast-demo-")]


def test_server_folder_holds_a_marker_and_is_removed(tmp_path, monkeypatch):
    monkeypatch.setenv(RUN_ID_VARIABLE, "synthetic-run")
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))

    with server_folder("ast-e2e-") as directory:
        assert directory.parent == tmp_path
        assert directory.name.startswith("ast-e2e-")
        marker = json.loads((directory / MARKER_NAME).read_text(encoding="utf-8"))
        assert marker == {"pid": os.getpid(), "run_id": "synthetic-run"}
        (directory / "synthetic.sqlite3").write_text("synthetic", encoding="utf-8")

    assert not directory.exists()


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def wait_until_healthy(process: subprocess.Popen, port: int, log: Path) -> None:
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        if process.poll() is not None:
            pytest.fail(f"Server exited early with {process.returncode}:\n{log.read_text()}")
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/v1/health", timeout=2):
                return
        except OSError:
            time.sleep(0.2)
    process.kill()
    pytest.fail(f"Server did not answer:\n{log.read_text()}")


@pytest.mark.parametrize("stop", ["end of input", "stop signal"])
@pytest.mark.parametrize(("script", "prefix"), SERVERS, ids=["e2e", "demo"])
def test_server_removes_its_folder_when_it_stops(tmp_path, script, prefix, stop):
    temporary = tmp_path / "temp"
    temporary.mkdir()
    port = free_port()
    environment = {
        **os.environ,
        "TMPDIR": str(temporary),
        "TEMP": str(temporary),
        "TMP": str(temporary),
        "AST_E2E_API_PORT": str(port),
        RUN_ID_VARIABLE: "synthetic-run",
    }
    environment.pop("AST_DATABASE_URL", None)
    if stop == "end of input":
        environment["AST_EXIT_ON_STDIN_EOF"] = "1"
    else:
        environment.pop("AST_EXIT_ON_STDIN_EOF", None)
    # A new process group on Windows, so that CTRL_BREAK_EVENT reaches only the server.
    flags = subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0
    log = tmp_path / "server.log"
    with log.open("w") as output:
        process = subprocess.Popen(
            [sys.executable, script],
            cwd=ROOT_DIR,
            env=environment,
            stdin=subprocess.PIPE,
            stdout=output,
            stderr=subprocess.STDOUT,
            creationflags=flags,
        )
        try:
            wait_until_healthy(process, port, log)
            folders = list(temporary.glob(f"{prefix}*"))
            assert len(folders) == 1
            marker = json.loads((folders[0] / MARKER_NAME).read_text(encoding="utf-8"))
            assert isinstance(marker["pid"], int)
            assert marker["run_id"] == "synthetic-run"

            if stop == "end of input":
                process.stdin.close()
            elif sys.platform == "win32":
                process.send_signal(signal.CTRL_BREAK_EVENT)
            else:
                process.send_signal(signal.SIGTERM)
            assert process.wait(timeout=30) == 0, log.read_text()
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()

    assert not folders[0].exists(), log.read_text()
    assert list(temporary.iterdir()) == []
