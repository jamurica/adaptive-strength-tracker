"""Serve the database behind the online demo, with a clock that stands still on the demo's last day.

The online demo is the ordinary frontend with answers saved beforehand (docs/plans/online-demo.md).
`npm run demo` in `frontend/` starts this server, opens every page of the demo against it and saves
what the pages ask for. The database is new and temporary, made of the synthetic history of
`seed_demo.py` with a plan, saved targets and proposals on top of it. Your working database and
.ast-local/ast-demo.sqlite3 are not opened.
"""

import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, timedelta
from functools import cache
from pathlib import Path
from random import Random
from uuid import UUID

from ast_app import catalog, models
from ast_app.config import ROOT_DIR, Settings
from ast_app.domain import personal_name_key
from ast_app.identity import current_user_id
from ast_app.main import API_PREFIX, create_app
from ast_app.models import Exercise
from fastapi import FastAPI
from fastapi.testclient import TestClient
from seed_demo import DEFAULT_END, DEFAULT_SEED, create_demo_database, demo_id
from server_lifecycle import exit_on_stop_signals, serve, server_folder
from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(ROOT_DIR / "research"))
from year_simulation import Clock, simulated_clock  # noqa: E402

TODAY = DEFAULT_END

# The four workouts of the synthetic history as they are in its last block, so its workouts count.
PLAN_TEXT = f"""Plan: Synthetic · Upper and lower
Order: A, B, C, D

A: Upper A
Barbell Bench Press 4x4-6 target 105 by {TODAY + timedelta(days=105)}
Pull-Up 3x6-10
Seated Cable Row 4x8-12 target 80 by {TODAY + timedelta(days=105)}
Dumbbell Lateral Raise 3x10-15

B: Lower A
Barbell Back Squat 4x4-6 target 135 by {TODAY + timedelta(days=74)}
Barbell Romanian Deadlift 3x6-10
Leg Press 3x8-12
Hanging Knee Raise 3x8-12

C: Upper B
Incline Dumbbell Press 3x6-10
Weighted Pull-Up 3x4-6
Seated Cable Row 3x8-12
Cable Triceps Pushdown 3x10-15
biceps 3x10-15

D: Lower B
Barbell Deadlift 3x3-5
Leg Press 3x10-15
Barbell Hip Thrust 3x8-12
Dumbbell Shrug 3x10-15
"""
LINE_FIELDS = (
    *("exercise_id", "muscle", "sets", "rep_min", "rep_max"),
    *("target_load_kg", "target_by", "start_load_kg"),
)
READ_ONLY = {
    "workout": ("revision", "created_at", "updated_at"),
    "exercise": ("exercise_name", "equipment_name"),
}


class Log:
    """The demo user at the API. Every refusal stops the build of the demo."""

    def __init__(self, client: TestClient) -> None:
        self.client = client

    def ask(self, method: str, path: str, **options: object):
        response = self.client.request(method, API_PREFIX + path, **options)
        if response.is_error:
            raise SystemExit(f"{method} {path}: {response.status_code} {response.text}")
        return response.json() if response.content else None


def plan_from_text(log: Log) -> dict:
    read = log.ask("POST", "/plans/parse", json={"text": PLAN_TEXT})
    return {
        "name": read["name"],
        "order": read["order"],
        "activate": True,
        "modules": [
            {
                "label": module["label"],
                "name": module["name"],
                "items": [{key: item[key] for key in LINE_FIELDS} for item in module["items"]],
            }
            for module in read["modules"]
        ],
    }


def without(values: dict, kind: str) -> dict:
    return {key: value for key, value in values.items() if key not in READ_ONLY[kind]}


def last_week(log: Log) -> None:
    """The plan since the last block, and the last two workouts as the next-workout page gives them.

    Both workouts are taken out and entered again after their proposals, as in real use. So the
    pages have saved targets and proposals with what was done.
    """
    monday = TODAY - timedelta(days=TODAY.weekday())
    done = [
        log.ask("GET", f"/workouts/{row['id']}")
        for row in log.ask("GET", "/workouts")
        if row["status"] == "completed" and date.fromisoformat(row["performed_on"]) >= monday
    ]
    for workout in done:
        log.ask("DELETE", f"/workouts/{workout['id']}")

    Clock.set(monday - timedelta(weeks=3, days=1))
    log.ask("POST", "/plans", json=plan_from_text(log))
    Clock.set(monday - timedelta(days=1))
    log.ask("POST", "/progression/recommendations", json={"as_of": str(Clock.now.date())})

    for workout in sorted(done, key=lambda item: item["performed_on"]):
        day = date.fromisoformat(workout["performed_on"])
        Clock.set(day, 8)
        proposal = log.ask("GET", "/planning/next-workout")["proposal"]
        log.ask(
            "POST",
            "/planning/proposals",
            json={
                "as_of": proposal["as_of"],
                "gym_id": proposal["gym"]["id"] if proposal["gym"] else None,
                "expected": [item["group"]["exercise_id"] for item in proposal["items"]],
                "module": proposal["plan"]["module"],
                "accept": True,
            },
        )
        Clock.set(day, 19)
        exercises = [without(entry, "exercise") for entry in workout["exercises"]]
        log.ask("POST", "/workouts", json=without(workout, "workout") | {"exercises": exercises})


def prepared_queries(names: set[str]) -> list[str]:
    """What somebody types on the way to a name: its beginnings, and those of each of its words."""
    found = set()
    for name in names:
        for text in (name, *name.split()):
            found |= {text[:end].strip() for end in range(1, len(text) + 1)}
    return sorted(found - {""})


def search_results(application: FastAPI) -> dict[str, list[int]]:
    """For each prepared query, the places of its results in the whole library, best first."""
    with application.state.session_factory() as session:
        assert isinstance(session, Session)
        exercises = sorted(
            session.scalars(select(Exercise).where(Exercise.status != "merged")),
            key=lambda exercise: exercise.canonical_name.casefold(),
        )
        names = {
            personal_name_key(alias.normalized_name)
            for exercise in exercises
            for alias in exercise.aliases
        }
        logged = catalog.logged_exercises(session, current_user_id())
        place = {exercise.id: index for index, exercise in enumerate(exercises)}
        with quick_search():
            return {
                query: [place[item.id] for item in catalog.search_library(exercises, query, logged)]
                for query in prepared_queries(names)
            }


@contextmanager
def quick_search() -> Iterator[None]:
    """The same results for the prepared queries in two seconds instead of a minute.

    Every prepared query is the beginning of a name, so something fits it, and then similar letters
    do not count. Here they are not compared. The key of a name is worked out once.
    """
    letters, key = catalog.fuzz.WRatio, catalog.personal_name_key
    catalog.fuzz.WRatio = lambda *_values, **_options: 0.0
    catalog.personal_name_key = cache(key)
    try:
        yield
    finally:
        catalog.fuzz.WRatio, catalog.personal_name_key = letters, key


@contextmanager
def same_identities() -> Iterator[None]:
    """The plan, the gym and the proposals get the same identities at every build, as the history of
    `seed_demo.py` has. So an answer that did not change keeps its file."""
    original, random = models.uuid4, Random(DEFAULT_SEED)
    models.uuid4 = lambda: UUID(int=random.getrandbits(128), version=4)
    try:
        yield
    finally:
        models.uuid4 = original


@contextmanager
def online_demo(path: Path) -> Iterator[FastAPI]:
    """The application on a new demo database. Its clock stands still while the block runs."""
    with simulated_clock(), same_identities():
        Clock.set(TODAY, 7)
        create_demo_database(path)
        settings = Settings(_env_file=None, database_url=f"sqlite:///{path.as_posix()}")
        application = create_app(settings)
        client = TestClient(
            application, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000)
        )
        last_week(Log(client))
        Clock.set(TODAY, 12)
        about = {
            "today": str(TODAY),
            "goal": demo_id("goal", 0),
            "search": search_results(application),
        }
        application.get("/online-demo", include_in_schema=False)(lambda: about)
        yield application


def main() -> None:
    exit_on_stop_signals()
    with (
        server_folder("ast-online-demo-") as directory,
        online_demo(directory / "ast-demo.sqlite3") as application,
    ):
        serve(application, int(os.environ["AST_E2E_API_PORT"]))


if __name__ == "__main__":
    main()
