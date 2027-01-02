from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from sqlite3 import SQLITE_BUSY, SQLITE_LOCKED

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm.exc import StaleDataError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from ast_app import (
    __version__,
    body,
    cardio,
    catalog,
    data_file,
    data_progress,
    equipment,
    goals,
    lighter_weeks,
    month_summary,
    muscles,
    next_workout,
    notation_api,
    notebook,
    own_plan_hints,
    own_plan_targets,
    own_plan_text,
    own_plan_workouts,
    own_plans,
    plan_preview,
    profile_preview,
    progression,
    remembered_names,
    strength,
    training,
    transfer,
    user_settings,
    workouts,
    year_calendar,
)
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.hosting import (
    BuiltPage,
    Identify,
    LocalClients,
    add_hosted_protection,
    check_hosted,
)
from ast_app.identity import current_user_id

API_PREFIX = "/api/v1"


def add_local_protection(application: FastAPI, settings: Settings) -> None:
    application.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @application.middleware("http")
    async def validate_origin(request: Request, call_next) -> Response:
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            origin = request.headers.get("origin")
            api_origin = f"{request.url.scheme}://{request.url.netloc}"
            if origin is not None and origin not in (*settings.frontend_origins, api_origin):
                return JSONResponse({"detail": "This request origin is unavailable."}, 403)
        return await call_next(request)

    # Added last, so it is asked first: the host name above is only what the client claims.
    application.add_middleware(LocalClients)


def create_app(settings: Settings | None = None, *, identify: Identify | None = None) -> FastAPI:
    """The application. ``identify`` is the sign-in of hosted mode: a dependency that returns the
    user of a request or refuses it. Hosted mode does not start without it.
    """
    settings = settings or Settings()
    hosted = settings.mode == "hosted"
    host = check_hosted(settings, identify) if hosted else None
    engine = make_engine(settings)

    @asynccontextmanager
    async def lifespan(_application: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            engine.dispose()

    # The description of the API helps a developer and an attacker, so only the first one gets it.
    pages = {"openapi_url": None, "docs_url": None, "redoc_url": None} if hosted else {}
    application = FastAPI(
        title="Adaptive Strength Tracker", version=__version__, lifespan=lifespan, **pages
    )
    application.state.settings = settings
    application.state.session_factory = sessionmaker(engine, expire_on_commit=False)
    if host is not None:
        add_hosted_protection(application, host, API_PREFIX)
    else:
        add_local_protection(application, settings)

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

    # Every endpoint but the health check needs the sign-in, also those of the shared catalog.
    guards = [Depends(identify)] if hosted else []
    if hosted:
        application.dependency_overrides[current_user_id] = identify

    for router in (
        catalog.router,
        muscles.router,
        equipment.router,
        workouts.router,
        body.router,
        cardio.router,
        strength.router,
        training.router,
        month_summary.router,
        year_calendar.router,
        progression.router,
        next_workout.router,
        # Before the plans, whose addresses would take "progress" for a plan.
        own_plan_workouts.router,
        own_plan_targets.router,
        own_plan_hints.router,
        plan_preview.router,
        own_plan_text.router,
        own_plans.router,
        goals.router,
        transfer.router,
        data_file.router,
        data_progress.router,
        lighter_weeks.router,
        notation_api.router,
        notebook.router,
        remembered_names.router,
        user_settings.router,
        profile_preview.router,
    ):
        application.include_router(router, prefix=API_PREFIX, dependencies=guards)

    if hosted:
        # After the routers, because it answers every address they leave.
        application.mount("/", BuiltPage(settings.static_dir, API_PREFIX))

    return application


app = create_app()
