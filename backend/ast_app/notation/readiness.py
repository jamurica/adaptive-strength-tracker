"""The readiness line of a workout: ``sen 7, energia 3, zakwasy 2`` or ``sleep 7, energy 3``.

Every part is optional and names its value, in Polish or English. A line is a readiness line only
when it starts with one of these words, has no set in it and gives at least one of the words a
number. Every other line keeps its meaning, so "Energy 80x8" stays an exercise. A value that cannot
be read is an error, never a guess. Text without a number, as in "sen 6, tired", is skipped with a
warning.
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
# Only ASCII letters are folded: without "a" the pattern would also take "energıa".
WORD = rf"(?ai:{'|'.join(WORDS)})(?!\w)"
# A word followed by a number, with what people write between them: "sen 7", "Sen: 7", "sen ~7".
VALUE_START = re.compile(rf"(?<!\w)(?P<word>{WORD})[\s:=~–—-]*\d")
STARTS_WITH_WORD = re.compile(WORD)
HAS_SET = re.compile(rf"\d\s*[{TIMES}]\s*\d")
# Parts end at a comma or a semicolon, or where the next word starts. A comma between two digits
# is no separator: "sen 7,5" is one value, which then is not a number with a dot.
# A run of spaces is tried only from its start, so a long one costs no more than its length.
SEPARATOR = re.compile(rf"(?:(?<!\d),|,(?!\d)|;)\s*|(?<=[^\s,;])\s+(?={WORD})")
PART = re.compile(rf"(?P<word>{WORD})\s*(?:[:=]|[–—-](?=\s))?\s*(?P<value>.*)")
HOURS = re.compile(
    r"([0-9]{1,4}(?:\.[0-9]{1,4})?)\s*(?:h|hours?|godz\.?|godzin[ay]?)?", re.IGNORECASE
)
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
    """Whether text after a date gives a readiness value. Energy alone can be a gym: "Energy 24"."""
    fields = [WORDS[found.group("word").lower()] for found in VALUE_START.finditer(text)]
    return len(fields) > 1 or any(field != "energy" for field in fields)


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
    found = PART.fullmatch(text)
    if found is None:
        has_number = re.search(r"\d", text) is not None
        problem = IssueCode.UNRECOGNIZED_READINESS if has_number else IssueCode.READINESS_TEXT
        return Part(column, text, problem=problem)
    field = WORDS[found.group("word").lower()]
    value = read_value(field, found.group("value").strip())
    return Part(column, text, field, value, INVALID[field] if value is None else None)


def read_readiness(line: str) -> list[Part]:
    """The parts of a readiness line in order. A separator at its end is ignored."""
    parts = []
    start = 0
    for separator in SEPARATOR.finditer(line):
        text = line[start : separator.start()].strip()
        if text:
            parts.append(read_part(start, text))
        else:
            token = separator.group().strip()
            parts.append(Part(separator.start(), token, problem=IssueCode.EMPTY_ENTRY))
        start = separator.end()
    if line[start:].strip():
        parts.append(read_part(start, line[start:].strip()))
    return parts
