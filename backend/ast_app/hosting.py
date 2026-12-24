"""Hosted mode: one server for the page and the API, behind HTTPS (docs/plans/V0.6.md, V0.6c).

Local mode, the default, does not use this module. Hosted mode starts only with a configuration
that is safe to publish. In particular it needs a sign-in, which is code and not a setting: until
AST has one, no setting can start a hosted AST.
"""

import re
from collections.abc import Callable
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from starlette.datastructures import Headers, MutableHeaders
from starlette.exceptions import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from ast_app.config import Settings
from ast_app.database import database_url

Identify = Callable[..., str]

PAGE = "index.html"
READING = frozenset({"GET", "HEAD", "OPTIONS"})

# Everything comes from the own origin. Pictures may also be drawn by the page itself (data:).
CONTENT_POLICY = "; ".join(
    (
        "default-src 'none'",
        "script-src 'self'",
        "style-src 'self'",
        "img-src 'self' data:",
        "font-src 'self'",
        "connect-src 'self'",
        "manifest-src 'self'",
        "worker-src 'self'",
        "base-uri 'none'",
        "form-action 'self'",
        "frame-ancestors 'none'",
    )
)
SECURITY_HEADERS = {
    "Content-Security-Policy": CONTENT_POLICY,
    "Strict-Transport-Security": "max-age=31536000",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
    "Permissions-Policy": "camera=(), geolocation=(), microphone=(), payment=(), usb=()",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
}

# Names that only a private network resolves. A certificate for them cannot be public.
PRIVATE_NAMES = ("internal", "invalid", "lan", "local", "localdomain", "localhost", "home.arpa")
LABEL = re.compile(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?")


class UnsafeConfiguration(RuntimeError):
    """The settings would publish AST in an unsafe way. The message lists every problem."""

    def __init__(self, problems: list[str], *, mode: str = "hosted") -> None:
        self.problems = problems
        super().__init__(f"AST does not start in {mode} mode:\n- " + "\n- ".join(problems))


def public_host(public_url: str) -> str | None:
    """The host of ``https://name`` when it is one public name and nothing else, else None."""
    if public_url != public_url.strip() or not public_url.isascii():
        return None
    try:
        parts = urlsplit(public_url)
        host = parts.hostname or ""
    except ValueError:
        return None
    # A port, a user name, a path, a query or a fragment is a mistake here.
    if parts.netloc.lower() != host or public_url.removesuffix("/") != f"https://{parts.netloc}":
        return None
    labels = host.split(".")
    if len(labels) < 2 or len(host) > 253 or not all(LABEL.fullmatch(item) for item in labels):
        return None
    # The last label of a name has a letter. Without one it is an IP address.
    if labels[-1].isdigit() or any(
        host == name or host.endswith(f".{name}") for name in PRIVATE_NAMES
    ):
        return None
    return host


def check_hosted(settings: Settings, identify: Identify | None) -> str:
    """The public host name, or UnsafeConfiguration with everything that has to be corrected."""
    problems = []
    host = None
    if not settings.public_url:
        problems.append("AST_PUBLIC_URL is missing. Set the address of the page, https://name.")
    else:
        host = public_host(settings.public_url)
        if host is None:
            problems.append(
                "AST_PUBLIC_URL must be https:// and one public host name, without a port, a path, "
                "a user name or a wildcard."
            )
    if "frontend_origins" in settings.model_fields_set:
        problems.append(
            "AST_FRONTEND_ORIGINS belongs to local mode. Remove it: only the own address may write."
        )
    problems += database_problems(settings)
    if not (settings.static_dir / PAGE).is_file():
        problems.append(
            "The built page is missing. Run the frontend build, or set AST_STATIC_DIR to its folder."
        )
    if identify is None:
        problems.append(
            "This version has no sign-in yet, so everybody could read and change the training data."
        )
    if problems:
        raise UnsafeConfiguration(problems)
    assert host is not None
    return host


def database_problems(settings: Settings) -> list[str]:
    if "database_url" not in settings.model_fields_set:
        return ["AST_DATABASE_URL is missing. Hosted mode never opens the local default database."]
    url = database_url(settings)
    if url.get_backend_name() != "sqlite" or url.database in {None, "", ":memory:"}:
        return ["AST_DATABASE_URL must be an SQLite file."]
    if not Path(url.database).is_file():
        # SQLite would create an empty file, and AST would look as if all data were lost.
        return ["The database file of AST_DATABASE_URL does not exist. AST never creates it."]
    return []


class HostedResponses:
    """Security headers on every answer, also on refusals and errors, and what may be cached."""

    def __init__(self, app: ASGIApp, api_prefix: str) -> None:
        self.app = app
        self.api_prefix = api_prefix

    def cache_control(self, path: str, status: int) -> str:
        if path == self.api_prefix or path.startswith(f"{self.api_prefix}/") or status >= 400:
            return "no-store"
        # The build puts a hash of the content into these names, so a file never changes.
        if path.startswith("/assets/"):
            return "public, max-age=31536000, immutable"
        return "no-cache"

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = False

        async def send_guarded(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                headers = MutableHeaders(scope=message)
                for name, value in SECURITY_HEADERS.items():
                    headers[name] = value
                headers["Cache-Control"] = self.cache_control(scope["path"], message["status"])
            await send(message)

        try:
            await self.app(scope, receive, send_guarded)
        except Exception:
            if not started:
                answer = JSONResponse({"detail": "The server could not answer. Try again."}, 500)
                await answer(scope, receive, send_guarded)
            # The server log still gets the error.
            raise


class OwnOriginWrites:
    """A change needs the own origin. Every browser sends it, so a request without one is refused."""

    def __init__(self, app: ASGIApp, origin: str) -> None:
        self.app = app
        self.origin = origin

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] not in READING:
            if Headers(scope=scope).getlist("origin") != [self.origin]:
                answer = JSONResponse({"detail": "This request origin is unavailable."}, 403)
                await answer(scope, receive, send)
                return
        await self.app(scope, receive, send)


class BuiltPage(StaticFiles):
    """The built page. An unknown address of the API is answered as such, not as a missing file."""

    def __init__(self, directory: Path, api_prefix: str) -> None:
        super().__init__(directory=directory, html=True)
        self.api_root = api_prefix.strip("/").split("/")[0]

    async def get_response(self, path: str, scope: Scope) -> Response:
        if Path(path).parts[:1] == (self.api_root,):
            raise HTTPException(404)
        return await super().get_response(path, scope)


def add_hosted_protection(application: FastAPI, host: str, api_prefix: str) -> None:
    # The last one added is the first to see a request and the last to see its answer.
    application.add_middleware(OwnOriginWrites, origin=f"https://{host}")
    application.add_middleware(TrustedHostMiddleware, allowed_hosts=[host], www_redirect=False)
    application.add_middleware(HostedResponses, api_prefix=api_prefix)
