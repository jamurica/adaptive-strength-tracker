"""The load buttons of the workout screen use the loads of the V0.3 rules (V0.6a)."""

import json
import re
from pathlib import Path

from ast_app.analytics.model import ProgressionConfig

SOURCE = Path(__file__).resolve().parents[1] / "frontend" / "src" / "load-steps.ts"


def test_the_buttons_and_the_rules_use_the_same_loads() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    config = ProgressionConfig()
    for name, ladder in (
        ("dumbbellLadder", config.dumbbell_ladder_kg),
        ("kettlebellLadder", config.kettlebell_ladder_kg),
    ):
        [found] = re.findall(rf"export const {name} = (\[[^\]]*\])", text)
        assert json.loads(re.sub(r",\s*\]", "]", found)) == [float(item) for item in ladder]
    [step] = re.findall(r"export const defaultStep = ([0-9.]+)", text)
    assert float(step) == float(config.default_grid_step_kg)
