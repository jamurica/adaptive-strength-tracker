"""A simulated year of use, to find errors and odd behaviour (plan: ``year-simulation-plan.md``).

Artificial people train for 52 weeks with AST. Each has a hidden strength, gets tired and makes
mistakes. The program runs as it is used: through its API, on a database of its own, with a clock
that goes on day by day. A referee (``year_referee.py``) works out every target again from the
description of the rules, without the code of the rules.

The people follow a formula with invented numbers. Nothing here says that a rule is good for a
person. The aim is to find what is wrong or strange in the program.

    .\\.venv\\Scripts\\python.exe research\\year_simulation.py --people 48 --workers 8

The same ``--seed`` gives the same people, workouts and findings.
"""

import argparse
import datetime as real
import json
import math
import shutil
import sqlite3
import statistics
import sys
import tempfile
import time
from collections import Counter, defaultdict
from collections.abc import Iterator, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from random import Random
from uuid import UUID

import ast_app
from alembic import command
from alembic.config import Config
from ast_app import data_file, models
from ast_app.config import ROOT_DIR, Settings
from ast_app.database import make_engine
from ast_app.forecasting.series import build_histories, e1rm_state
from ast_app.forecasting.stagnation import StagnationState, assess_stagnation
from ast_app.main import create_app
from ast_app.observation_store import load_body_mass
from ast_app.progression import owner_observations
from ast_app.seed import seed_catalog
from ast_app.strength import strength_model
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session as Database

sys.path.insert(0, str(Path(__file__).resolve().parent))
import year_referee as referee  # noqa: E402

SEED = 20261227
# A Monday. The year has the turn of 2026, the end of summer time and its beginning.
START = date(2026, 6, 1)
WEEKS = 52
API = "/api/v1"
MANY = 10_000
Json = dict


# The clock. AST asks ``date.today()`` and ``datetime.now()``; both follow the simulated day.


class Clock:
    now = real.datetime(2026, 6, 1, 8)

    @classmethod
    def set(cls, day: date, hour: int = 17, minute: int = 0) -> None:
        cls.now = real.datetime(day.year, day.month, day.day, hour, minute)


class _LikeDate(type):
    def __instancecheck__(cls, value: object) -> bool:
        return isinstance(value, real.date)


class ClockDate(real.date, metaclass=_LikeDate):
    def __new__(cls, *values: int) -> date:  # type: ignore[misc]
        return real.date(*values)

    @classmethod
    def today(cls) -> date:
        return Clock.now.date()


class _LikeDatetime(type):
    def __instancecheck__(cls, value: object) -> bool:
        return isinstance(value, real.datetime)


class ClockDatetime(real.datetime, metaclass=_LikeDatetime):
    @classmethod
    def now(cls, tz: real.tzinfo | None = None) -> real.datetime:
        # The zone of this computer, with its change of the clock, as when AST is used.
        return Clock.now.astimezone(tz) if tz is not None else Clock.now


def source_of(module: object) -> str:
    path = getattr(module, "__file__", None)
    return Path(path).read_text(encoding="utf-8") if path else ""


@contextmanager
def simulated_clock() -> Iterator[None]:
    """Every module of AST that asks for today gets the simulated day."""
    changed = []
    for name, module in list(sys.modules.items()):
        if name.startswith("ast_app") and "date.today()" in source_of(module):
            changed.append((module, "date", real.date))
            module.date = ClockDate  # type: ignore[attr-defined]
    for module in (models, data_file):
        changed.append((module, "datetime", module.datetime))
        module.datetime = ClockDatetime  # type: ignore[attr-defined]
    try:
        yield
    finally:
        for module, name, value in changed:
            setattr(module, name, value)


# What a person can lift. Invented numbers for a person of 80 kg, as one repetition in the way the
# load is recorded with a barbell.

PATTERNS = {
    "Squat": 120,
    "Hip hinge": 140,
    "Horizontal push": 90,
    "Vertical push": 55,
    "Horizontal pull": 85,
    "Vertical pull": 80,
    "Lunge": 70,
    "Hip extension": 130,
    "Elbow flexion": 45,
    "Elbow extension": 45,
    "Shoulder abduction": 20,
    "Horizontal adduction": 40,
    "Horizontal abduction": 22,
    "Scapular elevation": 120,
    "Knee flexion": 55,
    "Knee extension": 75,
    "Ankle plantarflexion": 140,
    "Trunk flexion": 50,
}
OTHER_PATTERN = 45
EQUIPMENT = {
    ("barbell", "total"): 1.0,
    ("machine", "total"): 1.15,
    ("cable", "total"): 0.8,
    ("dumbbell", "per_hand"): 0.42,
    ("dumbbell", "total"): 0.8,
    ("kettlebell", "total"): 0.45,
}
LEVELS = {
    # Strength at the start, how much it can grow, and pull-ups and dips as a part of body mass.
    "novice": (0.6, 0.45, 0.95),
    "intermediate": (1.0, 0.18, 1.2),
    "advanced": (1.4, 0.07, 1.45),
}
DAILY_GROWTH = 0.008
FORM_NOISE = 0.03


@dataclass
class Body:
    """The hidden strength of a person and what changes it."""

    rng: Random
    level: str
    curve: float
    body_mass: float
    catalog: Mapping[str, Json]
    grown: float = 0.0
    rested: float = 1.0
    # A share of the strength that is missing for some days: from, until, how much.
    weaker: list[tuple[date, date, float]] = field(default_factory=list)
    last_workout: date | None = None
    factors: dict[str, float] = field(default_factory=dict)
    trained: dict[str, date] = field(default_factory=dict)
    # The names of the devices: their identities are new in every run.
    devices: dict[str, str] = field(default_factory=dict)

    def tomorrow(self, day: date) -> None:
        without = (day - self.last_workout).days if self.last_workout else 0
        if without <= 10:
            self.grown += (1 - self.grown) * DAILY_GROWTH * (0.4 if without > 7 else 1)
            self.rested = min(1.0, self.rested + 0.01)
        else:
            self.rested = max(0.82, self.rested - 0.004)

    def share(self, day: date) -> float:
        """Growth, pauses and weaker days, without the form of the day."""
        _start, most, _pull = LEVELS[self.level]
        value = (1 + most * self.grown) * self.rested
        for first, last, missing in self.weaker:
            if first <= day <= last:
                value *= 1 - missing * (last - day).days / max(1, (last - first).days)
        return value

    def factor(self, name: str, spread: float) -> float:
        if name not in self.factors:
            # Its own source of chance, so that another exercise before it changes nothing.
            own = Random(f"{name}-{self.level}-{self.curve}")
            self.factors[name] = math.exp(own.gauss(0, spread))
        return self.factors[name]

    def strength(self, exercise_id: str, device: str | None, day: date) -> float:
        """The load for one repetition, together with the body mass where it counts."""
        item = self.catalog[exercise_id]
        start, _most, pull = LEVELS[self.level]
        convention, kind = item["loading_convention"], item["equipment_type"]
        value = self.share(day) * self.factor(exercise_id, 0.12)
        if device is not None:
            value *= self.factor(self.devices[device], 0.08)
        if convention in ("added", "assistance"):
            return self.body_mass * pull * value
        if convention == "bodyweight":
            most = 6 + 14 * self.factor(exercise_id + "-most", 0.25) * start
            return self.body_mass * (1 + (most - 1) * self.curve) * value
        base = PATTERNS.get(item["movement_pattern"], OTHER_PATTERN)
        return base * start * EQUIPMENT.get((kind, convention), 0.6) * value

    def lifted(self, exercise_id: str, load: float | None) -> float:
        convention = self.catalog[exercise_id]["loading_convention"]
        if convention == "bodyweight" or load is None:
            return self.body_mass
        if convention == "added":
            return self.body_mass + load
        if convention == "assistance":
            return max(self.body_mass - load, 1.0)
        return max(load, 0.1)

    def possible(self, strength: float, lifted: float) -> int:
        if strength < lifted:
            return 0
        return min(40, math.floor(1 + (strength / lifted - 1) / self.curve))


# The people.

NAMES = (
    *("pause_1", "pause_3", "pause_8", "illness", "weaker_month", "profile", "plan", "plan_change"),
    *("lighter", "swaps", "no_rir", "some_rir", "typo", "late", "two_gyms", "midnight"),
    *("goals", "saved_targets", "own_choice"),
)


@dataclass(frozen=True)
class Person:
    number: int
    seed: int
    level: str
    # Weekdays of the workouts, 0 is a Monday.
    days: tuple[int, ...]
    # "stops" at the target or "goes_on" while two repetitions are left.
    style: str
    situations: frozenset[str]

    @property
    def rng(self) -> Random:
        return Random(f"{self.seed}-{self.number}")

    def has(self, name: str) -> bool:
        return name in self.situations


WEEKDAYS = {2: ((0, 3), (1, 5)), 3: ((0, 2, 4), (1, 3, 5)), 4: ((0, 1, 3, 4), (0, 2, 4, 5))}


def make_person(number: int, seed: int = SEED) -> Person:
    """People differ by their number, so that every situation is there several times."""
    rng = Random(f"person-{seed}-{number}")
    found = {("", "pause_1", "pause_3", "pause_8")[number % 4]} - {""}
    found |= {("no_rir", "some_rir", "", "")[number // 2 % 4]} - {""}
    if number % 2:
        found.add("plan")
        if number % 4 == 1:
            found.add("plan_change")
        if number % 8 == 7:
            found.add("heavy_light")
    for name, share in (
        ("illness", 0.35),
        ("weaker_month", 0.35),
        ("profile", 0.4),
        ("lighter", 0.5),
        ("swaps", 0.6),
        ("typo", 0.45),
        ("late", 0.4),
        ("two_gyms", 0.35),
        ("midnight", 0.3),
        ("goals", 0.5),
        ("saved_targets", 0.4),
        ("own_choice", 0.35),
    ):
        if rng.random() < share:
            found.add(name)
    count = rng.choice([2, 3, 3, 4])
    days = rng.choice(WEEKDAYS[count])
    if "midnight" in found:
        # Both changes of the clock are on a Sunday.
        days = tuple(sorted({*days[:-1], 6}))
    return Person(
        number=number,
        seed=seed,
        level=("novice", "intermediate", "intermediate", "advanced")[rng.randrange(4)],
        days=days,
        style=rng.choice(["stops", "stops", "goes_on"]),
        situations=frozenset(found),
    )


# The program, used as the pages use it.


class Refused(Exception):
    pass


@dataclass
class Program:
    """AST with one database. Every answer that a page would not expect is a finding."""

    path: Path
    report: "Report"
    times: dict[str, list[float]] = field(default_factory=lambda: defaultdict(list))

    def __post_init__(self) -> None:
        settings = Settings(_env_file=None, database_url=f"sqlite:///{self.path.as_posix()}")  # type: ignore[call-arg]
        self.client = TestClient(
            create_app(settings),
            base_url="http://127.0.0.1:8000",
            client=("127.0.0.1", 50000),
            raise_server_exceptions=False,
        )

    def ask(self, method: str, path: str, *, allowed: Sequence[int] = (), **options):
        # Nobody saves two things in one second.
        Clock.now += timedelta(seconds=1)
        started = time.perf_counter()
        answer = self.client.request(method, API + path, **options)
        shape = "/".join("ID" if len(part) == 36 else part for part in path.split("/"))
        self.times[f"{method} {shape}"].append(time.perf_counter() - started)
        if answer.status_code >= 400 and answer.status_code not in allowed:
            self.report.find("S1", what=f"{method} {shape}", status=answer.status_code,
                             answer=answer.text[:300])  # fmt: skip
            raise Refused(f"{method} {path}: {answer.status_code} {answer.text[:300]}")
        if not answer.content:
            return None
        kind = answer.headers["content-type"]
        return answer.json() if kind.startswith("application/json") else answer.text

    def get(self, path: str, **params):
        return self.ask("GET", path, params={k: v for k, v in params.items() if v is not None})


def make_database(path: Path) -> None:
    """The schema from the migrations and the catalog, as after an installation."""
    config = Config(str(ROOT_DIR / "alembic.ini"))
    url = f"sqlite:///{path.as_posix()}"
    config.attributes["database_url"] = url
    import os

    before = os.environ.get("AST_DATABASE_URL")
    os.environ["AST_DATABASE_URL"] = url
    try:
        command.upgrade(config, "head")
    finally:
        if before is None:
            del os.environ["AST_DATABASE_URL"]
        else:
            os.environ["AST_DATABASE_URL"] = before
    engine = make_engine(Settings(_env_file=None, database_url=url))  # type: ignore[call-arg]
    try:
        with Database(engine) as session, session.begin():
            seed_catalog(session)
    finally:
        engine.dispose()


# What was found.


@dataclass
class Report:
    person: int
    day: date | None = None
    findings: list[Json] = field(default_factory=list)
    counts: Counter = field(default_factory=Counter)
    checked: Counter = field(default_factory=Counter)
    messages: Counter = field(default_factory=Counter)

    def find(self, check: str, **details: object) -> None:
        self.counts[check] += 1
        # Enough examples of each, and not a thousand of one.
        if self.counts[check] <= 12:
            plain = json.loads(json.dumps(details, default=str))
            self.findings.append(
                {"person": self.person, "check": check, "day": str(self.day), **plain}
            )

    def check(self, name: str, true: bool, **details: object) -> None:
        self.checked[name] += 1
        if not true:
            self.find(name, **details)


Key = tuple[str, str | None, str, str]


def action_of(item: Mapping) -> str | None:
    """The action of V0.3 that a proposed exercise comes from."""
    found = [entry["params"] for entry in item["reasons"] if entry["code"] == "v03_target"]
    return found[0].get("action") if found else None


def key_of(group: Mapping) -> Key:
    return (
        group["exercise_id"],
        group["equipment_id"],
        group["loading_convention"],
        group["execution"],
    )


@dataclass
class Trained:
    """One exercise of a workout, with what only the simulation knows."""

    key: Key
    day: date
    workout_id: str
    load: float | None
    repetitions: list[int]
    # The target it was done for, and the repetitions that were possible on an average day.
    target_load: float | None
    target_reps: int | None
    low: int
    high: int
    possible: int
    possible_last: int
    strength: float
    lighter: bool
    module: str | None
    followed: bool
    # Every set was recorded with five or more repetitions in reserve.
    said_easy: bool
    # Why the rules could not lower the load for this session, if they could not.
    held: str | None = None


PLAN = (
    (
        ("Barbell Bench Press", 4, (5, 8)),
        ("Seated Cable Row", 3, None),
        ("Barbell Romanian Deadlift", 3, (6, 10)),
        ("*triceps", 3, (8, 12)),
    ),
    (
        ("Barbell Back Squat", 4, (5, 8)),
        ("Lat Pulldown", 3, (8, 12)),
        ("Dumbbell Lateral Raise", 3, (10, 15)),
        ("*biceps", None, None),
    ),
    (
        ("Barbell Overhead Press", 3, (6, 10)),
        ("Barbell Bench Press", 3, (10, 12)),
        ("Leg Press", 3, (8, 12)),
        ("Assisted Pull-Up", 3, (6, 10)),
        ("*calves", 3, (10, 15)),
    ),
)
CHANGED_PLAN = (
    (
        ("Barbell Bench Press", 5, (3, 6)),
        ("Seated Cable Row", 4, (6, 10)),
        ("*triceps", 3, (10, 15)),
    ),
    (
        ("Barbell Back Squat", 3, (8, 12)),
        ("Weighted Pull-Up", 3, (5, 8)),
        ("*abdominals", 3, None),
        ("*biceps", 3, (8, 12)),
    ),
    (
        ("Barbell Deadlift", 3, (4, 6)),
        ("Barbell Overhead Press", 4, (5, 8)),
        ("*calves", 3, (10, 15)),
    ),
)
# The same exercises as a heavy and a light day, so AST cannot tell the modules by their names.
HEAVY_LIGHT = (
    (
        ("Barbell Back Squat", 4, (4, 6)),
        ("Barbell Bench Press", 4, (4, 6)),
        ("Seated Cable Row", 3, (6, 8)),
    ),
    (
        ("Barbell Back Squat", 3, (10, 12)),
        ("Barbell Bench Press", 3, (10, 12)),
        ("Seated Cable Row", 3, (12, 15)),
    ),
)


class Year:
    """One person and AST, day by day."""

    def __init__(
        self,
        person: Person,
        folder: Path,
        base: Path,
        weeks: int = WEEKS,
        *,
        checks: bool = True,
    ) -> None:
        self.person, self.weeks, self.checks = person, weeks, checks
        self.rng = person.rng
        self.folder = folder
        self.report = Report(person.number)
        path = folder / f"person-{person.number}.sqlite3"
        shutil.copyfile(base, path)
        self.program = Program(path, self.report)
        self.catalog = {item["id"]: item for item in self.program.get("/exercises", limit=200)}
        self.by_name = {item["canonical_name"]: key for key, item in self.catalog.items()}
        self.body = Body(
            rng=self.rng,
            level=person.level,
            curve=self.rng.uniform(0.028, 0.040),
            body_mass=self.rng.uniform(62, 95),
            catalog=self.catalog,
        )
        # What AST knows, by workout, and what is still only on paper.
        self.stored: dict[str, Json] = {}
        self.paper: list[Json] = []
        self.trained: list[Trained] = []
        self.wrong: dict[str, tuple[Json, date, Key]] = {}
        self.lighter: list[tuple[date, date]] = []
        self.before_week: tuple[date, Json] | None = None
        self.gyms: list[Json] = []
        self.devices: dict[tuple[int, str], str] = {}
        self.plan: Json | None = None
        self.order: list[str] = []
        # The label of the module after the last counted workout. None when it is not certain.
        self.expected_module: str | None = None
        self.place: int | None = None
        self.accepted: dict[str, str] = {}
        # Which line of which version of the plan a workout was, by its identity.
        self.module_of: dict[str, str] = {}
        self.shares: dict[date, float] = {}
        self.rules_changed = START
        self.plan_began = START
        self.saved: dict[Key, list[referee.Saved]] = defaultdict(list)
        self.goal_ids: list[str] = []
        self.workouts = 0
        self.without_plan: list[tuple[date, date | None]] = [(START, None)]
        self.profile = "hybrid"
        self.calendar = self.make_calendar()

    # When what happens.

    def week(self, low: float, high: float) -> int:
        return self.rng.randrange(int(low * self.weeks), max(int(low * self.weeks) + 1, int(high * self.weeks)))  # fmt: skip

    def day_of(self, week: int, weekday: int = 0) -> date:
        return START + timedelta(days=7 * week + weekday)

    def make_calendar(self) -> dict[date, list[str]]:
        has, found = self.person.has, defaultdict(list)
        self.away: list[tuple[date, date]] = []
        for name, weeks, low, high in (
            ("pause_1", 1, 0.3, 0.6),
            ("pause_3", 3, 0.3, 0.6),
            ("pause_8", 8, 0.35, 0.6),
        ):
            if has(name):
                first = self.day_of(self.week(low, high))
                self.away.append((first, first + timedelta(days=7 * weeks - 1)))
        if has("illness"):
            first = self.day_of(self.week(0.65, 0.8), 2)
            self.away.append((first, first + timedelta(days=11)))
            self.body.weaker.append((first, first + timedelta(days=33), 0.12))
        if has("weaker_month"):
            first = self.day_of(self.week(0.15, 0.3))
            self.body.weaker.append((first, first + timedelta(days=28), 0.10))
        if has("two_gyms"):
            found[START].append("gyms")
        if has("plan"):
            found[self.day_of(self.week(0.05, 0.2))].append("plan_on")
            if has("plan_change"):
                found[self.day_of(self.week(0.45, 0.6))].append("plan_change")
            if self.person.number % 8 == 3:
                found[self.day_of(self.week(0.75, 0.85))].append("plan_off")
        if has("profile"):
            found[self.day_of(self.week(0.25, 0.4))].append("profile")
            found[self.day_of(self.week(0.65, 0.8))].append("profile")
        if has("lighter"):
            every = min(9, max(2, self.weeks // 2))
            for number in range(1, self.weeks // every + 1):
                found[self.day_of(every * number - 1, self.rng.randrange(3))].append("lighter")
        if has("goals"):
            found[self.day_of(self.week(0.2, 0.3), 1)].append("goals")
        found[START].append("body")
        for number in range(4, self.weeks, 4):
            # Sometimes nobody steps on the scales for two months.
            if self.rng.random() < 0.8:
                found[self.day_of(number)].append("body")
        self.mistakes = {
            self.week(0.1 + 0.25 * number, 0.3 + 0.25 * number) for number in range(3)
        } if has("typo") else set()  # fmt: skip
        self.paper_weeks = (
            {week for week in range(3, self.weeks) if self.rng.random() < 0.15}
            if has("late")
            else set()
        )
        return dict(found)

    def is_away(self, day: date) -> bool:
        return any(first <= day <= last for first, last in self.away)

    def is_lighter(self, day: date) -> bool:
        return any(first <= day <= last for first, last in self.lighter)

    # The year.

    def run(self) -> None:
        for number in range(7 * self.weeks):
            day = START + timedelta(days=number)
            self.report.day = day
            Clock.set(day, 8)
            self.shares[day] = self.body.share(day)
            for event in self.calendar.get(day, ()):
                getattr(self, f"do_{event}")(day)
            if self.before_week is not None and day > self.lighter[-1][1]:
                self.after_lighter_week(day)
            if day.weekday() in self.person.days and not self.is_away(day):
                self.train(day)
                self.body.last_workout = day
            if day.weekday() == 6:
                self.sunday(day)
            self.body.tomorrow(day)
        self.enter_paper(START + timedelta(days=7 * self.weeks - 1))
        self.correct(START + timedelta(days=7 * self.weeks - 1), everything=True)

    # Events.

    def do_body(self, day: date) -> None:
        self.body.body_mass *= math.exp(self.rng.gauss(0.001, 0.008))
        self.program.ask(
            "POST",
            "/body-measurements",
            json={"measured_on": str(day), "body_mass_kg": round(self.body.body_mass, 1)},
        )

    def do_gyms(self, _day: date) -> None:
        """A large gym and a small one with other steps of its cables."""
        for number, (gym, kinds) in enumerate(
            (
                ("Synthetic large gym", {"cable": 2.5, "machine": 5.0}),
                ("Synthetic small gym", {"cable": 5.0}),
            )
        ):
            for kind, step in kinds.items():
                device = self.program.ask(
                    "POST",
                    "/equipment",
                    json={
                        "name": f"{gym} {kind}",
                        "gym_name": gym,
                        "equipment_type": kind,
                        "load_increment_kg": step,
                        "loading_convention": "total",
                        "execution": "bilateral",
                    },
                )
                self.devices[number, kind] = device["id"]
                self.body.devices[device["id"]] = f"{gym} {kind}"
        self.gyms = self.program.get("/planning/gyms")
        self.gyms.sort(key=lambda item: "small" in item["name"])
        kinds = (
            ["barbell", "dumbbell", "kettlebell", "machine", "cable", "bodyweight", "other"],
            ["barbell", "dumbbell", "cable", "bodyweight"],
        )
        for gym, types in zip(self.gyms, kinds, strict=True):
            gym["types"] = types
            self.program.ask(
                "PUT",
                f"/planning/gyms/{gym['id']}/equipment-types",
                json={"equipment_types": types},
            )

    def plan_body(self, modules: Sequence, *, targets: bool) -> Json:
        def line(name: str, sets: int | None, reps: tuple[int, int] | None) -> Json:
            low, high = reps or (None, None)
            values: Json = {"sets": sets, "rep_min": low, "rep_max": high}
            if name.startswith("*"):
                return values | {"muscle": name[1:]}
            exercise = self.catalog[self.by_name[name]]
            values["exercise_id"] = exercise["id"]
            if targets and name == "Barbell Bench Press" and sets != 3:
                best = max(
                    (item.load or 0 for item in self.trained if item.key[0] == exercise["id"]),
                    default=0,
                )
                if best:
                    values["target_load_kg"] = 2.5 * round(best * 1.15 / 2.5)
                    values["target_by"] = str(START + timedelta(days=7 * self.weeks))
            return values

        count = min(3 if self.person.number % 3 else 2, len(modules))
        labels = "ABC"[:count]
        order = list(labels) if self.person.number % 5 else [*"ABAC"][: 4 if count == 3 else 2]
        return {
            "name": "Synthetic plan",
            "order": order,
            "modules": [
                {"label": label, "items": [line(*item) for item in lines]}
                for label, lines in zip(labels, modules, strict=False)
            ],
        }

    def do_plan_on(self, day: date) -> None:
        self.enter_paper(day)
        self.rules_changed = self.plan_began = day
        modules = HEAVY_LIGHT if self.person.has("heavy_light") else PLAN
        body = self.plan_body(modules, targets=self.person.has("goals"))
        self.plan = self.program.ask("POST", "/plans", json=body | {"activate": True})
        self.order, self.place, self.expected_module = body["order"], -1, body["order"][0]
        self.without_plan[-1] = (self.without_plan[-1][0], day)

    def do_plan_change(self, day: date) -> None:
        if self.plan is None:
            return
        self.enter_paper(day)
        self.rules_changed = day
        body = self.plan_body(CHANGED_PLAN, targets=self.person.has("goals"))
        body |= {"revision": self.plan["revision"]}
        self.plan = self.program.ask("PUT", f"/plans/{self.plan['id']}", json=body)
        # The place goes on where it was, which is asked once and counted on from there.
        self.expected_module = None

    def do_plan_off(self, day: date) -> None:
        if self.plan is None:
            return
        self.program.ask("POST", f"/plans/{self.plan['id']}/deactivate")
        self.rules_changed = day
        self.plan, self.expected_module = None, None
        self.without_plan.append((day, None))

    def do_profile(self, day: date) -> None:
        self.rules_changed = day
        others = [name for name in ("strength", "hypertrophy", "maintenance", "hybrid")
                  if name != self.profile]  # fmt: skip
        self.profile = self.rng.choice(others)
        self.program.get(f"/settings/profiles/{self.profile}/preview")
        self.program.ask("PUT", "/settings/profile", json={"profile": self.profile})

    def do_lighter(self, day: date) -> None:
        if self.is_away(day) or self.is_lighter(day):
            return
        self.enter_paper(day)
        self.correct(day, everything=True)
        after = day + timedelta(days=7)
        self.before_week = (day, self.targets(after))
        self.program.ask("POST", "/lighter-weeks", json={"starts_on": str(day)})
        self.lighter.append((day, day + timedelta(days=6)))

    def name_of(self, key: Key) -> str:
        """The same in every run, unlike the identity of a device."""
        exercise = self.catalog[key[0]]["canonical_name"]
        return f"{exercise}, {self.body.devices.get(key[1])}, {key[2]}, {key[3]}"

    def do_goals(self, day: date) -> None:
        best: dict[Key, Trained] = {}
        for item in self.trained:
            if item.key[2] in ("total", "per_hand") and item.load:
                best[item.key] = item
        for key, item in sorted(best.items(), key=lambda pair: self.name_of(pair[0]))[:3]:
            goal = self.program.ask(
                "POST",
                "/goals",
                json={
                    "exercise_id": key[0],
                    "equipment_id": key[1],
                    "loading_convention": key[2],
                    "execution": key[3],
                    "goal_type": "load_for_reps",
                    "target_load_kg": 2.5 * math.ceil(item.load * 1.12 / 2.5),
                    "target_repetitions": max(3, item.low),
                    "deadline": str(day + timedelta(days=self.rng.choice([60, 120, 200]))),
                },
            )
            self.goal_ids.append(goal["id"])

    # A workout.

    def targets(self, as_of: date) -> dict[Key, Json]:
        found = self.program.get("/progression/next-session", as_of=str(as_of))
        return {key_of(item["group"]): item for item in found["groups"]}

    def train(self, day: date) -> None:
        person, week = self.person, (day - START).days // 7
        late_evening = person.has("midnight")
        Clock.set(day, 22 if late_evening else 17, 40 if late_evening else 5)
        if week not in self.paper_weeks:
            self.enter_paper(day)
            self.correct(day)
        if self.checks:
            self.check_targets(day)
        gym = self.gyms[self.rng.random() < 0.3] if self.gyms else None
        proposal = self.ask_for_workout(day, gym)
        if proposal is None:
            return
        workout = self.do_workout(proposal, day, gym)
        if workout is None:
            return
        self.workouts += 1
        if week in self.paper_weeks:
            self.paper.append(workout)
            # What was done on paper moves the plan only when it is entered.
            return
        if late_evening:
            Clock.set(day + timedelta(days=1), 0, 25)
        self.enter(workout, day, mistake=week in self.mistakes)

    def ask_for_workout(self, day: date, gym: Json | None) -> Json | None:
        where = {"gym": gym["id"]} if gym else {}
        shown = self.program.get("/planning/next-workout", **where)
        plan, module = shown["plan"], None
        if self.plan is not None:
            self.report.check("M1", plan is not None, why="no plan in the answer")
            module = plan["next"] if plan else None
            if self.expected_module is not None and not self.paper:
                self.report.check(
                    "M1", module == self.expected_module, expected=self.expected_module, got=module,
                    last=plan["last"], question=plan["question"],
                )  # fmt: skip
        body: Json = {"accept": True, "module": module}
        if self.person.has("heavy_light") and plan and self.rng.random() < 0.2:
            # Trained without accepting it, so the workout fits both modules and AST has to ask.
            body["accept"] = False
        if gym:
            body["gym_id"] = gym["id"]
        reference = shown["proposal"]["as_of"]
        if self.paper or reference != str(day):
            # Something of today or later is logged, or the last workouts are still on paper.
            body["as_of"] = str(day)
        if not shown["proposal"]["items"]:
            self.report.find("M2", why="no exercise to propose", gym=gym and gym["name"])
            return None
        saved = self.program.ask("POST", "/planning/proposals", json=body)
        first = [item["group"]["exercise_id"] for item in shown["proposal"]["items"]]
        second = [item["group"]["exercise_id"] for item in saved["items"]]
        if reference == str(day) and shown["proposal"]["id"] is None:
            self.report.check("C1", first == second, why="saved another workout", shown=first,
                              saved=second)  # fmt: skip
        if self.checks:
            self.check_proposal(saved, day, gym)
        if self.person.has("swaps") and self.rng.random() < 0.2:
            saved = self.swap(saved)
        return saved

    def swap(self, saved: Json) -> Json:
        """A machine is taken: the first substitute that is offered."""
        choices = [item for item in saved["items"] if item["substitutes"]]
        if not choices:
            return saved
        item = self.rng.choice(choices)
        new = item["substitutes"][0]["group"]["exercise_id"]
        changed = self.program.ask(
            "POST",
            f"/planning/proposals/{saved['id']}/swap",
            json={"item_id": item["id"], "exercise_id": new},
            # A substitute can stop fitting the rest of the workout; the page says so.
            allowed=(409,),
        )
        if "items" not in changed:
            self.report.messages[f"swap refused: {changed['detail'][:60]}"] += 1
            return saved
        self.report.check(
            "C1",
            new in [entry["group"]["exercise_id"] for entry in changed["items"]],
            why="the swap is not in the workout",
        )
        return changed

    def device_for(self, exercise_id: str, given: str | None, gym: Json | None) -> str | None:
        if gym is None:
            return given
        kind = self.catalog[exercise_id]["equipment_type"]
        if self.catalog[exercise_id]["loading_convention"] != "total":
            return None
        return self.devices.get((self.gyms.index(gym), kind))

    def loads(self, exercise_id: str, device: str | None) -> referee.Loads:
        step = None
        if device is not None:
            number, kind = next(key for key, value in self.devices.items() if value == device)
            step = 5.0 if (number, kind) != (0, "cable") else 2.5
        return referee.Loads(self.catalog[exercise_id]["equipment_type"], step)

    def guess(self, exercise_id: str, device: str | None, reps: int, day: date) -> float:
        """A careful load of one's own, about three repetitions easier than it could be."""
        strength = self.body.strength(exercise_id, device, day) * self.rng.uniform(0.82, 1.02)
        lifted = strength / (1 + (reps + 2) * self.body.curve)
        convention = self.catalog[exercise_id]["loading_convention"]
        if convention == "added":
            wanted = lifted - self.body.body_mass
        elif convention == "assistance":
            wanted = self.body.body_mass - lifted
        else:
            wanted = lifted
        return self.loads(exercise_id, device).at_most(max(wanted, 0), convention)

    def do_workout(self, proposal: Json, day: date, gym: Json | None) -> Json | None:
        rng, person = self.rng, self.person
        entries, regions = [], Counter()
        lighter = proposal["lighter"] is not None
        module = proposal["plan"]["module"] if proposal["plan"] else None
        planned = len(proposal["items"])
        for item in proposal["items"]:
            group, followed = dict(item["group"]), True
            if person.has("own_choice") and rng.random() < 0.04:
                continue
            load, target = item["load_kg"], item["target_reps"]
            if person.has("own_choice") and item["substitutes"] and rng.random() < 0.04:
                # Something else, and AST hears of it only from the workout.
                other = rng.choice(item["substitutes"])
                group, load, target, followed = dict(other["group"]), other["load_kg"], None, False
            exercise = group["exercise_id"]
            device = self.device_for(exercise, group["equipment_id"], gym)
            if device != group["equipment_id"]:
                load = None
            key: Key = (exercise, device, group["loading_convention"], group["execution"])
            convention, low, high = key[2], item["rep_low"], item["rep_high"]
            known = [entry for entry in self.trained if entry.key == key]
            if convention == "bodyweight":
                load = None
            elif load is None:
                load = self.guess(exercise, device, target or low, day)
                followed = False
            elif any(key == wrong for _w, _d, wrong in self.wrong.values()) and known:
                # Nobody puts 800 kg on the bar because of a slip: the person takes the usual load.
                load, followed = known[-1].load, False
            elif person.has("own_choice") and rng.random() < 0.06 and load:
                load = self.loads(exercise, device).at_most(
                    load * rng.uniform(0.93, 1.1), convention
                )
                followed = False
            entries.append(
                self.do_sets(
                    key,
                    load,
                    item["sets"],
                    target,
                    low,
                    high,
                    day,
                    regions,
                    lighter,
                    module,
                    followed,
                )  # fmt: skip
            )
            self.trained[-1].held = self.why_held(item, key, load)
        if not entries:
            return None
        if module is not None and len(entries) * 2 < planned + 1:
            module = None
        return {
            "title": f"Synthetic workout {day}",
            "performed_on": str(day),
            "status": "completed",
            "exercises": entries,
            "module": module if proposal["status"] == "accepted" else None,
            "proposal": proposal["id"] if proposal["status"] == "accepted" else None,
            "planned": planned,
        }

    def why_held(self, item: Json, key: Key, load: float | None) -> str | None:
        """What keeps a load that was too heavy twice: described rules, or AST does not know."""
        if any(key_of(entry) == key for workout in self.paper for entry in workout["exercises"]):
            return "a workout with it is still on paper"
        if action_of(item) == "hold_discomfort":
            return "discomfort"
        if not load or self.loads(key[0], key[1]).cut(load, load) is None:
            return "no lighter load"
        return None

    def do_sets(
        self, key: Key, load: float | None, sets: int, target: int | None, low: int, high: int,
        day: date, regions: Counter, lighter: bool, module: str | None, followed: bool,
    ) -> Json:  # fmt: skip
        rng, body = self.rng, self.body
        exercise, device = key[0], key[1]
        pattern = self.catalog[exercise]["movement_pattern"]
        average = body.strength(exercise, device, day)
        lifted = body.lifted(exercise, load)
        tired = 1 - 0.03 * regions[pattern]
        yesterday = body.trained.get(pattern)
        if yesterday is not None and (day - yesterday).days == 1:
            tired -= 0.03
        regions[pattern] += 1
        body.trained[pattern] = day
        form = average * tired * math.exp(rng.gauss(0, FORM_NOISE))
        aim = target or low
        rows, done = [], []
        for number in range(sets):
            possible = body.possible(form * (1 - 0.025 * number), lifted)
            reps = min(aim, possible)
            if self.person.style == "goes_on" and possible - reps > 2:
                reps = min(possible - 2, high + 3)
            failed = reps < aim and reps == possible
            left = possible - reps
            row: Json = {
                "set_type": "working",
                "status": "completed" if reps else "failed",
                "weight_kg": load,
                "repetitions": reps,
            }
            if self.records_rir(number):
                row["rir"] = 0 if failed else max(0, min(10, round(left + rng.gauss(0, 0.9))))
            if failed and rng.random() < 0.5:
                row["muscular_failure"] = True
                row["rir"] = None if "rir" not in row else 0
            rows.append(row)
            done.append(reps)
        entry: Json = {
            "exercise_id": exercise,
            "equipment_id": device,
            "loading_convention": key[2],
            "execution": key[3],
            "sets": rows,
        }
        if rng.random() < 0.015:
            entry["discomfort"] = rng.choice([1, 2, 3])
        self.trained.append(
            Trained(
                key=key,
                day=day,
                workout_id="",
                load=load,
                repetitions=done,
                target_load=load,
                target_reps=target,
                low=low,
                high=high,
                possible=body.possible(average, lifted),
                possible_last=body.possible(average * (1 - 0.025 * (sets - 1)), lifted),
                strength=average,
                lighter=lighter,
                module=module,
                followed=followed,
                said_easy=all((row.get("rir") or 0) >= 5 for row in rows),
            )  # fmt: skip
        )
        return entry

    def records_rir(self, number: int) -> bool:
        if self.person.has("no_rir"):
            return False
        return not self.person.has("some_rir") or number == 0 or self.rng.random() < 0.3

    # The records.

    def enter(self, workout: Json, day: date, *, mistake: bool = False) -> None:
        identity = str(UUID(int=self.rng.getrandbits(128), version=4))
        body = {k: v for k, v in workout.items() if k not in ("module", "proposal", "planned")}
        sent, slipped = body, None
        if mistake:
            loaded = [n for n, item in enumerate(body["exercises"]) if item["sets"][0]["weight_kg"]]
            if loaded:
                slipped = self.rng.choice(loaded)
                factor = self.rng.choice([10, 0.1])
                sent = json.loads(json.dumps(body))
                for row in sent["exercises"][slipped]["sets"]:
                    row["weight_kg"] = round(min(row["weight_kg"] * factor, 1500), 2)
                self.mistakes.discard((day - START).days // 7)
        self.program.ask("POST", "/workouts", json=sent | {"id": identity})
        self.stored[identity] = sent
        if slipped is not None:
            entry = body["exercises"][slipped]
            self.wrong[identity] = (body, day, key_of(entry))
        if workout["proposal"] is not None:
            self.accepted[workout["proposal"]] = identity
        if workout["module"] is not None:
            self.module_of[identity] = self.module_name(workout["module"])
        self.count_module(workout["module"])

    def module_name(self, label: str) -> str:
        return f"{label}, version {self.plan['revision'] if self.plan else 0}"

    def count_module(self, module: str | None) -> None:
        """The next module by an own count: the place after the last one, the nearest of its name."""
        if self.plan is None:
            return
        if module is None or self.expected_module is None and self.place is None:
            self.expected_module = None
            return
        if self.expected_module is None:
            return
        places = len(self.order)
        for ahead in range(1, places + 1):
            if self.order[(self.place + ahead) % places] == module:
                self.place = (self.place + ahead) % places
                break
        self.expected_module = self.order[(self.place + 1) % places]

    def enter_paper(self, day: date) -> None:
        """Workouts from paper, entered together and in no order."""
        waiting, self.paper = self.paper, []
        if not waiting:
            return
        self.rng.shuffle(waiting)
        for workout in waiting:
            self.enter(workout, day)
        # The order of a plan follows the dates; counting starts again with the next workout.
        self.expected_module = None

    def correct(self, day: date, *, everything: bool = False) -> None:
        for identity, (right, since, _key) in list(self.wrong.items()):
            if not everything and (day - since).days < 5:
                continue
            read = self.program.get(f"/workouts/{identity}")
            for entry, wanted in zip(read["exercises"], right["exercises"], strict=True):
                for row, values in zip(entry["sets"], wanted["sets"], strict=True):
                    row["weight_kg"] = values["weight_kg"]
                entry.pop("exercise_name"), entry.pop("equipment_name")
            body = {name: read[name] for name in
                    ("title", "performed_on", "status", "notes", "exercises", "revision")}  # fmt: skip
            self.program.ask("PUT", f"/workouts/{identity}", json=body)
            self.stored[identity] = right
            del self.wrong[identity]

    # Checks on the way.

    def sessions(self, key: Key, as_of: date) -> list[referee.Session]:
        """What AST has about a group, newest first."""
        found = []
        for identity, workout in self.stored.items():
            day = date.fromisoformat(workout["performed_on"])
            if day > as_of:
                continue
            for entry in workout["exercises"]:
                if key_of(entry) == key:
                    found.append(
                        referee.Session(
                            day,
                            identity,
                            entry["sets"],
                            entry.get("discomfort"),
                            self.is_lighter(day),
                        )  # fmt: skip
                    )
        return sorted(found, key=lambda item: (item.day, item.identity), reverse=True)

    def check_targets(self, day: date) -> None:
        """Every target worked out again from the description of the rules."""
        for key, item in self.targets(day).items():
            name = item["group"]["exercise_name"]
            codes = [entry["code"] for entry in item["reasons"]]
            sessions = self.sessions(key, day)
            if not sessions or item["rep_range"] is None:
                continue
            low, high = item["rep_range"]["low"], item["rep_range"]["high"]
            wanted = referee.decide(
                sessions, day, low, high,
                loads=self.loads(key[0], key[1]).with_history(sessions),
                convention=key[2],
                max_rise=0.05 if self.profile in ("strength", "hypertrophy") else None,
                saved=self.saved[key],
            )  # fmt: skip
            target = item["target"] or {}
            got = (item["action"], target.get("load_kg"), target.get("target_reps"),
                   target.get("sets"))  # fmt: skip
            if wanted is not None:
                names = ("action", "load", "reps", "sets")
                pairs = [(name, a, b) for name, a, b in zip(names, wanted, got, strict=True)
                         if a is not referee.UNKNOWN]  # fmt: skip
                self.report.check(
                    "L2", all(referee.same(a, b) for _n, a, b in pairs), exercise=name,
                    expected=wanted, got=got, codes=codes, range=(low, high),
                    last=[(str(s.day), s.lighter, [(r["weight_kg"], r["repetitions"], r.get("rir"))
                          for r in s.rows]) for s in sessions[:3]],
                )  # fmt: skip
                self.check_better_is_not_worse(
                    name, sessions, day, low, high, key, wanted, target.get("load_kg")
                )
            self.check_reasons(item, sessions, day)

    def check_better_is_not_worse(self, name, sessions, day, low, high, key, wanted, load) -> None:
        """More repetitions in the last session must not give less than fewer of them (L12)."""
        last = referee.ordinary_sessions(sessions)[0]
        if not referee.judged(last) or min(referee.reps(last)) <= high:
            return
        rows = [row | {"repetitions": min(row["repetitions"], high)} for row in last.rows]
        fewer = [
            referee.Session(s.day, s.identity, rows, s.discomfort, s.lighter) if s is last else s
            for s in sessions
        ]
        other = referee.decide(
            fewer, day, low, high, loads=self.loads(key[0], key[1]).with_history(sessions),
            convention=key[2], max_rise=0.05 if self.profile in ("strength", "hypertrophy") else None,
            saved=self.saved[key],
        )  # fmt: skip
        if other is None or referee.UNKNOWN in (other[1], wanted[1]) or other[1] is None:
            return
        self.report.check(
            "L12", load is not None and load >= other[1] - 0.006, exercise=name,
            last=(referee.working_load(last), referee.reps(last)), range=(low, high),
            target=(wanted[0], load), with_fewer=other[:2],
        )  # fmt: skip

    def check_reasons(self, item: Json, sessions: list, day: date) -> None:
        """The numbers of a reason are those of the target and of the history (C2, C3)."""
        target, name = item["target"], item["group"]["exercise_name"]
        said = {entry["code"]: entry["params"] for entry in item["reasons"]}
        for code in said:
            self.report.messages[f"{item['action']}: {code}"] += 1
        if target is None:
            return
        wrong = []
        if (found := said.get("next_load")) and item["action"] == "increase_load":
            if not referee.same(found["to_kg"], target["load_kg"]):
                wrong.append(("next_load", found, target["load_kg"]))
        if (found := said.get("add_reps")) and found["aim"] != target["target_reps"]:
            wrong.append(("add_reps", found, target["target_reps"]))
        if (found := said.get("next_load_far")) and item["action"] == "increase_reps":
            last = next(s for s in sessions if not s.lighter)
            weakest, load = min(referee.reps(last)), referee.working_load(last)
            if not weakest < found["repetitions"] <= 20 or found["load_kg"] * 3 < load * 4 - 0.01:
                wrong.append(("next_load_far", found, weakest, load))
        if (found := said.get("sets_typical")) and found["sets"] != target["sets"]:
            wrong.append(("sets_typical", found, target["sets"]))
        if found := said.get("break_days"):
            since = (day - sessions[0].day).days
            # With lighter sessions the longest time without the exercise counts.
            if found["days"] != since and not sessions[0].lighter:
                wrong.append(("break_days", found, since))
        self.report.check("C2", not wrong, exercise=name, action=item["action"], wrong=wrong)
        last = [s for s in sessions if not s.lighter][:1]
        if last and referee.judged(last[0]) and item["rep_range"]:
            done = statistics.median(referee.reps(last[0]))
            if done <= item["rep_range"]["low"] - 3 and referee.working_load(last[0]) is not None:
                self.report.check(
                    "L13", item["action"] != "hold_single_weaker", exercise=name,
                    last=(referee.working_load(last[0]), referee.reps(last[0])),
                    target=target["load_kg"], range=item["rep_range"],
                )  # fmt: skip
        still = item["stagnation"]
        if not still:
            return
        # The strength four weeks ago and now, as only the simulation knows it.
        before = self.shares.get(day - timedelta(days=28))
        change = self.shares[day] / before - 1 if before else 0
        real_change = "up" if change > 0.01 else "down" if change < -0.01 else "same"
        self.report.messages[f"stagnation: {still['state']}, hidden strength {real_change}"] += 1
        if still["state"] == StagnationState.LOWER:
            details = dict(exercise=name, action=item["action"], change=round(change, 3),
                           shown=still["change_pct"], range=item["rep_range"],
                           last=[(str(s.day), referee.working_load(s), referee.reps(s))
                                 for s in sessions[:8]])  # fmt: skip
            self.report.check("C3 lower and heavier", item["action"] != "increase_load", **details)
            self.report.check("C4", real_change != "up", **details)
        elif still["state"] == StagnationState.STALLED:
            self.report.check("C3 stalled and heavier", item["action"] != "increase_load")

    def check_proposal(self, saved: Json, day: date, gym: Json | None) -> None:
        lighter, live = saved["lighter"] is not None, None
        self.report.check("C3", lighter == self.is_lighter(day), why="lighter week", day=day)
        for item in saved["items"]:
            group, ordinary = item["group"], item["ordinary"] or item
            key, name = key_of(group), group["exercise_name"]
            for code in (entry["code"] for entry in item["reasons"]):
                self.report.messages[f"workout: {code}"] += 1
            codes = {entry["code"] for entry in item["reasons"]}
            # A second session in a plan has a reason of its own, which does not name the action.
            hurt = action_of(item) == "hold_discomfort" or (
                {"plan_second_session", "plan_discomfort"} <= codes
            )
            # Only a next load that is far away takes the repetitions above the range.
            waits = [entry["params"].get("far_repetitions", 0) for entry in item["reasons"]]
            most = max(item["rep_high"], *waits) if waits else item["rep_high"]
            self.report.check(
                # After discomfort the rule repeats the last session, whatever its repetitions.
                "L5 after discomfort" if hurt else "L5",
                item["sets"] >= 1
                and (
                    item["target_reps"] is None or item["rep_low"] <= item["target_reps"] <= most
                ),
                exercise=name, sets=item["sets"], reps=item["target_reps"],
                range=(item["rep_low"], item["rep_high"]), codes=sorted(codes),
            )  # fmt: skip
            if gym is not None:
                kind = self.catalog[key[0]]["equipment_type"]
                here = key[1] in self.devices.values() and self.device_for(key[0], key[1], gym)
                self.report.check(
                    "G1", kind in gym["types"] and (key[1] is None or here == key[1]),
                    exercise=name, kind=kind, gym=gym["name"], device=group["equipment_name"],
                )  # fmt: skip
            if item["load_kg"] is None or key[2] == "bodyweight":
                continue
            sessions = self.sessions(key, day)
            loads = self.loads(key[0], key[1]).with_history(sessions)
            for load in {item["load_kg"], ordinary["load_kg"]}:
                self.report.check("L1", loads.has(load), exercise=name, load=load)
            if any(key == wrong for _w, _d, wrong in self.wrong.values()):
                continue
            plain = [item for item in sessions if not item.lighter]
            if not plain or (last := referee.working_load(plain[0])) is None:
                continue
            if saved["plan"] is not None:
                self.check_plan_load(saved["plan"]["module"], item, ordinary, sessions, day)
                self.check_line_start(saved["plan"]["module"], item, sessions, day)
                self.check_no_reason_for_less(item, ordinary, sessions, day)
            if saved["plan"] is not None:
                # Another module can have another range, so its load is no jump.
                own = self.module_name(saved["plan"]["module"])
                same = [s for s in plain if self.module_of.get(s.identity) == own]
                if same:
                    before = referee.working_load(same[0])
                    self.check_jump(name, key, item, ordinary, before, same, day, loads)
            else:
                self.check_jump(name, key, item, ordinary, last, plain, day, loads)
            careful = any(e["code"] in ("careful_start", "plan_careful_start")
                          for e in item["reasons"])  # fmt: skip
            live = live or self.targets(day)
            other = live.get(key) or {}
            target = other.get("target")
            if saved["plan"] is not None and target is not None and not careful:
                # The page with all targets does not know the ranges of the plan.
                shown = other["rep_range"]["low"], other["rep_range"]["high"]
                self.report.check(
                    "C5", referee.same(target["load_kg"], ordinary["load_kg"]), exercise=name,
                    all_targets=(target["load_kg"], shown, other["action"]),
                    workout=(ordinary["load_kg"], (item["rep_low"], item["rep_high"])),
                )  # fmt: skip
            if saved["plan"] is None and not careful:
                if target is not None:
                    self.report.check(
                        "C1", referee.same(target["load_kg"], ordinary["load_kg"]), exercise=name,
                        all_targets=target["load_kg"], workout=ordinary["load_kg"],
                    )  # fmt: skip

    def check_plan_load(
        self, label: str, item: Json, ordinary: Json, sessions: Sequence, day: date
    ) -> None:
        """The load of a plan line, from the sessions of its own module (docs/plans/own-plan.md).

        Only where it is certain which sessions these are and that their range was today's.
        """
        key, own = key_of(item["group"]), self.module_name(label)
        codes = {entry["code"] for entry in item["reasons"]}
        lines = {
            self.module_name(module["label"]): {
                line["exercise_id"]: (line["rep_min"], line["rep_max"]) for line in module["items"]
            }
            for module in self.plan["modules"]
        }
        named = key[0] in lines[own]
        if "plan_instead" in codes or not (named or codes & {"plan_muscle_kept"}):
            return
        low, high = item["rep_low"], item["rep_high"]
        read: list[referee.Session] = []
        for session in sessions:
            module = self.module_of.get(session.identity)
            if module == own:
                read.append(session)
            elif named and lines.get(module, {}).get(key[0]) not in (None, (None, None)):
                if lines[module][key[0]] == (low, high):
                    read.append(session)
            else:
                break  # Before the plan, outside it, or in place of something else.
        ordinary_ones = [session for session in read if not session.lighter]
        # Three sessions decide the sets and four days the rhythm.
        if len({session.day for session in ordinary_ones}) < 5:
            return
        if self.rules_changed >= ordinary_ones[0].day:
            return
        wanted = referee.decide(
            read, day, low, high, loads=self.loads(key[0], key[1]).with_history(read),
            convention=key[2],
            max_rise=0.05 if self.profile in ("strength", "hypertrophy") else None,
            trained=sessions, round_days=self.round_days(key[0]),
        )  # fmt: skip
        if wanted is None:
            return
        got = action_of(item), ordinary["load_kg"], ordinary["target_reps"]
        self.report.check(
            "L2 in a plan",
            all(
                referee.same(a, b)
                for a, b in zip(wanted[:3], got, strict=True)
                if a is not referee.UNKNOWN
            ),
            exercise=item["group"]["exercise_name"], module=own, expected=wanted[:3], got=got,
            range=(low, high), codes=sorted(codes),
            last=[(str(s.day), s.lighter, [(r["weight_kg"], r["repetitions"], r.get("rir"))
                  for r in s.rows]) for s in read[:3]],
        )  # fmt: skip

    def round_days(self, exercise: str) -> int:
        """How often one round of the plan names the exercise."""
        named = {
            module["label"]
            for module in self.plan["modules"]
            if any(line.get("exercise_id") == exercise for line in module["lines"])
        }
        return sum(label in named for label in self.order)

    def check_no_reason_for_less(
        self, item: Json, ordinary: Json, sessions: Sequence, day: date
    ) -> None:
        """No break without four weeks off, and no less after a first result in the range."""
        last, name = sessions[0], item["group"]["exercise_name"]
        if last.lighter or (day - last.day).days > 28:
            return
        days = [day, *sorted({entry.day for entry in sessions}, reverse=True)]
        # A time off counts until the exercise was done on three days since, or on those of a round.
        most = max(3, self.round_days(item["group"]["exercise_id"])) + 1
        off = max((b - a).days for b, a in zip(days[:most], days[1:most], strict=False))
        self.report.check(
            "L15", action_of(item) != "recalibrate_break" or off > 28,
            exercise=name, last=str(last.day), off=off,
        )  # fmt: skip
        codes = {entry["code"] for entry in item["reasons"]}
        if "plan_second_session" not in codes or len(sessions) > 1 or (last.discomfort or 0) >= 2:
            return
        load, done = referee.working_load(last), referee.reps(last)
        if load is None or min(done) < item["rep_low"]:
            return
        less = ordinary["load_kg"] - load
        self.report.check(
            "L16", (-less if item["group"]["loading_convention"] == "assistance" else less) >= -0.01,
            exercise=name, last=(load, done), load=ordinary["load_kg"], range=item["rep_low"],
        )  # fmt: skip

    def check_line_start(self, label: str, item: Json, sessions: Sequence, day: date) -> None:
        """Where a line of a new plan with a heavy and a light one begins, before its first workout."""
        key, own = key_of(item["group"]), (item["rep_low"], item["rep_high"])
        ranges = {
            self.module_name(module["label"]): (line["rep_min"], line["rep_max"])
            for module in self.plan["modules"]
            for line in module["items"]
            if line["exercise_id"] == key[0]
        }
        if len(set(ranges.values())) < 2 or ranges.get(self.module_name(label)) != own:
            return

        def inside(session: referee.Session, bounds: tuple[int, int]) -> bool:
            return bounds[0] <= statistics.median(referee.reps(session)) <= bounds[1]

        free = []
        for session in sessions:
            theirs = ranges.get(self.module_of.get(session.identity))
            if session.day >= self.plan_began:
                if session.lighter or theirs in (None, own):
                    return  # A session of its own, or one that nobody can place for certain.
                if inside(session, theirs):
                    continue
            if not session.lighter:
                free.append(session)
        plain = [session for session in sessions if not session.lighter]
        start = next((session for session in free if inside(session, own)), None)
        if start is not None:
            load = referee.working_load(start)
            loads = self.loads(key[0], key[1]).with_history(sessions)
            following = loads.harder(load) if key[2] in ("total", "per_hand") else None
            if following is not None and (following - load) * 3 >= load - referee.SMALL:
                # AST asks for more repetitions than the range has until the next load is in reach.
                for session in free[: free.index(start)]:
                    more = statistics.median(referee.reps(session)) > own[1]
                    if more and referee.same(referee.working_load(session), load):
                        start = session
                        break
        if start is None or (day - start.day).days > 90:
            start = plain[0]
        said = [
            entry["params"]["performed_on"]
            for entry in item["reasons"]
            if entry["code"] == "plan_line_start"
        ]
        self.report.check(
            "L14", said == ([] if start is plain[0] else [str(start.day)]),
            exercise=item["group"]["exercise_name"], range=own, said=said, start=start.day,
        )  # fmt: skip

    def check_jump(self, name, key, item, ordinary, last, plain, day, loads) -> None:
        """Sudden jumps and drops from the last ordinary load (L6, L7)."""
        load, codes = ordinary["load_kg"], [entry["code"] for entry in item["reasons"]]
        heavy = self.body.lifted(key[0], load), self.body.lifted(key[0], last)
        change = heavy[0] / heavy[1] - 1
        details = dict(
            exercise=name, last=last, load=load, change=round(change, 3), codes=codes,
            days=(day - plain[0].day).days, range=(item["rep_low"], item["rep_high"]),
            before=[(str(s.day), [(r["weight_kg"], r["repetitions"]) for r in s.rows])
                    for s in plain[:3]],
            possible=self.body.possible(self.body.strength(key[0], key[1], day), heavy[0]),
            plan=bool(item["plan"]), profile=self.profile,
        )  # fmt: skip
        self.report.checked["L6"] += 1
        two = loads.harder(loads.harder(last) or last) or last
        if change > 0.10 and load > two + 0.01:
            self.report.find("L6", **details)
        broken = (day - plain[0].day).days > 28
        less = loads.cut(last, last) or last
        if change < -0.15 and load < (loads.cut(less, less) or less) - 0.01 and not broken:
            self.report.find("L7", **details)

    def after_lighter_week(self, day: date) -> None:
        """The targets after the week are those from before it (D3)."""
        first, before = self.before_week  # type: ignore[misc]
        self.before_week = None
        if self.paper or self.wrong or day != first + timedelta(days=7):
            return
        if self.rules_changed >= first:
            # Another plan or profile, so other ranges.
            return
        after = self.targets(day)
        for key, old in before.items():
            new = after.get(key)
            sessions = self.sessions(key, day)
            read = [s for s in referee.ordinary_sessions(sessions) if s.day >= first]
            codes = {e["code"] for e in old["reasons"]}
            if read or "break_days" in codes:
                continue
            hurt = [s for s in sessions if s.day >= first and (s.discomfort or 0) >= 2]
            if hurt:
                continue
            self.report.check(
                "D3", new is not None and old["target"] == new["target"],
                exercise=old["group"]["exercise_name"], before=(old["action"], old["target"]),
                after=new and (new["action"], new["target"]),
            )  # fmt: skip

    def save_targets(self, day: date) -> None:
        before = self.targets(day)
        if not any(item["target"] for item in before.values()):
            return  # The button is off.
        self.program.ask("POST", "/progression/recommendations", json={})
        known = frozenset(self.stored)
        for key, item in before.items():
            if item["target"]:
                bounds = item["target"]["rep_low"], item["target"]["rep_high"]
                self.saved[key].append(referee.Saved(day, bounds, known))
        for key, new in self.targets(day).items():
            old = before[key]
            self.report.check(
                "T3", old["target"] == new["target"], exercise=old["group"]["exercise_name"],
                before=(old["action"], old["target"]), after=(new["action"], new["target"]),
                codes=[entry["code"] for entry in old["reasons"]], range=new["rep_range"],
                last=[(row["weight_kg"], row["repetitions"]) for row in old["last_session"]["sets"]],
                lighter=self.is_lighter(day),
            )  # fmt: skip

    def sunday(self, day: date) -> None:
        """The pages of a quiet evening."""
        Clock.set(day, 23 if self.person.has("midnight") else 20, 50)
        self.enter_paper(day)
        program, get = self.program, self.program.get
        if self.person.has("saved_targets") and ((day - START).days // 7) % 2:
            self.save_targets(day)
        if not self.checks:
            return
        dashboard = get("/dashboard")
        days = Counter()
        sets = 0
        for workout in self.stored.values():
            done = date.fromisoformat(workout["performed_on"])
            days[done - timedelta(days=done.weekday())] += 1
            sets += sum(len(entry["sets"]) for entry in workout["exercises"])
        self.report.check(
            "D5",
            (dashboard["completed_workouts"], dashboard["logged_sets"]) == (len(self.stored), sets),
            why="totals", shown=(dashboard["completed_workouts"], dashboard["logged_sets"]),
            entered=(len(self.stored), sets),
        )  # fmt: skip
        for entry in dashboard["weekly_activity"]:
            week = date.fromisoformat(entry["week_start"])
            self.report.check(
                "D5", entry["workouts"] == days[week], why="workouts of a week", week=week,
                shown=entry["workouts"], entered=days[week],
            )  # fmt: skip
        number = (day - START).days // 7
        for path in ("/analytics/overview", "/analytics/muscle-map", "/lighter-weeks"):
            get(path)
        if number % 4 == 3:
            for path in ("/analytics/muscle-volume", "/analytics/stagnation", "/workouts",
                         "/log", "/data-progress", "/settings", "/planning/proposals"):  # fmt: skip
                get(path)
            recent = {item.key[0] for item in self.trained[-12:]}
            for exercise in sorted(recent)[:3]:
                for page in ("records", "strength", "session-bests"):
                    get(f"/exercises/{exercise}/{page}")
        if self.plan is not None:
            for page in ("progress", "targets", "hints", "workouts", "text"):
                answer = get(f"/plans/{self.plan['id']}/{page}")
                if page == "progress":
                    # From here on the count goes on, also after a change or workouts from paper.
                    self.expected_module, self.place = answer["next"], answer["next_place"] - 1
                    self.order = answer["order"]
                if page == "targets":
                    self.check_plan_targets(answer)
        for goal in self.goal_ids if number % 2 else ():
            self.check_goal(get(f"/goals/{goal}"), get(f"/goals/{goal}/forecast"))
            if number % 8 == 1:
                program.ask("POST", f"/goals/{goal}/forecast-snapshots", json={}, allowed=(409,))

    def check_plan_targets(self, answer: Json) -> None:
        for item in answer["targets"]:
            pace = item["pace"]
            state = f"{item['state']}, pace {pace['state'] if pace else None}"
            self.report.messages[f"plan target: {state}, now lower {item['now_lower']}"] += 1
            done = [step for step in item["steps"] if step.get("done") or step.get("performed_on")]
            self.report.check(
                "C3", not (item["reached"] and item["next_load_kg"] is not None),
                why="a target of the plan is reached and has a next step",
                exercise=item["exercise_name"], done=len(done), next=item["next_load_kg"],
            )  # fmt: skip

    def check_goal(self, goal: Json, forecast: Json) -> None:
        reached, status = goal["reached_on"], goal.get("status")
        self.report.messages[f"goal: {status}, reached {bool(reached)}"] += 1
        best = goal["best"]["for_target"] if goal["best"] else None
        exercise = goal["group"]["exercise_name"]
        if best and goal["target_load_kg"]:
            enough = best["weight_kg"] >= goal["target_load_kg"]
            self.report.check(
                "C3", enough == bool(reached) or status not in ("active", "reached"),
                why="reached and not reached", exercise=exercise, best=best,
                target=goal["target_load_kg"], reached=reached, status=status,
            )  # fmt: skip
        for entry in forecast.get("forecasts") or ():
            trend = entry["trend"]
            if trend and goal["level"]:
                value = trend["value"] if isinstance(trend, dict) and "value" in trend else trend
                if isinstance(value, (int, float)):
                    share = value / goal["level"] - 1
                    self.report.check(
                        "C3 far forecast", abs(share) < 0.5,
                        exercise=exercise, value=value, level=goal["level"], on=entry["on"],
                    )  # fmt: skip


# After the year.


def runs(items: Sequence[Trained], test) -> list[list[Trained]]:
    found: list[list[Trained]] = []
    now: list[Trained] = []
    for item in items:
        if test(item, now):
            now.append(item)
        else:
            found.append(now)
            now = [item] if test(item, []) else []
    return [group for group in (*found, now) if group]


def look_back(year: Year) -> None:
    """Loads against the hidden strength: not doable, standstill, too light (L8 to L11)."""
    report, names = year.report, {key: item["canonical_name"] for key, item in year.catalog.items()}
    groups: dict[tuple, list[Trained]] = defaultdict(list)
    for item in year.trained:
        if not item.lighter:
            groups[item.key, item.module].append(item)
    for (key, _module), items in groups.items():
        report.checked["groups"] += 1

        def below(item: Trained) -> bool:
            return sum(reps < item.low for reps in item.repetitions) * 2 >= len(item.repetitions)

        def show(found: Sequence[Trained]) -> Json:
            return {
                "exercise": names[key[0]],
                "sessions": len(found),
                "from": found[0].day,
                "to": found[-1].day,
                "loads": [item.load for item in found][:12],
                "repetitions": [item.repetitions for item in found][:6],
                "range": (found[0].low, found[0].high),
                "possible": [item.possible for item in found][:12],
                "strength": (round(found[0].strength, 1), round(found[-1].strength, 1)),
                "followed": all(item.followed for item in found),
                "style": year.person.style,
                "plan": found[0].module is not None,
            }

        for found in runs(items, lambda item, now: below(item)
                          and (not now or item.load == now[-1].load)):  # fmt: skip
            if len(found) < 3 or key[2] == "bodyweight":
                continue
            held = [item.held for item in found[2:] if item.followed]
            if None in held:
                report.find("L8", **show(found))
            elif held:
                report.find("L8 with a reason", why=held[0], **show(found))
            else:
                report.find("L8 with an own load", **show(found))
        for found in runs(items, lambda item, now: below(item)):
            if len(found) >= 4:
                own = "" if all(item.followed for item in found) else " with an own load"
                report.find("L9" + own, **show(found))
        for found in runs(items, lambda item, now: not now or item.load == now[-1].load):
            long = (found[-1].day - found[0].day).days >= 56 and len(found) >= 8
            if key[2] == "bodyweight":
                continue
            if long and found[-1].strength >= 1.05 * found[0].strength:
                # The repetitions rise above the range while the next load is far away.
                waits = found[-1].target_reps is not None and found[-1].target_reps > found[-1].high
                report.find("L10 before a far step" if waits else "L10", **show(found))
        for found in runs(items, lambda item, now: item.target_reps is not None
                          and item.possible - item.target_reps >= 6):  # fmt: skip
            if len(found) >= 6 and key[2] != "bodyweight":
                easy = sum(item.said_easy for item in found)
                report.find("L11", said_easy=easy, **show(found))
                report.counts["L11 with RIR 5 or more in every set"] += easy >= 6


def muscles_left_out(year: Year) -> None:
    """Regions of full weight that a person without a plan did not train for four weeks (M2)."""
    end = START + timedelta(days=7 * year.weeks - 1)
    regions = region_credits(year.catalog)
    for first, last in year.without_plan:
        last = last or end
        done: dict[str, list[date]] = defaultdict(list)
        days = []
        for workout in year.stored.values():
            day = date.fromisoformat(workout["performed_on"])
            if first <= day <= last:
                days.append(day)
                for entry in workout["exercises"]:
                    for region in regions.get(entry["exercise_id"], ()):
                        done[region].append(day)
        days.sort()
        for region in FULL_REGIONS:
            year.report.checked["M2"] += 1
            marks = sorted({first, *done[region], last})
            for before, after in zip(marks, marks[1:], strict=False):
                between = [day for day in days if before < day < after]
                pause = max(
                    ((b - a).days for a, b in zip([before, *between], [*between, after],
                     strict=False)), default=0,
                )  # fmt: skip
                if (after - before).days > 28 and pause <= 7 and len(between) >= 8:
                    year.report.find(
                        "M2", region=region, days=(after - before).days, workouts=len(between),
                        start=before == first, since=before, until=after, profile=year.profile,
                    )  # fmt: skip


FULL_REGIONS = (
    *("chest", "shoulders", "lats", "upper_back", "glutes", "quadriceps", "hamstrings"),
    *("biceps", "triceps", "abdominals", "calves"),
)


def region_credits(catalog: Mapping[str, Json]) -> dict[str, set[str]]:
    from ast_app.analytics.model import BODY_REGIONS

    of_muscle = {muscle: region.slug for region in BODY_REGIONS for muscle in region.muscles}
    return {
        key: {
            of_muscle[
                item["muscle"]["slug"] if isinstance(item["muscle"], dict) else item["muscle"]
            ]
            for item in exercise["muscles"]
            if (item["muscle"]["slug"] if isinstance(item["muscle"], dict) else item["muscle"])
            in of_muscle
        }
        for key, exercise in catalog.items()
    }


def outcomes(year: Year) -> None:
    """Every accepted workout that was done has its outcome (T1)."""
    if year.person.has("late"):
        return
    found = {item["id"]: item for item in year.program.get("/planning/proposals", limit=100)}
    for proposal, workout in year.accepted.items():
        item = found.get(proposal)
        if item is None:
            continue
        got = item["outcome"] and item["outcome"]["workout_id"]
        year.report.check(
            "T1", got == workout, proposal=item["as_of"], saved=item["created_at"], got=got,
            wanted=year.stored[workout]["performed_on"],
        )  # fmt: skip


def saved_targets(year: Year) -> None:
    """The next session, the decision and the result of every saved target, worked out again (T2)."""
    if not year.person.has("saved_targets"):
        return
    end = START + timedelta(days=7 * year.weeks)
    rows = year.program.get("/progression/recommendations", limit=200)
    for item in rows:
        key, target, got = key_of(item["group"]), item["target"], item["outcome"] or {}
        saved = date.fromisoformat(item["generated_on"])
        sessions = year.sessions(key, end)
        # Targets are saved in the evening, so a session of that day was known.
        read = [s for s in referee.ordinary_sessions(sessions) if s.day > saved]
        following = read[-1] if read else None
        name = item["group"]["exercise_name"]
        later = [
            date.fromisoformat(other["generated_on"])
            for other in rows
            if key_of(other["group"]) == key and other["generated_on"] > item["generated_on"]
        ]
        if item["status"] == "superseded":
            # New targets take the place of open ones (DECISIONS 047).
            year.report.check(
                "T2", bool(later) and (following is None or following.day > min(later)),
                why="replaced too early", exercise=name, saved=saved, later=later[-1:],
            )  # fmt: skip
            continue
        year.report.check(
            "T2", got.get("workout_id") == (following and following.identity), why="next session",
            exercise=name, saved=saved, got=(got.get("workout_id"), got.get("performed_on")),
            wanted=following and (following.identity, following.day),
        )  # fmt: skip
        if following is None or got.get("workout_id") != following.identity:
            continue
        done, load = referee.reps(following), referee.working_load(following)
        same_load = referee.same(load, target["load_kg"])
        if not same_load and (key[2] in ("added", "assistance") or not target["load_kg"]):
            continue
        near = same_load or abs(load - target["load_kg"]) <= 0.1 * target["load_kg"] + 0.006
        decision = "followed" if same_load and len(done) == target["sets"] else "modified"
        met = sum(count >= target["target_reps"] for count in done)
        result = "met" if met == len(done) else "partly_met" if met else "missed"
        wanted = decision if near else "not_followed", result if same_load else "not_comparable"
        year.report.check(
            "T2", (got["computed_decision"], got["result"]) == wanted, why="decision and result",
            exercise=name, got=(got["computed_decision"], got["result"]), wanted=wanted,
            target=target, done=(load, done),
        )  # fmt: skip


def without_saved(targets: Mapping) -> dict:
    """Targets without what is only about saving them."""
    return {
        str(key): {name: value for name, value in item.items() if name != "saved"}
        for key, item in targets.items()
    }


def workout_of(answer: Json) -> list:
    return [
        [item["group"]["exercise_id"], item["load_kg"], item["sets"], item["target_reps"]]
        for item in answer["proposal"]["items"]
    ]


def enter_again(year: Year) -> None:
    """The same workouts without a mistake, in another order, into a copy (D1, D2)."""
    end = START + timedelta(days=7 * year.weeks)
    Clock.set(end, 9)
    days = [end - timedelta(days=round(n * 7 * year.weeks / 9)) for n in range(8)]
    first = [without_saved(year.targets(day)) for day in days]
    page = workout_of(year.program.get("/planning/next-workout", as_of=str(end)))
    copy = year.folder / f"again-{year.person.number}.sqlite3"
    save_copy(year.program.path, copy)
    again = Program(copy, year.report)
    order = sorted(year.stored)
    Random(year.person.number).shuffle(order)
    for identity in order:
        again.ask("DELETE", f"/workouts/{identity}")
    for identity in order:
        again.ask("POST", "/workouts", json=year.stored[identity] | {"id": identity})
    original, year.program = year.program, again
    try:
        for day, before in zip(days, first, strict=True):
            after = without_saved(year.targets(day))
            for key in before.keys() | after.keys():
                year.report.check(
                    "D2", plain(before.get(key)) == plain(after.get(key)), key=key, as_of=day,
                    first=before.get(key) and before[key]["target"],
                    again=after.get(key) and after[key]["target"],
                )  # fmt: skip
        found = workout_of(again.get("/planning/next-workout", as_of=str(end)))
        year.report.check("D2", found == page, why="next workout", first=page, again=found)
    finally:
        year.program = original


def plain(value: object) -> object:
    """Without the identities of sets, which are new when a workout is entered again."""
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items() if k not in ("set_id", "id")}
    if isinstance(value, list):
        return [plain(item) for item in value]
    return value


def save_copy(source: Path, target: Path) -> None:
    with sqlite3.connect(source) as before, sqlite3.connect(target) as after:
        before.backup(after)
    before.close(), after.close()


def data_file_round(year: Year, base: Path) -> None:
    """Export, import into an empty database, a second import and the same answers (D4, D6)."""
    end = START + timedelta(days=7 * year.weeks)
    Clock.set(end, 10)
    program, report = year.program, year.report
    exported = program.get("/transfer/data.json")
    path = year.folder / f"import-{year.person.number}.sqlite3"
    shutil.copyfile(base, path)
    copy = Program(path, report)
    text = json.dumps(exported)
    headers = {"content-type": "application/json"}
    first = copy.ask("POST", "/transfer/data", content=text, headers=headers)
    second = copy.ask("POST", "/transfer/data", content=text, headers=headers)
    rows = {name: len(rows) for name, rows in exported["tables"].items()}
    again = copy.get("/transfer/data.json")
    for name, own in exported["tables"].items():
        other = again["tables"][name]
        report.check(
            "D4", sorted(map(row_text, own)) == sorted(map(row_text, other)), table=name,
            rows=rows[name], copied=len(other),
        )  # fmt: skip
    added = [item["added"] for item in second["tables"]] if "tables" in second else [second]
    report.check("D4", not any(added), why="a second import adds rows", added=second)
    report.messages["import: " + ("all added" if first else "?")] += 1
    for page, options in (
        ("/planning/next-workout", {"as_of": str(end)}),
        ("/planning/next-workout", {"as_of": str(end), "plan": "off"}),
        ("/progression/next-session", {"as_of": str(end)}),
        ("/dashboard", {}),
        ("/analytics/muscle-map", {}),
        ("/analytics/muscle-volume", {}),
        ("/goals", {}),
        ("/data-progress", {}),
        ("/lighter-weeks", {}),
        ("/planning/proposals", {}),
        ("/transfer/workouts.csv", {}),
    ):
        here, there = program.get(page, **options), copy.get(page, **options)
        report.check("D4", here == there, why="another answer after the import", page=page,
                     options=options, differs=difference(here, there))  # fmt: skip
    for database in (program.path, path):
        with sqlite3.connect(database) as connection:
            good = connection.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
            broken = connection.execute("PRAGMA foreign_key_check").fetchall()
        connection.close()
        report.check("D6", good and not broken, database=database.name, broken=broken[:3])


def row_text(row: object) -> str:
    return json.dumps(row, sort_keys=True)


def difference(here: object, there: object, path: str = "") -> str | None:
    """Where two answers differ first."""
    if here == there:
        return None
    if isinstance(here, dict) and isinstance(there, dict):
        for name in here.keys() | there.keys():
            if found := difference(here.get(name), there.get(name), f"{path}.{name}"):
                return found
    if isinstance(here, list) and isinstance(there, list) and len(here) == len(there):
        for a, b in zip(here, there, strict=True):
            if found := difference(a, b, f"{path}[]"):
                return found
    return f"{path}: {str(here)[:80]} / {str(there)[:80]}"


def records_again(year: Year) -> None:
    """The heaviest load of every exercise, counted from the entered sets (D5)."""
    heaviest: dict[Key, float] = {}
    for workout in year.stored.values():
        for entry in workout["exercises"]:
            for row in entry["sets"]:
                if row["weight_kg"] and row["repetitions"]:
                    key = key_of(entry)
                    heaviest[key] = max(heaviest.get(key, 0), row["weight_kg"])
    for exercise in sorted({key[0] for key in heaviest}):
        answer = year.program.get(f"/exercises/{exercise}/records")
        for group in answer["groups"]:
            key = key_of(group["group"])
            if key[2] not in ("total", "per_hand") or key not in heaviest:
                continue
            shown = [item["value"] for item in group["records"] if item["metric"] == "max_load"]
            year.report.check(
                "D5", not shown or referee.same(shown[0], heaviest[key]), why="heaviest load",
                exercise=answer["exercise_name"], shown=shown, entered=heaviest[key],
            )  # fmt: skip


# Everything of one person.


def simulate(
    person: Person, folder: Path, base: Path, weeks: int = WEEKS, *, checks: bool = True
) -> Json:
    """With ``checks`` off the same year without the referee and the other pages, much faster."""
    started = time.perf_counter()
    with simulated_clock():
        year = Year(person, folder, base, weeks, checks=checks)
        stopped = None
        try:
            year.run()
            look_back(year)
            if checks:
                for look in (
                    *(muscles_left_out, outcomes, saved_targets),
                    *(records_again, enter_again),
                ):
                    look(year)
                data_file_round(year, base)
        except Refused as error:
            # Already a finding. The rest of the year would only repeat it.
            stopped = str(error)
        numbers, trends = numbers_of(year), trends_of(year)
    report = year.report
    return {
        "person": person.number,
        "level": person.level,
        "days": person.days,
        "style": person.style,
        "situations": sorted(person.situations),
        "workouts": year.workouts,
        "sets": sum(len(e["sets"]) for w in year.stored.values() for e in w["exercises"]),
        "database_kb": round(year.program.path.stat().st_size / 1024),
        "stopped": stopped,
        "counts": dict(report.counts),
        "checked": dict(report.checked),
        "messages": dict(report.messages),
        "findings": report.findings,
        "loads": progress_of(year),
        "numbers": numbers,
        "trends": trends,
        "times": {
            name: (len(values), round(statistics.median(values), 4), round(max(values), 4))
            for name, values in year.program.times.items()
        },
        "seconds": round(time.perf_counter() - started, 1),
    }


def progress_of(year: Year) -> Json:
    """How the loads and the hidden strength changed for the exercises trained most."""
    groups: dict[Key, list[Trained]] = defaultdict(list)
    for item in year.trained:
        if item.load and not item.lighter:
            groups[item.key].append(item)
    longest = sorted(groups.values(), key=len, reverse=True)[:4]
    return {
        year.catalog[items[0].key[0]]["canonical_name"]: {
            "sessions": len(items),
            "load": (items[0].load, items[-1].load),
            "strength": (round(items[0].strength, 1), round(items[-1].strength, 1)),
        }
        for items in longest
    }


def circles(loads: Sequence[float]) -> int:
    """How often a load rose, fell back to the earlier one or below, and rose again in 8 sessions."""
    found, index = 0, 1
    while index < len(loads):
        if loads[index] > loads[index - 1]:
            start = index - 1
            end = min(len(loads), start + 8)
            back = next((n for n in range(index + 1, end) if loads[n] <= loads[start]), end)
            again = next((n for n in range(back + 1, end) if loads[n] > loads[n - 1]), None)
            if again is not None:
                found, index = found + 1, again
                continue
        index += 1
    return found


def numbers_of(year: Year) -> Json:
    """The numbers that compare two versions of the rules (research/rules-after-simulation-plan.md)."""
    groups: dict[tuple, list[Trained]] = defaultdict(list)
    for item in year.trained:
        if item.load is not None and item.key[2] != "bodyweight" and not item.lighter:
            groups[item.key, item.module].append(item)
    found: Counter = Counter()
    for (key, _module), items in groups.items():
        sign = -1 if key[2] == "assistance" else 1
        loads = [sign * item.load for item in items]
        found["sessions"] += len(items)
        found["circles"] += circles(loads)
        found["rises"] += sum(b > a for a, b in zip(loads, loads[1:], strict=False))
        found["falls"] += sum(b < a for a, b in zip(loads, loads[1:], strict=False))
        steps = year.loads(key[0], key[1])
        for before, item in zip(items, items[1:], strict=False):
            # L7 for the targets that were followed: more than 15% and two steps, without a break.
            now, last = (year.body.lifted(key[0], value) for value in (item.load, before.load))
            less = steps.cut(before.load, before.load) or before.load
            less = steps.cut(less, less) or less
            if item.followed and now < 0.85 * last and (item.day - before.day).days <= 28:
                found["drops"] += sign * item.load < sign * less - 0.01 or sign < 0
        for item in items:
            if item.followed:
                found["followed"] += 1
                below = sum(reps < item.low for reps in item.repetitions)
                found["below"] += below * 2 >= len(item.repetitions)
    days = sorted(year.shares)
    last = days[-1] - timedelta(days=28)
    left = [
        item.possible - statistics.median(item.repetitions)
        for items in groups.values()
        for item in items
        if item.day > last
    ]
    return dict(found) | {"left": left, "strength": year.shares[days[-1]] / year.shares[days[0]]}


def trends_of(year: Year) -> list[list]:
    """Every Sunday: what a page says about the trend, two best results, and the hidden strength."""
    settings = Settings(_env_file=None, database_url=f"sqlite:///{year.program.path.as_posix()}")  # type: ignore[call-arg]
    engine = make_engine(settings)
    with Database(engine) as session:
        user = session.scalars(select(models.User.id)).one()
        histories = build_histories(
            owner_observations(session, user_id=user),
            body_mass=load_body_mass(session, settings.body_mass_max_age_days, user_id=user),
            strength=strength_model(settings),
        )
    engine.dispose()
    month, found = timedelta(days=28), []
    for day in sorted(year.shares):
        if day.weekday() != 6 or day - month not in year.shares:
            continue
        change = year.shares[day] / year.shares[day - month] - 1
        for number, history in enumerate(histories.values()):
            shown = assess_stagnation(history, day)
            points = e1rm_state(history.days, day).usable
            now = [p.value for p in points if day - month < p.performed_on]
            before = [p.value for p in points if day - 2 * month < p.performed_on <= day - month]
            if now and before:
                found.append(
                    [
                        *(number, str(day), shown.state.value, shown.change_pct),
                        *(shown.noise_band_pct, len(now), len(before)),
                        *(100 * (max(now) / max(before) - 1), round(100 * change, 3)),
                    ]
                )
    return found


def _one(task: tuple[int, int, str, str, int, bool]) -> Json:
    number, seed, folder, base, weeks, checks = task
    return simulate(make_person(number, seed), Path(folder), Path(base), weeks, checks=checks)


def run_people(
    numbers: Sequence[int],
    *,
    seed: int,
    workers: int,
    weeks: int = WEEKS,
    keep: Path | None = None,
    checks: bool = True,
) -> list[Json]:
    with tempfile.TemporaryDirectory(prefix="ast-year-", ignore_cleanup_errors=True) as name:
        folder = keep or Path(name)
        folder.mkdir(parents=True, exist_ok=True)
        base = folder / "base.sqlite3"
        if not base.exists():
            make_database(base)
        tasks = [(number, seed, str(folder), str(base), weeks, checks) for number in numbers]
        if workers == 1:
            return [_one(task) for task in tasks]
        with ProcessPoolExecutor(workers) as pool:
            return list(pool.map(_one, tasks))


# What each check says when it finds something, in the order of the report.
ERROR_CHECKS = {
    "S1": "Server error, or a refusal of a request that a page sends",
    "L1": "Proposed load that does not exist on the equipment",
    "L2": "Target other than the described rules give (with L3 and L4)",
    "L2 in a plan": "The same for the lines of an own plan",
    "L14": "Heavy or light line of a new plan that begins from another session",
    "L15": "Break in a plan although the last days with the exercise were no more than 28 days apart",
    "L16": "Lower load in a plan after a first result in its range",
    "L5": "Repetitions outside the range",
    "L8": "Three sessions in a row below the range at one load",
    "M1": "Another module than the next one of the plan",
    "C1": "Another load in All targets than in Next workout",
    "C2": "Number in a reason that is not the one of the history",
    "C3": "Messages that exclude each other",
    "D2": "Other targets after the same year is entered again (with D1)",
    "D3": "Another target after a lighter week than before it",
    "D4": "Data file: something lost, doubled or changed",
    "D5": "Record, set or workout of a week counted wrong",
    "D6": "Damaged database",
    "T1": "Workout on another day than its own, or not found by its proposal",
    "T2": "Wrong outcome of a saved target",
    "T3": "Saving the targets changes them",
    "G1": "Equipment of another gym",
}
ODD_CHECKS = {
    "L12": "More repetitions gave a lower target than fewer would",
    "C5": "Another load in All targets than in the workout of the own plan",
    "C4": "Lower estimate while the hidden strength grew by more than 1%",
    "C3 lower and heavier": "Lower estimate beside a heavier target",
    "C3 stalled and heavier": "“Stalled” beside a heavier target",
    "C3 far forecast": "Trend of a goal more than 50% away from the level",
    "L13": "The same load again after a session far below the range",
    "L5 after discomfort": "Repetitions outside the range, repeated after discomfort",
    "L6": "Jump of more than 10% and two steps",
    "L7": "Drop of more than 15%",
    "L8 with a reason": "Below the range three times at one load: late entry, discomfort, no lighter load",
    "L8 with an own load": "The same, with a load of the person's own",
    "L9": "Too heavy in four sessions in a row, done as proposed",
    "L9 with an own load": "The same, with a load of the person's own",
    "L10": "The same load for 8 weeks while the strength grew by 5%",
    "L10 before a far step": "The same, and the repetitions rise until a step of a third or more",
    "L11": "Six repetitions in reserve in six sessions in a row",
    "L11 with RIR 5 or more in every set": "The same, and AST was told so",
    "M2": "Region without a weighted set for 28 days",
}


def summary(results: Sequence[Json]) -> list[str]:
    """The findings of all people as Markdown."""
    counts, checked, people = Counter(), Counter(), Counter()
    for item in results:
        counts.update(item["counts"])
        checked.update(item["checked"])
        people.update(name for name, count in item["counts"].items() if count)
    workouts = sum(item["workouts"] for item in results)
    sets = sum(item["sets"] for item in results)
    lines = [
        f"{len(results)} people, {workouts} workouts, {sets} sets, AST {ast_app.__version__}.",
    ]
    for title, checks in (("Error", ERROR_CHECKS), ("Odd", ODD_CHECKS)):
        lines += [
            "",
            f"| # | {title} | Found | Checked | People | Per 100 workouts |",
            "| --- | --- | ---: | ---: | ---: | ---: |",
        ]
        lines += [
            f"| {name.split()[0]} | {text} | {counts[name]} | {checked[name] or '–'} | "
            f"{people[name]} | {100 * counts[name] / max(1, workouts):.1f} |"
            for name, text in checks.items()
        ]
    other = sorted(counts.keys() - ERROR_CHECKS.keys() - ODD_CHECKS.keys())
    lines += [f"Not in a table: {name} {counts[name]}" for name in other]
    lines += [
        f"Person {item['person']} stopped: {item['stopped']}" for item in results if item["stopped"]
    ]
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--people", type=int, default=48)
    parser.add_argument("--first", type=int, default=0, help="number of the first person")
    parser.add_argument("--weeks", type=int, default=WEEKS)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--json", type=Path, help="write every finding to this file")
    parser.add_argument("--keep", type=Path, help="keep the databases in this folder")
    parser.add_argument("--quick", action="store_true", help="the year without the checks")
    options = parser.parse_args()
    numbers = range(options.first, options.first + options.people)
    results = run_people(
        numbers,
        seed=options.seed,
        workers=options.workers,
        weeks=options.weeks,
        keep=options.keep,
        checks=not options.quick,
    )
    if options.json:
        options.json.write_text(json.dumps(results, default=str), encoding="utf-8")
    print("\n".join(summary(results)))


if __name__ == "__main__":
    main()
