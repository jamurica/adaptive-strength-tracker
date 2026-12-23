"""The synthetic demo database: reproducible, labeled, varied, and never over real data."""

import importlib.util
import sys
from collections import Counter
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path
from types import ModuleType

import pytest
from ast_app.config import ROOT_DIR, Settings
from fastapi.testclient import TestClient

API = "/api/v1"


@pytest.fixture(scope="module")
def demo() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "seed_demo", ROOT_DIR / "scripts" / "seed_demo.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["seed_demo"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def database(demo: ModuleType, tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("demo") / "ast-demo.sqlite3"
    demo.create_demo_database(path)
    return path


def settings_for(path: Path) -> Settings:
    return Settings(database_url=f"sqlite:///{path.as_posix()}")


def exports(client: TestClient) -> tuple[str, str]:
    files = ("workouts.csv", "body-measurements.csv")
    return tuple(client.get(f"{API}/transfer/{name}").text for name in files)


def test_the_same_seed_gives_the_same_database(
    demo: ModuleType,
    database: Path,
    tmp_path: Path,
    client_factory: Callable[[Settings], TestClient],
) -> None:
    again = tmp_path / "again.sqlite3"
    demo.create_demo_database(again)
    first, second = (exports(client_factory(settings_for(path))) for path in (database, again))
    assert first == second
    assert demo.demo_history(seed=1) != demo.demo_history()


def test_the_history_is_labeled_and_varied(demo: ModuleType) -> None:
    history = demo.demo_history()
    assert {item["notes"] for item in history.workouts + history.measurements} == {demo.LABEL}
    assert all(item["title"].startswith("Synthetic · ") for item in history.workouts)

    completed = [item for item in history.workouts if item["status"] == "completed"]
    days = [item["performed_on"] for item in completed]
    assert timedelta(days=120) <= days[-1] - days[0] <= timedelta(days=183)
    assert days[-1] <= demo.DEFAULT_END
    breaks = [later - earlier for earlier, later in zip(days, days[1:], strict=False)]
    assert max(breaks) >= timedelta(days=14)

    entries = [entry for item in completed for entry in item["exercises"]]
    conventions = {entry["loading_convention"] for entry in entries}
    assert conventions == {"total", "per_hand", "bodyweight", "added"}
    sets = [item for entry in entries for item in entry["sets"]]
    assert {item["set_type"] for item in sets} == {
        "warm_up",
        "working",
        "back_off",
        "drop",
        "amrap",
        "failed_attempt",
    }
    statuses = Counter(item["status"] for item in sets)
    assert statuses["failed"] > 0 and statuses["planned"] == 0
    working = [item for item in sets if item["set_type"] == "working"]
    missing = sum(item["rir"] is None for item in working)
    assert 0 < missing < len(working) / 2
    assert any(item["rir"] and item["rir"] % 1 for item in working)


def test_the_demo_fills_the_dashboard_and_analytics(
    demo: ModuleType, database: Path, client_factory: Callable[[Settings], TestClient]
) -> None:
    client = client_factory(settings_for(database))
    as_of = {"as_of": demo.DEFAULT_END.isoformat()}
    dashboard = client.get(f"{API}/dashboard", params=as_of).json()
    assert dashboard["completed_workouts"] > 60 and dashboard["draft_workouts"] == 1
    overview = client.get(f"{API}/analytics/overview", params=as_of).json()
    assert overview["sessions"]["previous"] > 0 and overview["sessions"]["current"] > 0
    assert len(overview["top_muscles"]) == 5 and len(overview["recent"]) == 3

    [bench] = [
        item
        for item in client.get(f"{API}/exercises", params={"q": "Barbell Bench Press"}).json()
        if item["canonical_name"] == "Barbell Bench Press"
    ]
    data = client.get(f"{API}/exercises/{bench['id']}/session-bests", params=as_of).json()
    [group] = data["groups"]
    estimates = [session["best_raw_e1rm"]["value_kg"] for session in group["sessions"]]
    assert estimates[-1] > estimates[0]
    # Progress is not monotonic: there are lighter weeks and a setback after the break.
    assert any(later < earlier for earlier, later in zip(estimates, estimates[1:], strict=False))


def test_the_last_seven_days_show_every_map_level(
    demo: ModuleType, database: Path, client_factory: Callable[[Settings], TestClient]
) -> None:
    client = client_factory(settings_for(database))
    data = client.get(
        f"{API}/analytics/muscle-map", params={"as_of": demo.DEFAULT_END.isoformat()}
    ).json()
    levels = {item["region"]: item["level"] for item in data["regions"]}
    assert set(levels.values()) == {"none", "low", "moderate", "high"}
    # The last block trains the abdominals and trapezius, its last week the upper back, and the
    # calves rest.
    assert levels["abdominals"] != "none" and levels["traps_neck"] != "none"
    assert (levels["upper_back"], levels["calves"]) == ("high", "none")
    [shrug] = [
        item
        for item in client.get(f"{API}/exercises", params={"q": "Dumbbell Shrug"}).json()
        if item["canonical_name"] == "Dumbbell Shrug"
    ]
    # The dumbbell shrug comes from the starter catalog; the demo adds no exercise of its own.
    assert shrug["source"] == "AST starter catalog v1"


def test_the_demo_goals_fill_the_goals_pages(
    demo: ModuleType, database: Path, client_factory: Callable[[Settings], TestClient]
) -> None:
    client = client_factory(settings_for(database))
    as_of = {"as_of": demo.DEFAULT_END.isoformat()}
    goals = client.get(f"{API}/goals", params=as_of).json()
    assert {item["notes"] for item in goals} == {demo.LABEL}
    by_name = {item["group"]["exercise_name"]: item for item in goals}
    assert {name: item["state"] for name, item in by_name.items()} == {
        "Barbell Bench Press": "active",
        "Barbell Back Squat": "active",
        "Pull-Up": "active",
        "Incline Dumbbell Press": "reached",
        "Barbell Deadlift": "abandoned",
    }
    # The single is outside the bench press's current range: the note and the best measured set.
    bench = by_name["Barbell Bench Press"]
    assert bench["measurability"] == "measurable"
    [note] = bench["notes_codes"]
    assert note["code"] == "target_outside_rep_range"
    assert note["params"]["repetitions"] == 1 and note["params"]["range_low"] > 1
    assert bench["best"]["for_target"]["repetitions"] == 1
    assert by_name["Barbell Back Squat"]["notes_codes"] == []
    assert by_name["Pull-Up"]["goal_type"] == "reps_at_load"
    codes = [item["code"] for item in by_name["Barbell Deadlift"]["notes_codes"]]
    assert "faster_than_history" in codes
    for item in goals:
        response = client.get(f"{API}/goals/{item['id']}/forecast", params=as_of)
        assert response.status_code == 200, response.text


@pytest.mark.parametrize("end", [date(2026, 11, 1), date(2027, 3, 1), date(2027, 2, 26)])
def test_other_end_dates_are_valid(demo: ModuleType, tmp_path: Path, end: date) -> None:
    history = demo.create_demo_database(tmp_path / "ast-demo.sqlite3", end=end)
    *completed, draft = history.workouts
    assert all(item["performed_on"] <= end for item in completed)
    assert draft["status"] == "draft" and draft["performed_on"] > end


def test_existing_files_are_protected(
    demo: ModuleType,
    tmp_path: Path,
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    target = tmp_path / "ast-demo.sqlite3"
    demo.create_demo_database(target)
    with pytest.raises(SystemExit, match="already exists"):
        demo.create_demo_database(target)
    demo.create_demo_database(target, replace=True)

    # A database with other content, or another file, is never replaced.
    other = Path(settings.database_url.removeprefix("sqlite:///"))
    text = tmp_path / "notes.sqlite3"
    text.write_text("Synthetic text, not a database.")
    for path in (other, text):
        content = path.read_bytes()
        with pytest.raises(SystemExit, match="did not create"):
            demo.create_demo_database(path, replace=True)
        assert path.read_bytes() == content

    # The configured working database is refused even before it exists.
    missing = tmp_path / "working.sqlite3"
    monkeypatch.setenv("AST_DATABASE_URL", f"sqlite:///{missing.as_posix()}")
    with pytest.raises(SystemExit, match="configured AST database"):
        demo.create_demo_database(missing)
    assert not missing.exists()
    assert not list(tmp_path.glob("*.partial*"))
