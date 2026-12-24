"""Hosted mode: one server for the page and the API, behind HTTPS (docs/plans/V0.6.md, V0.6c).

Hosted mode starts only with a configuration that is safe to publish. In particular it needs a
sign-in, which is code and not a setting: until AST has one, no setting can start a hosted AST.

Local mode, the default, has no sign-in, so it takes one thing from here: ``LocalClients`` answers
only programs on this computer, however the server was started.
"""

import re
from collections.abc import Callable
from ipaddress import IPv6Address, ip_address
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI
from fastapi import HTTPException as Refusal
from fastapi.responses import JSONResponse
from starlette.datastructures import Headers, MutableHeaders
from starlette.exceptions import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from ast_app.config import Settings
from ast_app.database import database_url
from ast_app.transfer import MAX_CSV_BYTES

Identify = Callable[..., str]

PAGE = "index.html"
READING = frozenset({"GET", "HEAD", "OPTIONS"})

# The server reads a body before it asks who sent it, so the size is limited for everybody. A long
# workout is under 100 KB and a pasted notebook under 1 MB.
MAX_BODY_BYTES = 2 * 1024 * 1024

# What a proxy adds about the program that really asks.
FORWARDED_NAMES = ("forwarded", "x-real-ip", "cf-connecting-ip", "true-client-ip", "fly-client-ip")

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
    problems += page_problems(settings)
    if identify is None:
        problems.append(
            "This version has no sign-in yet, so everybody could read and change the training data."
        )
    if problems:
        raise UnsafeConfiguration(problems)
    assert host is not None
    return host


def page_problems(settings: Settings) -> list[str]:
    folder = settings.static_dir.resolve()
    # The source folder has a page too. Only the build puts its files into assets.
    if not (folder / PAGE).is_file() or not (folder / "assets").is_dir():
        return [
            "The built page is missing. Run the frontend build, or set AST_STATIC_DIR to its folder."
        ]
    url = database_url(settings)
    if url.get_backend_name() == "sqlite" and url.database not in {None, "", ":memory:"}:
        if Path(url.database).resolve().is_relative_to(folder):
            return ["The database is inside AST_STATIC_DIR, where everybody could download it."]
    return []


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
        if scope["type"] == "websocket":
            # AST has none, and the checks below are about requests.
            await send({"type": "websocket.close", "code": 1008})
            return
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


class LimitedBodies:
    """Refuses a body that is too large, by its announced size or as soon as it has passed it."""

    def __init__(self, app: ASGIApp, api_prefix: str) -> None:
        self.app = app
        self.files = f"{api_prefix}/transfer/"

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        # The endpoints of the CSV files check the same limit and explain it.
        limit = MAX_CSV_BYTES if scope["path"].startswith(self.files) else MAX_BODY_BYTES
        detail = f"The request is larger than {limit // 1024 // 1024} MB."
        announced = Headers(scope=scope).get("content-length", "0")
        if not announced.isdecimal() or int(announced) > limit:
            await JSONResponse({"detail": detail}, 413)(scope, receive, send)
            return
        received = 0

        async def receive_limited() -> Message:
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > limit:
                raise Refusal(413, detail)
            return message

        await self.app(scope, receive_limited, send)


def is_loopback(address: str) -> bool:
    try:
        found = ip_address(address.strip())
    except ValueError:
        return False
    if isinstance(found, IPv6Address) and found.ipv4_mapped:
        found = found.ipv4_mapped
    return found.is_loopback


class LocalClients:
    """Local mode answers this computer only, whatever address the server listens on.

    A tunnel or a proxy on this computer looks like a local program. It is recognized by the headers
    it adds, also by those of the development server, which passes requests of the page on.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    def is_local(self, scope: Scope) -> bool:
        client = scope.get("client")
        headers = Headers(scope=scope)
        forwarded = [
            item for value in headers.getlist("x-forwarded-for") for item in value.split(",")
        ]
        hosts = [
            item.strip().rsplit(":", 1)[0]
            for value in headers.getlist("x-forwarded-host")
            for item in value.split(",")
        ]
        return (
            client is not None
            and is_loopback(client[0])
            and all(is_loopback(item) for item in forwarded)
            and all(host == "localhost" or is_loopback(host.strip("[]")) for host in hosts)
            and not any(name in headers for name in FORWARDED_NAMES)
        )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and not self.is_local(scope):
            detail = "This AST has no sign-in, so it answers only the computer it runs on."
            await JSONResponse({"detail": detail}, 403)(scope, receive, send)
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
    application.add_middleware(LimitedBodies, api_prefix=api_prefix)
    application.add_middleware(OwnOriginWrites, origin=f"https://{host}")
    application.add_middleware(TrustedHostMiddleware, allowed_hosts=[host], www_redirect=False)
    application.add_middleware(HostedResponses, api_prefix=api_prefix)
