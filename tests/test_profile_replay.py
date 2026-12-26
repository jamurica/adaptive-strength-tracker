"""The replay of the training profiles: limits, the gap to the optimum and private output."""

import importlib.util
import sys
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from types import ModuleType

import pytest
from ast_app.config import ROOT_DIR, Settings
from ast_app.domain import ProfileName
from ast_app.identity import current_user_id
from ast_app.planning.profiles import PROFILES, plan_rules, progression_rules


def load_script(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, ROOT_DIR / "research" / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


tool = load_script("profile_replay")
OTHERS = [name for name in ProfileName if name != ProfileName.HYBRID]


@pytest.fixture(scope="module")
def demo():
    history, module = tool.planning.demo_history(user_id=current_user_id(), settings=Settings())
    return history, module.DEFAULT_END + timedelta(days=2)


@pytest.mark.parametrize("name", OTHERS)
def test_a_profile_breaks_no_limit_and_stays_at_the_optimum(demo, name: ProfileName) -> None:
    history, _ = demo
    origins = tool.planning.replay(tool.history_for(history, name), plan_rules(name))
    assert len(origins) > 40
    assert [text for origin in origins for text in origin.broken] == []
    gaps = [tool.planning.gap(origin) for origin in origins]
    assert sum(gap > 0.05 for gap in gaps) <= 0.1 * len(gaps)
    items = [item.candidate for origin in origins for item in origin.proposal.items]
    # Fewer sets only where a region starts again or its limit in one workout is near.
    assert max(item.sets for item in items) == PROFILES[name].sets
    ranges = {
        (item.rep_low, item.rep_high) for item in items if item.key.exercise_id not in own(history)
    }
    rules = progression_rules(name)
    assert ranges <= {rules.default_rep_range, *(item[1:] for item in rules.exercise_rep_ranges)}


def own(history) -> set[str]:
    return set(history.options["user_ranges"])


@pytest.mark.parametrize("name", OTHERS)
def test_workouts_done_as_proposed_break_no_limit(demo, name: ProfileName) -> None:
    history, day = demo
    workouts, _ = tool.planning.simulate(
        tool.history_for(history, name), start=day, workouts=8, config=plan_rules(name)
    )
    assert [text for item in workouts for text in item.broken] == []


def test_a_private_report_stays_out_of_the_repository(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "ast.sqlite3"
    demo = tool.base.seed_demo_module()
    demo.create_demo_database(source)
    before = source.read_bytes()
    with pytest.raises(SystemExit, match="inside the repository"):
        tool.run(source, ROOT_DIR / "research" / "own.md", user_id=current_user_id())
    with pytest.raises(SystemExit, match="is a database"):
        tool.run(source, source, user_id=current_user_id())

    def examine_all(history, inputs, start):
        """The last weeks only, in this process."""
        cut = start - timedelta(days=45)
        recent = tuple(item for item in history.observations if item.performed_on >= cut)
        short = replace(history, observations=recent)
        return {name: tool.examine(name, short, inputs, start) for name in ProfileName}

    monkeypatch.setattr(tool, "examine_all", examine_all)
    start = demo.DEFAULT_END + timedelta(days=2)
    output = tool.run(source, tmp_path / "own.md", user_id=current_user_id(), start=start)
    text = output.read_text(encoding="utf-8")
    assert text.startswith("# Training profiles on your history")
    assert "| Broken limits (independent checker) | 0 | 0 | 0 | 0 |" in text
    assert text.count(f"· {start.isoformat()} (") == len(ProfileName)
    assert source.read_bytes() == before
