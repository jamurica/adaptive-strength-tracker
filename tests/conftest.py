import shutil
import sys
from collections.abc import Callable, Iterator
from contextlib import ExitStack
from datetime import date
from pathlib import Path
from types import ModuleType

import pytest
from alembic import command
from alembic.config import Config
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.identity import current_user_id
from ast_app.main import create_app
from ast_app.models import User
from ast_app.seed import seed_catalog
from fastapi.testclient import TestClient
from parts import part_of, split
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[1]
API = "/api/v1"
# Local mode answers only this computer, by the host name and by the address of the client.
LOCAL_URL = "http://127.0.0.1"
LOCAL_CLIENT = ("127.0.0.1", 50000)
OTHER_USER_ID = "00000000-0000-4000-8000-000000000002"


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--part", type=part_of, metavar="NUMBER/PARTS", help="run one part of the suite: 1/3"
    )


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if (part := config.getoption("--part")) is None:
        return
    number, parts = part
    # From the files of the folder, so that a run of some files has the same parts.
    mine = split((path.name for path in Path(__file__).parent.glob("test_*.py")), parts)[number - 1]
    others = [item for item in items if item.path.name not in mine]
    items[:] = [item for item in items if item.path.name in mine]
    config.hook.pytest_deselected(items=others)


@pytest.fixture
def database_factory(tmp_path: Path) -> Callable[[str], Settings]:
    def create(name: str) -> Settings:
        settings = Settings(database_url=f"sqlite:///{(tmp_path / name).as_posix()}")
        migration = Config(str(ROOT / "alembic.ini"))
        migration.attributes["settings"] = settings
        command.upgrade(migration, "head")
        return settings

    return create


@pytest.fixture
def settings(database_factory: Callable[[str], Settings]) -> Settings:
    return database_factory("synthetic-history.sqlite3")


@pytest.fixture
def client_factory() -> Iterator[Callable[[Settings], TestClient]]:
    with ExitStack() as stack:

        def open_client(settings: Settings) -> TestClient:
            return stack.enter_context(
                TestClient(create_app(settings), base_url=LOCAL_URL, client=LOCAL_CLIENT)
            )

        yield open_client


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings), base_url=LOCAL_URL, client=LOCAL_CLIENT) as session:
        yield session


@pytest.fixture
def other_client(settings: Settings) -> Iterator[TestClient]:
    """A client for a second, synthetic owner in the same database as ``client``.

    Only the ``current_user_id`` dependency differs, as it will after login is added in V0.6.
    """
    engine = make_engine(settings)
    try:
        with Session(engine) as session, session.begin():
            session.add(User(id=OTHER_USER_ID))
    finally:
        engine.dispose()
    application = create_app(settings)
    application.dependency_overrides[current_user_id] = lambda: OTHER_USER_ID
    with TestClient(application, base_url=LOCAL_URL, client=LOCAL_CLIENT) as session:
        yield session


@pytest.fixture
def set_today(monkeypatch: pytest.MonkeyPatch) -> Callable[..., None]:
    """The given modules of AST see this day as today.

    A synthetic history has fixed dates, so a view of "today" would change while the calendar goes on,
    and a test of it would fail one day without a change of the program.
    """

    def set_day(day: date, *modules: ModuleType) -> None:
        class FixedDate(date):
            fromisoformat = staticmethod(date.fromisoformat)

            @classmethod
            def today(cls) -> date:
                return day

        for module in modules:
            monkeypatch.setattr(module, "date", FixedDate)

    return set_day


@pytest.fixture
def run_seed(settings: Settings) -> Callable[[], int]:
    def run() -> int:
        engine = make_engine(settings)
        try:
            with Session(engine) as session, session.begin():
                return seed_catalog(session)
        finally:
            engine.dispose()

    return run


@pytest.fixture(scope="session")
def demo_file(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The synthetic demo, made once. Tests use ``demo_database``, a copy of it."""
    scripts = str(ROOT / "scripts")
    sys.path.insert(0, scripts)
    try:
        from seed_demo import create_demo_database
    finally:
        sys.path.remove(scripts)
    path = tmp_path_factory.mktemp("demo") / "ast-demo.sqlite3"
    create_demo_database(path)
    return path


@pytest.fixture
def demo_database(demo_file: Path, tmp_path: Path) -> Path:
    return Path(shutil.copy(demo_file, tmp_path / "ast-demo.sqlite3"))


@pytest.fixture
def bench(client: TestClient, run_seed: Callable[[], int]) -> dict:
    assert run_seed() > 0
    response = client.get(f"{API}/exercises", params={"q": "Barbell Bench Press"})
    assert response.status_code == 200
    exercise = response.json()[0]
    assert exercise["canonical_name"] == "Barbell Bench Press"
    return exercise


@pytest.fixture
def equipment_payload() -> dict:
    return {
        "name": "Synthetic training bar",
        "gym_name": "Synthetic QA gym",
        "equipment_type": "barbell",
        "loading_convention": "total",
        "execution": "bilateral",
        "mechanical_ratio": 1,
        "load_increment_kg": 2.5,
        "available_loads_kg": [20, 40, 60, 80],
    }


@pytest.fixture
def workout_payload(bench: dict) -> dict:
    return {
        "title": "Synthetic bench session",
        "performed_on": "2026-02-16",
        "status": "draft",
        "notes": "Synthetic QA data",
        "readiness": {"sleep_hours": 7.5, "energy": 4, "discomfort": 0},
        "exercises": [
            {
                "exercise_id": bench["id"],
                "loading_convention": "total",
                "execution": "bilateral",
                "sets": [
                    {
                        "set_type": "working",
                        "status": "completed",
                        "weight_kg": 60,
                        "repetitions": 8,
                        "rir": None,
                    },
                    {
                        "set_type": "failed_attempt",
                        "status": "failed",
                        "weight_kg": 80,
                        "repetitions": 1,
                        "rir": 0,
                        "muscular_failure": True,
                    },
                    {
                        "set_type": "back_off",
                        "status": "planned",
                        "weight_kg": None,
                        "repetitions": 10,
                    },
                ],
            }
        ],
    }
