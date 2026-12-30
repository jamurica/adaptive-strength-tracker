"""The templates of My plan against the catalog, the profiles and the hints (DECISIONS 119).

The page fills its form from ``frontend/src/plan-templates.json``. Here each template is saved as the
form would save it. Synthetic data only: the catalog without a workout, and the demo.
"""

import json
from collections.abc import Callable
from pathlib import Path

import pytest
from ast_app.planning.profiles import PROFILES
from fastapi.testclient import TestClient
from test_own_plan_proposals import DAY, demo, demo_settings
from test_own_plans_api import send

__all__ = ["demo", "demo_settings"]

FILE = Path(__file__).parents[1] / "frontend" / "src" / "plan-templates.json"
TEMPLATES = json.loads(FILE.read_text(encoding="utf-8"))
template = pytest.mark.parametrize("template", TEMPLATES, ids=lambda item: item["id"])


@pytest.fixture
def catalog(client: TestClient, run_seed: Callable[[], int]) -> TestClient:
    run_seed()
    return client


def body(client: TestClient, template: dict) -> dict:
    """The plan of a template, with the first exercise of the library for a line that names some."""
    library = {
        item["canonical_name"]: item["id"] for item in send(client, "GET", "/exercises?limit=200")
    }

    def line(item: dict) -> dict:
        low, high = (int(part) for part in item["reps"].split("-"))
        values = {"sets": item["sets"], "rep_min": low, "rep_max": high}
        if "exercises" in item:
            assert set(item["exercises"]) <= set(library)
            return values | {"exercise_id": library[item["exercises"][0]]}
        return values | {"muscle": item["muscle"]}

    modules = [
        {"label": module["label"], "name": None, "items": [line(item) for item in module["items"]]}
        for module in template["modules"]
    ]
    return {
        "name": template["id"],
        "order": [module["label"] for module in modules],
        "modules": modules,
    }


def hinted(client: TestClient, plan: dict) -> list[str]:
    modules = [
        {
            "label": module["label"],
            "items": [
                {key: item.get(key) for key in ("exercise_id", "muscle", "sets")}
                for item in module["items"]
            ],
        }
        for module in plan["modules"]
    ]
    found = send(client, "POST", "/plans/hints", {"order": plan["order"], "modules": modules})
    return [hint["key"]["muscle"] for hint in found["hints"]]


def check_exercises(client: TestClient, plan: dict) -> None:
    """Every line gets an exercise of its own, with the sets of the template."""
    saved = send(client, "POST", "/plans", plan | {"activate": True})
    for module in plan["modules"]:
        path = f"/planning/next-workout?as_of={DAY}&module={module['label']}"
        items = send(client, "GET", path)["proposal"]["items"]
        assert [item["sets"] for item in items] == [item["sets"] for item in module["items"]]
        chosen = [item["group"]["exercise_id"] for item in items]
        assert len(set(chosen)) == len(module["items"])
    send(client, "DELETE", f"/plans/{saved['id']}")


@template
def test_a_template_works_on_an_empty_history(catalog: TestClient, template: dict) -> None:
    plan = body(catalog, template)
    check_exercises(catalog, plan)
    # At most two hints for any profile, so that a ready plan does not begin with a list of faults.
    for profile in PROFILES:
        send(catalog, "PUT", "/settings/profile", {"profile": profile})
        assert len(hinted(catalog, plan)) <= 2, profile


@template
def test_a_template_takes_logged_exercises(demo: TestClient, template: dict) -> None:
    plan = body(demo, template)
    check_exercises(demo, plan)
    assert len(hinted(demo, plan)) <= 2
