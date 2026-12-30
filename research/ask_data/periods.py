"""The days that a question names, by the fixed table of the protocol. No candidate decides them."""

import calendar
import re
from dataclasses import dataclass
from datetime import date, timedelta

from ask_data.words import alike, has, learn, tokens

MONTHS = (
    "january jan styczen stycznia styczniu styczniem",
    "february feb luty lutego lutym",
    "march mar marzec marca marcu marcem",
    "april apr kwiecien kwietnia kwietniu kwietniem",
    "may maj maja maju majem",
    "june jun czerwiec czerwca czerwcu czerwcem",
    "july jul lipiec lipca lipcu lipcem",
    "august aug sierpien sierpnia sierpniu sierpniem",
    "september sep sept wrzesien wrzesnia wrzesniu wrzesniem",
    "october oct pazdziernik pazdziernika pazdzierniku pazdziernikiem",
    "november nov listopad listopada listopadzie listopadem",
    "december dec grudzien grudnia grudniu grudniem",
)
MONTH_WORDS = {word: number for number, names in enumerate(MONTHS, 1) for word in names.split()}
# "may" and "mar" are also other words, so they need a word of time before them.
UNSURE_MONTHS = {"may", "mar", "sep", "dec", "jan", "jun"}
NUMBERS = {
    word: number
    for number, names in {
        1: "one jeden jedna jednego jednej",
        2: "two dwa dwie dwoch couple",
        3: "three trzy trzech",
        4: "four cztery czterech",
        5: "five piec pieciu",
        6: "six szesc szesciu",
        7: "seven siedem siedmiu",
        8: "eight osiem osmiu",
        9: "nine dziewiec dziewieciu",
        10: "ten dziesiec dziesieciu",
        12: "twelve dwanascie dwunastu",
        14: "fourteen czternascie czternastu",
        30: "thirty trzydziesci trzydziestu",
    }.items()
    for word in names.split()
}
UNITS = {
    "day": "day days dzien dnia dni dniu dniach dniami",
    "week": "week weeks wk wks tydzien tygodnia tygodniu tygodnie tygodni tygodniach tygodniem",
    "month": "month months miesiac miesiaca miesiacu miesiace miesiecy miesiacach miesiacem msc mies",
    "year": "year years rok roku lat lata latach rokiem",
}
UNIT_WORDS = {word: unit for unit, names in UNITS.items() for word in names.split()}
THIS = {
    "this",
    "current",
    "ten",
    "tym",
    "tego",
    "biezacy",
    "biezacym",
    "biezacego",
    "obecnym",
    "aktualnym",
}
BEFORE = {
    "zeszly", "zeszlym", "zeszlego", "poprzedni", "poprzednim", "poprzedniego", "ubiegly",
    "ubieglym", "ubieglego", "previous", "minionym", "miniony", "minionego",
}  # fmt: skip
ROLLING = {
    "past", "ostatni", "ostatnim", "ostatnie", "ostatnich", "ostatniego", "ostatnia", "ostatnimi",
}  # fmt: skip
SINCE = {"since", "od"}
FROM = {"from", "od", "between", "miedzy", "pomiedzy"}
TO = {"to", "do", "until", "till", "a", "and", "through", "i", "thru"}
WEEKDAYS = (
    "monday tuesday wednesday thursday friday saturday sunday poniedzialek poniedzialku wtorek "
    "wtorku sroda srody srode czwartek czwartku piatek piatku sobota soboty sobote niedziela "
    "niedzieli niedziele weekend weekendu"
).split()
SEASONS = (
    "summer winter spring autumn holidays holiday vacation christmas easter wakacje wakacji "
    "wakacjach urlop urlopu urlopie swieta swiat swietach lato lata lecie latem zima zimy zime "
    "wiosna wiosny wiosne jesien jesieni jesienia ferie ferii kwartal kwartale kwartalu quarter "
    "sezon sezonu season kontuzji injury lockdown birthday urodzin"
).split()
VAGUE_COUNTS = {"few", "several", "kilka", "kilku", "pare", "paru"}
ISO = re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})")
DOTTED = re.compile(r"(\d{1,2})[./](\d{1,2})(?:[./](\d{4}))?")

learn(
    [
        *MONTH_WORDS,
        *NUMBERS,
        *UNIT_WORDS,
        *THIS,
        *BEFORE,
        *ROLLING,
        *WEEKDAYS,
        *SEASONS,
        *VAGUE_COUNTS,
    ]
)

Days = tuple[date, date]


@dataclass(frozen=True)
class Found:
    """The periods in the order of the question. ``unclear``: a time that the table does not have."""

    periods: tuple[Days, ...] = ()
    unclear: bool = False
    # Which words name a time, so that they are not read as something else.
    used: frozenset[int] = frozenset()


def months_before(day: date, count: int) -> date:
    index = day.year * 12 + day.month - 1 - count
    year, month = divmod(index, 12)
    return date(year, month + 1, min(day.day, calendar.monthrange(year, month + 1)[1]))


def month_days(year: int, month: int) -> Days:
    return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


def rolling(count: int, unit: str, today: date) -> Days:
    if unit in ("day", "week"):
        return today - timedelta(days=count * (7 if unit == "week" else 1) - 1), today
    back = months_before(today, count * (12 if unit == "year" else 1))
    return back + timedelta(days=1), today


def this_one(unit: str, today: date) -> Days:
    first = {
        "day": today,
        "week": today - timedelta(days=today.weekday()),
        "month": today.replace(day=1),
        "year": today.replace(month=1, day=1),
    }[unit]
    return first, today


def one_before(unit: str, today: date) -> Days:
    last = this_one(unit, today)[0] - timedelta(days=1)
    return this_one(unit, last)


def word_of(token: str, words: dict) -> object | None:
    if token in words:
        return words[token]
    if len(token) < 5:
        return None
    return next((value for word, value in words.items() if alike(token, word)), None)


class Reader:
    def __init__(self, text: str, today: date):
        self.words = [word for word in tokens(text)]
        self.today = today
        self.used: set[int] = set()
        self.unclear = False

    def word(self, at: int) -> str:
        return self.words[at] if 0 <= at < len(self.words) else ""

    def unit(self, at: int) -> str | None:
        return word_of(self.word(at), UNIT_WORDS)

    def number(self, at: int) -> int | None:
        word = self.word(at)
        if word.isdigit():
            return int(word) if len(word) < 4 else None
        return NUMBERS.get(word)

    def year(self, at: int) -> int | None:
        word = self.word(at)
        return int(word) if re.fullmatch(r"20\d\d", word) else None

    def month(self, at: int) -> int | None:
        word = self.word(at)
        if word in UNSURE_MONTHS and self.word(at - 1) not in {
            *SINCE, *FROM, *TO, "in", "vs", "during", "last",
        }:  # fmt: skip
            return None
        return word_of(word, MONTH_WORDS)

    def dated(self, year: int | None, month: int, day: int | None) -> Days | None:
        """A month or a day, the latest one that has begun when no year is given."""
        if year is None:
            year = self.today.year
            if date(year, month, 1) > self.today:
                year -= 1
        try:
            first, last = month_days(year, month)
            if day is not None:
                first = last = date(year, month, day)
                if first > self.today and first.year == self.today.year:
                    first = last = date(year - 1, month, day)
        except ValueError:
            return None
        return (first, last) if first <= self.today else None

    def point(self, at: int) -> tuple[Days | None, int] | None:
        """A named month, day or year at a place, with the number of its words."""
        word = self.word(at)
        if match := ISO.fullmatch(word):
            year, month, day = map(int, match.groups())
            return self.dated(year, month, day) if month <= 12 else None, 1
        if match := DOTTED.fullmatch(word):
            day, month, year = (int(part) if part else None for part in match.groups())
            return self.dated(year, month, day) if 1 <= month <= 12 else None, 1
        day = int(word) if word.isdigit() and len(word) < 3 else None
        if day and self.word(at + 1) in ("st", "nd", "rd", "th", "of"):
            shift = 2 if self.word(at + 2) != "of" else 3
        else:
            shift = 1
        if day and (month := self.month(at + shift)):
            year = self.year(at + shift + 1)
            return self.dated(year, month, day), shift + 1 + (year is not None)
        if month := self.month(at):
            after = self.word(at + 1)
            if after.isdigit() and len(after) < 3 and self.unit(at + 2) is None:
                extra = self.word(at + 2) in ("st", "nd", "rd", "th")
                year = self.year(at + 2 + extra)
                return self.dated(year, month, int(after)), 2 + extra + (year is not None)
            year = self.year(at + 1)
            return self.dated(year, month, None), 1 + (year is not None)
        if year := self.year(at):
            days = date(year, 1, 1), date(year, 12, 31)
            more = self.word(at + 1) in ("roku", "rok", "r")
            return (days if days[0] <= self.today else None), 1 + more
        return None

    def relative(self, at: int) -> tuple[Days, int] | None:
        """ "last week", "ostatnie 3 miesiące", "today" at a place, with the number of its words."""
        word, today = self.word(at), self.today
        if word in ("today", "dzis", "dzisiaj", "dzisiejszy", "dzisiejszym"):
            return (today, today), 1
        if word in ("yesterday", "wczoraj", "wczorajszy", "wczorajszym"):
            yesterday = today - timedelta(days=1)
            return (yesterday, yesterday), 1
        if word in THIS and (unit := self.unit(at + 1)):
            return this_one(unit, today), 2
        if any(alike(word, item) for item in BEFORE) and (unit := self.unit(at + 1)):
            return one_before(unit, today), 2
        if word == "last" or any(alike(word, item) for item in ROLLING):
            if (count := self.number(at + 1)) and (unit := self.unit(at + 2)):
                return rolling(count, unit, today), 3
            if self.word(at + 1) == "couple" and self.unit(at + 3):
                return rolling(2, self.unit(at + 3), today), 4
            if self.word(at + 1) == "pol" and self.unit(at + 2) == "year":
                return rolling(6, "month", today), 3
            if self.word(at + 1) in VAGUE_COUNTS and self.unit(at + 2):
                self.unclear = True
                return (today, today), 3
            if unit := self.unit(at + 1):
                calendar_one = word == "last" and self.word(at - 1) != "the"
                return (one_before if calendar_one else lambda u, t: rolling(1, u, t))(
                    unit, today
                ), 2
        if (count := self.number(at)) and (unit := self.unit(at + 1)):
            if self.word(at + 2) in ("temu", "ago"):
                self.unclear = True
                return (today, today), 3
            if self.word(at - 1) in ("od", "przez", "for", "z", "w", "over", "in"):
                return rolling(count, unit, today), 2
        if word == "pol" and self.unit(at + 1) == "year" and self.word(at - 1) in ("od", "przez"):
            return rolling(6, "month", today), 2
        return None

    @property
    def comparing(self) -> bool:
        return has(self.words, "porown*|compar*|roznic*|differen*|versus|vs")

    def take(self, at: int, count: int) -> None:
        self.used.update(range(at, at + count))

    def read(self) -> Found:
        found: list[Days] = []
        at, size = 0, len(self.words)
        while at < size:
            word = self.word(at)
            # "a week", "na tydzień": a rate, not a time.
            if word in ("per", "na", "a", "each", "every", "co", "tygodniowo") and self.unit(
                at + 1
            ):
                self.take(at, 2)
                at += 2
                continue
            if word in ("between", "miedzy", "pomiedzy") and self.comparing:
                at += 1
                continue
            start = self.word(at + 1) in ("poczatku", "poczatek", "start", "beginning", "the")
            if word in SINCE | FROM and start:
                skip = 1
                while self.word(at + skip) in (
                    "poczatku", "poczatek", "start", "beginning", "the", "of", "tego", "this",
                    "biezacego", "very",
                ):  # fmt: skip
                    skip += 1
                if unit := self.unit(at + skip):
                    found.append(this_one(unit, self.today))
                    self.take(at, skip + 1)
                    at += skip + 1
                    continue
                if self.point(at + skip) is None and self.word(at + 1) != "the":
                    self.take(at, skip)
                    at += skip
                    continue
                if (point := self.point(at + skip)) and point[0]:
                    found.append((point[0][0], self.today))
                    self.take(at, skip + point[1])
                    at += skip + point[1]
                    continue
            if word in SINCE | FROM and (first := self.point(at + 1)):
                days, count = first
                after = at + 1 + count
                second = self.point(after + 1) if self.word(after) in TO else None
                if days is None:
                    self.unclear = True
                elif second and second[0]:
                    start_day, end_day = days[0], second[0][1]
                    if start_day > end_day and self.year(after - 1) is None:
                        start_day = start_day.replace(year=start_day.year - 1)
                    found.append((start_day, min(end_day, self.today)))
                    self.take(at, count + 2 + second[1])
                    at = after + 1 + second[1]
                    continue
                elif word in SINCE or self.word(after) in ("onwards", "on", "till", "to", "do"):
                    found.append((days[0], self.today))
                else:
                    found.append((days[0], min(days[1], self.today)))
                self.take(at, count + 1)
                at = after
                if self.word(at) in ("do", "to", "till", "until") and self.word(at + 1) in (
                    "dzis", "dzisiaj", "teraz", "now", "today",
                ):  # fmt: skip
                    self.take(at, 2)
                    at += 2
                continue
            if word in SINCE and (found_one := self.relative(at + 1)):
                days, count = found_one
                found.append((days[0], self.today))
                self.take(at, count + 1)
                at += count + 1
                continue
            if found_one := self.relative(at):
                days, count = found_one
                found.append(days)
                self.take(at, count)
                at += count
                continue
            if point := self.point(at):
                days, count = point
                dash = self.word(at + count) in ("to", "do", "through", "thru")
                second = self.point(at + count + 1) if dash else None
                if days is None:
                    self.unclear = True
                elif second and second[0] and days[0] <= second[0][1]:
                    found.append((days[0], min(second[0][1], self.today)))
                    count += 1 + second[1]
                else:
                    found.append((days[0], min(days[1], self.today)))
                self.take(at, count)
                at += count
                continue
            # "z poprzednim", "than the previous": the unit of the period before it.
            if found and any(alike(word, item) for item in BEFORE | {"last"}) and len(found) == 1:
                first = found[0]
                for unit in ("week", "month", "year"):
                    if first == this_one(unit, self.today):
                        found.append(one_before(unit, self.today))
                        self.take(at, 1)
            elif found and word in THIS and len(found) == 1:
                for unit in ("week", "month", "year"):
                    if found[0] == one_before(unit, self.today):
                        found.append(this_one(unit, self.today))
                        self.take(at, 1)
            elif word in SEASONS or word in WEEKDAYS:
                self.unclear = True
                self.take(at, 1)
            elif word in SINCE and self.word(at + 1) in (
                "kiedy",
                "when",
                "tamtej",
                "tamtego",
                "then",
            ):
                self.unclear = True
            at += 1
        unique = tuple(dict.fromkeys(found))
        return Found(unique, self.unclear, frozenset(self.used))


def read_periods(text: str, today: date) -> Found:
    return Reader(text, today).read()
