"""The walk-forward replay: no look-ahead, a deterministic report, and private data kept safe."""

import importlib.util
import random
import sys
from collections.abc import Callable
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from types import ModuleType

import pytest
from ast_app.analytics import snapshot
from ast_app.config import ROOT_DIR, Settings
from ast_app.domain import Execution
from fastapi.testclient import TestClient
from test_progression import START, group, session

API = "/api/v1"
MANIFEST = {"input": "Synthetic test history", "base commit (HEAD)": "test"}


@pytest.fixture(scope="module")
def replay() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "progression_replay", ROOT_DIR / "research" / "progression_replay.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["progression_replay"] = module
    spec.loader.exec_module(module)
    return module


def history() -> list:
    """Eight weekly sessions: double progression at 80 kg, then a step to 82.5 kg."""
    reps = [[8, 8, 8], [9, 9, 8], [10, 10, 10], [8, 8, 7], [9, 8, 8], [10, 10, 10], [8, 8, 8]]
    loads = ["80", "80", "80", "82.5", "82.5", "82.5", "85"]
    return [
        item
        for week, (load, counts) in enumerate(zip(loads, reps, strict=True))
        for item in session(START + timedelta(weeks=week), load, counts)
    ]


def test_a_step_sees_only_earlier_sessions(replay: ModuleType) -> None:
    observations = history()
    steps = replay.replay(observations, replay.Inputs())
    cutoff = START + timedelta(weeks=3)
    # Rewrite every later session; the targets up to the cutoff must not change.
    edited = [
        replace(item, repetitions=1) if item.performed_on > cutoff else item
        for item in observations
    ]
    edited_steps = replay.replay(edited, replay.Inputs())
    earlier = [snapshot(step.recommendation) for step in steps if step.performed_on <= cutoff]
    assert earlier == [
        snapshot(step.recommendation) for step in edited_steps if step.performed_on <= cutoff
    ]
    assert len(earlier) == 4
    later = [step for step in steps if step.performed_on > cutoff]
    assert later != [step for step in edited_steps if step.performed_on > cutoff]


def test_each_step_is_judged_by_its_own_session(replay: ModuleType) -> None:
    steps = replay.replay(history(), replay.Inputs())
    assert [step.recommendation.action.value for step in steps] == [
        "insufficient_data",
        "insufficient_data",
        "increase_reps",
        "increase_load",
        "increase_reps",
        "increase_reps",
        "increase_load",
    ]
    assert all(step.outcome.performed_on == step.performed_on for step in steps if step.outcome)
    increase = steps[3]
    assert (increase.recommendation.target.load_kg, increase.outcome.decision.value) == (
        82.5,
        "followed",
    )


def test_the_report_is_deterministic_and_counts_every_action(replay: ModuleType) -> None:
    observations = history()
    inputs = replay.Inputs(exercise_names={"exercise-a": "Synthetic Press"})
    report = replay.render(replay.replay(observations, inputs), inputs, MANIFEST)
    shuffled = observations[:]
    random.Random(7).shuffle(shuffled)
    assert replay.render(replay.replay(shuffled, inputs), inputs, MANIFEST) == report
    assert "| `increase_load` | 2 |" in report
    assert "| `insufficient_data` | 2 |" in report
    assert "| `recalibrate_break` | 0 |" in report
    assert "| Followed | 5 of 5 (100%) |" in report
    assert "| 7 | 4 |" in report
    assert "Synthetic Press · no device · total" in report
    assert "periodized" not in report


def test_groups_differing_only_in_execution_are_replayed_apart(replay: ModuleType) -> None:
    # Found on a real database after the merge: sorting compared ComparisonKey objects.
    both = group()
    one_arm = replace(both, execution=Execution.UNILATERAL)
    sets = history() + [
        item
        for week in range(3)
        for item in session(START + timedelta(weeks=week, days=1), "30", [10, 10], key=one_arm)
    ]
    steps = replay.replay(sets, replay.Inputs())
    assert {step.key for step in steps} == {both, one_arm}
    text = replay.render(steps, replay.Inputs(), MANIFEST)
    assert "exercise-a · no device · total · bilateral" in text
    assert "exercise-a · no device · total · unilateral" in text
    shuffled = list(sets)
    random.Random(3).shuffle(shuffled)
    assert (
        replay.render(replay.replay(shuffled, replay.Inputs()), replay.Inputs(), MANIFEST) == text
    )


def test_a_database_is_replayed_read_only(
    replay: ModuleType,
    client: TestClient,
    settings: Settings,
    bench: dict,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for week, reps in enumerate((8, 9, 10)):
        response = client.post(
            f"{API}/workouts",
            json={
                "title": "Synthetic replay",
                "performed_on": (START + timedelta(weeks=week)).isoformat(),
                "status": "completed",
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
                                "repetitions": reps,
                            }
                        ]
                        * 3,
                    }
                ],
            },
        )
        assert response.status_code == 201, response.text
    database = Path(settings.database_url.removeprefix("sqlite:///"))
    before = database.read_bytes()
    # The working database is elsewhere; the replayed one is an explicit, separate file.
    monkeypatch.setenv("AST_DATABASE_URL", f"sqlite:///{(tmp_path / 'working.sqlite3').as_posix()}")
    output = replay.run(database, tmp_path / "replay.md", user_id=replay.current_user_id())
    assert database.read_bytes() == before
    report = output.read_text(encoding="utf-8")
    assert "| input | Your database (read-only) |" in report
    assert "Barbell Bench Press · no device · total" in report
    assert "| Replayed sessions | 3 |" in report


@pytest.mark.parametrize(
    ("target", "message"),
    [
        (lambda root, working: working, "is a database"),
        (lambda root, working: root / "notes.sqlite3", "is a database"),
        (lambda root, working: root / "research" / "mine.md", "inside the repository"),
        (lambda root, working: root / "progression-replay.md", "inside the repository"),
    ],
)
def test_private_reports_stay_out_of_the_repository_and_off_databases(
    replay: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    target: Callable[[Path, Path], Path],
    message: str,
) -> None:
    working = tmp_path / "working.sqlite3"
    monkeypatch.setenv("AST_DATABASE_URL", f"sqlite:///{working.as_posix()}")
    with pytest.raises(SystemExit, match=message):
        replay.check_output(target(ROOT_DIR, working), private=True, database=None)


def test_allowed_report_locations(replay: ModuleType, tmp_path: Path) -> None:
    ignored = ROOT_DIR / ".ast-local" / "progression-replay.md"
    assert replay.check_output(ignored, private=True, database=None) == ignored.resolve()
    outside = tmp_path / "replay.md"
    assert replay.check_output(outside, private=True, database=None) == outside.resolve()
    # The demo report is synthetic and belongs in research/.
    assert replay.check_output(replay.DEMO_REPORT, private=False, database=None)
    with pytest.raises(SystemExit, match="is a database"):
        replay.check_output(
            tmp_path / "db.sqlite3", private=False, database=tmp_path / "db.sqlite3"
        )
