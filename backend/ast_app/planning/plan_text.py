"""An own training plan as text: reading it and writing it (docs/plans/own-plan.md, section 5).

    Plan: Three days
    Order: A, B, C

    A: Bench day
    Barbell Bench Press 4x5-8 target 100
    shoulders 3x10-15

A line is a name, then sets x repetitions, then loads after ``target`` or ``start``. A target can
have a date after ``by``. The first number is sets, unlike in the notes, where it is the load.
Nothing unclear is guessed: every problem names its line, and the rest of the text is read as usual.
The names of exercises are only cut out here; ``ast_app.own_plan_text`` looks them up.
"""

import re
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import StrEnum

from ast_app.domain import PlanMuscle, personal_name_key
from ast_app.planning.own_plan import (
    MAX_ITEMS,
    MAX_LOAD_KG,
    MAX_MODULES,
    MAX_PLACES,
    MAX_REPS,
    MAX_SETS,
    PlanLine,
    PlanModule,
)

NAME_LENGTH = 120

# The first word of each is the one that a plan is written with.
MUSCLE_WORDS: Mapping[PlanMuscle, tuple[str, ...]] = {
    PlanMuscle.CHEST: ("chest", "pecs", "klatka", "klatka piersiowa", "klata"),
    PlanMuscle.BACK: ("back", "plecy"),
    PlanMuscle.LATS: ("lats", "najszerszy", "najszerszy grzbietu", "najszersze"),
    PlanMuscle.UPPER_BACK: (
        "upper back",
        "middle back",
        "góra pleców",
        "górne plecy",
        "środek pleców",
    ),
    PlanMuscle.SHOULDERS: ("shoulders", "delts", "deltoids", "barki", "naramienne"),
    PlanMuscle.ARMS: ("arms", "ramiona", "ręce"),
    PlanMuscle.BICEPS: ("biceps", "bicepsy"),
    PlanMuscle.TRICEPS: ("triceps", "tricepsy"),
    PlanMuscle.FOREARMS: ("forearms", "przedramiona"),
    PlanMuscle.ABDOMINALS: ("abs", "abdominals", "core", "brzuch"),
    PlanMuscle.OBLIQUES: ("obliques", "skośne", "skośne brzucha"),
    PlanMuscle.LOWER_BACK: (
        "lower back",
        "dół pleców",
        "dolne plecy",
        "lędźwie",
        "prostowniki",
        "prostowniki grzbietu",
    ),
    PlanMuscle.TRAPS: ("traps", "traps and neck", "neck", "kaptury", "czworoboczne", "kark"),
    PlanMuscle.LEGS: ("legs", "nogi"),
    PlanMuscle.QUADRICEPS: ("quads", "quadriceps", "czworogłowe", "przód uda"),
    PlanMuscle.HAMSTRINGS: ("hamstrings", "dwugłowe uda", "tył uda"),
    PlanMuscle.GLUTES: ("glutes", "pośladki"),
    PlanMuscle.ADDUCTORS: ("adductors", "przywodziciele"),
    PlanMuscle.CALVES: ("calves", "łydki"),
}
MUSCLE_KEYS = {
    personal_name_key(word): muscle for muscle, words in MUSCLE_WORDS.items() for word in words
}


class PlanIssueCode(StrEnum):
    EMPTY = "empty"
    UNKNOWN_HEADING = "unknown_heading"
    REPEATED_HEADING = "repeated_heading"
    LINE_BEFORE_MODULE = "line_before_module"
    REPEATED_MODULE = "repeated_module"
    EMPTY_MODULE = "empty_module"
    TOO_MANY_MODULES = "too_many_modules"
    TOO_MANY_LINES = "too_many_lines"
    ORDER_UNREADABLE = "order_unreadable"
    ORDER_UNKNOWN = "order_unknown"
    ORDER_TOO_LONG = "order_too_long"
    NOT_IN_ORDER = "not_in_order"
    NAME_MISSING = "name_missing"
    NAME_TOO_LONG = "name_too_long"
    LOAD_FIRST = "load_first"
    SETS_LIMIT = "sets_limit"
    REPS_LIMIT = "reps_limit"
    ONE_REPETITION = "one_repetition"
    RANGE_ORDER = "range_order"
    LOAD_WITHOUT_WORD = "load_without_word"
    LOAD_LIMIT = "load_limit"
    LOAD_MISSING = "load_missing"
    LOAD_FOR_MUSCLE = "load_for_muscle"
    DATE_UNREADABLE = "date_unreadable"
    DATE_WITHOUT_TARGET = "date_without_target"
    REPEATED_VALUE = "repeated_value"
    NOT_UNDERSTOOD = "not_understood"
    # Found with the library (``ast_app.own_plan_text``).
    REPEATED_EXERCISE = "repeated_exercise"
    LOAD_FOR_BODYWEIGHT = "load_for_bodyweight"
    LOAD_ZERO = "load_zero"


# A module that waits outside the order is allowed: the user may want to keep it for later.
NOTES = frozenset({PlanIssueCode.NOT_IN_ORDER})

MESSAGES = {
    PlanIssueCode.EMPTY: "The text has no module. Start one with a letter, for example A: Bench day.",
    PlanIssueCode.UNKNOWN_HEADING: (
        "A module starts with a letter and a colon, for example A: Bench day."
    ),
    PlanIssueCode.REPEATED_HEADING: "The text already has this heading.",
    PlanIssueCode.LINE_BEFORE_MODULE: (
        "This line belongs to no module. Write a line such as A: Bench day above it."
    ),
    PlanIssueCode.REPEATED_MODULE: "The plan already has a module with this letter.",
    PlanIssueCode.EMPTY_MODULE: "This module has no exercise.",
    PlanIssueCode.TOO_MANY_MODULES: f"A plan has at most {MAX_MODULES} modules.",
    PlanIssueCode.TOO_MANY_LINES: f"A module has at most {MAX_ITEMS} lines.",
    PlanIssueCode.ORDER_UNREADABLE: "Write the order as letters, for example A, B, C.",
    PlanIssueCode.ORDER_UNKNOWN: "The order names a module that the plan does not have.",
    PlanIssueCode.ORDER_TOO_LONG: f"The order has at most {MAX_PLACES} places.",
    PlanIssueCode.NOT_IN_ORDER: "This module is not in the order, so it will not come next.",
    PlanIssueCode.NAME_MISSING: "Write the exercise or the muscle first.",
    PlanIssueCode.NAME_TOO_LONG: f"The name has more than {NAME_LENGTH} characters.",
    PlanIssueCode.LOAD_FIRST: (
        "In a plan the first number is sets, not the load. Write for example 3x8, and the load "
        "after target or start."
    ),
    PlanIssueCode.SETS_LIMIT: f"The first number is sets, from 1 to {MAX_SETS}.",
    PlanIssueCode.REPS_LIMIT: f"Repetitions go from 1 to {MAX_REPS}.",
    PlanIssueCode.ONE_REPETITION: "One repetition leaves no range. Write for example 3x1-3.",
    PlanIssueCode.RANGE_ORDER: "The first repetition number must be lower than the second.",
    PlanIssueCode.LOAD_WITHOUT_WORD: ("Write target or start before a load, for example start 20."),
    PlanIssueCode.LOAD_LIMIT: f"A load goes from 0 to {MAX_LOAD_KG} kg.",
    PlanIssueCode.LOAD_MISSING: "Write the kilograms after target or start.",
    PlanIssueCode.LOAD_FOR_MUSCLE: "A load needs an exercise. A muscle alone has none.",
    PlanIssueCode.DATE_UNREADABLE: "There is no such day. Write for example by 2027-03-31.",
    PlanIssueCode.DATE_WITHOUT_TARGET: (
        "A date belongs to a target. Write for example target 100 by 2027-03-31."
    ),
    PlanIssueCode.REPEATED_VALUE: "This line already has such a value.",
    PlanIssueCode.NOT_UNDERSTOOD: (
        "This is not understood. After the name come sets x repetitions, target and start. A target "
        "can have a date, for example target 100 by 2027-03-31."
    ),
    PlanIssueCode.REPEATED_EXERCISE: "This module already has the same exercise.",
    PlanIssueCode.LOAD_FOR_BODYWEIGHT: (
        "You log this exercise without a load, so it takes none here."
    ),
    PlanIssueCode.LOAD_ZERO: ("Write more than 0 kg. Only added weight and assistance can be 0."),
}


@dataclass(frozen=True, slots=True)
class PlanIssue:
    code: PlanIssueCode
    # The first line is 1. Null only for a text without any module.
    line: int | None
    token: str = ""

    @property
    def message(self) -> str:
        return MESSAGES[self.code]

    @property
    def blocks(self) -> bool:
        return self.code not in NOTES


@dataclass(slots=True)
class ReadLine:
    """A line of a module. ``name`` is as written and stands for an exercise or a muscle."""

    line: int
    written: str
    name: str
    muscle: PlanMuscle | None = None
    sets: int | None = None
    rep_range: tuple[int, int] | None = None
    target_load_kg: Decimal | None = None
    target_by: date | None = None
    start_load_kg: Decimal | None = None

    @property
    def has_load(self) -> bool:
        return self.target_load_kg is not None or self.start_load_kg is not None


@dataclass(slots=True)
class ReadModule:
    line: int
    label: str
    name: str | None
    lines: list[ReadLine] = field(default_factory=list)


@dataclass(slots=True)
class PlanText:
    name: str | None = None
    order: list[str] = field(default_factory=list)
    modules: list[ReadModule] = field(default_factory=list)
    issues: list[PlanIssue] = field(default_factory=list)


NUMBER = r"\d+(?:[.,]\d+)?"
DASH = "[-\u2013\u2014]"
TIMES = "[xX\u00d7*]"
BULLET = re.compile(r"^(?:[-*\u2022\u2013]\s+|\d{1,2}[.)]\s+)")
MODULE = re.compile(
    r"^(?:(?:workout|module|day|trening|moduł|modul|dzień|dzien)\s+)?"
    r"([A-Za-z][0-9]?)\s*:\s*(.*)$",
    re.IGNORECASE,
)
BARE_MODULE = re.compile(
    r"^(?:(?:workout|module|day|trening|moduł|modul|dzień|dzien)\s+[A-Za-z][0-9]?|[A-Z][0-9]?)$",
    re.IGNORECASE,
)
HEADING = re.compile(
    r"^([^:\"\d]{1,30}|(?:day|dzień|dzien|trening|workout)\s*\d+)\s*:\s*(.*)$", re.I
)
PLAN_WORDS = {"plan", "name", "nazwa"}
ORDER_WORDS = {"order", "kolejnosc"}
SEPARATOR = r"[\s,;/>\u2192\u2013-]+"
# "A, B, C", or capitals without anything between them. Words are not letters: "first A then B".
ORDER = re.compile(rf"[A-Za-z][0-9]?(?:{SEPARATOR}[A-Za-z][0-9]?)*|(?:[A-Z][0-9]?)+")
TOKEN = re.compile(
    rf"(?<!\S)(?:"
    rf"(?P<three>{NUMBER}\s*{TIMES}\s*\d+\s*{TIMES}\s*\d+)"
    rf"|(?P<sets>{NUMBER})\s*{TIMES}(?:\s*(?P<low>\d+)(?:\s*{DASH}\s*(?P<high>\d+))?)?"
    rf"|(?P<only_low>\d+)\s*{DASH}\s*(?P<only_high>\d+)"
    rf"|(?P<word>target|cel|start)(?!\w)(?:\s*:?\s*(?P<load>{NUMBER})(?:\s*kg)?)?"
    rf"|(?P<loose>{NUMBER}\s*kg)"
    # Only a whole date, because names have the word too: "Wznosy do boku".
    rf"|(?:by|do)\s+(?P<date>\d{{4}}-\d{{1,2}}-\d{{1,2}}|\d{{1,2}}\.\d{{1,2}}\.\d{{4}})"
    rf")(?=[,;.:]?(?:\s|$))",
    re.IGNORECASE,
)
# "3x30s" or "4x5/5/5": something like sets that no token reads.
UNREAD_SETS = re.compile(rf"(?<!\S)\S*\d\s*{TIMES}\s*\d.*$")
QUOTED = re.compile(r'^"(.+)"(?=\s|$)(.*)$')


# They take no place, so nobody sees them in a pasted text: zero-width spaces, joiners, the byte
# order mark and the soft hyphen.
INVISIBLE = dict.fromkeys((0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF, 0x00AD))
# Python reads no number of more than 4300 digits, and none of these is a repetition anyway.
MAX_DIGITS = 9


def clean(text: str) -> str:
    """Letters as one character each, also when an accent was pasted as a character of its own."""
    return unicodedata.normalize("NFC", text).translate(INVISIBLE)


def number(text: str) -> Decimal:
    return Decimal(text.replace(",", "."))


def read_date(text: str) -> date | None:
    """``2027-03-31``, or ``31.03.2027`` with the day first. None when there is no such day."""
    parts = [int(part) for part in re.split(r"[-.]", text)]
    year, month, day = parts if "-" in text else reversed(parts)
    try:
        return date(year, month, day)
    except ValueError:
        return None


def read_range(low: str, high: str | None) -> tuple[int, int] | PlanIssueCode:
    """``5-8`` as written. ``10`` alone stands for 8-10, since progression needs a range."""
    if max(len(low), len(high or "")) > MAX_DIGITS:
        return PlanIssueCode.REPS_LIMIT
    top = int(high) if high is not None else int(low)
    bottom = int(low) if high is not None else max(1, top - 2)
    if not 1 <= bottom <= MAX_REPS or not 1 <= top <= MAX_REPS:
        return PlanIssueCode.REPS_LIMIT
    if high is None and top == 1:
        return PlanIssueCode.ONE_REPETITION
    return (bottom, top) if bottom < top else PlanIssueCode.RANGE_ORDER


class _Reader:
    def __init__(self) -> None:
        self.found = PlanText()
        self.order_line: int | None = None
        self.order: list[str] = []
        # The module that lines go to. A refused one still takes its lines, so that they are
        # checked too and not reported as lines without a module.
        self.module: ReadModule | None = None

    def report(self, code: PlanIssueCode, line: int | None, token: str = "") -> None:
        self.found.issues.append(PlanIssue(code, line, token.strip()))

    def read(self, text: str) -> PlanText:
        for at, raw in enumerate(clean(text).splitlines(), start=1):
            written = BULLET.sub("", " ".join(raw.split()))
            if written and not self.heading(at, written):
                self.plan_line(at, written)
        self.finish()
        self.found.issues.sort(key=lambda issue: issue.line or 0)
        return self.found

    # Headings.

    def heading(self, at: int, written: str) -> bool:
        if matched := MODULE.match(written):
            self.start_module(at, matched[1].upper(), matched[2])
            return True
        if BARE_MODULE.match(written):
            self.start_module(at, written.split()[-1].upper(), "")
            return True
        matched = HEADING.match(written)
        if matched is None:
            return False
        word, rest = personal_name_key(matched[1]), matched[2].strip()
        if word in PLAN_WORDS:
            if self.found.name is not None:
                self.report(PlanIssueCode.REPEATED_HEADING, at, matched[1])
            elif len(rest) > NAME_LENGTH:
                self.report(PlanIssueCode.NAME_TOO_LONG, at, rest)
            else:
                self.found.name = rest or None
        elif word in ORDER_WORDS:
            if self.order_line is not None:
                self.report(PlanIssueCode.REPEATED_HEADING, at, matched[1])
            else:
                self.read_order(at, rest)
        elif TOKEN.search(matched[1]) or personal_name_key(matched[1].split()[-1]) in (
            "target",
            "cel",
            "start",
        ):
            # "Bench target: 100" is a line with a colon and no heading.
            return False
        else:
            self.report(PlanIssueCode.UNKNOWN_HEADING, at, f"{matched[1]}:")
            self.module = ReadModule(at, "", None)
        return True

    def read_order(self, at: int, rest: str) -> None:
        self.order_line = at
        if not ORDER.fullmatch(rest.strip(" .")):
            self.report(PlanIssueCode.ORDER_UNREADABLE, at, rest)
            return
        self.order = [label.upper() for label in re.findall(r"[A-Za-z][0-9]?", rest)]
        if len(self.order) > MAX_PLACES:
            self.report(PlanIssueCode.ORDER_TOO_LONG, at)

    def start_module(self, at: int, label: str, rest: str) -> None:
        name = rest.strip()
        self.module = ReadModule(at, label, name or None)
        if len(name) > NAME_LENGTH:
            self.report(PlanIssueCode.NAME_TOO_LONG, at, name)
            self.module.name = None
        if any(module.label == label for module in self.found.modules):
            self.report(PlanIssueCode.REPEATED_MODULE, at, label)
        elif len(self.found.modules) == MAX_MODULES:
            self.report(PlanIssueCode.TOO_MANY_MODULES, at, label)
        else:
            self.found.modules.append(self.module)

    # Lines.

    def plan_line(self, at: int, written: str) -> None:
        if self.module is None:
            self.report(PlanIssueCode.LINE_BEFORE_MODULE, at, written)
            self.module = ReadModule(at, "", None)
        quoted = QUOTED.match(written)
        if quoted:
            name, rest = quoted[1].strip(), quoted[2]
        else:
            first = TOKEN.search(written)
            name = written[: first.start()] if first else written
            rest = written[len(name) :]
            if unread := UNREAD_SETS.search(name):
                self.report(PlanIssueCode.NOT_UNDERSTOOD, at, unread[0])
                name = name[: unread.start()]
            name = name.strip(" ,;:\u2013\u2014-")
        line = ReadLine(at, written, name)
        if not personal_name_key(name):
            self.report(PlanIssueCode.NAME_MISSING, at, written)
        elif len(name) > NAME_LENGTH:
            self.report(PlanIssueCode.NAME_TOO_LONG, at, name)
        elif not quoted:
            line.muscle = MUSCLE_KEYS.get(personal_name_key(name))
        self.values(line, rest)
        if line.muscle is not None and line.has_load:
            self.report(PlanIssueCode.LOAD_FOR_MUSCLE, at, name)
        self.module.lines.append(line)
        if len(self.module.lines) == MAX_ITEMS + 1:
            self.report(PlanIssueCode.TOO_MANY_LINES, at)

    def values(self, line: ReadLine, rest: str) -> None:
        end = 0
        for matched in TOKEN.finditer(rest):
            self.not_understood(line, rest[end : matched.start()])
            end = matched.end()
            self.value(line, matched)
        self.not_understood(line, rest[end:])

    def not_understood(self, line: ReadLine, text: str) -> None:
        if token := text.strip(" ,;.:"):
            self.report(PlanIssueCode.NOT_UNDERSTOOD, line.line, token)

    def value(self, line: ReadLine, matched: re.Match[str]) -> None:
        def report(code: PlanIssueCode) -> None:
            self.report(code, line.line, matched[0])

        if matched["three"]:
            report(PlanIssueCode.LOAD_FIRST)
        elif matched["loose"]:
            report(PlanIssueCode.LOAD_WITHOUT_WORD)
        elif matched["word"]:
            self.load(line, matched)
        elif matched["date"]:
            self.day(line, matched)
        elif matched["only_low"]:
            self.repetitions(line, matched, matched["only_low"], matched["only_high"])
        else:
            sets = number(matched["sets"])
            if sets != int(sets) or sets > MAX_SETS:
                report(PlanIssueCode.LOAD_FIRST)
            elif sets < 1:
                report(PlanIssueCode.SETS_LIMIT)
            elif line.sets is not None:
                report(PlanIssueCode.REPEATED_VALUE)
            else:
                line.sets = int(sets)
                if matched["low"]:
                    self.repetitions(line, matched, matched["low"], matched["high"])

    def repetitions(
        self, line: ReadLine, matched: re.Match[str], low: str, high: str | None
    ) -> None:
        found = read_range(low, high)
        if isinstance(found, PlanIssueCode):
            self.report(found, line.line, matched[0])
        elif line.rep_range is not None:
            self.report(PlanIssueCode.REPEATED_VALUE, line.line, matched[0])
        else:
            line.rep_range = found

    def load(self, line: ReadLine, matched: re.Match[str]) -> None:
        where = "start_load_kg" if matched["word"].lower() == "start" else "target_load_kg"
        if matched["load"] is None:
            self.report(PlanIssueCode.LOAD_MISSING, line.line, matched[0])
        elif (load := number(matched["load"])) > MAX_LOAD_KG:
            self.report(PlanIssueCode.LOAD_LIMIT, line.line, matched[0])
        elif getattr(line, where) is not None:
            self.report(PlanIssueCode.REPEATED_VALUE, line.line, matched[0])
        else:
            setattr(line, where, load)

    def day(self, line: ReadLine, matched: re.Match[str]) -> None:
        found = read_date(matched["date"])
        if line.target_load_kg is None:
            self.report(PlanIssueCode.DATE_WITHOUT_TARGET, line.line, matched[0])
        elif line.target_by is not None:
            self.report(PlanIssueCode.REPEATED_VALUE, line.line, matched[0])
        elif found is None:
            self.report(PlanIssueCode.DATE_UNREADABLE, line.line, matched[0])
        else:
            line.target_by = found

    # The whole plan.

    def finish(self) -> None:
        modules = self.found.modules
        labels = [module.label for module in modules]
        for module in modules:
            if not module.lines:
                self.report(PlanIssueCode.EMPTY_MODULE, module.line, module.label)
        if not modules and not self.found.issues:
            self.report(PlanIssueCode.EMPTY, None)
        for label in dict.fromkeys(self.order):
            if label not in labels:
                self.report(PlanIssueCode.ORDER_UNKNOWN, self.order_line, label)
        self.found.order = [label for label in self.order if label in labels] or labels
        for module in modules:
            if module.label not in self.found.order:
                self.report(PlanIssueCode.NOT_IN_ORDER, module.line, module.label)


def read_plan(text: str) -> PlanText:
    return _Reader().read(text)


# Writing.


def written_number(value: Decimal | float) -> str:
    return format(Decimal(str(value)).normalize(), "f")


def written_name(name: str) -> str:
    """The name, in quotation marks when it would be read as something else."""
    name = " ".join(name.split())
    found = read_plan(f"A:\n{name}")
    line = found.modules[0].lines[0] if len(found.modules) == 1 and found.modules[0].lines else None
    plain = line is not None and not found.issues and line.muscle is None and line.name == name
    return name if plain and line.sets is None and line.rep_range is None else f'"{name}"'


def written_line(line: PlanLine, name: str) -> str:
    if line.muscle is not None:
        parts = [MUSCLE_WORDS[line.muscle][0]]
    else:
        parts = [written_name(name)]
    reps = "-".join(str(value) for value in line.rep_range) if line.rep_range else ""
    if line.sets is not None:
        parts.append(f"{line.sets}x{reps}")
    elif reps:
        parts.append(reps)
    if line.target_load_kg is not None:
        parts.append(f"target {written_number(line.target_load_kg)}")
        if line.target_by is not None:
            parts.append(f"by {line.target_by.isoformat()}")
    if line.start_load_kg is not None:
        parts.append(f"start {written_number(line.start_load_kg)}")
    return " ".join(parts)


def write_plan(
    name: str,
    order: Iterable[str],
    modules: Iterable[PlanModule],
    exercise_names: Mapping[str, str],
) -> str:
    """The plan as text that reads back as the same plan."""
    blocks = [f"Plan: {name}\nOrder: {', '.join(order)}"]
    for module in modules:
        lines = [f"{module.label}: {module.name or ''}".rstrip()]
        lines += [
            written_line(line, exercise_names.get(line.exercise_id or "", ""))
            for line in module.lines
        ]
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + "\n"
