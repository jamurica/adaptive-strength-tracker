"""How fast AST answers and how large its database is after one and after five years.

A simulated person with four workouts a week (``year_simulation.py``) is one year. The five years
are the same workouts four more times, each a year earlier, entered through the API. The loads mean
nothing then; only the amount counts.

    .\\.venv\\Scripts\\python.exe research\\year_speed.py

The times depend on the computer. They are those of the API without the network and the browser.
"""

import argparse
import shutil
import sqlite3
import statistics
import sys
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent))
import year_simulation as simulation  # noqa: E402

YEAR = 364
ROUNDS = 5


def busy_person(plan: bool) -> simulation.Person:
    """Four workouts a week, with goals and saved targets."""
    situations = {"goals", "saved_targets", *(["plan"] if plan else [])}
    return simulation.Person(
        number=1 if plan else 0,
        seed=simulation.SEED,
        level="intermediate",
        days=(0, 1, 3, 4),
        style="stops",
        situations=frozenset(situations),
    )


def add_years(program: simulation.Program, year: simulation.Year, years: int) -> None:
    for back in range(1, years):
        for workout in year.stored.values():
            day = date.fromisoformat(workout["performed_on"]) - timedelta(days=YEAR * back)
            program.ask(
                "POST", "/workouts", json=workout | {"id": str(uuid4()), "performed_on": str(day)}
            )


def pages(program: simulation.Program, year: simulation.Year) -> list[tuple[str, str, dict]]:
    """What the pages ask for, by the page that asks."""
    exercise = max(
        {item.key[0] for item in year.trained},
        key=lambda key: sum(item.key[0] == key for item in year.trained),
    )
    found = [
        ("Dashboard", "/dashboard", {}),
        ("Dashboard", "/analytics/overview", {}),
        ("Next workout", "/planning/next-workout", {}),
        ("Next workout, all targets", "/progression/next-session", {}),
        ("Next workout, saved", "/planning/proposals", {}),
        ("History", "/workouts", {}),
        ("Training log", "/log", {}),
        ("Analytics", "/analytics/muscle-volume", {}),
        ("Analytics", "/analytics/stagnation", {}),
        ("Muscle map", "/analytics/muscle-map", {}),
        ("Records", f"/exercises/{exercise}/records", {}),
        ("Records", f"/exercises/{exercise}/strength", {}),
        ("Records", f"/exercises/{exercise}/session-bests", {}),
        ("Goals", "/goals", {}),
        ("Goal", f"/goals/{year.goal_ids[0]}", {}),
        ("Goal", f"/goals/{year.goal_ids[0]}/forecast", {}),
        ("Settings", "/data-progress", {}),
        ("Settings, a profile", "/settings/profiles/strength/preview", {}),
        ("Export", "/transfer/data.json", {}),
        ("Export", "/transfer/workouts.csv", {}),
    ]
    if year.plan is not None:
        found += [
            ("Plan", f"/plans/{year.plan['id']}/{name}", {})
            for name in ("progress", "targets", "hints", "workouts")
        ]
    return found


def measure(program: simulation.Program, asked: list) -> dict[tuple[str, str], float]:
    times = {}
    for page, path, options in asked:
        taken = []
        for _round in range(ROUNDS):
            started = time.perf_counter()
            program.get(path, **options)
            taken.append(time.perf_counter() - started)
        times[page, path] = statistics.median(taken)
    return times


def count(path: Path) -> dict[str, int]:
    with sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True) as connection:
        found = {
            name: connection.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
            for name in ("workouts", "workout_sets", "plan_proposals", "recommendations")
            if connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)
            ).fetchone()
        }
    connection.close()
    return found | {"kB": round(path.stat().st_size / 1024)}


def one_kind(folder: Path, *, plan: bool, weeks: int, years: int) -> list[str]:
    base = folder / "base.sqlite3"
    if not base.exists():
        simulation.make_database(base)
    with simulation.simulated_clock():
        year = simulation.Year(busy_person(plan), folder, base, weeks, checks=False)
        year.run()
        simulation.Clock.set(simulation.START + timedelta(days=7 * weeks), 9)
        asked = pages(year.program, year)
        first, size = measure(year.program, asked), count(year.program.path)
        copy = folder / f"years-{plan:d}.sqlite3"
        simulation.save_copy(year.program.path, copy)
        later = simulation.Program(copy, year.report)
        started = time.perf_counter()
        add_years(later, year, years)
        entered = time.perf_counter() - started
        second, larger = measure(later, asked), count(copy)
    lines = [
        f"### {'With' if plan else 'Without'} an own plan",
        "",
        f"After one year: {size}. After {years}: {larger}.",
        f"One workout is entered in {entered / max(1, larger['workouts'] - size['workouts']) * 1000:.0f} ms.",
        "",
        f"| Page | Question | One year, ms | {years} years, ms |",
        "| --- | --- | --- | --- |",
    ]
    for (page, path), value in sorted(first.items(), key=lambda item: -second[item[0]]):
        shape = "/".join("ID" if len(part) == 36 else part for part in path.split("/"))
        lines.append(
            f"| {page} | `{shape}` | {value * 1000:.0f} | {second[page, path] * 1000:.0f} |"
        )
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--weeks", type=int, default=simulation.WEEKS)
    parser.add_argument("--years", type=int, default=5)
    parser.add_argument("--plan", action="store_true", help="the person has an own plan")
    parser.add_argument("--keep", type=Path, help="keep the databases in this folder")
    options = parser.parse_args()
    folder = options.keep or Path(tempfile.mkdtemp(prefix="ast-speed-"))
    folder.mkdir(parents=True, exist_ok=True)
    try:
        print("\n".join(
            one_kind(folder, plan=options.plan, weeks=options.weeks, years=options.years)
        ))  # fmt: skip
    finally:
        if not options.keep:
            shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    main()
