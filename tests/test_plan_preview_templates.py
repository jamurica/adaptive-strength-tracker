"""The preview of every template is what Next workout says while the same workouts are saved.

As ``test_plan_preview_replay.py``, with the demo and with the catalog without a workout.
"""

import pytest
from ast_app.config import Settings
from fastapi.testclient import TestClient
from plan_replay import SCENARIOS, check_replay
from test_own_plan_proposals import demo, demo_settings
from test_own_plans_api import send
from test_plan_templates import TEMPLATES, body, catalog

__all__ = ["catalog", "demo", "demo_settings"]

# Every scenario with every number of workouts. Each template takes one pair from either end.
PAIRS = [(per_week, scenario) for scenario in SCENARIOS for per_week in (2, 3, 4)]


@pytest.mark.parametrize("number", range(len(TEMPLATES)))
def test_a_template_with_a_history(demo_settings: Settings, demo: TestClient, number: int) -> None:
    plan = send(demo, "POST", "/plans", body(demo, TEMPLATES[number]) | {"activate": True})
    per_week, scenario = PAIRS[number]
    check_replay(demo_settings, demo, plan, per_week=per_week, scenario=scenario)


@pytest.mark.parametrize("number", range(len(TEMPLATES)))
def test_a_template_without_a_history(settings: Settings, catalog: TestClient, number: int) -> None:
    plan = send(catalog, "POST", "/plans", body(catalog, TEMPLATES[number]) | {"activate": True})
    per_week, scenario = PAIRS[-1 - number]
    found = check_replay(
        settings, catalog, plan, per_week=per_week, scenario=scenario, own_load=10 + 7 * number
    )
    items = [item for workout in found["workouts"] for item in workout["items"]]
    assert all(item["load_kg"] is None and item["change"] is None for item in items)
    # Only body weight needs no load. Every other exercise is named as missing, with the reason.
    unknown = {item["group"]["exercise_name"] for item in items if item["needs_own_load"]}
    assert {item["exercise_name"] for item in found["missing"]} == unknown
    assert {item["reason"]["code"] for item in found["missing"]} == {"no_history"}
    bodyweight = {
        item["group"]["loading_convention"] for item in items if not item["needs_own_load"]
    }
    assert bodyweight <= {"bodyweight"}
