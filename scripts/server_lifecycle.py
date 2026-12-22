"""Lifecycle of the temporary API servers that Playwright starts.

`tests/serve_e2e.py` (E2E tests) and `scripts/serve_demo.py` (README screenshots) each serve a
database in a temporary folder. The folder must not outlive the server:

- A stop signal (SIGTERM, SIGINT, and SIGBREAK on Windows) ends the process through `SystemExit`,
  so the folder is removed on the way out. Without this, uvicorn raises the signal again with the
  default handler after its shutdown, and the process ends inside the `with` block.
- With `AST_EXIT_ON_STDIN_EOF=1`, set by `frontend/e2e/serve-api.mjs`, the server stops when its
  standard input ends, that is when its parent process is gone, even if that parent was killed.
- A forced stop (Playwright uses `taskkill /T /F` on Windows) runs no Python code. Each folder
  therefore holds a marker with the server's process ID and the Playwright run, and
  `frontend/e2e/server-folders.ts` removes folders whose server has stopped.
"""

import json
import os
import signal
import sys
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn
from fastapi import FastAPI

MARKER_NAME = "ast-server.json"
RUN_ID_VARIABLE = "AST_E2E_RUN_ID"
STDIN_WATCH_VARIABLE = "AST_EXIT_ON_STDIN_EOF"


def _exit(_signal_number: int, _frame: object) -> None:
    sys.exit(0)


def exit_on_stop_signals() -> None:
    """End the process with `SystemExit` on a stop signal, so `with` blocks clean up."""
    for name in ("SIGTERM", "SIGINT", "SIGBREAK"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), _exit)


@contextmanager
def server_folder(prefix: str) -> Iterator[Path]:
    """A temporary folder with a marker for `server-folders.ts`, removed when the block ends."""
    # ignore_cleanup_errors: a file still open after a stop during startup must not hide the
    # original error. The marker lets the next Playwright run remove what is left.
    with TemporaryDirectory(prefix=prefix, ignore_cleanup_errors=True) as directory:
        path = Path(directory)
        marker = {"pid": os.getpid(), "run_id": os.environ.get(RUN_ID_VARIABLE)}
        (path / MARKER_NAME).write_text(json.dumps(marker), encoding="utf-8")
        yield path


def _stop_at_end_of_input(server: uvicorn.Server) -> None:
    # os.read on the descriptor, not sys.stdin: a daemon thread blocked inside the buffered
    # reader can abort the interpreter at shutdown.
    try:
        while os.read(0, 4096):
            pass
    except OSError:
        pass
    server.should_exit = True


def serve(application: FastAPI, port: int) -> None:
    """Run uvicorn on the loopback interface until a stop signal or, if enabled, end of input."""
    server = uvicorn.Server(
        uvicorn.Config(application, host="127.0.0.1", port=port, log_level="warning")
    )
    if os.environ.get(STDIN_WATCH_VARIABLE) == "1":
        threading.Thread(target=_stop_at_end_of_input, args=(server,), daemon=True).start()
    server.run()
