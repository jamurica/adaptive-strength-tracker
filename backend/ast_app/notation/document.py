"""Structure of a pasted notebook: workouts, exercises, supersets and the text of their sets.

A date line (``DD.MM``, ``DD.MM.`` or ``DD.MM.YYYY``, optionally followed by a gym name) starts a
workout. A line that continues with a set after the number (``12.5 x 10``) is a line of sets, not
a date. A line holding only a four-digit year sets the year for the dates after it. Every other
line is a readiness line (``ast_app.notation.readiness``), an exercise line (a name and sets), a name
line (a name alone, whose sets follow), a line of sets (continuing the exercise named above it) or a
superset brace. A readiness line belongs to its workout and leaves the exercise above it open. A
line that names a kind of cardio with a time or a distance is no exercise:
``ast_app.notation.cardio`` reads it, and it stands beside the workouts. The sets themselves are read
later by :func:`ast_app.notation.sets.parse_sets`, because their meaning depends on the loading
convention, which the user chooses in the import preview.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date

from ast_app.domain import CardioKind, LoadingConvention
from ast_app.notation.cardio import CardioLine, has_sets, names_kind, read_cardio
from ast_app.notation.issues import READINESS_ISSUES, Issue, IssueCode
from ast_app.notation.readiness import (
    Readiness,
    is_readiness_line,
    names_readiness,
    read_readiness,
)
from ast_app.notation.sets import TIMES, SetParse, parse_sets

NAME_MAX_LENGTH = 120  # The API's limit for an original exercise name.
DEFAULT_TITLE = "Notebook workout"

DATE_LINE = re.compile(
    r"^(?P<day>\d{1,2})\.(?P<month>\d{1,2})(?:\.(?P<year>\d{4})|\.)?(?:\s+(?P<rest>.*))?$"
)
YEAR_LINE = re.compile(r"^(?P<year>\d{4})$")
SUPERSET_OPEN = re.compile(
    r"^super\s*(?:set|seria)\b\s*:?\s*(?P<brace>\{)?(?P<rest>.*)$", re.IGNORECASE
)
SET_START = re.compile(rf"^(?:\+\s*\d|\d|[{TIMES}]\s*\d)")
SET_TOKEN = re.compile(rf"(?:(?<=\s)|^)(?:\+\s*\d|\d|[{TIMES}]\s*\d)")
HAS_SET = re.compile(rf"\d\s*[{TIMES}]\s*\d|[{TIMES}]\s*\d|\+\s*\d")
SETS_IN_TEXT = re.compile(rf"\d\s*[{TIMES}]\s*\d")
PARENTHESIZED = re.compile(r"\([^()]*\)")
LETTER = re.compile(r"[^\W\d_]")
# A time or a distance, as in cardio: "600m", "25 min", "1.2 km".
CARDIO_UNIT = re.compile(r"\d\s*(?:km|min|sek|m|s|h)\b", re.IGNORECASE)
# "12.5 km" is a distance and not 12 May, but a gym can be called "KM Gym".
VALUE_UNIT = re.compile(r"(?:km|min|godz|h)\b\.?\s*(?P<more>.*)$", re.IGNORECASE)
# Words that describe how an exercise was done. They stay in the logged name but do not take
# part in matching it to the catalog. A drop set changes the type of its later sets, and "do
# odciny" (to failure) makes every set RIR 0 with muscular failure.
DROP_SET = re.compile(r"\bdrop[\s-]?set\b", re.IGNORECASE)
TO_FAILURE = re.compile(r"\bdo\s+odciny\b", re.IGNORECASE)
NAME_MODIFIERS = (DROP_SET, TO_FAILURE)


@dataclass(frozen=True)
class Segment:
    """Set text from one notebook line: its 1-based line and 0-based column."""

    line: int
    column: int
    text: str


@dataclass
class NotebookExercise:
    line: int
    name: str
    match_name: str
    drop_set: bool
    superset: int | None
    to_failure: bool = False
    segments: list[Segment] = field(default_factory=list)
    # A refused name keeps the lines of sets below it from being reported again.
    refused: bool = False
    # Its lines as written, for a line that turns out to be cardio.
    written: list[str] = field(default_factory=list)

    @property
    def set_text(self) -> str:
        return "\n".join(segment.text for segment in self.segments)


@dataclass
class NotebookWorkout:
    line: int
    performed_on: date | None
    gym: str | None
    exercises: list[NotebookExercise] = field(default_factory=list)
    readiness: Readiness = field(default_factory=Readiness)
    # The readiness fields written so far, also those whose value could not be read.
    readiness_written: set[str] = field(default_factory=set)

    @property
    def default_title(self) -> str:
        if self.gym:
            return self.gym
        if self.performed_on is None:
            return DEFAULT_TITLE
        return f"{DEFAULT_TITLE} {self.performed_on:%d.%m.%Y}"


@dataclass(frozen=True)
class NotebookCardio:
    """A cardio line of a day. ``day_line`` is the date line above it."""

    line: int
    day_line: int
    performed_on: date | None
    text: str
    read: CardioLine


@dataclass
class NotebookDocument:
    workouts: list[NotebookWorkout]
    issues: list[Issue]
    cardio: list[NotebookCardio] = field(default_factory=list)


def match_name(name: str) -> str:
    """The name without modifier words, as matched against the catalog."""
    for modifier in NAME_MODIFIERS:
        name = modifier.sub(" ", name)
    return " ".join(name.split())


def date_line(line: str) -> re.Match[str] | None:
    """The date of a date line, or None. "12.5 x 10" is a weight with its sets, not 12 May.

    Nor is "12.5 km bike 30 min" a date, or "1.2 km 5:20 min" below the name of a treadmill.
    """
    dated = DATE_LINE.match(line)
    if dated is None:
        return None
    rest = dated.group("rest") or ""
    if SET_START.match(rest) or rest.startswith((",", ";")):
        return None
    unit = VALUE_UNIT.match(rest)
    if unit is not None:
        more = unit.group("more")
        if not more or not LETTER.match(more) or CARDIO_UNIT.search(more) or names_kind(more):
            return None
    return dated


def is_cardio(set_text: str) -> bool:
    """Text with no sets but words, or with a time or distance and no "<digit> x <digit>"."""
    outside = outside_parentheses(set_text)
    if not HAS_SET.search(outside) and LETTER.search(outside):
        return True
    return CARDIO_UNIT.search(outside) is not None and SETS_IN_TEXT.search(outside) is None


def cardio_line(text: str, *, without_sets: bool) -> CardioLine | None:
    """The cardio of a line that would be no strength entry, or None.

    ``without_sets`` says that the line has no sets in any case. Another one is cardio only when it
    names a kind for certain and has a unit, which no line of sets has: "Rowerek 3x20" stays sets.
    So does "Bench 80x8, bike 10 min", with an error as before. As cardio it would lose its set.
    """
    read = read_cardio(text)
    if read is None or without_sets:
        return read
    outside = outside_parentheses(text)
    if read.kind == CardioKind.OTHER or has_sets(outside):
        return None
    clock = read.has_clock and SETS_IN_TEXT.search(outside) is None
    return read if read.has_units or clock else None


def outside_parentheses(text: str) -> str:
    previous = None
    while previous != text:
        previous, text = text, PARENTHESIZED.sub(" ", text)
    return text


def split_name(line: str) -> tuple[str, str, int]:
    """Name, set text and the column where the set text starts."""
    colon = line.find(":")
    if colon > 0 and LETTER.search(line[:colon]) and "(" not in line[:colon]:
        rest = line[colon + 1 :]
        return line[:colon].strip(), rest.strip(), colon + 1 + len(rest) - len(rest.lstrip())
    match = SET_TOKEN.search(line)
    if match is None:
        return line.strip(), "", len(line)
    name = line[: match.start()].rstrip().rstrip(":-–—").rstrip()
    return name, line[match.start() :].rstrip(), match.start()


class Reader:
    def __init__(self, year: int, today: date) -> None:
        self.year = year
        self.today = today
        self.workouts: list[NotebookWorkout] = []
        self.issues: list[Issue] = []
        self.cardio: list[NotebookCardio] = []
        self.exercise: NotebookExercise | None = None
        self.superset: int | None = None
        self.superset_line: int | None = None
        self.awaiting_brace: int | None = None
        self.supersets_in_workout = 0
        self.previous_date: date | None = None

    def issue(self, code: IssueCode, line: int, text: str, column: int = 0) -> None:
        self.issues.append(
            Issue(code, column, column + len(text), text, line=line, column=column + 1)
        )

    @property
    def workout(self) -> NotebookWorkout | None:
        return self.workouts[-1] if self.workouts else None

    def close_exercise(self) -> None:
        exercise, self.exercise = self.exercise, None
        if exercise is None or exercise.refused or self.workout is None:
            return
        written = " ".join(exercise.written)
        if not exercise.segments:
            # "Bieg ~5 km" has no number that begins a set.
            alone = cardio_line(written, without_sets=False)
            if alone is not None:
                self.add_cardio(exercise.line, written, alone)
                return
            self.issue(IssueCode.NAME_WITHOUT_SETS, exercise.line, exercise.name)
            return
        without_sets = is_cardio(exercise.set_text)
        cardio = cardio_line(written, without_sets=without_sets)
        if cardio is not None:
            self.add_cardio(exercise.line, written, cardio)
            return
        if without_sets:
            text = f"{exercise.name} {exercise.set_text}"
            self.issue(IssueCode.LINE_WITHOUT_SETS, exercise.line, text)
            return
        self.workout.exercises.append(exercise)

    def add_cardio(self, line: int, text: str, read: CardioLine) -> None:
        workout = self.workout
        assert workout is not None
        self.cardio.append(NotebookCardio(line, workout.line, workout.performed_on, text, read))

    def close_superset(self) -> None:
        if self.superset is not None:
            self.issue(IssueCode.UNCLOSED_SUPERSET, self.superset_line or 0, "{")
        self.superset = None
        self.superset_line = None

    def close_workout(self) -> None:
        self.close_exercise()
        self.close_superset()
        workout = self.workout
        if workout is not None and not workout.exercises:
            # Nothing of a skipped day is imported, so its readiness must not block the others.
            self.issues = [
                issue
                for issue in self.issues
                if issue.code not in READINESS_ISSUES or (issue.line or 0) < workout.line
            ]
            if not self.cardio or self.cardio[-1].day_line != workout.line:
                code = IssueCode.WORKOUT_WITHOUT_EXERCISES
                self.issue(code, workout.line, workout_label(workout))
            elif workout.readiness_written:
                self.issue(IssueCode.READINESS_OF_CARDIO, workout.line, workout_label(workout))
            self.workouts.pop()

    def read(self, text: str) -> NotebookDocument:
        lines = text.splitlines()
        for number, raw in enumerate(lines, start=1):
            line = raw.strip()
            indent = len(raw) - len(raw.lstrip())
            if not line:
                continue
            if self.awaiting_brace is not None and is_readiness_line(line):
                self.read_readiness_line(number, line, indent)
                continue
            if self.awaiting_brace is not None:
                opener, self.awaiting_brace = self.awaiting_brace, None
                if line.startswith("{"):
                    self.open_superset(opener)
                    line = line[1:].strip()
                    if not line:
                        continue
                    indent = raw.index(line)
                else:
                    self.issue(IssueCode.SUPERSET_WITHOUT_BRACE, opener, "Superset")
            self.read_line(number, line, indent)
        if self.awaiting_brace is not None:
            self.issue(IssueCode.SUPERSET_WITHOUT_BRACE, self.awaiting_brace, "Superset")
        self.close_workout()
        return NotebookDocument(self.workouts, self.issues, self.cardio)

    def open_superset(self, line: int) -> None:
        self.close_exercise()
        if self.superset is not None:
            self.issue(IssueCode.NESTED_SUPERSET, line, "{")
            return
        self.supersets_in_workout += 1
        self.superset = self.supersets_in_workout
        self.superset_line = line

    def read_line(self, number: int, line: str, indent: int) -> None:
        if YEAR_LINE.match(line):
            self.year = int(line)
            return
        dated = date_line(line)
        if dated is not None:
            self.start_workout(number, line, dated)
            return
        opener = SUPERSET_OPEN.match(line)
        if opener is not None and (opener.group("brace") or not opener.group("rest").strip()):
            if self.workout is None:
                self.issue(IssueCode.EXERCISE_BEFORE_DATE, number, line, indent)
                return
            if opener.group("brace") is None:
                self.close_exercise()
                if self.superset is not None:
                    self.issue(IssueCode.NESTED_SUPERSET, number, line, indent)
                else:
                    self.awaiting_brace = number
                return
            self.open_superset(number)
            rest = opener.group("rest").strip()
            if rest:
                self.read_line(number, rest, indent + line.index(rest))
            return
        if line.startswith("{"):
            code = IssueCode.NESTED_SUPERSET if self.superset else IssueCode.STRAY_BRACE
            rest = line[1:].lstrip()
            if not rest:
                self.close_exercise()
                self.issue(code, number, line, indent)
                return
            # "{70x5" outside a superset: report the brace and read the rest of the line.
            self.issue(code, number, "{", indent)
            indent += len(line) - len(rest)
            line = rest
        closes = line.endswith("}")
        if closes:
            line = line[:-1].rstrip()
            if self.superset is None:
                self.issue(IssueCode.STRAY_BRACE, number, "}", indent + len(line))
                closes = False
        if line:
            self.read_entry(number, line, indent)
        if closes:
            self.close_exercise()
            self.superset = None
            self.superset_line = None

    def start_workout(self, number: int, line: str, dated: re.Match[str]) -> None:
        self.close_workout()
        gym = (dated.group("rest") or "").strip() or None
        if gym is not None and SETS_IN_TEXT.search(gym):
            self.issue(IssueCode.DATE_LINE_WITH_SETS, number, line)
            gym = None
        elif gym is not None and names_readiness(gym):
            self.issue(IssueCode.DATE_LINE_WITH_READINESS, number, line)
            gym = None
        explicit = dated.group("year")
        year = int(explicit) if explicit else self.year
        day, month = int(dated.group("day")), int(dated.group("month"))
        performed_on: date | None = None
        if calendar_day(month, day):
            previous = self.previous_date
            if (
                not explicit
                and previous is not None
                and previous.year == year
                and (month, day) < (previous.month, previous.day)
            ):
                year += 1
                self.issue(IssueCode.YEAR_ROLLOVER, number, line)
            self.year = year
            try:
                performed_on = date(year, month, day)
            except ValueError:  # 29.02 outside a leap year, or a year outside the calendar.
                performed_on = None
        if performed_on is None:
            self.issue(IssueCode.INVALID_DATE, number, line)
        else:
            self.previous_date = performed_on
            if performed_on > self.today:
                self.issue(IssueCode.FUTURE_DATE, number, line)
        self.supersets_in_workout = 0
        self.workouts.append(NotebookWorkout(number, performed_on, gym))
        # "12.05 Basen 600m 25 min": the day of a workout keeps this text as its gym, as before.
        cardio = cardio_line(gym, without_sets=False) if gym else None
        if gym and cardio is not None:
            self.add_cardio(number, gym, cardio)

    def read_readiness_line(self, number: int, line: str, indent: int) -> None:
        workout = self.workout
        if workout is None:
            self.issue(IssueCode.READINESS_BEFORE_DATE, number, line, indent)
            return
        for part in read_readiness(line):
            problem = part.problem
            if part.field is not None:
                if part.field in workout.readiness_written:
                    problem = IssueCode.REPEATED_READINESS
                workout.readiness_written.add(part.field)
            if problem is not None:
                self.issue(problem, number, part.text, indent + part.column)
            elif part.field is not None:
                setattr(workout.readiness, part.field, part.value)

    def read_entry(self, number: int, line: str, indent: int) -> None:
        if is_readiness_line(line):
            self.read_readiness_line(number, line, indent)
            return
        if self.workout is None:
            self.issue(IssueCode.EXERCISE_BEFORE_DATE, number, line, indent)
            return
        if SET_START.match(line):
            # "5 km bieg 25 min" names its kind after the number, so it continues nothing.
            cardio = cardio_line(line, without_sets=False)
            if cardio is not None and SETS_IN_TEXT.search(outside_parentheses(line)) is None:
                self.close_exercise()
                self.add_cardio(number, line, cardio)
            elif self.exercise is None:
                self.issue(IssueCode.SETS_WITHOUT_EXERCISE, number, line, indent)
            else:
                self.exercise.segments.append(Segment(number, indent, line))
                self.exercise.written.append(line)
            return
        self.close_exercise()
        name, sets, column = split_name(line)
        self.exercise = NotebookExercise(
            line=number,
            name=name,
            match_name=match_name(name),
            drop_set=DROP_SET.search(name) is not None,
            superset=self.superset,
            to_failure=TO_FAILURE.search(name) is not None,
            written=[line],
        )
        if len(name) > NAME_MAX_LENGTH:
            self.issue(IssueCode.NAME_TOO_LONG, number, name, indent)
            self.exercise.refused = True
            return
        if SETS_IN_TEXT.search(name):
            # "Bench-80x8": the sets are glued to the name and would be lost.
            self.issue(IssueCode.SETS_IN_NAME, number, name, indent)
            self.exercise.refused = True
            return
        if sets:
            self.exercise.segments.append(Segment(number, indent + column, sets))


def calendar_day(month: int, day: int) -> bool:
    """Whether the day exists in some year (leap year 2000 allows 29.02)."""
    try:
        date(2000, month, day)
    except ValueError:
        return False
    return True


def workout_label(workout: NotebookWorkout) -> str:
    when = workout.performed_on.isoformat() if workout.performed_on else "invalid date"
    return f"{when} · {workout.gym}" if workout.gym else when


def parse_notebook(text: str, *, year: int, today: date) -> NotebookDocument:
    """Read the structure of a pasted notebook. Dates without a year take ``year``."""
    return Reader(year, today).read(text)


def exercise_sets(exercise: NotebookExercise, convention: LoadingConvention) -> SetParse:
    """The exercise's sets under a convention, with issue positions on notebook lines."""
    parsed = parse_sets(
        exercise.set_text,
        convention,
        drop_set=exercise.drop_set,
        to_failure=exercise.to_failure,
    )
    starts: list[int] = []
    offset = 0
    for segment in exercise.segments:
        starts.append(offset)
        offset += len(segment.text) + 1
    issues = []
    for issue in parsed.issues:
        index = max(i for i, start in enumerate(starts) if start <= issue.start)
        segment = exercise.segments[index]
        column = segment.column + issue.start - starts[index]
        issues.append(
            Issue(
                issue.code,
                issue.start,
                issue.end,
                issue.token,
                line=segment.line,
                column=column + 1,
            )
        )
    return SetParse(parsed.sets, tuple(issues))


def superset_notes(
    exercises: list[NotebookExercise], name_of: Callable[[NotebookExercise], str]
) -> list[str | None]:
    """The exercise note of each superset member, naming the other members in order."""
    notes: list[str | None] = []
    for exercise in exercises:
        if exercise.superset is None:
            notes.append(None)
            continue
        others = [
            name_of(other)
            for other in exercises
            if other.superset == exercise.superset and other is not exercise
        ]
        label = f"Superset {exercise.superset}"
        notes.append(f"{label} with {', '.join(others)}" if others else label)
    return notes
