"""The answer to a chosen query, worked out by AST itself and written by the program.

Every number comes from the function behind a page of AST, and nothing is written to the database.
"""

from collections import Counter
from dataclasses import dataclass, field
from datetime import date

from ast_app.analytics import analyze, compare_periods, session_bests
from ast_app.analytics.months import weeks_with
from ast_app.analytics.muscle_map import DEFAULT_MUSCLE_MAP_CONFIG
from ast_app.analytics.observations import NO_BODY_MASS
from ast_app.analytics.periods import Period
from ast_app.analytics.volume import counted_in_range
from ast_app.body import list_measurement_entities
from ast_app.cardio import owner_entries, totals
from ast_app.config import Settings
from ast_app.domain import MuscleRole, PlanMuscle
from ast_app.goals import list_goals
from ast_app.models import Exercise
from ast_app.month_summary import CONFIG, logged_workouts
from ast_app.observation_store import (
    equipment_names,
    exercise_names,
    load_body_mass,
    load_muscle_assignments,
    load_muscles,
    load_observations,
)
from ast_app.planning.own_plan import MUSCLE_REGIONS
from ast_app.strength import record_read, strength_model
from sqlalchemy import select
from sqlalchemy.orm import Session

from ask_data.outcome import Asked, Query, Refusal

EXAMPLES = "how an exercise or a muscle is going, records, how much you trained, two periods, cardio, body measurements, goals, or when you did something last"
REFUSALS = {
    Refusal.UNCLEAR: "I am not sure what you mean, so I show no numbers.",
    Refusal.OUT_OF_SCOPE: "AST has no answer to this.",
    Refusal.ADVICE: "This page only shows what is in your log. It gives no advice and no forecast.",
    Refusal.CHANGE: "This page only reads. It changes nothing in your log.",
}
CARDIO_NAMES = {
    "pool": "Pool",
    "run": "Run",
    "treadmill": "Treadmill",
    "bike": "Bike",
    "elliptical": "Elliptical",
    "other": "Other",
}


@dataclass
class Answer:
    lines: list[str]
    link: str | None = None
    # The numbers themselves, for the comparison with the pages.
    facts: dict = field(default_factory=dict)

    @property
    def text(self) -> str:
        return "\n".join(self.lines)


def number(value: float) -> str:
    return f"{value:.2f}".rstrip("0").rstrip(".")


def day(value: date) -> str:
    return f"{value:%b} {value.day}, {value.year}"


def count(value: int, thing: str) -> str:
    return f"{value} {thing}{'' if value == 1 else 's'}"


class Answers:
    def __init__(self, session: Session, settings: Settings, user_id: str, today: date):
        self.session, self.settings, self.user_id, self.today = session, settings, user_id, today
        self.model = strength_model(settings)

    def answer(self, asked: Asked) -> Answer:
        if asked.refuse:
            return Answer([REFUSALS[asked.refuse], f"You can ask about {EXAMPLES}."])
        return getattr(self, asked.query.name.lower())(asked)

    def period(self, asked: Asked) -> Period:
        """The days of the question, or the whole log."""
        if asked.period:
            return Period(*asked.period)
        workouts = logged_workouts(self.session, user_id=self.user_id, until=self.today)
        return Period(workouts[0].performed_on if workouts else self.today, self.today)

    def title(self, asked: Asked, name: str) -> str:
        if asked.period is None:
            return f"{name}, the whole log"
        first, last = asked.period
        return f"{name}, {day(first)}" + (f" to {day(last)}" if first != last else "")

    def observations(self, until: date, **more: object) -> list:
        return load_observations(self.session, user_id=self.user_id, as_of=until, **more)

    def body_mass(self) -> object:
        return load_body_mass(self.session, self.model.body_mass_max_age_days, user_id=self.user_id)

    def exercise_id(self, name: str) -> str:
        return self.session.scalars(
            select(Exercise.id).where(Exercise.canonical_name == name)
        ).one()

    def training_of(self, period: Period) -> dict:
        days = [
            item.performed_on
            for item in logged_workouts(self.session, user_id=self.user_id, until=period.end)
        ]
        counted, _excluded = counted_in_range(
            self.observations(period.end),
            start=period.start,
            end=period.end,
            body_mass=NO_BODY_MASS,
        )
        return {
            "workouts": sum(period.start <= item <= period.end for item in days),
            "weeks": weeks_with(days, period),
            "sets": len(counted),
        }

    def training(self, asked: Asked) -> Answer:
        found = self.training_of(self.period(asked))
        return Answer(
            [
                self.title(asked, "Training"),
                f"{count(found['workouts'], 'workout')} in {count(found['weeks'], 'week')}, {count(found['sets'], 'counted set')}.",
            ],
            "#/history",
            found,
        )

    def compare(self, asked: Asked) -> Answer:
        lines, facts = ["Two periods"], []
        for first, last in (asked.period, asked.other_period):
            found = self.training_of(Period(first, last))
            facts.append(found)
            lines.append(
                f"{day(first)} to {day(last)}: {count(found['workouts'], 'workout')}, {count(found['sets'], 'counted set')}."
            )
        return Answer(lines, "#/analytics/compare", {"later": facts[0], "earlier": facts[1]})

    def group_name(self, key: object, equipment: dict[str, str]) -> str:
        return equipment.get(key.equipment_id, "no equipment")

    def progress(self, asked: Asked) -> Answer:
        exercise, period = self.exercise_id(asked.exercise), self.period(asked)
        history = session_bests(
            self.observations(period.end, exercise_id=exercise),
            as_of=period.end,
            start=period.start,
            body_mass=self.body_mass(),
            config=self.model,
        )
        groups = [group for group in history.groups if group.sessions]
        names = equipment_names(
            self.session, (group.key.equipment_id for group in groups), user_id=self.user_id
        )
        lines, facts = [self.title(asked, asked.exercise)], []
        for group in groups:
            sessions = sorted(group.sessions, key=lambda item: item.performed_on)
            line = f"{self.group_name(group.key, names)}: {count(len(sessions), 'workout')}"
            fact: dict = {"workouts": len(sessions)}
            loads = [item.best_load for item in sessions if item.best_load]
            if loads:
                top = max(loads, key=lambda item: item.value)
                fact["heaviest"] = float(top.value)
                line += f", heaviest load {number(float(top.value))} kg on {day(top.performed_on)}"
            estimates = [item.best_raw_e1rm for item in sessions if item.best_raw_e1rm]
            if len(estimates) > 1:
                first, last = estimates[0], estimates[-1]
                fact["estimates"] = [round(float(first.value), 2), round(float(last.value), 2)]
                line += (
                    f"; estimated 1RM {number(float(first.value))} kg on {day(first.performed_on)}"
                    f" and {number(float(last.value))} kg on {day(last.performed_on)}"
                )
            lines.append(line + ".")
            facts.append(fact)
        if not groups:
            lines.append("Nothing is logged.")
        return Answer(lines, f"#/exercises/{exercise}/progress", {"groups": facts})

    def records(self, asked: Asked) -> Answer:
        exercise = self.exercise_id(asked.exercise)
        analysis = analyze(
            self.observations(self.today, exercise_id=exercise),
            as_of=self.today,
            body_mass=self.body_mass(),
            config=self.model,
        )
        names = equipment_names(
            self.session,
            (group.key.equipment_id for group in analysis.groups),
            user_id=self.user_id,
        )
        lines, facts = [f"{asked.exercise}, records"], []
        for group in analysis.groups:
            found = {}
            for record in map(record_read, group.records):
                if record.metric == "weight":
                    found["heaviest load"] = (record, "kg")
                elif record.metric == "raw_e1rm":
                    found["estimated 1RM"] = (record, "kg")
                elif record.metric == "reps_at_weight" and record.at_weight_kg is None:
                    found["most repetitions"] = (record, "reps")
            if not found:
                continue
            parts = [
                f"{name} {number(record.value)} {unit} on {day(record.performed_on)}"
                for name, (record, unit) in found.items()
            ]
            lines.append(f"{self.group_name(group.key, names)}: {', '.join(parts)}.")
            facts.append({name: record.value for name, (record, _unit) in found.items()})
        if not facts:
            lines.append("Nothing is logged.")
        return Answer(lines, f"#/exercises/{exercise}/records", {"groups": facts})

    def new_records(self, asked: Asked) -> Answer:
        period = self.period(asked)
        analysis = analyze(
            self.observations(period.end),
            as_of=period.end,
            body_mass=self.body_mass(),
            config=self.model,
        )
        names = exercise_names(self.session, (group.key.exercise_id for group in analysis.groups))
        found = []
        for group in analysis.groups:
            records = [
                record_read(record)
                for record in group.records
                if record.beats_earlier and period.start <= record.performed_on <= period.end
            ]
            measured = [record for record in records if record.kind == "measured"]
            if measured:
                heaviest = next((record for record in measured if record.metric == "weight"), None)
                found.append((names[group.key.exercise_id], heaviest))
        found.sort(key=lambda item: item[0])
        lines = [
            self.title(asked, "New records"),
            f"{count(len(found), 'exercise')} with a measured record.",
        ]
        for name, heaviest in found:
            if heaviest:
                lines.append(
                    f"{name}: heaviest load {number(heaviest.value)} kg, before {number(heaviest.previous.value)} kg."
                )
            else:
                lines.append(f"{name}: more repetitions or volume.")
        return Answer(
            lines,
            f"#/history/month/{period.end:%Y-%m}",
            {name: heaviest.value if heaviest else None for name, heaviest in found},
        )

    def muscles_of(self, muscle: str) -> list[str]:
        regions = MUSCLE_REGIONS[PlanMuscle(muscle)]
        return [
            item
            for region in DEFAULT_MUSCLE_MAP_CONFIG.regions
            if region.slug in regions
            for item in region.muscles
        ]

    def direct(self, muscle: str) -> set[str]:
        """The exercises with one of the muscles as a main one."""
        wanted = set(self.muscles_of(muscle))
        return {
            exercise
            for exercise, shares in load_muscle_assignments(self.session).items()
            if any(share.muscle in wanted and share.role == MuscleRole.PRIMARY for share in shares)
        }

    def muscle(self, asked: Asked) -> Answer:
        period = self.period(asked)
        observations = self.observations(period.end)
        vocabulary = {item.slug: item.name for item in load_muscles(self.session)}
        before = Period(
            period.start.replace(year=period.start.year - 100),
            period.start.replace(year=period.start.year - 100),
        )
        comparison = compare_periods(
            observations,
            load_muscle_assignments(self.session),
            muscles=list(vocabulary),
            a=before,
            b=period,
            body_mass=NO_BODY_MASS,
            model=self.model,
            config=CONFIG,
        )
        wanted, direct = self.muscles_of(asked.muscle), self.direct(asked.muscle)
        counted, _excluded = counted_in_range(
            observations, start=period.start, end=period.end, body_mass=NO_BODY_MASS
        )
        mine = [item.observation for item in counted if item.observation.key.exercise_id in direct]
        workouts = {item.workout_id for item in mine}
        by_exercise = Counter(item.key.exercise_id for item in mine)
        names = exercise_names(self.session, by_exercise)
        rows = {
            vocabulary[item.muscle]: (float(round(item.b.weighted_sets, 2)), item.b.direct_sets)
            for item in comparison.muscles
            if item.muscle in wanted
        }
        lines = [
            self.title(asked, asked.muscle.replace("_", " ").capitalize()),
            f"{count(len(workouts), 'workout')} with it as a main muscle.",
            *(
                f"{name}: {number(weighted)} weighted sets ({direct_sets} direct)."
                for name, (weighted, direct_sets) in rows.items()
            ),
        ]
        if by_exercise:
            top = ", ".join(
                f"{names[key]} {count(sets, 'set')}" for key, sets in by_exercise.most_common(3)
            )
            lines.append(f"Most sets: {top}.")
        return Answer(lines, "#/analytics/volume", {"workouts": len(workouts), "muscles": rows})

    def last(self, asked: Asked) -> Answer:
        name, link = (
            asked.exercise or (asked.muscle or "").replace("_", " ") or "workout",
            "#/history",
        )
        if asked.cardio:
            name, link = CARDIO_NAMES[asked.cardio], "#/cardio"
            days = [
                item.performed_on
                for item in owner_entries(self.session, user_id=self.user_id)
                if item.kind == asked.cardio and item.performed_on <= self.today
            ]
        elif asked.exercise or asked.muscle:
            wanted = (
                {self.exercise_id(asked.exercise)} if asked.exercise else self.direct(asked.muscle)
            )
            counted, _excluded = counted_in_range(
                self.observations(self.today),
                start=date.min,
                end=self.today,
                body_mass=NO_BODY_MASS,
            )
            days = [
                item.observation.performed_on
                for item in counted
                if item.observation.key.exercise_id in wanted
            ]
        else:
            days = [
                item.performed_on
                for item in logged_workouts(self.session, user_id=self.user_id, until=self.today)
            ]
        if not days:
            return Answer([f"Last {name}", "Nothing is logged."], link, {"last": None})
        last = max(days)
        ago = (self.today - last).days
        when = "today" if ago == 0 else f"{count(ago, 'day')} ago"
        return Answer([f"Last {name}", f"{day(last)}, {when}."], link, {"last": last.isoformat()})

    def cardio(self, asked: Asked) -> Answer:
        first, last = asked.period or (date.min, self.today)
        entries = [
            item
            for item in owner_entries(self.session, user_id=self.user_id)
            if first <= item.performed_on <= last and asked.cardio in (None, item.kind)
        ]
        found = totals(entries)
        line = count(found.entries, "entry").replace("entrys", "entries")
        if found.duration_s:
            line += f", {found.duration_s // 3600} h {found.duration_s % 3600 // 60} min"
        if found.distance_m:
            line += f", {number(found.distance_m / 1000)} km"
        name = CARDIO_NAMES[asked.cardio] if asked.cardio else "Cardio"
        return Answer([self.title(asked, name), line + "."], "#/cardio", found.model_dump())

    def body(self, asked: Asked) -> Answer:
        column = "body_mass_kg" if asked.measurement == "body_mass" else f"{asked.measurement}_cm"
        unit = column.rsplit("_", 1)[1]
        first, last = asked.period or (date.min, self.today)
        rows = sorted(
            (item.measured_on, value)
            for item in list_measurement_entities(self.session, user_id=self.user_id)
            if first <= item.measured_on <= last and (value := getattr(item, column)) is not None
        )
        title = self.title(asked, asked.measurement.replace("_", " ").capitalize())
        if not rows:
            return Answer([title, "Nothing is measured."], "#/body", {"values": []})
        (start, before), (end, now) = rows[0], rows[-1]
        lines = [title, f"{number(now)} {unit} on {day(end)}."]
        if len(rows) > 1:
            lines.append(
                f"{number(before)} {unit} on {day(start)}, so {round(now - before, 2):+g} {unit}."
            )
        return Answer(lines, "#/body", {"values": [before, now]})

    def goals(self, asked: Asked) -> Answer:
        found = list_goals(self.session, self.settings, self.user_id, as_of=self.today)
        names = {str(item.id): item.group.exercise_name for item in found}
        lines, facts = ["Goals"], []
        for goal in found:
            name = names[str(goal.id)]
            if goal.status != "active" or asked.exercise not in (None, name):
                continue
            target = goal.target_repetitions if goal.unit == "reps" else goal.target_load_kg
            line = f"{name}: target {number(target)} {goal.unit}"
            if goal.unit == "kg":
                line += f" × {goal.target_repetitions}"
            best = goal.best.for_target
            if best is not None:
                load = f"{number(best.weight_kg)} kg × " if best.weight_kg else ""
                line += f", best so far {load}{best.repetitions} on {day(best.performed_on)}"
            lines.append(line + ".")
            facts.append(name)
        if not facts:
            lines.append("No active goal.")
        return Answer(lines, "#/goals", {"goals": facts})


HANDLED = {item.name.lower() for item in Query}
assert all(hasattr(Answers, name) for name in HANDLED)
