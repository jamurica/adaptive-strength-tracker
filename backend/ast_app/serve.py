"""Start the server of hosted mode: ``python -m ast_app.serve --host 0.0.0.0 --port 8080``.

Every refusal is one readable message and exit code 1. Local mode is normally started with
``scripts/start.ps1``; here it runs too, but only on the loopback interface.
"""

import argparse
import sys
from collections.abc import Sequence
from ipaddress import ip_address

import uvicorn
from pydantic import ValidationError

from ast_app.config import Settings
from ast_app.hosting import UnsafeConfiguration


def is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


def server_config(host: str, port: int) -> uvicorn.Config:
    """Checks the settings and the address, then loads the application."""
    settings = Settings()
    if settings.mode == "local" and not is_loopback(host):
        raise UnsafeConfiguration(
            [
                f"Local mode has no sign-in, so it listens on this computer only, not on {host}.",
            ],
            mode="local",
        )
    # Loading the module checks the rest of a hosted configuration.
    from ast_app.main import app

    # The address of a client is not used, so no header of a proxy is trusted for it.
    return uvicorn.Config(
        app, host=host, port=port, proxy_headers=False, server_header=False, log_level="info"
    )


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m ast_app.serve", description="Start AST.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    options = parser.parse_args(arguments)
    try:
        config = server_config(options.host, options.port)
    except UnsafeConfiguration as error:
        print(error, file=sys.stderr)
        return 1
    except ValidationError as error:
        # Names and reasons only: a value of a setting may be a secret.
        lines = [
            f"- {' '.join(str(part) for part in item['loc']) or 'settings'}: {item['msg']}"
            for item in error.errors(include_input=False, include_url=False)
        ]
        print("AST does not start with these settings:\n" + "\n".join(lines), file=sys.stderr)
        return 1
    uvicorn.Server(config).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
