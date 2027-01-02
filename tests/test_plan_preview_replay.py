"""The preview of a whole plan is what Next workout says while the same workouts are saved.

Each case goes through the eight weeks in a temporary database (``plan_replay.py``). Synthetic data
only: the demo.
"""

import sys

import pytest
from ast_app.config import ROOT_DIR, Settings
from fastapi.testclient import TestClient
from plan_replay import SCENARIOS, check_replay
from test_own_plan_proposals import FULL_BODY, THREE_DAYS, demo, demo_settings, from_text

__all__ = ["demo", "demo_settings"]


@pytest.fixture(scope="module")
def demo_plan() -> str:
    """The plan of the online demo."""
    folder = str(ROOT_DIR / "scripts")
    sys.path.insert(0, folder)
    try:
        from serve_online_demo import PLAN_TEXT
    finally:
        sys.path.remove(folder)
    return PLAN_TEXT


@pytest.mark.parametrize("per_week", [2, 3, 4])
@pytest.mark.parametrize("scenario", SCENARIOS)
def test_the_plan_of_the_demo(
    demo_settings: Settings, demo: TestClient, demo_plan: str, per_week: int, scenario: str
) -> None:
    plan = from_text(demo, demo_plan)
    check_replay(demo_settings, demo, plan, per_week=per_week, scenario=scenario)


@pytest.mark.parametrize("text", [THREE_DAYS, FULL_BODY], ids=["three_days", "full_body"])
@pytest.mark.parametrize("scenario", SCENARIOS)
def test_the_examples_of_the_guide(
    demo_settings: Settings, demo: TestClient, text: str, scenario: str
) -> None:
    check_replay(demo_settings, demo, from_text(demo, text), per_week=3, scenario=scenario)


def test_without_accepting_the_workouts(demo_settings: Settings, demo: TestClient) -> None:
    """The owner can also only log them. The modules of this plan differ clearly."""
    plan = from_text(demo, THREE_DAYS)
    check_replay(demo_settings, demo, plan, per_week=4, scenario="as_aimed", accept=False)
