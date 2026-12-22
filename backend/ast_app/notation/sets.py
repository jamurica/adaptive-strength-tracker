"""Set grammar of the notebook notation, for the sets of one exercise.

Sets are separated by commas, groups by a semicolon or a new line, and a dot is the decimal
separator. A comma at the end of a group is ignored. Within a group:

- ``WxR`` is a set of W kg and R repetitions (``x``, ``X`` or ``×``);
- bare numbers before the group's first ``x`` are weights done for the repetitions of the next
  ``WxR`` (``70, 75x9`` and ``70,80,80 x12``);
- a bare number after a set is the repetitions at the previous weight (``80x8, 75x9,9``).

A comma is always a set separator. The one written form that could be a decimal comma, a number,
a comma and a single digit followed by ``x`` (``72,5x8``), is reported as ambiguous.

Marks after a set: ``(n)`` repeats it n times, ``(!)`` is RIR 1, ``(X)`` or ``(x)`` is RIR 0 with
muscular failure (the failed repetition is not counted), ``rN`` is RIR N, and any other text in
parentheses is a set note. Only exactly ``(!)``, ``(X)`` and ``(x)`` are effort marks. A half
repetition is rounded down and the written value goes into the note.

The loading convention changes the meaning of numbers: with ``bodyweight`` every bare number is a
repetition count and no weight may be given; ``+N`` is N kg of assistance and needs
``assistance``. Every ambiguity is reported as an issue, never guessed.
"""

import re
from dataclasses import dataclass, field, replace
from decimal import Decimal

from ast_app.domain import LoadingConvention, SetType
from ast_app.notation.issues import Issue, IssueCode

MAX_COUNT = 20
MAX_RIR = Decimal(10)
HALF = Decimal("0.5")
MANY_REPETITIONS = Decimal(30)  # More than this in one set gets a warning.
MAX_NUMBER = Decimal(1000)  # The largest weight in kg and the largest repetition count.

NUMBER = r"\d+(?:\.\d+)?"
TIMES = "xX×"
CORE = re.compile(
    rf"(?P<plus>\+\s*)?(?P<weight>{NUMBER})(?:\s*[{TIMES}]\s*(?P<reps>{NUMBER}))?"
    rf"|[{TIMES}]\s*(?P<bare_reps>{NUMBER})"
)
MULTIPLICATION = re.compile(rf"\s*[{TIMES}]\s*{NUMBER}")
RIR_MARK = re.compile(rf"[rR]\s*(?P<value>{NUMBER})(?=$|[\s(])")
COUNT = re.compile(r"\d+")
# "72,5x8": the item before the comma is a bare number and the item after it one digit and x.
BARE_NUMBER = re.compile(r"\+?\s*\d+")
SINGLE_DIGIT_SET = re.compile(rf"\d\s*[{TIMES}]")
FAILURE_MARKS = frozenset({"X", "x"})
NEAR_FAILURE_MARK = "!"


def half_rep_note(written: str) -> str:
    """The set note that keeps a half repetition rounded down."""
    return f"{written} reps"


@dataclass(frozen=True)
class ParsedSet:
    weight_kg: float | None
    repetitions: int
    rir: float | None
    muscular_failure: bool | None
    notes: str | None
    set_type: SetType
    start: int
    end: int


@dataclass(frozen=True)
class SetParse:
    sets: tuple[ParsedSet, ...]
    issues: tuple[Issue, ...]

    @property
    def has_errors(self) -> bool:
        return any(issue.severity == "error" for issue in self.issues)


@dataclass
class Item:
    """One comma-separated entry: its text, position and what it says."""

    text: str
    start: int
    end: int
    tight_comma: bool = False
    plus: bool = False
    weight: str | None = None
    reps: str | None = None
    count: int | None = None
    near_failure: bool = False
    failure: bool = False
    rir: Decimal | None = None
    notes: list[str] = field(default_factory=list)
    valid: bool = True


@dataclass
class Group:
    items: list[Item] = field(default_factory=list)


class Scanner:
    def __init__(self, text: str) -> None:
        self.text = text
        self.issues: list[Issue] = []

    def issue(self, code: IssueCode, start: int, end: int) -> None:
        self.issues.append(Issue(code, start, end, self.text[start:end]))

    def groups(self) -> list[Group]:
        """Split at depth 0: commas end an item, semicolons and new lines end a group."""
        groups: list[Group] = [Group()]
        depth = 0
        opened = -1
        start = 0
        tight = False

        def close_item(end: int, *, next_tight: bool) -> None:
            nonlocal start, tight
            raw = self.text[start:end]
            stripped = raw.strip()
            if stripped:
                offset = start + len(raw) - len(raw.lstrip())
                groups[-1].items.append(
                    Item(stripped, offset, offset + len(stripped), tight_comma=tight)
                )
            else:
                groups[-1].items.append(Item("", start, end))
            start = end + 1
            tight = next_tight

        for index, character in enumerate(self.text):
            if character == "(":
                if depth == 0:
                    opened = index
                depth += 1
            elif character == ")":
                if depth == 0:
                    self.issue(IssueCode.UNBALANCED_PARENTHESIS, index, index + 1)
                else:
                    depth -= 1
            elif character == "\n" and depth > 0:
                self.issue(IssueCode.UNBALANCED_PARENTHESIS, opened, index)
                depth = 0
            if depth > 0:
                continue
            if character == ",":
                following = self.text[index + 1 : index + 2]
                close_item(index, next_tight=following.isdigit())
            elif character in ";\n":
                close_item(index, next_tight=False)
                groups.append(Group())
        if depth > 0:
            self.issue(IssueCode.UNBALANCED_PARENTHESIS, opened, len(self.text))
        close_item(len(self.text), next_tight=False)
        for group in groups:
            # Blank groups (empty lines) and a single trailing comma end a group quietly.
            if group.items and not group.items[-1].text:
                group.items.pop()
            for item in group.items:
                if not item.text:
                    item.valid = False
                    self.issue(IssueCode.EMPTY_ENTRY, max(item.start - 1, 0), item.start)
        return [group for group in groups if group.items]

    def check_decimal_commas(self, group: Group) -> None:
        """Report "72,5x8", which could be 72.5 kg or the weights 72 and 5; nothing else."""
        for previous, item in zip(group.items, group.items[1:], strict=False):
            if (
                item.tight_comma
                and previous.valid
                and item.valid
                and BARE_NUMBER.fullmatch(previous.text)
                and SINGLE_DIGIT_SET.match(item.text)
            ):
                self.issue(IssueCode.AMBIGUOUS_DECIMAL_COMMA, previous.start, item.end)
                previous.valid = False
                item.valid = False

    def read_item(self, item: Item) -> None:
        text = item.text
        match = CORE.match(text)
        if match is None:
            code = IssueCode.MARK_WITHOUT_SET if text.startswith("(") else None
            code = code or (IssueCode.MARK_WITHOUT_SET if RIR_MARK.match(text) else None)
            self.issue(code or IssueCode.UNRECOGNIZED_TEXT, item.start, item.end)
            item.valid = False
            return
        item.plus = match.group("plus") is not None
        item.weight = match.group("weight")
        item.reps = match.group("reps") or match.group("bare_reps")
        if match.group("bare_reps") is not None:
            item.weight = None
        position = match.end()
        rir_marks = 0
        while position < len(text):
            if text[position].isspace():
                position += 1
                continue
            absolute = item.start + position
            if text[position] == "(":
                closing = matching_parenthesis(text, position)
                inner = text[position + 1 : closing]
                self.read_mark(item, inner, absolute, item.start + closing + 1)
                position = closing + 1
                continue
            rir = RIR_MARK.match(text, position)
            if rir is not None:
                rir_marks += 1
                value = Decimal(rir.group("value"))
                if value > MAX_RIR or value % HALF:
                    self.issue(IssueCode.INVALID_RIR, absolute, item.start + rir.end())
                    item.valid = False
                elif rir_marks > 1:
                    self.issue(IssueCode.CONFLICTING_MARKS, absolute, item.start + rir.end())
                    item.valid = False
                item.rir = value
                position = rir.end()
                continue
            if item.reps is not None and MULTIPLICATION.match(text, position):
                self.issue(IssueCode.AMBIGUOUS_MULTIPLICATION, item.start, item.end)
                item.valid = False
                return
            # Report the rest of the entry once: "80 kg x 8" gives "kg x 8".
            self.issue(IssueCode.UNRECOGNIZED_TEXT, absolute, item.end)
            item.valid = False
            return
        self.check_marks(item)

    def read_mark(self, item: Item, inner: str, start: int, end: int) -> None:
        if inner == NEAR_FAILURE_MARK:
            if item.near_failure:
                self.issue(IssueCode.CONFLICTING_MARKS, start, end)
                item.valid = False
            item.near_failure = True
        elif inner in FAILURE_MARKS:
            if item.failure:
                self.issue(IssueCode.CONFLICTING_MARKS, start, end)
                item.valid = False
            item.failure = True
        elif COUNT.fullmatch(inner):
            count = int(inner)
            if item.count is not None:
                self.issue(IssueCode.CONFLICTING_MARKS, start, end)
                item.valid = False
            elif not 1 <= count <= MAX_COUNT:
                self.issue(IssueCode.INVALID_COUNT, start, end)
                item.valid = False
            item.count = count
        elif inner.strip():
            item.notes.append(inner.strip())
        else:
            self.issue(IssueCode.EMPTY_PARENTHESES, start, end)
            item.valid = False

    def check_marks(self, item: Item) -> None:
        if not item.valid:
            return
        effort = item.near_failure or item.failure or item.rir is not None
        conflicting = (
            (item.near_failure and item.failure)
            or (item.near_failure and item.rir is not None)
            or (item.failure and item.rir not in (None, Decimal(0)))
        )
        if conflicting:
            self.issue(IssueCode.CONFLICTING_MARKS, item.start, item.end)
            item.valid = False
        elif item.count is not None and effort:
            self.issue(IssueCode.COUNT_WITH_EFFORT, item.start, item.end)
            item.valid = False


def matching_parenthesis(text: str, start: int) -> int:
    depth = 0
    for index in range(start, len(text)):
        if text[index] == "(":
            depth += 1
        elif text[index] == ")":
            depth -= 1
            if depth == 0:
                return index
    return len(text) - 1


class Builder:
    def __init__(self, scanner: Scanner, convention: LoadingConvention) -> None:
        self.scanner = scanner
        self.convention = convention
        self.sets: list[ParsedSet] = []

    def valid_reps(self, item: Item, reps: str) -> bool:
        """Whole repetitions or a half, at least one after rounding down; reported once."""
        repetitions = Decimal(reps)
        if repetitions > MAX_NUMBER:
            self.scanner.issue(IssueCode.NUMBER_OUT_OF_RANGE, item.start, item.end)
            return False
        if repetitions % 1 not in (0, HALF):
            self.scanner.issue(IssueCode.INVALID_REPETITIONS, item.start, item.end)
            return False
        if repetitions < 1:
            self.scanner.issue(IssueCode.ZERO_REPETITIONS, item.start, item.end)
            return False
        if repetitions > MANY_REPETITIONS:
            self.scanner.issue(IssueCode.MANY_REPETITIONS, item.start, item.end)
        return True

    def valid_weight(self, item: Item) -> bool:
        if item.weight is not None and Decimal(item.weight) > MAX_NUMBER:
            self.scanner.issue(IssueCode.NUMBER_OUT_OF_RANGE, item.start, item.end)
            return False
        return True

    def emit(self, item: Item, weight: str | None, reps: str) -> None:
        notes = list(item.notes)
        repetitions = Decimal(reps)
        whole = int(repetitions)
        if repetitions != whole:
            notes.insert(0, half_rep_note(reps))
        rir: float | None = None
        if item.near_failure:
            rir = 1.0
        elif item.failure:
            rir = 0.0
        elif item.rir is not None:
            rir = float(item.rir)
        parsed = ParsedSet(
            weight_kg=float(Decimal(weight)) if weight is not None else None,
            repetitions=whole,
            rir=rir,
            muscular_failure=True if item.failure else None,
            notes="; ".join(notes) or None,
            set_type=SetType.WORKING,
            start=item.start,
            end=item.end,
        )
        self.sets.extend([parsed] * (item.count or 1))

    def plus_allowed(self, item: Item) -> bool:
        if item.plus and self.convention != LoadingConvention.ASSISTANCE:
            self.scanner.issue(IssueCode.PLUS_REQUIRES_ASSISTANCE, item.start, item.end)
            return False
        return True

    def group(self, group: Group) -> None:
        if self.convention == LoadingConvention.BODYWEIGHT:
            self.bodyweight_group(group)
            return
        pending: list[Item] = []
        last_weight: str | None = None
        for item in group.items:
            if item.valid:
                last_weight = self.loaded_item(item, pending, last_weight)
        for item in pending:
            self.scanner.issue(IssueCode.WEIGHT_WITHOUT_REPETITIONS, item.start, item.end)

    def loaded_item(self, item: Item, pending: list[Item], last_weight: str | None) -> str | None:
        if item.weight is None:
            self.scanner.issue(IssueCode.WEIGHT_MISSING, item.start, item.end)
            return last_weight
        if item.reps is not None:
            valid = (
                self.plus_allowed(item)
                and self.valid_weight(item)
                and self.valid_reps(item, item.reps)
            )
            if not valid:
                # The numbers after a refused set are still its repetitions: "+14 x 8, 9"
                # reports the first entry only.
                pending.clear()
                return item.weight
            for leading in pending:
                self.emit(leading, leading.weight, item.reps)
            pending.clear()
            self.emit(item, item.weight, item.reps)
            return item.weight
        if last_weight is not None:
            if item.plus:
                self.scanner.issue(IssueCode.PLUS_ON_REPETITIONS, item.start, item.end)
            elif self.valid_reps(item, item.weight):
                self.emit(item, last_weight, item.weight)
            return last_weight
        if self.plus_allowed(item) and self.valid_weight(item):
            pending.append(item)
        return None

    def bodyweight_group(self, group: Group) -> None:
        for item in group.items:
            if not item.valid:
                continue
            if item.plus:
                self.scanner.issue(IssueCode.PLUS_REQUIRES_ASSISTANCE, item.start, item.end)
            elif item.weight is not None and item.reps is not None:
                self.scanner.issue(IssueCode.WEIGHT_FOR_BODYWEIGHT, item.start, item.end)
            else:
                reps = item.reps or item.weight or "0"
                if self.valid_reps(item, reps):
                    self.emit(item, None, reps)


def parse_sets(
    text: str,
    convention: LoadingConvention = LoadingConvention.UNKNOWN,
    *,
    drop_set: bool = False,
    to_failure: bool = False,
) -> SetParse:
    """Read the sets of one exercise.

    With ``drop_set`` every set after the first is a drop set. With ``to_failure`` every set is
    RIR 0 with muscular failure; a set marked with ``(!)`` or a RIR above 0 contradicts it.
    """
    scanner = Scanner(text)
    groups = scanner.groups()
    for group in groups:
        scanner.check_decimal_commas(group)
        for item in group.items:
            if item.valid:
                scanner.read_item(item)
            if to_failure and item.valid:
                if item.near_failure or item.rir not in (None, Decimal(0)):
                    scanner.issue(IssueCode.CONFLICTING_MARKS, item.start, item.end)
                    item.valid = False
                item.failure = True
    builder = Builder(scanner, convention)
    for group in groups:
        builder.group(group)
    sets = builder.sets
    if drop_set:
        sets = [
            parsed if index == 0 else replace(parsed, set_type=SetType.DROP)
            for index, parsed in enumerate(sets)
        ]
    issues = sorted(scanner.issues, key=lambda issue: (issue.start, issue.end, issue.code))
    return SetParse(tuple(sets), tuple(issues))
