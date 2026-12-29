"""A few weeks of the simulated year (research/year_simulation.py), so that it keeps working.

The whole year with many people is run by hand; its results are in research/year-simulation.md. Here
two artificial people train for some weeks around the change of the clock and the turn of the year.
Every check whose breach is an error of the program has to stay silent.
"""

import sys
from datetime import date
from pathlib import Path

import pytest
from ast_app.analytics import progression as rules

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import year_simulation as simulation  # noqa: E402

# The other checks count odd results, which agree with the rules (research/year-simulation-plan.md).
ERRORS = {
    *("S1", "L1", "L2", "L2 in a plan", "L5", "L8", "L14", "L15", "L16", "C1", "C2", "C3"),
    *("D2", "D3", "D4", "D5", "D6", "G1", "M1", "T1", "T2", "T3"),
}


@pytest.fixture(scope="module")
def base(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("year") / "base.sqlite3"
    simulation.make_database(path)
    return path


def person(number: int, *situations: str, days: tuple[int, ...] = (1, 3, 6)) -> simulation.Person:
    return simulation.Person(
        number=number,
        seed=simulation.SEED,
        level="intermediate",
        days=days,
        style="goes_on" if number % 2 else "stops",
        situations=frozenset(situations),
    )


AUTUMN = (
    date(2026, 10, 5),
    person(2, "midnight", "two_gyms", "lighter", "swaps", "some_rir", "own_choice", "profile"),
)
NEW_YEAR = (
    date(2026, 12, 7),
    person(1, "plan", "plan_change", "pause_1", "typo", "late", "goals", "saved_targets"),
)


@pytest.mark.parametrize(("start", "who"), [AUTUMN, NEW_YEAR], ids=["autumn", "new year"])
def test_some_weeks_of_a_simulated_year_show_no_error(
    base: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, start: date, who
) -> None:
    monkeypatch.setattr(simulation, "START", start)
    found = simulation.simulate(who, tmp_path, base, weeks=5)
    assert found["stopped"] is None
    errors = [item for item in found["findings"] if item["check"] in ERRORS]
    assert errors == []
    # The checks were made, not skipped.
    needed = {"L1", "L2", "L5", "C1", "C2", "D2", "D4", "D5", "D6"}
    needed |= {"D3", "G1", "T1"} if "two_gyms" in who.situations else {"M1", "T2", "T3"}
    assert needed <= {name for name, count in found["checked"].items() if count}
    assert found["workouts"] >= 12


def test_the_same_seed_gives_the_same_year(tmp_path: Path) -> None:
    seen = []
    for number in range(2):
        folder = tmp_path / str(number)
        folder.mkdir()
        # A database of its own, so that nothing random in it can decide.
        simulation.make_database(folder / "base.sqlite3")
        who = person(1, "two_gyms", "swaps", "goals", "own_choice")
        found = simulation.simulate(who, folder, folder / "base.sqlite3", weeks=2)
        seen.append({name: found[name] for name in ("workouts", "sets", "counts", "loads")})
    assert seen[0] == seen[1]


def test_the_referee_notices_a_wrong_target(
    base: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    right = rules._progress

    def wrong(ctx, typical, lowest):
        action, load, aim, sets = right(ctx, typical, lowest)
        return action, load, aim, sets + 1

    monkeypatch.setattr(rules, "_progress", wrong)
    found = simulation.simulate(person(1), tmp_path, base, weeks=2)
    assert found["counts"]["L2"] > 0
