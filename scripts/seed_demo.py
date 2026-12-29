"""Create a separate demo database with a synthetic, clearly labeled training history.

Nothing here comes from a real person. A fixed seed makes the history reproducible: the same seed,
end date and number of weeks give the same workouts, values and identities. Only creation times
differ. The schema comes from the migrations and every row goes through the application layer, so
the demo passes the same validation as manual entry. research/demo-data.md describes the model.
"""

import argparse
import os
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from random import Random
from uuid import NAMESPACE_URL, uuid5

from alembic import command
from alembic.config import Config
from ast_app.body import apply_measurement
from ast_app.cardio import CardioInput
from ast_app.catalog import find_exact_exercise
from ast_app.config import ROOT_DIR, Settings
from ast_app.database import database_url, make_engine
from ast_app.equipment import create_equipment
from ast_app.goals import GoalInput, apply_goal, checked_group
from ast_app.identity import current_user_id
from ast_app.models import BodyMeasurement, CardioEntry, Goal, Workout
from ast_app.schemas import BodyMeasurementInput, EquipmentInput, WorkoutInput
from ast_app.seed import seed_catalog
from ast_app.workouts import create_workout
from sqlalchemy import inspect, select
from sqlalchemy.exc import DatabaseError
from sqlalchemy.orm import Session

DEFAULT_OUTPUT = ROOT_DIR / ".ast-local" / "ast-demo.sqlite3"
DEFAULT_SEED = 20261216
# A Wednesday, so the last week of the demo is in progress.
DEFAULT_END = date(2026, 12, 16)
LABEL = "Synthetic demo data. Not a real training log."
GYM = "Synthetic demo gym"

# Target RIR per training week. None is a deload week and BREAK a week without training.
BREAK = "break"
PLAN: tuple[float | str | None, ...] = (
    *(3, 2, 1.5, 1, None),
    *(3, 2, 1.5, 1, None),
    *(2, BREAK, BREAK, 3, 3, 2, 1.5, None),
    *(2.5, 2, 1, 1),
)
TEST_WEEKS = {8, 20}
DETRAINING = 0.05
RECOVERY_WEEKS = 3
# The block after the last deload rotates accessories, as many plans do: calf raises make way for knee
# raises and shrugs, leg curls for hip thrusts. So the abdominals and trapezius are trained at the end,
# and the calves rest.
LAST_BLOCK = max(week for week, plan in enumerate(PLAN) if plan is None) + 1
# The last week adds upper-back work to Upper A, so the muscle map shows a high level there.
VOLUME_WEEK = len(PLAN) - 1


@dataclass(frozen=True)
class Device:
    name: str
    equipment_type: str
    convention: str
    increment: float


@dataclass(frozen=True)
class Lift:
    """One exercise: its latent one-repetition maximum at the start and its gain over the plan."""

    exercise: str
    convention: str
    start_max: float
    gain: float
    increment: float
    device: str | None
    execution: str = "bilateral"


DEVICES = {
    "barbell": Device("Demo barbell", "barbell", "total", 2.5),
    "dumbbells": Device("Demo dumbbells", "dumbbell", "per_hand", 1),
    "cable": Device("Demo cable station", "cable", "total", 2.5),
    "leg_press": Device("Demo leg press", "machine", "total", 5),
    "leg_curl": Device("Demo leg curl", "machine", "total", 2.5),
    "calf": Device("Demo calf machine", "machine", "total", 5),
}
LIFTS = {
    "bench": Lift("Barbell Bench Press", "total", 100, 0.10, 2.5, "barbell"),
    "squat": Lift("Barbell Back Squat", "total", 134, 0.13, 2.5, "barbell"),
    "deadlift": Lift("Barbell Deadlift", "total", 162, 0.12, 2.5, "barbell"),
    "rdl": Lift("Barbell Romanian Deadlift", "total", 122, 0.12, 2.5, "barbell"),
    "incline": Lift("Incline Dumbbell Press", "per_hand", 37, 0.12, 2, "dumbbells"),
    "lateral": Lift("Dumbbell Lateral Raise", "per_hand", 14, 0.14, 1, "dumbbells"),
    "leg_press": Lift("Leg Press", "total", 228, 0.15, 5, "leg_press"),
    "leg_curl": Lift("Seated Leg Curl", "total", 62, 0.13, 2.5, "leg_curl"),
    "calf": Lift("Machine Standing Calf Raise", "total", 118, 0.13, 5, "calf"),
    "row": Lift("Seated Cable Row", "total", 87, 0.11, 2.5, "cable"),
    "pushdown": Lift("Cable Triceps Pushdown", "total", 41, 0.13, 2.5, "cable"),
    "face_pull": Lift("Cable Face Pull", "total", 38, 0.10, 2.5, "cable"),
    "hip_thrust": Lift("Barbell Hip Thrust", "total", 160, 0.12, 2.5, "barbell"),
    "shrug": Lift("Dumbbell Shrug", "per_hand", 46, 0.10, 2, "dumbbells"),
    # Pull-up maxima include body mass.
    "pull_up": Lift("Pull-Up", "bodyweight", 111, 0.09, 1, None),
    "weighted_pull_up": Lift("Weighted Pull-Up", "added", 111, 0.09, 2.5, None),
    # Like pull-ups, the maximum includes body mass and progress shows in repetitions.
    "knee_raise": Lift("Hanging Knee Raise", "bodyweight", 118, 0.08, 1, None),
}


@dataclass(frozen=True)
class Slot:
    """An exercise in a session: working sets × target repetitions and optional extra sets."""

    lift: str
    sets: int
    repetitions: int
    warm_up: bool = False
    back_off: int = 0
    drop: bool = False
    amrap: bool = False


@dataclass(frozen=True)
class SessionPlan:
    weekday: int
    title: str
    slots: tuple[Slot, ...]


SESSIONS = (
    SessionPlan(
        0,
        "Upper A",
        (
            Slot("bench", 3, 5, warm_up=True, back_off=2, amrap=True),
            Slot("pull_up", 3, 8),
            Slot("row", 3, 10),
            Slot("lateral", 2, 12, drop=True),
        ),
    ),
    SessionPlan(
        1,
        "Lower A",
        (
            Slot("squat", 3, 5, warm_up=True, back_off=1),
            Slot("rdl", 3, 8),
            Slot("leg_press", 2, 10),
            Slot("calf", 3, 12),
        ),
    ),
    SessionPlan(
        3,
        "Upper B",
        (
            Slot("incline", 3, 8, warm_up=True),
            Slot("weighted_pull_up", 3, 5),
            Slot("row", 2, 12),
            Slot("pushdown", 2, 12, drop=True),
        ),
    ),
    SessionPlan(
        4,
        "Lower B",
        (
            Slot("deadlift", 3, 4, warm_up=True),
            Slot("leg_press", 3, 12),
            Slot("leg_curl", 3, 10),
            Slot("calf", 2, 15),
        ),
    ),
)


# Changes in the last block and its last week, by session title.
ROTATION = {
    ("Lower A", "calf"): Slot("knee_raise", 3, 12),
    ("Lower B", "leg_curl"): Slot("hip_thrust", 3, 10),
    ("Lower B", "calf"): Slot("shrug", 3, 12),
}
VOLUME_CHANGES = {("Upper A", "row"): Slot("row", 5, 10)}
VOLUME_EXTRA = {"Upper A": (Slot("face_pull", 5, 15),)}


@dataclass(frozen=True)
class DemoGoal:
    """A goal of one demo lift. The deadline counts from the end of the demo."""

    lift: str
    goal_type: str
    load: float | None
    repetitions: int
    days: int
    priority: int = 2
    sessions_per_week: int | None = None
    status: str = "active"


# Goals for the goals pages: a single outside the bench press's current range of 3–7 repetitions
# (target_outside_rep_range), a squat goal within its range, a pull-up repetition goal, an incline
# press goal already reached, and an abandoned deadlift goal that needs more than its fastest pace.
GOALS = (
    DemoGoal("bench", "load_for_reps", 115, 1, 105, priority=1, sessions_per_week=1),
    DemoGoal("squat", "load_for_reps", 135, 5, 74, sessions_per_week=1),
    DemoGoal("pull_up", "reps_at_load", None, 15, 135, priority=3),
    DemoGoal("incline", "load_for_reps", 32, 8, 15, priority=3),
    DemoGoal("deadlift", "load_for_reps", 180, 4, 46, status="abandoned"),
)


def session_slots(plan: SessionPlan, week: int) -> tuple[Slot, ...]:
    """The exercises of a session in a training week."""
    slots = plan.slots
    if week >= LAST_BLOCK:
        slots = tuple(ROTATION.get((plan.title, slot.lift), slot) for slot in slots)
    if week == VOLUME_WEEK:
        slots = tuple(VOLUME_CHANGES.get((plan.title, slot.lift), slot) for slot in slots)
        slots += VOLUME_EXTRA.get(plan.title, ())
    return slots


@dataclass
class DemoHistory:
    """Plain payloads for the application layer. Exercises are named, devices use their key."""

    measurements: list[dict] = field(default_factory=list)
    workouts: list[dict] = field(default_factory=list)
    goals: list[dict] = field(default_factory=list)
    cardio: list[dict] = field(default_factory=list)


def demo_id(*parts: object) -> str:
    return str(uuid5(NAMESPACE_URL, ":".join(["urn:ast:demo", *map(str, parts)])))


def rounded_to(value: float, step: float) -> float:
    return round(round(value / step) * step, 2)


class HistoryGenerator:
    def __init__(self, *, end: date, seed: int) -> None:
        self.random = Random(seed)
        self.end = end
        self.first_monday = end - timedelta(days=end.weekday(), weeks=len(PLAN) - 1)
        self.trained_weeks = [week for week, plan in enumerate(PLAN) if plan != BREAK]
        self.comeback = max(week for week, plan in enumerate(PLAN) if plan == BREAK) + 1

    def noise(self, deviation: float) -> float:
        """Normal variation, limited to two standard deviations."""
        return max(-2 * deviation, min(2 * deviation, self.random.gauss(0, deviation)))

    def body_mass(self, day: date) -> float:
        """A slow gain from about 82 to 84 kg."""
        return 82 + 2 * (day - self.first_monday).days / (7 * len(PLAN))

    def maximum(self, lift: Lift, week: int) -> float:
        """The latent maximum: a gain that flattens out and a setback after the break."""
        done = sum(1 for item in self.trained_weeks if item < week)
        progress = (done / (len(self.trained_weeks) - 1)) ** 0.85
        since = week - self.comeback
        setback = DETRAINING * max(0.0, 1 - since / RECOVERY_WEEKS) if since >= 0 else 0.0
        return lift.start_max * (1 + lift.gain * progress) * (1 - setback)

    def recorded_rir(self, reserve: float) -> float | None:
        """RIR as a person would note it: in half steps, imprecise and sometimes missing."""
        if self.random.random() < 0.18:
            return None
        return max(0.0, min(5.0, round((reserve + self.noise(0.3)) * 2) / 2))

    def measurements(self) -> list[dict]:
        result = []
        day = self.first_monday
        while day <= self.end:
            week = (day - self.first_monday).days // 7
            if PLAN[week] != BREAK:
                entry = {
                    "measured_on": day,
                    "body_mass_kg": round(self.body_mass(day) + self.noise(0.35), 1),
                    "notes": LABEL,
                }
                if week % 4 == 0 and day.weekday() < 3:
                    entry["waist_cm"] = round(84 + week / 22 + self.noise(0.3), 1)
                result.append(entry)
            day += timedelta(days=3 if day.weekday() < 3 else 4)
        return result

    def sets(self, slot: Slot, week: int, body_mass: float) -> list[dict]:
        lift = LIFTS[slot.lift]
        target_rir = PLAN[week]
        deload = target_rir is None
        expected = self.maximum(lift, week)
        today = expected * (1 + self.noise(0.015))
        effective_load = lift.convention in {"bodyweight", "added"}
        offset = body_mass if effective_load else 0.0

        def recorded(total: float) -> float | None:
            if lift.convention == "bodyweight":
                return None
            return max(0.0, rounded_to(total - offset, lift.increment))

        def comparable(weight: float | None) -> float:
            return offset + (weight or 0.0)

        def capacity(weight: float | None, fatigue: float) -> float:
            """Repetitions possible today at this load (Epley), less fatigue from earlier sets."""
            return 30 * (today / comparable(weight) - 1) - fatigue

        def attempt(
            kind: str, weight: float | None, repetitions: int, possible: float, *, stop: bool = True
        ) -> dict:
            reachable = max(1, int(possible))
            performed = min(repetitions, reachable) if stop else reachable
            missed = performed < repetitions and self.random.random() < 0.5
            return {
                "set_type": kind,
                "status": "failed" if missed else "completed",
                "weight_kg": weight,
                "repetitions": performed,
                "rir": 0.0 if missed else self.recorded_rir(possible - performed),
                "muscular_failure": True if missed else None,
            }

        reserve = 4 if deload else float(target_rir)
        share = 0.9 if deload else 1.0
        repetitions = slot.repetitions
        if lift.convention == "bodyweight":
            # The load is fixed, so progress shows in repetitions.
            repetitions = max(5, int(30 * (expected / body_mass - 1) - reserve))
        top = recorded(share * expected / (1 + (repetitions + reserve) / 30))
        result = []
        if slot.warm_up:
            for part, warm_up_repetitions in ((0.4, 8), (0.6, 5), (0.8, 3)):
                result.append(
                    {
                        "set_type": "warm_up",
                        "status": "completed",
                        "weight_kg": recorded(part * comparable(top)),
                        "repetitions": warm_up_repetitions,
                    }
                )
        if slot.lift == "bench" and week in TEST_WEEKS:
            # A heavy single, then one attempt above the maximum.
            single = recorded(0.97 * today)
            result.append(attempt("working", single, 1, 1.5))
            result.append(
                {
                    "set_type": "failed_attempt",
                    "status": "failed",
                    "weight_kg": recorded(1.04 * today),
                    "repetitions": 0,
                    "muscular_failure": True,
                }
            )
        count = slot.sets - 1 if deload else slot.sets
        for index in range(count):
            last = index == count - 1
            possible = capacity(top, 0.5 * index)
            if slot.amrap and last and not deload and week % 3 == 0:
                result.append(attempt("amrap", top, repetitions, possible, stop=False))
            else:
                result.append(attempt("working", top, repetitions, possible))
        if not deload:
            for index in range(slot.back_off):
                weight = recorded(0.86 * comparable(top))
                possible = capacity(weight, 2 + index)
                result.append(attempt("back_off", weight, repetitions + 3, possible))
            if slot.drop:
                weight = recorded(0.75 * comparable(top))
                result.append(attempt("drop", weight, repetitions, capacity(weight, 8)))
        return result

    def entries(
        self, slots: tuple[Slot, ...], workout_id: str, make_sets: Callable[[Slot], list[dict]]
    ) -> list[dict]:
        result = []
        for position, slot in enumerate(slots):
            lift = LIFTS[slot.lift]
            entry_id = demo_id("entry", workout_id, position)
            result.append(
                {
                    "id": entry_id,
                    "exercise": lift.exercise,
                    "device": lift.device,
                    "loading_convention": lift.convention,
                    "execution": lift.execution,
                    "sets": [
                        {"id": demo_id("set", entry_id, index), **item}
                        for index, item in enumerate(make_sets(slot))
                    ],
                }
            )
        return result

    def readiness(self) -> dict | None:
        if self.random.random() < 0.35:
            return None
        return {
            "sleep_hours": rounded_to(7.2 + self.noise(0.7), 0.5),
            "energy": self.random.choice((2, 3, 3, 4, 4, 5)),
            "soreness": self.random.choice((1, 2, 2, 3)),
        }

    def workouts(self) -> list[dict]:
        result = []
        for week, target in enumerate(PLAN):
            if target == BREAK:
                continue
            for plan in SESSIONS:
                day = self.first_monday + timedelta(weeks=week, days=plan.weekday)
                # A few sessions are missed, as in a real log, but not in the first or the last two weeks.
                missed = self.random.random() < 0.07 and 0 < week < len(PLAN) - 2
                if day > self.end or missed:
                    continue
                workout_id = demo_id("workout", day)
                body_mass = self.body_mass(day)
                entries = self.entries(
                    session_slots(plan, week),
                    workout_id,
                    lambda slot, week=week, mass=body_mass: self.sets(slot, week, mass),
                )
                if self.random.random() < 0.08:
                    entries[1]["discomfort"] = self.random.choice((1, 2))
                result.append(
                    {
                        "id": workout_id,
                        "title": f"Synthetic · {plan.title}{' (deload)' if target is None else ''}",
                        "performed_on": day,
                        "status": "completed",
                        "notes": LABEL,
                        "readiness": self.readiness(),
                        "exercises": entries,
                    }
                )
        result.append(self.next_draft(result))
        return result

    def next_draft(self, completed: list[dict]) -> dict:
        """The next planned session as a draft. Planned sets repeat that session's last loads."""
        day = self.end + timedelta(days=1)
        while not any(plan.weekday == day.weekday() for plan in SESSIONS):
            day += timedelta(days=1)
        plan = next(item for item in SESSIONS if item.weekday == day.weekday())
        week = min((day - self.first_monday).days // 7, len(PLAN) - 1)
        source = next(
            item for item in reversed(completed) if item["performed_on"].weekday() == plan.weekday
        )
        latest = {
            entry["exercise"]: max(
                (item["weight_kg"] for item in entry["sets"] if item["weight_kg"]), default=None
            )
            for entry in source["exercises"]
        }
        workout_id = demo_id("workout", day)

        def planned(slot: Slot) -> list[dict]:
            weight = latest[LIFTS[slot.lift].exercise]
            return [
                {
                    "set_type": "working",
                    "status": "planned",
                    "weight_kg": weight,
                    "repetitions": slot.repetitions,
                }
                for _ in range(slot.sets)
            ]

        return {
            "id": workout_id,
            "title": f"Synthetic · {plan.title}",
            "performed_on": day,
            "status": "draft",
            "notes": LABEL,
            "exercises": self.entries(session_slots(plan, week), workout_id, planned),
        }


def demo_goals(end: date) -> list[dict]:
    result = []
    for index, goal in enumerate(GOALS):
        lift = LIFTS[goal.lift]
        result.append(
            {
                "id": demo_id("goal", index),
                "exercise": lift.exercise,
                "device": lift.device,
                "loading_convention": lift.convention,
                "execution": lift.execution,
                "goal_type": goal.goal_type,
                "target_load_kg": goal.load,
                "target_repetitions": goal.repetitions,
                "deadline": end + timedelta(days=goal.days),
                "priority": goal.priority,
                "planned_sessions_per_week": goal.sessions_per_week,
                "status": goal.status,
                "notes": LABEL,
            }
        )
    return result


def demo_cardio(end: date) -> list[dict]:
    """A swim on Sundays, some runs and one ride over the last 11 weeks, a little better each time.

    It has no part in the random numbers of the strength history, which stays the same.
    """
    sunday = end - timedelta(days=(end.weekday() + 1) % 7)
    entries = []
    for back in range(10, -1, -1):
        day, done = sunday - timedelta(weeks=back), 10 - back
        if back != 4:
            metres = 800 + 50 * (done // 2)
            seconds = 30 * round(metres / 100 * (150 - done) / 30)
            entries.append(("pool", day, seconds, metres))
        if back % 3 == 0:
            entries.append(("run", day - timedelta(days=1), 60 * (31 - done // 3), 5000))
        if back in (7, 2):
            entries.append(("treadmill", day - timedelta(days=2), 900, None if back == 7 else 2400))
        if back == 5:
            entries.append(("bike", day - timedelta(days=1), 5400, 32000))
    # On the day of the last workout, so that the present week has one.
    entries.append(("treadmill", end - timedelta(days=1), 720, 2000))
    return [
        {
            "performed_on": day,
            "kind": kind,
            "duration_s": seconds,
            "distance_m": metres,
            "notes": LABEL,
        }
        for kind, day, seconds, metres in entries
    ]


def demo_history(*, end: date = DEFAULT_END, seed: int = DEFAULT_SEED) -> DemoHistory:
    generator = HistoryGenerator(end=end, seed=seed)
    return DemoHistory(
        measurements=generator.measurements(),
        workouts=generator.workouts(),
        goals=demo_goals(end),
        cardio=demo_cardio(end),
    )


def save_history(session: Session, history: DemoHistory, *, user_id: str) -> None:
    devices = {}
    for key, device in DEVICES.items():
        payload = EquipmentInput(
            name=device.name,
            gym_name=GYM,
            equipment_type=device.equipment_type,
            loading_convention=device.convention,
            execution="bilateral",
            load_increment_kg=device.increment,
        )
        instance = create_equipment(
            session, payload, user_id=user_id, equipment_id=demo_id("equipment", key)
        )
        devices[key] = instance.id
    exercises = {
        lift.exercise: find_exact_exercise(session, lift.exercise).id for lift in LIFTS.values()
    }
    for item in history.measurements:
        payload = BodyMeasurementInput.model_validate(item)
        measurement = BodyMeasurement(
            id=demo_id("measurement", payload.measured_on), user_id=user_id
        )
        apply_measurement(session, measurement, payload)
        session.add(measurement)
        session.flush()
    for item in history.workouts:
        entries = [
            {
                **{key: value for key, value in entry.items() if key not in {"exercise", "device"}},
                "exercise_id": exercises[entry["exercise"]],
                "equipment_id": devices.get(entry["device"]),
            }
            for entry in item["exercises"]
        ]
        payload = WorkoutInput.model_validate(
            {key: value for key, value in item.items() if key != "id"} | {"exercises": entries}
        )
        create_workout(
            session, payload, user_id=user_id, workout_id=item["id"], preserve_child_ids=True
        )
    for item in history.goals:
        fields = {key: value for key, value in item.items() if key not in {"id", "status"}}
        payload = GoalInput.model_validate(
            {key: value for key, value in fields.items() if key not in {"exercise", "device"}}
            | {
                "exercise_id": exercises[item["exercise"]],
                "equipment_id": devices.get(item["device"]),
            }
        )
        goal = Goal(id=item["id"], user_id=user_id)
        apply_goal(goal, payload, checked_group(session, payload, user_id=user_id))
        goal.status = item["status"]
        session.add(goal)
        session.flush()

    for item in history.cardio:
        payload = CardioInput.model_validate(item)
        identity = demo_id("cardio", payload.kind, payload.performed_on)
        session.add(CardioEntry(id=identity, user_id=user_id, **payload.model_dump()))


def is_demo_database(path: Path) -> bool:
    """True when every workout, measurement and cardio entry carries the demo label."""
    engine = make_engine(Settings(database_url=f"sqlite:///{path.as_posix()}"))
    try:
        with Session(engine) as session:
            notes = {
                *session.scalars(select(Workout.notes)),
                *session.scalars(select(BodyMeasurement.notes)),
            }
            # A demo of an earlier version has no such table.
            if inspect(engine).has_table(CardioEntry.__tablename__):
                notes |= {*session.scalars(select(CardioEntry.notes))}
    except DatabaseError:
        return False
    finally:
        engine.dispose()
    return notes == {LABEL}


def check_target(path: Path, *, replace: bool) -> None:
    configured = path == Path(database_url(Settings()).database or "").resolve()
    if configured and not (path.exists() and is_demo_database(path)):
        raise SystemExit(f"{path} is your configured AST database. Choose another --output.")
    if not path.exists():
        return
    if not replace:
        raise SystemExit(f"{path} already exists. Use --replace to create the demo again.")
    if not is_demo_database(path):
        raise SystemExit(
            f"{path} holds data that this script did not create. Nothing was changed. "
            "Choose another --output, or delete the file yourself."
        )


def create_demo_database(
    path: Path, *, end: date = DEFAULT_END, seed: int = DEFAULT_SEED, replace: bool = False
) -> DemoHistory:
    path = path.resolve()
    check_target(path, replace=replace)
    history = demo_history(end=end, seed=seed)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Build next to the target, so an interrupted run never leaves a partial demo in its place.
    partial = path.with_name(f"{path.stem}.partial{path.suffix}")
    partial.unlink(missing_ok=True)
    settings = Settings(database_url=f"sqlite:///{partial.as_posix()}")
    migration = Config(str(ROOT_DIR / "alembic.ini"))
    migration.attributes["settings"] = settings
    command.upgrade(migration, "head")
    engine = make_engine(settings)
    try:
        with Session(engine) as session, session.begin():
            seed_catalog(session)
            save_history(session, history, user_id=current_user_id())
    finally:
        engine.dispose()
    try:
        os.replace(partial, path)
    except PermissionError as error:
        partial.unlink()
        raise SystemExit(f"{path} is in use. Stop the API that has it open and retry.") from error
    return history


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a database with synthetic demo data.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="SQLite file to create")
    parser.add_argument("--end-date", type=date.fromisoformat, default=DEFAULT_END)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--replace", action="store_true", help="replace an earlier demo database")
    options = parser.parse_args()
    history = create_demo_database(
        options.output, end=options.end_date, seed=options.seed, replace=options.replace
    )
    print(
        f"Created {options.output.resolve()} with {len(history.workouts)} synthetic workouts, "
        f"{len(history.measurements)} body measurements, {len(history.goals)} goals and "
        f"{len(history.cardio)} cardio entries up to {options.end_date}."
    )


if __name__ == "__main__":
    main()
