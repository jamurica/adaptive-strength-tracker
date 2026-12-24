from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from sqlite3 import SQLITE_BUSY, SQLITE_LOCKED

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm.exc import StaleDataError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from ast_app import (
    __version__,
    body,
    catalog,
    equipment,
    goals,
    muscles,
    next_workout,
    notation_api,
    notebook,
    progression,
    strength,
    training,
    transfer,
    workouts,
)
from ast_app.config import Settings
from ast_app.database import make_engine

API_PREFIX = "/api/v1"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = make_engine(settings)

    @asynccontextmanager
    async def lifespan(_application: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            engine.dispose()

    application = FastAPI(title="Adaptive Strength Tracker", version=__version__, lifespan=lifespan)
    application.state.settings = settings
    application.state.session_factory = sessionmaker(engine, expire_on_commit=False)
    application.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @application.middleware("http")
    async def validate_origin(request: Request, call_next) -> Response:
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            origin = request.headers.get("origin")
            api_origin = f"{request.url.scheme}://{request.url.netloc}"
            if origin is not None and origin not in (*settings.frontend_origins, api_origin):
                return JSONResponse({"detail": "This request origin is unavailable."}, 403)
        return await call_next(request)

    @application.exception_handler(IntegrityError)
    async def integrity_conflict(_request: Request, _error: IntegrityError) -> JSONResponse:
        return JSONResponse({"detail": "The change conflicts with existing data."}, 409)

    @application.exception_handler(RequestValidationError)
    async def invalid_request(_request: Request, error: RequestValidationError) -> JSONResponse:
        detail = [{key: item[key] for key in ("type", "loc", "msg")} for item in error.errors()]
        return JSONResponse({"detail": detail}, 422)

    @application.exception_handler(OperationalError)
    async def database_unavailable(_request: Request, error: OperationalError) -> JSONResponse:
        sqlite_code = getattr(error.orig, "sqlite_errorcode", 0)
        if sqlite_code & 0xFF in {SQLITE_BUSY, SQLITE_LOCKED}:
            return JSONResponse(
                {"detail": "The database is busy. Try again."},
                503,
                headers={"Retry-After": "1"},
            )
        raise error

    @application.exception_handler(StaleDataError)
    async def revision_conflict(_request: Request, _error: StaleDataError) -> JSONResponse:
        return JSONResponse({"detail": "The workout changed. Reload it and try again."}, 409)

    @application.get(f"{API_PREFIX}/health", tags=["System"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    for router in (
        catalog.router,
        muscles.router,
        equipment.router,
        workouts.router,
        body.router,
        strength.router,
        training.router,
        progression.router,
        next_workout.router,
        goals.router,
        transfer.router,
        notation_api.router,
        notebook.router,
    ):
        application.include_router(router, prefix=API_PREFIX)

    return application


app = create_app()
