"""The readiness line of a workout: ``sen 7, energia 3, zakwasy 2`` or ``sleep 7, energy 3``.

Every part is optional and names its value, in Polish or English. A line is a readiness line only
when it starts with one of these words, has no set in it and gives at least one of the words a
number. Every other line keeps its meaning, so "Energy 80x8" stays an exercise. A part that cannot
be read is an error, never a guess.
"""

import re
from dataclasses import dataclass
from decimal import Decimal

from ast_app.domain import MAX_RATING, MAX_SLEEP_HOURS, MIN_RATING
from ast_app.notation.issues import IssueCode
from ast_app.notation.sets import TIMES

WORDS = {
    "sen": "sleep_hours",
    "sleep": "sleep_hours",
    "energia": "energy",
    "energy": "energy",
    "zakwasy": "soreness",
    "soreness": "soreness",
}
INVALID = {
    "sleep_hours": IssueCode.INVALID_SLEEP,
    "energy": IssueCode.INVALID_ENERGY,
    "soreness": IssueCode.INVALID_SORENESS,
}
WORD = rf"(?:{'|'.join(WORDS)})(?!\w)"
# A word with its number, also after a colon or a dash: "sen 7", "Sen: 7", "energia - 3".
VALUE_START = re.compile(rf"(?<!\w){WORD}[\s:–—-]*\d", re.IGNORECASE)
STARTS_WITH_WORD = re.compile(WORD, re.IGNORECASE)
HAS_SET = re.compile(rf"\d\s*[{TIMES}]\s*\d")
# Parts end at a comma or a semicolon, or where the next word starts. A comma between two digits
# is no separator: "sen 7,5" is one value, which then is not a number with a dot.
# A run of spaces is tried only from its start, so a long one costs no more than its length.
SEPARATOR = re.compile(rf"(?:(?<!\d),|,(?!\d)|;)\s*|(?<=[^\s,;])\s+(?={WORD})", re.IGNORECASE)
PART = re.compile(rf"(?P<word>{WORD})\s*(?::|[–—-](?=\s))?\s*(?P<value>.*)", re.IGNORECASE)
HOURS = re.compile(r"([0-9]{1,4}(?:\.[0-9]{1,4})?)\s*h?", re.IGNORECASE)
RATING = re.compile(r"[0-9]{1,4}")


@dataclass
class Readiness:
    """Values read for one workout. None means not written, never zero."""

    sleep_hours: float | None = None
    energy: int | None = None
    soreness: int | None = None

    @property
    def recorded(self) -> bool:
        return any(getattr(self, name) is not None for name in INVALID)


@dataclass(frozen=True)
class Part:
    """One part of the line: the value of a field, or the reason why it is none."""

    column: int
    text: str
    field: str | None = None
    value: float | None = None
    problem: IssueCode | None = None


def is_readiness_line(line: str) -> bool:
    return (
        STARTS_WITH_WORD.match(line) is not None
        and VALUE_START.search(line) is not None
        and HAS_SET.search(line) is None
    )


def names_readiness(text: str) -> bool:
    """Whether text after a date gives two readiness values. One could be a gym: "Energy 24"."""
    return len(VALUE_START.findall(text)) > 1


def read_value(field: str, text: str) -> float | None:
    if field == "sleep_hours":
        found = HOURS.fullmatch(text)
        if found is None or Decimal(found.group(1)) > MAX_SLEEP_HOURS:
            return None
        return float(found.group(1))
    if RATING.fullmatch(text) is None or not MIN_RATING <= int(text) <= MAX_RATING:
        return None
    return int(text)


def read_part(column: int, text: str) -> Part:
    if not text:
        return Part(column, ",", problem=IssueCode.EMPTY_ENTRY)
    found = PART.fullmatch(text)
    if found is None:
        return Part(column, text, problem=IssueCode.UNRECOGNIZED_READINESS)
    field = WORDS[found.group("word").lower()]
    value = read_value(field, found.group("value").strip())
    return Part(column, text, field, value, INVALID[field] if value is None else None)


def read_readiness(line: str) -> list[Part]:
    """The parts of a readiness line in order. A separator at its end is ignored."""
    parts = []
    start = 0
    for separator in SEPARATOR.finditer(line):
        parts.append(read_part(start, line[start : separator.start()].strip()))
        start = separator.end()
    if line[start:].strip():
        parts.append(read_part(start, line[start:].strip()))
    return parts
